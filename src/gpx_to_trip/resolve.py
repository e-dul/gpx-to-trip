"""§3.1: what the rider named, resolved against one discovery pass (D-55).

The agent reads each request line -- the name, the kilometre the rider gave,
the category -- and this module matches only that reading. Equality once
folded settles a match; anything that needs judgement comes back unresolved
with the options it considered, because procedure §3.1 leaves a doubtful match
to the rider. A revision records the choice afterwards and runs the same
structural checks, never the match rule, whose point is that it does not
choose.

Pure: the request, the readings and the pass's places come in as values, and
the command line resolves which documents they were.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from gpx_to_trip.constants.pacing import AREA_STRETCH_H, DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.places import LABEL_CATEGORIES, SETTLEMENT_RADIUS_M
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stops import (
    STOP_LINE_FIELDS,
    ConsideredPlace,
    LineReading,
    NameTag,
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
    StopResolution,
    StopSpan,
    UnresolvedResolution,
    candidate_id,
)
from gpx_to_trip.place_rules import priority_rank
from gpx_to_trip.result import Issue, Refusal
from gpx_to_trip.settlements import distance_m
from gpx_to_trip.types.places import Place
from gpx_to_trip.utils.geo import Point, haversine_m
from gpx_to_trip.utils.text import fold

__all__ = [
    "MAX_ALTERNATIVES",
    "Resolution",
    "check_candidate",
    "check_candidates",
    "minutes_source_issues",
    "named_by_research",
    "parse_place_ref",
    "read_lines",
    "resolve_stops",
    "revise_candidates",
    "revised_ids",
    "settled",
    "settled_outcome",
    "stop_lines",
]


# The alternative-name tags a match is compared with, in the order they are
# tried after discovery's own label. `survey.KEPT_TAGS` retains all three.
_NAME_TAGS: tuple[NameTag, ...] = ("alt_name", "official_name", "short_name")

# How many options an unresolved line carries; the total is reported beside
# them, and what was cut is counted by stretch in the reason. The first figure
# was 5; a recorded run cut twenty of 26 matches, so it grew as a compromise against the
# document's size (owner, 2026-11-14).
MAX_ALTERNATIVES = 10

# Where the line gives no kilometre the options are ordered by their offset
# from the track, which says less about which one is meant than a kilometre
# does, so fewer are listed and the stretch counts carry the rest.
MAX_ALTERNATIVES_WITHOUT_KM = 5

# The width of a stretch the options left out are counted by.
LEFT_OUT_STRETCH_KM = 10.0

# A word shorter than this is a preposition or an initial, and sharing one is
# not a partial match (*w*, *na*, *St*).
_MIN_WORD_CHARS = 3


def _words(folded: str) -> set[str]:
    return {word for word in re.findall(r"[^\W_]+", folded) if len(word) >= _MIN_WORD_CHARS}


def _names(place: Place) -> Iterable[tuple[NameTag, str]]:
    """Every name the place answers to, folded, with the tag it came from."""
    if place.name:
        yield "name", fold(place.name)
    for tag in _NAME_TAGS:
        # OpenStreetMap separates several values of one key with a semicolon.
        for value in (place.tags.get(tag) or "").split(";"):
            if value.strip():
                yield tag, fold(value)


def _key(place: Place) -> tuple[str, int]:
    return (place.osm_type, place.osm_id)


@dataclass(frozen=True)
class Resolution:
    """The candidates a call produced and what it found wrong with them.

    Empty candidates with an error among the issues means the call is refused
    and nothing should be written.
    """

    candidates: list[StopCandidate]
    issues: list[Issue] = field(default_factory=list)
    # The candidates whose decided outcome in the run's previous version this
    # call kept, by id (D-55).
    carried: list[str] = field(default_factory=list)

    @property
    def refused(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    def counts(self) -> dict[str, int]:
        counts = {"place": 0, "position": 0, "unresolved": 0}
        for candidate in self.candidates:
            counts[candidate.outcome.resolution] += 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        return {
            "counts": self.counts(),
            "carried": list(self.carried),
            "candidates": [c.model_dump(mode="json") for c in self.candidates],
        }


# --- the match ---------------------------------------------------------------


def _considered(place: Place, at_km: float | None, rejected_because: str) -> ConsideredPlace:
    return ConsideredPlace(
        osm_type=place.osm_type,
        osm_id=place.osm_id,
        category=place.category,
        name=place.name,
        at_km=round(place.at_km, 3),
        offset_m=round(place.offset_m, 1),
        distance_from_implied_km=None if at_km is None else round(abs(place.at_km - at_km), 3),
        rejected_because=rejected_because,
    )


@dataclass(frozen=True)
class _Options:
    """The options as offered, and what the list says about the ones it left out."""

    listed: list[ConsideredPlace]
    # Every option that qualified, listed or not.
    total: int
    # The named options past the cut, by stretch, as a sentence for a reason.
    left_out: str = ""
    # The unnamed options counted rather than listed; None where none was.
    unnamed: int | None = None

    @property
    def unnamed_sentence(self) -> str:
        return f" {self.unnamed} unnamed are counted, not listed." if self.unnamed else ""


def _ordered(
    options: Sequence[tuple[Place, str]],
    at_km: float | None,
    priority: Sequence[str],
    *,
    by_offset: bool = False,
) -> _Options:
    """The options as offered, by one rule for every list (D-55).

    Where a kilometre orders them -- the rider's -- nearest it first. Where
    none does -- no kilometre given, or the places in a town (``by_offset``)
    -- the categories the rider prioritised (D-53), then nearest the track,
    and only the named ones are listed: an unnamed place gives a rider nothing
    to choose by, so it is counted. Ties go along the route, then by name.
    ``at_km`` is still what each option's distance is measured from.

    ``interest_categories`` only orders. Nothing here turns an option into a
    match. The options left out past the cut are counted by stretch of the
    route, so a cluster past it is visible without the places file.
    """
    unique: dict[tuple[str, int, str], tuple[Place, str]] = {}
    for place, why in options:
        unique.setdefault(place.key, (place, why))
    by_offset = by_offset or at_km is None
    ordered = sorted(
        unique.values(),
        key=lambda item: (
            0.0 if by_offset or at_km is None else abs(item[0].at_km - at_km),
            priority_rank(item[0].category, priority, item[0].tags),
            item[0].offset_m if by_offset else 0.0,
            item[0].at_km,
            item[0].name or "",
        ),
    )
    unnamed = None
    if by_offset:
        named = [item for item in ordered if item[0].name]
        unnamed = (len(ordered) - len(named)) or None
        listable = named
    else:
        listable = ordered
    cap = MAX_ALTERNATIVES if at_km is not None else MAX_ALTERNATIVES_WITHOUT_KM
    return _Options(
        listed=[_considered(p, at_km, why) for p, why in listable[:cap]],
        total=len(ordered),
        left_out=_left_out([p for p, _ in listable[cap:]]),
        unnamed=unnamed,
    )


def _left_out(places: Sequence[Place]) -> str:
    """The options past the cut, counted per stretch of the route."""
    if not places:
        return ""
    counts: dict[int, int] = {}
    for place in places:
        stretch = int(place.at_km // LEFT_OUT_STRETCH_KM)
        counts[stretch] = counts.get(stretch, 0) + 1
    width = LEFT_OUT_STRETCH_KM
    stretches = ", ".join(
        f"km {index * width:g}-{(index + 1) * width:g}: {count}"
        for index, count in sorted(counts.items())
    )
    return f" {len(places)} more are not listed, by stretch: {stretches}."


def stop_window_km(request: TripRequest) -> float:
    """How far either side of a rider's kilometre a place still answers the line (D-86).

    The merge window, a quarter hour of riding (A-18, D-85), at the rider's
    ``avg_speed_kmh`` or the flat speed: no day exists yet to time it along.
    """
    return AREA_STRETCH_H * (request.rider.avg_speed_kmh or DEFAULT_FLAT_SPEED_KMH)


def _in_window(place: Place, at_km: float, window_km: float) -> bool:
    return abs(place.at_km - at_km) <= window_km + 1e-9


def _within_reach(places: Iterable[Place], at_km: float, window_km: float) -> list[Place]:
    return [p for p in places if _in_window(p, at_km, window_km)]


@dataclass(frozen=True)
class _Town:
    """The settlement a reading names, its stretch of the route, and its places."""

    node: Place
    # The D-27 windows labelled with it; empty where it has none.
    spans: list[StopSpan]
    members: list[Place]

    def holds(self, at_km: float) -> bool:
        """Whether a kilometre lies in the town as the route sees it: inside one
        of its windows, or within the settlement radius of its node where it has
        none."""
        if self.spans:
            return any(w.from_km <= at_km <= w.to_km for w in self.spans)
        return distance_m(self.node, at_km) <= SETTLEMENT_RADIUS_M

    def within(self, places: Sequence[Place]) -> list[Place]:
        """The services among ``places`` inside the town: in one of its windows,
        or within the settlement radius of its node where it has none."""
        services = [p for p in places if p.category not in LABEL_CATEGORIES]
        if self.spans:
            return [p for p in services if any(w.from_km <= p.at_km <= w.to_km for w in self.spans)]
        origin = Point(self.node.lat, self.node.lon)
        return [
            p for p in services if haversine_m(origin, Point(p.lat, p.lon)) <= SETTLEMENT_RADIUS_M
        ]

    def extent(self) -> str:
        if self.spans:
            return f"km {min(w.from_km for w in self.spans):g}-{max(w.to_km for w in self.spans):g}"
        return f"within {SETTLEMENT_RADIUS_M:.0f} m of its node at km {self.node.at_km:.1f}"


def _town(
    reading: StopReading, places: Sequence[Place], windows: Sequence[StopSpan]
) -> _Town | UnresolvedResolution:
    """The settlement a reading names, and the places in it (D-83).

    The node is the ``place`` node answering the name, folded as every match is
    (D-55). Its places are those inside the D-27 windows labelled with it -- the
    town's extent as the route sees it -- or, where it has no window, those
    within the settlement radius of the node. Two nodes of the name are a
    judgement, as two places of one name are.
    """
    wanted = fold(reading.settlement or "")
    nodes = {
        _key(p): p
        for p in places
        if p.category in LABEL_CATEGORIES and any(name == wanted for _, name in _names(p))
    }
    if not nodes:
        return UnresolvedResolution(
            reason=f"No settlement in the pass is called {reading.settlement!r}.",
            considered_total=0,
        )
    if len(nodes) > 1:
        options = _ordered(
            [(p, f"one of {len(nodes)} settlements with this name") for p in nodes.values()],
            reading.at_km,
            (),
        )
        return UnresolvedResolution(
            reason=(
                f"{len(nodes)} settlements in the pass are called {reading.settlement!r}; "
                "which one is meant is the agent's or the rider's call." + options.left_out
            ),
            considered=options.listed,
            considered_total=options.total,
        )
    (node,) = nodes.values()
    label = fold(node.name or "")
    spans = [w for w in windows if any(fold(name) == label for name in w.settlements or [])]
    town = _Town(node=node, spans=spans, members=[])
    return replace(town, members=town.within(places))


def _resolve_one(
    reading: StopReading,
    places: Sequence[Place],
    priority: Sequence[str],
    window_km: float,
    windows: Sequence[StopSpan] = (),
    aside: Sequence[Place] = (),
) -> StopResolution:
    """One reading against the pass.

    ``aside`` is what the pass set aside (D-84): a line naming one of those
    places by name asks for it, so it joins the places a name is matched
    against and never the options listed for a line that names no place.
    """
    at_km = reading.at_km
    where = ""
    if reading.settlement is not None:
        town = _town(reading, places, windows)
        if isinstance(town, UnresolvedResolution):
            return town
        node, places, aside = town.node, town.members, town.within(aside)
        where = f" in {node.name}"
        if reading.name is None:
            # The town itself, labelling a position: the kilometre the reading
            # gave where the town holds it, else the node's (D-83).
            # What of the reading's category is in it is listed, never chosen.
            if at_km is not None and not town.holds(at_km):
                return UnresolvedResolution(
                    reason=(
                        f"The line names {node.name} and km {at_km:g}, and km {at_km:g} is "
                        f"outside {node.name} as the route sees it ({town.extent()}): either "
                        "the town or the kilometre is not the one meant."
                    ),
                    considered_total=0,
                )
            position = at_km if at_km is not None else node.at_km
            in_town = [
                p for p in places if reading.category is None or p.category == reading.category
            ]
            options = _ordered(
                [(p, f"in {node.name}; which place answers it is not settled") for p in in_town],
                position,
                priority,
                by_offset=True,
            )
            return PositionResolution(
                at_km=round(position, 3),
                settlement=node.name,
                considered=options.listed,
                considered_unnamed=options.unnamed,
            )
    # A settlement labels the route and is no facility's match: a line naming
    # a town reads it into ``settlement``, above.
    pool = [
        p
        for p in places
        if p.category not in LABEL_CATEGORIES
        and (reading.category is None or p.category == reading.category)
    ]

    if reading.name is None:
        if at_km is None:
            return UnresolvedResolution(
                reason=(
                    "The line names no place and no kilometre. What it is -- a preference, "
                    "a constraint, a stop -- is the agent's to decide."
                ),
                considered_total=0,
            )
        nearby = _within_reach(pool, at_km, window_km) if reading.category else []
        options = _ordered(
            [
                (p, f"inside the window around km {at_km:g}; which place answers it is not settled")
                for p in nearby
            ],
            at_km,
            priority,
        )
        return PositionResolution(at_km=at_km, considered=options.listed)

    by_name = [
        *pool,
        *(p for p in aside if reading.category is None or p.category == reading.category),
    ]
    wanted = fold(reading.name)
    exact: dict[tuple[str, int], list[tuple[Place, NameTag]]] = {}
    for place in by_name:
        tag = next((tag for tag, name in _names(place) if name == wanted), None)
        if tag is not None:
            exact.setdefault(_key(place), []).append((place, tag))

    # A kilometre the rider gave settles a name tie (D-55): the objects of the
    # name inside the window around it are the ones the single-match test sees.
    # Two or more there stay a judgement, offered with every object of the name.
    matched = exact
    in_reach_count: int | None = None
    if at_km is not None and len(exact) > 1:
        in_reach = {
            key: entries
            for key, entries in exact.items()
            if any(_in_window(p, at_km, window_km) for p, _ in entries)
        }
        in_reach_count = len(in_reach)
        if len(in_reach) == 1:
            matched = in_reach

    if len(matched) == 1:
        (entries,) = matched.values()
        if len(entries) > 1:
            categories = ", ".join(sorted(p.category for p, _ in entries))
            options = _ordered(
                [(p, "the same object under another category") for p, _ in entries],
                at_km,
                priority,
            )
            return UnresolvedResolution(
                reason=(
                    f"{reading.name!r} is one OpenStreetMap object found as {categories}; "
                    "the reading states no category, and which one the stop is for is the "
                    "agent's call." + options.left_out
                ),
                considered=options.listed,
                considered_total=options.total,
            )
        place, tag = entries[0]
        if at_km is None or _in_window(place, at_km, window_km):
            return PlaceResolution(
                osm_type=place.osm_type,
                osm_id=place.osm_id,
                category=place.category,
                name=place.name,
                at_km=round(place.at_km, 3),
                offset_m=round(place.offset_m, 1),
                matched_on=tag,
            )

    # Everything from here is a judgement: the options are offered, never matched.
    options: list[tuple[Place, str]] = []
    for entries in exact.values():
        for place, _ in entries:
            if at_km is not None and not _in_window(place, at_km, window_km):
                why = (
                    f"the name, but {abs(place.at_km - at_km):.1f} km from km {at_km:g}, "
                    f"outside the {window_km:.1f} km window either side"
                )
            else:
                why = f"one of {len(exact)} places with this name"
            options.append((place, why))
    words = _words(wanted)
    exact_keys = set(exact)
    for place in by_name:
        if _key(place) in exact_keys:
            continue
        if words and any(words & _words(name) for _, name in _names(place)):
            options.append((place, "shares a word of the name, not the name"))
    if at_km is not None and reading.category is not None:
        for place in _within_reach(pool, at_km, window_km):
            if _key(place) not in exact_keys:
                options.append(
                    (place, f"inside the window around km {at_km:g}, under another name")
                )
    offered = _ordered(options, at_km, priority)

    category = f" as {reading.category}" if reading.category else ""
    if not exact and reading.category in LABEL_CATEGORIES:
        # A label names the route, not a place to stop, so it is never a match
        # (D-83): a recorded run read "Srebrna Góra" as a settlement-category
        # place, and the bare "no place is called" read as a failed match.
        reason = (
            f"No place{where or ' in the pass'} is called {reading.name!r}{category}: "
            f"{reading.category} labels the route and is no stop's match. A town the line "
            "names goes in the reading's settlement, which resolves to the town (D-83)."
        )
    elif not exact:
        reason = f"No place{where or ' in the pass'} is called {reading.name!r}{category}."
    elif len(exact) > 1:
        in_reach_note = (
            ""
            if in_reach_count is None
            else f", {in_reach_count} of them inside the window around km {at_km:g}"
        )
        reason = (
            f"{len(exact)} places{where or ' in the pass'} are called {reading.name!r}{category}"
            f"{in_reach_note}; which one is meant is the agent's or the rider's call."
        )
    else:
        ((place, _),) = next(iter(exact.values()))
        reason = (
            f"The one place called {reading.name!r}{category} is at km {place.at_km:.1f}, "
            f"beyond reach of km {at_km:g} the rider gave: either the kilometre or the name "
            "is not the one meant."
        )
    return UnresolvedResolution(
        reason=reason + offered.left_out + offered.unnamed_sentence,
        considered=offered.listed,
        considered_total=offered.total,
        considered_unnamed=offered.unnamed,
    )


# --- the lines a reading names ----------------------------------------------------


def stop_lines(request: TripRequest) -> list[dict[str, str]]:
    """Each line §3.1 may read, with the id a reading names it by, in the request's order."""
    return [
        {"candidate_id": candidate_id(name, line), "field": name, "line": line}
        for name in STOP_LINE_FIELDS
        for line in getattr(request, name)
    ]


