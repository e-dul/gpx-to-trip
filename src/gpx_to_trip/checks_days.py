"""The checks on a plan's days as a chain: they exist, start, measure and join up.

Each reads the plan's own figures and nothing else. Day boundaries snap to
recorded track points (D-07), so positions along the route never line up
exactly: ``_POSITION_TOLERANCE_KM`` is the margin treated as the same place.
"""

from __future__ import annotations

import itertools
from typing import Any

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.types.check_result import CheckResult
from gpx_to_trip.utils.text import join_numbers

# Day boundaries snap to recorded track points (D-07), so positions along the
# route never line up exactly. This is the margin treated as the same place.
_POSITION_TOLERANCE_KM = 0.5


def check_has_days(plan: Plan) -> CheckResult:
    if not plan.days:
        return CheckResult("has_days", "fail", "Plan contains no riding days.")

    numbers = [day.day for day in plan.days]
    if len(set(numbers)) != len(numbers):
        return CheckResult(
            "has_days",
            "fail",
            "Plan contains duplicate day numbers.",
            {"day_numbers": numbers},
        )
    return CheckResult("has_days", "pass", f"Plan contains {len(plan.days)} riding days.")


def check_start_times(plan: Plan) -> CheckResult:
    """Every riding day must have an explicit start time."""
    missing = [day.day for day in plan.days if day.start_time is None]
    if missing:
        return CheckResult(
            "explicit_start_times",
            "fail",
            f"Days without an explicit start time: {join_numbers(missing)}.",
            {"days": missing},
        )
    return CheckResult(
        "explicit_start_times", "pass", "Every riding day has an explicit start time."
    )


def check_distances_consistent(plan: Plan) -> CheckResult:
    """Each day's distance must match its own start and end position."""
    mismatched = []
    for day in plan.days:
        span = day.end_km - day.start_km
        if span < 0:
            mismatched.append({"day": day.day, "reason": "end_km before start_km"})
        elif abs(span - day.distance_km) > _POSITION_TOLERANCE_KM:
            mismatched.append(
                {
                    "day": day.day,
                    "reason": "distance_km does not match end_km minus start_km",
                    "span_km": span,
                    "distance_km": day.distance_km,
                }
            )

    if mismatched:
        return CheckResult(
            "distances_consistent",
            "fail",
            "Day distances are inconsistent with their start and end positions.",
            {"days": mismatched},
        )
    return CheckResult(
        "distances_consistent", "pass", "Day distances match their start and end positions."
    )


def check_trip_is_continuous(plan: Plan) -> CheckResult:
    """The days must chain into one journey along the supplied route.

    Every other check here looks at a single day. A plan can pass all of them
    while leaving a stretch of route in no day at all, or putting it in two --
    which R-01 forbids, since the supplied track is the backbone and its travel
    order is preserved. Judging whether the trip makes sense as a whole is the
    agent's job; confirming that it is one unbroken journey is code's.
    """
    if not plan.days:
        # check_has_days already reports this; repeating it would double the
        # failure for one cause.
        return CheckResult("trip_is_continuous", "pass", "No riding days to chain.")

    days = sorted(plan.days, key=lambda day: day.day)

    numbers = [day.day for day in days]
    expected = list(range(1, len(days) + 1))
    if numbers != expected:
        return CheckResult(
            "trip_is_continuous",
            "fail",
            f"Day numbers are not consecutive from 1: {join_numbers(numbers)}.",
            {"day_numbers": numbers, "expected": expected},
        )

    breaks: list[dict[str, Any]] = []
    for previous, current in itertools.pairwise(days):
        delta = current.start_km - previous.end_km
        if abs(delta) <= _POSITION_TOLERANCE_KM:
            continue
        breaks.append(
            {
                "between_days": [previous.day, current.day],
                "reason": "gap" if delta > 0 else "overlap",
                "ends_at_km": previous.end_km,
                "resumes_at_km": current.start_km,
                "size_km": abs(delta),
            }
        )

    covered_km = days[-1].end_km - days[0].start_km
    detail: dict[str, Any] = {
        "first_day_starts_at_km": days[0].start_km,
        "last_day_ends_at_km": days[-1].end_km,
        "covered_km": covered_km,
    }

    if breaks:
        gaps = sum(1 for entry in breaks if entry["reason"] == "gap")
        overlaps = len(breaks) - gaps
        return CheckResult(
            "trip_is_continuous",
            "fail",
            (
                f"The riding days do not chain into one journey: {gaps} gaps and "
                f"{overlaps} overlaps between consecutive days."
            ),
            {**detail, "breaks": breaks},
        )

    if days[0].start_km > _POSITION_TOLERANCE_KM:
        return CheckResult(
            "trip_is_continuous",
            "warn",
            (
                f"The days chain correctly, but the first starts {days[0].start_km:.1f} km "
                "along the track. Confirm that skipping the start is intended."
            ),
            detail,
        )

    return CheckResult(
        "trip_is_continuous",
        "pass",
        f"{len(days)} riding days chain into one journey covering {covered_km:.1f} km.",
        detail,
    )
