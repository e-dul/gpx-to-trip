"""A dry run: task 3's chain over a track or request no scenario holds, no model.

    uv run python scripts/testing/dry_run.py tests/fixtures/dry-runs/ID.json [--work DIR]
        [--live --keep DIR] [--case ID ...] [--json]

Testing § 6. Where a scenario replays what a run did, a dry run makes up the
decisions a run would take, the same way every time, so a new route or a new
shape of request goes through every command before any rider does, and the
figures fitted to the routes we have are read on one they were not fitted to.

A dry-run file names a track, a request, where discovery is answered from and
the cases; each case is the base request with a patch, the readings of its
stop lines and a research order. Per case, in a fresh run in WORK:

- the chain: `inspect-route`, `save-request` (every set field stated as the
  request file writes it, each list item quoted by itself), discovery,
  `resolve-stops`, `propose-stages`, `select-variant` (the first variant that
  meets every hard limit, else the first), `query-break` for each break,
  research where the case asks, `rank-candidates`, `save-plan`,
  `validate-plan`, `export-days`, `save-report`. With `"checklist": "shown"`
  the plan's draft holds one checklist item per stop of each day, named as
  `select-variant`'s day view shows it, as a planner names what it showed the
  rider (D-16). With `change`, a rider's answer: the request-change draft as
  written, sent to `apply-change` after `select-variant`; the rest of the chain
  reads what it left (D-122). One that stops before its end stops the case.
  With `adjust`, `adjust-variant` after `query-break`: each
  entry a break named by `day` and `break` (its index among the day's
  breaks), moved `by_km` or settled at the first place `query-break` listed
  for it, or an entry with a `break_id` sent as written. With `prose`,
  `save-report --prose` takes it, written for the saved plan's version. With
  `look_up`, over synthetic places, one `look-up-place` by name per entry after
  discovery, answered by a made-up place at its `at_km`: an article where it
  gives a page id as `article`, else a map object of its `tags` (D-123). With
  `dense`, over synthetic places, a town's named sights side by side at its
  `at_km` (D-83). With `fit`, one
  `fit-stops` call per entry: a stop of `minutes` on `day` at its `start` or
  `end` kilometre or at its `break`'s mark. Neither stops the case, and a
  command that raises is recorded as a `crash` step. A refusal stops the case,
  but one in research, which the plan goes on without; with research, the
  days are ranked by it and not again;
- research, by `research`: `day-by-day` (plan a day, answer it, next day),
  `staged` (plan every day, then answer), `last-day` (only the last day),
  `day-open` (day 1 planned and answered, day 2 planned and not yet) or
  `day-loop` (every day ranked first, then per day its plan, its results and
  a merge: the skill's loop, D-106) or `day-again` (day 1 ranked once and
  planned twice for the same workers, then each plan's results in the order
  the plans were saved, D-71: `again` names the second plan's `places` by
  rank, 1 the first, and whether the first plan's results name their brief,
  `first_brief`: `named` or `null`);
  each topic takes the ranking's first candidates and every worker returns an
  empty result naming its brief, one retrieval spent: the order of the calls is what is tried,
  never what research finds;
- the figures (`figures`): per figure, its value on this run and whether the
  run exercised it. Whether it *held* is the owner's;
- the shared graders (`scripts/testing/grade_run.py`), reported.

Then, over every case, the gaps: each warning or refusal a command returned,
by command and code, with the first case and input that drew it. A gap the
script's own inputs cause is listed in the file's `by_the_script` with why,
and reported apart, never dropped. With `judged`, each figure the file names
is compared with the value a route's earlier judgement recorded.

Discovery (`discovery`) is answered from `recordings`, folders of them
(D-100), or from `synthetic` places: one per tag group every that many km, served as
recordings of the very queries the command sends, so the command, its retry
and its parsing run. `--live` queries the endpoint for the first case
(`--no-cache`) and keeps its answers as recordings in `--keep`
(`scripts/testing/record_responses.py`), which the other cases and every later dry
run read: live once.

Exit codes: 0 every case ran to its report or to a refusal, and every judged
figure agrees; 3 a judged figure differs; 1 not run, the reason on stderr.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import itertools
import json
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from gpx_to_trip.cli import main as cli_main
from gpx_to_trip.constants.network import DEFAULT_QUERY_BUDGET, ENVIRONMENT
from gpx_to_trip.constants.places import DEFAULT_SEGMENT_KM, LOOKUP_REACH_M
from gpx_to_trip.constants.route import MAX_DAY_COUNTS
from gpx_to_trip.day.split import day_ends
from gpx_to_trip.discovery import category_geometry, select_categories
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.lookup import around_query, article_places, name_query, search_url
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import LIST_QUOTE_FIELDS, RequestRecord, list_items
from gpx_to_trip.models.stop_candidates import StopCandidates
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.overpass_query import group_queries
from gpx_to_trip.pacing import trip_pacing
from gpx_to_trip.place_rules import searched_categories
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.request.draft import set_fields
from gpx_to_trip.route_table import overnight_areas, route_view
from gpx_to_trip.runs import open_run
from gpx_to_trip.stage.proposal import build_variant
from gpx_to_trip.steps.reading import read_discovered
from gpx_to_trip.utils.geo import (
    TrackIndex,
    cumulative_distances_m,
    elevation_stats,
    track_segments,
)
from gpx_to_trip_tools import grade_run, record_responses
from gpx_to_trip_tools.paths import REPO

FORMAT = 1
RESEARCH_ORDERS = ("day-by-day", "staged", "last-day", "day-open", "day-loop", "day-again")
# The research topics a plan delegates, as the procedure's §5 names them.
TOPICS = {
    "research-sights": ("sights", "deep", ["identity", "access", "visit_forms", "hours"]),
    "research-services": ("services", "shallow", ["hours", "water_available"]),
}
CANDIDATES_PER_TOPIC = 3
ASCENT_THRESHOLDS_M = (0.0, 1.0, 3.0)
# The plan's one assumption: what every decision in it is.
ASSUMPTION = (
    "Dry run: every decision is the script's first option and no rider was asked; "
    "research returned nothing."
)
SYNTHETIC_AT = "2026-11-25T00:00:00+00:00"


# --- the file ------------------------------------------------------------------------


def load(path: Path) -> dict:
    """A dry-run file, checked; a ValueError naming each problem."""
    spec = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if spec.get("format") != FORMAT:
        problems.append(f"format {spec.get('format')} is not {FORMAT}")
    for key in ("id", "track", "request", "discovery", "cases"):
        if key not in spec:
            problems.append(f"no {key}")
    discovery = spec.get("discovery") or {}
    if len(set(discovery) & {"recordings", "synthetic", "live"}) != 1:
        problems.append("discovery names one of recordings, synthetic, live")
    ids = [case.get("id") for case in spec.get("cases") or []]
    if len(ids) != len(set(ids)) or None in ids:
        problems.append("every case has an id of its own")
    for case in spec.get("cases") or []:
        if case.get("research") not in (None, *RESEARCH_ORDERS):
            problems.append(f"case {case.get('id')}: research is one of {RESEARCH_ORDERS}")
        again = case.get("again")
        if (case.get("research") == "day-again") != (again is not None) or (
            again is not None
            and (
                not again.get("places")
                or not all(isinstance(r, int) and r > 0 for r in again["places"])
                or again.get("first_brief") not in ("named", "null")
            )
        ):
            problems.append(
                f"case {case.get('id')}: day-again names again, with places by rank and "
                "first_brief named or null, and no other order does"
            )
        for entry in case.get("adjust") or []:
            if "break_id" not in entry and not {"day", "break", "action"} <= set(entry):
                problems.append(
                    f"case {case.get('id')}: an adjust entry names a break_id or a day, break and action"
                )
        for entry in case.get("fit") or []:
            if not {"day", "at"} <= set(entry) or entry["at"] not in ("start", "end", "break"):
                problems.append(
                    f"case {case.get('id')}: a fit entry names a day and at: start, end or break"
                )
        if case.get("look_up") and "synthetic" not in discovery:
            problems.append(f"case {case.get('id')}: look_up goes with synthetic places")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return spec


def patched(base: Any, patch: Any) -> Any:
    """``base`` with ``patch`` merged in: a dict key by key, a null removing the key."""
    if patch is None:
        return base
    if not isinstance(base, dict) or not isinstance(patch, dict):
        return patch
    out = dict(base)
    for key, value in patch.items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = patched(base.get(key), value)
    return out


def request_record(request: dict) -> dict:
    """The request as the rider's own words: every set field stated, every list item quoted."""
    parsed = TripRequest.model_validate(request)
    quoted = {key: list_items(parsed, key) for key in LIST_QUOTE_FIELDS}
    quoted = {key: items for key, items in quoted.items() if items}
    whole = {key.partition(".")[0] for key in LIST_QUOTE_FIELDS if "." not in key}
    stated = {
        field: "as the request file writes it"
        for field in set_fields(parsed)
        if field not in whole and field not in LIST_QUOTE_FIELDS
    }
    return {
        "request": request,
        "stated": stated,
        "quotes": {key: {item: [item] for item in items} for key, items in quoted.items()},
        "source": "file",
    }


