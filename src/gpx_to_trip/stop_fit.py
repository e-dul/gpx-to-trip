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
from dataclasses import dataclass
from typing import Any

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stages import StopFit
from gpx_to_trip.reach import detour_min
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Refusal

__all__ = ["PricedStop", "Pricing", "price_stops"]


@dataclass(frozen=True)
class PricedStop:
    """One drafted stop with what it costs the day.

    The closest existing type is :class:`~.reach.InReach`, and it cannot hold
    the invariant this exists for: **the rider's minutes beside the detour** --
    a place in reach is priced against a break's minutes, this against what
    the agent proposes the rider spend there.
    """

    name: str | None
    place: str | None
    at_km: float
    minutes: float
    detour_min: float

    @property
    def cost_min(self) -> float:
        return self.minutes + self.detour_min


@dataclass(frozen=True)
class Pricing:
    """A draft's stops priced against one day's room.

    The closest existing type is a ``spare_time`` entry, and it cannot hold
    the invariant this exists for: **the room set against named stops, each
    costing its detour** -- the entry says how much room a day has, this what
    a proposal would spend of it, in the order it would spend it.
    """

    day: int
    stops: list[PricedStop]
    detour_speed_kmh: float
    agreed_minutes: float | None
    room_minutes: float | None
    buffer_minutes: float | None

    @property
    def total_min(self) -> float:
        return sum(stop.cost_min for stop in self.stops)

    @property
    def fit_count(self) -> int | None:
        """How many stops, in order, fit the room; None where the room is unknown."""
        if self.room_minutes is None:
            return None
        spent, count = 0.0, 0
        for stop in self.stops:
            spent += stop.cost_min
            if spent > self.room_minutes + 1e-9:
                break
            count += 1
        return count

    def to_dict(self) -> dict[str, Any]:
        total = self.total_min
        running = 0.0
        rows = []
        for stop in self.stops:
            running += stop.cost_min
            rows.append(
                {
                    "name": stop.name,
                    "place": stop.place,
                    "at_km": round(stop.at_km, 3),
                    "minutes": stop.minutes,
                    "detour_min": round(stop.detour_min, 1),
                    "cost_min": round(stop.cost_min, 1),
                    "running_min": round(running, 1),
                }
            )
        return {
            "day": self.day,
            "detour_speed_kmh": self.detour_speed_kmh,
            "stops": rows,
            "minutes": round(sum(stop.minutes for stop in self.stops), 1),
            "detour_min": round(sum(stop.detour_min for stop in self.stops), 1),
            "total_min": round(total, 1),
            "agreed_minutes": self.agreed_minutes,
            "over_agreed_min": (
                None if self.agreed_minutes is None else round(total - self.agreed_minutes, 1)
            ),
            "buffer_minutes": self.buffer_minutes,
            "room_minutes": self.room_minutes,
            "room_left_min": (
                None if self.room_minutes is None else round(self.room_minutes - total, 1)
            ),
            "fit_count": self.fit_count,
        }


def _place(ref: str, places: Sequence[Place]) -> Place:
    osm_type, _, osm_id = ref.partition("/")
    found = next((p for p in places if p.osm_type == osm_type and p.osm_id == int(osm_id)), None)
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

    ``room`` is the day's ``spare_time`` entry, None where the day has none
    (no deadline, or no room). A stop outside the day is refused: it would be
    priced against another day's room.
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
    )
