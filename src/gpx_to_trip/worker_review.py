"""A worker result's review before it is saved: the brief it answers, the records it carries, its spend, its floor, its references, and every check on them."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.research import CANDIDATE_FLOOR
from gpx_to_trip.models.research import WorkerBrief, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research.merge import claim_issues, topic_for, unknown_references
from gpx_to_trip.types.research import WorkerReview
from gpx_to_trip.types.result import Issue

__all__ = [
    "allocated_by",
    "candidate_ref_issues",
    "candidate_spend",
    "floor_issues",
    "results_missing_issue",
    "review_worker_result",
    "spend_issues",
    "spend_report",
    "standing_brief",
    "worker_result_issues",
]


def candidate_spend(
    result: WorkerResult,
    topic: ResearchTopic | None,
    carried: Collection[str] = (),
    planned: Sequence[str] | None = None,
) -> dict[str, Any]:
    """What each candidate cost, derived from the records that name it.

    A retrieval is a ``Source`` or a ``failed_research`` entry, and it counts
    for every candidate its ``candidate_refs`` names, so one serving two
    counts for both and the per-candidate figures may sum above the records.
    ``planned`` are the brief's candidates where the result answers one (a
    candidate whose claims were all settled is in the plan and not the
    brief), otherwise the topic's.
    ``carried`` are the ids of records copied in from the run's discovery
    register (D-41): no worker spent anything on them, so they count for no
    one. The candidates are the topic's, in its order, then any the result
    returned beyond them; a candidate at zero carries the reason its
    ``not_researched`` entry gives, or None where it gives none.

    Derived rather than reported beside the records, so the figure cannot
    disagree with them; ``retrievals_spent`` stays the worker's own count,
    since a retrieval that left no record is in neither.
    """
    if planned is None:
        planned = [c.ref() for c in topic.candidates] if topic is not None else []
    planned = list(planned)
    refs = list(dict.fromkeys([*planned, *(c.ref() for c in result.candidates)]))
    own = [source for source in result.sources if source.id not in carried]
    # A candidate's own entry, not one of its claims never reached.
    reasons = {
        entry.candidate_ref: entry.reason for entry in result.not_researched if entry.claim is None
    }
    rows = []
    for ref in refs:
        sources = [source.id for source in own if ref in source.candidate_refs]
        failed = sum(1 for entry in result.failed_research if ref in entry.candidate_refs)
        rows.append(
            {
                "candidate_ref": ref,
                "planned": ref in planned,
                "retrievals": len(sources) + failed,
                "sources": sources,
                "failed": failed,
                "not_researched": reasons.get(ref),
            }
        )
    return {
        "per_candidate": rows,
        "unattributed": {
            "sources": [source.id for source in own if not source.candidate_refs],
            "failed": sum(1 for entry in result.failed_research if not entry.candidate_refs),
        },
    }


def floor_issues(
    result: WorkerResult,
    topic: ResearchTopic | None,
    planned: Sequence[str] | None = None,
) -> list[Issue]:
    """The floor, the cap and the breadth-first order, read off the result's records.

    Reported rather than refused, as ``worker_over_its_quota`` is: the
    retrievals are spent by the time a result exists. Three things are named:

    - **Below the floor**: a planned candidate at zero with no
      ``not_researched`` reason. With one, the zero is accounted for.
    - **Over the cap**: a candidate given more than the topic's
      ``candidate_cap``.
    - **A rider's candidate at zero**, whatever the reason: the brief put it
      first, and a stop the rider chose resting on discovery alone is what the
      planner has to know before §6.
    - **Not breadth first**: a candidate's second retrieval while a planned
      candidate other than a ``nothing_searchable`` one had none yet. Read from
      the counts only -- a second retrieval anywhere beside a starved
      candidate -- never from ``retrieved_at``, whose time the worker cannot
      know (D-77, D-96).

    A prefetched page is no retrieval: it took the claims it answered off the
    candidate's list, and a candidate still in the brief owes its one (D-80).
    """
    if topic is None:
        return []
    rows = candidate_spend(result, topic, planned=planned)["per_candidate"]
    for row in rows:
        row["reached"] = row["retrievals"]
    planned_rows = [row for row in rows if row["planned"]]
    owed = {
        row["candidate_ref"]
        for row in planned_rows
        if row["not_researched"] != "nothing_searchable"
    }

    below = [
        row["candidate_ref"]
        for row in planned_rows
        if row["reached"] < CANDIDATE_FLOOR and row["not_researched"] is None
    ]
    cap = topic.candidate_cap
    over = (
        [
            {"candidate_ref": row["candidate_ref"], "retrievals": row["retrievals"]}
            for row in rows
            if row["retrievals"] > cap
        ]
        if cap is not None
        else []
    )

    starved = sorted(
        row["candidate_ref"]
        for row in planned_rows
        if row["candidate_ref"] in owed and row["reached"] == 0
    )
    deepened = sorted(row["candidate_ref"] for row in rows if row["reached"] > CANDIDATE_FLOOR)
    # From the counts alone: a worker has no clock, so its `retrieved_at` times
    # are made up and order nothing (D-77, D-96).
    out_of_order: list[dict[str, Any]] = []
    if starved and deepened:
        out_of_order.append({"deepened": deepened, "left_at_zero": starved})

    riders = {c.ref() for c in topic.candidates if c.selected_by == "rider"}
    rider_unresearched = [
        row["candidate_ref"]
        for row in planned_rows
        if row["candidate_ref"] in riders and row["reached"] == 0
    ]

    issues: list[Issue] = []
    if rider_unresearched:
        issues.append(
            Issue(
                code="worker_rider_candidate_unresearched",
                severity="warning",
                message=(
                    f"{len(rider_unresearched)} candidates the rider asked for got no "
                    f"retrieval: {', '.join(rider_unresearched[:10])}. The brief lists them "
                    "first; a stop resting on one rests on discovery alone, so the day "
                    "carries it as unresearched."
                ),
                detail={"candidates": rider_unresearched[:20]},
            )
        )
    if below:
        issues.append(
            Issue(
                code="worker_candidate_below_floor",
                severity="warning",
                message=(
                    f"{len(below)} candidates of the brief got no retrieval and no reason: "
                    f"{', '.join(below[:10])}. Every candidate gets one, or its "
                    "not_researched entry says the quota ran out or nothing was searchable."
                ),
                detail={"candidates": below[:20], "floor": CANDIDATE_FLOOR},
            )
        )
    if over:
        issues.append(
            Issue(
                code="worker_candidate_over_cap",
                severity="warning",
                message=(
                    f"{len(over)} candidates took more than the topic's cap of {cap}: "
                    + ", ".join(f"{o['candidate_ref']} {o['retrievals']}" for o in over[:10])
                    + ". The retrievals are spent; the cap is what keeps one place from "
                    "taking the quota."
                ),
                detail={"cap": cap, "candidates": over[:20]},
            )
        )
    if out_of_order:
        issues.append(
            Issue(
                code="worker_not_breadth_first",
                severity="warning",
                message=(
                    f"{', '.join(out_of_order[0]['deepened'])} had a second retrieval while "
                    f"{', '.join(out_of_order[0]['left_at_zero'])} "
                    "had none. Every candidate's one comes before any candidate's second."
                ),
                detail=out_of_order[0],
            )
        )
    return issues


def candidate_ref_issues(result: WorkerResult, topic: ResearchTopic | None) -> list[Issue]:
    """A ``candidate_refs`` entry naming no candidate of the topic or the result, refused.

    A dangling ref is a dangling citation the other way round: the spend it
    records lands on no candidate, and D-77's floor could not be
    checked against it.
    """
    known = {c.ref() for c in result.candidates}
    if topic is not None:
        known |= {c.ref() for c in topic.candidates}
    named = [
        *(ref for source in result.sources for ref in source.candidate_refs),
        *(ref for entry in result.failed_research for ref in entry.candidate_refs),
        *(entry.candidate_ref for entry in result.not_researched),
    ]
    unknown = sorted({ref for ref in named if ref not in known})
    if not unknown:
        return []
    return [
        Issue(
            code="worker_candidate_ref_unknown",
            severity="error",
            message=(
                f"{len(unknown)} candidate refs name no candidate of the brief or the result: "
                f"{', '.join(unknown[:10])}. A ref is '<osm_type>/<osm_id>', or the name of a "
                "returned candidate with no OSM reference."
            ),
            detail={"refs": unknown[:20], "known": sorted(known)[:40]},
        )
    ]


def spend_issues(result: WorkerResult, topic: ResearchTopic | None) -> list[Issue]:
    """What a result's reported spend says against the quota its topic stated.

    Reported rather than refused. The retrievals are already spent by the time
    a result exists, so a quota overrun is a fact about the run and refusing to
    save it would lose the only record of what it cost. A-17 is enforced where
    it can be -- on the distribution, before anything is spent (D-36).

    The retrievals are the worker's own count. The time a result took is
    ``save-worker-result``'s figure, not the worker's, which has no clock, so
    nothing here asks for it.
    """
    issues: list[Issue] = []
    if result.retrievals_spent is None:
        return [
            *issues,
            Issue(
                code="worker_spend_unreported",
                severity="warning",
                message=(
                    f"{result.worker!r} did not report what it spent. Its quota is therefore "
                    "unaccounted for: an unreported spend is unknown, not zero, and "
                    "'neither worker borrowed from the other' cannot be a figure without it."
                ),
                detail={"worker": result.worker},
            ),
        ]
    if topic is None or topic.retrieval_quota is None:
        return issues
    if result.retrievals_spent > topic.retrieval_quota:
        return [
            *issues,
            Issue(
                code="worker_over_its_quota",
                severity="warning",
                message=(
                    f"{result.worker!r} spent {result.retrievals_spent} retrievals against "
                    f"the {topic.retrieval_quota} its topic {topic.name!r} was allocated. The "
                    "result is saved -- the spend already happened -- and the overrun is part "
                    "of what the run cost."
                ),
                detail={
                    "worker": result.worker,
                    "topic": topic.name,
                    "spent": result.retrievals_spent,
                    "quota": topic.retrieval_quota,
                },
            ),
        ]
    return issues


def spend_report(
    results: Sequence[WorkerResult],
    plans: Sequence[ResearchPlan],
    carried: Collection[str] = (),
) -> tuple[list[dict[str, Any]], list[Issue]]:
    """What each topic spent against its quota, and what that leaves of each day's cap.

    Two numbers rather than a sentence: "neither worker borrowed from the
    other" was prose while the spend lived in ``budget_note``, and it is a
    figure once each result reports its own.
    """
    rows: list[dict[str, Any]] = []
    for result in results:
        topic = topic_for(result, plans)
        rows.append(
            {
                "worker": result.worker,
                "topic": topic.name if topic else None,
                "quota": topic.retrieval_quota if topic else None,
                "spent": result.retrievals_spent,
                **candidate_spend(result, topic, carried),
            }
        )

    issues: list[Issue] = []
    unreported = [row["worker"] for row in rows if row["spent"] is None]
    if unreported:
        reported = [row["spent"] for row in rows if row["spent"] is not None]
        issues.append(
            Issue(
                code="research_spend_partly_unreported",
                severity="warning",
                message=(
                    f"{', '.join(sorted(unreported))} reported no spend, so what this run's "
                    "research cost is unknown rather than the sum of the rest."
                ),
                detail={"workers": sorted(unreported), "reported": reported},
            )
        )
    return rows, [*issues, *_cap_reached(results, rows, plans)]


def _cap_reached(
    results: Sequence[WorkerResult],
    rows: Sequence[dict[str, Any]],
    plans: Sequence[ResearchPlan],
) -> list[Issue]:
    """One warning per day whose spend reaches its cap (D-64, D-106).

    A day with a result reporting no spend has an unknown total, so no warning.
    """
    # A day's cap is its first plan's: every later one for the day was filled
    # with what the earlier ones left of it.
    caps: dict[int, int | None] = {}
    for plan in plans:
        caps.setdefault(plan.day, plan.retrieval_cap)
    days = {plan.version: plan.day for plan in plans}
    spent: dict[int, list[dict[str, Any]]] = {}
    for result, row in zip(results, rows, strict=True):
        version = result.research_plan_version
        if version in days:
            spent.setdefault(days[version], []).append(row)

    issues: list[Issue] = []
    for day, topics in sorted(spent.items()):
        cap = caps[day]
        if cap is None or any(row["spent"] is None for row in topics):
            continue
        total = sum(row["spent"] for row in topics)
        if total < cap:
            continue
        issues.append(
            Issue(
                code="research_cap_reached",
                severity="warning",
                message=(
                    f"Day {day}'s research spent {total} of its {cap} retrievals. Reaching "
                    "the cap ends that day's research rather than extending it (D-29), so "
                    "every lead left unsettled stays a lead and the plan has to say research "
                    "stopped because the cap was reached."
                ),
                detail={"day": day, "spent": total, "cap": cap, "topics": topics},
            )
        )
    return issues


def worker_result_issues(
    result: WorkerResult,
    references: dict[tuple[str, int], list[Any]],
    places_read: bool,
    places_path: Path | None,
    recorded: Mapping[str, Source] | None = None,
    register_path: Path | None = None,
) -> list[Issue]:
    """What the saved result says about itself that a reader has to know."""
    issues: list[Issue] = []
    register = recorded or {}
    known = {source.id for source in result.sources}
    issues.extend(_candidate_reference_issues(result, references, places_read, places_path))

    carried = sorted(
        {
            source_id
            for candidate in result.candidates
            for source_id in candidate.cited()
            if source_id not in known and source_id in register
        }
    )
    if carried:
        issues.append(
            Issue(
                code="worker_citation_resolved_from_the_run",
                severity="info",
                message=(
                    f"{len(carried)} cited source ids resolve against this run's own "
                    f"discovery register rather than the result itself: {', '.join(carried)}. "
                    "Each record is copied into the saved result verbatim, so the result "
                    "stays self-contained and the worker did not retype a register it was "
                    "handed a pointer to (D-41). A lead handed over is still a lead."
                ),
                detail={
                    "source_ids": carried,
                    "register": str(register_path),
                },
            )
        )

    dangling = sorted(
        {
            source_id
            for candidate in result.candidates
            for source_id in candidate.cited()
            if source_id not in known and source_id not in register
        }
    )
    if dangling:
        issues.append(
            Issue(
                code="worker_source_ids_resolve",
                severity="error",
                message=(
                    f"{len(dangling)} cited source ids resolve neither in this result nor "
                    f"in this run's own discovery register: {', '.join(dangling)}. A "
                    "citation pointing at nothing is worse than no citation."
                ),
                detail={"source_ids": dangling},
            )
        )

    unsourced = [candidate.name for candidate in result.candidates if not candidate.source_ids]
    if unsourced:
        issues.append(
            Issue(
                code="worker_candidate_without_source",
                severity="warning",
                message=(
                    f"{len(unsourced)} candidates carry no source, so nothing supports them. "
                    "The coordinator cannot put an unsupported candidate in a plan as a "
                    "researched claim."
                ),
                detail={"candidates": unsourced[:20], "total": len(unsourced)},
            )
        )

    if not result.candidates:
        issues.append(
            Issue(
                code="worker_found_nothing",
                severity="info",
                message=(
                    "This result holds no candidate. That is what the research returned, not "
                    "evidence that nothing is there, and the plan has to say which."
                ),
                detail={
                    "failed_research": len(result.failed_research),
                    "uncertainties": len(result.uncertainties),
                },
            )
        )
        if not result.failed_research and not result.uncertainties:
            issues.append(
                Issue(
                    code="worker_silent_about_finding_nothing",
                    severity="warning",
                    message=(
                        "The result holds no candidate and says nothing about why. A reader "
                        "cannot tell a search that failed from a search that was never run."
                    ),
                    detail={},
                )
            )

    return issues


def _candidate_reference_issues(
    result: WorkerResult,
    references: dict[tuple[str, int], list[Any]],
    places_read: bool,
    places_path: Path,
) -> list[Issue]:
    """Whether each candidate's reference is one the run holds, or none at all."""
    issues: list[Issue] = []
    identified = [candidate for candidate in result.candidates if candidate.osm_type is not None]

    if identified and not places_read:
        issues.append(
            Issue(
                code="worker_candidate_unverifiable_reference",
                severity="error",
                message=(
                    f"{len(identified)} candidates name a discovered place, and the places "
                    f"artifact at {places_path} could not be read. An unchecked reference is "
                    "not a reference: the merge would join these findings to nothing."
                ),
                detail={"places": str(places_path), "candidates": len(identified)},
            )
        )
    elif places_read:
        unknown = unknown_references(result, references)
        if unknown:
            issues.append(
                Issue(
                    code="worker_candidate_not_discovered",
                    severity="error",
                    message=(
                        f"{len(unknown)} candidates carry an OSM reference this run never "
                        f"discovered: {', '.join(unknown[:10])}. Null is how a worker says "
                        "discovery did not have a place, so a reference nothing holds is a "
                        "fabrication or a transcription fault."
                    ),
                    detail={"references": unknown[:20], "total": len(unknown)},
                )
            )

    positioned = [
        candidate.name
        for candidate in result.candidates
        if candidate.osm_type is None and candidate.at_km is not None
    ]
    if positioned:
        issues.append(
            Issue(
                code="worker_candidate_positioned_without_identity",
                severity="error",
                message=(
                    f"{len(positioned)} candidates carry a position along the route without "
                    f"an OSM reference: {', '.join(positioned[:10])}. The position would be a "
                    "figure the run never measured, and a candidate discovery did not "
                    "position comes back with at_km null."
                ),
                detail={"candidates": positioned[:20], "total": len(positioned)},
            )
        )

    unidentified = [candidate.name for candidate in result.candidates if candidate.osm_type is None]
    if unidentified:
        issues.append(
            Issue(
                code="worker_candidate_unpositioned",
                severity="warning",
                message=(
                    f"{len(unidentified)} candidates carry no OSM reference, so each is named "
                    "by this worker and has no position. That is the documented way to return "
                    "something discovery did not have; it is not a stop a day can be built on."
                ),
                detail={"candidates": unidentified[:20], "total": len(unidentified)},
            )
        )
    return issues


