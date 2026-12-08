"""Daily schedule calculations: a day's time budget and its verdict against the limits.

How the trip's time is paced -- the speed model, the rest rule, the buffer -- is
``pacing``'s; this module turns a :class:`~gpx_to_trip.pacing.TripPacing` and a
day's distance and climbing into a time budget, and checks it against limits.
``day_load`` is one day's arithmetic with no start time; ``evaluate_day`` adds
the clock times and returns ``finish_time`` with ``finish_date_offset_days``
for a finish past midnight.

``check_limits`` returns ``Issue``s with the severity that is the point --
``warning`` for a preference, ``error`` for a hard limit (D-03) -- and the limit
and value in ``detail``; an ``ascent_m`` nobody defined is considered flat,
with a ``no_elevation`` warning (D-09).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import time
from typing import Any

from gpx_to_trip.constants.route import OFF_RIDE_TOLERANCE_KM
from gpx_to_trip.legs import ride_position
from gpx_to_trip.models.request import DailyLimits
from gpx_to_trip.pacing import TripPacing
from gpx_to_trip.result import Issue
from gpx_to_trip.stop_marks import StopAddition
from gpx_to_trip.stop_plan import StopPlan
from gpx_to_trip.utils.clock import add_hours, finish_window_h


@dataclass(frozen=True)
class DaySchedule:
    """The computed time budget for one riding day."""

    day: int
    start_time: str
    # When the riding begins. The same as ``start_time`` unless something is
    # done off the bike first: a before-ride activity pushes the whole ride
    # back, and with it every arrival time an opening hour is checked against.
    riding_start_time: str
    distance_km: float
    ascent_m: float | None
    riding_time_h: float
    # Time off the bike *during* the ride: the breaks the budget pays for. A
    # before- or after-ride activity is not one of them (D-39).
    stop_time_h: float
    # The two parts of ``stop_time_h``: the day's budget, derived or stated,
    # and the named additions beside it. Kept apart because a reader of the
    # saved day has to be able to tell which minutes a rule produced.
    stop_budget_minutes: float
    stop_addition_minutes: float
    buffer_h: float
    # The day the rider rides -- riding, its breaks and the buffer -- which is
    # what ``max_day_duration_h`` bounds, and the time off the bike at either
    # end of it, which is time the rider spends and no limit was written for.
    riding_day_h: float
    off_ride_time_h: float
    total_time_h: float
    # The end of the riding day. Where there is an after-ride activity the
    # rider is not done yet, which is what ``day_end_time`` says.
    finish_time: str
    finish_date_offset_days: int
    day_end_time: str
    day_end_date_offset_days: int
    # When the rider reaches the end of the ride with the buffer unspent: the
    # buffer-free time, as each stop's ``arrival`` is. ``finish_time`` and
    # ``day_end_time`` include the buffer; quoting one beside a stop's arrival
    # without saying so published a finish 45 minutes late (D-86).
    end_arrival: str
    end_arrival_date_offset_days: int
    assumptions: dict[str, Any]
    stops: list[dict[str, Any]] = field(default_factory=list)
    stop_additions: list[dict[str, Any]] = field(default_factory=list)
    violations: list[Issue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, including the violations.

        The command line interface moves the violations into the response's
        issue list, so they do not appear twice there.
        """
        data = asdict(self)
        data["violations"] = [v.to_dict() for v in self.violations]
        return data


