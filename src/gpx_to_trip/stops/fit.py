"""What the stops the agent means to propose cost a day, against the room the rider has (D-68).

The agent writes the stops it would put to the rider -- for a figure the
rider agreed ("yes, 30 min") or for the fill of a deferred answer -- and the
code prices them, so no total the rider hears is summed by hand. A stop costs
its own minutes and its detour, riding out to the place and back (D-86): an
agreed figure is day time. A stop at a kilometre has no place to ride to, so
no detour. The fill takes the stops in their order while the running cost
fits the room, which the buffer is already out of.

Pure: the variant's day, the pass's places and the day's room come in as values.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.models.base import PlaceRef
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stages import StopFit
from gpx_to_trip.reach import detour_min
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.types.stops import PricedStop, Pricing

__all__ = ["price_stops"]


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
    fit: StopFit,
    day: DayPlan,
    places: Sequence[Place],
    speed_kmh: float,
    room: Mapping[str, Any] | None,
) -> Pricing:
    """Each drafted stop's minutes, detour and cost, against ``day``'s ``room`` entry.

    ``room`` is the day's ``spare_time`` entry; its room is None on a day with
    no deadline, and at or below zero on one with none left, where nothing
    fits. A stop outside the day is refused: it would be priced against
    another day's room.
    """
    priced = []
    for stop in fit.stops:
        if stop.place is not None:
            place = _place(stop.place, places)
            at_km, name, detour = place.at_km, stop.name or place.name, detour_min(place, speed_kmh)
        else:
            at_km, name, detour = float(stop.at_km or 0.0), stop.name, 0.0
        if not day.start_km - 1e-9 <= at_km <= day.end_km + 1e-9:
            raise Refusal(
                "fit_stop_outside_the_day",
                f"{name or stop.place or f'km {at_km:.1f}'} is at km {at_km:.1f}, outside day "
                f"{day.day} (km {day.start_km:.1f}–{day.end_km:.1f}).",
                detail={"day": day.day, "at_km": at_km},
            )
        priced.append(PricedStop(name, stop.place, at_km, stop.minutes, detour))
    return Pricing(
        day=day.day,
        stops=priced,
        detour_speed_kmh=speed_kmh,
        agreed_minutes=fit.agreed_minutes,
        room_minutes=None if room is None else room.get("room_minutes"),
        buffer_minutes=None if room is None else room.get("buffer_minutes"),
        day_end_time=None if room is None else room.get("day_end_time"),
    )