# --- discovery -----------------------------------------------------------------------


def synthetic_recordings(
    track: Path, request: dict, out: Path, every_km: float, dense: dict | None = None
) -> int:
    """Recordings of every query discovery sends, each answered with made-up places.

    One place per tag group every ``every_km`` km of the route, on the track,
    named by its category and number; each category starts at its own offset so
    categories do not share a kilometre. An answer with no place is recorded
    twice, since the command confirms an empty answer by asking again.
    ``dense`` adds that many named ``sights`` side by side about 450 m off the
    track at ``at_km``, a town's node of the name ``town`` among them (D-83).
    """
    out.mkdir(parents=True, exist_ok=True)
    points = load_track(track).points
    distances = cumulative_distances_m(points)
    length_km = distances[-1] / 1000.0
    parsed = TripRequest.model_validate(request)
    wanted = searched_categories(parsed.days, parsed.preferences.extra_categories, has_request=True)
    written, ident = 0, 0
    for offset, (name, category) in enumerate(select_categories(wanted, []).items()):
        segments = category_geometry(category, points, distances)
        for query in group_queries(category, segments, query_budget=DEFAULT_QUERY_BUDGET):
            key, values = query.group.tags[0]
            last = query.chunk.to_km >= length_km - 1e-6
            elements, km = [], (offset * 0.9) % every_km
            while km < length_km:
                if query.chunk.from_km <= km and (km < query.chunk.to_km or last):
                    ident += 1
                    index = min(range(len(distances)), key=lambda i: abs(distances[i] - km * 1000))
                    elements.append(
                        {
                            "type": "node",
                            "id": ident,
                            "lat": points[index].lat,
                            "lon": points[index].lon,
                            "tags": {
                                key: values[0] if values else "yes",
                                "name": f"{name} {ident}",
                            },
                        }
                    )
                km += every_km
            held = dense is not None and query.chunk.from_km <= dense["at_km"] < query.chunk.to_km
            # Once per category: every group of it is asked of the same chunk.
            if held and query.group == category.groups[0] and name in ("attraction", "settlement"):
                near = min(
                    range(len(distances)), key=lambda i: abs(distances[i] - dense["at_km"] * 1000)
                )
                named = (
                    [f"Sample Sight {n + 1}" for n in range(dense["sights"])]
                    if name == "attraction"
                    else [dense["town"]]
                )
                elements += [
                    {
                        "type": "node",
                        "id": (800_000 if name == "attraction" else 810_000) + n,
                        "lat": round(points[near].lat + 0.004 + n * 0.0002, 6),
                        "lon": points[near].lon,
                        "tags": {key: "town" if name == "settlement" else values[0], "name": what},
                    }
                    for n, what in enumerate(named)
                ]
            body = json.dumps(
                {
                    "version": 0.6,
                    "generator": "scripts/testing/dry_run.py, synthetic",
                    "osm3s": {"timestamp_osm_base": SYNTHETIC_AT},
                    "elements": elements,
                }
            )
            attempt = {
                "status": 200,
                "body": body,
                "fetched_at": SYNTHETIC_AT,
                "content_type": "application/json",
            }
            document = recording(
                "overpass",
                query.query,
                [attempt] * (1 if elements else 2),
                SYNTHETIC_AT,
                f"synthetic: one place per group every {every_km:g} km (scripts/testing/dry_run.py)",
            )
            path = out / recording_name("overpass", query.query)
            path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
            written += 1
    return written