def evaluate_day(
    day: int,
    start_time: time,
    distance_km: float,
    ascent_m: float | None = None,
    stop_minutes: float = 0.0,
    pacing: TripPacing | None = None,
    limits: DailyLimits | None = None,
    stop_plan: StopPlan | None = None,
    stop_additions: Sequence[StopAddition] = (),
    ride_from_km: float | None = None,
    ride_to_km: float | None = None,
    detour_minutes: float = 0.0,
) -> DaySchedule:
    """Build the time budget for one riding day and check it against ``limits``.

    The day budget covers riding time, stops, and buffer. ``ascent_m`` of None
    means no ascent was defined: the day is considered flat, warned of (D-09).

    The day's stop time is one budget plus the additions named beside it
    (D-38). The budget is ``stop_plan.total_minutes`` where a plan is given and
    ``stop_minutes`` otherwise: a caller who states a budget has decided, so a
    derived figure is never added on top of a stated one. ``stop_additions``
    are what the budget does not derive -- a researched visit, a stop the rider
    asked for -- and each one adds to whichever budget applies while the budget
    keeps its own assumptions. The three figures are reported separately, so a
    day that gained a visit still shows which of its minutes A-12 produced.

    ``ride_from_km`` and ``ride_to_km`` are the ride's own bounds, and with
    them an addition with no riding on one side of it is a before- or
    after-ride activity rather than a break in the day (D-39). Its minutes
    leave the stop budget for ``off_ride_time_h`` -- time the rider still
    spends, outside the riding day ``max_day_duration_h`` bounds -- and the
    ride is pushed back by whatever is done before it, so no arrival time is
    quietly lost. Without the bounds an addition cannot be placed and stays in
    the stop budget, reported as unplaced rather than assumed to be a break.

    ``detour_minutes`` is the riding out to the day's stops and back that the
    route itself does not hold (D-86), counted as riding: it is known once the
    stops have places, so placement passes it back for the day to be timed
    again.
    """
    load = day_load(
        distance_km,
        ascent_m,
        pacing=pacing,
        limits=limits,
        stop_plan=stop_plan,
        stop_minutes=stop_minutes,
        stop_additions=stop_additions,
        ride_from_km=ride_from_km,
        ride_to_km=ride_to_km,
        detour_minutes=detour_minutes,
    )
    pacing = load.pacing
    additions = list(stop_additions)
    placed = load.placed
    riding_h, stop_h, buffer_h = load.riding_h, load.stop_h, load.buffer_h
    riding_day_h, off_ride_h, total_h = load.riding_day_h, load.off_ride_h, load.total_h
    budget_minutes, addition_minutes = load.stop_budget_minutes, load.stop_addition_minutes
    before_minutes, after_minutes = load.before_ride_minutes, load.after_ride_minutes
    off_ride_minutes = before_minutes + after_minutes

    clock = load.clock(start_time)
    load.violations.extend(check_finish(start_time, total_h, limits))

    # The pacing is the trip's, recorded once by the document holding the day
    # (the stage proposal, the plan) rather than in every day (D-94).
    assumptions: dict[str, Any] = {}
    if stop_plan is not None:
        assumptions["stops"] = stop_plan.assumptions
        assumptions["stop_budget"] = {
            "total_minutes": stop_plan.total_minutes,
            "rest_minutes": stop_plan.rest_minutes,
            "meal_minutes": stop_plan.meal_minutes,
            # What the rule produced before the stops were rounded to the
            # minute, so the derivation stays checkable against the parameters
            # above while the day's own figure is what its stops take.
            "derived_total_minutes": stop_plan.derived_total_minutes,
            "rounding_min": stop_plan.rounding_min,
            # A-12's budget for the breaks alone, the meal beside it: the
            # effort floor the day's breaks are checked against.
            "break_budget_minutes": stop_plan.break_budget_minutes,
            # A-12's food for the day beside it: the floor the day's food time
            # is read against, and what its meals share.
            "food_floor_minutes": stop_plan.food_floor_minutes,
            "absorbed_minutes": stop_plan.absorbed_minutes,
            "resupply_minutes": stop_plan.resupply_minutes,
            "counted_time_h": stop_plan.counted_h,
            "counted_ascent_m": stop_plan.counted_ascent_m,
            "excluded_tail_h": stop_plan.activity_h - stop_plan.counted_h,
        }
    else:
        assumptions["stops"] = (
            "Stop time was stated by the caller, not derived. No rest or meal stop is placed."
        )
    if additions:
        assumptions["stop_additions"] = {
            "budget_minutes": budget_minutes,
            "budget_from": "derived" if stop_plan is not None else "stated",
            "added_minutes": addition_minutes,
            "total_minutes": budget_minutes + addition_minutes,
            "basis": (
                "The day's stop time is the budget above plus the schedule's stop_additions, "
                "each named and each saying what placed it. An addition sits beside the "
                "budget rather than replacing it, so the budget keeps its own derivation."
            ),
        }
    if detour_minutes:
        assumptions["stop_detours"] = {
            "minutes": round(detour_minutes, 1),
            "basis": (
                "Riding out to the day's stops and back, summed from each stop's detour_min "
                "and counted in riding_time_h: twice each place's straight-line offset at the "
                "detour speed, so a lower bound (D-86)."
            ),
        }
    if off_ride_minutes:
        assumptions["off_ride"] = {
            "before_ride_minutes": before_minutes,
            "after_ride_minutes": after_minutes,
            "total_minutes": off_ride_minutes,
            "riding_day_h": riding_day_h,
            "ride_from_km": ride_from_km,
            "ride_to_km": ride_to_km,
            "tolerance_km": OFF_RIDE_TOLERANCE_KM,
            "basis": (
                "A stop with no riding on one side of it is done off the bike at one end of "
                "the day rather than during it, so its time is not a break the rest budget "
                "pays for (D-39). It is still time the rider spends: it is outside "
                "riding_day_h, which is what a day limit bounds, and inside total_time_h. "
                "An activity before the ride pushes riding_start_time and every arrival "
                "after it back by its own length."
            ),
        }
    return DaySchedule(
        day=day,
        start_time=clock["start_time"],
        riding_start_time=clock["riding_start_time"],
        distance_km=distance_km,
        ascent_m=ascent_m,
        riding_time_h=riding_h,
        stop_time_h=stop_h,
        stop_budget_minutes=budget_minutes,
        stop_addition_minutes=addition_minutes,
        buffer_h=buffer_h,
        riding_day_h=riding_day_h,
        off_ride_time_h=off_ride_h,
        total_time_h=total_h,
        finish_time=clock["finish_time"],
        finish_date_offset_days=clock["finish_date_offset_days"],
        day_end_time=clock["day_end_time"],
        day_end_date_offset_days=clock["day_end_date_offset_days"],
        end_arrival=clock["end_arrival"],
        end_arrival_date_offset_days=clock["end_arrival_date_offset_days"],
        assumptions=assumptions,
        stops=list(stop_plan.stops) if stop_plan else [],
        stop_additions=[
            {**addition.to_dict(), "position": position} for addition, position in placed
        ],
        violations=list(load.violations),
    )


