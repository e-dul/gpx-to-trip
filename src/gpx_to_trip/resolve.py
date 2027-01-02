"""§3.1: what the rider named, resolved against one discovery pass (D-55).

The agent reads each request line -- the name, the kilometre the rider gave,
the category -- and this module resolves only that reading, through
`resolve_match`'s rule: anything that needs judgement comes back unresolved
with the options it considered, because procedure §3.1 leaves a doubtful match
to the rider. A revision records the choice afterwards and runs the same
structural checks, never the match rule, whose point is that it does not
choose.

Pure: the request, the readings and the pass's places come in as values, and
the command line resolves which documents they were.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.places import SIGHTS_TOLD
from gpx_to_trip.constants.stops import LOCKED_DECISIONS, MANDATORY_STOPS, STOP_LINE_FIELDS
from gpx_to_trip.models.base import PlaceRef
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stop_candidates import (
    DayEndLineReading,
    DayEndReading,
    LineReading,
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
    StopResolution,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import StopSpan, candidate_id
from gpx_to_trip.pins import checked_pins, off_ride_day_issues, resolve_day_end
from gpx_to_trip.ranking.cut import area_holding, sights_around
from gpx_to_trip.resolve_match import resolve_one, stop_window_km
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.stops import Resolution

__all__ = [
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


# --- the lines a reading names ----------------------------------------------------


def stop_lines(request: TripRequest) -> list[dict[str, str]]:
    """Each line §3.1 may read, with the id a reading names it by, in the request's order."""
    return [
        {"candidate_id": candidate_id(name, line), "field": name, "line": line}
        for name in STOP_LINE_FIELDS
        for line in getattr(request, name)
    ]


def read_lines(
    drafts: Sequence[LineReading | DayEndLineReading],
    request: TripRequest,
    *,
    held: Collection[str] = (),
    previous: StopCandidates | None = None,
) -> tuple[list[StopReading | DayEndReading], list[Issue]]:
    """Each draft reading with its line written in from ``request``, or why one has none.

    A reading names its line by id, and the line stored is the request's, so
    it is never retyped. The draft is repaired where the run determines the
    repair (D-96), each repair an info issue: a reading of a line the run held
    and this version no longer does (``held``, every earlier version's line
    ids) is dropped, and so is a lock's reading where the lock is a stop line,
    read once from ``mandatory_stops`` (D-72). A line ``previous`` read under
    the same id, unchanged since, with no reading here takes the reading
    stored there. An id the run never held is refused, with the version's
    lines and ids; a new or edited line with no reading is left to
    ``_line_issues``, which refuses a mandatory one.
    """
    lines = {row["candidate_id"]: row for row in stop_lines(request)}
    gone = [
        d.candidate_id for d in drafts if d.candidate_id not in lines and d.candidate_id in held
    ]
    twice = [
        d.candidate_id
        for d in drafts
        if d.candidate_id in lines
        and lines[d.candidate_id]["field"] == LOCKED_DECISIONS
        and lines[d.candidate_id]["line"] in request.mandatory_stops
    ]
    drafts = [d for d in drafts if d.candidate_id not in {*gone, *twice}]
    read = {d.candidate_id for d in drafts}
    carried = [
        c.reading
        for c in (previous.candidates if previous is not None else [])
        if c.candidate_id in lines and c.candidate_id not in read and c.candidate_id not in twice
    ]
    repairs = _reading_repairs(gone, twice, [candidate_id(r.field, r.line) for r in carried])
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
    misread = [
        d.candidate_id
        for d in drafts
        if isinstance(d, DayEndLineReading) and lines[d.candidate_id]["field"] != LOCKED_DECISIONS
    ]
    if misread:
        return [], [
            Issue(
                "day_end_not_a_lock",
                "error",
                f"{', '.join(misread)} is read as a day's end and is not a locked_decisions "
                "line: a pin is the rider's decision, recorded as a lock (D-103). Read a "
                "mandatory stop as a stop.",
                {"candidate_ids": misread},
            )
        ]
    return [
        *(
            (DayEndReading if isinstance(d, DayEndLineReading) else StopReading)(
                field=lines[d.candidate_id]["field"],
                line=lines[d.candidate_id]["line"],
                **d.model_dump(exclude={"candidate_id"}, exclude_defaults=True),
            )
            for d in drafts
        ),
        *carried,
    ], repairs


# Each repair of a readings draft (D-96): its code, and what the message says was done.
_REPAIRS = {
    "stop_reading_line_gone": (
        "{ids}: a reading of a line an earlier request version held and this one does not "
        "(a line edited since has a new id); dropped."
    ),
    "stop_reading_lock_is_stop": (
        "{ids}: a reading of a locked_decisions line identical to a mandatory_stops line, "
        "which locks that stop and is read once, from mandatory_stops (D-72); dropped."
    ),
    "stop_reading_carried": (
        "{ids}: no reading given for a line unchanged since the previous stop candidates; "
        "the reading stored there is carried."
    ),
}