def lookup_recordings(track: Path, entry: dict, out: Path) -> None:
    """The answers a lookup of ``entry``'s name meets: its article, or the map's one object.

    The place is about 450 m off the track. Beside an article the map names
    another thing, as it does on a real one.
    """
    points = load_track(track).points
    index = TrackIndex(points)
    at = min(range(len(points)), key=lambda i: abs(index.distances_m[i] - entry["at_km"] * 1000))
    where = {"lat": round(points[at].lat + 0.004, 6), "lon": round(points[at].lon, 6)}
    pages: dict[str, Any] = {}
    element = {"type": "node", "id": 900_000 + at, **where, "tags": entry.get("tags") or {}}
    if entry.get("article"):
        page = {"pageid": entry["article"], "title": entry["name"], "coordinates": [where]}
        pages = {"query": {"pages": {str(entry["article"]): {**page, "index": 1}}}}
        (article,) = article_places(pages, "en", index)
        query = around_query(article)
        element["tags"] = {"natural": "cliff", "name": "A name the map has beside it"}
    else:
        boxes = track_segments(points, index.distances_m, LOOKUP_REACH_M, DEFAULT_SEGMENT_KM)
        query = name_query(entry["name"], [segment.box for segment in boxes])
        element["tags"] = {**element["tags"], "name": entry["name"]}
    for service, key, body in (
        ("prefetch", search_url("en", entry["name"]), pages),
        ("overpass", query, {"version": 0.6, "elements": [element]}),
    ):
        attempt = {
            "status": 200,
            "body": json.dumps(body, ensure_ascii=False),
            "fetched_at": SYNTHETIC_AT,
            "content_type": "application/json",
        }
        made = "synthetic: a place looked up by name (scripts/testing/dry_run.py)"
        document = recording(service, key, [attempt], SYNTHETIC_AT, made)
        (out / recording_name(service, key)).write_text(
            json.dumps(document, ensure_ascii=False), encoding="utf-8"
        )


# --- the chain -----------------------------------------------------------------------


class Chain:
    """One case's calls into a fresh run, each step's envelope kept."""

    def __init__(self, case: str, work: Path):
        self.case = case
        self.work = work
        self.steps: list[dict[str, Any]] = []
        self.run: str | None = None
        self.stopped: dict | None = None

    def call(self, *argv: str, input: str | None = None, recordings: str | None = None) -> dict:
        out = io.StringIO()
        before = os.environ.pop(ENVIRONMENT, None)
        if recordings:
            os.environ[ENVIRONMENT] = recordings
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                try:
                    cli_main([*argv, *(["--run", self.run] if self.run else [])], full=True)
                except SystemExit:
                    pass
                except Exception as exc:  # noqa: BLE001 - a traceback is a step, not the end
                    crashed = f"{type(exc).__name__}: {exc}"
                    out = io.StringIO(json.dumps(_crashed(argv[0], crashed)))
        finally:
            os.environ.pop(ENVIRONMENT, None)
            if before is not None:
                os.environ[ENVIRONMENT] = before
        envelope = json.loads(out.getvalue())
        self.steps.append(
            {
                "seq": len(self.steps) + 1,
                "command": argv[0],
                "input": input,
                "argv": list(argv),
                "status": envelope["status"],
                "codes": [
                    [issue["code"], issue["severity"]] for issue in envelope.get("issues") or []
                ],
                "message": envelope["message"],
                "envelope": envelope,
            }
        )
        return envelope

    def write(self, relative: str, value: Any) -> str:
        path = Path(self.run) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
        return str(path)

    def stop(self, envelope: dict) -> bool:
        if envelope["status"] == "error":
            self.stopped = {"seq": len(self.steps), "command": envelope["command"]}
            return True
        return False


def _crashed(command: str, message: str) -> dict:
    """The step a command that raised is recorded as: status `crash`, one error naming it."""
    issue = {"code": "crash", "severity": "error", "message": message}
    return {"command": command, "status": "crash", "message": message, "issues": [issue]}


def _breaks(variant: dict, day: int) -> list[dict]:
    return [stop for stop in variant["days"][day - 1]["stops"] if stop.get("break_id")]


def _adjustment(entry: dict, variant: dict, queried: dict[str, dict]) -> dict:
    """A case's adjust entry as `adjust-variant` reads it (the module's docstring)."""
    reason = {"reason": "Dry run: the case's adjustment."}
    if "break_id" in entry:
        return {**reason, **entry}
    stop = _breaks(variant, entry["day"])[entry["break"]]
    if entry["action"] == "move":
        at_km = round(stop["at_km"] + entry["by_km"], 3)
        return {"break_id": stop["break_id"], "action": "move", "at_km": at_km, **reason}
    place = queried[stop["break_id"]]["data"]["places"][0]
    return {
        "break_id": stop["break_id"],
        "action": entry["action"],
        "osm_type": place["osm_type"],
        "osm_id": place["osm_id"],
        **reason,
    }


