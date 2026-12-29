"""What a proposal says about its variants, apart from computing them (D-57, D-68, D-75).

``route_windows`` is every density window along the route with its peak ratio
(D-58). ``spare_time`` is each day's room before its deadline and whether the
rider is asked about it (D-68). ``with_daylight`` gives each day the sun's times
and an info where it ends after dusk (D-75). ``summary_issues`` is the call's one
verdict on whether a compliant variant exists.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Sequence
from typing import Any

from gpx_to_trip.constants.places import LABEL_CATEGORIES
from gpx_to_trip.day.split import bounded, limit_miss
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import OutlineSplit, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidate, UnresolvedResolution
from gpx_to_trip.models.stops import StopSpan
from gpx_to_trip.route_table import density_scan
from gpx_to_trip.settlements import label_span, near_span
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import DensityBin, ViewBin
from gpx_to_trip.utils.clock import (
    SUN_TIMES_METHOD,
    add_hours,
    clock_text,
    finish_window_h,
    read_clock,
    sun_times,
    zone,
)

# The core factor a day's windows are found at: every window at or above the
# background. A window does not change with the factor, only whether it is
# accepted, so each carries its ``peak_ratio`` and the reader judges strength
# from that figure instead of a second run (D-58). D-27's own
# default stays ``propose-areas``' acceptance.
_WINDOW_CORE_FACTOR = 1.0


def route_windows(
    view: Sequence[ViewBin] | Sequence[DensityBin], discovered: Discovered
) -> list[StopSpan]:
    """Every density window along the route, per category, with its peak ratio.

    Only the bins' extent and counts are read, so the route-bins table's own
    rows serve as well as the view at the trip's pace (``resolve-stops``, which
    runs before a pace is known).

    Overnight candidates are left out: where a day can end is the overnight
    areas', and a window of them is not a place to stop on the way. So are the
    label categories, whose places name a window rather than make one. A
    category the table never counted has no windows rather than empty ones
    (D-04).
    """
    bins = [DensityBin(from_km=b.from_km, to_km=b.to_km, counts=b.counts) for b in view]
    left_out = {"overnight"} | LABEL_CATEGORIES
    categories = sorted({name for b in view for name in b.counts} - left_out)
    windows: list[StopSpan] = []
    for category in categories:
        scan = density_scan(bins, category, core_factor=_WINDOW_CORE_FACTOR)
        if scan is None:
            continue
        radius = discovered.radius_m.get(category)
        for window in scan.accepted:
            per_km2 = window.per_km2(radius) if radius is not None else None
            windows.append(
                StopSpan(
                    from_km=window.from_km,
                    to_km=window.to_km,
                    category=category,
                    count=window.count,
                    per_km=None if window.per_km is None else round(window.per_km, 2),
                    unknown_km=[tuple(edge) for edge in window.unknown_km],
                    per_km2=None if per_km2 is None else round(per_km2, 2),
                    peak_ratio=round(window.peak_ratio, 2),
                    source_ids=list(discovered.source_ids.get(category, [])),
                    settlements=(
                        label_span(discovered.places, window.from_km, window.to_km)
                        if "settlement" in discovered.radius_m
                        else None
                    ),
                    near=near_span(
                        discovered.places, discovered.radius_m, window.from_km, window.to_km
                    ),
                )
            )
    return sorted(windows, key=lambda w: (w.from_km, w.category))


def spare_time(variant: StageVariant, request: TripRequest) -> list[dict[str, Any]]:
    """Each day's room before its deadline, and what the rider is asked about it.

    One entry per day (D-68). The deadline is the whole day's, read from the
    day's own limits where it states them, else the trip's (D-105): the
    nearest of the rider's ``preferred_finish_time``, ``max_finish_time`` and
    the day's start plus ``max_day_duration_h``, whether stated or worked out
    from their words (D-69), against the time the rider is free --
    ``day_end_time``, which holds time off the bike at either end (D-39) and
    the buffer -- because an activity after the ride is still the rider's
    time. ``deadline_source`` names the limit and whether it is the day's own.

    The outcome: room of at least one buffer is ``ask`` -- real, and only the
    rider can choose to fill it (*how much a day holds is the rider's*); less
    is ``suggest``, close to the contingency, where the report may suggest a
    use for it; none left is ``none``, its figure kept, the overrun the limit
    checks'. With no finish time and no duration limit the outcome is
    ``no_deadline`` and the room unknown, never zero: a deadline nobody stated
    is not invented, and the day's time frame is the rider's to give (D-105).
    No constant is fitted to a route.

    Each entry carries the minutes already agreed on the day
    (``spare_time_taken``) with their words, civil dusk where the day's
    daylight is known (information, D-75), and the day's labelled windows
    (D-83), the one the day ends in first, so the agent proposes where the
    minutes go -- "20 min in Świdnica" -- against the room; a day with no room
    lists none.
    """
    found = []
    for day in variant.days:
        schedule = day.schedule or {}
        total, buffer = schedule.get("total_time_h"), schedule.get("buffer_h")
        if total is None or buffer is None:
            continue  # never timed: every schedule assess_day writes holds both
        terms = request.for_day(day.day)
        limits = terms.limits
        # The hours from the day's start to its deadline, each with its limit:
        # each finish time the rider gave (D-74) and the duration limit.
        windows: list[tuple[float, str]] = []
        if limits.max_day_duration_h is not None:
            windows.append((limits.max_day_duration_h, "max_day_duration_h"))
        for name in ("preferred_finish_time", "max_finish_time"):
            finish = getattr(limits, name)
            if finish is not None and day.start_time is not None:
                windows.append((finish_window_h(finish, day.start_time), name))
        daylight = schedule.get("daylight") or {}
        entry: dict[str, Any] = {
            "day": day.day,
            "outcome": "no_deadline",
            "deadline": None,
            "deadline_source": None,
            "day_end_time": schedule.get("day_end_time"),
            "civil_dusk": daylight.get("civil_dusk") if daylight.get("known") else None,
            "buffer_minutes": round(buffer * 60.0),
            "room_minutes": None,
            "agreed": [taken.model_dump(mode="json") for taken in terms.spare_time_taken],
            "windows": _labelled_windows(variant, day.day),
        }
        if windows:
            limit, name = min(windows)
            room_h = limit - total
            own = getattr(terms.own.limits, name) is not None
            entry["deadline_source"] = {"field": name, "from": "day" if own else "trip"}
            entry["room_minutes"] = round(room_h * 60.0)
            if room_h <= 0:
                entry["outcome"], entry["windows"] = "none", []
            else:
                entry["outcome"] = "ask" if room_h >= buffer else "suggest"
            if day.start_time is not None:
                deadline, offset = add_hours(day.start_time, limit)
                entry["deadline"] = clock_text(deadline) + (f" (+{offset}d)" if offset else "")
        found.append(entry)
    return found


def _labelled_windows(variant: StageVariant, number: int) -> list[dict[str, Any]]:
    """A day's labelled windows (D-83), the one the day ends in first."""
    characteristics = next((c for c in variant.day_characteristics if c.day == number), None)
    return [
        {
            "label": ", ".join(group.settlements),
            "from_km": group.from_km,
            "to_km": group.to_km,
            "categories": list(group.categories),
        }
        for group in sorted(
            characteristics.settlements if characteristics else [], key=lambda g: -g.to_km
        )
    ]


# Where a day is along the route, as a position the sun's times are read at:
# the kilometre to (lat, lon), or None where the track cannot say.
Locate = Callable[[float], "tuple[float, float] | None"]


def with_daylight(
    variant: StageVariant, request: TripRequest, locate: Locate | None
) -> StageVariant:
    """Each day with the sun's times on its date, and an info where it ends after dusk.

    ``schedule.daylight`` holds sunrise at the day's start and sunset and the
    end of civil twilight at its end, each in the zone of the request's stretch
    it lies in (A-03,
    computed by :func:`~gpx_to_trip.utils.clock.sun_times`). Riding that ends after civil dusk is
    ``finish_after_dusk``, an info carrying the finish, civil dusk and sunset:
    a hint the rider may adjust the plan by, worded by the agent, and no limit
    (D-75). ``finish_time`` is read, the riding day's end with its buffer, the
    cautious reading; a walk after the ride is off the bike and not counted.

    Unknown, never guessed, where a figure it rests on is missing: no
    zone, no date, no track position, or a sun that does not set.
    """
    days = [day_with_daylight(day, request, locate) for day in variant.days]
    return variant.model_copy(update={"days": days})


def day_with_daylight(day: DayPlan, request: TripRequest, locate: Locate | None) -> DayPlan:
    """One day as ``with_daylight`` reads it: each day is read alone."""
    reason = "the track could not be read, so the days have no position" if locate is None else None
    schedule = dict(day.schedule or {})
    reading, issues = _day_daylight(day, request, locate, reason)
    schedule["daylight"] = reading
    schedule["violations"] = [
        *(schedule.get("violations") or []),
        *(issue.to_dict() for issue in issues),
    ]
    return day.model_copy(update={"schedule": schedule})


def _day_daylight(
    day: DayPlan, request: TripRequest, locate: Locate | None, reason: str | None
) -> tuple[dict[str, Any], list[Issue]]:
    on = request.date_of(day.day)
    if reason is None and on is None:
        reason = "the request names no start_date, so the day has no date"
    start = end = None
    if reason is None and locate is not None:
        start, end = locate(day.start_km), locate(day.end_km)
        if start is None or end is None:
            reason = "the day's ends have no position on the track"
    first, last = request.stretch_at(day.start_km), request.stretch_at(day.end_km)
    if first is None or last is None or first.time_zone is None or last.time_zone is None:
        reason = "the request names no time_zone, so the route's clock is unknown (A-03)"
    if reason is not None or on is None or start is None or end is None:
        return {"known": False, "reason": reason}, []
    assert first is not None and last is not None and first.time_zone and last.time_zone
    morning = sun_times(*start, on, zone(first.time_zone))
    evening = sun_times(*end, on, zone(last.time_zone))

    reading = {
        "known": True,
        "date": on.isoformat(),
        "time_zone": last.time_zone,
        "sunrise": clock_text(morning.sunrise),
        "sunset": clock_text(evening.sunset),
        "civil_dusk": clock_text(evening.civil_dusk),
        "method": SUN_TIMES_METHOD,
    }
    schedule = day.schedule or {}
    finish = schedule.get("finish_time")
    offset = schedule.get("finish_date_offset_days") or 0
    dusk = evening.civil_dusk
    if not isinstance(finish, str) or dusk is None:
        return reading, []
    if offset == 0 and read_clock(finish) <= dusk:
        return reading, _evening_after_dusk(day, on, dusk, evening.sunset)
    return reading, [
        Issue(
            code="finish_after_dusk",
            severity="info",
            message=(
                f"Day {day.day}'s riding ends at {finish}, buffer included, after civil dusk "
                f"at {clock_text(dusk)} (sunset {clock_text(evening.sunset)}) at km {day.end_km:.1f} on "
                f"{on.isoformat()}."
            ),
            detail={
                "day": day.day,
                "finish_time": finish,
                "civil_dusk": clock_text(dusk),
                "sunset": clock_text(evening.sunset),
            },
        )
    ]


def summary_issues(
    variants: Sequence[StageVariant],
    request: TripRequest,
    counts: Sequence[int],
    candidates: Sequence[StopCandidate] = (),
    outline: Sequence[OutlineSplit] = (),
) -> list[Issue]:
    """What the call as a whole answers: can this request be staged within its limits?

    Over more than one day with a night unpinned there is no variant: the
    outline is the answer, and the call says the split is the rider's to pin
    (D-103), or that no count's starting split meets the hard limits.

    One verdict for the set rather than one per variant, so the status says
    whether a compliant variant exists: none where every variant meets the hard
    limits, a warning where some break one, an error where none meets them --
    naming the closest miss, so the rider is asked about the figure that
    matters. Each variant's own violations stay in its days.
    """
    issues: list[Issue] = []
    if not variants and outline:
        meeting = [line.day_count for line in outline if line.meets_hard_limits]
        issues.append(
            Issue(
                code="split_to_pin",
                severity="info",
                message=(
                    f"The outline holds the starting split for {', '.join(str(line.day_count) for line in outline)} "
                    "day(s), with each night's other areas. The split is the rider's: pin each "
                    "night as a locked line read as a day's end, then propose again for the "
                    "days in full."
                ),
                detail={"day_counts": [line.day_count for line in outline]},
            )
        )
        if not meeting:
            issues.append(
                Issue(
                    code="no_split_meets_hard_limits",
                    severity="error",
                    message=(
                        "No count's starting split meets the hard limits; each is the closest "
                        "miss, its days flagged in the outline. " + _WAYS_OUT
                    ),
                    detail={"day_counts": [line.day_count for line in outline]},
                )
            )
    elif not variants:
        issues.append(
            Issue(
                code="no_stage_variant",
                severity="error",
                message=(
                    f"No split was found for {', '.join(map(str, counts))} day(s): the route "
                    "has too few overnight areas to end a day in. Widen the discovery pass's "
                    "overnight radius, or ask the rider about a different day count."
                ),
                detail={"day_counts": list(counts)},
            )
        )
    else:
        breaking = [v for v in variants if not v.meets_hard_limits]
        if len(breaking) == len(variants):
            miss = _closest_miss(breaking)
            issues.append(
                Issue(
                    code="no_variant_meets_hard_limits",
                    severity="error",
                    message=(
                        f"None of {len(variants)} variants meets the hard limits"
                        + (
                            f"; the closest, {miss['variant']}, breaks {miss['limit_name']} on "
                            f"day {miss['day']} {_miss_text(miss)}"
                            if miss
                            else ""
                        )
                        + ". Every variant is returned as the evidence. "
                        + (
                            _WAYS_OUT
                            if miss is None or miss["limit_name"] in _TIME_LIMITS
                            else _WAYS_OUT_OF_A_FIGURE
                        )
                    ),
                    detail={"closest": miss, "variants": len(variants)},
                )
            )
        elif breaking:
            issues.append(
                Issue(
                    code="variants_break_hard_limits",
                    severity="warning",
                    message=(
                        f"{len(breaking)} of {len(variants)} variants break a hard limit; they "
                        "follow the ones that do not, and say on which day and by how much."
                    ),
                    detail={"breaking": [v.variant_id for v in breaking]},
                )
            )
    if not bounded(request) and request.days is None:
        issues.append(
            Issue(
                code="day_count_unbounded",
                severity="warning",
                message=(
                    "The request states no distance, ascent or duration limit and no day "
                    f"count, so nothing bounds how many days the route takes; {', '.join(map(str, counts))} "
                    "were tried."
                ),
                detail={"day_counts": list(counts)},
            )
        )
    for candidate in candidates:
        if isinstance(candidate.outcome, UnresolvedResolution):
            issues.append(
                Issue(
                    code="stage_constraint_unplaced",
                    severity="warning",
                    message=(
                        f"{candidate.reading.field} line {candidate.reading.line!r} is "
                        "unresolved, so no variant places it; a day it falls in is "
                        "provisional until it is."
                    ),
                    detail={"candidate_id": candidate.candidate_id},
                )
            )
    return issues


def days_beyond_split(request: TripRequest, counts: Sequence[int]) -> list[Issue]:
    """Each day's own values a split of the counts weighed does not have (D-105).

    A split of N days reads day N+1's entry nowhere, so the rider's words for
    that day plan nothing there; each count reads only the days it has. One
    warning per such day, naming the counts without it, so the planner reads
    it back (kept for a longer split, or dropped) rather than the value
    lapsing unseen.
    """
    if not counts:
        return []
    issues: list[Issue] = []
    for day in sorted(request.day_terms):
        without = sorted(count for count in set(counts) if count < day)
        if not without:
            continue
        values = request.day_terms[day].model_dump(mode="json", exclude_defaults=True)
        everywhere = len(without) == len(set(counts))
        issues.append(
            Issue(
                code="day_terms_beyond_split",
                severity="warning",
                message=(
                    f"Day {day}'s own values ({', '.join(_day_value_text(values))}) apply to "
                    + (
                        "no split weighed here: "
                        if everywhere
                        else f"splits of {day} days or more only, not to "
                    )
                    + f"{', '.join(str(c) for c in without)} day(s). Read them back to the "
                    "rider: kept for a longer split, or dropped with the day given null."
                ),
                detail={"day": day, "counts_without": without, "values": values},
            )
        )
    return issues


def _day_value_text(values: dict[str, Any]) -> list[str]:
    """A day's own values, one short phrase each."""
    phrases = [f"start {values['start_time']}"] if "start_time" in values else []
    phrases += [f"{name} {value}" for name, value in (values.get("limits") or {}).items()]
    agreed = values.get("spare_time_taken") or []
    # A figure is the rider's only where they gave one (D-68): an «ok» to a
    # proposal has none, and its minutes are the lines'.
    figures = [a["minutes"] for a in agreed if a.get("minutes") is not None]
    if figures:
        phrases.append(f"{sum(figures):g} min of spare time agreed")
    if len(figures) < len(agreed):
        phrases.append("spare time agreed as proposed")
    return phrases


def _evening_after_dusk(
    day: DayPlan,
    on: dt.date,
    dusk: dt.time,
    sunset: dt.time | None,
) -> list[Issue]:
    """An info where the riding ends by dusk and the day, its time after the ride, does not.

    ``finish_after_dusk`` reads the riding's finish and counts no walk after
    it, so an evening at the night's area past dusk had no figure (D-75).
    Where the riding itself ends after dusk that issue speaks, and this one
    stays silent rather than say it twice. Information, never a limit (D-75).
    """
    schedule = day.schedule or {}
    end = schedule.get("day_end_time")
    after = ((schedule.get("assumptions") or {}).get("off_ride") or {}).get("after_ride_minutes")
    if not isinstance(end, str) or not after:
        return []
    if not schedule.get("day_end_date_offset_days") and read_clock(end) <= dusk:
        return []
    return [
        Issue(
            code="day_end_after_dusk",
            severity="info",
            message=(
                f"Day {day.day} ends at {end}, with {after:g} min after the ride, after civil "
                f"dusk at {clock_text(dusk)} (sunset {clock_text(sunset)}) at km {day.end_km:.1f} on "
                f"{on.isoformat()}."
            ),
            detail={
                "day": day.day,
                "day_end_time": end,
                "after_ride_minutes": after,
                "civil_dusk": clock_text(dusk),
                "sunset": clock_text(sunset),
            },
        )
    ]


# The ways out of a broken limit, in procedure §4's order (D-60): inside a day, a
# buffer the rider did not state first, so no stop they asked for gets shorter;
# then their own stops' minutes; the limit last. A distance or a climb is
# changed only by the split, the day count or the limit.
_TIME_LIMITS = frozenset({"max_finish_time", "max_day_duration_h"})
_WAYS_OUT = (
    "Put the ways out to the rider, in this order: inside the day, a buffer they did not "
    "state first, then their own stops' minutes, then the limit; or another split or day "
    "count. Change none of them unasked."
)
_WAYS_OUT_OF_A_FIGURE = (
    "Put the ways out to the rider: another split or day count, or the limit. Change none "
    "of them unasked."
)


def _closest_miss(variants: Sequence[StageVariant]) -> dict | None:
    """The smallest relative excess over a hard limit among the variants given."""
    best: dict | None = None
    for variant in variants:
        for day in variant.days:
            for violation in (day.schedule or {}).get("violations", []):
                miss = limit_miss(violation)
                if miss is not None and (best is None or miss["excess"] < best["excess"]):
                    best = {"variant": variant.variant_id, "day": day.day, **miss}
    return best


def _miss_text(miss: dict) -> str:
    """The closest miss as the call's message quotes it: a figure, or a clock time."""
    if miss["limit_name"] == "max_finish_time":
        return f"ending {miss['actual']} against {miss['limit']}" + (
            f", {miss['over_min']} min over" if miss.get("over_min") is not None else ""
        )
    return f"at {miss['actual']:g} against {miss['limit']:g}"