def read_lines(
    drafts: Sequence[LineReading], request: TripRequest
) -> tuple[list[StopReading], list[Issue]]:
    """Each draft reading with its line written in from ``request``, or why one has none.

    A reading names its line by id, and the line stored is the request's, so
    it is never retyped. An id the version does not hold -- a line edited
    since, or one never there -- is refused, with the version's lines and ids.
    """
    lines = {row["candidate_id"]: row for row in stop_lines(request)}
    unknown = [d.candidate_id for d in drafts if d.candidate_id not in lines]
    if unknown:
        listed = "; ".join(f"{i} = {row['line']!r}" for i, row in lines.items()) or "none"
        return [], [
            Issue(
                "stop_line_not_in_request",
                "error",
                f"{', '.join(unknown)} names no line of the request version read: a line "
                f"edited since has a new id. The version's lines: {listed}.",
                {"candidate_ids": unknown, "lines": list(lines.values())},
            )
        ]
    return [
        StopReading(
            field=lines[d.candidate_id]["field"],
            line=lines[d.candidate_id]["line"],
            **d.model_dump(exclude={"candidate_id"}, exclude_defaults=True),
        )
        for d in drafts
    ], []


# --- the checks both paths run ------------------------------------------------


def _line_issues(readings: Sequence[StopReading], request: TripRequest) -> list[Issue]:
    issues: list[Issue] = []
    for reading in readings:
        lines = list(getattr(request, reading.field))
        if reading.line not in lines:
            issues.append(
                Issue(
                    "stop_line_not_in_request",
                    "error",
                    f"{reading.field} line {reading.line!r} is not in the request version "
                    "read. Quote the line verbatim; the record's lines are: "
                    + (", ".join(repr(line) for line in lines) or "none")
                    + ".",
                    {"field": reading.field, "line": reading.line, "lines": lines},
                )
            )
    for reading in readings:
        if reading.field == "locked_decisions" and reading.line in request.mandatory_stops:
            issues.append(
                Issue(
                    "stop_lock_read_twice",
                    "error",
                    f"locked_decisions line {reading.line!r} is also a mandatory_stops line: "
                    "a lock identical to a stop line locks that stop, which is read once, "
                    "from mandatory_stops (D-72).",
                    {"field": reading.field, "line": reading.line},
                )
            )
    read = {reading.line for reading in readings if reading.field == "mandatory_stops"}
    for line in request.mandatory_stops:
        if line not in read:
            issues.append(
                Issue(
                    "mandatory_stop_unread",
                    "error",
                    f"mandatory_stops line {line!r} has no reading. Every mandatory stop is "
                    "read; one that names no place is read with no name, and comes back "
                    "unresolved for the agent to settle.",
                    {"field": "mandatory_stops", "line": line},
                )
            )
    return issues