def _fit_draft(entry: dict, variant: dict) -> dict:
    """A case's fit entry as `fit-stops` reads it: one stop at a kilometre of its day."""
    day = variant["days"][entry["day"] - 1]
    at_km = (
        _breaks(variant, entry["day"])[entry.get("break", 0)]["at_km"]
        if entry["at"] == "break"
        else day[f"{entry['at']}_km"]
    )
    stop = {"at_km": at_km, "minutes": entry.get("minutes", 10), "name": "Dry-run stop"}
    return {"day": entry["day"], "stops": [stop]}


def run_case(spec: dict, case: dict, work: Path, discovery: dict) -> Chain:
    """The chain for one case; ``discovery`` says how its pass is answered."""
    chain = Chain(case["id"], work)
    track = spec["track"]
    request = patched(json.loads((REPO / spec["request"]).read_text("utf-8")), case.get("request"))
    request.pop("notes", None)
    created = chain.call("new-run", "--track", track, "--runs-dir", str(work / "runs"))
    chain.run = created["data"]["path"]
    chain.call("inspect-route", track)
    record = chain.write("input/request-record-draft.json", request_record(request))
    if chain.stop(chain.call("save-request", record, input=record)):
        return chain
    if discovery.get("synthetic") is not None:
        recordings = str(work / "recordings")
        synthetic_recordings(
            REPO / track,
            request,
            Path(recordings),
            float(discovery["synthetic"]),
            case.get("dense"),
        )
        # What is recorded is exact (D-24).
        found = chain.call(
            "find-places-along-route", track, "--query-form", "exact", recordings=recordings
        )
    elif discovery.get("live"):
        found = chain.call("find-places-along-route", track, "--no-cache")
    else:
        found = chain.call(
            "find-places-along-route",
            track,
            "--query-form",
            "exact",
            recordings=discovery["recordings"],
        )
    if chain.stop(found):
        return chain
    for entry in case.get("look_up") or []:
        lookup_recordings(REPO / track, entry, Path(recordings))
        looked_up = chain.call("look-up-place", "--name", entry["name"], recordings=recordings)
        if chain.stop(looked_up):
            return chain
    readings = chain.write("stops/readings.json", {"readings": case.get("readings") or []})
    if chain.stop(chain.call("resolve-stops", readings, input=readings)):
        return chain
    proposed = chain.call("propose-stages")
    if chain.stop(proposed):
        return chain
    if not proposed["data"]["variants"] and proposed["data"].get("outline"):
        proposed = pin_outline(chain, proposed, request, case.get("readings") or [])
        if proposed is None or chain.stop(proposed):
            return chain
    variants = proposed["data"]["variants"]
    variant = next((v for v in variants if v["meets_hard_limits"]), variants[0])
    selection = chain.write(
        "stages/selection-draft.json",
        {
            "variant_id": variant["variant_id"],
            "reason": "Dry run: the first variant that meets every hard limit, else the first.",
        },
    )
    selected = chain.call("select-variant", selection, input=selection)
    if chain.stop(selected):
        return chain
    if case.get("change") is not None:
        path = chain.write("input/change-draft.json", case["change"])
        changed = chain.call("apply-change", path, input=path)
        if chain.stop(changed):
            return chain
        if changed["data"]["stopped"]:
            chain.stopped = {"seq": len(chain.steps), "command": changed["command"]}
            return chain
        selected = {"data": changed["data"]["selection"]}
        variant = next(
            v
            for v in changed["data"]["proposal"]["variants"]
            if v["variant_id"] == selected["data"]["variant_id"]
        )
    queried = {}
    for day in variant["days"]:
        for stop in day["stops"]:
            if stop.get("break_id"):
                queried[stop["break_id"]] = chain.call("query-break", "--break", stop["break_id"])
    if case.get("adjust"):
        adjustments = [_adjustment(entry, variant, queried) for entry in case["adjust"]]
        path = chain.write("stages/adjustment-draft.json", {"adjustments": adjustments})
        chain.call("adjust-variant", path, input=path)
    for number, entry in enumerate(case.get("fit") or [], start=1):
        path = chain.write(f"stages/fit-{number}-draft.json", _fit_draft(entry, variant))
        chain.call("fit-stops", path, input=path)
    days = len(variant["days"])
    if case.get("research"):
        # Research ranks each day it plans; ranking again would revise what it read.
        research(chain, days, case["research"], case.get("again"))
    else:
        for day in range(1, days + 1):
            chain.call("rank-candidates", "--day", str(day))
    plan_draft: dict[str, Any] = {
        "title": f"Dry run {spec['id']}, {case['id']}",
        "assumptions": [ASSUMPTION],
    }
    if case.get("checklist") == "shown":
        plan_draft["verification_tasks"] = [
            {"day": day, "stop": name, "text": "Dry run: a stop named as the day view shows it."}
            for day, name in shown_stops(selected["data"].get("day_view") or "")
        ]
    draft = chain.write("plans/plan-draft.json", plan_draft)
    judgements = []
    for day in range(1, days + 1):
        judgements += [
            "--judgement",
            chain.write(
                f"plans/day-{day}-judgement.json",
                {"boundary_reason": "Dry run: the selected variant's boundary."},
            ),
        ]
    saved = chain.call("save-plan", draft, *judgements, input=draft)
    if chain.stop(saved):
        return chain
    chain.call("validate-plan", saved["data"]["path"])
    chain.call("export-days", track)
    if case.get("prose") is not None:
        prose = {"plan_version": saved["data"]["version"], **case["prose"]}
        path = chain.write("report/report-prose-draft.json", prose)
        chain.call("save-report", "--prose", path, input=path)
    else:
        chain.call("save-report")
    return chain