@dataclass(frozen=True)
class DayLoad:
    """What one riding day weighs, and its verdict against the limits.

    The arithmetic every day rests on, in one place: ``evaluate_day`` adds the
    clock times and the account of its assumptions to it, and stage proposal
    runs it for every candidate day without either (D-57). The
    closest existing type is :class:`DaySchedule`, and it cannot hold the
    invariant this exists for: **a day's load with no start time**, so a day
    can be weighed before anyone knows when it begins.
    """

    pacing: TripPacing
    distance_km: float
    ascent_m: float | None
    riding_h: float
    stop_budget_minutes: float
    stop_addition_minutes: float
    before_ride_minutes: float
    after_ride_minutes: float
    stop_h: float
    buffer_h: float
    riding_day_h: float
    off_ride_h: float
    total_h: float
    placed: list[tuple[StopAddition, str]]
    violations: list[Issue]

    def clock(self, start_time: time) -> dict[str, Any]:
        """The day's clock times from its start, as a day's ``schedule`` records them.

        Four times from one start: what is done first pushes the ride back,
        the rider reaches the end of the ride when the riding and its breaks
        are done, the riding day ends a buffer later, and the rider is free
        when the after-ride activities are (D-39).
        """
        riding_start, _ = add_hours(start_time, self.before_ride_minutes / 60.0)
        finish, finish_offset = add_hours(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h
        )
        arrival, arrival_offset = add_hours(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h - self.buffer_h
        )
        day_end, day_end_offset = add_hours(start_time, self.total_h)
        return {
            "start_time": start_time.isoformat(timespec="minutes"),
            "riding_start_time": riding_start.isoformat(timespec="minutes"),
            "finish_time": finish.isoformat(timespec="minutes"),
            "finish_date_offset_days": finish_offset,
            "day_end_time": day_end.isoformat(timespec="minutes"),
            "day_end_date_offset_days": day_end_offset,
            "end_arrival": arrival.isoformat(timespec="minutes"),
            "end_arrival_date_offset_days": arrival_offset,
        }

    def to_dict(self) -> dict[str, Any]:
        """The load as a day's ``schedule`` records it, with no clock times.

        It carries ``buffer_h``, which ``validate`` reads back; the pacing is
        the trip's, recorded once by the document holding the day.
        """
        return {
            "distance_km": self.distance_km,
            "ascent_m": self.ascent_m,
            "riding_time_h": self.riding_h,
            "stop_budget_minutes": self.stop_budget_minutes,
            "stop_addition_minutes": self.stop_addition_minutes,
            "stop_time_h": self.stop_h,
            "buffer_h": self.buffer_h,
            "riding_day_h": self.riding_day_h,
            "off_ride_time_h": self.off_ride_h,
            "total_time_h": self.total_h,
            "stop_additions": [
                {**addition.to_dict(), "position": position} for addition, position in self.placed
            ],
            "violations": [v.to_dict() for v in self.violations],
        }


