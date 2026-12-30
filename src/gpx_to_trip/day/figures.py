"""§7's figures: each day's load, the rider's lines it answers, its stops and where it ends.

Code gives the figures and the planner the judgement (D-108). :func:`plan_day_loads`
weighs each saved day with :func:`day.load.day_load`, the arithmetic every day
already rests on. ``check_hard_limits`` checks that load against the limits,
and :func:`trip_figures` returns it with the rest. So the check and the
figures §7 reads can never disagree.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from gpx_to_trip.day.load import day_ends_at, day_load
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.types.pacing import DayLoad, TripPacing
from gpx_to_trip.types.stops import StopAddition
from gpx_to_trip.utils.clock import clock_text

# D-49's overnight detour, out and back, half on each day the night borders
# (D-103): the night's straight-line offset, once.
_OVERNIGHT_LEG_FACTOR = 1.0


def overnight_legs(plan: Plan) -> dict[int, tuple[float, list[str]]]:
    """Each day's share of the overnight detours it borders, in metres, and the nights unknown.

    A day rides out to the night it ends at, unless it ends the trip, and back
    from the night before it. An area with no recorded offset is a detour not
    known, never a zero one (D-49).
    """
    days = sorted(plan.days, key=lambda d: d.day)
    legs: dict[int, tuple[float, list[str]]] = {}
    for index, day in enumerate(days):
        borders = []
        if index > 0 and days[index - 1].overnight is not None:
            borders.append(days[index - 1].overnight)
        if index < len(days) - 1 and day.overnight is not None:
            borders.append(day.overnight)
        known = [a.offset_m for a in borders if a.offset_m is not None]
        legs[day.day] = (
            _OVERNIGHT_LEG_FACTOR * sum(known),
            [a.area for a in borders if a.offset_m is None],
        )
    return legs


def plan_day_loads(plan: Plan, pacing: TripPacing) -> dict[int, DayLoad]:
    """Every saved day's load, recomputed from the plan's own positions, by day.

    Each stop is an addition placed by the day's own ends, so a stop with no
    riding on one side of it is time off the bike, not a break (D-39); the
    stops' detours are riding (D-86); the distance holds half of each night's
    detour the day borders (D-49, D-103). The buffer is the one the day
    stored, a missing one counted as none: whether that leaves a limit
    unknown is the caller's to say (D-74).
    """
    overnight = overnight_legs(plan)
    return {
        day.day: day_load(
            day.distance_km + overnight[day.day][0] / 1000.0,
            day.ascent_m,
            pacing=replace(pacing, buffer_h=stored_float(day.schedule, "buffer_h") or 0.0),
            stop_additions=[
                StopAddition(
                    name=stop.name,
                    minutes=stop.minutes,
                    placed_by="plan",
                    at_km=stop.at_km,
                    day_part=stop.day_part,
                )
                for stop in day.stops
            ],
            ride_from_km=day.start_km,
            ride_to_km=day.end_km,
            detour_minutes=sum(stop.detour_min or 0.0 for stop in day.stops),
        )
        for day in plan.days
    }


def trip_figures(
    plan: Plan, pacing: TripPacing, candidates: list[StopCandidate] | None
) -> dict[str, Any]:
    """§7's figures per day, with no verdict: what the planner's judgement reads (D-108).

    For each day: its load against its own start and limits, the rider's
    lines it answers and those placed on it that no stop answers, its stops
    by kind with their minutes, and where it ends. ``candidates`` are the
    stop lines §3.1 resolved, pins left out. None means nobody read them, so
    the lines are None rather than an empty list. A line no stop answers and
    no kilometre places is listed once, outside the days.
    """
    loads = plan_day_loads(plan, pacing)
    legs = overnight_legs(plan)
    last = max((day.day for day in plan.days), default=None)
    unanswered, unplaced = _unanswered_lines(plan, candidates)
    days = []
    for day in plan.days:
        terms = plan.request.for_day(day.day)
        days.append(
            {
                "day": day.day,
                "date": day.date.isoformat() if day.date else None,
                "load": _load(day, loads[day.day], legs[day.day][0], terms.start_time),
                "limits": terms.limits.model_dump(mode="json", exclude_none=True),
                "lines": None
                if candidates is None
                else {
                    "answered": _answered_lines(day, candidates),
                    "not_answered": unanswered.get(day.day, []),
                },
                "stops": _stops_by_kind(day),
                "ends": _ends(day, day.day == last),
            }
        )
    return {"days": days, "lines_on_no_day": unplaced}


def _load(day: DayPlan, load: DayLoad, legs_m: float, trip_start: Any) -> dict[str, Any]:
    """The load as figures. The whole day and its end are None while the buffer is unknown.

    The hours are left unrounded, as a day's stored schedule holds them, so the
    whole minutes made of either are the same.
    """
    buffer_h = stored_float(day.schedule, "buffer_h")
    start = day.start_time or trip_start
    known = buffer_h is not None
    return {
        "start": clock_text(start),
        "distance_km": round(load.distance_km, 3),
        "overnight_legs_km": round(legs_m / 1000.0, 3),
        "ascent_m": load.ascent_m,
        "riding_h": load.riding_h,
        "breaks_h": load.stop_h,
        "off_ride_h": load.off_ride_h,
        "buffer_h": buffer_h,
        "day_h": load.total_h if known else None,
        "ends_at": day_ends_at(start, load.total_h) if known and start else None,
        "speed_model": load.pacing.speed.model_name,
        # The break and food minutes against what the effort model owes, as the day's
        # schedule recorded them when its stops were derived (D-14).
        "effort_model_minutes": (day.schedule or {}).get("effort_model_minutes"),
    }


def _answered_lines(day: DayPlan, candidates: list[StopCandidate]) -> list[dict[str, Any]]:
    known = {c.candidate_id: c for c in candidates}
    return [
        {
            "field": known[stop.candidate_id].reading.field,
            "line": known[stop.candidate_id].reading.line,
            "stop": stop.name,
        }
        for stop in day.stops
        if stop.candidate_id in known
    ]


def _unanswered_lines(
    plan: Plan, candidates: list[StopCandidate] | None
) -> tuple[dict[int, list[dict[str, Any]]], list[dict[str, Any]] | None]:
    """Each line no stop answers, on the day its kilometre falls in, else on none."""
    if candidates is None:
        return {}, None
    answered = {stop.candidate_id for day in plan.days for stop in day.stops if stop.candidate_id}
    reasons = {entry.candidate_id: entry.reason for entry in plan.unresolved_stops}
    on_day: dict[int, list[dict[str, Any]]] = {}
    unplaced: list[dict[str, Any]] = []
    for candidate in candidates:
        if candidate.candidate_id in answered:
            continue
        km = line_km(candidate)
        row = {
            "field": candidate.reading.field,
            "line": candidate.reading.line,
            "at_km": km,
            "reason": reasons.get(candidate.candidate_id),
        }
        day = next(
            (d.day for d in plan.days if km is not None and d.start_km <= km <= d.end_km), None
        )
        if day is None:
            unplaced.append(row)
        else:
            on_day.setdefault(day, []).append(row)
    return on_day, unplaced


def line_km(candidate: StopCandidate) -> float | None:
    """Where a line resolved, else where its reading put it; None where neither says."""
    outcome = candidate.outcome
    if outcome.resolution in ("place", "position"):
        return outcome.at_km
    if outcome.resolution == "area":
        return outcome.area.night_km
    return getattr(candidate.reading, "at_km", None)


def _stops_by_kind(day: DayPlan) -> list[dict[str, Any]]:
    kinds: dict[str, dict[str, Any]] = {}
    for stop in day.stops:
        entry = kinds.setdefault(stop.kind, {"kind": stop.kind, "count": 0, "minutes": 0.0})
        entry["count"] += 1
        entry["minutes"] += stop.minutes
    return list(kinds.values())


def _ends(day: DayPlan, last: bool) -> dict[str, Any]:
    """The night's area and kilometre, or the arrival where the day ends the trip."""
    if last:
        return {"arrival_km": day.end_km}
    if day.overnight is None:
        return {"night": None, "at_km": day.end_km, "offset_m": None}
    return {
        "night": day.overnight.area,
        "at_km": day.overnight.at_km if day.overnight.at_km is not None else day.end_km,
        "offset_m": day.overnight.offset_m,
    }


def stored_float(schedule: dict[str, Any] | None, key: str) -> float | None:
    """A numeric value out of a stored schedule; None where it holds none (D-04)."""
    if not schedule:
        return None
    value = schedule.get(key)
    if value is None:
        value = (schedule.get("assumptions") or {}).get(key)
    if isinstance(value, (int, float)):
        return float(value)
    return None
