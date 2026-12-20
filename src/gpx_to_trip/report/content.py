"""The report's content core: the run's documents read into ``ReportContent``.

What a plan holds is read from it, never retyped (D-13): each day's figures
and stops, the backups between them, the researched stops with D-29's
verdict, the assumptions and open questions, the sources it cites and the
checklist. Nothing here returns text for the rider: ``report.markdown`` words
and lays it out, so a second renderer reads the same values (procedure §9).
A value's provenance class is where it sits (``constants.result.FIELD_PROVENANCE``)
or, where it varies, a field beside it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Literal

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.types.report import (
    Assumptions,
    DayContent,
    Metadata,
    Pace,
    Provenance,
    Register,
    ReportContent,
    ResearchedStop,
    StopCounts,
    StopRow,
)
from gpx_to_trip.types.research import DoneFor
from gpx_to_trip.utils.clock import date_text

# A stop's minutes by where they came from (``minutes_origin``, D-90). A line
# with no figure is ridden past at zero by the rule's reading of the rider's
# line; a stop saved before the origin was recorded is unknown.
_MINUTES_CLASS: dict[str, Provenance] = {
    "rider": "user-provided",
    "source": "source-reported",
    "effort": "estimated",
    "none": "user-provided",
}


def not_searched(places_document: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The categories a discovery pass did not search, with what each looks for.

    Read from the pass's own per-category status, the record of what it
    searched (D-84), in vocabulary order. A category not searched is unknown
    along the route, never none found (D-04), so the report names each one.
    """
    return _with_status(places_document, "not_searched")