def day_load(
    distance_km: float,
    ascent_m: float | None = None,
    *,
    pacing: TripPacing | None = None,
    limits: DailyLimits | None = None,
    stop_plan: StopPlan | None = None,
    stop_minutes: float = 0.0,
    stop_additions: Sequence[StopAddition] = (),
    ride_from_km: float | None = None,
    ride_to_km: float | None = None,
    detour_minutes: float = 0.0,
) -> DayLoad:
    """One day's riding, stops, buffer and limit verdict (D-38, D-39).

    The stop time is one budget plus the additions beside it: the stop plan's
    where one is given, ``stop_minutes`` otherwise. An addition with no riding
    on one side of it is time off the bike at that end of the day, outside the
    riding day a duration limit bounds; without the ride's bounds it cannot be
    placed and stays in the budget, reported as unplaced. ``detour_minutes``,
    the ride out to the stops' places and back, is riding (D-86).
    """
    if distance_km < 0:
        raise ValueError("distance_km must not be negative")
    if stop_minutes < 0:
        raise ValueError("stop_minutes must not be negative")

    pacing = pacing or TripPacing()
    limits = limits or DailyLimits()

    if detour_minutes < 0:
        raise ValueError("detour_minutes must not be negative")
    riding_h = pacing.speed.riding_time_h(distance_km, ascent_m) + detour_minutes / 60.0
    budget_minutes = stop_plan.total_minutes if stop_plan else stop_minutes
    placed = [
        (addition, ride_position(addition.at_km, ride_from_km, ride_to_km))
        for addition in stop_additions
    ]
    addition_minutes = sum(addition.minutes for addition, _ in placed)
    before_minutes = sum(a.minutes for a, position in placed if position == "before_ride")
    after_minutes = sum(a.minutes for a, position in placed if position == "after_ride")
    off_ride_minutes = before_minutes + after_minutes

    # A break is time off the bike during the ride, so the off-ride activities
    # leave it. What stays is the budget plus the additions that do break up
    # riding, and the unplaced ones, which are not moved out on a guess.
    stop_h = (budget_minutes + addition_minutes - off_ride_minutes) / 60.0
    off_ride_h = off_ride_minutes / 60.0
    riding_day_h = riding_h + stop_h + pacing.buffer_h

    return DayLoad(
        pacing=pacing,
        distance_km=distance_km,
        ascent_m=ascent_m,
        riding_h=riding_h,
        stop_budget_minutes=budget_minutes,
        stop_addition_minutes=addition_minutes,
        before_ride_minutes=before_minutes,
        after_ride_minutes=after_minutes,
        stop_h=stop_h,
        buffer_h=pacing.buffer_h,
        riding_day_h=riding_day_h,
        off_ride_h=off_ride_h,
        total_h=riding_day_h + off_ride_h,
        placed=placed,
        violations=[
            *(stop_plan.findings if stop_plan else []),
            *_unplaced_addition_findings(placed),
            *_derived_stop_findings(stop_plan, ride_from_km, ride_to_km),
            *check_limits(distance_km, ascent_m, riding_day_h, limits, off_ride_h=off_ride_h),
        ],
    )