def allocated_by(
    plans: Sequence[ResearchPlan],
    results: Sequence[WorkerResult] = (),
    briefed_next: frozenset[str] = frozenset(),
    next_day: int | None = None,
) -> int:
    """What earlier research plans allocated, which a later plan's cap is left of (D-64).

    ``plans`` are one day's, the cap being the day's.

    A topic's quota counts once it may be spent. Code sees no delegation, only
    its two traces: a result answering the topic, and a later brief for its
    worker. So a topic counts unless a result recorded it as not delegated, or
    no result answered it and a later plan for the same day -- or
    ``briefed_next``, the workers the plan being saved for ``next_day``
    briefs -- briefed its worker again: a result for the replaced brief is
    refused (``worker_brief_mismatch``, ``standing_brief``), so its quota can
    be spent by nothing.
    """
    answered: dict[tuple[str, int], bool] = {}
    for result in results:
        if result.research_plan_version is not None and result.answers_topic():
            key = (result.worker, result.research_plan_version)
            answered[key] = answered.get(key, False) or result.delegated
    total = 0
    for plan in plans:
        if not plan.budgeted():
            continue
        later = set(briefed_next if next_day == plan.day else ()).union(
            topic.worker
            for other in plans
            if other.version > plan.version and other.day == plan.day
            for topic in other.topics
        )
        for topic in plan.topics:
            delegated = answered.get((topic.worker, plan.version))
            if delegated is False or (delegated is None and topic.worker in later):
                continue
            total += topic.retrieval_quota or 0
    return total