def check_candidates(
    candidates: Sequence[StopCandidate],
    request: TripRequest,
    places: Sequence[Place],
    *,
    newer_request: str | None = None,
) -> list[Issue]:
    """The structural checks a creation and every revision run (D-55).

    Every line verbatim in the request version read, every mandatory line
    read, every place in the pass by its OSM reference; two lines on one place
    and an unresolved line are warnings. Not the match rule: a revision is
    where the choice the rule refuses to make is recorded.
    """
    issues = _line_issues([c.reading for c in candidates], request)
    in_pass = {place.key for place in places}
    on_place: dict[tuple[str, int], list[str]] = {}
    for candidate in candidates:
        outcome = candidate.outcome
        if isinstance(outcome, PlaceResolution):
            if (outcome.osm_type, outcome.osm_id, outcome.category) not in in_pass:
                issues.append(
                    Issue(
                        "stop_place_not_in_pass",
                        "error",
                        f"{candidate.candidate_id} names {outcome.osm_type} {outcome.osm_id} "
                        f"as {outcome.category}, which the discovery pass does not hold.",
                        {"candidate_id": candidate.candidate_id},
                    )
                )
            on_place.setdefault((outcome.osm_type, outcome.osm_id), []).append(
                candidate.candidate_id
            )
        elif isinstance(outcome, UnresolvedResolution):
            issues.append(
                Issue(
                    "stop_unresolved",
                    "warning",
                    f"{candidate.reading.field} line {candidate.reading.line!r} is unresolved: "
                    f"{outcome.reason}",
                    {
                        "candidate_id": candidate.candidate_id,
                        "considered": len(outcome.considered),
                    },
                )
            )
    for (osm_type, osm_id), ids in on_place.items():
        if len(ids) > 1:
            issues.append(
                Issue(
                    "stops_share_place",
                    "warning",
                    f"{len(ids)} lines resolve to {osm_type} {osm_id}. Lunch and a visit in one "
                    "place may both be meant; the minutes are not added twice by this.",
                    {"osm_type": osm_type, "osm_id": osm_id, "candidate_ids": ids},
                )
            )
    if newer_request is not None:
        issues.append(
            Issue(
                "request_superseded",
                "warning",
                f"The run holds a newer request version, {newer_request}. These candidates "
                "answer an earlier one; run resolve-stops against the newer version if the "
                "rider's correction touches a stop.",
                {"newer": newer_request},
            )
        )
    return issues