def _unplaced_addition_findings(placed: Sequence[tuple[StopAddition, str]]) -> list[Issue]:
    """Say which additions could not be tested against the ride's own ends.

    They stay in the stop budget, which is where an untested addition does
    least harm: a day that counts a break twice reads as a long day, while one
    that moved a visit out of its budget on a guess reads as a short one.
    """
    unplaced = [addition.name for addition, position in placed if position == "unknown"]
    if not unplaced:
        return []
    return [
        Issue(
            code="stop_addition_position_unknown",
            severity="warning",
            message=(
                f"{len(unplaced)} stop addition(s) carry no position, or the ride's own "
                "bounds were not given, so whether any riding follows them is unknown: "
                + ", ".join(unplaced)
                + ". Their time stays in the day's stop budget, as a break would. Give the "
                "stop an at_km, and the day a span, to have it placed."
            ),
            detail={"additions": unplaced},
        )
    ]


def _derived_stop_findings(
    stop_plan: StopPlan | None,
    ride_from_km: float | None,
    ride_to_km: float | None,
) -> list[Issue]:
    """Report a derived break that the off-ride rule would put outside the ride.

    It should be impossible: A-12 excludes the final hour of riding from the
    budget it derives, so the rule never places a mark with no riding after it.
    This is the two rules being made to agree out loud rather than by argument
    (D-39) -- if it ever fires, one of them has moved.
    """
    if stop_plan is None:
        return []
    outside = [
        {"stop": stop.get("name"), "at_km": stop.get("at_km")}
        for stop in stop_plan.stops
        if ride_position(stop.get("at_km"), ride_from_km, ride_to_km)
        in ("before_ride", "after_ride")
    ]
    if not outside:
        return []
    return [
        Issue(
            code="derived_stop_outside_the_ride",
            severity="warning",
            message=(
                f"{len(outside)} derived break(s) fall where no riding follows or precedes "
                "them, which A-12's exclusion of the final riding hour should have "
                "prevented. The rest rule and the off-ride rule disagree about the same "
                "edge; the break was left in the day's stop budget."
            ),
            detail={"stops": outside},
        )
    ]


def check_finish(start_time: time, whole_day_h: float, limits: DailyLimits | None) -> list[Issue]:
    """The day's end against the clock times the rider gave (D-74).

    ``whole_day_h`` is the whole day from ``start_time``: riding, breaks, the
    buffer and the time off the bike at either end, which is what a train at
    15:00 bounds. A breached preference is a warning, a breached hard limit an
    error, as :func:`check_limits` has them.

    The end is quoted rounded **up** to the minute, with the overrun in whole
    minutes: a day seconds past 16:40 read "ends at 16:40, after the hard
    finish of 16:40". ``window_h`` is the hours the finish allows from the
    start, so a caller measures a miss without parsing a clock time.
    """
    if limits is None:
        return []
    ends_at, offset = add_hours(start_time, _ceil_minutes(whole_day_h * 60) / 60)
    end = ends_at.isoformat(timespec="minutes") + (f" (+{offset}d)" if offset else "")
    issues = []
    for limit_field, code, severity, kind in (
        ("preferred_finish_time", "preferred_finish_exceeded", "warning", "preferred"),
        ("max_finish_time", "max_finish_exceeded", "error", "hard"),
    ):
        finish = getattr(limits, limit_field)
        window = finish_window_h(finish, start_time)
        if finish is None or window is None or whole_day_h <= window:
            continue
        over_min = _ceil_minutes((whole_day_h - window) * 60)
        issues.append(
            Issue(
                code=code,
                severity=severity,
                message=(
                    f"The day ends at {end}, {over_min} min after the {kind} finish of "
                    f"{finish.isoformat(timespec='minutes')}"
                    + (
                        ". This is a preference, not a hard limit, but it needs an explanation."
                        if severity == "warning"
                        else "."
                    )
                ),
                detail={
                    "limit": finish.isoformat(timespec="minutes"),
                    "actual": end,
                    "over_min": over_min,
                    "whole_day_h": round(whole_day_h, 4),
                    "window_h": round(window, 4),
                },
            )
        )
    return issues


def _ceil_minutes(minutes: float) -> int:
    """Whole minutes, rounded up; float noise below a microminute is not a minute."""
    return math.ceil(round(minutes, 6))


