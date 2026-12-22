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
from gpx_to_trip.constants.route import OFF_RIDE_TOLERANCE_KM
from gpx_to_trip.hours import claim_for
from gpx_to_trip.legs import ride_position
from gpx_to_trip.models.base import StopVerdict, place_ref
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.report.gaps import day_service_gaps
from gpx_to_trip.report.map import report_maps
from gpx_to_trip.report.register import source_register
from gpx_to_trip.resolve import stop_lines
from gpx_to_trip.types.report import (
    AreaOffer,
    Assumptions,
    ChecklistItem,
    DayContent,
    Metadata,
    OvernightRow,
    Pace,
    Provenance,
    ReportContent,
    ResearchedStop,
    SourceOrigin,
    StopCounts,
    StopRow,
)
from gpx_to_trip.types.research import DoneFor
from gpx_to_trip.types.stops import EffortModelMinutes, PricedStop
from gpx_to_trip.utils.clock import date_text
from gpx_to_trip.utils.geo import Point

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
    merged: MergedCandidates | None = None,
    changed: tuple[int, Any] | None = None,
    over_limits: Sequence[Mapping[str, Any]] = (),
    limit_words: str | None = None,
    trip_figures: Mapping[str, Any] | None = None,
    prose: ReportProse | None = None,
    retrievals: Sequence[tuple[SourceOrigin, Source]] | None = None,
    track: Sequence[Point] | None = None,
) -> ReportContent:
    """One report version's content, from the plan and what the run holds beside it.

    ``plan`` is None where the plan could not be read: the content then holds
    the metadata, the register's unanswered categories and the header's
    parts only. ``discovery`` is the plan's discovery pass, None where it was
    not found; ``backup_categories`` the categories a backup is drawn from,
    whose failed queries leave a stretch unknown (D-04). ``merged`` is the
    run's newest merge, which a researched stop's hours and access are read
    from; ``trip_figures`` the plan's recorded validation's figures, which
    each day's effort-model minutes are read from. ``prose`` is the agent's
    part, already checked against the plan version; with no plan it has
    nothing to stand beside and is left out. ``retrievals`` are every source
    record the run holds with where it was read, which the register counts
    beside the rows it gives the cited ones; None where they were not read.
    ``track`` is the run's track the plan's km are measured on, which the
    maps are drawn from; without it the report has none.
    """
    failed = tuple(failed_searches(discovery)) if discovery is not None else ()
    register = source_register(
        plan,
        retrievals,
        None if discovery is None else tuple(not_searched(discovery)),
        failed,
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
    days = tuple(day_contents(plan, trip_figures, discovery))
    return ReportContent(
        **header,
        stops=StopCounts.of(plan.model_dump(mode="json")),
        pace=pace(plan),
        days=days,
        backups=tuple(
            (day.day, None if day.backups is None else tuple(day.backups)) for day in plan.days
        ),
        backup_unknown=tuple(name for name, _ in failed if name in backup_categories),
        researched=tuple(researched_stops(plan, done_for, merged)),
        trip_figures=trip_figures,
        assumptions=assumptions(plan),
        checklist=checklist(plan),
        prose=prose,
        maps=report_maps(plan, days, track or (), discovery),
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


def researched_stops(
    plan: Plan, done_for: Sequence[DoneFor] | None, merged: MergedCandidates | None = None
) -> list[ResearchedStop]:
    """Each researched stop with D-29's verdict, the one ``claims_verified_or_leads`` reads.

    ``done_for`` is ``research.done_for``'s record per stop, in
    ``Plan.researched_stops``' order (D-109); None leaves it out. A stop's
    hours and access on its day's date are the merge's candidate of the
    stop's place (``placement.place_ref``, the join ``research.done_for``
    makes); None without a merge or a place.
    """
    tiers = {source.id: source.tier for source in plan.sources}
    by_ref = {
        place_ref(c.osm_type, c.osm_id): c
        for c in (merged.candidates if merged is not None else [])
        if c.osm_type is not None and c.osm_id is not None
    }
    stops = []
    for index, (day, stop, verdict) in enumerate(plan.researched_stops()):
        ref = stop.placement.place_ref if stop.placement is not None else None
        candidate = by_ref.get(ref) if ref else None
        stops.append(
            ResearchedStop(
                day=day.day,
                date=day.date,
                name=stop.name,
                at_km=stop.at_km,
                verdict=verdict,
                tiers=tuple(sorted({tiers[i] for i in stop.source_ids if i in tiers})),
                done_for=done_for[index] if done_for else None,
                hours=None if candidate is None else claim_for(candidate, "hours", day.date),
                access=None if candidate is None else candidate.claim_on("access", day.date),
            )
        )
    return stops


def _off_ride(schedule: Mapping[str, Any]) -> Mapping[str, Any]:
    assumptions = schedule.get("assumptions")
    off = assumptions.get("off_ride") if isinstance(assumptions, Mapping) else None
    return off if isinstance(off, Mapping) else {}


def day_contents(
    plan: Plan,
    trip_figures: Mapping[str, Any] | None = None,
    discovery: Mapping[str, Any] | None = None,
) -> list[DayContent]:
    """Each day's figures and stop rows, read from the plan and never computed.

    The rows are in the day's order with the before-ride stops first and the
    after-ride ones last, after the riding's end. A day's effort-model minutes are its
    recorded validation's (``trip_figures``), None without one. Its longest
    stretches with no shop and no food are read from the plan's discovery
    pass (``report.gaps``), None without one.
    """
    # A night cites a discovery pass's queries, one source per category with
    # one publisher: who mapped it says more than each query's title.
    return _day_contents(
        plan.days,
        plan.request,
        tiers={source.id: source.tier for source in plan.sources},
        verdicts={id(stop): verdict for _, stop, verdict in plan.researched_stops()},
        titles={source.id: source.publisher or source.title for source in plan.sources},
        effort_minutes=_recorded_effort_minutes(trip_figures),
        discovery=discovery,
        legs_km=_recorded_legs_km(trip_figures),
    )


def stage_day_contents(days: Sequence[DayPlan], request: TripRequest) -> list[DayContent]:
    """A selected or adjusted variant's days as ``day_contents`` reads a plan's: no research yet.

    The same rows the report will hold, for the chat's view of a day before
    the plan is saved (``report.day_view``).
    """
    return _day_contents(days, request, {}, {}, {}, {}, None, {})


def proposed_rows(stops: Sequence[PricedStop]) -> tuple[StopRow, ...]:
    """A ``fit-stops`` draft's priced stops as timeline rows, in the order proposed.

    The order is the draft's, for the fill the ranking's: the order the fill
    counts what fits in, so the rows read as the response's count. Nothing is
    scheduled yet, so no arrival; the minutes are the figure put to the rider,
    and a stop at a kilometre with no name is called by its km.
    """
    return tuple(
        StopRow(
            arrival=None,
            at_km=stop.at_km,
            name=stop.name or "",
            kind="other",
            position=not stop.name,
            what=None,
            settlement=None,
            area=None,
            owner="planner",
            minutes=stop.minutes,
            minutes_origin="rider",
            minutes_class=_MINUTES_CLASS["rider"],
            detour_min=stop.detour_min,
            riding="during",
            verdict=None,
            tiers=(),
        )
        for stop in stops
    )


def _day_contents(
    plan_days: Sequence[DayPlan],
    request: TripRequest,
    tiers: Mapping[str, str],
    verdicts: Mapping[int, StopVerdict],
    titles: Mapping[str, str],
    effort_minutes: Mapping[int, EffortModelMinutes],
    discovery: Mapping[str, Any] | None,
    legs_km: Mapping[int, float],
) -> list[DayContent]:
    lines = {entry["candidate_id"]: entry["line"] for entry in stop_lines(request)}
    days = []
    for day in plan_days:
        schedule: Mapping[str, Any] = day.schedule or {}
        off = _off_ride(schedule)
        before = float(off.get("before_ride_minutes") or 0)
        after = float(off.get("after_ride_minutes") or 0)
        tolerance = float(off.get("tolerance_km") or OFF_RIDE_TOLERANCE_KM)
        ride_from = float(off.get("ride_from_km", day.start_km))
        ride_to = float(off.get("ride_to_km", day.end_km))
        rows = []
        for stop in day.stops:
            # The schedule's own rule: the stop's part decides where it has one,
            # whatever its km (D-107); without one, its km against the ride's
            # bounds.
            part = (
                stop.day_part
                if stop.day_part is not None
                else ride_position(stop.at_km, ride_from, ride_to, tolerance)
            )
            riding: Literal["before", "during", "after"] = "during"
            if before and part == "before_ride":
                riding = "before"
            elif after and part == "after_ride":
                riding = "after"
            verdict = verdicts.get(id(stop))
            town = _settlement(stop, lines)
            rows.append(
                StopRow(
                    arrival=stop.arrival,
                    at_km=stop.at_km,
                    name=stop.name,
                    kind=stop.kind,
                    position=_unnamed_position(stop, town, lines),
                    what=stop.what,
                    settlement=town,
                    area=_area(stop),
                    owner="rider" if stop.candidate_id else "planner",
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
        rows.sort(key=lambda row: _RIDING_ORDER[row.riding])
        buffer_h = schedule.get("buffer_h")
        daylight = schedule.get("daylight")
        finish, day_end = _text(schedule.get("finish_time")), _text(schedule.get("day_end_time"))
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
                riding_ends=_text(schedule.get("end_arrival")) if finish != day_end else None,
                buffer_min=None if not isinstance(buffer_h, (int, float)) else buffer_h * 60,
                finish_time=finish,
                day_end_time=day_end,
                daylight=daylight if isinstance(daylight, Mapping) else None,
                boundary_reason=day.boundary_reason,
                overnight=_overnight(day, titles),
                effort_model_minutes=effort_minutes.get(day.day),
                limits=request.for_day(day.day).limits,
                stops=tuple(rows),
                service_gaps=day_service_gaps(discovery, day.start_km, day.end_km),
                overnight_legs_km=legs_km.get(day.day),
            )
        )
    return days


_RIDING_ORDER = {"before": 0, "during": 1, "after": 2}


def _area(stop: PlannedStop) -> AreaOffer | None:
    """An area stop's stretch, its category's count and its options in the plan's order."""
    span = stop.span
    if span is None:
        return None
    return AreaOffer(
        from_km=span.from_km,
        to_km=span.to_km,
        category=span.category,
        count=span.count,
        options=tuple((option.name, option.at_km) for option in stop.alternatives),
    )


def _settlement(stop: PlannedStop, lines: Mapping[str, str]) -> str | None:
    """The town a position stop is called by, with what it is for; None where its name says it.

    A position the rider's line placed in a town is called by the town
    (``town``, D-83): «Meal in Millbrook». One the reading named by its
    subject is called by that name as it stands («Window Rock»), never as a
    town. A plan saved before ``town`` was recorded named a town position
    by its name or by the rider's line verbatim: it is in a town where
    that name, or a settlement the line names, is one of the stop's
    settlements. None for a stop that is no position, and for one in no named
    town: a renderer calls it by its name, else its km.
    """
    if stop.resolution != "position":
        return None
    if stop.town is not None:
        return stop.town
    settlements = stop.settlements or ()
    line = lines.get(stop.candidate_id or "")
    if line is None or stop.name != line:
        return stop.name if stop.name in settlements else None
    return next((s for s in settlements if s in line), None)


def _unnamed_position(stop: PlannedStop, town: str | None, lines: Mapping[str, str]) -> bool:
    """A position with no name of its own: in a town, or named by the rider's whole line."""
    if stop.resolution != "position":
        return False
    return town is not None or stop.name == lines.get(stop.candidate_id or "")


def _overnight(day: DayPlan, titles: Mapping[str, str]) -> OvernightRow | None:
    night = day.overnight
    if night is None:
        return None
    return OvernightRow(
        area=night.area,
        at_km=night.at_km,
        offset_m=night.offset_m,
        candidates=night.candidates,
        sources=tuple(dict.fromkeys(titles[i] for i in night.source_ids if i in titles)),
        uncertainties=tuple(night.uncertainties),
    )


def _recorded_legs_km(trip_figures: Mapping[str, Any] | None) -> dict[int, float]:
    """Each day's ride out to a night and back as the recorded validation holds it, by day."""
    found = {}
    for entry in (trip_figures or {}).get("days") or []:
        legs = (entry.get("load") or {}).get("overnight_legs_km")
        if isinstance(legs, (int, float)):
            found[entry["day"]] = float(legs)
    return found


def _recorded_effort_minutes(
    trip_figures: Mapping[str, Any] | None,
) -> dict[int, EffortModelMinutes]:
    """Each day's effort-model minutes as the recorded validation holds them, by day number."""
    found = {}
    for entry in (trip_figures or {}).get("days") or []:
        recorded = (entry.get("load") or {}).get("effort_model_minutes")
        if isinstance(recorded, Mapping):
            found[entry["day"]] = EffortModelMinutes(**recorded)
    return found


def checklist(plan: Plan) -> tuple[ChecklistItem, ...]:
    """The plan's checklist in the rider's order, each stop's arrival from its day's schedule.

    The trip's items first, then each day's: a day's items about its stops
    in the stops' order, those about the day as a whole after them; items
    about one stop, and a plan's items saved as lines with no day, in the
    order written (D-16).
    """
    stops = {
        (day.day, stop.name): (index, stop.arrival)
        for day in plan.days
        for index, stop in enumerate(day.stops)
    }
    items = []
    for written, task in enumerate(plan.verification_tasks):
        index, arrival = stops.get((task.day, task.stop or ""), (len(stops), None))
        key = (-1 if task.day is None else task.day, index, written)
        items.append((key, ChecklistItem(task.day, task.stop, arrival, task.text)))
    return tuple(item for _, item in sorted(items, key=lambda pair: pair[0]))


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
