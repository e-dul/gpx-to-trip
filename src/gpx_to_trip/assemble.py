"""A plan's day from a stage variant's day: the agent's judgement laid over it.

The figures and the stops are the variant's, computed by ``stage.proposal`` and placed
by ``stops.placement`` (D-57, D-58), and nothing here recalculates them. What a day gains
on its way into the plan is what no tool decides -- the overnight area named
for the rider, the boundary's reason, assumptions and uncertainties -- and
which of a stop's working fields stay behind (D-59, D-61).

A variant's day is one computation, so there is nothing left to reconcile.

``SCHEDULE_ONLY_STOP_FIELDS`` names what a schedule's stop carries that a
``PlannedStop`` does not -- the rule's own working and the OSM join -- and the
response lists what was left out of which stop: a dropped field is the one
thing an assembly must not do quietly.

What saving a plan decides is here too, over values the command line read:
``judged_days`` lays one judgement over each of a variant's days;
``cite_research`` has each stop cite the run's research about its place;
``fill_sources`` adds the sources the plan owes and its register lacks
(D-28); ``settles_not_carried`` names an earlier selection's settle the plan
does not carry (D-89); ``saved_plan_issues`` reports a reassigned version and
a plan with no day. ``plan_boundaries``, ``parse_boundaries`` and
``check_boundaries`` are the cuts ``export-days`` splits the track at, the
plan's own by default.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from gpx_to_trip.models.base import place_ref
from gpx_to_trip.models.plan import DayJudgement, DayPlan, OvernightArea, Plan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import BreakAdjustment, StageAdjustment, StageVariant
from gpx_to_trip.stops.names import line_texts, planned_stop_name
from gpx_to_trip.types.result import Issue, Refusal


def judge_variant_day(day: DayPlan, judgement: DayJudgement | None) -> DayPlan:
    """A stage variant's day with the agent's judgement laid over it (D-59).

    The figures and the stops are the variant's and are not touched. What the
    judgement adds is what no tool decides: the date where it differs, the
    overnight area named for the rider, the boundary's reason, assumptions, and
    uncertainties. The area's own figures stay the variant's. Uncertainties
    are joined rather than replaced, and a provisional day stays provisional:
    the variant marked it for an unresolved line the judgement cannot settle
    (D-15).
    """
    if judgement is None:
        return day
    # Validated again rather than copied: the joined lists keep the model's bounds.
    return DayPlan.model_validate(
        {
            **day.model_dump(),
            "date": judgement.date or day.date,
            "overnight": _judged_area(day.overnight, judgement.overnight),
            "boundary_reason": judgement.boundary_reason or day.boundary_reason,
            "assumptions": [*day.assumptions, *judgement.assumptions],
            "uncertainties": [
                *day.uncertainties,
                *(u for u in judgement.uncertainties if u not in day.uncertainties),
            ],
            "provisional": day.provisional or judgement.provisional,
        }
    )


def _judged_area(area: OvernightArea | None, judged: OvernightArea | None) -> OvernightArea | None:
    """The variant's area with the judgement's name, rationale and uncertainties (D-59).

    Its kilometre and offset are code's, and each side's sources are kept: a
    judgement that replaced the area whole had to retype them, and one that
    left the offset out made the day's detour unknown. A night the variant
    holds no area for takes the judgement's as it is.
    """
    if area is None or judged is None:
        return judged or area
    return area.model_copy(
        update={
            "area": judged.area,
            "rationale": judged.rationale or area.rationale,
            "source_ids": sorted({*area.source_ids, *judged.source_ids}),
            "uncertainties": [
                *area.uncertainties,
                *(u for u in judged.uncertainties if u not in area.uncertainties),
            ],
        }
    )


def judged_days(variant: StageVariant, judgements: Sequence[DayJudgement]) -> list[DayPlan]:
    """A variant's days with one judgement laid over each, in riding order, or none."""
    if judgements and len(judgements) != len(variant.days):
        raise Refusal(
            "judgement_count_mismatch",
            f"{len(judgements)} judgement(s) were given for {variant.variant_id}'s "
            f"{len(variant.days)} day(s). Give one per day, in riding order, or none.",
        )
    laid: Sequence[DayJudgement | None] = judgements or [None] * len(variant.days)
    return [judge_variant_day(day, j) for day, j in zip(variant.days, laid, strict=True)]