def standing_brief(
    named: str | None,
    briefs: Sequence[tuple[str, WorkerBrief]],
    plan_days: Mapping[int, int | None],
) -> tuple[str, WorkerBrief] | None:
    """The brief a worker's result is checked against: the one it names, while it stands.

    ``briefs`` are the worker's, oldest first, with their run paths;
    ``plan_days`` maps a research plan's version to its day. A brief stands
    until a later brief for the same worker comes from a plan for the same
    day: a plan for another topic, or for another day, replaces nothing, so a
    result answering it is checked against its own plan, not the run's newest
    (MD-3). A replaced brief gives way to the one that replaced it, which the
    result then fails to name (``worker_brief_mismatch``). A result naming no
    brief of the worker's is checked against the newest.
    """
    if not briefs:
        return None
    by_name = {Path(path).name: index for index, (path, _) in enumerate(briefs)}
    index = by_name.get(Path(named).name, len(briefs) - 1) if named else len(briefs) - 1
    day = plan_days.get(briefs[index][1].research_plan_version)
    for later in range(len(briefs) - 1, index, -1):
        if plan_days.get(briefs[later][1].research_plan_version) == day:
            return briefs[later]
    return briefs[index]


def review_worker_result(
    result: WorkerResult,
    *,
    references: dict[tuple[str, int], list[Any]],
    places_read: bool,
    places_path: Path | None,
    recorded: Mapping[str, Source],
    register_path: Path | None,
    plan: ResearchPlan | None,
    brief: WorkerBrief | None,
    brief_path: str | None,
    now: datetime | None = None,
    repaired: Sequence[Issue] = (),
) -> WorkerReview:
    """Every check ``save-worker-result`` runs, over values the command line read.

    ``brief`` is the one ``standing_brief`` chose and ``recorded`` the run's
    register with the prefetch records that brief names. The one duration a
    result carries is the gap since its brief was written, else since the
    plan: the tool's figure, replacing any the worker wrote, unknown with
    neither. ``repaired`` are the intake's issues, one per kind of repair it
    made to the worker's file (``worker_intake``), reported first.
    """
    topic = next(
        (t for t in (plan.topics if plan else []) if t.worker == result.worker),
        None,
    )
    mismatch = (
        result.brief is not None
        and brief_path is not None
        and Path(result.brief).name != Path(brief_path).name
    )
    carried = _carried_sources(result, recorded)
    began = brief.created_at if brief is not None else plan.created_at if plan else None
    elapsed: float | None = None
    if began is not None:
        gap = ((now or datetime.now(UTC)) - began).total_seconds()
        elapsed = gap if gap >= 0 else None
    result = result.model_copy(
        update={
            "elapsed_since_plan_s": elapsed,
            # Which plan this answers, the tool's figure like the elapsed time:
            # merge-research refuses a newest plan left unanswered (D-71).
            "research_plan_version": plan.version if plan is not None else None,
            "brief": brief_path,
        }
    )
    planned = [c.ref for c in brief.candidates] if brief is not None else None
    asked = {c.ref: list(c.claims) for c in brief.candidates} if brief is not None else None
    settled = (
        {c.ref: {p.answered for p in c.prefetched if p.answered} for c in brief.candidates}
        if brief is not None
        else {}
    )
    issues = [
        *repaired,
        *worker_result_issues(
            result, references, places_read, places_path, recorded, register_path
        ),
        *spend_issues(result, topic),
        *candidate_ref_issues(result, topic),
        *floor_issues(result, topic, planned),
        *claim_issues(result, topic, asked, settled),
        *_brief_issues(result, brief, brief_path, mismatch),
    ]
    if not result.delegated:
        issues.append(
            Issue(
                code="worker_result_claims_not_delegated",
                severity="error",
                message=(
                    "The result says no worker produced it. Only save-research-plan writes "
                    "that outcome, for a topic it gave no candidates (D-70); a result "
                    "arriving here came from a worker."
                ),
                detail={"worker": result.worker},
            )
        )
    saved = (
        result.model_copy(update={"sources": [*result.sources, *carried]}) if carried else result
    )
    return WorkerReview(
        result=result, saved=saved, carried=carried, topic=topic, planned=planned, issues=issues
    )


