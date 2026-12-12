"""§4: stage variants proposed from the route view (D-57).

Every distinct split the strategies produce for each day count, assessed
(``propose_variants``). Two strategies that produce the same split are one
variant carrying both tags; a day count no strategy can split has no variant,
which the summary reports. ``build_variant`` is one variant from a split -- each
day's figures, stops and characteristics -- and is what §6's adjustment builds
again from the selected variant's own split (``stage_adjust``).
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence

from gpx_to_trip.constants.pacing import AREA_STRETCH_H
from gpx_to_trip.constants.route import STRATEGIES, StageStrategy
from gpx_to_trip.day_split import day_ends, split_days
from gpx_to_trip.day_stops import assess_day, name_breaks, place_stops, unresolved_note
from gpx_to_trip.models.plan import DayPlan, OvernightArea
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment, DayCharacteristics, StageArea, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.models.stops import PlannedStop, StopSpan, StretchBackups
from gpx_to_trip.pacing import TripPacing
from gpx_to_trip.route_table import overnight_areas
from gpx_to_trip.settlements import group_windows
from gpx_to_trip.stage_readings import route_windows
from gpx_to_trip.types.route import Span, ViewBin
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.clock import finish_window_h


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


def build_variant(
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
    unresolved = unresolved_note(candidates)
    bounds = [-1, *split, len(view) - 1]
    spans = [Span(tuple(view[a + 1 : b + 1])) for a, b in itertools.pairwise(bounds)]
    whole = Span(tuple(view))
    mean_ascent = whole.ascent_m / len(spans)
    preferred = request.limits.preferred_distance_km

    days: list[DayPlan] = []
    characteristics: list[DayCharacteristics] = []
    errors = breaches = 0
    riding_days: list[float] = []
    detour_total = 0.0
    # A stop's label is the place's, read from the pass where it is at hand.
    places = context.discovered.by_reference() if context is not None else None
    for number, (span, end_index) in enumerate(zip(spans, bounds[1:], strict=False), start=1):
        last = number == len(spans)
        area = None if last else area_at.get(end_index)
        previous = None
        if area is not None and preferred and span.distance_km > preferred:
            target = span.from_km + preferred
            before = [a for _, a in ends if span.from_km < a.to_km <= target]
            previous = max(before, key=lambda a: a.to_km) if before else None
        schedule, violations = assess_day(
            span, area, request, pacing, candidates, last, number, places=places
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
                (adjust or {}).get(number, ()),
            )
            # The ride out to the stops' places and back is known once they
            # have places, and it is riding: the day is timed again with it,
            # its stops and their placement kept (D-86).
            detours = sum(stop.detour_min or 0.0 for stop in stops)
            if detours > 0:
                rule_stops = schedule["stops"]
                schedule, violations = assess_day(
                    span, area, request, pacing, candidates, last, number, detours, places
                )
                schedule["stops"] = rule_stops
            schedule["placement"] = placement
        errors += sum(1 for v in violations if v.severity == "error")
        breaches += sum(1 for v in violations if v.code.startswith("preferred_"))
        riding_days.append(schedule["riding_day_h"])
        detour_total += schedule["detour_m"]
        days.append(
            DayPlan(
                day=number,
                date=request.date_of(number),
                start_time=request.start_time_for(number),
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
        meets_hard_limits=not errors,
        longest_day_km=max(d.distance_km for d in days),
        longest_riding_day_h=round(max(riding_days), 3),
        max_preferred_delta_km=round(max(deltas), 3) if deltas else None,
        preference_breaches=breaches,
        detour_m=round(detour_total, 1),
    )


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
    come first, then those that break one; within each, by day count and
    strategy. The order between them past
    that is the agent's.

    With a ``context`` each day's stops are placed (D-58): a place
    where one is in reach, a position with its search where none is, the
    rider's resolved stops as decided ones. And one more variant is added --
    the first one's split, area-based: each break a stretch of
    ``AREA_STRETCH_H`` either side of its mark with its options (A-18). It
    follows the variant it copies, whose verdict it shares.
    """
    areas = overnight_areas(view, context.discovered.places if context is not None else ())
    ends = day_ends(view, areas)
    variants: list[StageVariant] = []
    splits: dict[str, tuple[int, ...]] = {}
    windows = route_windows(view, context.discovered) if context is not None else []
    for days in counts:
        found: dict[tuple[int, ...], list[StageStrategy]] = {}
        # The split reads day 1's start for every day; each day's own start is
        # what its schedule checks the finish against.
        window = finish_window_h(request.limits.max_finish_time, request.start_time_for(1))
        for strategy in STRATEGIES:
            split = split_days(view, ends, days, strategy, request.limits, pacing, window)
            if split is not None:
                found.setdefault(split, []).append(strategy)
        for split, strategies in found.items():
            variant = build_variant(
                view, ends, split, strategies, request, pacing, candidates, context, None, windows
            )
            variants.append(variant)
            splits[variant.variant_id] = split

    def order(v: StageVariant) -> tuple:
        return (
            not v.meets_hard_limits,
            v.day_count,
            STRATEGIES.index(v.strategies[0]),
            v.area_based,
        )

    variants.sort(key=order)
    if context is not None and variants:
        first = variants[0]
        variants.append(
            build_variant(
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
