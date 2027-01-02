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

from collections.abc import Collection, Mapping, Sequence
from typing import Any, Literal

from gpx_to_trip.constants.places import CATEGORIES, SIGHTS_TOLD
from gpx_to_trip.constants.route import MIN_FLAT_STRETCH_KM, OFF_RIDE_TOLERANCE_KM
from gpx_to_trip.hours import claim_for
from gpx_to_trip.legs import ride_position
from gpx_to_trip.models.base import StopVerdict, place_ref
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.prefetch import PrefetchedReference
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import DenseArea, PlaceInside, PlannedStop
from gpx_to_trip.ranking.cut import sights_around
from gpx_to_trip.report.gaps import day_service_gaps
from gpx_to_trip.report.inside import inside_rows
from gpx_to_trip.report.map import report_maps
from gpx_to_trip.report.register import source_register
from gpx_to_trip.resolve.lines import stop_lines
from gpx_to_trip.stops.names import (
    both_names,
    line_texts,
    planned_stop_name,
    stop_town,
    unnamed_position,
)
from gpx_to_trip.types.places import Place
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
from gpx_to_trip.types.stops import EffortModelMinutes
from gpx_to_trip.utils.clock import date_text
from gpx_to_trip.utils.geo import Point, cumulative_distances_m, unmeasured_stretches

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
    searched: Collection[str] = (),
    pages: Mapping[str, PrefetchedReference] | None = None,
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
    maps are drawn from; without it the report has none. ``searched`` are the
    places a worker's unsuccessful searches name and ``pages`` the run's
    prefetched Wikipedia pages, both by reference, which the places inside a
    stop are told from (``report.inside``).
    """
    failed = tuple(failed_searches(discovery)) if discovery is not None else ()
    researched = (
        ()
        if plan is None
        else tuple(
            researched_stops(
                plan,
                done_for,
                merged,
                searched=searched,
                pages=pages,
                places=[Place.from_dict(p) for p in (discovery or {}).get("places", ())],
            )
        )
    )
    register = source_register(
        plan,
        retrievals,
        None if discovery is None else tuple(not_searched(discovery)),
        failed,
        shown={i for stop in researched for place in stop.places for i in place.source_ids},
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
    days = tuple(day_contents(plan, trip_figures, discovery, track))
    return ReportContent(
        **header,
        stops=StopCounts.of(plan.model_dump(mode="json")),
        pace=pace(plan),
        days=days,
        backups=tuple(
            (day.day, None if day.backups is None else tuple(day.backups)) for day in plan.days
        ),
        backup_unknown=tuple(name for name, _ in failed if name in backup_categories),
        researched=researched,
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
    plan: Plan,
    done_for: Sequence[DoneFor] | None,
    merged: MergedCandidates | None = None,
    *,
    searched: Collection[str] = (),
    pages: Mapping[str, PrefetchedReference] | None = None,
    places: Sequence[Place] = (),
) -> list[ResearchedStop]:
    """Each researched stop with D-29's verdict, the one ``claims_verified_or_leads`` reads.

    And, in the day's order among them, each position with places to see
    during it, in a dense area, or of sightseeing time in a town, which has no
    verdict: what is told is its places' and the area's figures. Where the
    rider picked none, its places are the first of the group of sights there,
    read from ``places``, the plan's pass (D-83).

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
    claims = {
        id(stop): (verdict, done_for[index] if done_for else None)
        for index, (_, stop, verdict) in enumerate(plan.researched_stops())
    }
    lines = line_texts(plan.request)
    stops = []
    for day, stop in ((d, s) for d in plan.days for s in d.stops):
        area, offered = _group_of(stop, plan.request, places)
        if id(stop) not in claims and not stop.places and area is None:
            continue
        verdict, done = claims.get(id(stop), (None, None))
        ref = stop.placement.place_ref if stop.placement is not None else None
        candidate = by_ref.get(ref) if ref else None
        stops.append(
            ResearchedStop(
                day=day.day,
                date=day.date,
                name=both_names(stop.name, stop.called)
                if id(stop) in claims
                else planned_stop_name(stop, lines),
                at_km=stop.at_km,
                verdict=verdict,
                tiers=tuple(sorted({tiers[i] for i in stop.source_ids if i in tiers})),
                done_for=done,
                hours=None if candidate is None else claim_for(candidate, "hours", day.date),
                access=None if candidate is None else candidate.claim_on("access", day.date),
                arrival=stop.arrival,
                minutes=stop.minutes,
                places=inside_rows(stop.places or offered, day.date, by_ref, searched, pages),
                dense_area=area,
                picked=not offered,
            )
        )
    return stops