def failed_searches(places_document: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The categories whose query failed in a discovery pass, with what each looks for.

    Asked and not answered: unknown along the route as one not searched is, and
    said apart from it (D-84).
    """
    return _with_status(places_document, "failed")


def _with_status(places_document: Mapping[str, Any], status: str) -> list[tuple[str, str]]:
    rows = []
    for name, entry in (places_document.get("categories") or {}).items():
        if entry.get("status") == status:
            known = CATEGORIES.get(name)
            rows.append((name, known.description if known is not None else name))
    return rows


def report_content(
    version: int,
    metadata: Metadata,
    plan: Plan | None,
    *,
    discovery: Mapping[str, Any] | None,
    backup_categories: Sequence[str] = (),
    done_for: Sequence[DoneFor] | None = None,
    changed: tuple[int, Any] | None = None,
    over_limits: Sequence[Mapping[str, Any]] = (),
    limit_words: str | None = None,
    trip_figures: Mapping[str, Any] | None = None,
) -> ReportContent:
    """One report version's content, from the plan and what the run holds beside it.

    ``plan`` is None where the plan could not be read: the content then holds
    the metadata, the register's unanswered categories and the header's
    parts only. ``discovery`` is the plan's discovery pass, None where it was
    not found; ``backup_categories`` the categories a backup is drawn from,
    whose failed queries leave a stretch unknown (D-04).
    """
    failed = tuple(failed_searches(discovery)) if discovery is not None else ()
    register = Register(
        sources=tuple(plan.sources) if plan is not None else (),
        not_searched=None if discovery is None else tuple(not_searched(discovery)),
        failed=failed,
    )
    header = {
        "version": version,
        "metadata": metadata,
        "register": register,
        "changed": changed,
        "over_limits": tuple(over_limits),
        "limit_words": limit_words,
    }
    if plan is None:
        return ReportContent(**header)
    return ReportContent(
        **header,
        stops=StopCounts.of(plan.model_dump(mode="json")),
        pace=pace(plan),
        days=tuple(day_contents(plan)),
        backups=tuple(
            (day.day, None if day.backups is None else tuple(day.backups)) for day in plan.days
        ),
        backup_unknown=tuple(name for name, _ in failed if name in backup_categories),
        researched=tuple(researched_stops(plan, done_for)),
        trip_figures=trip_figures,
        assumptions=assumptions(plan),
        checklist=tuple(plan.verification_tasks),
    )


def pace(plan: Plan) -> Pace:
    """The pace the plan's times are estimated from, with whose figure it is."""
    pacing = plan.pacing or {}
    speed = pacing.get("speed") or {}
    stated = (pacing.get("sources") or {}).get("avg_speed_kmh") == "request"
    return Pace(
        avg_speed_kmh=speed.get("avg_speed_kmh"),
        avg_speed_class="user-provided" if stated else "model recommendation",
        flat_speed_kmh=speed.get("flat_speed_kmh"),
    )


def researched_stops(plan: Plan, done_for: Sequence[DoneFor] | None) -> list[ResearchedStop]:
    """Each researched stop with D-29's verdict, the one ``claims_verified_or_leads`` reads.

    ``done_for`` is ``research.done_for``'s record per stop, in
    ``Plan.researched_stops``' order (D-109); None leaves it out.
    """
    tiers = {source.id: source.tier for source in plan.sources}
    return [
        ResearchedStop(
            day=day.day,
            date=day.date,
            name=stop.name,
            at_km=stop.at_km,
            verdict=verdict,
            tiers=tuple(sorted({tiers[i] for i in stop.source_ids if i in tiers})),
            done_for=done_for[index] if done_for else None,
        )
        for index, (day, stop, verdict) in enumerate(plan.researched_stops())
    ]


def _off_ride(schedule: Mapping[str, Any]) -> Mapping[str, Any]:
    assumptions = schedule.get("assumptions")
    off = assumptions.get("off_ride") if isinstance(assumptions, Mapping) else None
    return off if isinstance(off, Mapping) else {}


def day_contents(plan: Plan) -> list[DayContent]:
    """Each day's figures and stop rows, read from the plan and never computed."""
    tiers = {source.id: source.tier for source in plan.sources}
    verdicts = {id(stop): verdict for _, stop, verdict in plan.researched_stops()}
    days = []
    for day in plan.days:
        schedule: Mapping[str, Any] = day.schedule or {}
        off = _off_ride(schedule)
        before = float(off.get("before_ride_minutes") or 0)
        after = float(off.get("after_ride_minutes") or 0)
        tolerance = float(off.get("tolerance_km") or 0.1)
        ride_from = float(off.get("ride_from_km", day.start_km))
        ride_to = float(off.get("ride_to_km", day.end_km))
        rows = []
        for stop in day.stops:
            riding: Literal["before", "during", "after"] = "during"
            if stop.at_km is not None and before and stop.at_km <= ride_from + tolerance:
                riding = "before"
            elif stop.at_km is not None and after and stop.at_km >= ride_to - tolerance:
                riding = "after"
            verdict = verdicts.get(id(stop))
            rows.append(
                StopRow(
                    arrival=stop.arrival,
                    at_km=stop.at_km,
                    name=stop.name,
                    kind=stop.kind,
                    position=stop.resolution == "position",
                    span=None if stop.span is None else (stop.span.from_km, stop.span.to_km),
                    minutes=stop.minutes,
                    minutes_origin=stop.minutes_origin,
                    minutes_class=_MINUTES_CLASS.get(stop.minutes_origin or "", "unverified"),
                    detour_min=stop.detour_min,
                    riding=riding,
                    verdict=verdict,
                    tiers=()
                    if verdict is None
                    else tuple(sorted({tiers[i] for i in stop.source_ids if i in tiers})),
                )
            )
        buffer_h = schedule.get("buffer_h")
        daylight = schedule.get("daylight")
        days.append(
            DayContent(
                day=day.day,
                date=date_text(day.date),
                start_time=_text(schedule.get("start_time")),
                riding_start_time=_text(schedule.get("riding_start_time")),
                distance_km=day.distance_km,
                ascent_m=day.ascent_m,
                riding_time_h=_number(schedule.get("riding_time_h")),
                stop_time_h=_number(schedule.get("stop_time_h")),
                before_ride_min=before,
                after_ride_min=after,
                end_arrival=_text(schedule.get("end_arrival")),
                buffer_min=None if not isinstance(buffer_h, (int, float)) else buffer_h * 60,
                finish_time=_text(schedule.get("finish_time")),
                day_end_time=_text(schedule.get("day_end_time")),
                daylight=daylight if isinstance(daylight, Mapping) else None,
                boundary_reason=day.boundary_reason,
                overnight=day.overnight.area if day.overnight is not None else None,
                limits=plan.request.for_day(day.day).limits,
                stops=tuple(rows),
            )
        )
    return days


def assumptions(plan: Plan) -> Assumptions:
    """The plan's assumptions, open questions and uncertainties, as the plan holds them."""
    return Assumptions(
        several_days=len(plan.days) > 1,
        plan=tuple(plan.assumptions),
        days=tuple((d.day, a) for d in plan.days for a in d.assumptions),
        local_facts=tuple((d.day, f) for d in plan.days for f in d.local_facts),
        uncertainties=tuple((d.day, u) for d in plan.days for u in d.uncertainties),
        open_questions=tuple(plan.open_questions),
        unresolved=tuple(stop.reason for stop in plan.unresolved_stops),
    )


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None