_DAY_HEADING = re.compile(r"^\*\*Day (\d+)\*\*")
_PART_MARK = re.compile(r"(?:\s*\*\((?:(?:before|after) the ride|\d+ places?)\)\*)+$")


def shown_stops(view: str) -> list[tuple[int, str]]:
    """Each numbered stop row of a day view, by day, its *Stop* cell without the part's mark."""
    found, day, column = [], None, None
    for line in view.splitlines():
        heading = _DAY_HEADING.match(line)
        if heading:
            day, column = int(heading.group(1)), None
            continue
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if "Stop" in cells:
            column = cells.index("Stop")
        elif day is not None and column is not None and cells[0].isdigit():
            found.append((day, _PART_MARK.sub("", cells[column])))
    return found


def pin_outline(chain: Chain, proposed: dict, request: dict, readings: list) -> dict | None:
    """The rider pins the outline's starting split, and the days are proposed in full (D-103).

    The first line meeting every hard limit, else the first: each night the
    starting split chose -- one the rider pinned already stays -- a locked
    line in a correction, the area's town where it holds one, else its
    kilometre, read as a day's end; then proposed again.
    """
    data = proposed["data"]
    lines = data["outline"]
    line = next((row for row in lines if row["meets_hard_limits"]), lines[0])
    areas = data["outline_areas"]
    pins = []
    for day, row in enumerate(line["days"][:-1], start=1):
        if line["night_sources"][day - 1] == "pinned":
            continue
        area = areas[row["night"]]
        if area["named_by"] == "inside":
            pins.append((f"Day {day} ends in {area['label']}", day, {"settlement": area["label"]}))
        else:
            km = area["night_km"]
            pins.append((f"Day {day} ends at km {km:g}", day, {"at_km": km}))
    locked = [*(request.get("locked_decisions") or []), *(text for text, _, _ in pins)]
    amendment = chain.write(
        "input/request-amendment-pins.json",
        {
            "request": {"locked_decisions": locked},
            "quotes": {
                "locked_decisions": {
                    text: [f"Dry run: the rider pins the outline's starting split, {text}."]
                    for text, _, _ in pins
                }
            },
        },
    )
    if chain.stop(chain.call("save-request", "--amend", amendment, input=amendment)):
        return None
    pinned = chain.write(
        "stops/readings-pinned.json",
        {
            "readings": [
                *readings,
                *(
                    {"candidate_id": candidate_id("locked_decisions", text), "day": day, **place}
                    for text, day, place in pins
                ),
            ]
        },
    )
    if chain.stop(chain.call("resolve-stops", pinned, input=pinned)):
        return None
    return chain.call("propose-stages")


def _rank_day(chain: Chain, day: int) -> str | None:
    """One day ranked; the ranking's path, None where it was refused."""
    ranked = chain.call("rank-candidates", "--day", str(day))
    return None if ranked["status"] == "error" else ranked["data"]["days"][0]["path"]


def _plan_day(
    chain: Chain,
    day: int,
    ranked: str | None = None,
    places: Sequence[int] | None = None,
    name: str = "",
) -> dict | None:
    """A research plan of the day's ranking's first candidates per topic, ranked first
    unless ``ranked`` is the day's ranking already made; ``places`` the ranks to take
    instead, 1 the first, and ``name`` what tells this plan's draft from another's."""
    ranked = ranked or _rank_day(chain, day)
    if ranked is None:
        return None
    ranking = json.loads(Path(ranked).read_text("utf-8"))
    topics = []
    for topic in ranking["topics"]:
        name, depth, claims = TOPICS[topic["worker"]]
        ranked_places = sorted(
            (p for p in topic["places"] if p.get("cut") is None and p.get("rank")),
            key=lambda p: p["rank"],
        )
        topics.append(
            {
                "name": name,
                "worker": topic["worker"],
                "depth": depth,
                "claims": claims,
                "candidates": [
                    {"osm_type": p["osm_type"], "osm_id": p["osm_id"]}
                    for p in (
                        [ranked_places[r - 1] for r in places if r <= len(ranked_places)]
                        if places
                        else ranked_places[:CANDIDATES_PER_TOPIC]
                    )
                ],
            }
        )
    draft = chain.write(
        f"workers/research-plan-draft-day-{day}{name}.json",
        {
            "day": day,
            "from_km": ranking["from_km"],
            "to_km": ranking["to_km"],
            "topics": topics,
        },
    )
    saved = chain.call("save-research-plan", draft, "--no-prefetch", input=draft)
    return None if saved["status"] == "error" else saved


def _answer(chain: Chain, day: int, saved: dict | None, named: bool = True, name: str = "") -> None:
    """Every brief of one saved research plan answered with an empty result naming it,
    or naming no brief where ``named`` is false; ``name`` tells its file from another's."""
    for brief in (saved or {}).get("data", {}).get("briefs") or []:
        path = brief["path"] if isinstance(brief, dict) else brief
        worker = json.loads(Path(path).read_text("utf-8"))["worker"]
        result = chain.write(
            f"workers/inbox/{worker}-day-{day}{name}.json",
            {
                "worker": worker,
                "task": "Dry run: no worker ran, so nothing was researched.",
                "candidates": [],
                "retrievals_spent": 1,
                "brief": path if named else None,
                "uncertainties": ["Dry run: no worker ran."],
            },
        )
        chain.call("save-worker-result", result, input=result)


