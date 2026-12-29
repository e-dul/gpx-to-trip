"""§4: how many days, and where each day ends.

A day ends at an overnight area's night (D-57): ``day_ends`` gives one end per
area, the areas holding the route's own start or end left out, so no day ends
in the area it starts in. ``starting_split`` picks, for a day count, the nights
whose days meet every hard limit -- each day read from its own start and
limits and holding the rider's stops -- closest to each day's preferred
distance (D-105), measured by
the largest distance of a day from it, then by the sum, then by the places to
stay in the nights; where no split meets the limits, the one that misses them
least. ``offered_counts`` is the day counts proposed: from the smallest that a
split meets the limits with, to the preferred distance's count plus one.

Pure: a day is assessed through the ``Assess`` callback the caller gives, so
this module reads no stop rule and no schedule. The order and the
recommendation are the agent's.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Mapping, Sequence
from math import ceil, inf
from typing import Any

from gpx_to_trip.constants.pacing import LIMIT_FIELDS
from gpx_to_trip.constants.route import MAX_DAY_COUNTS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.types.route import Assess, DayFit, Split, ViewBin

# Day counts tried where the request bounds nothing at all.
_UNBOUNDED_DAY_COUNTS: tuple[int, ...] = (1, 2, 3)

# Two figures closer than this are equal: a split's measures are sums of
# rounded kilometres.
_EPS = 1e-9


def bounded(request: TripRequest) -> bool:
    """Whether a distance, a climb or a duration bounds a day: the trip's, or any day's own."""
    return any(
        value is not None
        for limits in (request.limits, *(terms.limits for terms in request.day_terms.values()))
        for value in (
            limits.preferred_distance_km,
            limits.max_distance_km,
            limits.max_ascent_m,
            limits.max_day_duration_h,
        )
    )


def day_targets(request: TripRequest, total_km: float, count: int) -> Callable[[int], float]:
    """Each day's target distance over ``count`` days: its preferred distance, else an even share.

    A day's own preferred distance holds on that day, the trip's on the
    others (D-105); with neither, the route shared evenly.
    """

    def target(day: int) -> float:
        return request.for_day(day).limits.preferred_distance_km or total_km / count

    return target


def limit_miss(violation: Mapping[str, Any]) -> dict[str, Any] | None:
    """A hard-limit violation as a relative excess, or None where it is not one.

    A finish is measured in hours from the day's start, as check_finish
    compares it; its limit and actual stay the clock times the violation
    quotes.
    """
    detail = violation.get("detail") or {}
    field = LIMIT_FIELDS.get(violation.get("code", ""))
    clock = field == "max_finish_time"
    limit = detail.get("window_h") if clock else detail.get("limit")
    actual = detail.get("whole_day_h") if clock else detail.get("actual")
    if field is None or not limit or actual is None:
        return None
    miss = {
        "limit_name": field,
        "limit": detail["limit"] if clock else limit,
        "actual": detail["actual"] if clock else round(actual, 3),
        "excess": round((actual - limit) / limit, 4),
    }
    if clock:
        miss["over_min"] = detail.get("over_min")
    return miss


def day_ends(view: Sequence[ViewBin], areas: Sequence[StageArea]) -> list[tuple[int, StageArea]]:
    """Each area's night as the bin index a day may end after, with the area.

    An area holding the route's first or last bin is no night: a day ending
    there would end where it starts, or leave a last day that does.
    """
    if not view:
        return []
    first, last = view[0].from_km, view[-1].to_km
    index_of = {bin_.to_km: index for index, bin_ in enumerate(view)}
    return [
        (index_of[area.night_km], area)
        for area in areas
        if area.from_km > first and area.to_km < last and area.night_km in index_of
    ]


def starting_split(
    ends: Sequence[tuple[int, StageArea]],
    last_index: int,
    count: int,
    assess: Assess,
    target: Callable[[int], float],
    fixed: Mapping[int, int] | None = None,
) -> Split | None:
    """The nights for ``count`` days, or None where there are fewer nights than it needs.

    Three exact passes over the nights in route order: the smallest largest
    excess over a hard limit (0 where a split meets them all); among splits
    no worse, the smallest largest distance of a day from its ``target``;
    among those, the smallest sum of those distances, a tie to the nights
    holding more places to stay.

    ``fixed`` holds the rider's pins, a night's number to its bin index: that
    night is the only one its day may end at, and a split breaking a limit
    with it is returned flagged, never moved (D-103). A pin of a night
    ``count`` days do not have leaves no split.
    """
    fixed = fixed or {}
    nights = sorted(index for index, _ in ends)
    if count - 1 > len(nights) or any(night >= count for night in fixed):
        return None
    places = {index: area.candidates for index, area in ends}

    def steps(day: int) -> list[int]:
        if day == count:
            return [last_index]
        return [fixed[day]] if day in fixed else nights

    def fit(before: int, end: int, day: int) -> DayFit:
        return assess(before, end, day, day == count)

    # Pass 1: the smallest largest excess.
    worst: dict[int, float] = {-1: 0.0}
    for day in range(1, count + 1):
        worst = {
            end: min(
                (
                    max(value, fit(before, end, day).excess)
                    for before, value in worst.items()
                    if before < end
                ),
                default=inf,
            )
            for end in steps(day)
        }
        worst = {end: value for end, value in worst.items() if value < inf}
    excess = worst.get(last_index, inf)
    if excess == inf:
        return None

    def allowed(before: int, end: int, day: int) -> bool:
        return fit(before, end, day).excess <= excess + _EPS

    def deviation(before: int, end: int, day: int) -> float:
        return abs(fit(before, end, day).distance_km - target(day))

    # Pass 2: within that, the smallest largest distance from the target.
    largest: dict[int, float] = {-1: 0.0}
    for day in range(1, count + 1):
        largest = {
            end: min(
                (
                    max(value, deviation(before, end, day))
                    for before, value in largest.items()
                    if before < end and allowed(before, end, day)
                ),
                default=inf,
            )
            for end in steps(day)
        }
        largest = {end: value for end, value in largest.items() if value < inf}
    bound = largest[last_index]

    # Pass 3: within both, the smallest sum, then the most places to stay.
    best: dict[int, tuple[tuple[float, int], tuple[int, ...]]] = {-1: ((0.0, 0), ())}
    for day in range(1, count + 1):
        reached: dict[int, tuple[tuple[float, int], tuple[int, ...]]] = {}
        for end in steps(day):
            for before, ((total, held), path) in best.items():
                if before >= end or not allowed(before, end, day):
                    continue
                gap = deviation(before, end, day)
                if gap > bound + _EPS:
                    continue
                key = (round(total + gap, 9), held - places.get(end, 0))
                if end not in reached or key < reached[end][0]:
                    reached[end] = (key, (*path, end) if day < count else path)
        best = reached
    _, chosen = best[last_index]
    miss = None
    if excess > _EPS:
        bounds = [-1, *chosen, last_index]
        days = [(day, fit(bounds[day - 1], bounds[day], day)) for day in range(1, count + 1)]
        day, worst_fit = max(days, key=lambda item: item[1].excess)
        miss = {"day": day, **(worst_fit.miss or {})}
    return Split(count, chosen, excess <= _EPS, miss)


def offered_counts(
    request: TripRequest,
    total_km: float,
    ends: Sequence[tuple[int, StageArea]],
    last_index: int,
    assess: Assess,
    fixed: Mapping[int, int] | None = None,
) -> tuple[list[int], list[Split]]:
    """The day counts to propose, base first, and each count below them that no split meets.

    The rider's pins (``fixed``) hold in every split; a count too small to
    hold the last pinned night is no count to offer.

    A fixed ``days`` is the base; where no split of it meets the hard limits,
    the smallest count one does is added as the evidence the rider needs.
    Otherwise from that smallest count to the preferred distance's count plus
    one, at most ``MAX_DAY_COUNTS``. A request that bounds nothing tries a few
    counts, and the caller says nothing bounded them. Where no count meets
    the limits, the counts are the preferred distance's, each split the
    closest miss.
    """
    limits = request.limits
    fewest = max(fixed or {0: 0}) + 1
    if request.days is None and not bounded(request):
        return [count for count in _UNBOUNDED_DAY_COUNTS if count >= fewest] or [fewest], []

    def split(count: int) -> Split | None:
        return starting_split(
            ends, last_index, count, assess, day_targets(request, total_km, count), fixed
        )

    if request.days is not None:
        stated = split(request.days)
        if stated is not None and stated.meets_hard_limits:
            return [request.days], []
        smallest, _ = _smallest_meeting(ends, last_index, assess, split)
        added = [smallest] if smallest is not None and smallest != request.days else []
        return [request.days, *added], []
    smallest, ruled_out = _smallest_meeting(ends, last_index, assess, split)
    natural = (
        ceil(total_km / limits.preferred_distance_km) if limits.preferred_distance_km else None
    )
    floor = max(smallest if smallest is not None else (natural or 1), fewest)
    top = max(floor, natural or floor)
    return list(range(floor, top + 2))[:MAX_DAY_COUNTS], ruled_out


def _smallest_meeting(
    ends: Sequence[tuple[int, StageArea]],
    last_index: int,
    assess: Assess,
    split: Callable[[int], Split | None],
) -> tuple[int | None, list[Split]]:
    """The smallest day count a split meets the hard limits with, and the counts below it.

    None where none does: a stretch between two neighbouring nights that no
    day can ride within the limits, whatever its number, is in every split.
    """
    positions = [-1, *sorted(index for index, _ in ends), last_index]
    most = len(positions) - 1
    for before, end in itertools.pairwise(positions):
        last = end == last_index
        if not any(assess(before, end, day, last).excess <= _EPS for day in range(1, most + 1)):
            return None, []
    below: list[Split] = []
    for count in range(1, most + 1):
        found = split(count)
        if found is None:
            continue
        if found.meets_hard_limits:
            return count, below
        below.append(found)
    return None, []
