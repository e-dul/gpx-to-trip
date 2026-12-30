"""What is decided about a stage variant once one is chosen (§4, §6): a selection's checks, a break's reach, the variant its adjustments leave and the research an adjustment waits for (D-57, D-60, D-71, D-86, D-109)."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

from gpx_to_trip.legs import window_km
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.research import OpenPlan
from gpx_to_trip.models.stages import BreakAdjustment, StageProposal, StageSelection, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.reach import in_reach
from gpx_to_trip.stage.adjust import adjust_day, adjust_variant
from gpx_to_trip.stage.readings import day_with_daylight, with_daylight
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.runs import BreakReach
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.clock import Moment, read_clock
from gpx_to_trip.variants import proposal_pacing, track_unreadable


def check_selection(
    proposal: StageProposal,
    selection: StageSelection,
    stages_path: str,
    newest_request: str | None,
) -> tuple[StageVariant, list[Issue]]:
    """The variant a selection names, and what a reader of the choice must know.

    Refused where the proposal does not hold it -- an id from an earlier
    proposal names a split that proposal no longer stands behind -- and where
    it breaks a hard limit without the rider's words keeping it
    (``over_limit_accepted``): with them it is chosen, warned of, and the
    plan built on it is a partial result (D-57).
    """
    held = {variant.variant_id: variant for variant in proposal.variants}
    chosen = held.get(selection.variant_id)
    if chosen is None:
        raise Refusal(
            "variant_not_found",
            f"{stages_path} holds no variant {selection.variant_id!r}. An id from an "
            "earlier proposal names a split that proposal no longer stands behind; choose "
            "from the newest. Nothing was saved.",
            {"stages": stages_path, "variant_ids": list(held)},
        )
    issues: list[Issue] = []
    if not chosen.meets_hard_limits:
        violations = [
            {"day": day.day, **violation}
            for day in chosen.days
            for violation in (day.schedule or {}).get("violations", [])
            if violation.get("severity") == "error"
        ]
        if selection.over_limit_accepted is None:
            raise Refusal(
                "variant_breaks_hard_limits",
                f"{selection.variant_id} breaks a hard limit, and a plan is built on one only "
                "on the rider's decision. Take the violations to the rider with the ways out: "
                "another split, or a changed limit or day count, which is a new request "
                "version and propose-stages again. Where they keep this split, quote their "
                "words in over_limit_accepted and select it again: the plan is then a partial "
                "result (D-57). Nothing was saved.",
                {"variant_id": selection.variant_id, "violations": violations},
            )
        issues.append(
            Issue(
                code="selection_over_hard_limit",
                severity="warning",
                message=(
                    f"{selection.variant_id} breaks a hard limit and is kept on the rider's "
                    "words. The plan built on it fails validate-plan's hard limits and is a "
                    "partial result: the report names each day and limit (D-57)."
                ),
                detail={
                    "variant_id": selection.variant_id,
                    "violations": violations,
                    "words": selection.over_limit_accepted,
                },
            )
        )

    unknown = sorted(set(selection.alternatives) - set(held))
    if unknown:
        issues.append(
            Issue(
                code="alternative_not_in_proposal",
                severity="warning",
                message=(
                    f"The selection describes {', '.join(unknown)}, which {stages_path} "
                    "does not hold. Each alternative is keyed by a variant_id of the proposal."
                ),
                detail={"unknown": unknown, "variant_ids": list(held)},
            )
        )
    answered = proposal.request_record
    if newest_request is not None and newest_request != answered:
        issues.append(
            Issue(
                code="stages_stale",
                severity="warning",
                message=(
                    f"The proposal answers {answered}, and the run's newest request is "
                    f"{newest_request}. Run propose-stages against it before choosing."
                ),
                detail={"stages_request": answered, "request": newest_request},
            )
        )
    return chosen, issues


def choice_to_make(
    selection: StageSelection, before: StageProposal, now: StageProposal
) -> tuple[str, str] | None:
    """Why ``selection``, made from ``before``, is not repeated for ``now``: a code and its words.

    None where it is the same choice (D-59): ``now`` holds its variant, each
    day ends at the same kilometre, no hard limit is broken, and no stop of
    the rider's has other minutes than the last plan gave it, which they are
    asked before a selection (D-89).
    """
    chosen = selection.variant_id
    old = next((v for v in before.variants if v.variant_id == chosen), None)
    new = next((v for v in now.variants if v.variant_id == chosen), None)
    if new is None or old is None:
        held = ", ".join(v.variant_id for v in now.variants)
        return "variant_gone", (
            f"the new proposal holds no variant {chosen}, only {held}"
            if held
            else "the new proposal holds no variant: the nights are the rider's to pin first"
        )
    if [day.end_km for day in old.days] != [day.end_km for day in new.days]:
        return "days_moved", f"the days of {chosen} end elsewhere now"
    if not new.meets_hard_limits:
        return "breaks_hard_limits", f"{chosen} breaks a hard limit now"
    asked = [
        issue["detail"]["name"]
        for day in new.days
        for issue in (day.schedule or {}).get("violations") or []
        if issue.get("code") == "planned_stop_minutes_changed"
    ]
    if asked:
        return "stop_minutes_to_ask", (
            f"{', '.join(asked)} would hold other minutes than the last plan gave, its line "
            "unchanged: ask the rider which it keeps"
        )
    return None


def research_not_merged(
    late: Sequence[str],
    open_plans: Sequence[OpenPlan],
    adjusted_days: Collection[int],
    merged: str | None,
) -> Issue | None:
    """A refusal where the adjustment would read research its own results never entered (D-71).

    ``late`` are saved results the newest merge (``merged``) does not join:
    a chained command line otherwise adjusts on an earlier merge -- a recorded
    run, where a refused merge left the pass-1 list in place -- and merging
    again always mends it. ``open_plans`` are the plans still being answered,
    which refuse only a day the draft adjusts: one day's research is never
    held for another day's (D-109). None where nothing is refused.
    """
    waiting = [plan for plan in open_plans if plan.day in adjusted_days]
    if not late and not waiting:
        return None
    parts = []
    if late:
        parts.append(
            f"{', '.join(late)} {'is' if len(late) == 1 else 'are'} saved and not in the newest "
            f"merge ({Path(merged).name if merged else 'the run holds none'}): run "
            "merge-research first."
        )
    if waiting:
        parts.append(
            "The draft adjusts "
            + ", ".join(
                f"day {plan.day}, whose research plan {plan.research_plan} still waits on "
                f"{', '.join(plan.topics)}"
                for plan in waiting
            )
            + ": save every topic's result and merge, or adjust that day later."
        )
    return Issue(
        code="research_not_merged",
        severity="error",
        message=" ".join(parts),
        detail={
            "results_not_merged": list(late),
            "merged_candidates": Path(merged).name if merged else None,
            "open": [plan.model_dump() for plan in waiting],
        },
    )


def unapplied(issues: Sequence[Issue]) -> Refusal:
    """The refusal of a set of adjustments of which one or more cannot be applied: none is."""
    errors = [issue for issue in issues if issue.severity == "error"]
    return Refusal(
        errors[0].code,
        f"{len(errors)} adjustment(s) cannot be applied, so none was: "
        + " ".join(issue.message for issue in errors)
        + " Nothing was saved.",
        {"issues": [issue.to_dict() for issue in issues]},
    )


def break_at(
    variant: StageVariant, name: str
) -> tuple[DayPlan, PlannedStop | None, str, float, dict[str, Any]]:
    """The break named ``name``: its day, the stop holding it, its kind, where reach is
    measured from, and the day's placement record.

    Reach is measured from the break's own position -- a moved break's new
    mark -- and the stop is None where the break placed none.
    """
    for day in variant.days:
        schedule = day.schedule or {}
        mark = next((m for m in schedule.get("stops") or [] if m.get("break_id") == name), None)
        if mark is None:
            continue
        stop = next((s for s in day.stops if s.break_id == name), None)
        at_km = (
            stop.placement.position_at_km
            if stop is not None
            and stop.placement is not None
            and stop.placement.position_at_km is not None
            else float(mark["at_km"])
        )
        return day, stop, str(mark.get("kind", "other")), at_km, schedule.get("placement") or {}
    names = sorted(
        str(m.get("break_id"))
        for day in variant.days
        for m in (day.schedule or {}).get("stops") or []
    )
    raise Refusal(
        "break_not_found",
        f"{variant.variant_id} has no break {name!r}; it has {', '.join(names) or 'none'}.",
    )


def break_reach(
    discovered: Discovered,
    day: DayPlan,
    stop: PlannedStop | None,
    kind: str,
    at_km: float,
    placement: Mapping[str, Any],
    researched: set[tuple[str, int]],
    break_id: str,
    local_facts: LocalFacts | None = None,
) -> BreakReach:
    """The candidates in reach of one break, best first (D-60, D-86, D-87).

    The speed is the one the proposal timed detours at; without the day's
    legs the window is a quarter hour at that speed on the flat, as
    resolve-stops measures it (D-86).
    """
    arrival = stop.arrival if stop is not None else None
    categories = list((placement.get("targets") or {}).get(kind) or [])
    speed = float(placement["detour_speed_kmh"])
    window = window_km(at_km, speed)
    mark = next(m for m in (day.schedule or {}).get("stops") or [] if m.get("break_id") == break_id)
    reach = in_reach(
        discovered.places,
        categories,
        window,
        speed,
        researched,
        _moment(day, arrival),
        kind=kind,
        priority=tuple(placement.get("priority") or ()),
        prefer=tuple(mark.get("prefer") or ()),
        local_facts=local_facts,
    )
    taken = (
        (stop.name, round(stop.at_km, 3))
        if stop is not None and not stop.derived and stop.at_km is not None
        else None
    )
    return BreakReach(
        categories=categories,
        speed_kmh=speed,
        window=window,
        minutes=float(stop.minutes) if stop is not None else 0.0,
        reach=reach,
        taken=taken,
    )


def _moment(day: DayPlan, arrival: str | None) -> Moment | None:
    """The arrival on the day's date, the hour alone without one, or None without either."""
    if not arrival:
        return None
    hour = read_clock(arrival)
    return dt.datetime.combine(day.date, hour) if day.date else hour