# --- the two entry points -----------------------------------------------------


def resolve_stops(
    readings: Sequence[StopReading],
    request: TripRequest,
    places: Sequence[Place],
    *,
    newer_request: str | None = None,
    previous: StopCandidates | None = None,
    successors: Mapping[tuple[str, str], str] | None = None,
    windows: Sequence[StopSpan] = (),
    aside: Sequence[Place] = (),
) -> Resolution:
    """Resolve each reading against the pass, or refuse the batch.

    ``aside`` is what the pass set aside (D-84), matched by name only; a
    decision kept or checked finds its place in either.

    ``windows`` are the pass's labelled D-27 windows, a town's extent along
    the route; where a town has none, its places are those near its node.

    The readings are refused, and nothing is resolved, when one quotes a line
    the request version does not hold or a mandatory line has none: a
    candidate for a line the rider never wrote, beside the real line reported
    unresolved, is the confusion the id exists to prevent.

    ``previous`` is the run's newest version. A line, or the line that edits it
    (``successors``, from the request versions' ``replaces``), read with the
    same place fields keeps the outcome ``save-stop-candidates`` decided for it
    there (``decided``), a place refilled from this pass; a decision that
    cannot be kept -- its line gone, read differently, or its place not in this
    pass -- is said, never dropped in silence. The tool's own outcomes are made
    afresh.
    """
    refused = [i for i in _line_issues(readings, request) if i.severity == "error"]
    if refused:
        return Resolution([], refused)
    order = {name: index for index, name in enumerate(STOP_LINE_FIELDS)}
    ordered = sorted(
        readings,
        key=lambda r: (order[r.field], list(getattr(request, r.field)).index(r.line)),
    )
    candidates = [
        StopCandidate(
            candidate_id=candidate_id(reading.field, reading.line),
            reading=reading,
            outcome=_resolve_one(
                reading,
                places,
                list(request.preferences.interest_categories),
                stop_window_km(request),
                windows,
                aside,
            ),
        )
        for reading in ordered
    ]
    places = [*places, *aside]
    carried: list[str] = []
    kept: list[Issue] = []
    if previous is not None:
        candidates, carried, kept = _carry_decisions(candidates, previous, places, successors or {})
    declined = _declined_lines(candidates, request)
    if declined:
        return Resolution([], declined)
    return Resolution(
        candidates,
        [*kept, *check_candidates(candidates, request, places, newer_request=newer_request)],
        carried,
    )


