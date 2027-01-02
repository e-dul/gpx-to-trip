#!/usr/bin/env python3
"""Compare ways of asking Overpass for one track's places: per kind as today, or combined.

    uv run python scripts/measure/bench_plan_forms.py --session pilot              # print the plan, send nothing
    uv run python scripts/measure/bench_plan_forms.py --session pilot --full-text  # every query whole
    uv run python scripts/measure/bench_plan_forms.py --session pilot --send --out DIR
    uv run python scripts/measure/bench_plan_forms.py --session full-1 --form union --send --out DIR
    uv run python scripts/measure/bench_plan_forms.py --session route-1 --form broad --send --out DIR
    uv run python scripts/measure/bench_plan_forms.py --report DIR [DIR ...]

**The question.** Discovery sends one request per category, one after another
(D-11, D-24). Whether fewer, larger requests answer the same faster is
unknown: in the recorded runs neither a query's statements nor its answer's
size predicted its time.

**The forms**, each asking for both ``GROUPS``:

- ``today``: ``overpass_query.group_queries``, what the package sends. The baseline,
  in every session, so a form is read as a ratio to it and never against an
  older recording.
- ``union``: a group's same statements, in one request.
- ``set``: a key the group asks several values of is selected once per
  rectangle into a named set, and the exact filters run on the set.
- ``broad``: such a key is asked for with any value and sorted here.

A key selected with any value uses the widest radius of the categories asking
for it. Only ``SHARED_KEYS`` are: any ``natural`` returns every mapped tree,
any ``highway`` every road.

**What keeps it fair.** Every form visits every area, since two areas are not
the same question. The areas take turns, so no area is asked twice in a row,
and the forms' order differs between areas; each request records how many
before it asked for its area, so a server's warm memory can be seen. No area
is in two sessions. Between two timed requests a small one asks for one kind of
place on 5 km none of the sessions covers, another stretch and another kind each
time, so the server's last work for us is never the area timed next. It cannot
empty the server's memory, and is left out of every total. One request is in flight at a time, the requests spread
over the session, and only a request's own time counts.

**Whole routes.** ``route-1`` and ``route-2`` ask as a planning run does: a
whole track, one request straight after another, the small ones left out. A
sitting asks one track today's way and the other with the first group
combined and the second as today; the next sitting swaps them. So each track
is asked once per sitting. Sent on different days at the same hour, each
is a first visit, as a rider's new track is. They have no pass mark.

**What it sends.** Nothing without ``--send``. With it, one status page, then
the requests the plan lists and the small ones between them, to a community-run
server. A failed request is
not retried: a bench that retries measures the retry. The second refusal (429,
a 5xx, no connection, Overpass's error page) ends the session. The same
command again sends only what has no answer yet. The package's cache is
neither read nor written.

**What it writes**, in ``--out``: ``attempts.jsonl``, a line as each request
ends, and each answer whole under ``answers/``.

**The report** sorts every answer into categories as discovery does (tags,
D-84's narrowing, the category's own rectangles and radius) and compares the
places with ``today``'s. A total where a request has no answer is unknown,
never partial. In the pilot a form stays only if it lost no place, finished every query and was faster than
``today`` in each area; a full session asks at most ``FULL_RATIO`` of
``today``'s total time.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.network import (
    CONTACT_ENVIRONMENT,
    DEFAULT_ENDPOINT,
    DEFAULT_QUERY_BUDGET,
)
from gpx_to_trip.constants.places import CATEGORIES, DEFAULT_SEGMENT_KM, Category, TagGroup
from gpx_to_trip.discovery import category_geometry, category_result, outside_boxes
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass import (
    OverpassError,
    OverpassIncomplete,
    http_status,
    http_transport,
    read_status,
    status_url,
)
from gpx_to_trip.overpass_query import build_query, filter_count, group_queries
from gpx_to_trip.survey import place_from_element
from gpx_to_trip.utils.geo import BoundingBox, Point, Segment, TrackIndex, cumulative_distances_m

# What is asked first, and what may follow in the background.
GROUPS: dict[str, tuple[str, ...]] = {
    "first": ("overnight", "settlement", "food", "supplies", "attraction"),
    "second": ("natural", "rest"),
}

FORMS = ("today", "union", "set", "broad")

# The keys worth selecting with any value.
SHARED_KEYS = frozenset({"amenity", "tourism", "shop", "leisure", "historic"})

# Declared in every form's queries, so a combined one may take its time.
QUERY_TIMEOUT_S = 180
HTTP_TIMEOUT_S = 220.0

# The pause a session keeps after an answer, however late it runs, and after
# a refusal.
MIN_PAUSE_S = 20.0
REFUSED_PAUSE_S = 60.0
REFUSALS_TO_STOP = 2

# A full session's pass mark: a form's share of today's total time.
FULL_RATIO = 0.7


@dataclass(frozen=True)
class Area:
    """A stretch of an example track."""

    name: str
    gpx: str
    from_km: float
    to_km: float


@dataclass(frozen=True)
class Session:
    """Areas asked in one sitting, over so many minutes."""

    areas: tuple[Area, ...]
    minutes: float


SESSIONS: dict[str, Session] = {
    "pilot": Session(
        (
            Area("jura-1", "example/multi-day-alt.gpx", 0, 50),
            Area("dunajec-1", "example/multi-day.gpx", 0, 50),
        ),
        30,
    ),
    "full-1": Session(
        (
            Area("barycz-1", "example/multi-day-short.gpx", 0, 50),
            Area("dunajec-2", "example/multi-day.gpx", 65, 115),
            Area("jura-2", "example/multi-day-alt.gpx", 70, 120),
            Area("sudety", "example/single-day.gpx", 0, 50),
        ),
        60,
    ),
    "full-2": Session(
        (
            Area("barycz-2", "example/multi-day-short.gpx", 90, 140),
            Area("dunajec-3", "example/multi-day.gpx", 125, 175),
            Area("jura-3", "example/multi-day-alt.gpx", 135, 185),
            Area("trzebnica", "example/single-day-alt.gpx", 40, 90),
        ),
        60,
    ),
}


_LONGEST = Area("multi-day-alt", "example/multi-day-alt.gpx", 0, 1000)
_SECOND = Area("multi-day", "example/multi-day.gpx", 0, 1000)

# Whole tracks in the order asked; True where the first group is combined.
ROUTES: dict[str, tuple[tuple[Area, bool], ...]] = {
    "route-1": ((_LONGEST, False), (_SECOND, True)),
    "route-2": ((_LONGEST, True), (_SECOND, False)),
}

# The stretches asked between two timed requests: at least 5 km from every
# session's areas on their own track.
BETWEEN_KM = 5
BETWEEN: tuple[Area, ...] = tuple(
    Area(f"{name}-{start}", f"example/{gpx}.gpx", start, start + BETWEEN_KM)
    for name, gpx, starts in (
        ("barycz", "multi-day-short", range(55, 85, BETWEEN_KM)),
        ("jura", "multi-day-alt", (55, 60, 125)),
        ("trzebnica", "single-day-alt", range(0, 35, BETWEEN_KM)),
        ("dunajec", "multi-day", (55,)),
        ("sudety", "single-day", (55, 60)),
    )
    for start in starts
)


@dataclass(frozen=True)
class Request:
    """One query to send, and what it is for."""

    area: str
    form: str
    group: str
    # What the answer is sorted into: one category for ``today``.
    categories: tuple[str, ...]
    part: int
    query: str

    @property
    def id(self) -> str:
        what = self.group if self.form in FORMS[1:] else self.categories[0]
        return f"{self.area}.{self.form}.{what}.{self.part}"

    @property
    def statements(self) -> int:
        return sum(line.lstrip().startswith("nwr") for line in self.query.splitlines())


def area_index(area: Area, root: Path) -> TrackIndex:
    """The area's own points; a position on it is measured from the area's start."""
    points = load_track(str(root / area.gpx)).points
    inside: list[Point] = [
        point
        for point, at_m in zip(points, cumulative_distances_m(points), strict=True)
        if area.from_km * 1000 <= at_m <= area.to_km * 1000
    ]
    return TrackIndex(inside)


def _filters(group: TagGroup) -> list[tuple[str, str]]:
    """Each filter's key and its text, taken from the query the package would build."""
    keys = [key for key, values in group.tags for _ in (values or [None])]
    box = BoundingBox(0, 0, 1, 1)
    lines = [line for line in build_query(group, [box]).splitlines() if line.startswith("  nwr")]
    return [
        (key, line.strip().removeprefix("nwr").rsplit("(", 1)[0])
        for key, line in zip(keys, lines, strict=True)
    ]