def research(chain: Chain, days: int, order: str, again: dict | None = None) -> None:
    """Research in ``order``, then the merge; ``again`` is `day-again`'s second plan."""
    if order == "day-by-day":
        for day in range(1, days + 1):
            _answer(chain, day, _plan_day(chain, day))
    elif order == "staged":
        saved = [_plan_day(chain, day) for day in range(1, days + 1)]
        for day, plan in enumerate(saved, start=1):
            _answer(chain, day, plan)
    elif order == "day-open":
        _answer(chain, 1, _plan_day(chain, 1))
        _plan_day(chain, 2)
    elif order == "day-loop":
        # D-106: every day ranked once the split is pinned, then day by day its
        # plan, its results and a merge, the next day not waiting on the last.
        rankings = [_rank_day(chain, day) for day in range(1, days + 1)]
        for day, ranked in enumerate(rankings, start=1):
            if ranked is not None:
                _answer(chain, day, _plan_day(chain, day, ranked))
                chain.call("merge-research")
    elif order == "day-again":
        # D-71: a second plan of day 1 for the same workers, saved before either is
        # answered; it replaces the first only where it lists one of its places again.
        ranked = _rank_day(chain, 1)
        if ranked is not None:
            first = _plan_day(chain, 1, ranked)
            second = _plan_day(chain, 1, ranked, again["places"], name="-again")
            _answer(chain, 1, first, named=again["first_brief"] == "named")
            _answer(chain, 1, second, name="-again")
    else:
        _answer(chain, days, _plan_day(chain, days))
    chain.call("merge-research")


# --- the figures ---------------------------------------------------------------------


def _figure(value: Any, exercised: bool | None, note: str) -> dict:
    return {"value": value, "exercised": exercised, "note": note}


def _steps_of(chain: Chain, command: str) -> list[dict]:
    return [step for step in chain.steps if step["command"] == command]


def _issue(chain: Chain, command: str, code: str) -> list[dict]:
    return [
        issue
        for step in _steps_of(chain, command)
        for issue in step["envelope"].get("issues") or []
        if issue["code"] == code
    ]


def feasible_splits(run: grade_run.Run, track: Path) -> dict | None:
    """Every split over the permitted day ends put through the proposal's own day assessment.

    Each day is assessed against its own start and the request's limits, with
    the rider's stops, as ``stage.proposal.build_variant`` assesses a variant; a split is
    feasible where no day breaks a hard limit. None for a single day.
    """
    record_row, bins_row = run.newest("request-record"), run.newest("route-bins")
    if record_row is None or bins_row is None:
        return None
    request = RequestRecord.model_validate(run.json(record_row["path"])).request
    if request.days is None or request.days < 2:
        return None
    places_row = run.newest("places")
    overnight, discovered_places = [], []
    if places_row is not None:
        discovered = read_discovered(open_run(str(run.path)), run.path / places_row["path"])
        overnight = [p for p in discovered.places if p.category == "overnight"]
        discovered_places = discovered.places
    candidates_row = run.newest("stop-candidates")
    candidates = (
        list(StopCandidates.model_validate(run.json(candidates_row["path"])).stops)
        if candidates_row
        else []
    )
    pacing = trip_pacing(request)
    view = route_view(run.json(bins_row["path"]).get("bins") or [], pacing.speed, overnight)
    ends = day_ends(view, overnight_areas(view, discovered_places))
    feasible, total, first = 0, 0, None
    for split in itertools.combinations([index for index, _ in ends], request.days - 1):
        total += 1
        variant = build_variant(view, ends, split, request, pacing, candidates)
        if variant.meets_hard_limits:
            feasible += 1
            if first is None:
                first = [day.end_km for day in variant.days[:-1]]
    return {"days": request.days, "splits": total, "feasible": feasible, "first_feasible": first}