def _declined_lines(candidates: Sequence[StopCandidate], request: TripRequest) -> list[Issue]:
    """Refuse a stop line that resolves to a place the same request declines.

    The request says both that the rider wants the stop and that they do not
    want the place, and only the rider can say which holds: a new request
    version that drops the line, or one that takes the decline back. Planning
    either reading would decide it for them (D-67).
    """
    declined = request.preferences.declined_keys()
    clashes = [
        {
            "line": candidate.reading.line,
            "candidate_id": candidate.candidate_id,
            "place_ref": f"{candidate.outcome.osm_type}/{candidate.outcome.osm_id}",
            "name": candidate.outcome.name,
        }
        for candidate in candidates
        if isinstance(candidate.outcome, PlaceResolution)
        and (candidate.outcome.osm_type, candidate.outcome.osm_id) in declined
    ]
    if not clashes:
        return []
    return [
        Issue(
            code="stop_line_names_declined_place",
            severity="error",
            message=(
                f"{len(clashes)} stop line(s) name a place the same request declines: "
                + "; ".join(f"{c['line']!r} is {c['name'] or c['place_ref']}" for c in clashes)
                + ". Ask the rider which holds, and save a request version that drops the "
                "line or takes the decline back. Nothing was resolved."
            ),
            detail={"lines": clashes},
        )
    ]