def _shared(categories: Sequence[Category]) -> dict[str, float]:
    """The keys asked for more than one value among ``categories``, with their widest radius."""
    asked: dict[str, int] = {}
    radius: dict[str, float] = {}
    for category in categories:
        for group in category.groups:
            for key, _ in _filters(group):
                asked[key] = asked.get(key, 0) + 1
                radius[key] = max(radius.get(key, 0.0), category.radius_m)
    return {key: radius[key] for key in asked if key in SHARED_KEYS and asked[key] > 1}


def _bounds(segments: Sequence[Segment]) -> list[str]:
    """Each rectangle as the package writes it."""
    one = TagGroup("x", [("x", None)])
    lines = build_query(one, [s.box for s in segments]).splitlines()
    return ["(" + line.rsplit("(", 1)[1] for line in lines if line.startswith("  nwr")]


def combined_query(
    form: str, names: Sequence[str], segments: Mapping[float, Sequence[Segment]]
) -> str:
    """One request for every category in ``names``; ``segments`` are the rectangles per radius."""
    categories = [CATEGORIES[name] for name in names]
    shared = _shared(categories) if form in ("set", "broad") else {}
    sets, wanted = [], []
    for key, radius_m in shared.items():
        lines = [f'  nwr["{key}"]{bounds}' for bounds in _bounds(segments[radius_m])]
        if form == "set":
            sets += ["(", *lines, f")->.{key};"]
        else:
            wanted += lines
    for category in categories:
        boxes = _bounds(segments[category.radius_m])
        for group in category.groups:
            for key, text in _filters(group):
                if key not in shared:
                    wanted += [f"  nwr{text}{bounds}" for bounds in boxes]
                elif form == "set":
                    wanted.append(f"  nwr.{key}{text};")
    return "\n".join(
        [f"[out:json][timeout:{QUERY_TIMEOUT_S}];", *sets, "(", *wanted, ");", "out center tags;"]
    )


