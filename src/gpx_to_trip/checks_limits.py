"""The checks of a day against the request's limits and preferences.

``check_hard_limits`` recomputes each day's budget from the plan's own
distances, stops and detours rather than trusting a stored figure.
``check_off_preferred_days_give_a_reason`` warns on a day more than
``_BOUNDARY_TOLERANCE_KM`` off the preferred distance with no
``boundary_reason`` (R-07).
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from gpx_to_trip.day_figures import overnight_legs, plan_day_loads, stored_float
from gpx_to_trip.day_load import check_finish, check_limits
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.types.check_result import CheckResult
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.result import Issue
from gpx_to_trip.utils.clock import clock_text

# How far from the preferred distance a day may end before its boundary needs a
# reason: one route-bins row, the width a stage boundary is chosen at (D-23).
# A constant rather than the stages document's figure, because a plan on the
# rider's own boundaries has no stages document (D-59).
_BOUNDARY_TOLERANCE_KM = 1.0


# A check an unknown figure leaves undecided: a limit, or a preference.
_UNVERIFIABLE_CODES = (
    "max_day_duration_unverifiable",
    "overnight_detour_unverifiable",
    "preferred_finish_unverifiable",
)
_UNVERIFIABLE_LIMITS = ("max_day_duration_unverifiable", "overnight_detour_unverifiable")


def check_hard_limits(plan: Plan, pacing: TripPacing) -> CheckResult:
    """Re-check every day against the request's limits, independent of stored output.

    The day's time holds its stops' detours as riding (D-86), and its distance
    the ride back from the night before and out to its own night, half of
    each night's detour (D-49, D-103); a night whose offset is not recorded
    leaves the day's limits unverifiable. An ascent not
    defined is considered flat and warned of (D-09). A missing buffer is neither zero nor a pass: the day
    without it fails where it is past a time limit and is unverifiable where
    it is not; a preferred finish it does not pass is unverifiable too, never
    met (D-74).

    The day a limit bounds is the day the rider rides, so a stop with no riding
    on one side of it is counted as time off the bike at one end of the day
    rather than as a break inside it (D-39). The split is recomputed from the
    plan's own positions here, as every other figure in this check is: a
    schedule that said otherwise would be the stored output this check exists
    not to trust.

    The load is :func:`day_figures.plan_day_loads`, the figures §7 reads as well,
    so the check and the figures never differ (D-108).

    The one thing read rather than recomputed is **how** a day was paced. A day
    records its pacing whole, and recomputing it at another -- the project's
    own parameters for a day the rider's average paced (A-05a) -- would check
    it against a model it was never built with. The pacing is an input like the
    limits themselves, not stored output. A day that recorded none is checked
    at the caller's pacing, and the check says which model each day used.
    """
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    unverifiable: list[dict[str, Any]] = []
    flat: list[dict[str, Any]] = []
    off_ride: list[dict[str, Any]] = []
    models: dict[int, str] = {}

    loads = plan_day_loads(plan, pacing)
    legs = overnight_legs(plan)
    for day in plan.days:
        load = loads[day.day]
        unknown_nights = legs[day.day][1]
        models[day.day] = load.pacing.speed.model_name
        off_ride.extend(
            {
                "day": day.day,
                "stop": addition.name,
                "at_km": addition.at_km,
                "position": position,
                "duration_min": addition.minutes,
            }
            for addition, position in load.placed
            if position in ("before_ride", "after_ride")
        )
        buffer_h = stored_float(day.schedule, "buffer_h")
        known_h = load.riding_day_h
        off_ride_h = load.off_ride_h
        terms = plan.request.for_day(day.day)
        limits = terms.limits
        start = day.start_time or terms.start_time
        found = [
            *check_limits(load.distance_km, load.ascent_m, known_h, limits, off_ride_h=off_ride_h),
            *check_finish(start, known_h + off_ride_h, limits),
        ]
        if (
            buffer_h is None
            and (limits.max_day_duration_h is not None or limits.max_finish_time is not None)
            and not any(v.code in ("max_duration_exceeded", "max_finish_exceeded") for v in found)
        ):
            found.append(
                Issue(
                    code="max_day_duration_unverifiable",
                    severity="warning",
                    message="This day records no buffer, so its time limit cannot be checked.",
                    detail={"limit": limits.max_day_duration_h, "actual": None},
                )
            )
        if unknown_nights and not any(v.severity == "error" for v in found):
            found.append(
                Issue(
                    code="overnight_detour_unverifiable",
                    severity="warning",
                    message=(
                        "The ride to and from "
                        + " and ".join(unknown_nights)
                        + " records no offset from the track, so this day's limits are "
                        "checked without it."
                    ),
                    detail={"areas": unknown_nights, "actual": None},
                )
            )
        # A preference over an unknown buffer is as unknown as a limit: never met.
        if (
            buffer_h is None
            and limits.preferred_finish_time is not None
            and not any(v.code == "preferred_finish_exceeded" for v in found)
        ):
            preferred = clock_text(limits.preferred_finish_time)
            found.append(
                Issue(
                    code="preferred_finish_unverifiable",
                    severity="warning",
                    message=(
                        "This day records no buffer, so whether it ends by the preferred "
                        f"finish of {preferred} cannot be checked."
                    ),
                    detail={"limit": preferred, "actual": None},
                )
            )
        for violation in found:
            entry = {"day": day.day, **asdict(violation)}
            if violation.severity == "error":
                errors.append(entry)
            elif violation.code in _UNVERIFIABLE_CODES:
                unverifiable.append(entry)
            elif violation.code == "no_elevation":
                flat.append(entry)
            elif violation.severity == "warning":
                warnings.append(entry)

    if errors:
        return CheckResult(
            "hard_limits_respected",
            "fail",
            f"{len(errors)} hard limit violations remain in the plan.",
            {
                "violations": errors,
                "preference_violations": warnings,
                "unverifiable_limits": unverifiable,
                "considered_flat": flat,
                "off_ride_activities": off_ride,
                "speed_models": models,
            },
        )
    if unverifiable or warnings or flat:
        if unverifiable:
            hard = sum(e["code"] in _UNVERIFIABLE_LIMITS for e in unverifiable)
            counted = " and ".join(
                part
                for part in (
                    f"{hard} hard limit check(s)" if hard else "",
                    f"{len(unverifiable) - hard} preference check(s)"
                    if len(unverifiable) > hard
                    else "",
                )
                if part
            )
            message = (
                f"{counted} could not be made, so whether they are respected is unknown: "
                + " ".join(f"Day {entry['day']}: {entry['message']}" for entry in unverifiable)
                + (
                    f" {len(warnings)} preference(s) are exceeded as well and need an explanation."
                    if warnings
                    else ""
                )
            )
        elif warnings:
            message = (
                f"Hard limits are respected, but {len(warnings)} preferences are exceeded "
                "and need an explanation."
            )
        else:
            message = "All recorded limits and preferences are respected."
        if flat:
            message += "".join(f" Day {entry['day']}: {entry['message']}" for entry in flat)
        return CheckResult(
            "hard_limits_respected",
            "warn",
            message,
            {
                "preference_violations": warnings,
                "unverifiable_limits": unverifiable,
                "considered_flat": flat,
                "off_ride_activities": off_ride,
                "speed_models": models,
            },
        )
    return CheckResult(
        "hard_limits_respected",
        "pass",
        "All recorded limits and preferences are respected."
        + (
            f" {len(off_ride)} stop(s) with no riding on one side of them were counted as "
            "time off the bike at one end of the day, outside the day limit (D-39)."
            if off_ride
            else ""
        ),
        {"off_ride_activities": off_ride, "speed_models": models},
    )


def check_off_preferred_days_give_a_reason(plan: Plan) -> CheckResult:
    """A day off the preferred distance says why it ends where it does (R-07).

    Procedure §4's rule made a check: undershoot where the climbing pays for it,
    overshoot where no overnight area sits nearer, and record the reason with
    the boundary either way. Every day, the last included -- the route's end is
    a reason like any other, and one rule is easier to follow than one with an
    exception. A warning: the figures stand, the explanation is what is missing.
    """
    code = "off_preferred_days_give_a_reason"
    preferred_on = {
        day.day: plan.request.for_day(day.day).limits.preferred_distance_km for day in plan.days
    }
    if all(value is None for value in preferred_on.values()):
        return CheckResult(code, "pass", "No preferred distance is stated, so no day is off it.")
    missing = [
        {"day": day.day, "distance_km": day.distance_km, "off_km": round(off, 3)}
        for day in plan.days
        if (preferred := preferred_on[day.day]) is not None
        and abs(off := day.distance_km - preferred) > _BOUNDARY_TOLERANCE_KM
        and not (day.boundary_reason or "").strip()
    ]
    # One figure where every day shares it; each day's own where they differ (D-105).
    stated = {value for value in preferred_on.values() if value is not None}
    one = next(iter(stated)) if len(stated) == 1 else None
    target = f"{one:g} km" if one is not None else "distance of each day"
    if not missing:
        return CheckResult(
            code,
            "pass",
            f"Every day within {_BOUNDARY_TOLERANCE_KM:g} km of the preferred "
            f"{target}, or saying why it is not.",
        )
    return CheckResult(
        code,
        "warn",
        f"{len(missing)} day(s) end more than {_BOUNDARY_TOLERANCE_KM:g} km from the preferred "
        f"{target} without a boundary_reason saying why.",
        {"preferred_distance_km": one if one is not None else preferred_on, "days": missing},
    )
