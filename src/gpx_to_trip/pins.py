"""§3.1's reading of a pin: a locked line naming where a day ends, resolved to a night (D-103).

"Day 1 ends in Szczawnica" is read as a day's end (``DayEndReading``) and
resolved here: to the overnight area whose town or village it names, or to
the area holding the kilometre or place the line resolves to as a stop's
would; where no area holds it, to that position, a night with no place to
stay mapped (D-103); otherwise unresolved with
the reason. Pins are then checked as a set: one per day, never the trip's
last, and in route order. An off-ride stop's day, the planner's reading as a
pin's is, is checked against the trip's days here too (D-107).

Pure: the reading, the areas and the pass's places come in as values.
"""

from __future__ import annotations

from collections.abc import Sequence

from gpx_to_trip.constants.stops import LOCKED_DECISIONS
from gpx_to_trip.models.base import OFF_RIDE_PARTS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stop_candidates import (
    AreaResolution,
    DayEndReading,
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
    StopResolution,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import StopSpan
from gpx_to_trip.resolve_match import resolve_one, stop_window_km
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue


def resolve_day_end(
    reading: DayEndReading,
    areas: Sequence[StageArea],
    places: Sequence[Place],
    priority: Sequence[str],
    window_km: float,
    windows: Sequence[StopSpan] = (),
    aside: Sequence[Place] = (),
) -> StopResolution:
    """One pin's night: an area by its name, an area by kilometre, a position, or unresolved.

    A name matches only an area named by a town or village inside it: an area
    "near X" does not hold X, and a pin naming X resolves to the area that
    does, or to X's position (D-57, D-103).
    """
    for wanted in (reading.settlement, reading.name):
        if wanted is None:
            continue
        named = [
            area
            for area in areas
            if area.named_by == "inside"
            and area.name is not None
            and area.name.casefold() == wanted.casefold()
        ]
        if named:
            return AreaResolution(matched_on="name", area=named[0])
    outcome = resolve_one(reading, places, priority, window_km, windows, aside)
    if not isinstance(outcome, PlaceResolution | PositionResolution):
        return outcome
    holding = [a for a in areas if a.from_km <= outcome.at_km <= a.to_km]
    if holding:
        return AreaResolution(matched_on="km", area=holding[0])
    if isinstance(outcome, PlaceResolution):
        return PositionResolution(at_km=outcome.at_km, settlement=reading.settlement)
    return outcome.model_copy(update={"considered": [], "considered_unnamed": None})


def night_by_place(
    place: str,
    night: int,
    areas: Sequence[StageArea],
    places: Sequence[Place],
    request: TripRequest,
    aside: Sequence[Place] = (),
) -> tuple[StageArea | None, str | None]:
    """A night the rider named by a place, resolved as a pin's line is (D-103, D-104).

    The place read as a town first, then as a place's name: the area named by
    it or holding it; where none holds it, the nearest area either side, and
    the second value says so. No area, with the reason, where the place is
    not found.
    """
    outcome: StopResolution | None = None
    for parts in ({"settlement": place}, {"name": place}):
        reading = DayEndReading(field=LOCKED_DECISIONS, line=place, day=night, **parts)
        outcome = resolve_day_end(
            reading,
            areas,
            places,
            list(request.preferences.interest_categories),
            stop_window_km(request),
            aside=aside,
        )
        if not isinstance(outcome, UnresolvedResolution):
            break
    if isinstance(outcome, AreaResolution):
        return outcome.area, None
    if isinstance(outcome, PositionResolution) and areas:
        at_km = outcome.at_km
        nearest = min(areas, key=lambda a: min(abs(a.from_km - at_km), abs(a.to_km - at_km)))
        return nearest, (
            f"no overnight area holds {place} (km {at_km:.1f}); the nearest is "
            f"{nearest.name or nearest.area_id} (km {nearest.from_km:.1f}-{nearest.to_km:.1f})"
        )
    if isinstance(outcome, UnresolvedResolution):
        return None, f"{place} was not found on the route: {outcome.reason}"
    return None, f"{place} is on the route, and the route has no overnight area"


def checked_pins(candidates: Sequence[StopCandidate], request: TripRequest) -> list[StopCandidate]:
    """The candidates with each pin no split can hold made unresolved, with the reason.

    A pin of the trip's last day, a second pin of a day, and a pin whose
    night is not after the previous day's: each is a reading the rider has to
    settle, never a night code chooses between (D-103).
    """
    resolved: dict[int, float] = {}
    checked = []
    for candidate in sorted(candidates, key=_pin_order):
        if not candidate.day_end or isinstance(candidate.outcome, UnresolvedResolution):
            checked.append(candidate)
            continue
        day = candidate.reading.day  # type: ignore[union-attr]
        at_km = night_km(candidate.outcome)
        reason = None
        if request.days is not None and day >= request.days:
            reason = (
                f"Day {day} is the trip's last of {request.days}: it ends at the route's end, "
                "so no night follows it."
            )
        elif day in resolved:
            reason = f"Day {day} is pinned by another line already; one night ends a day."
        elif any(
            (d < day and km >= at_km) or (d > day and km <= at_km) for d, km in resolved.items()
        ):
            reason = f"The night at km {at_km:g} is not in route order with the other days' nights."
        if reason is None:
            resolved[day] = at_km
            checked.append(candidate)
        else:
            checked.append(
                candidate.model_copy(update={"outcome": UnresolvedResolution(reason=reason)})
            )
    order = {c.candidate_id: index for index, c in enumerate(candidates)}
    return sorted(checked, key=lambda c: order[c.candidate_id])


def off_ride_day_issues(
    readings: Sequence[StopReading | DayEndReading], request: TripRequest
) -> list[Issue]:
    """An off-ride stop read with no day, or a day the trip does not have (D-107, D-96's bound).

    Its day is the planner's reading, as a pin's is, and checked against the
    trip's days alike: the run does not determine it, so nothing is inferred.
    """
    issues: list[Issue] = []
    for r in readings:
        if not isinstance(r, StopReading) or r.day_part not in OFF_RIDE_PARTS:
            continue
        where = {"field": r.field, "line": r.line}
        if r.day is None:
            issues.append(
                Issue(
                    "off_ride_stop_without_day",
                    "error",
                    (
                        f"{r.field} line {r.line!r} is read {r.day_part} and names no day. An item "
                        "before or after the ride belongs to the day the rider said, or the "
                        "conversation gives: read it as day, never inferred from where the place is."
                    ),
                    {**where, "day_part": r.day_part},
                )
            )
        elif request.days is not None and r.day > request.days:
            issues.append(
                Issue(
                    "off_ride_stop_past_last_day",
                    "error",
                    (
                        f"{r.field} line {r.line!r} is read as day {r.day}'s, and the trip has "
                        f"{request.days} day(s)."
                    ),
                    {**where, "day": r.day},
                )
            )
    return issues


def night_km(outcome: StopResolution) -> float:
    """Where a resolved pin's night is along the route: the area's night bin's end, or the position."""
    if isinstance(outcome, AreaResolution):
        return outcome.area.night_km
    return outcome.at_km  # type: ignore[union-attr]


def _pin_order(candidate: StopCandidate) -> tuple[int, int]:
    return (0, candidate.reading.day) if candidate.day_end else (1, 0)  # type: ignore[union-attr]