def _group_of(
    stop: PlannedStop, request: TripRequest, places: Sequence[Place]
) -> tuple[DenseArea | None, list[PlaceInside]]:
    """The group of sights a stop's time is spent in, and its first ones where none was picked."""
    in_town = stop.kind == "attraction" and stop.resolution == "position" and stop.town is not None
    if stop.places or not (stop.dense_area or in_town):
        return stop.dense_area, []
    preferences = request.preferences
    found = sights_around(
        places,
        ref=stop.dense_area.ref if stop.dense_area is not None else None,
        town=stop.town if stop.dense_area is None else None,
        priority=preferences.interest_categories,
        declined=preferences.declined_places,
    )
    if found is None:
        return stop.dense_area, []
    return stop.dense_area or found[0], [
        PlaceInside(ref=sight.ref, called=str(sight.name), name=sight.name)
        for sight in found[1][:SIGHTS_TOLD]
    ]


def _off_ride(schedule: Mapping[str, Any]) -> Mapping[str, Any]:
    assumptions = schedule.get("assumptions")
    off = assumptions.get("off_ride") if isinstance(assumptions, Mapping) else None
    return off if isinstance(off, Mapping) else {}


def day_contents(
    plan: Plan,
    trip_figures: Mapping[str, Any] | None = None,
    discovery: Mapping[str, Any] | None = None,
    track: Sequence[Point] | None = None,
) -> list[DayContent]:
    """Each day's figures and stop rows, read from the plan and never computed.

    The rows are in the day's order with the before-ride stops first and the
    after-ride ones last, after the riding's end. A day's effort-model minutes are its
    recorded validation's (``trip_figures``), None without one. Its longest
    stretches with no shop and no food are read from the plan's discovery
    pass (``report.gaps``), None without one. Its stretches with no height
    are read from ``track``, the one the plan's km are measured on, None
    without it.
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
        unmeasured=None if not track else _unmeasured(track),
    )


def stage_day_contents(days: Sequence[DayPlan], request: TripRequest) -> list[DayContent]:
    """A selected or adjusted variant's days as ``day_contents`` reads a plan's: no research yet.

    The same rows the report will hold, for the chat's view of a day before
    the plan is saved (``report.day_view``).
    """
    return _day_contents(days, request, {}, {}, {}, {}, None, {}, None)


def _day_contents(
    plan_days: Sequence[DayPlan],
    request: TripRequest,
    tiers: Mapping[str, str],
    verdicts: Mapping[int, StopVerdict],
    titles: Mapping[str, str],
    effort_minutes: Mapping[int, EffortModelMinutes],
    discovery: Mapping[str, Any] | None,
    legs_km: Mapping[int, float],
    unmeasured: Sequence[tuple[float, float]] | None,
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
            town = stop_town(stop, lines)
            rows.append(
                StopRow(
                    arrival=stop.arrival,
                    at_km=stop.at_km,
                    name=stop.name,
                    kind=stop.kind,
                    position=unnamed_position(stop, town, lines),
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
                    called=stop.called,
                    inside_count=len(stop.places),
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
                flat_km=None
                if unmeasured is None
                else _within(unmeasured, day.start_km, day.end_km),
            )
        )
    return days


_RIDING_ORDER = {"before": 0, "during": 1, "after": 2}


def _unmeasured(track: Sequence[Point]) -> list[tuple[float, float]]:
    return unmeasured_stretches(track, cumulative_distances_m(track))


def _within(
    stretches: Sequence[tuple[float, float]], from_km: float, to_km: float
) -> tuple[tuple[float, float], ...]:
    """The stretches cut to a day's km, those shorter than the report names left out."""
    cut = ((max(a, from_km), min(b, to_km)) for a, b in stretches)
    return tuple((a, b) for a, b in cut if round(b - a, 6) >= MIN_FLAT_STRETCH_KM)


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
    in the stops' order, each called as the rider calls it beside the map's
    name (D-83), those about the day as a whole after them; items
    about one stop, and a plan's items saved as lines with no day, in the
    order written (D-16).
    """
    # A stop is named by the plan's name or the one the day view shows, as
    # save-plan accepts either (``assemble.checklist_issues``).
    lines = line_texts(plan.request)
    stops = {}
    for day in plan.days:
        for index, stop in enumerate(day.stops):
            for name in (planned_stop_name(stop, lines), stop.name):
                called = name if name != stop.name else both_names(name, stop.called)
                stops[(day.day, name)] = (index, stop.arrival, called)
    items = []
    for written, task in enumerate(plan.verification_tasks):
        index, arrival, called = stops.get(
            (task.day, task.stop or ""), (len(stops), None, task.stop)
        )
        key = (-1 if task.day is None else task.day, index, written)
        items.append((key, ChecklistItem(task.day, called, arrival, task.text)))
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