def _place_fields(reading: StopReading) -> tuple[Any, ...]:
    """What a reading says the stop's place is, apart from its words and minutes."""
    return (reading.name, reading.settlement, reading.category, reading.at_km, reading.kind)


def _carry_decisions(
    candidates: list[StopCandidate],
    previous: StopCandidates,
    places: Sequence[Place],
    successors: Mapping[tuple[str, str], str],
) -> tuple[list[StopCandidate], list[str], list[Issue]]:
    """Each decided outcome of ``previous`` kept on its line, or on the line that edits it.

    A decision belongs to its line, followed through the request versions'
    ``replaces`` (``successors``): it is kept where that line is read with the
    same place fields -- name, settlement, category, ``at_km``, kind --
    whatever its words or minutes, reported as carried across an edited line
    when the line is not its own (D-55). A line gone with no edit naming it, or
    a place field read differently, drops it.
    """
    fresh = {c.candidate_id: c for c in candidates}
    kept: dict[str, StopResolution] = {}
    issues: list[Issue] = []
    for before in previous.candidates:
        if not before.decided:
            continue  # the tool's own outcome, which this call makes afresh
        field_name = before.reading.field
        line = successors.get((field_name, before.reading.line), before.reading.line)
        target = candidate_id(field_name, line)
        now = fresh.get(target)
        edited = target != before.candidate_id
        reason = None
        if now is None:
            reason = (
                "its line is not in this request version, and no replaces names its edit"
                if not edited
                else "the line that replaces it is not read in this request version"
            )
        elif _place_fields(now.reading) != _place_fields(before.reading):
            reason = "its line was read differently this time"
        outcome: StopResolution | Issue = before.outcome
        if reason is None and isinstance(outcome, PlaceResolution):
            outcome = _refilled(outcome, places, target)
            if isinstance(outcome, Issue):
                reason = "its place is not in this discovery pass"
        if reason is not None or isinstance(outcome, Issue):
            issues.append(
                Issue(
                    "stop_decision_not_carried",
                    "warning",
                    f"{before.candidate_id} was decided as {before.outcome.resolution} in the "
                    f"previous version, and the decision is not kept: {reason}. Decide it "
                    "again with settle-stop if it still holds.",
                    {"candidate_id": before.candidate_id, "reason": reason},
                )
            )
            continue
        kept[target] = outcome
        if edited:
            issues.append(
                Issue(
                    "stop_decision_carried_across_edit",
                    "info",
                    f"{before.candidate_id}'s decision ({before.outcome.resolution}) is carried "
                    f"across an edited line to {target}: the request's replaces names the "
                    "edit, and its place fields -- name, settlement, category, at_km, kind -- "
                    "are unchanged.",
                    {"from": before.candidate_id, "to": target, "line": fresh[target].reading.line},
                )
            )
    carried = [c.candidate_id for c in candidates if c.candidate_id in kept]
    return (
        [
            c.model_copy(update={"outcome": kept[c.candidate_id], "decided": True})
            if c.candidate_id in kept
            else c
            for c in candidates
        ],
        carried,
        issues,
    )