def figures(chain: Chain, spec: dict) -> dict[str, dict]:
    """Per figure, its value on this case's run and whether the run exercised it."""
    run = grade_run.Run(Path(chain.run))
    out: dict[str, dict] = {}
    track = REPO / spec["track"]
    points = load_track(track).points

    ascent = {f"{t:g}": round(elevation_stats(points, t).ascent_m, 1) for t in ASCENT_THRESHOLDS_M}
    out["ascent_threshold_m"] = _figure(
        ascent,
        len(set(ascent.values())) > 1,
        "A-06: the route's ascent with no threshold, at 1 m and at 3 m (the default).",
    )
    gaps = _issue(chain, "inspect-route", "large_point_gaps")
    detail = gaps[0]["detail"] if gaps else {}
    out["gap_threshold_m"] = _figure(
        {
            "count": detail.get("count", 0),
            "largest_km": round(detail.get("largest_gap_m", 0) / 1000, 1),
        },
        bool(gaps),
        "DEFAULT_GAP_THRESHOLD_M: point pairs farther apart than 500 m, straight lines.",
    )

    places_row = run.newest("places")
    if places_row is None:
        return out
    survey = run.json(places_row["path"])
    chunks: dict[str, int] = {}
    for row in run.of_kind("query"):
        name = (row.get("parameters") or {}).get("category")
        if name:
            chunks[name] = chunks.get(name, 0) + 1
    categories = survey.get("categories") or {}
    failed = sorted(n for n, c in categories.items() if c.get("status") == "failed")
    out["query_budget"] = _figure(
        {"budget": DEFAULT_QUERY_BUDGET, "chunks": dict(sorted(chunks.items())), "failed": failed},
        any(n > 1 for n in chunks.values()),
        "DEFAULT_QUERY_BUDGET: the requests each category took, and any it gave up on.",
    )
    warned = [
        {
            "category": issue["detail"]["category"],
            "from_km": issue["detail"]["from_km"],
            "to_km": issue["detail"]["to_km"],
            "length_km": issue["detail"]["length_km"],
        }
        for issue in _issue(chain, "find-places-along-route", "long_service_gap")
    ]
    out["gap_warning_km"] = _figure(
        {
            "km": survey.get("gap_warning_km"),
            "warned": warned,
            "warned_categories": sorted({w["category"] for w in warned}),
        },
        bool(warned),
        "DEFAULT_GAP_WARNING_KM: each stretch longer than it with nothing of a category.",
    )
    found = next(
        (
            s["envelope"]["data"]
            for s in _steps_of(chain, "find-places-along-route")
            if s["envelope"]["data"]
        ),
        {},
    )
    rows = run.newest("route-bins")
    out["bins"] = _figure(
        {
            "places_bin_km": found.get("bin_km"),
            "places_bins": len(found.get("bins") or []),
            "route_rows": len(run.json(rows["path"]).get("bins") or []) if rows else None,
        },
        True,
        "The 15 km places bins and the 1 km route rows.",
    )

    stages_row = run.newest("stage-proposal") or run.newest("stages")
    if stages_row is None:
        return out
    proposal = run.json(stages_row["path"])
    variants = proposal.get("variants") or []
    out["day_counts"] = _figure(
        {
            "requested": _requested_days(run),
            "ruled_out": proposal.get("counts_ruled_out"),
            "offered": proposal.get("day_counts"),
            "max_day_counts": MAX_DAY_COUNTS,
            "areas": [[a["from_km"], a["to_km"]] for a in proposal.get("areas") or []],
            "variants": [
                {
                    "id": v["variant_id"],
                    "ends_km": [d["end_km"] for d in v["days"][:-1]],
                    "meets_hard_limits": v["meets_hard_limits"],
                }
                for v in variants
            ],
        },
        any(len(v["days"]) > 1 for v in variants),
        "The day counts offered and each variant's split: the starting split the rider "
        "pinned, its nights the outline's or the rider's own.",
    )
    splits = {tuple(v["ends_km"]) for v in out["day_counts"]["value"]["variants"]}
    out["day_counts"]["value"]["distinct_splits"] = len(splits)
    feasible = feasible_splits(run, track)
    if feasible is not None:
        compliant = [
            v for v in variants if v["meets_hard_limits"] and v["day_count"] == feasible["days"]
        ]
        out["feasible_splits"] = _figure(
            {**feasible, "compliant_variants": len(compliant)},
            True,
            "Every split over the permitted day ends, each day assessed as a variant's is: "
            "how many meet every hard limit, against the variants offered that do.",
        )
    windows = proposal.get("windows") or []
    moves = sum(
        1
        for variant in variants[:1]
        for day in variant["days"]
        for stop in day["stops"]
        for alt in stop.get("alternatives") or []
        if alt.get("span")
    )
    out["windows"] = _figure(
        {
            "windows": len(windows),
            "starts_km": sorted({round(w["from_km"]) for w in windows}),
            "breaks_with_a_window_to_move_to": moves,
        },
        False,
        "A-16's windows: proposed and offered as moves; only an adjustment reads them, and a "
        "dry run adjusts nothing.",
    )
    pacing = proposal.get("pacing") or {}
    out["buffer_h"] = _figure(
        pacing.get("buffer_h", (pacing.get("buffer") or {}).get("buffer_h")),
        True,
        "DEFAULT_BUFFER_H: the request holds no buffer, so the default is what is read.",
    )

    breaks = [
        step["envelope"]["data"]
        for step in _steps_of(chain, "query-break")
        if step["status"] != "error"
    ]
    chose = 0
    for item in breaks:
        listed = item.get("places") or []
        current = next((p for p in listed if p.get("current")), None)
        nearest = min(listed, key=lambda p: p.get("detour_min") or 0.0, default=None)
        if (
            current is not None
            and nearest is not None
            and (current.get("detour_min") or 0.0) > (nearest.get("detour_min") or 0.0)
        ):
            chose += 1
    out["weights"] = _figure(
        {
            "breaks": len(breaks),
            "with_a_choice": sum(
                1 for b in breaks if ((b.get("counts") or {}).get("in_reach") or 0) >= 2
            ),
            "weight_over_nearest": chose,
        },
        chose > 0,
        "D-87's weight per purpose: breaks with two places in reach, and those whose place "
        "is not the nearest in reach, which only a weight decides.",
    )
    selected = next(
        (v for v in variants if v["variant_id"] == _selected(run)),
        variants[0] if variants else None,
    )
    if selected is not None:
        out["stop_budget"] = _figure(
            [
                {
                    "day": d["day"],
                    "stops": len(d["stops"]),
                    "meals": sum(1 for s in d["stops"] if s.get("kind") == "meal"),
                    "first_stop_km": min((s["at_km"] for s in d["stops"]), default=None),
                    "minutes_origin": sorted({s.get("minutes_origin") or "-" for s in d["stops"]}),
                }
                for d in selected["days"]
            ],
            True,
            "A-12's breaks and meal on the selected variant: how many, where the first falls.",
        )

    plans = run.of_kind("research-plan")
    if _steps_of(chain, "save-research-plan"):
        out["research_cap"] = _figure(
            {
                "allocated": [
                    {
                        "day": run.json(r["path"])["day"],
                        "quotas": {
                            t["name"]: t.get("retrieval_quota")
                            for t in run.json(r["path"])["topics"]
                        },
                    }
                    for r in plans
                ],
                "refused": [
                    [code for code, severity in step["codes"] if severity == "error"]
                    for step in _steps_of(chain, "save-research-plan")
                    if step["status"] == "error"
                ],
            },
            True,
            "A-17's cap of 40 and quotas, per research plan saved.",
        )
    return out


def _requested_days(run: grade_run.Run) -> int | None:
    row = run.newest("request-record")
    return None if row is None else run.json(row["path"])["request"].get("days")


def _selected(run: grade_run.Run) -> str | None:
    row = run.newest("selection")
    return None if row is None else run.json(row["path"]).get("variant_id")


# --- over the cases ------------------------------------------------------------------


