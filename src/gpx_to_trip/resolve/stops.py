"""§3.1: what the rider named, resolved against one discovery pass (D-55).

The agent reads each request line -- the name, the kilometre the rider gave,
the category -- and this module resolves only that reading, through
`resolve.match`'s rule: anything that needs judgement comes back unresolved
with the options it considered, because procedure §3.1 leaves a doubtful match
to the rider. A revision (`resolve.revise`) records the choice afterwards and
runs the same structural checks (`resolve.checks`), never the match rule,
whose point is that it does not choose.

Pure: the request, the readings and the pass's places come in as values, and
the command line resolves which documents they were.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from gpx_to_trip.constants.places import SIGHTS_TOLD
from gpx_to_trip.constants.stops import STOP_LINE_FIELDS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stop_candidates import (
    DayEndReading,
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
    StopResolution,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import StopSpan, candidate_id
from gpx_to_trip.ranking.cut import area_holding, sights_around
from gpx_to_trip.resolve.checks import check_candidates, line_issues
from gpx_to_trip.resolve.match import resolve_one, stop_window_km
from gpx_to_trip.resolve.pins import checked_pins, resolve_day_end
from gpx_to_trip.resolve.revise import carry_decisions
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.stops import Resolution

__all__ = ["resolve_stops"]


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
    read as a day's end -- resolves to (D-103, ``resolve.pins``).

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
    refused = [i for i in line_issues(readings, request) if i.severity == "error"]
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
        candidates, carried, kept = carry_decisions(candidates, previous, places, successors or {})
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