def _refilled(
    outcome: PlaceResolution, places: Sequence[Place], candidate: str
) -> PlaceResolution | Issue:
    """The agent's place, with everything but its reference taken from the pass."""
    key = (outcome.osm_type, outcome.osm_id, outcome.category)
    place = next((p for p in places if p.key == key), None)
    if place is None:
        return Issue(
            "stop_place_not_in_pass",
            "error",
            f"{candidate} names {outcome.osm_type} {outcome.osm_id} as {outcome.category}, "
            "which the discovery pass does not hold. A place is chosen from what was found.",
            {"candidate_id": candidate},
        )
    return PlaceResolution(
        osm_type=place.osm_type,
        osm_id=place.osm_id,
        category=place.category,
        name=place.name,
        at_km=round(place.at_km, 3),
        offset_m=round(place.offset_m, 1),
    )


def _same_place(a: StopResolution, b: StopResolution) -> bool:
    return (
        isinstance(a, PlaceResolution)
        and isinstance(b, PlaceResolution)
        and (a.osm_type, a.osm_id, a.category) == (b.osm_type, b.osm_id, b.category)
    )


def revise_candidates(
    previous: StopCandidates,
    draft: StopCandidates,
    request: TripRequest,
    places: Sequence[Place],
    *,
    newer_request: str | None = None,
) -> Resolution:
    """The version revised, with the outcomes the agent changed in the draft.

    The draft is the whole document, edited. Every candidate of the version
    revised has to be in it with its reading unchanged -- a better reading is
    a new ``resolve-stops`` call -- and no other. A place is named by its OSM
    reference and refilled from the pass; an outcome left as it was keeps the
    tool's, including which name matched.
    """
    refused: list[Issue] = [
        Issue(
            "stop_candidates_draft_mismatch",
            "error",
            f"The draft's {name} is {getattr(draft, name)!r}, and the version revised read "
            f"{getattr(previous, name)!r}. A revision is resolved against what the version "
            "it supersedes read; a newer request or pass is a new resolve-stops call.",
            {"field": name},
        )
        for name in ("request_record", "places", "window_km")
        if getattr(draft, name) != getattr(previous, name)
    ]
    by_id: Mapping[str, StopCandidate] = {c.candidate_id: c for c in previous.candidates}
    drafted = {c.candidate_id for c in draft.candidates}
    refused += [
        Issue(
            "stop_candidate_missing",
            "error",
            f"{candidate_id_} is in the version revised and not in the draft. Hand back "
            "every candidate; one that is not changed is left as it was.",
            {"candidate_id": candidate_id_},
        )
        for candidate_id_ in by_id
        if candidate_id_ not in drafted
    ]
    candidates: list[StopCandidate] = []
    for candidate in draft.candidates:
        before = by_id.get(candidate.candidate_id)
        if before is None:
            refused.append(
                Issue(
                    "stop_candidate_unknown",
                    "error",
                    f"{candidate.candidate_id} is not a candidate of the version revised. "
                    "Candidates are made by resolve-stops, one per line it read.",
                    {"candidate_id": candidate.candidate_id, "known": sorted(by_id)},
                )
            )
            continue
        if candidate.reading != before.reading:
            refused.append(
                Issue(
                    "stop_reading_changed",
                    "error",
                    f"{candidate.candidate_id}'s reading differs from the version revised. "
                    "A revision changes outcomes; a better reading is a new resolve-stops "
                    "call.",
                    {"candidate_id": candidate.candidate_id},
                )
            )
            continue
        outcome = candidate.outcome
        if _same_place(outcome, before.outcome) or outcome == before.outcome:
            candidates.append(before)
            continue
        if isinstance(outcome, PlaceResolution):
            filled = _refilled(outcome, places, candidate.candidate_id)
            if isinstance(filled, Issue):
                refused.append(filled)
                continue
            outcome = filled
        candidates.append(before.model_copy(update={"outcome": outcome, "decided": True}))
    if refused:
        return Resolution([], refused)
    # In the version revised's order, which is the request's: a reordered
    # draft is not a change.
    position = {c.candidate_id: index for index, c in enumerate(previous.candidates)}
    candidates.sort(key=lambda c: position[c.candidate_id])
    return Resolution(
        candidates, check_candidates(candidates, request, places, newer_request=newer_request)
    )


