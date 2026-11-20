"""§4: stage variants proposed from the route view (D-57, slice 7e task 8).

Code owns the permitted day counts, the overnight areas a day may end in, the
splits the strategies produce, and each day's figures; the order and the
recommendation are the agent's. Every split is kept, a violating one included:
a limit a variant breaks is evidence for the rider, never a reason to withhold
it, and a hard limit is not relaxed to make one fit.

What the arithmetic can say is stated rather than implied. An even split gives
true lower bounds for distance and ascent; for duration it is an estimate,
because A-12 excludes each day's final hour and a meal has a floor; and meeting
each limit apart is necessary, not sufficient -- a concentrated climb can break
them together, which only a real split shows.

Pure: the view, the request and the pacing come in as values.
"""

from __future__ import annotations

import datetime as dt
import itertools
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from math import ceil
from typing import Any

from .assemble import SCHEDULE_ONLY_STOP_FIELDS
from .clock import SUN_TIMES_METHOD, add_hours, finish_window_h, sun_times, zone
from .models import (
    BreakAdjustment,
    DailyLimits,
    DayCharacteristics,
    DayPlan,
    OvernightArea,
    PlaceResolution,
    PlannedStop,
    PositionResolution,
    StageArea,
    StageStrategy,
    StageVariant,
    StopCandidate,
    StopReading,
    StopSpan,
    StretchBackups,
    TripRequest,
    UnresolvedResolution,
)
from .pacing import TripPacing
from .places import LABEL_CATEGORIES, Place
from .result import Issue
from .route_table import DensityBin, ViewBin, density_scan
from .schedule import (
    Leg,
    StopAddition,
    day_load,
    derive_stop_plan,
    evaluate_day,
    riding_h_at_km,
)
from .settlements import (
    empty_reading,
    group_windows,
    label_point,
    label_span,
    near_point,
    near_span,
)
from .stops import (
    AREA_STRETCH_H,
    BACKUP_CATEGORIES,
    DEFAULT_STOP_TARGETS,
    Discovered,
    day_backups,
    only_service_removed,
    place_day_stops,
)

__all__ = [
    "MAX_DAY_COUNTS",
    "STRATEGIES",
    "WINDOW_CORE_FACTOR",
    "Span",
    "StopContext",
    "adjust_variant",
    "day_counts",
    "minimum_days",
    "overnight_areas",
    "propose_variants",
    "route_windows",
    "spare_time",
    "summary_issues",
]

STRATEGIES: tuple[StageStrategy, ...] = ("preferred", "balanced", "long-first", "short-first")

# How many day counts are tried, from the hard minimum. A first figure: enough
# to show the trade the next day buys, few enough to compare side by side.
MAX_DAY_COUNTS = 4

# Day counts tried where the request bounds nothing at all.
UNBOUNDED_DAY_COUNTS: tuple[int, ...] = (1, 2, 3)

# The furthest an even-split search for a duration minimum goes before it says
# no count meets the limit.
MAX_MINIMUM_SEARCH = 60


# The core factor a day's windows are found at: every window at or above the
# background. A window does not change with the factor, only whether it is
# accepted, so each carries its ``peak_ratio`` and the reader judges strength
# from that figure instead of a second run (slice 7e task 9). D-27's own
# default stays ``propose-areas``' acceptance.
WINDOW_CORE_FACTOR = 1.0


# --- spans and areas -----------------------------------------------------------


@dataclass(frozen=True)
class Span:
    """A run of the view's bins: one day, or the stretch a strategy weighs.

    The closest existing type is :class:`~gpx_to_trip.schedule.Leg`, and it
    cannot hold the invariant this exists for: **the bins a day covers**, so
    its climbing is known only where every bin's is and its final hour can be
    found along it.
    """

    bins: tuple[ViewBin, ...]

    @property
    def from_km(self) -> float:
        return self.bins[0].from_km

    @property
    def to_km(self) -> float:
        return self.bins[-1].to_km

    @property
    def distance_km(self) -> float:
        return self.to_km - self.from_km

    @property
    def ascent_m(self) -> float | None:
        if any(b.ascent_m is None for b in self.bins):
            return None
        return sum(b.ascent_m or 0.0 for b in self.bins)

    def legs(self) -> list[Leg]:
        return [Leg(b.from_km, b.to_km, b.ascent_m) for b in self.bins]


def overnight_areas(view: Sequence[ViewBin]) -> list[StageArea]:
    """Every run of adjacent bins holding at least one overnight candidate."""
    areas: list[StageArea] = []
    run: list[ViewBin] = []
    for bin_ in [*view, None]:
        if bin_ is not None and bin_.counts.get("overnight", 0) > 0:
            run.append(bin_)
            continue
        if run:
            offsets = [b.overnight_offset_m for b in run if b.overnight_offset_m is not None]
            areas.append(
                StageArea(
                    from_km=run[0].from_km,
                    to_km=run[-1].to_km,
                    candidates=sum(b.counts.get("overnight", 0) for b in run),
                    isolated=len(run) == 1,
                    nearest_offset_m=min(offsets) if offsets else None,
                )
            )
            run = []
    return areas


# --- how many days -------------------------------------------------------------


def _fits_duration(span_km: float, ascent_m: float | None, pacing: TripPacing, limit_h: float):
    legs = [Leg(0.0, span_km, ascent_m)]
    plan = derive_stop_plan(legs, pacing)
    load = day_load(span_km, ascent_m, pacing=pacing, stop_plan=plan)
    return load.riding_day_h <= limit_h


def minimum_days(
    view: Sequence[ViewBin],
    limits: DailyLimits,
    pacing: TripPacing,
    start_time: dt.time | None = None,
) -> dict[str, int | None]:
    """Per hard limit, the fewest days an even split of the route meets it with.

    Distance and ascent give true lower bounds; duration is an estimate from an
    even split. An ascent limit over climbing that is not all measured is None:
    the minimum cannot be known, and is not taken from the part that was.
    """
    whole = Span(tuple(view))
    total_km, total_ascent = whole.distance_km, whole.ascent_m
    minimum: dict[str, int | None] = {}
    if limits.max_distance_km:
        minimum["max_distance_km"] = max(1, ceil(total_km / limits.max_distance_km))
    if limits.max_ascent_m:
        minimum["max_ascent_m"] = (
            None if total_ascent is None else max(1, ceil(total_ascent / limits.max_ascent_m))
        )
    if limits.max_day_duration_h:
        found = None
        for days in range(1, MAX_MINIMUM_SEARCH + 1):
            ascent = None if total_ascent is None else total_ascent / days
            if _fits_duration(total_km / days, ascent, pacing, limits.max_day_duration_h):
                found = days
                break
        minimum["max_day_duration_h"] = found
    # A finish time bounds the whole day from its start (D-74); with no
    # activity off the bike known yet, that is the riding day.
    window = None if start_time is None else finish_window_h(limits.max_finish_time, start_time)
    if window is not None:
        found = None
        for days in range(1, MAX_MINIMUM_SEARCH + 1):
            ascent = None if total_ascent is None else total_ascent / days
            if _fits_duration(total_km / days, ascent, pacing, window):
                found = days
                break
        minimum["max_finish_time"] = found
    return minimum