def form_requests(area: Area, form: str, index: TrackIndex) -> list[Request]:
    """What one form sends for one area, the first group's requests before the second's."""
    found = []
    for group, names in GROUPS.items():
        rectangles = {
            name: category_geometry(CATEGORIES[name], index.points, index.distances_m)
            for name in names
        }
        if form == "today":
            for name in names:
                asked = group_queries(
                    CATEGORIES[name], rectangles[name], DEFAULT_QUERY_BUDGET, QUERY_TIMEOUT_S
                )
                found += [
                    Request(area.name, form, group, (name,), part, request.query)
                    for part, request in enumerate(asked, start=1)
                ]
            continue
        # As many rectangles as the budget admits of the group's exact filters
        # (D-24), whatever the form, so every form is cut at the same places.
        at_once = DEFAULT_QUERY_BUDGET // sum(filter_count(CATEGORIES[name]) for name in names)
        count = len(next(iter(rectangles.values())))
        for part, start in enumerate(range(0, count, at_once), start=1):
            by_radius = {
                CATEGORIES[name].radius_m: rectangles[name][start : start + at_once]
                for name in names
            }
            query = combined_query(form, names, by_radius)
            found.append(Request(area.name, form, group, names, part, query))
    return found


def forms_order(forms: Sequence[str], area_number: int) -> list[str]:
    """The forms' order in one area: turned by pairs of areas, every second area reversed."""
    turn = area_number // 2 % len(forms)
    order = [*forms[turn:], *forms[:turn]]
    return order[::-1] if area_number % 2 else order