def gaps(chains: list[Chain], by_the_script: dict[str, str]) -> dict[str, list[dict]]:
    """Each warning or refusal, by command and code, with the first case and input."""
    found: dict[tuple[str, str], dict] = {}
    for chain in chains:
        for step in chain.steps:
            for code, severity in step["codes"]:
                if severity not in ("warning", "error"):
                    continue
                key = (step["command"], code)
                if key not in found:
                    issue = next(i for i in step["envelope"]["issues"] if i["code"] == code)
                    found[key] = {
                        "command": step["command"],
                        "code": code,
                        "severity": severity,
                        "cases": [],
                        "first": {
                            "case": chain.case,
                            "seq": step["seq"],
                            "input": _short(step["input"], chain.run)
                            or " ".join(_short(a, chain.run) for a in step["argv"]),
                            "message": issue["message"][:300],
                        },
                    }
                if chain.case not in found[key]["cases"]:
                    found[key]["cases"].append(chain.case)
    rows = sorted(found.values(), key=lambda r: (r["command"], r["code"]))
    return {
        "found": [r for r in rows if r["code"] not in by_the_script],
        "by_the_script": [
            {**r, "why": by_the_script[r["code"]]} for r in rows if r["code"] in by_the_script
        ],
    }


def _short(path: str | None, run: str | None) -> str | None:
    """A path inside the run, relative to it; anything else as it is."""
    if path is None or run is None or not path.startswith(run):
        return path
    return os.path.relpath(path, run)


def judged(spec: dict, cases: dict[str, dict]) -> list[dict]:
    """Each figure the file's ``judged`` names, against the value its earlier judgement had.

    An entry is ``{"case", "figure", "path", "value"}``: equal; with
    ``"within"``, each number of a mapping within that much of its own; or
    ``"contains"`` in place of ``value``, a list holding each item named.
    """
    out = []
    for entry in spec.get("judged") or []:
        figure = cases.get(entry["case"], {}).get("figures", {}).get(entry["figure"])
        found: Any = figure["value"] if figure else "<absent>"
        for part in (entry.get("path") or "").split(".") if entry.get("path") else []:
            found = found.get(part, "<absent>") if isinstance(found, dict) else "<absent>"
        if "contains" in entry:
            agrees = isinstance(found, list) and all(i in found for i in entry["contains"])
            wanted = {"contains": entry["contains"]}
        elif "within" in entry:
            agrees = (
                isinstance(found, dict)
                and set(found) == set(entry["value"])
                and all(abs(found[k] - v) <= entry["within"] for k, v in entry["value"].items())
            )
            wanted = {"value": entry["value"], "within": entry["within"]}
        else:
            agrees = found == entry["value"]
            wanted = entry["value"]
        out.append(
            {
                "figure": entry["figure"] + (f".{entry['path']}" if entry.get("path") else ""),
                "judged": wanted,
                "found": found,
                "agrees": agrees,
                "why": entry.get("why"),
            }
        )
    return out


def dry_run(
    spec: dict,
    work: Path,
    *,
    live: bool = False,
    keep: Path | None = None,
    only: list[str] | None = None,
) -> dict:
    """Every case of ``spec`` run in ``work``, its figures, the gaps and the judged figures."""
    discovery = dict(spec["discovery"])
    if discovery.get("recordings"):
        merged = work / "recordings"
        merged.mkdir(parents=True, exist_ok=True)
        for folder in discovery["recordings"]:
            for path in (REPO / folder).glob("*.json"):
                shutil.copy(path, merged / path.name)
        discovery = {"recordings": str(merged)}
    if live:
        discovery = {"live": True}
    chains, cases = [], {}
    with contextlib.chdir(REPO):
        for case in spec["cases"]:
            if only and case["id"] not in only:
                continue
            chain = run_case(spec, case, work / case["id"], discovery)
            if discovery.get("live"):
                # Live once: the first case's answers are what every later one reads.
                keep = keep or work / "kept"
                with contextlib.redirect_stdout(io.StringIO()):
                    record_responses.main([chain.run, "--out", str(keep)])
                discovery = {"recordings": str(keep)}
            chains.append(chain)
            graded = (
                grade_run.grade(Path(chain.run), "driven")
                if grade_run.Run(Path(chain.run)).plan()
                else []
            )
            cases[case["id"]] = {
                "run": chain.run,
                "observe": case.get("observe"),
                "stopped": chain.stopped,
                "steps": [
                    {k: v for k, v in step.items() if k != "envelope"} for step in chain.steps
                ],
                "figures": figures(chain, spec),
                "properties": {o.property: [o.outcome, o.message] for o in graded},
            }
    return {
        "id": spec["id"],
        "cases": cases,
        "gaps": gaps(chains, spec.get("by_the_script") or {}),
        "judged": judged(spec, cases),
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path, help="The dry-run file.")
    parser.add_argument(
        "--work", type=Path, default=None, help="Where to run (default: temporary)."
    )
    parser.add_argument(
        "--live", action="store_true", help="Query the endpoint for the first case's discovery."
    )
    parser.add_argument(
        "--keep", type=Path, default=None, help="With --live: where its recordings are kept."
    )
    parser.add_argument("--case", action="append", default=None, help="Run only this case.")
    parser.add_argument("--json", action="store_true", help="The whole report, steps included.")
    args = parser.parse_args(argv)
    work = args.work or Path(tempfile.mkdtemp(prefix="dry-run-"))
    try:
        spec = load(args.file)
        report = dry_run(spec, work, live=args.live, keep=args.keep, only=args.case)
    except (OSError, ValueError, KeyError) as error:
        print(f"dry_run: {error!r}", file=sys.stderr)
        return 1
    if not args.json:
        for case in report["cases"].values():
            del case["steps"]
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if all(j["agrees"] for j in report["judged"]) else 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
