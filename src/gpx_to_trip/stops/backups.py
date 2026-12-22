"""What a day has between and around its stops: backups and service gaps (D-88, A-20).

``day_backups`` lists the food and supplies between each pair of the day's
stops, ``supplies_gaps`` the stretches with no supplies place longer than a
limit, ``meal_reading`` the food a ride's meal has to choose from, or its
gap, and
``only_service_removed`` says where a declined place was the only one, and
``rest_at_stop`` what a rider's rest at a natural place has beside it. Backups
take no time in the day.

Nothing here touches the network.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from typing import Any

from gpx_to_trip import survey
from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.constants.stops import (
    BACKUP_CATEGORIES,
    BACKUPS_PER_STRETCH,
    MEAL_OPTIONS,
    REST_AT_STOP_M,
)
from gpx_to_trip.models.stops import NearestCandidate, PlannedStop, StretchBackups
from gpx_to_trip.reach import detour_min
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.result import Issue
from gpx_to_trip.utils.geo import Point, haversine_m

__all__ = [
    "day_backups",
    "meal_reading",
    "only_service_removed",
    "rest_at_stop",
    "supplies_gaps",
]


def day_backups(
    stops: Sequence[PlannedStop],
    discovered: Discovered,
    from_km: float,
    to_km: float,
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
) -> list[StretchBackups]:
    """The food and supplies between each pair of the day's stops (D-88, A-20).

    The day is cut at its start, at every stop with a position and at its end;
    a stretch holds the places of ``BACKUP_CATEGORIES`` strictly inside it, the
    stops' own places left out, and lists the first ``BACKUPS_PER_STRETCH`` by
    detour, then along the route. One object matched in both categories counts
    once. Backups take no time in the day: a rider who wants a shop as a stop
    says so in ``resupply_every`` with minutes, and placement makes it one.
    """
    taken = {
        stop.placement.place_ref
        for stop in stops
        if stop.placement is not None and stop.placement.place_ref
    }
    cuts = _stop_cuts(stops, from_km, to_km)
    services: dict[str, Place] = {}
    for place in discovered.places:
        ref = place.place_ref
        if place.category in BACKUP_CATEGORIES and ref not in taken:
            services.setdefault(ref, place)
    stretches = []
    for lo, hi in itertools.pairwise(cuts):
        inside = sorted(
            (p for p in services.values() if lo < p.at_km < hi),
            key=lambda p: (p.offset_m, p.at_km, p.osm_id),
        )
        stretches.append(
            StretchBackups(
                from_km=lo,
                to_km=hi,
                found=len(inside),
                places=[
                    NearestCandidate(
                        category=place.category,
                        name=place.name,
                        what=", ".join(
                            f"{key}={value}"
                            for key, value in survey.identifying_tags(
                                place, CATEGORIES[place.category]
                            ).items()
                        )
                        or None,
                        at_km=place.at_km,
                        delta_km=round(place.at_km - lo, 3),
                        offset_m=place.offset_m,
                        detour_min=round(detour_min(place, speed_kmh), 1),
                        osm_type=place.osm_type,
                        osm_id=place.osm_id,
                        source_ids=list(discovered.source_ids.get(place.category, [])),
                    )
                    for place in inside[:BACKUPS_PER_STRETCH]
                ],
            )
        )
    return stretches


def supplies_gaps(
    discovered: Discovered, from_km: float, to_km: float, longer_than_km: float
) -> list[tuple[float, float]] | None:
    """The day's stretches with no ``supplies`` place longer than ``longer_than_km`` (D-88).

    Between consecutive supplies places, the day's ends included, among
    everything discovery found within the category's radius. None where the
    pass did not search supplies: a gap nothing looked for is unknown, not a
    stretch without a shop.
    """
    if "supplies" not in discovered.radius_m:
        return None
    marks = sorted(
        p.at_km for p in discovered.places if p.category == "supplies" and from_km < p.at_km < to_km
    )
    bounds = [from_km, *marks, to_km]
    return [
        (round(lo, 3), round(hi, 3))
        for lo, hi in itertools.pairwise(bounds)
        if hi - lo > longer_than_km + 1e-9
    ]


def _stop_cuts(stops: Sequence[PlannedStop], from_km: float, to_km: float) -> list[float]:
    """Where the day's stretches between stops begin and end, as ``day_backups`` cuts them."""
    return sorted(
        {
            round(from_km, 3),
            round(to_km, 3),
            *(
                round(stop.at_km, 3)
                for stop in stops
                if stop.at_km is not None and from_km < stop.at_km < to_km
            ),
        }
    )


def only_service_removed(
    stops: Sequence[PlannedStop],
    discovered: Discovered,
    from_km: float,
    to_km: float,
    lost: Sequence[tuple[Place, str]],
) -> list[Issue]:
    """A change that leaves a stretch's only shop or food place to no stop (D-89).

    ``lost`` pairs each service a change took a stop away from -- a break
    moved or settled off it, a mark folded away from it -- with the change in
    words. It is a finding where, after the change, no stop takes the place
    and it is the only one of its category inside the stretch between the
    day's stops that holds it: the rider loses the one stop there was to
    resupply at, and the plan lists it as a backup only. A warning, put to the
    rider, never undone by code.
    """
    taken = {
        stop.placement.place_ref
        for stop in stops
        if stop.placement is not None and stop.placement.place_ref
    }
    cuts = _stop_cuts(stops, from_km, to_km)
    issues: list[Issue] = []
    seen: set[str] = set()
    for place, change in lost:
        ref = place.place_ref
        if ref in taken or ref in seen or place.category not in BACKUP_CATEGORIES:
            continue
        lo = max((c for c in cuts if c < place.at_km), default=round(from_km, 3))
        hi = min((c for c in cuts if c > place.at_km), default=round(to_km, 3))
        alike = {
            p.osm_key
            for p in discovered.places
            if p.category == place.category and lo < p.at_km < hi and p.place_ref not in taken
        }
        if alike != {place.osm_key}:
            continue
        seen.add(ref)
        name = survey.place_label(place, CATEGORIES[place.category])
        what = "shop" if place.category == "supplies" else "food place"
        issues.append(
            Issue(
                code="only_service_removed",
                severity="warning",
                message=(
                    f"{change[0].upper()}{change[1:]}, so {name} (km {place.at_km:.1f}), the only "
                    f"{what} between km {lo:g} and km {hi:g}, is no stop's: the plan lists it "
                    "as a backup only. Put it to the rider before the plan is saved."
                ),
                detail={
                    "ref": ref,
                    "name": place.name,
                    "category": place.category,
                    "at_km": place.at_km,
                    "stretch_km": [lo, hi],
                    "change": change,
                },
            )
        )
    return issues