def session_plan(session: Session, forms: Sequence[str], root: Path) -> list[Request]:
    """The session's requests in the order sent: the areas take turns, one request each."""
    queues = []
    for number, area in enumerate(session.areas):
        index = area_index(area, root)
        queues.append(
            [r for form in forms_order(forms, number) for r in form_requests(area, form, index)]
        )
    longest = max(map(len, queues))
    return [queue[turn] for turn in range(longest) for queue in queues if turn < len(queue)]


def route_plan(name: str, form: str, root: Path) -> list[Request]:
    """A whole-route sitting: each track's first group, then its second, always as today."""
    plan = []
    for area, combined in ROUTES[name]:
        index = area_index(area, root)
        today = form_requests(area, "today", index)
        first = form_requests(area, form, index) if combined else today
        plan += [r for r in first if r.group == "first"]
        plan += [r for r in today if r.group == "second"]
    return plan


def between_requests(count: int, root: Path) -> list[Request]:
    """``count`` small requests, the stretch and the kind of place both changing each time."""
    kinds = GROUPS["first"]
    indexes = {area: area_index(area, root) for area in BETWEEN[:count]}
    found = []
    for number in range(count):
        area, name = BETWEEN[number % len(BETWEEN)], kinds[number % len(kinds)]
        index = indexes[area]
        rectangles = category_geometry(CATEGORIES[name], index.points, index.distances_m)
        query = group_queries(CATEGORIES[name], rectangles, DEFAULT_QUERY_BUDGET, QUERY_TIMEOUT_S)[
            0
        ].query
        found.append(Request(area.name, "between", "first", (name,), number + 1, query))
    return found


def visits(plan: Sequence[Request]) -> dict[str, int]:
    """Per request id, how many requests before it asked for its area."""
    seen: dict[str, int] = {}
    before = {}
    for request in plan:
        before[request.id] = seen.get(request.area, 0)
        seen[request.area] = before[request.id] + 1
    return before


# --- sending -------------------------------------------------------------------


def read_answer(body: str) -> list[dict[str, Any]]:
    """An answer's elements; an answer Overpass did not finish, or no answer, raises."""
    try:
        parsed = json.loads(body)
        elements = parsed["elements"]
    except (ValueError, KeyError, TypeError) as exc:
        raise OverpassError(" ".join(body[:500].split()) or "an empty body") from exc
    if parsed.get("remark"):
        raise OverpassIncomplete(str(parsed["remark"]), len(elements))
    return elements


def send_one(
    request: Request, endpoint: str, transport: Callable[[str, str], str]
) -> tuple[dict[str, Any], str | None]:
    """One timed request: its outcome, and the body where the answer is whole.

    ``refused`` is the server declining or unreachable; ``failed`` is this
    query's own fault, one it could not finish or rejected.
    """
    started = time.perf_counter()
    body = None
    try:
        body = transport(endpoint, request.query)
        elements = read_answer(body)
        outcome: dict[str, Any] = {"outcome": "ok", "elements": len(elements)}
    except OverpassIncomplete as exc:
        outcome, body = {"outcome": "failed", "error": exc.remark}, None
    except urllib.error.HTTPError as exc:
        refused = exc.code == 429 or exc.code >= 500
        outcome = {"outcome": "refused" if refused else "failed", "error": f"HTTP {exc.code}"}
    except (OSError, OverpassError) as exc:
        outcome, body = {"outcome": "refused", "error": str(exc) or type(exc).__name__}, None
    outcome["elapsed_s"] = round(time.perf_counter() - started, 3)
    if body is not None:
        outcome["bytes"] = len(body.encode("utf-8"))
        outcome["osm_base"] = (json.loads(body).get("osm3s") or {}).get("timestamp_osm_base")
    return outcome, body


def read_attempts(out: Path) -> dict[str, dict[str, Any]]:
    """The last attempt recorded per request id."""
    path = out / "attempts.jsonl"
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    return {entry["id"]: entry for entry in map(json.loads, lines)}


