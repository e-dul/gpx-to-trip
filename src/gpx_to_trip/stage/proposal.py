"""§4: stage variants proposed from the route view (D-57).

Each day count's starting split, assessed (``propose_variants``): the nights
``day.split.starting_split`` picks, each day read by ``DaySchedules.fit`` -- the
schedule's own day arithmetic, from the day's own start, holding the rider's
stops. A day count with too few nights has no variant, which the summary
reports. ``offered`` is the day counts to propose and those ruled out.
``build_variant`` is one variant from a split -- each day built by
``build_day`` from that day's inputs alone, then the figures across them --
and is what §6's adjustment builds again from the selected variant's own
split (``stage.adjust``); ``fit-stops`` builds its one day.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import cached_property
from typing import Any

from gpx_to_trip.constants.pacing import AREA_STRETCH_H
from gpx_to_trip.day.split import (
    day_ends,
    day_targets,
    limit_miss,
    offered_counts,
    starting_split,
)
from gpx_to_trip.day.stops import (
    assess_day,
    evaluate,
    name_breaks,
    place_stops,
    schedule_record,
    stretch_violations,
    unresolved_note,
)
from gpx_to_trip.models.plan import DayPlan, OvernightArea
from gpx_to_trip.models.request import DailyLimits, TripDay, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment, DayCharacteristics, StageArea, StageVariant
from gpx_to_trip.models.stop_candidates import AreaResolution, PositionResolution, StopCandidate
from gpx_to_trip.models.stops import PlannedStop, StopSpan, StretchBackups
from gpx_to_trip.route_table import overnight_areas
from gpx_to_trip.settlements import group_windows
from gpx_to_trip.stage.readings import route_windows
from gpx_to_trip.types.pacing import DaySchedule, TripPacing
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import DayFit, Span, Split, ViewBin
from gpx_to_trip.types.stops import StopContext


def _characteristics(
    day: int,
    span: Span,
    mean_ascent: float,
    area: StageArea | None,
    previous_area: StageArea | None,
    limits: DailyLimits,
    windows: Sequence[StopSpan] = (),
) -> DayCharacteristics:
    steepest = max(span.bins, key=lambda b: b.ascent_m)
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
        ascent_vs_mean_m=round(ascent - mean_ascent, 1),
        steepest_from_km=steepest.from_km,
        steepest_to_km=steepest.to_km,
        overnight=area,
        previous_area_to_km=previous_area.to_km if previous_area else None,
        settlements=group_windows(day_windows),
    )


def _area_sources(area: StageArea, source_ids: Mapping[str, Sequence[str]]) -> list[str]:
    """The discovery records an area's facts rest on (R-05).

    Its places to stay, the settlement that names it, and each category it
    counts a place of.
    """
    categories = [
        "overnight",
        *(["settlement"] if area.name else []),
        *(category for category, count in area.mapped.items() if count),
    ]
    return sorted({i for category in categories for i in source_ids.get(category, ())})


def build_variant(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    split: tuple[int, ...],
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    context: StopContext | None = None,
    area_h: float | None = None,
    windows: Sequence[StopSpan] = (),
    adjust: Mapping[int, Sequence[BreakAdjustment]] | None = None,
) -> StageVariant:
    """The variant of ``split``: its days, each built by ``build_day``, and the figures across them."""
    days: list[DayPlan] = []
    characteristics: list[DayCharacteristics] = []
    errors = breaches = 0
    for number in range(1, len(split) + 2):
        day, read, violations = build_day(
            view,
            ends,
            split,
            number,
            request,
            pacing,
            candidates,
            context,
            area_h,
            windows,
            (adjust or {}).get(number, ()),
        )
        days.append(day)
        characteristics.append(read)
        errors += sum(1 for v in violations if v.severity == "error")
        breaches += sum(1 for v in violations if v.code.startswith("preferred_"))
    riding_days = [(day.schedule or {})["riding_day_h"] for day in days]
    detour_total = sum(((day.schedule or {})["detour_m"] for day in days), 0.0)
    deltas = [
        abs(c.preferred_delta_km) for c in characteristics if c.preferred_delta_km is not None
    ]
    return StageVariant(
        variant_id=f"{len(days)}d" + ("-area-based" if area_h is not None else ""),
        day_count=len(days),
        area_based=area_h is not None,
        days=days,
        day_characteristics=characteristics,
        meets_hard_limits=not errors,
        longest_day_km=max(d.distance_km for d in days),
        longest_riding_day_h=round(max(riding_days), 3),
        max_preferred_delta_km=round(max(deltas), 3) if deltas else None,
        preference_breaches=breaches,
        detour_m=round(detour_total, 1),
    )


def build_day(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    split: tuple[int, ...],
    number: int,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    context: StopContext | None = None,
    area_h: float | None = None,
    windows: Sequence[StopSpan] = (),
    adjust: Sequence[BreakAdjustment] = (),
) -> tuple[DayPlan, DayCharacteristics, list[Issue]]:
    """Day ``number`` of ``split``'s variant: the day, its characteristics and its violations.

    Built from that day's inputs alone -- its span, the night areas at its
    ends, the request's terms for it, the candidates, the stop context and
    its own adjustments -- so a day built here is the variant's day, and a
    change to one day (``fit-stops``' draft) rebuilds that day only.
    """
    area_at = dict(ends)
    bounds = [-1, *split, len(view) - 1]
    span = Span(tuple(view[bounds[number - 1] + 1 : bounds[number] + 1]))
    mean_ascent = Span(tuple(view)).ascent_m / (len(bounds) - 1)
    last = number == len(bounds) - 1
    area = None if last else area_at.get(bounds[number])
    start_area = area_at.get(bounds[number - 1])
    unresolved = unresolved_note(candidates)
    # A stop's label is the place's, read from the pass where it is at hand.
    places = context.discovered.by_reference() if context is not None else None
    previous = None
    preferred = request.for_day(number).limits.preferred_distance_km
    if area is not None and preferred and span.distance_km > preferred:
        target = span.from_km + preferred
        before = [a for _, a in ends if span.from_km < a.to_km <= target]
        previous = max(before, key=lambda a: a.to_km) if before else None
    schedule, violations = assess_day(
        span,
        area,
        request,
        pacing,
        candidates,
        last,
        number,
        places=places,
        start_area=start_area,
    )
    name_breaks(schedule["stops"], number)
    stops: list[PlannedStop] = []
    backups: list[StretchBackups] | None = None
    if context is not None:
        stops, placement, backups = place_stops(
            span,
            schedule,
            number,
            request,
            pacing,
            candidates,
            last,
            context,
            area_h,
            adjust,
            area,
            start_area,
        )
        # The ride out to the stops' places and back is known once they
        # have places, and it is riding: the day is timed again with it,
        # its stops and their placement kept (D-86).
        detours = sum(stop.detour_min or 0.0 for stop in stops)
        if detours > 0:
            rule_stops = schedule["stops"]
            schedule, violations = assess_day(
                span,
                area,
                request,
                pacing,
                candidates,
                last,
                number,
                detours,
                places,
                start_area,
            )
            schedule["stops"] = rule_stops
        schedule["placement"] = placement
    # The additions are the day's working: each is one of its stops, with the
    # same minutes, so the stored day holds them once, as stops (D-38).
    schedule.pop("stop_additions", None)
    day = DayPlan(
        day=number,
        date=request.date_of(number),
        start_time=request.for_day(number).start_time,
        start_km=round(span.from_km, 3),
        end_km=round(span.to_km, 3),
        distance_km=round(span.distance_km, 3),
        ascent_m=span.ascent_m,
        stops=stops,
        backups=backups,
        local_facts=(schedule.get("placement") or {}).pop("local_facts", []),
        schedule=schedule,
        provisional=bool(unresolved),
        uncertainties=unresolved,
        overnight=(
            OvernightArea(
                area=area.label,
                at_km=round(span.to_km, 3),
                offset_m=area.night_offset_m,
                candidates=area.candidates,
                source_ids=(_area_sources(area, context.discovered.source_ids) if context else []),
                rationale=(
                    f"{area.candidates} overnight candidate(s) mapped at "
                    f"km {area.from_km:g}-{area.to_km:g}"
                    + (", an isolated area" if area.isolated else "")
                ),
            )
            if area
            else None
        ),
    )
    read = _characteristics(
        number, span, mean_ascent, area, previous, request.for_day(number).limits, windows
    )
    return day, read, violations


Key = tuple[int, int, int, bool]
# A fit's key: a day's key with its terms in place of its number (``fit``).
FitKey = tuple[int, int, bool, str]


class DaySchedules:
    """One proposal's nights, each day between two of them assessed once.

    Built once a ``propose-stages`` call, and read by every part of it: the
    day counts offered, the outline, the splits the rider weighs, the
    variants. Its nights are ``pinned_nights``': the overnight areas', the
    rider's pins among them (``fixed``, night number to bin).

    A day's figures hang on its two nights and its terms only, the detours it
    borders included (D-103), so each is evaluated once. The split's search
    reads ``fit``, which holds a day's distance and how far it misses a hard
    limit, keyed by its terms (``TripRequest.for_day`` without the number), so
    two day numbers under the same terms share it. A day whose terms set no
    hard time limit can miss only its distance and ascent limits, so its fit
    reads its stretch alone (``stretch_violations``) and builds no schedule;
    one with a time limit reads the day's schedule. A day's record
    (``schedule_record``) is built only for the days the outline shows, keyed
    by its number. Its stops are not placed: the detours of places a stop
    rides out to are added when the chosen split is built
    (``build_variant``). A key is ``(before, end, day, last)``: the bin before
    the day, its last bin, its number, and whether it is the trip's last.
    """

    def __init__(
        self,
        view: Sequence[ViewBin],
        request: TripRequest,
        pacing: TripPacing,
        candidates: Sequence[StopCandidate] = (),
        context: StopContext | None = None,
        pins: Sequence[StopCandidate] = (),
    ) -> None:
        self.view = view
        self.request = request
        self.pacing = pacing
        self.candidates = candidates
        self.context = context
        self.ends, self.fixed = pinned_nights(view, context, pins)
        self.total_km = view[-1].to_km - view[0].from_km
        self.last_index = len(view) - 1
        self._area_at = dict(self.ends)
        self._places = context.discovered.by_reference() if context is not None else None
        self._terms: dict[int, tuple[TripDay, str]] = {}
        self._evaluated: dict[Key, tuple[DaySchedule, float, list[Issue]]] = {}
        self._records: dict[Key, dict[str, Any]] = {}
        self._fits: dict[FitKey, DayFit] = {}

    @cached_property
    def windows(self) -> list[StopSpan]:
        """The route's density windows (``route_windows``), read by the variants and the proposal."""
        return route_windows(self.view, self.context.discovered) if self.context is not None else []

    def fit(self, before: int, end: int, day: int, last: bool) -> DayFit:
        """The day as the split reads it: its track distance and how far it misses a hard limit."""
        terms, held = self._day_terms(day)
        key = (before, end, last, held)
        if key not in self._fits:
            limits = terms.limits
            violations = (
                self.violations(before, end, day, last)
                if limits.max_day_duration_h is not None or limits.max_finish_time is not None
                else stretch_violations(
                    Span(tuple(self.view[before + 1 : end + 1])),
                    None if last else self._area_at.get(end),
                    limits,
                    self._area_at.get(before),
                )
            )
            misses = [
                miss
                for violation in violations
                if violation.severity == "error"
                and (miss := limit_miss(violation.to_dict())) is not None
            ]
            worst = max(misses, key=lambda m: m["excess"], default=None)
            self._fits[key] = DayFit(
                distance_km=self.view[end].to_km - self.view[before + 1].from_km,
                excess=max(worst["excess"], 0.0) if worst else 0.0,
                miss=worst,
            )
        return self._fits[key]

    def violations(self, before: int, end: int, day: int, last: bool) -> list[Issue]:
        return self._evaluate((before, end, day, last))[2]

    def record(self, before: int, end: int, day: int, last: bool) -> dict[str, Any]:
        key = (before, end, day, last)
        if key not in self._records:
            self._records[key] = schedule_record(*self._evaluate(key))
        return self._records[key]

    def _day_terms(self, day: int) -> tuple[TripDay, str]:
        """Day ``day``'s terms, and as a key without its number: all ``evaluate`` reads of the day."""
        if day not in self._terms:
            terms = self.request.for_day(day)
            self._terms[day] = (terms, terms.model_dump_json(exclude={"day"}))
        return self._terms[day]

    def _evaluate(self, key: Key) -> tuple[DaySchedule, float, list[Issue]]:
        if key not in self._evaluated:
            before, end, day, last = key
            self._evaluated[key] = evaluate(
                Span(tuple(self.view[before + 1 : end + 1])),
                None if last else self._area_at.get(end),
                self.request,
                self.pacing,
                self.candidates,
                last,
                day,
                places=self._places,
                start_area=self._area_at.get(before),
            )
        return self._evaluated[key]


def nights(view: Sequence[ViewBin], context: StopContext | None) -> list[tuple[int, StageArea]]:
    """The nights a day may end at: each overnight area's night bin, with the area."""
    return day_ends(
        view, overnight_areas(view, context.discovered.places if context is not None else ())
    )


def pinned_nights(
    view: Sequence[ViewBin],
    context: StopContext | None,
    pins: Sequence[StopCandidate] = (),
) -> tuple[list[tuple[int, StageArea]], dict[int, int]]:
    """The nights a day may end at, the pins' among them, and each pinned night's bin (D-103).

    A pin resolved to an area is its night bin; one resolved to a position --
    a town with nothing to stay mapped -- is the bin ending at or after it,
    a night of its own with no candidates and the town's offset. A pin at the
    route's last bin, or unresolved, holds nothing: its line says why.
    """
    ends = nights(view, context)
    if not pins:
        return ends, {}
    by_index = dict(ends)
    fixed: dict[int, int] = {}
    for pin in pins:
        outcome = pin.outcome
        if not isinstance(outcome, AreaResolution | PositionResolution):
            continue
        at_km = outcome.area.night_km if isinstance(outcome, AreaResolution) else outcome.at_km
        index = next((i for i, b in enumerate(view) if b.to_km >= at_km - _KM_EPS), None)
        if index is None or index == len(view) - 1:
            continue
        if index not in by_index:
            by_index[index] = (
                outcome.area
                if isinstance(outcome, AreaResolution)
                else _position_area(view[index], outcome, context)
            )
        fixed[pin.reading.day] = index  # type: ignore[union-attr]
    return sorted(by_index.items()), fixed


# A pin's kilometre against a bin's end: the table's own rounding.
_KM_EPS = 1e-6


def _position_area(
    bin_: ViewBin, outcome: PositionResolution, context: StopContext | None
) -> StageArea:
    """A pinned night at a position: its bin, its town's name and offset, nothing to stay mapped.

    The offset is the town node's from the pass, so the night's detour is
    counted as an area's is (D-49); with no town named, it is not known.
    """
    town = None
    if outcome.settlement is not None and context is not None:
        town = next(
            (
                p
                for p in context.discovered.places
                if p.category == "settlement"
                and (p.name or "").casefold() == outcome.settlement.casefold()
            ),
            None,
        )
    return StageArea(
        area_id=f"position-km{bin_.to_km:g}",
        name=outcome.settlement,
        named_by="inside" if outcome.settlement else None,
        from_km=bin_.from_km,
        to_km=bin_.to_km,
        night_km=bin_.to_km,
        candidates=0,
        isolated=True,
        night_offset_m=round(town.offset_m, 1) if town is not None else None,
    )


def offered(schedules: DaySchedules) -> tuple[list[int], list[Split]]:
    """The day counts to propose and, below them, each count no split meets the limits with."""
    return offered_counts(
        schedules.request,
        schedules.total_km,
        schedules.ends,
        schedules.last_index,
        schedules.fit,
        schedules.fixed,
    )


def fully_pinned(count: int, fixed: Mapping[int, int]) -> bool:
    """Whether every night of ``count`` days is the rider's: one day has none (D-103)."""
    return all(night in fixed for night in range(1, count))


def propose_variants(schedules: DaySchedules, counts: Sequence[int]) -> list[StageVariant]:
    """Each day count's split the rider has pinned every night of, assessed (D-103).

    Over more than one day a split is assessed in full only once the rider
    has pinned each of its nights; until then the outline is what they pin
    from (``stage.outline``), and a count with a night unpinned has no
    variant. One day has no night. A day count with too few nights has no
    variant either, which the summary reports. Variants that meet every hard limit come first, then those that
    break one; within each, by day count. The order past that is the agent's.

    With the schedules' ``context`` each day's stops are placed (D-58): a place
    where one is in reach, a position with its search where none is, the
    rider's resolved stops as decided ones. And one more variant is added --
    the first one's split, area-based: each break a stretch of
    ``AREA_STRETCH_H`` either side of its mark with its options (A-18). It
    follows the variant it copies, whose verdict it shares.
    """
    view, request, pacing = schedules.view, schedules.request, schedules.pacing
    candidates, context, ends = schedules.candidates, schedules.context, schedules.ends
    windows = schedules.windows
    variants: list[StageVariant] = []
    splits: dict[str, tuple[int, ...]] = {}
    for days in counts:
        if not fully_pinned(days, schedules.fixed):
            continue
        split = starting_split(
            ends,
            schedules.last_index,
            days,
            schedules.fit,
            day_targets(request, schedules.total_km, days),
            schedules.fixed,
        )
        if split is None:
            continue
        variant = build_variant(
            view, ends, split.ends, request, pacing, candidates, context, None, windows
        )
        variants.append(variant)
        splits[variant.variant_id] = split.ends

    def order(v: StageVariant) -> tuple:
        return (not v.meets_hard_limits, v.day_count, v.area_based)

    variants.sort(key=order)
    if context is not None and variants:
        first = variants[0]
        variants.append(
            build_variant(
                view,
                ends,
                splits[first.variant_id],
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