def minutes_source_issues(readings: Sequence[StopReading], held: Collection[str]) -> list[Issue]:
    """A reading whose sourced minutes cite an id the run's register does not hold (D-90).

    A figure is the source's only where the source is a record the run holds --
    discovery's or a worker's -- so ``minutes_origin: source`` never rests on an
    id nobody retrieved (D-17).
    """
    missing = [
        {"line": reading.line, "source_ids": sorted(set(reading.minutes_source_ids) - set(held))}
        for reading in readings
        if set(reading.minutes_source_ids) - set(held)
    ]
    if not missing:
        return []
    return [
        Issue(
            code="minutes_source_not_recorded",
            severity="error",
            message=(
                f"{len(missing)} reading(s) give minutes from sources this run does not hold: "
                + "; ".join(f"{m['line']!r} cites {', '.join(m['source_ids'])}" for m in missing)
                + ". Cite the visit_minutes finding's own source ids from the merged research, "
                "or leave minutes_source_ids out where the figure is the rider's."
            ),
            detail={"readings": missing},
        )
    ]


def revised_ids(previous: StopCandidates, revised: Sequence[StopCandidate]) -> list[str]:
    """The candidates whose outcome a revision changed, read off the two versions."""
    before = {c.candidate_id: c.outcome for c in previous.candidates}
    return [c.candidate_id for c in revised if c.outcome != before[c.candidate_id]]


def parse_place_ref(text: str) -> tuple[str, int]:
    """``node/123`` as ``("node", 123)``, or the refusal that says it is not one."""
    osm_type, _, osm_id = text.partition("/")
    if osm_type not in ("node", "way", "relation") or not osm_id.isdigit():
        raise Refusal("settle_place_invalid", f"--place {text!r} is not TYPE/ID, as in node/123.")
    return osm_type, int(osm_id)


def settled_outcome(
    *,
    place: tuple[str, int] | None,
    position: float | None,
    category: str | None,
    places: Sequence[Place],
    pass_name: str,
) -> PlaceResolution | PositionResolution:
    """The outcome ``settle-stop`` names: a position, or one place of the version's pass.

    A place is chosen from what was found, by its reference and, where the
    pass holds it under several, its category; its figures come from the pass.
    """
    if position is not None:
        if category is not None:
            raise Refusal(
                "settle_category_without_place",
                "--category names the category of a --place; a position has none.",
            )
        return PositionResolution(at_km=position)
    assert place is not None
    named = f"{place[0]}/{place[1]}"
    same = [p for p in places if (p.osm_type, p.osm_id) == place]
    matching = [p for p in same if category is None or p.category == category]
    if len(matching) > 1:
        raise Refusal(
            "settle_place_ambiguous",
            f"{named} is in the pass as {', '.join(sorted(p.category for p in same))}; "
            "name one with --category.",
        )
    if not matching:
        raise Refusal(
            "stop_place_not_in_pass",
            f"{named}"
            + (f" as {category}" if category else "")
            + f" is not in the pass {pass_name}. A place is chosen from what was found.",
        )
    (found,) = matching
    return PlaceResolution(
        osm_type=found.osm_type,
        osm_id=found.osm_id,
        category=found.category,
        at_km=found.at_km,
        offset_m=found.offset_m,
    )


def check_candidate(previous: StopCandidates, candidate: str, version: str) -> None:
    """Refuse a candidate id the version does not hold."""
    ids = [c.candidate_id for c in previous.candidates]
    if candidate not in ids:
        raise Refusal(
            "stop_candidate_not_found",
            f"{version} holds no candidate {candidate!r}; it holds {', '.join(ids) or 'none'}.",
        )


def settled(
    previous: StopCandidates,
    candidate: str,
    outcome: StopResolution,
    version: str,
) -> StopCandidates:
    """``previous`` with one candidate's outcome replaced, the rest carried as they were."""
    check_candidate(previous, candidate, version)
    return previous.model_copy(
        update={
            "candidates": [
                c.model_copy(update={"outcome": outcome}) if c.candidate_id == candidate else c
                for c in previous.candidates
            ]
        }
    )


def named_by_research(
    candidates: Sequence[StopCandidate], names: Mapping[tuple[str, int], str]
) -> list[StopCandidate]:
    """Each candidate matched to a place, named as the run's merged research names it (D-41).

    ``names`` are the merge's candidates named from the prefetch, by
    reference: the title of the article the place's own ``wikipedia`` tag
    names. Every other place keeps discovery's name, as does every outcome
    that is not a place.
    """
    named = []
    for candidate in candidates:
        outcome = candidate.outcome
        title = (
            names.get((outcome.osm_type, outcome.osm_id))
            if isinstance(outcome, PlaceResolution)
            else None
        )
        if title is not None and title != outcome.name:
            candidate = candidate.model_copy(
                update={"outcome": outcome.model_copy(update={"name": title})}
            )
        named.append(candidate)
    return named
