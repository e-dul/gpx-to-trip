"""§4's outline: each day count's starting split weighed, and each night's other areas (D-104).

Over more than one day the rider pins the split by its overnight areas before
any day is filled (D-103). ``outline`` gives them what to pin from: per day
count offered, the starting split ``day_split.starting_split`` picks, each day
weighed from its own start as a variant's day is (``assess_day``, its
overnight legs included), and per night the nearest area before and after,
each between the neighbouring nights, with the two days it changes. Nothing
here places a stop or weighs a preference: which area suits the rider is the
planner's to say and the rider's to choose.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.day_split import day_targets, starting_split
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import (
    AskedSplit,
    AskedSplits,
    OtherArea,
    OutlineDay,
    OutlineNight,
    OutlineSplit,
    StageArea,
)
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.pacing import TripPacing
from gpx_to_trip.pins import night_by_place
from gpx_to_trip.stage_proposal import DaySchedules, day_fit, day_schedules, pinned_nights
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.clock import quoted_duration

# A day's schedule as an outline keeps it: the rule's breaks are placed only
# once a split is pinned, and the assumptions are the variant's to state.
_LEFT_OUT = ("stops", "stop_additions", "assumptions")


def outline(
    view: Sequence[ViewBin],
    request: TripRequest,
    pacing: TripPacing,
    counts: Sequence[int],
    candidates: Sequence[StopCandidate] = (),
    context: StopContext | None = None,
    pins: Sequence[StopCandidate] = (),
) -> list[OutlineSplit]:
    """One line per day count over one, each its starting split with its nights' other areas.

    A night the rider pinned holds in every line and shows no other areas: it
    is chosen (D-103). A count with too few nights, or too few to hold the
    pins, has no line, as it has no variant.
    """
    weigh = _Weigher(view, request, pacing, candidates, context, pins)
    lines = [weigh.line(count, {}) for count in counts if count >= 2]
    return [line for line in lines if line is not None]


def asked_splits(
    view: Sequence[ViewBin],
    request: TripRequest,
    pacing: TripPacing,
    asked: AskedSplits,
    candidates: Sequence[StopCandidate] = (),
    context: StopContext | None = None,
    pins: Sequence[StopCandidate] = (),
) -> tuple[list[OutlineSplit], list[Issue]]:
    """Each split the rider weighs, weighed as an outline line, and why one could not be (D-104).

    Its named nights hold, the rider's pins hold, and every other night is
    the starting rule's. A night naming an area the pass does not hold, one
    the rider pinned elsewhere, or nights no split can keep in route order,
    leave that split out with the reason: moving a pin is the rider's, in
    their words (D-103).
    """
    weigh = _Weigher(view, request, pacing, candidates, context, pins)
    index_of = {area.area_id: index for index, area in weigh.ends}
    lines: list[OutlineSplit] = []
    issues: list[Issue] = []
    for number, asked_split in enumerate(asked.splits, start=1):
        split, not_found, placed = _placed(asked_split, weigh, request, context)
        issues += [
            Issue(
                code="asked_night_nearest_area",
                severity="warning",
                message=f"Split {number}, night {night}: {note}; the night is weighed there.",
                detail={"split": number, "night": night, "area_id": area_id},
            )
            for night, area_id, note in placed
        ]
        unknown = not_found + [
            n.area_id for n in split.nights if n.area_id is not None and n.area_id not in index_of
        ]
        moved = [
            n.night
            for n in split.nights
            if n.night in weigh.fixed and index_of.get(n.area_id) != weigh.fixed[n.night]
        ]
        reason = None
        if not_found:
            reason = "; ".join(not_found)
        elif unknown:
            reason = (
                f"it names {', '.join(unknown)}, which no overnight area of this pass is; the "
                "proposal's areas list them"
            )
        elif moved:
            reason = (
                f"night(s) {moved} are pinned elsewhere by the rider; a pin moves only once "
                "they release it"
            )
        line = (
            None
            if reason
            else weigh.line(
                split.day_count, {n.night: index_of[str(n.area_id)] for n in split.nights}
            )
        )
        if line is None and reason is None:
            reason = "no split holds its nights in route order with the rider's pins"
        if line is None:
            issues.append(
                Issue(
                    code="asked_split_not_weighed",
                    severity="warning",
                    message=f"Split {number} of {split.day_count} days was not weighed: {reason}.",
                    detail={"split": number, "day_count": split.day_count},
                )
            )
            continue
        lines.append(line)
    return lines, issues


def _placed(
    split: AskedSplit,
    weigh: _Weigher,
    request: TripRequest,
    context: StopContext | None,
) -> tuple[AskedSplit, list[str], list[tuple[int, str, str]]]:
    """The split with each night named by a place given its area (``pins.night_by_place``).

    Returns the split, the places not found with why, and each night placed in
    the nearest area, no area holding its place, with the note saying so.
    """
    areas = [area for _, area in weigh.ends]
    places = context.discovered.places if context is not None else []
    aside = context.discovered.set_aside if context is not None else []
    nights = []
    not_found: list[str] = []
    placed: list[tuple[int, str, str]] = []
    for night in split.nights:
        if night.place is None:
            nights.append(night)
            continue
        area, note = night_by_place(night.place, night.night, areas, places, request, aside)
        if area is None:
            not_found.append(str(note))
            nights.append(night)
            continue
        if note is not None:
            placed.append((night.night, area.area_id, note))
        nights.append(night.model_copy(update={"area_id": area.area_id}))
    return split.model_copy(update={"nights": nights}), not_found, placed


class _Weigher:
    """One proposal's nights and day arithmetic, a line weighed from them on demand."""

    def __init__(
        self,
        view: Sequence[ViewBin],
        request: TripRequest,
        pacing: TripPacing,
        candidates: Sequence[StopCandidate],
        context: StopContext | None,
        pins: Sequence[StopCandidate],
    ) -> None:
        self.view = view
        self.ends, self.fixed = pinned_nights(view, context, pins)
        self.schedules = day_schedules(view, self.ends, request, pacing, candidates, context)
        self.assess = day_fit(view, self.ends, request, pacing, candidates, context, self.schedules)
        self.total = view[-1].to_km - view[0].from_km
        self.request = request

    def line(self, count: int, asked: Mapping[int, int]) -> OutlineSplit | None:
        """``count``'s split with the pins and the ``asked`` nights held, the rest the rule's."""
        if any(night >= count for night in self.fixed):
            return None
        held = {**self.fixed, **asked}
        last_index = len(self.view) - 1
        target = day_targets(self.request, self.total, count)
        split = starting_split(self.ends, last_index, count, self.assess, target, held)
        if split is None:
            return None
        bounds = [-1, *split.ends, last_index]
        days = _days(self.view, bounds, 1, self.schedules, self.ends)
        deltas = [abs(d.to_km - d.from_km - target(d.day)) for d in days]
        area_at = dict(self.ends)
        return OutlineSplit(
            day_count=count,
            nights=[area_at[index].area_id for index in split.ends],
            night_sources=[_source(night, self.fixed, asked) for night in range(1, count)],
            meets_hard_limits=split.meets_hard_limits,
            largest_delta_km=round(max(deltas), 3),
            delta_sum_km=round(sum(deltas), 3),
            days=days,
            other_areas=[
                _night(self.view, bounds, night, self.ends, self.schedules)
                for night in range(1, len(bounds) - 1)
                if night not in self.fixed
            ],
        )


