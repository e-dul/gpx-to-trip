"""The structural checks on §3.1's readings and candidates (D-55).

A creation (`resolve.stops`) and a revision (`resolve.revise`) run the same
ones, so a version is held to one rule however it was made.

Pure: the request, the candidates and the pass's places come in as values.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence

from gpx_to_trip.constants.stops import LOCKED_DECISIONS, MANDATORY_STOPS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    DayEndReading,
    PlaceResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.resolve.pins import off_ride_day_issues
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue

__all__ = [
    "check_candidates",
    "line_issues",
    "minutes_source_issues",
]


def line_issues(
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
    issues = line_issues([c.reading for c in candidates], request)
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