def _reading_repairs(gone: list[str], twice: list[str], carried: list[str]) -> list[Issue]:
    """One info issue per kind of repair made, naming the lines' ids."""
    made = dict(zip(_REPAIRS, (gone, twice, carried), strict=True))
    return [
        Issue(code, "info", _REPAIRS[code].format(ids=", ".join(ids)), {"candidate_ids": ids})
        for code, ids in made.items()
        if ids
    ]


# --- the checks both paths run ------------------------------------------------


def _line_issues(
    readings: Sequence[StopReading | DayEndReading], request: TripRequest
) -> list[Issue]:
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
        if reading.field == LOCKED_DECISIONS and reading.line in request.mandatory_stops:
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
    issues += off_ride_day_issues(readings, request)
    read = {reading.line for reading in readings if reading.field == MANDATORY_STOPS}
    for line in request.mandatory_stops:
        if line not in read:
            issues.append(
                Issue(
                    "mandatory_stop_unread",
                    "error",
                    f"mandatory_stops line {line!r} ({candidate_id(MANDATORY_STOPS, line)}) "
                    "has no reading. Every mandatory stop is read; a line new or edited "
                    "since the previous stop candidates has a new id and no reading to carry. "
                    "One that names no place is read with no name, and comes back "
                    "unresolved for the agent to settle.",
                    {
                        "field": MANDATORY_STOPS,
                        "line": line,
                        "candidate_id": candidate_id(MANDATORY_STOPS, line),
                    },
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
    issues += _inside_not_in_pass(candidates, places)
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
            on_place.setdefault(outcome.osm_key, []).append(candidate.candidate_id)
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


def _inside_not_in_pass(
    candidates: Sequence[StopCandidate], places: Sequence[Place]
) -> list[Issue]:
    """Each place listed inside a stop by a reference the pass does not hold (D-83)."""
    held = {place.place_ref for place in places}
    return [
        Issue(
            "stop_place_not_in_pass",
            "error",
            f"{candidate.candidate_id} lists {inside.called!r} as {inside.ref}, which the "
            "discovery pass does not hold. Take the reference from the pass, or give none for "
            "a place the map lacks.",
            {"candidate_id": candidate.candidate_id, "ref": inside.ref},
        )
        for candidate in candidates
        if isinstance(candidate.reading, StopReading)
        for inside in candidate.reading.places
        if inside.ref is not None and inside.ref not in held
    ]


def _without_places(
    candidates: Sequence[StopCandidate], request: TripRequest, places: Sequence[Place]
) -> list[Issue]:
    """Sightseeing time in a town or a dense area with no place picked for it (D-83).

    Only where the pass holds a group of sights there to offer. An answer is
    not owed: the rider may see what they like, so it is information.
    """
    issues = []
    for candidate in candidates:
        reading, outcome = candidate.reading, candidate.outcome
        if (
            not isinstance(reading, StopReading)
            or not isinstance(outcome, PositionResolution)
            or reading.kind != "attraction"
            or (reading.name and outcome.area is None)
            or reading.places
        ):
            continue
        found = sights_around(
            places,
            ref=outcome.area.ref if outcome.area is not None else None,
            town=outcome.settlement if outcome.area is None else None,
            priority=request.preferences.interest_categories,
            declined=request.preferences.declined_places,
        )
        if found is None:
            continue
        area, sights = found
        issues.append(
            Issue(
                "stop_without_places",
                "info",
                f"{reading.line!r} is sightseeing time with no place picked. "
                f"{area.sights} named sights stand close together there, first "
                f"{', '.join(str(s.name) for s in sights[:SIGHTS_TOLD])}: offer them, and read "
                "those the rider picks as its places.",
                {
                    "candidate_id": candidate.candidate_id,
                    "dense_area": area.model_dump(mode="json"),
                    "places": [{"ref": s.ref, "name": s.name} for s in sights[:SIGHTS_TOLD]],
                },
            )
        )
    return issues


def _in_dense_area(ref: str, places: Sequence[Place], request: TripRequest) -> StopResolution:
    """Time in a dense area: a position where the track passes its nearest sight (D-83)."""
    area = area_holding(ref, places, request.preferences.declined_places)
    if area is None:
        return UnresolvedResolution(
            reason=(
                f"No dense area of the pass holds {ref}: it is not a named sight of one. Take "
                "the ref an area's figures give."
            ),
            considered_total=0,
        )
    nearest = next(place for place in places if place.place_ref == area.ref)
    return PositionResolution(at_km=round(nearest.at_km, 3), settlement=area.settlement, area=area)


def _inside_named(
    reading: StopReading | DayEndReading, names: Mapping[str, str | None]
) -> StopReading | DayEndReading:
    """``reading`` with each place inside the stop named as the pass names it (D-83)."""
    if not isinstance(reading, StopReading) or not reading.places:
        return reading
    return reading.model_copy(
        update={
            "places": [
                inside.model_copy(update={"name": names.get(inside.ref or "")})
                for inside in reading.places
            ]
        }
    )


# --- the two entry points -----------------------------------------------------


def resolve_stops(
    readings: Sequence[StopReading | DayEndReading],
    request: TripRequest,
    places: Sequence[Place],
    *,
    areas: Sequence[StageArea] = (),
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
    ``areas`` are the pass's overnight areas, which a pin -- a locked line
    read as a day's end -- resolves to (D-103, ``pins``).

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
    names = {place.place_ref: place.name for place in (*places, *aside)}
    readings = [_inside_named(reading, names) for reading in readings]
    order = {name: index for index, name in enumerate(STOP_LINE_FIELDS)}
    ordered = sorted(
        readings,
        key=lambda r: (order[r.field], list(getattr(request, r.field)).index(r.line)),
    )
    priority = list(request.preferences.interest_categories)
    window_km = stop_window_km(request)
    candidates = [
        StopCandidate(
            candidate_id=candidate_id(reading.field, reading.line),
            reading=reading,
            outcome=resolve_day_end(reading, areas, places, priority, window_km, windows, aside)
            if isinstance(reading, DayEndReading)
            else _in_dense_area(reading.dense_area, places, request)
            if reading.dense_area is not None
            else resolve_one(reading, places, priority, window_km, windows, aside),
        )
        for reading in ordered
    ]
    candidates = checked_pins(candidates, request)
    kept_places = places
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
        [
            *kept,
            *check_candidates(candidates, request, places, newer_request=newer_request),
            *_without_places(candidates, request, kept_places),
        ],
        carried,
    )


def _declined_lines(candidates: Sequence[StopCandidate], request: TripRequest) -> list[Issue]:
    """Refuse a stop line that resolves to, or lists inside it, a place the same request declines.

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
            "place_ref": candidate.outcome.place_ref,
            "name": candidate.outcome.name,
        }
        for candidate in candidates
        if isinstance(candidate.outcome, PlaceResolution) and candidate.outcome.osm_key in declined
    ] + [
        {
            "line": candidate.reading.line,
            "candidate_id": candidate.candidate_id,
            "place_ref": inside.ref,
            "name": inside.called,
        }
        for candidate in candidates
        if isinstance(candidate.reading, StopReading)
        for inside in candidate.reading.places
        if inside.ref in request.preferences.declined_places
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


def _place_fields(reading: StopReading | DayEndReading) -> tuple[Any, ...]:
    """What a reading says the stop's place is, apart from its words and minutes.

    A pin's day stands where a stop's kind does: the same place read as
    another day's end is another reading.
    """
    purpose = reading.day if isinstance(reading, DayEndReading) else reading.kind
    area = None if isinstance(reading, DayEndReading) else reading.dense_area
    return (reading.name, reading.settlement, reading.category, reading.at_km, area, purpose)


def _carry_decisions(
    candidates: list[StopCandidate],
    previous: StopCandidates,
    places: Sequence[Place],
    successors: Mapping[tuple[str, str], str],
) -> tuple[list[StopCandidate], list[str], list[Issue]]:
    """Each decided outcome of ``previous`` kept on its line, or on the line that edits it.

    A decision belongs to its line, followed through the request versions'
    ``replaces`` (``successors``): it is kept where that line is read with the
    same place fields -- name, settlement, category, ``at_km``, ``dense_area``, kind --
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
                    "edit, and its place fields -- name, settlement, category, at_km, dense_area, kind -- "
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
        if candidate.day_end:
            # A pin's night is code's, from its reading and the pass's areas
            # (D-103): another night is the rider's, a new locked line.
            refused.append(
                Issue(
                    "day_end_outcome_changed",
                    "error",
                    f"{candidate.candidate_id} is a pin, and its night is resolved from its "
                    "reading against the pass's areas, not written. A night the rider moves "
                    "is a new locked line, read again by resolve-stops.",
                    {"candidate_id": candidate.candidate_id},
                )
            )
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


def minutes_source_issues(
    readings: Sequence[StopReading | DayEndReading], held: Collection[str]
) -> list[Issue]:
    """A reading whose sourced minutes cite an id the run's register does not hold (D-90).

    A figure is the source's only where the source is a record the run holds --
    discovery's or a worker's -- so ``minutes_origin: source`` never rests on an
    id nobody retrieved (D-17).
    """
    missing = [
        {"line": reading.line, "source_ids": sorted(set(reading.minutes_source_ids) - set(held))}  # type: ignore[union-attr]
        for reading in readings
        if isinstance(reading, StopReading) and set(reading.minutes_source_ids) - set(held)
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
    ref = PlaceRef.parse(text)
    if ref is None:
        raise Refusal("settle_place_invalid", f"--place {text!r} is not TYPE/ID, as in node/123.")
    return ref.osm_key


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
    same = [p for p in places if p.osm_key == place]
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
        title = names.get(outcome.osm_key) if isinstance(outcome, PlaceResolution) else None
        if title is not None and title != outcome.name:
            candidate = candidate.model_copy(
                update={"outcome": outcome.model_copy(update={"name": title})}
            )
        named.append(candidate)
    return named