def _source(night: int, fixed: Mapping[int, int], asked: Mapping[int, int]) -> str:
    if night in fixed:
        return "pinned"
    return "asked" if night in asked else "starting"


def _days(
    view: Sequence[ViewBin],
    bounds: Sequence[int],
    first_day: int,
    schedules: DaySchedules,
    ends: Sequence[tuple[int, StageArea]],
) -> list[OutlineDay]:
    """The days between consecutive ``bounds``, numbered from ``first_day``."""
    area_at = dict(ends)
    last_index = len(view) - 1
    days = []
    for offset, (before, end) in enumerate(itertools.pairwise(bounds)):
        number = first_day + offset
        last = end == last_index
        schedule, _ = schedules(before, end, number, last)
        days.append(
            OutlineDay(
                day=number,
                from_km=view[before + 1].from_km,
                to_km=view[end].to_km,
                night=None if last else area_at[end].area_id,
                schedule=_kept(schedule),
            )
        )
    return days


def _night(
    view: Sequence[ViewBin],
    bounds: Sequence[int],
    night: int,
    ends: Sequence[tuple[int, StageArea]],
    schedules: DaySchedules,
) -> OutlineNight:
    """Night ``night``'s area and the nearest other area either side of it (D-104).

    Each lies between the neighbouring nights, so moving to it changes the
    two days it borders and no other; a side with none is None.
    """
    previous, here, following = bounds[night - 1], bounds[night], bounds[night + 1]
    between = sorted(index for index, _ in ends if previous < index < following)
    area_at = dict(ends)

    def other(index: int | None) -> OtherArea | None:
        if index is None:
            return None
        days = _days(view, [previous, index, following], night, schedules, ends)
        return OtherArea(
            area_id=area_at[index].area_id,
            meets_hard_limits=not any(
                v.get("severity") == "error" for d in days for v in d.schedule["violations"]
            ),
            days=days,
        )

    return OutlineNight(
        night=night,
        area_id=area_at[here].area_id,
        before=other(max((i for i in between if i < here), default=None)),
        after=other(min((i for i in between if i > here), default=None)),
    )