def check_limits(
    distance_km: float,
    ascent_m: float | None,
    total_time_h: float,
    limits: DailyLimits,
    off_ride_h: float = 0.0,
) -> list[Issue]:
    """Compare a day against its preferences and hard limits.

    A breached preference is a warning; a breached hard limit is an error. The
    limit and the actual value travel in the issue's detail so a caller can act
    on them without parsing the message.

    ``total_time_h`` is the day the rider rides, which is what
    ``max_day_duration_h`` bounds (D-39). ``off_ride_h`` is the time spent off
    the bike at either end of it: outside that limit, and never dropped from
    the answer, because a limit whose scope narrowed silently is a limit the
    reader thinks still holds.
    """
    violations: list[Issue] = []

    if limits.preferred_distance_km is not None and distance_km > limits.preferred_distance_km:
        violations.append(
            Issue(
                code="preferred_distance_exceeded",
                severity="warning",
                message=(
                    f"Distance {distance_km:.1f} km exceeds the preferred "
                    f"{limits.preferred_distance_km:.1f} km. This is a preference, not a "
                    "hard limit, but it needs an explanation."
                ),
                detail={"limit": limits.preferred_distance_km, "actual": distance_km},
            )
        )

    if limits.max_distance_km is not None and distance_km > limits.max_distance_km:
        violations.append(
            Issue(
                code="max_distance_exceeded",
                severity="error",
                message=(
                    f"Distance {distance_km:.1f} km exceeds the hard limit of "
                    f"{limits.max_distance_km:.1f} km."
                ),
                detail={"limit": limits.max_distance_km, "actual": distance_km},
            )
        )

    if ascent_m is None:
        violations.append(
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No ascent is defined for this day: its elevation profile is missing and "
                    "is considered flat."
                ),
            )
        )
    if limits.max_ascent_m is not None and (ascent_m or 0.0) > limits.max_ascent_m:
        violations.append(
            Issue(
                code="max_ascent_exceeded",
                severity="error",
                message=(
                    f"Ascent {ascent_m:.0f} m exceeds the hard limit of "
                    f"{limits.max_ascent_m:.0f} m."
                ),
                detail={"limit": limits.max_ascent_m, "actual": ascent_m},
            )
        )

    if limits.max_day_duration_h is not None and total_time_h > limits.max_day_duration_h:
        violations.append(
            Issue(
                code="max_duration_exceeded",
                severity="error",
                message=(
                    f"Day budget {total_time_h:.1f} h exceeds the hard limit of "
                    f"{limits.max_day_duration_h:.1f} h."
                ),
                detail={
                    "limit": limits.max_day_duration_h,
                    "actual": total_time_h,
                    "off_ride_h": off_ride_h,
                },
            )
        )

    if off_ride_h > 0 and limits.max_day_duration_h is not None:
        whole_day_h = total_time_h + off_ride_h
        if whole_day_h > limits.max_day_duration_h >= total_time_h:
            violations.append(
                Issue(
                    code="off_ride_time_passes_the_day_limit",
                    severity="warning",
                    message=(
                        f"The riding day is {total_time_h:.1f} h, inside the "
                        f"{limits.max_day_duration_h:.1f} h limit, but {off_ride_h * 60:.0f} "
                        "minutes off the bike before or after it put the rider's whole day "
                        f"at {whole_day_h:.1f} h. The limit bounds the day the rider rides "
                        "(D-39), so this is not a breach -- and it is not what the rider "
                        "asked for either, which is why it is said rather than left out."
                    ),
                    detail={
                        "limit": limits.max_day_duration_h,
                        "riding_day_h": total_time_h,
                        "off_ride_h": off_ride_h,
                        "whole_day_h": whole_day_h,
                    },
                )
            )
        else:
            violations.append(
                Issue(
                    code="day_limit_excludes_off_ride_time",
                    severity="info",
                    message=(
                        f"{off_ride_h * 60:.0f} minutes off the bike before or after the ride "
                        f"are outside the {limits.max_day_duration_h:.1f} h day limit, which "
                        f"was checked against the riding day of {total_time_h:.1f} h (D-39)."
                    ),
                    detail={
                        "limit": limits.max_day_duration_h,
                        "riding_day_h": total_time_h,
                        "off_ride_h": off_ride_h,
                        "whole_day_h": whole_day_h,
                    },
                )
            )

    return violations


# The request field each hard-limit violation is about.
LIMIT_FIELDS = {
    "max_distance_exceeded": "max_distance_km",
    "max_ascent_exceeded": "max_ascent_m",
    "max_duration_exceeded": "max_day_duration_h",
    "max_finish_exceeded": "max_finish_time",
}
