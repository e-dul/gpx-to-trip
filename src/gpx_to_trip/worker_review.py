"""A worker result's review before it is saved: the brief it answers, the records it carries, its spend, its floor, its references, and every check on them."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models.prefetch import Prefetch
from .models.research import ResearchPlan, ResearchTopic, WorkerBrief, WorkerResult
from .models.sources import Source
from .research_constants import CANDIDATE_FLOOR, REFUSAL_REASONS
from .research_merge import claim_issues, topic_for, unknown_references
from .result import Issue

__all__ = [
    "WorkerReview",
    "allocated_by",
    "answered_brief",
    "candidate_ref_issues",
    "candidate_spend",
    "floor_issues",
    "prefetch_state",
    "results_missing_issue",
    "review_worker_result",
    "spend_issues",
    "spend_report",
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
    reasons = {entry.candidate_ref: entry.reason for entry in result.not_researched}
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
    prefetched: Collection[str] = (),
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
      the counts -- a second retrieval anywhere beside a starved candidate --
      and, where the sources carry ``retrieved_at``, from their order. A failed
      search has no time, so it counts towards the floor and not the order.

    ``prefetched`` are the candidates the prefetch fetched a reference for: the
    prefetch is their one, so the worker's first retrieval on one is its
    second, and the floor is met without the quota (D-80).
    """
    if topic is None:
        return []
    rows = candidate_spend(result, topic, planned=planned)["per_candidate"]
    for row in rows:
        row["reached"] = row["retrievals"] + (1 if row["candidate_ref"] in prefetched else 0)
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
    out_of_order: list[dict[str, Any]] = []
    if starved and deepened:
        out_of_order.append({"deepened": deepened, "left_at_zero": starved})
    else:
        timed = sorted(
            (s for s in result.sources if s.retrieved_at is not None and s.candidate_refs),
            key=lambda s: s.retrieved_at,
        )
        reached: dict[str, int] = dict.fromkeys(prefetched, 1)
        for source in timed:
            for ref in source.candidate_refs:
                reached[ref] = reached.get(ref, 0) + 1
                waiting = sorted(r for r in owed if r not in reached)
                if reached[ref] > CANDIDATE_FLOOR and waiting:
                    out_of_order.append({"deepened": [ref], "before": waiting, "at": source.id})
            if out_of_order:
                break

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
                    f"{', '.join(out_of_order[0].get('left_at_zero') or out_of_order[0]['before'])} "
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
    """What each topic spent against its quota, and what that leaves of the cap.

    Two numbers rather than a sentence: "neither worker borrowed from the
    other" was prose while the spend lived in ``budget_note``, and it is a
    figure once each result reports its own.
    """
    # The run's cap is the first plan's: every later one was filled with what
    # the earlier ones left of it (D-64).
    cap = plans[0].retrieval_cap if plans else None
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
    reported = [row["spent"] for row in rows if row["spent"] is not None]
    unreported = [row["worker"] for row in rows if row["spent"] is None]
    total = sum(reported) if reported else None

    if unreported:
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
    elif cap is not None and total is not None and total >= cap:
        issues.append(
            Issue(
                code="research_cap_reached",
                severity="warning",
                message=(
                    f"The run spent {total} of its {cap} retrievals. Reaching "
                    "the cap ends research rather than extending it (D-29), so every lead "
                    "left unsettled stays a lead and the plan has to say research stopped "
                    "because the cap was reached."
                ),
                detail={"spent": total, "cap": cap, "topics": rows},
            )
        )
    return rows, issues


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


def allocated_by(plans: Sequence[ResearchPlan]) -> int:
    """What a run's budgeted research plans allocated, which a later plan's cap is left of (D-64)."""
    return sum(plan.allocated() for plan in plans if plan.budgeted())


def answered_brief(brief: WorkerBrief | None, plan: ResearchPlan | None) -> WorkerBrief | None:
    """The brief a result answers: the worker's newest, where the plan it is saved against
    emitted it (D-79); None otherwise."""
    if brief is None or plan is None:
        return None
    return brief if brief.research_plan_version == plan.version else None


@dataclass(frozen=True)
class WorkerReview:
    """A worker's result as it would be saved, and what the checks found.

    ``result`` carries the tool's figures (the elapsed time, the plan version,
    the brief); ``saved`` adds the run's own records its citations resolve
    against (``carried``), copied verbatim (D-17, D-41). ``refused`` is set by
    an error among ``issues``, and ``reason`` names the checks that refused it.
    """

    result: WorkerResult
    saved: WorkerResult
    carried: list[Source]
    topic: ResearchTopic | None
    planned: list[str] | None
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)

    @property
    def reason(self) -> str:
        reasons = [
            REFUSAL_REASONS.get(issue.code, issue.code)
            for issue in self.issues
            if issue.severity == "error"
        ]
        return "; ".join(dict.fromkeys(reasons))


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
) -> WorkerReview:
    """Every check ``save-worker-result`` runs, over values the command line read.

    ``brief`` is the one ``answered_brief`` accepted and ``recorded`` the run's
    register with the prefetch records that brief names. The one duration a
    result carries is the gap since its brief was written, else since the
    plan: the tool's figure, replacing any the worker wrote, unknown with
    neither.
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
    prefetched = {c.ref for c in brief.candidates if c.prefetched} if brief is not None else set()
    asked = {c.ref: list(c.claims) for c in brief.candidates} if brief is not None else None
    issues = [
        *worker_result_issues(
            result, references, places_read, places_path, recorded, register_path
        ),
        *spend_issues(result, topic),
        *candidate_ref_issues(result, topic),
        *floor_issues(result, topic, planned, prefetched),
        *claim_issues(
            result, topic, {**recorded, **{source.id: source for source in result.sources}}, asked
        ),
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


def prefetch_state(
    use_prefetch: bool,
    prefetch: Prefetch | None,
    prefetch_path: str | None,
    plan: ResearchPlan,
) -> tuple[str, list[Issue]]:
    """Whether a plan's briefs take the run's newest prefetch, and why not (D-79).

    It is used only when made from the ranking the plan selected from: a
    re-rank after it would otherwise hand over summaries of another candidate
    set. A prefetch still running in the background is not in the run yet,
    and reads as ``not_run``.
    """
    if not use_prefetch:
        return "off", []
    if prefetch is None:
        return "not_run", []
    if (prefetch.ranking, prefetch.ranking_version) != (plan.ranking, plan.ranking_version):
        return "other_ranking", [
            Issue(
                code="research_prefetch_other_ranking",
                severity="warning",
                message=(
                    f"The run's newest prefetch ({prefetch_path}) was made from "
                    f"{prefetch.ranking}, and this plan selected from {plan.ranking}, so its "
                    "summaries were left out of the briefs. Run prefetch-references on the "
                    "newest ranking and save the plan again to hand them over."
                ),
                detail={"prefetch": prefetch_path, "prefetch_ranking": prefetch.ranking},
            )
        ]
    return "used", []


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