def run_session(
    name: str,
    plan: Sequence[Request],
    out: Path,
    *,
    endpoint: str,
    minutes: float,
    transport: Callable[[str, str], str],
    between: Sequence[Request] = (),
    min_pause_s: float = MIN_PAUSE_S,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    """Send what has no whole answer yet, spread over ``minutes``. Exit 3 where it stopped early.

    ``between`` holds one request to send in each pause, halfway through it.
    """
    (out / "answers").mkdir(parents=True, exist_ok=True)
    done = {key for key, entry in read_attempts(out).items() if entry["outcome"] == "ok"}
    before = visits(plan)
    left = [request for request in plan if request.id not in done]
    interval = minutes * 60 / len(plan)
    refusals = 0
    began = clock()

    def send(request: Request, said_as: str) -> bool:
        """Send and record one request; False where the session is to stop."""
        nonlocal refusals
        outcome, body = send_one(request, endpoint, transport)
        if body is not None:
            (out / "answers" / f"{request.id}.json").write_text(body, "utf-8")
        entry = {
            "id": request.id,
            "session": name,
            "area": request.area,
            "form": request.form,
            "group": request.group,
            "categories": list(request.categories),
            "statements": request.statements,
            "area_visits_before": before.get(request.id, 0),
            "endpoint": endpoint,
            "at": datetime.now(UTC).isoformat(timespec="seconds"),
            **outcome,
        }
        with (out / "attempts.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry, ensure_ascii=False) + "\n")
        said = entry.get("error") or f"{entry['elements']} elements"
        print(
            f"[{said_as}] {request.id}: {entry['outcome']}, {entry['elapsed_s']:.1f} s, {said}",
            file=sys.stderr,
            flush=True,
        )
        if outcome["outcome"] == "refused":
            refusals += 1
            if refusals == REFUSALS_TO_STOP:
                print("Refused twice: stopped. The same command sends the rest.", file=sys.stderr)
                return False
            sleep(REFUSED_PAUSE_S)
        return True

    for number, request in enumerate(left):
        due = began + number * interval
        if number and between:
            sleep(max(due - clock(), min_pause_s) / 2)
            if not send(between[(plan.index(request) - 1) % len(between)], "between"):
                return 3
            sleep(max(due - clock(), min_pause_s / 2))
        elif number:
            sleep(max(due - clock(), min_pause_s))
        if not send(request, f"{number + 1}/{len(left)}"):
            return 3
    return 0


# --- the report ----------------------------------------------------------------


def _asks_for(group: TagGroup, tags: Mapping[str, str]) -> bool:
    """Whether one of the group's filters selects these tags, its narrowing included (D-84)."""
    return any(
        (key in tags if value is None else tags.get(key) == value)
        and all(required in tags for required in narrowing.required)
        and all(tags.get(other) != excluded for other, excluded in narrowing.excluded)
        for key, values in group.tags
        for value in (values or [None])
        for narrowing in [group.narrowing_for(key, value)]
    )


def sorted_places(
    elements: Sequence[Mapping[str, Any]], name: str, index: TrackIndex, *, by_tags: bool
) -> set[tuple[str, int]]:
    """The places of one category in an answer, as discovery would keep them.

    ``by_tags`` for a combined answer, whose rectangles may be wider than the
    category's: a node outside the category's own is dropped, as the server
    would. A way or relation there may still reach into one, which its centre
    does not say, so it stays and shows as one more. One category's own answer
    is taken whole, as the package takes it, so a fault in the sorting shows
    as a difference from it.
    """
    category = CATEGORIES[name]
    boxes = [s.box for s in category_geometry(category, index.points, index.distances_m)]
    places = [
        place
        for element in elements
        if not by_tags or any(_asks_for(g, element.get("tags") or {}) for g in category.groups)
        if (place := place_from_element(dict(element), name, category.tags, index)) is not None
        if not by_tags or place.osm_type != "node" or not outside_boxes([place], boxes)
    ]
    kept = category_result(name, category, places, failure=None, segment_km=DEFAULT_SEGMENT_KM)
    return {place.osm_key for place in [*(kept.places or []), *kept.set_aside]}


@dataclass(frozen=True)
class Reading:
    """One form in one area; None where a request has no whole answer."""

    seconds: float | None
    megabytes: float | None
    places: dict[str, set[tuple[str, int]]] | None
    faults: tuple[str, ...]
    osm_bases: frozenset[str]


def read_form(
    requests: Sequence[Request],
    attempts: Mapping[str, Mapping[str, Any]],
    out: Path,
    index: TrackIndex,
) -> Reading:
    """One form's requests for one area, summed and sorted."""
    entries = [attempts.get(request.id) for request in requests]
    faults = tuple(
        f"{request.id}: {entry['error']}"
        for request, entry in zip(requests, entries, strict=True)
        if entry is not None and entry["outcome"] == "failed"
    )
    whole = [entry for entry in entries if entry is not None and entry["outcome"] == "ok"]
    bases = frozenset(str(entry["osm_base"]) for entry in whole)
    if len(whole) < len(requests):
        return Reading(None, None, None, faults, bases)
    places: dict[str, set[tuple[str, int]]] = {}
    for request in requests:
        elements = read_answer((out / "answers" / f"{request.id}.json").read_text("utf-8"))
        for name in request.categories:
            found = sorted_places(elements, name, index, by_tags=request.form != "today")
            places.setdefault(name, set()).update(found)
    return Reading(
        sum(entry["elapsed_s"] for entry in whole),
        sum(entry["bytes"] for entry in whole) / 1e6,
        places,
        faults,
        bases,
    )


def _differences(
    form: Mapping[str, set[tuple[str, int]]], today: Mapping[str, set[tuple[str, int]]]
) -> tuple[dict[str, int], dict[str, int]]:
    """Places lost and gained against today's, per category that has any."""
    lost = {name: len(found - form[name]) for name, found in today.items() if found - form[name]}
    more = {name: len(form[name] - found) for name, found in today.items() if form[name] - found}
    return lost, more


def verdict(session: str, readings: Mapping[str, tuple[Reading, Reading]]) -> str:
    """``kept``, ``dropped`` or ``unknown`` with the reason; per area, the form's and today's."""
    for area, (form, today) in readings.items():
        if form.faults:
            return f"dropped: {form.faults[0]}"
        if form.places is None or today.places is None:
            continue
        lost, _ = _differences(form.places, today.places)
        if lost and form.osm_bases == today.osm_bases:
            return f"dropped: places lost in {area}"
    pairs = [(form.seconds, today.seconds) for form, today in readings.values()]
    if session == "pilot":
        for area, (seconds, base) in zip(readings, pairs, strict=True):
            if seconds is not None and base is not None and seconds >= base:
                return f"dropped: not faster in {area}"
    if any(seconds is None or base is None for seconds, base in pairs):
        return "unknown: a request has no answer"
    if any(form.osm_bases != today.osm_bases for form, today in readings.values()):
        return "unknown: the map data changed between the answers"
    ratio = sum(s for s, _ in pairs if s is not None) / sum(b for _, b in pairs if b is not None)
    if session != "pilot" and ratio > FULL_RATIO:
        return f"dropped: {ratio:.2f} of today's time, above {FULL_RATIO}"
    return f"kept: {ratio:.2f} of today's time"


def report(out: Path, root: Path) -> str:
    """One session's figures and its verdict per form."""
    attempts = read_attempts(out)
    if not attempts:
        return f"{out}: no attempt recorded."
    name = next(iter(attempts.values()))["session"]
    asked = {entry["form"] for entry in attempts.values()}
    forms = [form for form in FORMS if form in asked]
    lines = [
        f"### Session {name} ({out.name})\n",
        "| Area | Form | Seconds | Of today's | MB | Lost | More | Asked before |",
        "|---|---|---:|---:|---:|---|---|---|",
    ]
    by_form: dict[str, dict[str, tuple[Reading, Reading]]] = {}
    for area in SESSIONS[name].areas:
        index = area_index(area, root)
        requests = {form: form_requests(area, form, index) for form in forms}
        read = {form: read_form(requests[form], attempts, out, index) for form in forms}
        # Today's way was not asked, or not answered: nothing to compare with.
        base = read.get("today") or Reading(None, None, None, (), frozenset())
        for form, reading in read.items():
            lost = more = ratio = "unknown"
            if reading.places is not None and base.places is not None:
                counts = _differences(reading.places, base.places)
                lost, more = (
                    ", ".join(f"{k} {n}" for k, n in found.items()) or "none" for found in counts
                )
            if reading.seconds is not None and base.seconds:
                ratio = f"{reading.seconds / base.seconds:.2f}"
            seconds = "unknown" if reading.seconds is None else f"{reading.seconds:.1f}"
            size = "unknown" if reading.megabytes is None else f"{reading.megabytes:.2f}"
            seen = [
                str(attempts[r.id]["area_visits_before"])
                for r in requests[form]
                if r.id in attempts
            ]
            lines.append(
                f"| {area.name} | {form} | {seconds} | {ratio} | {size} | {lost} | {more} "
                f"| {', '.join(seen) or '—'} |"
            )
            if form != "today":
                by_form.setdefault(form, {})[area.name] = (reading, base)
    lines.append("")
    lines += [f"- **{form}**: {verdict(name, readings)}" for form, readings in by_form.items()]
    failed = [e for e in attempts.values() if e["outcome"] != "ok"]
    lines += [f"- {e['id']} {e['outcome']}: {e['error']}" for e in failed]
    return "\n".join(lines)


def route_report(outs: Sequence[Path], root: Path) -> str:
    """The whole-route sittings side by side: seconds per group, and the first group's places."""
    lines = [
        "### Whole routes\n",
        "| Track | Sitting | First group asked as | First, s | Second, s | MB |",
        "|---|---|---|---:|---:|---:|",
    ]
    found: dict[str, dict[str, Reading]] = {}
    faults = []
    for out in outs:
        attempts = read_attempts(out)
        faults += [
            f"- {e['id']} ({out.name}) {e['outcome']}: {e['error']}"
            for e in attempts.values()
            if e["outcome"] != "ok"
        ]
        name = next(iter(attempts.values()))["session"]
        combined = {e["form"] for e in attempts.values()} - {"today"}
        for area, is_combined in ROUTES[name]:
            # Not known where the sitting stopped before its combined track.
            form = next(iter(combined), None) if is_combined else "today"
            index = area_index(area, root)
            today = form_requests(area, "today", index)
            asked = form_requests(area, form, index) if form else []
            first = read_form([r for r in asked if r.group == "first"], attempts, out, index)
            second = read_form([r for r in today if r.group == "second"], attempts, out, index)
            if form:
                found.setdefault(area.name, {})[form] = first
            one, two = (
                "unknown" if not form or r.seconds is None else f"{r.seconds:.1f}"
                for r in (first, second)
            )
            size = (
                "unknown"
                if not form or first.megabytes is None or second.megabytes is None
                else f"{first.megabytes + second.megabytes:.2f}"
            )
            lines.append(
                f"| {area.name} | {name} | {form or 'not asked'} | {one} | {two} | {size} |"
            )
    lines.append("")
    for track, by_form in found.items():
        base = by_form.get("today")
        for form, reading in by_form.items():
            if form == "today" or base is None or base.places is None or reading.places is None:
                continue
            lost, more = (
                ", ".join(f"{k} {n}" for k, n in counts.items()) or "none"
                for counts in _differences(reading.places, base.places)
            )
            when = "the same" if reading.osm_bases == base.osm_bases else "different"
            lines.append(f"- {track}, {form}: lost {lost}; more {more}; map data {when}")
    return "\n".join([*lines, *faults])


def printed_plan(
    plan: Sequence[Request], between: Sequence[Request], minutes: float, full_text: bool
) -> str:
    """What would be sent and when, then one query per form and group, or every query whole."""
    interval = minutes / len(plan)
    before = visits(plan)
    lines = [
        "| # | Minute | Request | Statements | Characters | Asked before |",
        "|---:|---:|---|---:|---:|---:|",
    ]
    for number, request in enumerate(plan):
        lines.append(
            f"| {number + 1} | {number * interval:.0f} | {request.id} | {request.statements} "
            f"| {len(request.query)} | {before[request.id]} |"
        )
    if between:
        lines.append("\nBetween them: " + ", ".join(request.id for request in between))
    shown: set[tuple[str, str]] = set()
    for request in [*plan, *between]:
        if not full_text and (request.form, request.group) in shown:
            continue
        shown.add((request.form, request.group))
        text = request.query
        if not full_text and len(text) > 1500:
            text = f"{text[:1500]}\n[... {len(request.query)} characters]"
        lines.append(f"\n--- {request.id}\n{text}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument(
        "--session", choices=[*SESSIONS, *ROUTES], help="The session to plan or send."
    )
    what.add_argument(
        "--report", nargs="+", type=Path, metavar="DIR", help="Read finished sessions."
    )
    parser.add_argument(
        "--form",
        action="append",
        choices=FORMS[1:],
        help="A form to ask beside today's, repeatable (default: every one in the pilot).",
    )
    parser.add_argument("--full-text", action="store_true", help="Print every query whole.")
    parser.add_argument("--send", action="store_true", help="Send the requests; needs --out.")
    parser.add_argument("--out", type=Path, help="The folder the answers are kept in.")
    parser.add_argument("--minutes", type=float, help="Spread the requests over this long.")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    args = parser.parse_args(argv)
    root = Path(__file__).resolve().parents[2]

    if args.report:
        routes = [
            out
            for out in args.report
            if any(entry["session"] in ROUTES for entry in read_attempts(out).values())
        ]
        parts = [report(out, root) for out in args.report if out not in routes]
        print("\n\n".join([*parts, *([route_report(routes, root)] if routes else [])]))
        return 0
    is_route = args.session in ROUTES
    if is_route and (len(args.form or []) != 1 or args.minutes is not None):
        parser.error("a whole-route session takes one --form, and no --minutes")
    if args.session != "pilot" and not args.form:
        parser.error("a full session compares the forms the pilot kept: name them with --form")
    if args.send and args.out is None:
        parser.error("--send needs --out")
    if args.minutes is not None and args.minutes <= 0:
        parser.error("--minutes must be positive")
    if is_route:
        minutes = 0.0
        plan = route_plan(args.session, args.form[0], root)
        between = []
        spread = "one straight after another"
    else:
        session = SESSIONS[args.session]
        forms = ["today", *dict.fromkeys(args.form or FORMS[1:])]
        minutes = args.minutes or session.minutes
        plan = session_plan(session, forms, root)
        between = between_requests(len(plan) - 1, root)
        spread = f"over {minutes:g} min"
    print(
        f"{len(plan)} timed requests and {len(between)} small ones between them "
        f"to {args.endpoint} {spread}.",
        file=sys.stderr,
    )
    if not args.send:
        print(printed_plan(plan, between, minutes, args.full_text))
        return 0

    if not os.environ.get(CONTACT_ENVIRONMENT, "").strip():
        print(f"{CONTACT_ENVIRONMENT} is not set: the server is told no contact.", file=sys.stderr)
    try:
        reading, said = read_status(http_status(status_url(args.endpoint)))
    except OSError as exc:
        print(f"The server's status page did not answer, nothing sent: {exc}", file=sys.stderr)
        return 1
    print(f"Server status: {reading}, {said}", file=sys.stderr)
    return run_session(
        args.session,
        plan,
        args.out,
        endpoint=args.endpoint,
        minutes=minutes,
        between=between,
        min_pause_s=0.0 if is_route else MIN_PAUSE_S,
        transport=lambda endpoint, query: http_transport(endpoint, query, HTTP_TIMEOUT_S),
    )


if __name__ == "__main__":
    raise SystemExit(main())