def day_counts(total_km: float, request: TripRequest, minimum: dict[str, int | None]) -> list[int]:
    """The day counts to propose variants for, base first.

    A fixed ``days`` is the base; where it is below the hard minimum, the
    minimum is added as the evidence the rider needs. Otherwise from the hard
    minimum to the natural count from the preferred distance plus one. A request
    that bounds nothing tries a few counts, and the caller says nothing bounded
    them.
    """
    known = [value for value in minimum.values() if value is not None]
    floor = max(known, default=1)
    if request.days is not None:
        return [request.days] + ([floor] if floor > request.days else [])
    limits = request.limits
    if not _bounded(limits):
        return list(UNBOUNDED_DAY_COUNTS)
    natural = (
        max(floor, ceil(total_km / limits.preferred_distance_km))
        if limits.preferred_distance_km
        else floor
    )
    return list(range(floor, natural + 2))[:MAX_DAY_COUNTS]


def _bounded(limits: DailyLimits) -> bool:
    return any(
        value is not None
        for value in (
            limits.preferred_distance_km,
            limits.max_distance_km,
            limits.max_ascent_m,
            limits.max_day_duration_h,
        )
    )


# --- where each day ends -------------------------------------------------------


def _ends(view: Sequence[ViewBin], areas: Sequence[StageArea]) -> list[tuple[int, StageArea]]:
    """Every bin index a day may end after, with the area it lies in."""
    ends: list[tuple[int, StageArea]] = []
    for index, bin_ in enumerate(view[:-1]):  # the route's own end is not an overnight
        area = next((a for a in areas if a.from_km <= bin_.from_km and bin_.to_km <= a.to_km), None)
        if area is not None:
            ends.append((index, area))
    return ends


def _nearest_end(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    after: int,
    target_km: float,
) -> int | None:
    """The bin index nearest ``target_km`` past ``after``, by area.

    Closeness to the target decides; a difference of one bin or less is a tie,
    and the area with more candidates takes it -- at 1 km bins, half a
    kilometre is noise.
    """
    options = [(index, area) for index, area in ends if index > after]
    if not options:
        return None
    best_per_area: dict[tuple[float, float], tuple[float, int, StageArea]] = {}
    for index, area in options:
        distance = abs(view[index].to_km - target_km)
        key = (area.from_km, area.to_km)
        if key not in best_per_area or distance < best_per_area[key][0]:
            best_per_area[key] = (distance, index, area)
    nearest = min(entry[0] for entry in best_per_area.values())
    width = view[0].to_km - view[0].from_km
    tied = [entry for entry in best_per_area.values() if entry[0] - nearest <= width]
    _, index, _ = max(tied, key=lambda entry: (entry[2].candidates, -entry[0]))
    return index


def _fits(
    span: Span, limits: DailyLimits, pacing: TripPacing, window_h: float | None = None
) -> bool:
    if limits.max_distance_km is not None and span.distance_km > limits.max_distance_km:
        return False
    ascent = span.ascent_m
    if limits.max_ascent_m is not None and ascent is not None and ascent > limits.max_ascent_m:
        return False
    if limits.max_day_duration_h is not None or window_h is not None:
        plan = derive_stop_plan(span.legs(), pacing)
        load = day_load(span.distance_km, ascent, pacing=pacing, stop_plan=plan)
        if limits.max_day_duration_h is not None and load.riding_day_h > limits.max_day_duration_h:
            return False
        if window_h is not None and load.total_h > window_h:
            return False
    return True


def _split(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    days: int,
    strategy: StageStrategy,
    limits: DailyLimits,
    pacing: TripPacing,
    window_h: float | None = None,
) -> tuple[int, ...] | None:
    """The bin indexes each day but the last ends after, or None where no split exists."""
    if days == 1:
        return ()
    if strategy == "short-first":
        mirrored = _mirror(view)
        mirrored_ends = [(len(view) - 2 - index, area) for index, area in ends]
        split = _split(mirrored, mirrored_ends, days, "long-first", limits, pacing, window_h)
        return None if split is None else tuple(sorted(len(view) - 2 - i for i in split))

    route_end = view[-1].to_km
    chosen: list[int] = []
    after = -1
    for day in range(1, days):
        start_km = view[after + 1].from_km
        if strategy == "long-first":
            fitting = [
                index
                for index, _ in ends
                if index > after
                and _fits(Span(tuple(view[after + 1 : index + 1])), limits, pacing, window_h)
            ]
            nearest = [index for index, _ in ends if index > after]
            index = max(fitting) if fitting else (min(nearest) if nearest else None)
        else:
            if strategy == "preferred" and limits.preferred_distance_km:
                target = start_km + limits.preferred_distance_km
            else:
                target = start_km + (route_end - start_km) / (days - day + 1)
            index = _nearest_end(view, ends, after, target)
        if index is None:
            return None
        chosen.append(index)
        after = index
    return tuple(chosen)


def _mirror(view: Sequence[ViewBin]) -> list[ViewBin]:
    """The view ridden backwards, for the short-first strategy's mirror split.

    A day's climbing is the sum of its bins whichever way they are walked, which
    is all the fit test reads.
    """
    end = view[-1].to_km
    return [
        ViewBin(
            from_km=end - b.to_km,
            to_km=end - b.from_km,
            ascent_m=b.ascent_m,
            counts=b.counts,
            riding_min=b.riding_min,
            overnight_offset_m=b.overnight_offset_m,
        )
        for b in reversed(view)
    ]


# --- the variants --------------------------------------------------------------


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
        scan = density_scan(bins, category, core_factor=WINDOW_CORE_FACTOR)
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


def label_stops(stops: Sequence[PlannedStop], discovered: Discovered) -> list[PlannedStop]:
    """Each stop with its settlement label and what is around it (slice 8b decision 2).

    An area break is labelled by span membership, a point stop by the nearest
    node within the settlement radius; a stop with no position stays
    unlabelled. The label is None where the pass did not search settlements,
    so it never reads as no town.
    """
    searched = "settlement" in discovered.radius_m
    labelled = []
    for stop in stops:
        if stop.span is not None:
            names = label_span(discovered.places, stop.span.from_km, stop.span.to_km)
            near = near_span(
                discovered.places, discovered.radius_m, stop.span.from_km, stop.span.to_km
            )
        elif stop.at_km is not None:
            names = label_point(discovered.places, stop.at_km)
            near = near_point(discovered.places, discovered.radius_m, stop.at_km)
        else:
            labelled.append(stop)
            continue
        settlements = names if searched else None
        reading = empty_reading(settlements, near)
        notes = stop.notes
        if reading is not None:
            notes = f"{notes} {reading}" if notes else reading
        labelled.append(
            stop.model_copy(update={"settlements": settlements, "near": near, "notes": notes})
        )
    return labelled


