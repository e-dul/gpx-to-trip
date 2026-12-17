"""The checks of a plan against what its caller read from the run.

Each takes the run's own data as a parameter, because this layer reads models
and never the filesystem. Passing none is not the same as there being none: the
check then reports itself unverifiable rather than passing (D-04's rule applied
to a check). ``check_searched_categories_answered`` warns where a category of
the plan's discovery pass failed (D-28).
"""

from __future__ import annotations

from typing import Any

from gpx_to_trip.constants.stops import MANDATORY_STOPS
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.research import WorkerResult
from gpx_to_trip.models.stop_candidates import AreaResolution, PositionResolution, StopCandidate
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.types.check_result import CheckResult
from gpx_to_trip.types.result import Issue


def check_worker_findings_reach_the_plan(
    plan: Plan, worker_results: list[WorkerResult] | None
) -> CheckResult:
    """Nothing a worker recorded is silently absent from the plan.

    The one check class that generalises, because both its sides are data and
    it needs no exceptions (D-28): a worker result carrying unsuccessful
    searches or a conflicting source against a plan carrying none is a dropped
    fact, and so is a stop at a researched place that cites none of it (D-64). ``warn`` rather than ``fail``, since a plan may legitimately carry
    fewer claims than were researched; what it may not do is carry fewer
    failures.
    """
    if worker_results is None:
        return CheckResult(
            "worker_findings_reach_the_plan",
            "warn",
            (
                "No worker result was passed, so whether the plan dropped anything research "
                "recorded is unverifiable. A run with research in it has results to pass; "
                "silently passing this check would assert agreement nobody looked for."
            ),
            {"results": None},
        )

    conflicting = {
        source.id: result.worker
        for result in worker_results
        for source in result.sources
        if source.status == "conflicting"
    }
    known = plan.source_ids()
    dropped = [
        {"source_id": source_id, "worker": worker}
        for source_id, worker in sorted(conflicting.items())
        if source_id not in known
    ]
    failures = [
        {"worker": result.worker, "failed_research": len(result.failed_research)}
        for result in worker_results
        if result.failed_research
    ]
    plan_says_something = bool(
        plan.open_questions
        or plan.verification_tasks
        or plan.assumptions
        or any(day.uncertainties for day in plan.days)
    )

    # A stop that took a researched place cites what research found there: the
    # join is the placement's ref (D-37), and a stop citing discovery alone
    # reads in the report as a crowd-sourced lead research never touched.
    taken: dict[str, list[tuple[int, PlannedStop]]] = {}
    for day in plan.days:
        for stop in day.stops:
            ref = stop.placement.place_ref if stop.placement is not None else None
            if ref:
                taken.setdefault(ref, []).append((day.day, stop))
    uncited = [
        {"day": day_number, "stop": stop.name, "ref": candidate.ref(), "missing": missing}
        for result in worker_results
        for candidate in result.candidates
        if candidate.osm_type is not None and candidate.settled()
        for day_number, stop in taken.get(candidate.ref(), [])
        if (missing := sorted(set(candidate.settled()) - set(stop.source_ids)))
    ]

    problems: dict[str, Any] = {}
    if dropped:
        problems["conflicting_sources_absent"] = dropped
    if failures and not plan_says_something:
        problems["unsuccessful_searches"] = failures
    if uncited:
        problems["researched_stops_uncited"] = uncited

    if problems:
        parts = []
        if dropped:
            parts.append(
                f"{len(dropped)} conflicting sources a worker recorded are not in the plan's "
                "register"
            )
        if uncited:
            parts.append(
                f"{len(uncited)} stops took a researched place and do not cite what research "
                f"found there ({', '.join(entry['stop'] for entry in uncited)})"
            )
        if "unsuccessful_searches" in problems:
            total = sum(entry["failed_research"] for entry in failures)
            parts.append(
                f"{total} unsuccessful searches were recorded and the plan carries no "
                "uncertainty, open question or verification task at all"
            )
        return CheckResult(
            "worker_findings_reach_the_plan",
            "warn",
            f"Research recorded facts the plan does not: {'; '.join(parts)}.",
            problems,
        )
    return CheckResult(
        "worker_findings_reach_the_plan",
        "pass",
        (
            f"Everything {len(worker_results)} worker results recorded as failed or "
            "conflicting is still visible in the plan, and every stop at a researched place "
            "cites what research found there."
        ),
    )


# How far a pinned position's night may lie from the day's end: one route-bins
# row, the width a day's end is chosen at (D-23).
_PIN_TOLERANCE_KM = 1.0


