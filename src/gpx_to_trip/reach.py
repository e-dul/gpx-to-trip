"""What it costs to reach a place and which candidates are in reach of a stop.

A detour is ridden out to the place and back, so ``detour_min`` is the minutes
of that at the detour speed (D-86), and ``in_reach`` lists the candidates inside
a stop's window with the figures it chose them on: their weight (D-87), their
detour and what the run's research established. ``cheapest_to_reach`` is the
nearest-first reading discovery uses to answer a category.

Pure: places come in as values.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from gpx_to_trip import hours
from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.hours import Verdict
from gpx_to_trip.local_facts import LocalFacts
from gpx_to_trip.types.places import Place
from gpx_to_trip.utils.clock import Moment
from gpx_to_trip.weights import CandidateWeight, candidate_weight, is_researched, purpose_of

__all__ = [
    "DETOUR_FACTOR",
    "InReach",
    "cheapest_to_reach",
    "detour_min",
    "in_reach",
]


# A detour is ridden out to the place and back: twice its straight-line offset
# from the track, in minutes at the detour speed -- the rider's avg_speed_kmh
# or the flat speed (D-86). Straight, so a lower bound:
# whether a road follows it is unknown. It replaces D-31's reach budget, which
# bounded a fortress and a roadside chapel alike by a cost in metres that never
# appeared in the day's time; the category radius is the one bound now, and
# nothing past it is discovered.
DETOUR_FACTOR = 2.0


def detour_min(place: Place, speed_kmh: float) -> float:
    """Riding out to ``place`` and back, in minutes at ``speed_kmh``: a lower bound."""
    return DETOUR_FACTOR * place.offset_m / 1000.0 / speed_kmh * 60.0


@dataclass(frozen=True)
class InReach:
    """One place a break could take, with the figures it would be placed on.

    The closest existing type is :class:`StopMatch`, which records the one
    place a stop *took*; this is every place it *could* take, which the match
    discards after ranking (D-60: a recorded run computed Tkalnia's reach cost
    by hand to settle a break).
    """

    place: Place
    detour_min: float
    weight: CandidateWeight
    hours: Verdict


def in_reach(
    places: Sequence[Place],
    categories: Sequence[str],
    window: tuple[float, float],
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
    at_time: Moment | None = None,
    *,
    kind: str = "rest",
    priority: Collection[str] = (),
    prefer: Collection[str] = (),
    local_facts: LocalFacts | None = None,
) -> list[InReach]:
    """The places of ``categories`` inside ``window``, best first, as ``match_stops`` orders them.

    By weight, then the smaller detour, hours read at ``at_time`` (D-87, D-40,
    D-86). Read, never applied: which one a break takes is the adjust step's.
    """
    low, high = window
    found = []
    for place in places:
        if place.category not in categories or not low <= place.at_km <= high:
            continue
        verdict = hours.read_place(place, at_time, local_facts)
        weight = candidate_weight(
            place,
            is_researched(place, researched),
            verdict.shut,
            purpose=purpose_of(kind),
            priority=priority,
            prefer=prefer,
        )
        found.append(InReach(place, detour_min(place, speed_kmh), weight, verdict))
    middle = (low + high) / 2.0
    return sorted(
        found,
        key=lambda e: (
            -e.weight.value,
            e.place.offset_m,
            abs(e.place.at_km - middle),
            e.place.key,
        ),
    )


def cheapest_to_reach(
    places: Sequence[Place],
    limit: int,
    at_km: float | None = None,
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
) -> list[tuple[Place, float]]:
    """The ``limit`` places quickest to reach, with their detour, listed along the route.

    The smallest detour first, then -- from a point -- the nearest along the
    route (D-86); over a stretch distance along it is not the question.
    Choosing by detour and only then ordering by kilometre is what keeps a list
    cut short from favouring one end of the stretch or one side of the point.
    """

    def key(place: Place) -> tuple[float, float, tuple[str, int, str]]:
        along = abs(place.at_km - at_km) if at_km is not None else 0.0
        return (place.offset_m, along, place.key)

    chosen = sorted(places, key=key)[: max(limit, 0)]
    return [
        (place, detour_min(place, speed_kmh))
        for place in sorted(chosen, key=lambda place: (place.at_km, place.key))
    ]
