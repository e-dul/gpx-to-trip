"""What the stops the agent means to propose cost a day, read from the day placed with them (D-68).

The agent writes the stops it would put to the rider -- for a figure the
rider agreed ("yes, 30 min") or for the fill of a deferred answer -- and the
code prices them, so no figure the rider hears is summed by hand. Each stop
has its own minutes and its detour, riding out to the place and back (D-86);
a stop at a kilometre has no place to ride to, so no detour.

What the day becomes is not summed here: the draft's stops join the day's
resolved stops as the rider's (``drafted_candidates``), the caller builds the
day with each prefix of them, and the day's end, its room and the breaks a
stop takes in are that day's (D-85's merge included). A draft stop at a place
a stop line of the day already resolved to stands in for that line, so a
proposal priced again after the rider took it reads the day as it is.

Pure: the variant's day, the pass's places and the day's candidates come in as values.
"""

from __future__ import annotations

from collections.abc import Sequence

from gpx_to_trip.day.stops import on_day_km
from gpx_to_trip.models.base import PlaceRef
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stages import StopFit
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.reach import detour_min
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.types.stops import PricedStop

__all__ = ["drafted_candidates", "price_stops"]

# The line a draft stop's candidate quotes: no request holds it.
_DRAFT_LINE = "fit-stops draft stop"


def _place(ref: str, places: Sequence[Place]) -> Place:
    parsed = PlaceRef.parse(ref)
    key = parsed.osm_key if parsed is not None else None
    found = next((p for p in places if p.osm_key == key), None)
    if found is None:
        raise Refusal(
            "fit_stop_place_unknown",
            f"{ref} is not a place of the selection's discovery pass, so its detour is "
            "unknown. Name a place query-break or the ranking listed, or an at_km.",
            detail={"place": ref},
        )
    return found


def price_stops(
    fit: StopFit, day: DayPlan, last: bool, places: Sequence[Place], speed_kmh: float
) -> list[PricedStop]:
    """Each drafted stop's place, minutes and detour, in the draft's order.

    A stop outside the day is refused: the day built with it would not hold it.
    The day's end kilometre is the next day's but on the last day
    (``on_day_km``), and no day holds a kilometre past the route's end.
    """
    priced = []
    for stop in fit.stops:
        if stop.place is not None:
            place = _place(stop.place, places)
            at_km, name, detour = place.at_km, stop.name or place.name, detour_min(place, speed_kmh)
        else:
            at_km, name, detour = float(stop.at_km or 0.0), stop.name, 0.0
        if not on_day_km(at_km, day.start_km, day.end_km, last) or at_km > day.end_km:
            raise Refusal(
                "fit_stop_outside_the_day",
                f"{name or stop.place or f'km {at_km:.1f}'} is at km {at_km:.1f}, outside day "
                f"{day.day} (km {day.start_km:.1f}–{day.end_km:.1f}"
                + ("" if last else ", its end km the next day's start")
                + ").",
                detail={"day": day.day, "at_km": at_km},
            )
        priced.append(PricedStop(name, stop.place, at_km, stop.minutes, detour))
    return priced


def _candidate(number: int, stop: PricedStop, places: Sequence[Place]) -> StopCandidate:
    """One drafted stop as a resolved rider's stop: on the ride, at its own minutes.

    The closest existing path is ``resolve-stops``' resolution of a request
    line, and it cannot hold the invariant this exists for: **a stop no
    request line holds yet**, built only to be placed and never stored. Its
    kind is ``other``: a draft names no purpose, and only a meal's kind
    changes the merge (D-85).
    """
    line = f"{_DRAFT_LINE} {number}: {stop.name or f'km {stop.at_km:.1f}'}"
    reading = StopReading(
        field="mandatory_stops",
        line=line,
        name=stop.name,
        kind="other",
        minutes=stop.minutes,
        at_km=None if stop.place is not None else stop.at_km,
    )
    if stop.place is not None:
        place = _place(stop.place, places)
        outcome: PlaceResolution | PositionResolution = PlaceResolution(
            osm_type=place.osm_type,
            osm_id=place.osm_id,
            category=place.category,
            name=place.name,
            at_km=place.at_km,
            offset_m=place.offset_m,
        )
    else:
        outcome = PositionResolution(at_km=stop.at_km)
    return StopCandidate(
        candidate_id=candidate_id(reading.field, reading.line), reading=reading, outcome=outcome
    )


def _stands_in_for(stop: PricedStop, candidate: StopCandidate) -> bool:
    """Whether a drafted stop is the stop a resolved line already makes: its place, or its km."""
    if candidate.day_end:
        return False
    outcome = candidate.outcome
    if isinstance(outcome, PositionResolution) and outcome.area is not None:
        return stop.place == outcome.area.ref
    if stop.place is not None:
        ref = PlaceRef.parse(stop.place)
        return (
            isinstance(outcome, PlaceResolution)
            and ref is not None
            and (outcome.osm_type, outcome.osm_id) == (ref.osm_type, ref.osm_id)
        )
    return isinstance(outcome, PositionResolution) and abs(outcome.at_km - stop.at_km) < 1e-6


def drafted_candidates(
    stops: Sequence[PricedStop],
    candidates: Sequence[StopCandidate],
    places: Sequence[Place],
) -> list[list[StopCandidate]]:
    """The day's rider stops with each prefix of the draft among them: none, the first, ... all.

    A drafted stop takes the place of a line resolved to its place (or its
    kilometre), at the draft's minutes: one place is one stop.
    """
    drafted = [_candidate(n, stop, places) for n, stop in enumerate(stops, start=1)]
    prefixes = []
    for count in range(len(stops) + 1):
        taken = stops[:count]
        kept = [c for c in candidates if not any(_stands_in_for(s, c) for s in taken)]
        prefixes.append([*kept, *drafted[:count]])
    return prefixes