def check_pins_are_boundaries(plan: Plan, candidates: list[StopCandidate] | None) -> CheckResult:
    """Each night the rider pinned is the plan's boundary, or the plan does not serve it (D-103).

    A pin resolved to an area is kept where its day ends inside the area; one
    resolved to a position, where its day ends within a route-bins row of it.
    A pin left unresolved warns: the rider's night is not yet one. Pins are
    read from the candidates the plan answers, as the stops are; with none
    read, the check says so.
    """
    code = "pins_are_boundaries"
    if candidates is None:
        return CheckResult(
            code,
            "warn",
            "No stop candidates were read for this plan, so whether it keeps the nights the "
            "rider pinned is unverifiable. Validate a plan the run saved, with --run.",
            {"pins": None},
        )
    pins = [c for c in candidates if c.day_end]
    if not pins:
        return CheckResult(code, "pass", "The rider pinned no night.", {"pins": []})
    ends = {day.day: day.end_km for day in plan.days}
    last = max(ends, default=0)
    rows, missed, unresolved = [], [], []
    for pin in pins:
        day = pin.reading.day  # type: ignore[union-attr]
        outcome = pin.outcome
        if isinstance(outcome, AreaResolution):
            low, high = outcome.area.from_km, outcome.area.to_km
            where = outcome.area.label
        elif isinstance(outcome, PositionResolution):
            low = outcome.at_km - _PIN_TOLERANCE_KM
            high = outcome.at_km + _PIN_TOLERANCE_KM
            where = outcome.settlement or f"km {outcome.at_km:g}"
        else:
            unresolved.append({"line": pin.reading.line, "day": day})
            continue
        end = ends.get(day)
        kept = end is not None and day < last and low - 1e-6 <= end <= high + 1e-6
        row = {"line": pin.reading.line, "day": day, "night": where, "day_ends_km": end}
        rows.append(row)
        if not kept:
            missed.append(row)
    if missed:
        return CheckResult(
            code,
            "fail",
            "The plan does not keep "
            + "; ".join(
                f"day {row['day']}'s night in {row['night']} (the rider's {row['line']!r}; "
                + (
                    f"the day ends at km {row['day_ends_km']:g})"
                    if row["day_ends_km"] is not None
                    else "the plan has no such day)"
                )
                for row in missed
            )
            + ". A pin moves only in the rider's words: release it, or build the plan on it.",
            {"pins": rows, "not_kept": missed, "unresolved": unresolved},
        )
    if unresolved:
        return CheckResult(
            code,
            "warn",
            f"{len(unresolved)} pinned night(s) are unresolved, so the plan cannot keep them: "
            + "; ".join(repr(row["line"]) for row in unresolved)
            + ". Settle each with the rider.",
            {"pins": rows, "unresolved": unresolved},
        )
    return CheckResult(
        code, "pass", f"Every night the rider pinned ({len(rows)}) is the plan's.", {"pins": rows}
    )


def check_request_reaches_the_plan(
    plan: Plan, candidates: list[StopCandidate] | None
) -> CheckResult:
    """Every line §3.1 resolved is a stop in the plan or reported unresolved (D-56).

    The first check that reads a constraint the rider gave in conversation. It
    joins on ``candidate_id`` and never on a name: a stop answers a candidate
    because it says so, and a line no stop answers has to be in
    ``unresolved_stops``. Whether the stop sits where the candidate resolved
    is not checked here -- that is §6's (D-60).
    """
    code = "request_reaches_the_plan"
    if candidates is None:
        return CheckResult(
            code,
            "warn",
            (
                "No stop candidates were read for this plan, so whether every stop the rider "
                "named reached it is unverifiable. Validate a plan the run saved, with --run."
            ),
            {"candidates": None},
        )

    resolved = {(c.reading.field, c.reading.line) for c in candidates}
    unread = [
        line for line in plan.request.mandatory_stops if (MANDATORY_STOPS, line) not in resolved
    ]
    known = {c.candidate_id: c for c in candidates}
    answered = [
        (day.day, stop.candidate_id) for day in plan.days for stop in day.stops if stop.candidate_id
    ]
    stop_ids = {candidate for _, candidate in answered}
    unresolved_ids = {entry.candidate_id for entry in plan.unresolved_stops}
    unknown = sorted((stop_ids | unresolved_ids) - set(known))
    dropped = [
        {"candidate_id": cid, "field": c.reading.field, "line": c.reading.line}
        for cid, c in known.items()
        if cid not in stop_ids and cid not in unresolved_ids
    ]
    both = sorted(stop_ids & unresolved_ids)

    failures: dict[str, Any] = {}
    if unread:
        failures["mandatory_stops_not_resolved"] = unread
    if dropped:
        failures["candidates_dropped"] = dropped
    if unknown:
        failures["unknown_candidates"] = unknown
    if failures:
        parts = []
        if unread:
            parts.append(
                f"{len(unread)} mandatory stop(s) were never resolved by resolve-stops: "
                + ", ".join(repr(line) for line in unread)
            )
        if dropped:
            parts.append(
                f"{len(dropped)} line(s) are neither a stop nor in unresolved_stops: "
                + ", ".join(repr(entry["line"]) for entry in dropped)
            )
        if unknown:
            parts.append(
                f"{len(unknown)} candidate id(s) the candidates version does not hold: "
                + ", ".join(unknown)
            )
        return CheckResult(
            code,
            "fail",
            "The plan does not answer its request: " + "; ".join(parts) + ".",
            failures,
        )
    if both:
        return CheckResult(
            code,
            "warn",
            (
                f"{len(both)} candidate(s) are answered by a stop and listed unresolved as "
                f"well: {', '.join(both)}. One of the two is out of date."
            ),
            {"answered_and_unresolved": both},
        )
    return CheckResult(
        code,
        "pass",
        (
            f"Every one of {len(candidates)} line(s) §3.1 resolved reaches the plan: "
            f"{len(stop_ids)} as a stop, {len(unresolved_ids)} reported unresolved."
        ),
    )


