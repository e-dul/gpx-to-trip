"""A worker result's review before it is saved: the brief it answers, the records it carries, its spend, its floor, its references, and every check on them."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.models.research import WorkerBrief, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research.merge import replaced_by, standing_version, unknown_references
from gpx_to_trip.research.merge_issues import claim_issues
from gpx_to_trip.types.research import WorkerReview
from gpx_to_trip.types.result import Issue
from gpx_to_trip.worker.spend import candidate_ref_issues, floor_issues, spend_issues

__all__ = [
    "allocated_by",
    "results_missing_issue",
    "review_worker_result",
    "standing_brief",
    "standing_briefs",
    "worker_result_issues",
]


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
    submitted: ResearchPlan | None = None,
) -> int:
    """What earlier research plans allocated, which a later plan's cap is left of (D-64).

    ``plans`` are one day's, the cap being the day's; ``submitted`` the plan
    being saved, read after them.

    A topic's quota counts once it may be spent. Code sees no delegation, only
    its two traces: a result answering the topic, and a later brief replacing
    it (``replaced_by``). So a topic counts unless a result recorded it as not
    delegated, or no result answered it and a later brief -- the submitted
    plan's among them -- replaced it: a result for the replaced brief is
    refused (``worker_brief_mismatch``), so its quota can be spent by nothing.
    """
    answered: dict[tuple[str, int], bool] = {}
    for result in results:
        if result.research_plan_version is not None and result.answers_topic():
            key = (result.worker, result.research_plan_version)
            answered[key] = answered.get(key, False) or result.delegated
    ordered = sorted(plans, key=lambda plan: plan.version)
    replaced = replaced_by([*ordered, *([submitted] if submitted is not None else [])])
    total = 0
    for plan in ordered:
        if not plan.budgeted():
            continue
        for topic in plan.topics:
            delegated = answered.get((topic.worker, plan.version))
            if delegated is False or (
                delegated is None and (plan.version, topic.worker) in replaced
            ):
                continue
            total += topic.retrieval_quota or 0
    return total


def standing_briefs(
    briefs: Sequence[tuple[str, WorkerBrief]], plans: Sequence[ResearchPlan]
) -> list[tuple[str, WorkerBrief]]:
    """The worker's briefs no later one replaced (``replaced_by``), oldest first, one a plan.

    ``briefs`` are the worker's, oldest first, with their run paths; a plan's
    brief written again is the newer.
    """
    replaced = replaced_by(sorted(plans, key=lambda plan: plan.version))
    by_plan = {brief.research_plan_version: (path, brief) for path, brief in briefs}
    return [pair for version, pair in by_plan.items() if (version, pair[1].worker) not in replaced]


def standing_brief(
    named: str | None,
    briefs: Sequence[tuple[str, WorkerBrief]],
    plans: Sequence[ResearchPlan],
) -> tuple[str, WorkerBrief] | None:
    """The brief a worker's result is checked against: the one it names, while it stands.

    ``briefs`` are the worker's, oldest first, with their run paths; ``plans``
    the run's. A named brief stands until a later one replaces it
    (``replaced_by``), so a result answering it is checked against its own
    plan, not the run's newest (MD-3). A replaced brief gives way to the one
    that replaced it, which the result then fails to name
    (``worker_brief_mismatch``). A result naming none of the worker's briefs is
    checked against the newest, followed the same way. A result naming no brief
    takes the worker's one standing brief, which the run determines (D-96);
    where two stand it is None, and the result is refused
    (``worker_brief_unnamed``, ``standing_briefs``).
    """
    if not briefs:
        return None
    if named is None:
        standing = standing_briefs(briefs, plans)
        return standing[0] if len(standing) == 1 else None
    by_name = {Path(path).name: index for index, (path, _) in enumerate(briefs)}
    path, brief = briefs[by_name.get(Path(named).name, len(briefs) - 1)]
    replaced = replaced_by(sorted(plans, key=lambda plan: plan.version))
    version = standing_version(brief.research_plan_version, brief.worker, replaced)
    return next(
        (pair for pair in reversed(briefs) if pair[1].research_plan_version == version),
        (path, brief),
    )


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
    unnamed: Sequence[tuple[str, int | None]] = (),
) -> WorkerReview:
    """Every check ``save-worker-result`` runs, over values the command line read.

    ``brief`` is the one ``standing_brief`` chose and ``recorded`` the run's
    register with the prefetch records that brief names. The one duration a
    result carries is the gap since its brief was written, else since the
    plan: the tool's figure, replacing any the worker wrote, unknown with
    neither. ``repaired`` are the intake's issues, one per kind of repair it
    made to the worker's file (``worker.intake``), reported first. ``unnamed``
    are the worker's standing briefs with their days where the result names
    none and more than one stands: it is refused (``standing_brief``).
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
            # merge-research names a standing brief left unanswered (D-71).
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
        *_unnamed_issues(result, unnamed),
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


def _unnamed_issues(
    result: WorkerResult, standing: Sequence[tuple[str, int | None]]
) -> list[Issue]:
    """A result naming no brief while two of its worker's stand: which it answers is the planner's."""
    if not standing:
        return []
    listed = "; ".join(f"{path} (day {day})" for path, day in standing)
    return [
        Issue(
            code="worker_brief_unnamed",
            severity="error",
            message=(
                f"The result names no brief, and {len(standing)} of {result.worker}'s briefs "
                f"stand: {listed}. Its dates and quota are its brief's, so it names the one "
                "it answers in brief."
            ),
            detail={"briefs": [{"path": path, "day": day} for path, day in standing]},
        )
    ]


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