def cite_research(
    variant: StageVariant, researched: Mapping[str, Sequence[str]]
) -> tuple[StageVariant, list[str]]:
    """The variant with each stop citing what the run's research found about its place.

    ``researched`` maps a place's OSM ref (``way/123``) to the source ids the
    merged research cites about it. A stop joins on the ref its placement took
    (D-37), never on a name, and gains the ids it lacks; its place, minutes and
    weight are not touched, so the plan is the day the rider was shown. An
    adjustment already cites through the placement (``stops.placement``); this is the
    citation for a selection nothing adjusted, which otherwise reached the
    plan citing discovery alone (D-64). Returns the stops that gained a source,
    by name and ref.
    """
    cited: list[str] = []
    days: list[DayPlan] = []
    for day in variant.days:
        stops = []
        for stop in day.stops:
            ref = stop.placement.place_ref if stop.placement is not None else None
            found = set(researched.get(ref, ())) if ref else set()
            if found - set(stop.source_ids):
                stop = stop.model_copy(update={"source_ids": sorted({*stop.source_ids, *found})})
                cited.append(f"{stop.name} ({ref})")
            stops.append(stop)
        days.append(day.model_copy(update={"stops": stops}))
    return variant.model_copy(update={"days": days}), cited


def fill_sources(
    plan: Plan, held: Mapping[str, Source], conflicting: Collection[str]
) -> tuple[Plan, list[str]]:
    """The plan with the sources it owes and its register lacks, from the run's ``held``.

    It owes every source its days cite -- the stops, their alternatives, the
    backups and the overnight area (``DayPlan.cited_source_ids``) -- and every
    source a worker marked
    ``conflicting``, cited or not: a conflict is a fact the plan may not drop
    (D-28, ``worker_findings_reach_the_plan``). A run on 0.5.0
    copied a conflicting `sights-s3` in by hand because only cited ones came.

    Three recorded runs failed ``source_ids_resolve`` on the discovery records
    the stops carry, and every run merged them, and the workers' sources, into
    the draft by a script. An id the run does not hold is left out, so the
    check still fails on it: a source is never made up to close a reference.
    """
    cited = {source_id for day in plan.days for source_id in day.cited_source_ids()}
    missing = sorted((cited | set(conflicting)) - plan.source_ids())
    filled = [held[source_id] for source_id in missing if source_id in held]
    if not filled:
        return plan, []
    return (
        plan.model_copy(update={"sources": [*plan.sources, *filled]}),
        [source.id for source in filled],
    )


def earlier_settles(
    adjustments: Sequence[tuple[str, StageAdjustment]],
) -> dict[str, tuple[str, BreakAdjustment]]:
    """The newest settle of each place across ``adjustments``, oldest first, by place."""
    settles: dict[str, tuple[str, BreakAdjustment]] = {}
    for path, earlier in adjustments:
        for adjustment in earlier.adjustments:
            if adjustment.action == "settle":
                settles[place_ref(adjustment.osm_type, adjustment.osm_id)] = (path, adjustment)
    return settles


def settles_not_carried(
    plan: Plan, settles: Mapping[str, tuple[str, BreakAdjustment]]
) -> list[Issue]:
    """Each settle of an earlier selection's adjustment the plan does not carry (D-89).

    An adjustment is read only with the selection it was made against, so a
    new proposal and selection leave the earlier settles behind. A run on route
    2 settled ``d1-rest-3.00h`` on Dino km 64.7; the rider's
    later Dino line absorbed that break, and plan v2 was built without the
    adjustment and without a word. A settled place a rider's stop now holds is
    ``info`` -- the place is in the plan, by the rider's line; one no stop holds
    is a ``warning``: the settle is gone, and an adjustment of the current
    selection is what carries it. A break of this selection holding the place
    has carried it.
    """
    held: dict[str, Any] = {
        stop.placement.place_ref: stop
        for day in plan.days
        for stop in day.stops
        if stop.placement is not None and stop.placement.place_ref
    }
    issues = []
    for ref, (path, adjustment) in settles.items():
        stop = held.get(ref)
        if stop is None or stop.candidate_id is not None:
            issues.append(_settle_not_carried(path, adjustment, ref, stop))
    return issues


def _settle_not_carried(
    path: str, adjustment: BreakAdjustment, ref: str, stop: Any | None
) -> Issue:
    """The finding for one settle the plan does not carry: info held, warning gone (D-89)."""
    detail = {
        "adjustment": path,
        "break_id": adjustment.break_id,
        "place_ref": ref,
        "held_by": None if stop is None else {"name": stop.name, "at_km": stop.at_km},
    }
    settled = f"{path} settled break {adjustment.break_id} on {ref}"
    if stop is not None:
        return Issue(
            code="settle_not_carried",
            severity="info",
            message=(
                f"{settled}, and the rider's stop {stop.name!r} (km {stop.at_km}) now holds "
                "that place, so the settle is not carried: the place is in the plan by the "
                "rider's line."
            ),
            detail=detail,
        )
    return Issue(
        code="settle_not_carried",
        severity="warning",
        message=(
            f"{settled}, an adjustment of an earlier selection, and no stop of this plan "
            "holds that place. The settle is gone; adjust-variant against the current "
            "selection carries it, or tell the rider it was dropped."
        ),
        detail=detail,
    )