def _kept(schedule: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in schedule.items() if key not in _LEFT_OUT}


def outline_summary(
    lines: Sequence[OutlineSplit],
    areas: Sequence[StageArea],
    asked: Sequence[OutlineSplit] = (),
) -> dict[str, Any]:
    """The outline as ``propose-stages`` returns it, and the facts of each area it names (D-104).

    Each day and each other area's two days as a row of the figures the rider
    weighs a night by; the area's facts once, by its id. Every figure is
    copied from the proposal, none computed here.
    """
    shown = [*lines, *asked]
    named = {area_id for line in shown for area_id in line.nights} | {
        other.area_id
        for line in shown
        for night in line.other_areas
        for other in (night.before, night.after)
        if other is not None
    }
    return {
        "outline": [_line_row(line) for line in lines],
        **({"asked_splits": [_line_row(line) for line in asked]} if asked else {}),
        "outline_areas": {
            area.area_id: {
                "label": area.label,
                "settlement_rank": area.settlement_rank,
                "named_by": area.named_by,
                "name_distance_km": area.name_distance_km,
                "from_km": area.from_km,
                "to_km": area.to_km,
                "night_km": area.night_km,
                "night_offset_m": area.night_offset_m,
                "candidates": area.candidates,
                "mapped": area.mapped,
            }
            for area in areas
            if area.area_id in named
        },
    }


def _line_row(line: OutlineSplit) -> dict[str, Any]:
    return {
        "day_count": line.day_count,
        "night_sources": line.night_sources,
        "meets_hard_limits": line.meets_hard_limits,
        "largest_delta_km": line.largest_delta_km,
        "delta_sum_km": line.delta_sum_km,
        "days": [_outline_row(day) for day in line.days],
        "nights": [
            {
                "night": night.night,
                "area_id": night.area_id,
                **{
                    side: None
                    if other is None
                    else {
                        "area_id": other.area_id,
                        "meets_hard_limits": other.meets_hard_limits,
                        "days": [_outline_row(day) for day in other.days],
                    }
                    for side, other in (("before", night.before), ("after", night.after))
                },
            }
            for night in line.other_areas
        ],
    }


def _outline_row(day: OutlineDay) -> dict[str, Any]:
    schedule = day.schedule
    violations = schedule.get("violations") or []
    return {
        "day": day.day,
        "from_km": day.from_km,
        "to_km": day.to_km,
        "night": day.night,
        # With the overnight legs it borders (D-103), as the limits read it.
        "distance_km": round(schedule["distance_km"], 3),
        "detour_m": schedule.get("detour_m"),
        "ascent_m": schedule.get("ascent_m"),
        "start_time": schedule.get("start_time"),
        "finish_time": schedule.get("finish_time"),
        "riding": quoted_duration(schedule.get("riding_time_h")),
        "riding_day": quoted_duration(schedule.get("riding_day_h")),
        "breaks": [v["code"] for v in violations if v.get("severity") == "error"],
        "misses": [
            v["code"] for v in violations if str(v.get("code", "")).startswith("preferred_")
        ],
    }