def adjusted_variant(
    proposal: StageProposal,
    variant: StageVariant,
    request: TripRequest,
    candidates: Sequence[StopCandidate],
    discovered: Discovered,
    adjustments: Sequence[BreakAdjustment],
    *,
    researched: Mapping[tuple[str, int], list[str]],
    picks: Sequence[str],
    locate: Callable[[float], tuple[float, float]] | None,
) -> tuple[StageVariant | None, list[Issue]]:
    """``variant`` with ``adjustments`` applied, and what applying them found.

    ``proposal`` is the one the variant is of. ``researched`` and ``picks``
    weigh the places a break may take, and ``locate`` gives the positions the
    sun's times are read at, None where the request's track cannot be read. The
    variant is None where an adjustment cannot be applied.
    """
    view, pacing, context = _adjusting(proposal, request, discovered, researched, picks)
    adjusted, issues = adjust_variant(
        view, variant, request, pacing, candidates, context, adjustments
    )
    if adjusted is None:
        return None, issues
    if locate is None:
        issues = [*issues, track_unreadable(request.track)]
    return with_daylight(adjusted, request, locate), issues


def adjusted_day(
    proposal: StageProposal,
    variant: StageVariant,
    request: TripRequest,
    candidates: Sequence[StopCandidate],
    discovered: Discovered,
    adjustments: Sequence[BreakAdjustment],
    day: int,
    *,
    researched: Mapping[tuple[str, int], list[str]],
    picks: Sequence[str],
    locate: Callable[[float], tuple[float, float]] | None,
) -> tuple[DayPlan | None, list[Issue]]:
    """Day ``day`` of ``adjusted_variant``'s variant, built alone, and what applying them found.

    The same arguments and the same day; the other days are not built.
    """
    view, pacing, context = _adjusting(proposal, request, discovered, researched, picks)
    built, issues = adjust_day(
        view, variant, request, pacing, candidates, context, adjustments, day
    )
    if built is None:
        return None, issues
    if locate is None:
        issues = [*issues, track_unreadable(request.track)]
    return day_with_daylight(built, request, locate), issues


def _adjusting(
    proposal: StageProposal,
    request: TripRequest,
    discovered: Discovered,
    researched: Mapping[tuple[str, int], list[str]],
    picks: Sequence[str],
) -> tuple[list[ViewBin], TripPacing, StopContext]:
    """The view, pacing and stop context an adjustment is applied with.

    The pacing the proposal was made at, buffer included, rather than one
    decided again: the adjusted days differ from the proposed ones by the
    adjustments only.
    """
    context = StopContext(
        discovered,
        researched=researched,
        priority=(*request.preferences.interest_categories, *picks),
    )
    return [ViewBin(**row) for row in proposal.view], proposal_pacing(proposal, request), context


def days_adjusted(variant: StageVariant, adjustments: Sequence[BreakAdjustment]) -> set[int]:
    """The days of ``variant`` holding a break that ``adjustments`` changes."""
    return {
        day.day
        for adjustment in adjustments
        for day in variant.days
        if any(stop.break_id == adjustment.break_id for stop in day.stops)
    }