def saved_plan_issues(submitted_version: int | None, plan: Plan) -> list[Issue]:
    """A version reassigned on save, and a plan with no riding day."""
    issues: list[Issue] = []
    if submitted_version != plan.version:
        issues.append(
            Issue(
                code="plan_version_assigned",
                severity="info",
                message=(
                    f"The submitted plan said version {submitted_version}; it was saved as "
                    f"version {plan.version}, the next one in this run. Versions are assigned "
                    "here so a revision cannot overwrite the plan it revises."
                ),
                detail={"submitted": submitted_version, "assigned": plan.version},
            )
        )
    if not plan.days:
        issues.append(
            Issue(
                code="plan_has_no_days",
                severity="warning",
                message=(
                    "The plan holds no riding day. It is saved as given, and validate-plan "
                    "will report it: a plan with no day is a record of work in progress, "
                    "not a trip."
                ),
                detail={},
            )
        )
    return issues


def checklist_issues(plan: Plan) -> list[Issue]:
    """Each checklist item naming a stop its day does not hold: refused, nothing saved (D-16).

    The report writes the stop's arrival beside the item from the day's
    schedule, so an item about a stop must name one the day plans, and its
    day. A stop is named by the name the plan gives it or by the one the day
    view and the report show it by (``stops.names``), since a planner names
    a stop as it showed it to the rider; the refusal lists the day's stops by
    their shown names.
    """
    lines = line_texts(plan.request)
    shown = {day.day: [planned_stop_name(stop, lines) for stop in day.stops] for day in plan.days}
    stops = {(day.day, stop.name) for day in plan.days for stop in day.stops}
    stops |= {(day, name) for day, names in shown.items() for name in names}
    days = {day.day for day in plan.days}
    issues = []
    for index, task in enumerate(plan.verification_tasks):
        if task.stop is None and (task.day is None or task.day in days):
            continue
        if task.stop is not None and (task.day, task.stop) in stops:
            continue
        where = "no day" if task.day is None else f"day {task.day}"
        named = f"stop {task.stop!r} on {where}" if task.stop is not None else f"{where}"
        issues.append(
            Issue(
                code="checklist_stop_unknown",
                severity="error",
                message=(
                    f"Checklist item {index} names {named}, which the plan does not hold. "
                    "Name the day it is about and, for a stop, its name as the day shows "
                    "it, or leave the stop out."
                    + (
                        f" Day {task.day}'s stops: " + "; ".join(shown[task.day]) + "."
                        if shown.get(task.day)
                        else ""
                    )
                ),
                detail={
                    "index": index,
                    "day": task.day,
                    "stop": task.stop,
                    "stops": shown.get(task.day, []),
                },
            )
        )
    return issues


def plan_boundaries(plan: Plan) -> list[float]:
    """The day boundaries a plan's days were decided at: each day's ``end_km`` but the last's.

    The boundaries the days were decided at, rather than the ones a caller
    retypes at the last step of the run (D8); the last day's end is the end of
    the track and is not a boundary.
    """
    days = sorted(plan.days, key=lambda day: day.day)
    return [day.end_km for day in days[:-1]] if len(days) >= 2 else []


def parse_boundaries(value: str) -> list[float]:
    """Parse and validate a comma-separated list of day boundaries in kilometres."""
    parts = [part.strip() for part in value.split(",") if part.strip()]
    try:
        boundaries = [float(part) for part in parts]
    except ValueError:
        raise ValueError(f"Could not parse boundaries {value!r}; expected numbers.") from None

    if any(km <= 0 for km in boundaries):
        raise ValueError("Boundaries must be greater than zero.")
    if boundaries != sorted(boundaries) or len(set(boundaries)) != len(boundaries):
        raise ValueError("Boundaries must be strictly increasing.")
    return boundaries


def check_boundaries(boundaries: Sequence[float], total_km: float) -> list[float]:
    """The cuts from the start to the end of the track, refusing one at or past its end."""
    beyond = [km for km in boundaries if km >= total_km]
    if beyond:
        raise ValueError(
            f"Boundaries {beyond} are at or past the track length of {total_km:.1f} km."
        )
    return [0.0, *boundaries, total_km]
