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
from collections.abc import Sequence
from dataclasses import dataclass
from math import ceil

from .models import (
    DailyLimits,
    DayCharacteristics,
    DayPlan,
    OvernightArea,
    PlaceResolution,
    PositionResolution,
    StageArea,
    StageStrategy,
    StageVariant,
    StopCandidate,
    TripRequest,
    UnresolvedResolution,
)
from .pacing import TripPacing
from .result import Issue
from .route_table import ViewBin
from .schedule import Leg, StopAddition, day_load, derive_stop_plan
from .stops import OFFSET_COST_WEIGHT

__all__ = [
    "MAX_DAY_COUNTS",
    "STRATEGIES",
    "Span",
    "day_counts",
    "minimum_days",
    "overnight_areas",
    "propose_variants",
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
    view: Sequence[ViewBin], limits: DailyLimits, pacing: TripPacing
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


def _fits(span: Span, limits: DailyLimits, pacing: TripPacing) -> bool:
    if limits.max_distance_km is not None and span.distance_km > limits.max_distance_km:
        return False
    ascent = span.ascent_m
    if limits.max_ascent_m is not None and ascent is not None and ascent > limits.max_ascent_m:
        return False
    if limits.max_day_duration_h is not None:
        plan = derive_stop_plan(span.legs(), pacing)
        load = day_load(span.distance_km, ascent, pacing=pacing, stop_plan=plan)
        if load.riding_day_h > limits.max_day_duration_h:
            return False
    return True


def _split(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    days: int,
    strategy: StageStrategy,
    limits: DailyLimits,
    pacing: TripPacing,
) -> tuple[int, ...] | None:
    """The bin indexes each day but the last ends after, or None where no split exists."""
    if days == 1:
        return ()
    if strategy == "short-first":
        mirrored = _mirror(view)
        mirrored_ends = [(len(view) - 2 - index, area) for index, area in ends]
        split = _split(mirrored, mirrored_ends, days, "long-first", limits, pacing)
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
                if index > after and _fits(Span(tuple(view[after + 1 : index + 1])), limits, pacing)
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


def _characteristics(
    day: int,
    span: Span,
    mean_ascent: float | None,
    area: StageArea | None,
    previous_area: StageArea | None,
    limits: DailyLimits,
) -> DayCharacteristics:
    measured = [b for b in span.bins if b.ascent_m is not None]
    steepest = max(measured, key=lambda b: b.ascent_m or 0.0) if measured else None
    delta = (
        round(span.distance_km - limits.preferred_distance_km, 3)
        if limits.preferred_distance_km
        else None
    )
    ascent = span.ascent_m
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
    )


def _candidate_km(candidate: StopCandidate) -> float | None:
    outcome = candidate.outcome
    if isinstance(outcome, (PlaceResolution, PositionResolution)):
        return outcome.at_km
    return None


def _additions(span: Span, candidates: Sequence[StopCandidate], last: bool) -> list[StopAddition]:
    """The rider's resolved stops inside the day, with the minutes they gave.

    A stop the rider named without a length is counted at zero -- slice 8a's
    floor: nobody gave a figure, so none is invented -- and says so.
    """
    additions = []
    for candidate in candidates:
        at_km = _candidate_km(candidate)
        if at_km is None or at_km < span.from_km or (at_km >= span.to_km and not last):
            continue
        minutes = candidate.reading.minutes
        additions.append(
            StopAddition(
                name=candidate.reading.name or candidate.reading.line,
                minutes=minutes or 0.0,
                placed_by=(
                    f"the rider's line, resolved as {candidate.candidate_id}"
                    + ("" if minutes is not None else "; no length was given, so it counts as 0")
                ),
                at_km=at_km,
            )
        )
    return additions


def _assess(
    span: Span,
    area: StageArea | None,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    last: bool,
) -> tuple[dict, list[Issue], bool]:
    """One day's load, its schedule as recorded and its violations, through ``day_load``.

    The overnight's detour is folded into the day it belongs to as a costed
    distance (D-49). A day whose climbing is unmeasured under a model that reads
    it has an unknown riding time, so a duration limit over it is unverifiable,
    never passed (D-04).
    """
    detour_m = (
        OFFSET_COST_WEIGHT * area.nearest_offset_m
        if area is not None and area.nearest_offset_m is not None
        else 0.0
    )
    plan = derive_stop_plan(span.legs(), pacing)
    load = day_load(
        span.distance_km + detour_m / 1000.0,
        span.ascent_m,
        pacing=pacing,
        limits=request.limits,
        stop_plan=plan,
        stop_additions=_additions(span, candidates, last),
        ride_from_km=span.from_km,
        ride_to_km=span.to_km,
    )
    violations = list(load.violations)
    time_known = not (span.ascent_m is None and pacing.speed.reads_ascent)
    passed_duration = not any(v.code == "max_duration_exceeded" for v in violations)
    if span.ascent_m is None and request.limits.max_day_duration_h is not None and passed_duration:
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
        **load.to_dict(),
        "detour_m": round(detour_m, 1),
        "riding_time_known": time_known,
        "stops": list(plan.stops),
        "assumptions": {"pacing": pacing.assumptions(), "stops": plan.assumptions},
        "violations": [v.to_dict() for v in violations],
    }
    return schedule, violations, time_known


def _variant(
    view: Sequence[ViewBin],
    ends: Sequence[tuple[int, StageArea]],
    split: tuple[int, ...],
    strategies: list[StageStrategy],
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
) -> StageVariant:
    area_at = dict(ends)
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
        schedule, violations, time_known = _assess(span, area, request, pacing, candidates, last)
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
                schedule=schedule,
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
            _characteristics(number, span, mean_ascent, area, previous, request.limits)
        )
    deltas = [
        abs(c.preferred_delta_km) for c in characteristics if c.preferred_delta_km is not None
    ]
    return StageVariant(
        variant_id=f"{len(spans)}d-{strategies[0]}",
        day_count=len(spans),
        strategies=strategies,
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
) -> list[StageVariant]:
    """Every distinct split the strategies produce for each day count, assessed.

    Two strategies that produce the same split are one variant carrying both
    tags. A day count no strategy can split -- too few overnight areas -- has
    no variant, which the summary reports. Variants that meet every hard limit
    come first, then those that could not be checked, then those that break
    one; within each, by day count and strategy. The order between them past
    that is the agent's.
    """
    areas = overnight_areas(view)
    ends = _ends(view, areas)
    variants: list[StageVariant] = []
    for days in counts:
        found: dict[tuple[int, ...], list[StageStrategy]] = {}
        for strategy in STRATEGIES:
            split = _split(view, ends, days, strategy, request.limits, pacing)
            if split is not None:
                found.setdefault(split, []).append(strategy)
        for split, strategies in found.items():
            variants.append(_variant(view, ends, split, strategies, request, pacing, candidates))
    return sorted(
        variants,
        key=lambda v: (
            _VERDICT_ORDER[v.meets_hard_limits],
            v.day_count,
            STRATEGIES.index(v.strategies[0]),
        ),
    )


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