def _carried_sources(result: WorkerResult, recorded: Mapping[str, Source]) -> list[Source]:
    """The run's own records a citation in ``result`` resolves against.

    Only ids the result does not carry itself: a worker that recorded the
    query on its own terms keeps its own record, because its status is a
    statement about its own research -- ``conflicting`` where the mapped value
    lost to the operator -- and overwriting it with the register's would
    destroy exactly that.
    """
    known = {source.id for source in result.sources}
    cited = {
        source_id
        for candidate in result.candidates
        for source_id in candidate.cited()
        if source_id not in known
    }
    return [recorded[source_id] for source_id in sorted(cited) if source_id in recorded]


def _brief_issues(
    result: WorkerResult,
    brief: WorkerBrief | None,
    brief_relative: str | None,
    mismatch: bool,
) -> list[Issue]:
    """A result naming another brief is refused; a candidate the brief lacks is an addition."""
    if brief is None:
        return []
    issues: list[Issue] = []
    if mismatch:
        issues.append(
            Issue(
                code="worker_brief_mismatch",
                severity="error",
                message=(
                    f"The result names the brief {result.brief}, and {result.worker}'s brief "
                    f"for this research plan is {brief_relative}. A result answers the brief "
                    "it was given."
                ),
                detail={"named": result.brief, "brief": brief_relative},
            )
        )
    briefed = {c.ref for c in brief.candidates}
    added = sorted({c.ref() for c in result.candidates} - briefed)
    if added:
        issues.append(
            Issue(
                code="worker_candidate_not_in_brief",
                severity="warning",
                message=(
                    f"{len(added)} candidates are not the brief's, so they are additions the "
                    f"worker made: {', '.join(added[:10])}. Whether to keep one is the "
                    "planner's call."
                ),
                detail={"candidates": added[:20], "total": len(added)},
            )
        )
    return issues


def results_missing_issue(named: Collection[str], read: int) -> list[Issue]:
    """A merge naming results the run no longer holds: their spend cannot be listed."""
    if read >= len(named):
        return []
    return [
        Issue(
            code="research_results_missing",
            severity="warning",
            message=(
                f"{len(named) - read} of the {len(named)} results the merge names "
                "are not saved in the run, so their spend and failures are not listed."
            ),
            detail={"merged": sorted(named), "read": read},
        )
    ]
