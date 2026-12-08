"""Where a day's riding time falls along its legs, and the climbing between two points.

The rest rule excludes the final hour of riding, so the day is kept as legs: a
sequence of :class:`Leg` carrying the climbing recorded inside each, at
whatever resolution the caller supplies them. This module answers the questions
asked of them -- the riding hour at a kilometre and the kilometre at a riding
hour (``riding_h_at_km``, ``km_at_riding_h``), the climbing in a stretch
(``ascent_between``, counting only legs wholly inside it, because prorating a
straddling leg would assume its climbing evenly spread), the climbing inside the
counted hours (``ascent_within``), whether a position is on the ride or off it
at either end (``ride_position``), and the merge window around a position
(``window_km``, A-18, D-85).

Pure: legs and times come in as values.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from gpx_to_trip.pacing import AREA_STRETCH_H


@dataclass(frozen=True)
class Leg:
    """One stretch of a riding day, with the climbing recorded inside it.

    The rest rule excludes the final hour of riding, so it has to know where
    along the day that hour begins. Totals cannot say: a day that climbs early
    and descends to the finish and a day that climbs at the end have the same
    totals and different final hours. A sequence of legs can say, to whatever
    resolution the caller supplies them at.

    ``ascent_m`` is the profile's, which is flat where elevation is missing
    (D-09).
    """

    from_km: float
    to_km: float
    ascent_m: float

    def __post_init__(self) -> None:
        if self.to_km < self.from_km:
            raise ValueError("A leg cannot end before it starts")
        if self.ascent_m < 0:
            raise ValueError("ascent_m must not be negative")

    @property
    def distance_km(self) -> float:
        return self.to_km - self.from_km


# How close to the ride's own end a stop may sit and still break up riding.
# The boundary is whether any riding follows, not a distance; this is the
# metre-level slack that makes the question answerable from a plan's own
# figures, since day boundaries snap to recorded track points (D-07).
OFF_RIDE_TOLERANCE_KM = 0.1


def ascent_within(legs: Sequence[Leg], leg_times: Sequence[float], counted_h: float) -> float:
    """Climbing inside the first ``counted_h`` of riding.

    A leg only partly inside the counted stretch contributes that fraction of
    its climbing, which assumes the climb is spread evenly within the leg. The
    assumption is the caller's to control: it disappears as the legs get shorter.
    """
    remaining = counted_h
    total = 0.0
    for leg, leg_time in zip(legs, leg_times, strict=True):
        if remaining <= 0:
            break
        share = 1.0 if leg_time <= remaining else remaining / leg_time
        total += leg.ascent_m * share
        remaining -= leg_time
    return total


def ascent_between(
    from_km: float, to_km: float | None, legs: Sequence[Leg]
) -> dict[str, Any] | None:
    """The climbing over a stretch, and the steepest leg inside it.

    None where the legs cannot describe the stretch at all.
    """
    if to_km is None or not legs or to_km <= from_km:
        return None
    # Only legs wholly inside the stretch. A leg that straddles the stop
    # carries climbing from past it, and counting it would describe route the
    # rider has not reached; prorating it would assume the climbing inside it
    # is spread evenly, which the leg does not say. So a day supplied as one
    # leg has no terrain to state rather than the whole day's climbing.
    inside = [leg for leg in legs if leg.from_km >= from_km and leg.to_km <= to_km]
    if not inside:
        return None
    steepest = max(inside, key=lambda leg: leg.ascent_m)
    return {
        "from_km": inside[0].from_km,
        "to_km": inside[-1].to_km,
        "ascent_m": sum(leg.ascent_m for leg in inside),
        "steepest_leg": {
            "from_km": steepest.from_km,
            "to_km": steepest.to_km,
            "ascent_m": steepest.ascent_m,
        },
        "legs": len(inside),
    }


def riding_h_at_km(at_km: float, legs: Sequence[Leg], leg_times: Sequence[float]) -> float | None:
    """How much riding time reaches ``at_km``: the inverse of the stop placement.

    A stop that takes a discovered place takes the place's position, so the
    riding time it falls after is no longer the hour mark the rule used. Within
    the match tolerance the two differ by a few minutes, which is small enough
    not to move the stop and too large to leave a day's narrative stating the
    wrong one.

    Interpolated within the leg the position falls in, so the resolution of the
    answer is the resolution of the legs supplied -- the same limit
    ``km_at_riding_h`` has, which is what makes the two consistent.
    """
    if not legs:
        return None
    elapsed = 0.0
    for leg, leg_time in zip(legs, leg_times, strict=True):
        if at_km <= leg.to_km:
            if leg.distance_km <= 0:
                return elapsed
            share = (at_km - leg.from_km) / leg.distance_km
            return elapsed + leg_time * max(0.0, min(1.0, share))
        elapsed += leg_time
    return elapsed


def km_at_riding_h(mark_h: float, legs: Sequence[Leg], leg_times: Sequence[float]) -> float | None:
    """Where ``mark_h`` of riding reaches along the track, in kilometres.

    Interpolated within the leg it falls in, so the resolution of the answer is
    the resolution of the legs supplied.
    """
    if not legs:
        return None
    elapsed = 0.0
    for leg, leg_time in zip(legs, leg_times, strict=True):
        if elapsed + leg_time >= mark_h:
            if leg_time <= 0:
                return leg.to_km
            share = (mark_h - elapsed) / leg_time
            return leg.from_km + leg.distance_km * share
        elapsed += leg_time
    return legs[-1].to_km


def ride_position(
    at_km: float | None,
    ride_from_km: float | None,
    ride_to_km: float | None,
    tolerance_km: float = OFF_RIDE_TOLERANCE_KM,
) -> str:
    """Where a stop sits relative to the riding it would break up (D-39).

    ``"in_ride"``, ``"before_ride"``, ``"after_ride"``, or ``"unknown"``.

    The boundary is whether any riding follows the stop rather than how far
    along the route it is: a stop beyond the last metre of riding is an
    after-ride activity whatever its kilometre, and one before the first metre
    is a before-ride activity. Both are done off the bike with the bike parked,
    at one end of the day rather than during it, so neither is a break in the
    day -- the rest budget exists to break up riding and there is no riding on
    one side of them to break up.

    It is the same thought A-12 already applies at the other scale, where the
    rest rule excludes the final hour of riding from the budget it derives. One
    rule read twice, which is why the two are stated together rather than one
    being bolted onto the other.

    ``"unknown"`` where the stop carries no position or the ride's own bounds
    were not given. A stop that cannot be placed is reported as unplaced, never
    assumed to be inside the riding day (D-04).
    """
    if at_km is None or ride_from_km is None or ride_to_km is None:
        return "unknown"
    if at_km >= ride_to_km - tolerance_km:
        return "after_ride"
    if at_km <= ride_from_km + tolerance_km:
        return "before_ride"
    return "in_ride"


def window_km(
    at_km: float,
    speed_kmh: float,
    legs: Sequence[Leg] = (),
    leg_times: Sequence[float] = (),
    mark_h: float | None = None,
) -> tuple[float, float]:
    """The merge window around a position: ``AREA_STRETCH_H`` of riding either side.

    Along the day's legs where there are some, from the riding mark (A-18, D-85):
    the window a rule break may settle in and a lower mark folds within.
    Without legs -- ``resolve-stops`` reads a rider's line before any day exists
    -- it is that much riding at ``speed_kmh`` on the flat, the one figure such a
    caller has.
    """
    if legs:
        h = mark_h if mark_h is not None else riding_h_at_km(at_km, legs, leg_times)
        if h is not None:
            low = km_at_riding_h(max(0.0, h - AREA_STRETCH_H), legs, leg_times)
            high = km_at_riding_h(h + AREA_STRETCH_H, legs, leg_times)
            if low is not None and high is not None:
                return (low, high)
    reach = AREA_STRETCH_H * speed_kmh
    return (max(0.0, at_km - reach), at_km + reach)