def check_plan_inputs_are_current(superseded: list[dict[str, str]] | None) -> CheckResult:
    """No document the plan was built from has been revised since (D-56).

    A plan answering ``request-record-v1`` when the run holds ``-v2`` answers a
    request the rider has since changed; only §10 can say whether that matters,
    so this warns rather than fails, and names what to re-run from.
    """
    code = "plan_inputs_are_current"
    if superseded is None:
        return CheckResult(
            code,
            "warn",
            (
                "The plan's derivation was not read, so whether any of its inputs has been "
                "revised since is unverifiable. Validate a plan the run saved, with --run."
            ),
            {"superseded": None},
        )
    if superseded:
        listed = ", ".join(f"{e['document']} (now {e['superseded_by']})" for e in superseded)
        return CheckResult(
            code,
            "warn",
            (
                f"{len(superseded)} document(s) this plan was built from have been revised: "
                f"{listed}. Re-run the steps from the earliest of them."
            ),
            {"superseded": superseded},
        )
    return CheckResult(code, "pass", "Every document the plan was built from is the newest.")


def check_searched_categories_answered(failed: list[str] | None) -> CheckResult:
    """Every category the plan's discovery pass searched was answered (D-28, D-84).

    A warning and never a failure: the run may have no way to mend it. What
    failed is the pass's own record, so this reads no coverage and no intent;
    a category not searched is not one that failed.
    """
    code = "searched_categories_answered"
    if failed is None:
        return CheckResult(
            code,
            "warn",
            (
                "The discovery pass behind this plan was not read, so whether a category's "
                "query failed is unverifiable. Validate a plan the run saved, with --run."
            ),
            {"failed": None},
        )
    if failed:
        return CheckResult(
            code,
            "warn",
            (
                f"The query failed for {', '.join(failed)} in the discovery pass behind this "
                "plan, so it is unknown along the route, never none found. "
                "find-places-along-route asks it again; where it fails again the plan stands "
                "with that unknown named."
            ),
            {"failed": failed},
        )
    return CheckResult(
        code, "pass", "No category searched for this plan failed in its discovery pass."
    )


def check_research_answered(
    unanswered: list[Issue] | None, plan: Plan, research_days: set[int] | None = None
) -> CheckResult:
    """Each worker's newest brief of each day is answered, and no day went unresearched.

    A fail, and no gate, where a topic is unanswered (D-71): the run can
    always mend it, since a worker that searched and found nothing answers
    with an empty result, and ``abandoned`` is always open (D-06b). Less evidence must not
    give a cleaner verdict. A warn where a day with stops has no research
    plan at all, ``research_days`` being the days the run's plans name: its
    stops come from discovery and the ranking, so the day is planned with
    nothing researched and no other check says so (D-109). A day the rider
    declined to research draws it too, and the planner says so.
    """
    code = "research_answered"
    if unanswered is None:
        return CheckResult(
            code,
            "warn",
            (
                "No run was read, so whether its research plans were answered is "
                "unverifiable. Validate a plan the run saved, with --run."
            ),
            {"unanswered": None},
        )
    never = sorted(
        day.day
        for day in plan.days
        if day.stops and research_days is not None and day.day not in research_days
    )
    if unanswered:
        topics = [issue.detail for issue in unanswered]
        named = ", ".join(
            f"{topic['topic']} ({topic['worker']}, research plan {topic['research_plan']}, "
            f"day {topic['day']})"
            for topic in topics
        )
        return CheckResult(
            code,
            "fail",
            (
                f"No saved result answers {named}. Run each worker and save its result with "
                "save-worker-result; a worker that searched and found nothing saves an empty "
                "result naming why, with its retrievals_spent."
                + (f" {_never_researched(never)}" if never else "")
            ),
            {"unanswered": topics, "never_researched": never},
        )
    if never:
        return CheckResult(
            code,
            "warn",
            _never_researched(never)
            + " Plan and answer each day's research, or say in the report that the rider "
            "declined it.",
            {"unanswered": [], "never_researched": never},
        )
    return CheckResult(
        code,
        "pass",
        "Every topic still owed (each worker's newest brief of a day) has a saved result.",
    )


def _never_researched(days: list[int]) -> str:
    named = ", ".join(str(day) for day in days)
    return (
        f"Day {named} has stops and no research plan: its stops come from discovery alone."
        if len(days) == 1
        else f"Days {named} have stops and no research plan: their stops come from discovery alone."
    )