def meal_reading(
    stop: PlannedStop, discovered: Discovered, window_km: float, speed_kmh: float
) -> dict[str, Any] | None:
    """What the rider is asked about a ride's meal whose place they have not picked (D-88).

    A stop of the ride serving the meal -- the rule's, a rider's meal line
    that stayed a position, or a stop a meal folded into -- unless a decision
    placed it on a ``food`` place: that place is the rider's pick. Its merge
    window is ``window_km`` either side. Where the window holds food, the
    reading is ``meal_choice``: the food in it, named first, then nearest the
    meal's kilometre, capped at ``MEAL_OPTIONS`` with ``found`` the count, each
    priced by its detour at ``speed_kmh``; none is researched. Where it holds
    none, ``meal_in_food_gap``: the nearest food either way and the shops in
    the window, between which the rider is asked a shop meal, an earlier or a
    later one. None where food was not searched (unknown, not a gap) and for a
    meal before or after the ride, whose place is the town's (D-107).
    """
    if stop.at_km is None or "food" not in discovered.radius_m:
        return None
    if stop.kind != "meal" and "meal" not in stop.purposes:
        return None
    if stop.day_part in ("before_ride", "after_ride"):
        return None
    placement = stop.placement
    own = placement.place_ref if placement is not None else None
    food = [p for p in discovered.places if p.category == "food"]
    own_food = own is not None and any(p.place_ref == own for p in food)
    if own_food and placement is not None and placement.placed_by == "decision":
        return None
    lo, hi = stop.at_km - window_km, stop.at_km + window_km
    at = stop.at_km
    inside = sorted(
        (p for p in food if lo <= p.at_km <= hi),
        key=lambda p: (p.name is None, abs(p.at_km - at), p.offset_m, p.place_ref),
    )
    reading: dict[str, Any] = {
        "stop": stop.name,
        "at_km": stop.at_km,
        "place": own,
        "window_km": [round(max(lo, 0.0), 3), round(hi, 3)],
    }
    if inside:
        return {
            "reading": "meal_choice",
            **reading,
            "food": [
                {
                    **_named(p),
                    "place": p.place_ref,
                    "detour_min": round(detour_min(p, speed_kmh), 1),
                }
                for p in inside[:MEAL_OPTIONS]
            ],
            "found": len(inside),
        }
    before = max((p for p in food if p.at_km < lo), key=lambda p: p.at_km, default=None)
    after = min((p for p in food if p.at_km > hi), key=lambda p: p.at_km, default=None)
    return {
        "reading": "meal_in_food_gap",
        **reading,
        "food_before": _named(before) if before is not None else None,
        "food_after": _named(after) if after is not None else None,
        "shops_in_window": sum(
            1 for p in discovered.places if p.category == "supplies" and lo <= p.at_km <= hi
        ),
    }


def _named(place: Place) -> dict[str, Any]:
    """A place as a reading names it: its name, else what it is, and its kilometre."""
    return {"name": survey.place_label(place, CATEGORIES[place.category]), "at_km": place.at_km}


def rest_at_stop(stop: PlannedStop, discovered: Discovered) -> dict[str, Any] | None:
    """What a rider's rest at a natural place has beside it to rest at (D-65).

    A rider's stop (a ``candidate_id``) for a rest, whose place is a discovered
    ``natural`` one -- a saddle, a peak, a lake: every ``rest`` place within
    ``REST_AT_STOP_M`` of it, named or not, by kind and distance, nearest first.
    A description of the stop, never an alternative: nothing in it is offered
    as a place elsewhere. An empty list says none was found there. None where
    rest was not searched (unknown, not none) or the stop is not that case.
    """
    if stop.candidate_id is None or "rest" not in (stop.kind, *stop.purposes):
        return None
    place_ref = stop.placement.place_ref if stop.placement is not None else None
    if place_ref is None or "rest" not in discovered.radius_m:
        return None
    own = next(
        (p for p in discovered.places if p.category == "natural" and p.place_ref == place_ref),
        None,
    )
    if own is None:
        return None
    category = CATEGORIES["rest"]
    at = Point(own.lat, own.lon)
    near = sorted(
        (
            (haversine_m(at, Point(p.lat, p.lon)), p)
            for p in discovered.places
            if p.category == "rest"
        ),
        key=lambda pair: pair[0],
    )
    facilities = []
    for distance, place in near:
        if distance > REST_AT_STOP_M:
            break
        what = next(iter(survey.identifying_tags(place, category).values()), "rest")
        facilities.append(
            {
                "kind": what.replace("_", " "),
                "name": place.name,
                "distance_m": round(distance),
                "tags": place.tags,
            }
        )
    return {
        "stop": stop.name,
        "at_km": stop.at_km,
        "within_m": REST_AT_STOP_M,
        "facilities": facilities,
    }