def _characteristics(
    day: int,
    span: Span,
    mean_ascent: float | None,
    area: StageArea | None,
    previous_area: StageArea | None,
    limits: DailyLimits,
    windows: Sequence[StopSpan] = (),
) -> DayCharacteristics:
    measured = [b for b in span.bins if b.ascent_m is not None]
    steepest = max(measured, key=lambda b: b.ascent_m or 0.0) if measured else None
    delta = (
        round(span.distance_km - limits.preferred_distance_km, 3)
        if limits.preferred_distance_km
        else None
    )
    ascent = span.ascent_m
    day_windows = [w for w in windows if w.from_km < span.to_km and w.to_km > span.from_km]
    return DayCharacteristics(
        day=day,
        preferred_delta_km=delta,
        ascent_vs_mean_m=(
            round(ascent - mean_ascent, 1)
            if ascent is not None and mean_ascent is not None
            else None
        ),
        steepest_from_km=steepest.from_km if steepest else None,
        steepest_to_km=steepest.to_km if steepest else None,
        overnight=area,
        previous_area_to_km=previous_area.to_km if previous_area else None,
        windows=day_windows,
        settlements=group_windows(day_windows),
    )


def _candidate_km(candidate: StopCandidate) -> float | None:
    outcome = candidate.outcome
    if isinstance(outcome, (PlaceResolution, PositionResolution)):
        return outcome.at_km
    return None


def _stop_name(candidate: StopCandidate) -> str:
    """What a rider's resolved stop is called in the plan.

    The rider's name, else the place's; a place mapped without a name is called
    by its category and kilometre, never by the line, whose text holds the
    minutes and the rider's notes (slice 8b task 2). A position in a town is
    called by the town (task 9); any other position has no place, and the line
    is all there is to call it by.
    """
    reading, outcome = candidate.reading, candidate.outcome
    if reading.name:
        return reading.name
    if isinstance(outcome, PlaceResolution):
        return outcome.name or f"{outcome.category} at km {outcome.at_km:.1f}"
    if isinstance(outcome, PositionResolution) and outcome.settlement:
        return outcome.settlement
    return reading.line


# The overnight's detour is ridden out and back, folded into its day as
# distance (D-49): twice the straight-line offset of the nearest area. Kept
# as it was built when the stops' reach budget gave way to their detour time
# (slice 8d P3).
OVERNIGHT_DETOUR_FACTOR = 2.0


def detour_speed_kmh(pacing: TripPacing) -> float:
    """The speed a stop's detour is timed at: the rider's own, else the flat speed (D-86)."""
    return pacing.speed.avg_speed_kmh or pacing.speed.flat_speed_kmh


def _additions(span: Span, candidates: Sequence[StopCandidate], last: bool) -> list[StopAddition]:
    """The rider's resolved stops inside the day, with the minutes they gave.

    A stop the rider named without a length is counted at zero -- nobody gave a
    figure, so none is invented -- and says so; the merge of marks then gives it
    the minutes of a rule mark that folds into it (slice 8d decision 3).
    """
    additions = []
    for candidate in candidates:
        at_km = _candidate_km(candidate)
        if at_km is None or at_km < span.from_km or (at_km >= span.to_km and not last):
            continue
        reading = candidate.reading
        minutes = reading.minutes
        additions.append(
            StopAddition(
                name=_stop_name(candidate),
                minutes=minutes or 0.0,
                placed_by=(
                    f"the rider's line, resolved as {candidate.candidate_id}"
                    + ("" if minutes is not None else "; no length was given, so it counts as 0")
                ),
                at_km=at_km,
                source_ids=list(reading.minutes_source_ids),
                kind=reading.kind,
                ref=candidate.candidate_id,
                minutes_origin=_minutes_origin(reading),
            )
        )
    return additions


def _minutes_origin(reading: StopReading) -> str:
    """Where a rider's line's minutes come from (D-90): theirs, a source's, or none.

    A figure with the sources it was read from is the source's, put in the
    request by the rider's yes (D-60, slice 8d P24); a figure alone is the
    rider's, 0 included -- the rider riding past. No figure is none: zero, and
    never the effort model's share (decision 6).
    """
    if reading.minutes is None:
        return "none"
    return "source" if reading.minutes_source_ids else "rider"


def _assess(
    span: Span,
    area: StageArea | None,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    last: bool,
    number: int = 1,
    detour_minutes: float = 0.0,
) -> tuple[dict, list[Issue], bool]:
    """One day's schedule, as ``evaluate_day`` records it, and its violations.

    The same record a plan day has always carried -- the clock times the report
    reads, the stop budget's derivation, the additions and what placed them,
    time off the bike at either end (D-38, D-39) -- so a variant's day becomes
    the plan's with nothing left to compute (slice 7e task 11).

    The overnight's detour is folded into the day it belongs to as a costed
    distance (D-49). A day whose climbing is unmeasured under a model that reads
    it has an unknown riding time, so a duration limit over it is unverifiable,
    never passed (D-04).
    """
    detour_m = (
        OVERNIGHT_DETOUR_FACTOR * area.nearest_offset_m
        if area is not None and area.nearest_offset_m is not None
        else 0.0
    )
    legs = span.legs()
    plan = derive_stop_plan(legs, pacing, _additions(span, candidates, last))
    additions = plan.additions
    day = evaluate_day(
        number,
        request.start_time_for(number),
        span.distance_km + detour_m / 1000.0,
        span.ascent_m,
        pacing=pacing,
        limits=request.limits,
        stop_plan=plan,
        stop_additions=additions,
        ride_from_km=span.from_km,
        ride_to_km=span.to_km,
        detour_minutes=detour_minutes,
    )
    violations = list(day.violations)
    time_known = not (span.ascent_m is None and pacing.speed.reads_ascent)
    passed_duration = not any(
        v.code in ("max_duration_exceeded", "max_finish_exceeded") for v in violations
    )
    bounded = (
        request.limits.max_day_duration_h is not None or request.limits.max_finish_time is not None
    )
    if span.ascent_m is None and bounded and passed_duration:
        # Unmeasured climbing leaves A-12's surcharge unknown under any speed
        # model, and the riding time too under one that reads the climbing, so
        # a duration that passed is an understatement, not a pass.
        violations.append(
            Issue(
                code="max_day_duration_unverifiable",
                severity="warning",
                message=(
                    "Part of this day's climbing is unmeasured, so its stop budget"
                    + ("" if time_known else " and its riding time")
                    + " are understated and the duration limit cannot be checked."
                ),
                detail={"limit": request.limits.max_day_duration_h, "actual": None},
            )
        )
    schedule = {
        **day.to_dict(),
        "detour_m": round(detour_m, 1),
        "riding_time_known": time_known,
        "violations": [v.to_dict() for v in violations],
    }
    return schedule, violations, time_known


@dataclass(frozen=True)
class StopContext:
    """What placing a variant's stops reads beyond the day: the pass and its rules.

    The closest existing type is :class:`~gpx_to_trip.stops.Discovered`, and it
    cannot hold the invariant this exists for: **one placement setting for
    every variant of a proposal**, so two variants differ by their splits and
    their granularity, never by the rules their stops were placed under.
    """

    discovered: Discovered
    targets: Mapping[str, Sequence[str]] = field(default_factory=lambda: dict(DEFAULT_STOP_TARGETS))
    # What the run's research settled something about, by OSM reference. Empty
    # at §4, which runs before research; §6's adjustment reads the merge (D-87).
    researched: Collection[tuple[str, int]] = frozenset()
    # The rider's interest_categories: what the readings name first (D-53, D-65).
    priority: Sequence[str] = ()


def _decided(
    span: Span,
    candidates: Sequence[StopCandidate],
    last: bool,
    discovered: Discovered,
    merged: Sequence[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    """The rider's resolved stops inside the day, as the stop documents placement takes.

    A place outcome names its OSM reference, so its cost and weight are reported
    against the place (D-40); a position outcome has no place and keeps the
    rider's kilometre, its figures unknown. A position in a town cites the
    discovery source its node came from, which is what established the town is
    there (D-83). The minutes and purposes are the day's load's own, after the
    merge of marks (``merged``, the schedule's additions): the rider's, zero
    where none was given, or a folded mark's where that is longer.
    """
    by_ref = {str(a.get("ref")): a for a in merged if a.get("ref") is not None}
    stops = []
    for candidate in candidates:
        at_km = _candidate_km(candidate)
        if at_km is None or at_km < span.from_km or (at_km >= span.to_km and not last):
            continue
        reading, outcome = candidate.reading, candidate.outcome
        minutes = reading.minutes
        load = by_ref.get(candidate.candidate_id) or {}
        duration = float(load.get("minutes", minutes or 0.0))
        purposes = list(load.get("purposes") or [reading.kind])
        stop: dict[str, Any] = {
            "name": _stop_name(candidate),
            "kind": reading.kind,
            "duration_min": duration,
            "minutes_origin": load.get("minutes_origin") or _minutes_origin(reading),
            "at_km": at_km,
            "candidate_id": candidate.candidate_id,
            "resolution": outcome.resolution,
            "purposes": purposes,
            "notes": f"The rider's line {reading.line!r}"
            + (
                f"; it also serves the {' and '.join(purposes[1:])} mark that folded into it"
                + (
                    f", whose {duration:.0f} minutes it keeps."
                    if duration > (minutes or 0.0)
                    else "."
                )
                if len(purposes) > 1
                else "."
                if minutes is not None
                else "; no length was given, so it counts as 0."
            ),
        }
        # The sources a sourced figure was read from are the stop's (D-90).
        stop["source_ids"] = list(reading.minutes_source_ids)
        if isinstance(outcome, PlaceResolution):
            stop["osm_type"] = outcome.osm_type
            stop["osm_id"] = outcome.osm_id
        elif isinstance(outcome, PositionResolution) and outcome.settlement:
            stop["source_ids"] += list(discovered.source_ids.get("settlement", []))
            # Over a settlement the stop is on the route: no detour (D-83, D-86).
            stop["detour_min"] = 0.0
        stops.append(stop)
    return stops


def _place(
    span: Span,
    schedule: Mapping[str, Any],
    number: int,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    last: bool,
    context: StopContext,
    area_h: float | None,
    adjustments: Sequence[BreakAdjustment] = (),
) -> tuple[list[PlannedStop], dict[str, Any], list[StretchBackups]]:
    """The day's stops through the one placement step (D-40), what it was run with,
    and the backups between them (slice 8d task 7).

    The legs are the view's, at the trip's pace -- the same ones that budgeted
    the day -- so a break moves by the figures that placed it.
    """
    legs = span.legs()
    leg_times = [pacing.speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
    date = request.start_date + dt.timedelta(days=number - 1) if request.start_date else None
    day = {
        "start_time": schedule["start_time"],
        "riding_start_time": schedule["riding_start_time"],
        "stops": schedule["stops"],
        "stop_additions": schedule["stop_additions"],
    }
    decided = _decided(
        span, candidates, last, context.discovered, schedule.get("stop_additions") or ()
    )
    places = {(p.osm_type, p.osm_id): p for p in context.discovered.places}
    # A place the rider declined is never placed, as §6's decline is not: the
    # request's decline holds for every proposal, not only the adjusted one.
    exclude = {(a.osm_type, a.osm_id) for a in adjustments if a.action == "decline"}
    exclude |= request.preferences.declined_keys()
    index_of = {stop.get("break_id"): i for i, stop in enumerate(schedule["stops"])}
    settle = {
        index_of[a.break_id]: places[(a.osm_type, a.osm_id)]
        for a in adjustments
        if a.action == "settle"
    }
    move = {index_of[a.break_id]: a.at_km for a in adjustments if a.action == "move"}
    placed = place_day_stops(
        day,
        legs,
        leg_times,
        context.discovered,
        context.targets,
        decided=[("stop-candidates", {"stops": decided})] if decided else (),
        speed_kmh=detour_speed_kmh(pacing),
        date=date,
        area_h=area_h,
        researched=context.researched,
        exclude=exclude,
        settle=settle,
        move=move,
        # The readings are for a named variant; an area break already offers its
        # stretch (slice 7b, D-65).
        reading_h=None if area_h is not None else AREA_STRETCH_H,
        priority=context.priority,
    )
    stops = label_stops(
        [
            PlannedStop.model_validate(
                {k: v for k, v in stop.items() if k not in SCHEDULE_ONLY_STOP_FIELDS}
            )
            for stop in placed.stops
        ],
        context.discovered,
    )
    record = {
        "detour_speed_kmh": detour_speed_kmh(pacing),
        # The rider's interest_categories, which every candidate's weight read
        # (A-19), so query-break weighs the same places the same way.
        "priority": list(context.priority),
        "targets": {kind: list(names) for kind, names in context.targets.items()},
        "area_h": area_h,
        "date": date.isoformat() if date else None,
        # Research runs after §4, so at §4 nothing here was weighed by it.
        "researched": bool(context.researched),
        "issues": [issue.to_dict() for issue in placed.issues],
    }
    if adjustments:
        record["adjustments"] = [a.model_dump(mode="json") for a in adjustments]
    # Cut at the stops as placed, so a move or a settle moves the stretches.
    backups = day_backups(
        stops, context.discovered, span.from_km, span.to_km, detour_speed_kmh(pacing)
    )
    record["issues"] += [
        issue.to_dict()
        for issue in only_service_removed(
            stops,
            context.discovered,
            span.from_km,
            span.to_km,
            _folded_away(schedule, context.discovered, AREA_STRETCH_H * detour_speed_kmh(pacing)),
        )
    ]
    return stops, record, backups


def _folded_away(
    schedule: Mapping[str, Any], discovered: Discovered, window_km: float
) -> list[tuple[Place, str]]:
    """The services inside the window of each mark the merge folded into a rider's stop.

    What the fold took a stop away from (slice 8d task 8): the rest the rider's
    Platforma stop absorbed was due beside Rabat, the only shop for 45 km.
    """
    lost: list[tuple[Place, str]] = []
    for found in schedule.get("violations") or []:
        if found.get("code") != "break_absorbed_by_rider_stop":
            continue
        detail = found.get("detail") or {}
        folded = " and ".join(detail.get("folded") or ["rule"])
        for km in detail.get("folded_at_km") or []:
            change = (
                f"the {folded} mark due at km {km:.1f} folded into the rider's "
                f"{detail.get('rider_stop')} (km {float(detail.get('rider_stop_at_km') or 0):.1f})"
            )
            lost += [
                (place, change)
                for place in discovered.places
                if place.category in BACKUP_CATEGORIES and abs(place.at_km - km) <= window_km
            ]
    return lost


def _unresolved_note(candidates: Sequence[StopCandidate]) -> list[str]:
    """What makes a day provisional: every unresolved line, by its id.

    With no kilometre, every day is one it could fall in.
    """
    return [
        f"{c.reading.field} line {c.reading.line!r} ({c.candidate_id}) is unresolved; "
        "this day may have to hold it."
        for c in candidates
        if isinstance(c.outcome, UnresolvedResolution)
    ]


def _variant(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    split: tuple[int, ...],
    strategies: list[StageStrategy],
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    context: StopContext | None = None,
    area_h: float | None = None,
    windows: Sequence[StopSpan] = (),
    adjust: Mapping[int, Sequence[BreakAdjustment]] | None = None,
) -> StageVariant:
    area_at = dict(ends)
    unresolved = _unresolved_note(candidates)
    bounds = [-1, *split, len(view) - 1]
    spans = [Span(tuple(view[a + 1 : b + 1])) for a, b in itertools.pairwise(bounds)]
    whole = Span(tuple(view))
    mean_ascent = None if whole.ascent_m is None else whole.ascent_m / len(spans)
    preferred = request.limits.preferred_distance_km

    days: list[DayPlan] = []
    characteristics: list[DayCharacteristics] = []
    errors = unverifiable = breaches = 0
    riding_days: list[float | None] = []
    detour_total = 0.0
    for number, (span, end_index) in enumerate(zip(spans, bounds[1:], strict=False), start=1):
        last = number == len(spans)
        area = None if last else area_at.get(end_index)
        previous = None
        if area is not None and preferred and span.distance_km > preferred:
            target = span.from_km + preferred
            before = [a for _, a in ends if span.from_km < a.to_km <= target]
            previous = max(before, key=lambda a: a.to_km) if before else None
        schedule, violations, time_known = _assess(
            span, area, request, pacing, candidates, last, number
        )
        name_breaks(schedule["stops"], number)
        stops: list[PlannedStop] = []
        backups: list[StretchBackups] | None = None
        if context is not None:
            stops, placement, backups = _place(
                span,
                schedule,
                number,
                request,
                pacing,
                candidates,
                last,
                context,
                area_h,
                (adjust or {}).get(number, ()),
            )
            # The ride out to the stops' places and back is known once they
            # have places, and it is riding: the day is timed again with it,
            # its stops and their placement kept (D-86).
            detours = sum(stop.detour_min or 0.0 for stop in stops)
            if detours > 0:
                rule_stops = schedule["stops"]
                schedule, violations, time_known = _assess(
                    span, area, request, pacing, candidates, last, number, detours
                )
                schedule["stops"] = rule_stops
            schedule["placement"] = placement
        errors += sum(1 for v in violations if v.severity == "error")
        unverifiable += sum(1 for v in violations if v.code in LIMIT_UNVERIFIABLE)
        breaches += sum(1 for v in violations if v.code.startswith("preferred_"))
        riding_days.append(schedule["riding_day_h"] if time_known else None)
        detour_total += schedule["detour_m"]
        days.append(
            DayPlan(
                day=number,
                date=(
                    request.start_date + dt.timedelta(days=number - 1)
                    if request.start_date
                    else None
                ),
                start_time=request.start_time_for(number),
                start_km=round(span.from_km, 3),
                end_km=round(span.to_km, 3),
                distance_km=round(span.distance_km, 3),
                ascent_m=span.ascent_m,
                stops=stops,
                backups=backups,
                schedule=schedule,
                provisional=bool(unresolved),
                uncertainties=unresolved,
                overnight=(
                    OvernightArea(
                        area=f"km {area.from_km:g}-{area.to_km:g}",
                        at_km=round(span.to_km, 3),
                        rationale=(
                            f"{area.candidates} overnight candidate(s) mapped"
                            + (", an isolated area" if area.isolated else "")
                        ),
                    )
                    if area
                    else None
                ),
            )
        )
        characteristics.append(
            _characteristics(number, span, mean_ascent, area, previous, request.limits, windows)
        )
    deltas = [
        abs(c.preferred_delta_km) for c in characteristics if c.preferred_delta_km is not None
    ]
    return StageVariant(
        variant_id=f"{len(spans)}d-{'area-based' if area_h is not None else strategies[0]}",
        day_count=len(spans),
        strategies=strategies,
        area_based=area_h is not None,
        days=days,
        day_characteristics=characteristics,
        meets_hard_limits=False if errors else (None if unverifiable else True),
        longest_day_km=max(d.distance_km for d in days),
        longest_riding_day_h=(
            None if any(h is None for h in riding_days) else round(max(riding_days), 3)
        ),
        max_preferred_delta_km=round(max(deltas), 3) if deltas else None,
        preference_breaches=breaches,
        detour_m=round(detour_total, 1),
    )


_VERDICT_ORDER = {True: 0, None: 1, False: 2}

# A hard limit that could not be checked on a day. An understated stop budget
# on its own (`rest_time_ascent_unverifiable`) is not one of them.
LIMIT_UNVERIFIABLE = frozenset({"max_ascent_unverifiable", "max_day_duration_unverifiable"})

# The request field each hard-limit violation is about.
_LIMIT_FIELDS = {
    "max_distance_exceeded": "max_distance_km",
    "max_ascent_exceeded": "max_ascent_m",
    "max_duration_exceeded": "max_day_duration_h",
}


def propose_variants(
    view: Sequence[ViewBin],
    request: TripRequest,
    pacing: TripPacing,
    counts: Sequence[int],
    candidates: Sequence[StopCandidate] = (),
    context: StopContext | None = None,
) -> list[StageVariant]:
    """Every distinct split the strategies produce for each day count, assessed.

    Two strategies that produce the same split are one variant carrying both
    tags. A day count no strategy can split -- too few overnight areas -- has
    no variant, which the summary reports. Variants that meet every hard limit
    come first, then those that could not be checked, then those that break
    one; within each, by day count and strategy. The order between them past
    that is the agent's.

    With a ``context`` each day's stops are placed (slice 7e task 9): a place
    where one is in reach, a position with its search where none is, the
    rider's resolved stops as decided ones. And one more variant is added --
    the first one's split, area-based: each break a stretch of
    ``AREA_STRETCH_H`` either side of its mark with its options (A-18). It
    follows the variant it copies, whose verdict it shares.
    """
    areas = overnight_areas(view)
    ends = _ends(view, areas)
    variants: list[StageVariant] = []
    splits: dict[str, tuple[int, ...]] = {}
    windows = route_windows(view, context.discovered) if context is not None else []
    for days in counts:
        found: dict[tuple[int, ...], list[StageStrategy]] = {}
        # The split reads day 1's start for every day; each day's own start is
        # what its schedule checks the finish against.
        window = finish_window_h(request.limits.max_finish_time, request.start_time_for(1))
        for strategy in STRATEGIES:
            split = _split(view, ends, days, strategy, request.limits, pacing, window)
            if split is not None:
                found.setdefault(split, []).append(strategy)
        for split, strategies in found.items():
            variant = _variant(
                view, ends, split, strategies, request, pacing, candidates, context, None, windows
            )
            variants.append(variant)
            splits[variant.variant_id] = split

    def order(v: StageVariant) -> tuple:
        return (
            _VERDICT_ORDER[v.meets_hard_limits],
            v.day_count,
            STRATEGIES.index(v.strategies[0]),
            v.area_based,
        )

    variants.sort(key=order)
    if context is not None and variants:
        first = variants[0]
        variants.append(
            _variant(
                view,
                ends,
                splits[first.variant_id],
                first.strategies,
                request,
                pacing,
                candidates,
                context,
                AREA_STRETCH_H,
                windows,
            )
        )
        variants.sort(key=order)
    return variants


def break_id(day: int, stop: Mapping[str, Any]) -> str:
    """A rule-placed break's name: its day, its kind and its riding-time mark.

    Derived from what defines the break, as a stop candidate's id is derived
    from its line (D-55), so it holds while the rule's marks hold -- a break
    moved, settled or declined leaves it as it was -- and changes when the
    marks do: a new pace, a new split, or a rider stop that resets the marks
    after it (D-85), which is a different break. Riding time excludes stops, so
    a stop added before the mark does not move it. The position along the
    route is the fallback for a break with no mark.
    """
    kind = str(stop.get("kind", "other"))
    mark = stop.get("after_h")
    if isinstance(mark, int | float):
        return f"d{day}-{kind}-{float(mark):.2f}h"
    return f"d{day}-{kind}-km{float(stop.get('at_km') or 0.0):.2f}"


def name_breaks(stops: Sequence[dict[str, Any]], day: int) -> None:
    """Give each of a day's rule-placed breaks its ``break_id``, made unique if two coincide."""
    seen: dict[str, int] = {}
    for stop in stops:
        name = break_id(day, stop)
        seen[name] = seen.get(name, 0) + 1
        stop["break_id"] = name if seen[name] == 1 else f"{name}-{seen[name]}"


def adjust_variant(
    view: Sequence[ViewBin],
    variant: StageVariant,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    context: StopContext,
    adjustments: Sequence[BreakAdjustment],
) -> tuple[StageVariant | None, list[Issue]]:
    """The selected variant again, with §6's adjustments applied (slice 7e task 15).

    Recomputed from the variant's own split rather than edited, so the whole set
    of adjustments is applied each time and nothing stacks. Neither adjustment
    changes a day's time: a decline places the break without the place, a
    settle gives the break the chosen place at its own minutes. A visit asking
    for more than its break is reported, ``visit_exceeds_break``, for the rider
    to decide -- added time is a request line, not an adjustment (D-38).

    None with the errors where an adjustment names a day, a break or a place
    the variant and the pass do not hold: the set is applied whole or not at all.
    """
    issues: list[Issue] = []
    places = {(p.osm_type, p.osm_id) for p in context.discovered.places}
    # A day's end_km is the bin's own end, rounded as DayPlan records it.
    index_at = {round(b.to_km, 3): i for i, b in enumerate(view)}
    split = tuple(index_at[round(day.end_km, 3)] for day in variant.days[:-1])
    bounds = [-1, *split, len(view) - 1]
    spans = {
        number: Span(tuple(view[a + 1 : b + 1]))
        for number, (a, b) in enumerate(itertools.pairwise(bounds), start=1)
    }
    located: dict[str, tuple[int, dict[str, Any]]] = {
        str(stop.get("break_id")): (day.day, stop)
        for day in variant.days
        for stop in (day.schedule or {}).get("stops") or []
    }
    by_day: dict[int, list[BreakAdjustment]] = {}
    for adjustment in adjustments:
        where = {"break_id": adjustment.break_id}
        if adjustment.break_id not in located:
            issues.append(
                Issue(
                    code="break_not_found",
                    severity="error",
                    message=(
                        f"{variant.variant_id} has no break {adjustment.break_id!r}. A break is "
                        "named by the break_id its day's schedule.stops carries; one that is "
                        "gone was absorbed or re-placed by a later proposal, so the adjustment "
                        "is about a break this variant does not have."
                    ),
                    detail={**where, "breaks": sorted(located)},
                )
            )
            continue
        number, rule_stop = located[adjustment.break_id]
        by_day.setdefault(number, []).append(adjustment)
        if adjustment.action == "move":
            issue = _move_issue(adjustment, number, rule_stop, spans, pacing)
            if issue is not None:
                issues.append(issue)
            continue
        if (adjustment.osm_type, adjustment.osm_id) not in places:
            issues.append(
                Issue(
                    code="adjusted_place_not_discovered",
                    severity="error",
                    message=(
                        f"{adjustment.osm_type}/{adjustment.osm_id} is not in the pass the "
                        "proposal was built from, so it has no position to place a break at."
                    ),
                    detail={**where, "osm_type": adjustment.osm_type, "osm_id": adjustment.osm_id},
                )
            )
            continue
        minutes = float(rule_stop.get("duration_min") or 0.0)
        if (
            adjustment.action == "settle"
            and adjustment.minutes is not None
            and adjustment.minutes > minutes
        ):
            issues.append(
                Issue(
                    code="visit_exceeds_break",
                    severity="warning",
                    message=(
                        f"The place settled for break {adjustment.break_id} asks for "
                        f"{adjustment.minutes:.0f} minutes "
                        f"and the break holds {minutes:.0f}. The break takes it at its own "
                        f"minutes; the other {adjustment.minutes - minutes:.0f} are the "
                        "rider's to approve, as a request line with its minutes."
                    ),
                    detail={
                        **where,
                        "break_minutes": minutes,
                        "asked_minutes": adjustment.minutes,
                        "extra_minutes": adjustment.minutes - minutes,
                    },
                )
            )
    if any(issue.severity == "error" for issue in issues):
        return None, issues

    adjusted = _variant(
        view,
        _ends(view, overnight_areas(view)),
        split,
        variant.strategies,
        request,
        pacing,
        candidates,
        context,
        AREA_STRETCH_H if variant.area_based else None,
        route_windows(view, context.discovered),
        by_day,
    )
    issues += _adjustments_removed(variant, adjusted, by_day, context.discovered)
    # A settle whose detour is longer than the break is recorded in the day's
    # placement, and the response is what the agent reads: slice 8's second
    # route settled Dino 705 m off the track and nothing on the wire said so.
    issues += [
        Issue(**found)
        for day in adjusted.days
        for found in ((day.schedule or {}).get("placement") or {}).get("issues") or []
        if found.get("code") == "detour_exceeds_stop_time"
        and found.get("detail", {}).get("document") is None
    ]
    return adjusted, issues


def _adjustments_removed(
    before: StageVariant,
    after: StageVariant,
    by_day: Mapping[int, Sequence[BreakAdjustment]],
    discovered: Discovered,
) -> list[Issue]:
    """The services a day's moves and settles took its breaks off (slice 8d task 8).

    Read against the selected variant's day, break by break: a moved or settled
    break that took a shop or food place before and none of that category
    after is what the adjustment took away, and ``only_service_removed`` says
    so where no stop takes it and it is the stretch's only one. A decline is
    the rider's or the agent's no to that place, not a removal. Slice 8's first
    route-2 run moved break 1 from Rabat (km 22.3), the only shop before the
    meal, to a pond shore, and nothing said so.
    """
    places = {f"{p.osm_type}/{p.osm_id}": p for p in discovered.places}
    issues: list[Issue] = []
    for number, adjustments in by_day.items():
        old = next((d for d in before.days if d.day == number), None)
        new = next((d for d in after.days if d.day == number), None)
        if old is None or new is None:
            continue
        changed = {a.break_id: a for a in adjustments if a.action in ("move", "settle")}
        now = {s.break_id: s for s in new.stops if s.break_id}
        lost = []
        for stop in old.stops:
            adjustment = changed.get(stop.break_id)
            ref = stop.placement.place_ref if stop.placement else None
            if adjustment is None or ref not in places:
                continue
            moved = now.get(stop.break_id)
            taken = moved.placement.place_ref if moved and moved.placement else None
            if taken in places and places[taken].category == places[ref].category:
                continue  # one shop for another: nothing taken away
            lost.append((places[ref], _adjustment_words(adjustment)))
        issues += only_service_removed(new.stops, discovered, new.start_km, new.end_km, lost)
    return issues


def _adjustment_words(adjustment: BreakAdjustment) -> str:
    """A move or a settle, as the finding names the change."""
    if adjustment.action == "move":
        return f"break {adjustment.break_id} was moved to km {adjustment.at_km:g}"
    return f"break {adjustment.break_id} was settled on {adjustment.osm_type}/{adjustment.osm_id}"


def _move_issue(
    adjustment: BreakAdjustment,
    number: int,
    rule_stop: Mapping[str, Any],
    spans: Mapping[int, Span],
    pacing: TripPacing,
) -> Issue | None:
    """Why a ``move`` cannot be applied, or None where it can (slice 7b, D-65).

    A move stays inside the day and within A-18's riding minutes either side of
    the break's mark: further than that changes where the day's time goes,
    which is a request change, not an adjustment (D-60).
    """
    where = {"break_id": adjustment.break_id}
    span = spans.get(number)
    mark = rule_stop.get("after_h")
    to_km = float(adjustment.at_km or 0.0)
    if span is None or not isinstance(mark, int | float):
        return Issue(
            code="move_unplaceable",
            severity="error",
            message="The break has no riding-time mark to move it from.",
            detail=where,
        )
    if not span.from_km <= to_km <= span.to_km:
        return Issue(
            code="move_outside_the_day",
            severity="error",
            message=(
                f"km {to_km:g} is outside day {number} (km {span.from_km:g}-"
                f"{span.to_km:g}); a break moves inside its day."
            ),
            detail={**where, "at_km": to_km},
        )
    legs = span.legs()
    leg_times = [pacing.speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
    reached = riding_h_at_km(to_km, legs, leg_times)
    if reached is None or abs(reached - float(mark)) > AREA_STRETCH_H + 1e-6:
        minutes = None if reached is None else round(abs(reached - float(mark)) * 60.0, 1)
        return Issue(
            code="move_beyond_stretch",
            severity="error",
            message=(
                f"km {to_km:g} is {minutes} riding minutes from the break's mark; a move "
                f"stays within {AREA_STRETCH_H * 60:.0f} (A-18). Further than that changes "
                "where the day's time goes, which is the rider's, as a request change."
            ),
            detail={**where, "at_km": to_km, "minutes": minutes},
        )
    return None


def spare_time(variant: StageVariant, limits: DailyLimits) -> list[dict[str, Any]]:
    """Each day's room before its deadline, and whether the rider is asked about it.

    The deadline is the whole day's: the rider's ``max_finish_time``, or the
    day's start plus ``max_day_duration_h``, the nearer where both are set,
    against the time the rider is free -- ``day_end_time``, which holds time off
    the bike at either end (D-39) and the buffer -- because an activity after
    the ride is still the rider's time. The room is what is left with the
    buffer included, and the buffer is also the threshold (D-68): room of at
    least one more buffer is real, which only the rider can choose to fill
    (*how much a day holds is the rider's*); less is close to the contingency,
    and the report may suggest a use for it. No constant is fitted to a route.

    Nothing is returned without a finish time or a duration limit -- a deadline nobody stated
    is not invented -- nor for a day with no room, whose verdict is the limit
    check's. A day whose climbing is unmeasured has an understated duration, so
    its room is unknown and said to be, never computed.

    Each entry lists the day's labelled windows (D-83), the one the day ends in
    first, so the agent proposes where the minutes go -- "20 min in Świdnica" --
    against the room it lists (slice 8d decision 7).
    """
    if limits.max_day_duration_h is None and limits.max_finish_time is None:
        return []
    found = []
    for day in variant.days:
        schedule = day.schedule or {}
        total, buffer = schedule.get("total_time_h"), schedule.get("buffer_h")
        if total is None or buffer is None:
            continue
        characteristics = next((c for c in variant.day_characteristics if c.day == day.day), None)
        entry: dict[str, Any] = {
            "day": day.day,
            "deadline": None,
            "day_end_time": schedule.get("day_end_time"),
            "buffer_minutes": round(buffer * 60.0),
            "room_minutes": None,
            "outcome": "unknown",
            "windows": [
                {
                    "label": ", ".join(group.settlements),
                    "from_km": group.from_km,
                    "to_km": group.to_km,
                    "categories": list(group.categories),
                }
                for group in sorted(
                    characteristics.settlements if characteristics else [],
                    key=lambda g: -g.to_km,
                )
            ],
        }
        # The hours from the day's start to its deadline: the finish time the
        # rider gave where there is one (D-74), else the start plus the
        # duration limit, and the nearer of the two where both are set.
        windows = [
            hours
            for hours in (
                limits.max_day_duration_h,
                None
                if day.start_time is None
                else finish_window_h(limits.max_finish_time, day.start_time),
            )
            if hours is not None
        ]
        if not windows:
            continue
        limit = min(windows)
        if day.start_time is not None:
            deadline, offset = add_hours(day.start_time, limit)
            entry["deadline"] = deadline.isoformat(timespec="minutes") + (
                f" (+{offset}d)" if offset else ""
            )
        if day.ascent_m is not None:
            room_h = limit - total
            if room_h <= 0:
                continue
            entry["room_minutes"] = round(room_h * 60.0)
            entry["outcome"] = "ask" if room_h >= buffer else "suggest"
        found.append(entry)
    return found


# Where a day is along the route, as a position the sun's times are read at:
# the kilometre to (lat, lon), or None where the track cannot say.
Locate = Callable[[float], "tuple[float, float] | None"]


def with_daylight(
    variant: StageVariant, request: TripRequest, locate: Locate | None
) -> StageVariant:
    """Each day with the sun's times on its date, and a warning where it ends after dusk.

    ``schedule.daylight`` holds sunrise at the day's start and sunset and the
    end of civil twilight at its end, in the request's ``time_zone`` (A-03,
    computed by :func:`clock.sun_times`). Riding that ends after civil dusk is
    ``finish_after_dusk``, a warning: whether a day has to end in daylight is
    not decided (docs/plan/engineering.md § *Daylight*), and an unstated rule
    is not a hard limit. ``finish_time`` is read, the riding day's end with its
    buffer, so the warning is the cautious reading; a walk after the ride is
    off the bike and not counted.

    Unknown, never guessed, where a figure it rests on is missing: no
    ``time_zone``, no date, no track position, or a sun that does not set.
    """
    if request.time_zone is None:
        reason = "the request names no time_zone, so the route's clock is unknown (A-03)"
    elif locate is None:
        reason = "the track could not be read, so the days have no position"
    else:
        reason = None
    days = []
    for day in variant.days:
        schedule = dict(day.schedule or {})
        reading, issues = _day_daylight(day, request, locate, reason)
        schedule["daylight"] = reading
        schedule["violations"] = [
            *(schedule.get("violations") or []),
            *(issue.to_dict() for issue in issues),
        ]
        days.append(day.model_copy(update={"schedule": schedule}))
    return variant.model_copy(update={"days": days})


def _day_daylight(
    day: DayPlan, request: TripRequest, locate: Locate | None, reason: str | None
) -> tuple[dict[str, Any], list[Issue]]:
    on = (
        request.start_date + dt.timedelta(days=day.day - 1)
        if request.start_date is not None
        else None
    )
    if reason is None and on is None:
        reason = "the request names no start_date, so the day has no date"
    start = end = None
    if reason is None and locate is not None:
        start, end = locate(day.start_km), locate(day.end_km)
        if start is None or end is None:
            reason = "the day's ends have no position on the track"
    if reason is not None or on is None or start is None or end is None:
        return {"known": False, "reason": reason}, []
    local = zone(str(request.time_zone))
    morning, evening = sun_times(*start, on, local), sun_times(*end, on, local)

    def clock(value: dt.time | None) -> str | None:
        return None if value is None else value.isoformat(timespec="minutes")

    reading = {
        "known": True,
        "date": on.isoformat(),
        "time_zone": request.time_zone,
        "sunrise": clock(morning.sunrise),
        "sunset": clock(evening.sunset),
        "civil_dusk": clock(evening.civil_dusk),
        "method": SUN_TIMES_METHOD,
    }
    finish = (day.schedule or {}).get("finish_time")
    offset = (day.schedule or {}).get("finish_date_offset_days") or 0
    dusk = evening.civil_dusk
    if not isinstance(finish, str) or dusk is None:
        return reading, []
    if offset == 0 and dt.time.fromisoformat(finish) <= dusk:
        return reading, []
    return reading, [
        Issue(
            code="finish_after_dusk",
            severity="warning",
            message=(
                f"Day {day.day}'s riding ends at {finish}, buffer included, after civil dusk "
                f"at {clock(dusk)} (sunset {clock(evening.sunset)}) at km {day.end_km:.1f} on "
                f"{on.isoformat()}. The last stretch is ridden in the dark unless the buffer "
                "goes unused: lights, or an earlier start."
            ),
            detail={
                "day": day.day,
                "finish_time": finish,
                "civil_dusk": clock(dusk),
                "sunset": clock(evening.sunset),
            },
        )
    ]


def summary_issues(
    variants: Sequence[StageVariant],
    request: TripRequest,
    counts: Sequence[int],
    candidates: Sequence[StopCandidate] = (),
) -> list[Issue]:
    """What the call as a whole answers: can this request be staged within its limits?

    One verdict for the set rather than one per variant, so the status says
    whether a compliant variant exists: none where every variant meets the hard
    limits, a warning where some break one, an error where none meets them --
    naming the closest miss, so the rider is asked about the figure that
    matters. Each variant's own violations stay in its days.
    """
    issues: list[Issue] = []
    if not variants:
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
        breaking = [v for v in variants if v.meets_hard_limits is False]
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
                            f"day {miss['day']} at {miss['actual']:g} against {miss['limit']:g}"
                            if miss
                            else ""
                        )
                        + ". Every variant is returned as the evidence: ask the rider whether "
                        "the limit or the day count is the one to change."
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
    if not _bounded(request.limits) and request.days is None:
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


def _closest_miss(variants: Sequence[StageVariant]) -> dict | None:
    """The smallest relative excess over a hard limit among the variants given."""
    best: dict | None = None
    for variant in variants:
        for day in variant.days:
            for violation in (day.schedule or {}).get("violations", []):
                detail = violation.get("detail") or {}
                limit, actual = detail.get("limit"), detail.get("actual")
                field = _LIMIT_FIELDS.get(violation.get("code", ""))
                if field is None or not limit or actual is None:
                    continue
                excess = (actual - limit) / limit
                if best is None or excess < best["excess"]:
                    best = {
                        "variant": variant.variant_id,
                        "day": day.day,
                        "limit_name": field,
                        "limit": limit,
                        "actual": round(actual, 3),
                        "excess": round(excess, 4),
                    }
    return best
