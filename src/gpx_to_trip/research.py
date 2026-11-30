"""The research plan: one run's retrieval budget distributed across topics.

The planner distributes and the worker researches. This module takes the
distribution a planner submitted, resolves its candidate lists against the
places the run discovered, and reports what is wrong with it -- the two checks
that make two workers safe rather than merely two:

- the quotas sum to no more than the cap, which is what makes A-17 enforceable
  for the first time: two workers in flight cannot read a shared counter, so
  pre-allocation is the only form the cap can take;
- no ``(osm_type, osm_id, claim)`` appears in two topics. The claim is part of
  the key on purpose. One object can legitimately match two categories, and a
  node that is both ``food`` and ``attraction`` raises two different questions
  -- is it worth the detour, and is it still open for resupply -- so two
  topics settling different aspects of one place is the normal case. What is
  forbidden is two topics buying the *same* claim about the same place, which
  is the one form that wastes a quota and the one form that can produce two
  answers nothing adjudicates.

Both sides of each check are recorded data, which is the test D-28 sets: the
quotas and the claim lists are in the submitted plan, the ids are in the run's
own ``places/places.json``, and no list of exceptions is needed.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import places, survey
from .models.ranking import Prefetch
from .models.research import (
    CLAIMS,
    DEFAULT_BUDGET_NAME,
    RESEARCH_BUDGETS,
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    ResearchBudget,
    ResearchCandidate,
    ResearchPlan,
    ResearchTopic,
    WorkerBrief,
    WorkerResult,
)
from .models.sources import Source
from .result import Issue
from .text import fold
from .weights import CANDIDATE_WEIGHTS

__all__ = [
    "BRIEF",
    "MERGED_CANDIDATES",
    "PREFETCH",
    "RANKING",
    "RESEARCH_PLAN",
    "WORKER_RESULT",
    "Merge",
    "ResearchPlanReview",
    "ResearchQuery",
    "Researched",
    "WorkerReview",
    "allocated_by",
    "answered_brief",
    "apply_budget",
    "candidate_cap",
    "candidate_ref_issues",
    "candidate_spend",
    "claim_counts",
    "claim_issues",
    "declined_issues",
    "fill_candidate_caps",
    "floor_issues",
    "label_for",
    "merge_claims",
    "merge_counts",
    "merge_worker_results",
    "newest_plans",
    "not_delegated_result",
    "place_reference",
    "prefetch_state",
    "query_research",
    "researched",
    "results_missing_issue",
    "review_research_plan",
    "review_worker_result",
    "spend_issues",
    "spend_report",
    "topic_for",
    "unanswered_topics",
    "unknown_references",
    "worker_result_issues",
]


@dataclass(frozen=True)
class ResearchPlanReview:
    """A research plan with its candidates resolved, and what is wrong with it."""

    plan: ResearchPlan
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        """Whether anything found makes the plan unsaveable."""
        return any(issue.severity == "error" for issue in self.issues)


def apply_budget(
    submitted: ResearchPlan, budget: ResearchBudget, allocated_before: int = 0
) -> tuple[ResearchPlan, list[Issue]]:
    """Fill the plan's figures from ``budget``, and say where each one came from.

    The cap and the quotas are the two numbers a planner would otherwise type,
    and a figure a model states is a figure nothing measured (D-04). So the
    budget is the source and the plan states nothing -- which is also what
    makes one flag enough to lower the whole thing for a test run.

    A figure the plan *does* state is kept rather than overwritten, and
    reported as an override: a run that raises its own cap has to be visible in
    the artifact. A worker the budget has no quota for is reported as an error
    and left unfilled, because a quota of zero is a topic that may spend
    nothing, which is a different plan from one whose budget forgot it.

    The cap is the run's, not the plan's (D-64): ``allocated_before`` is what
    the run's earlier research plans allocated, and a filled cap is what is
    left of the budget's after it. A filled quota is cut to what the topics
    before it left of that, so a second pass fits the run's cap or is refused.
    """
    issues: list[Issue] = []
    filled: list[str] = []
    stated: list[str] = []
    unbudgeted: list[str] = []

    update: dict[str, Any] = {}
    remaining = max(0, budget.retrieval_cap - allocated_before)
    if submitted.retrieval_cap is None:
        update["retrieval_cap"] = remaining
        update["cap_reason"] = budget.cap_reason + (
            f" Less the {allocated_before} this run's earlier research plans allocated."
            if allocated_before
            else ""
        )
        filled.append("retrieval_cap")
    else:
        stated.append("retrieval_cap")
        if submitted.cap_reason is None:
            update["cap_reason"] = budget.cap_reason

    left = update.get("retrieval_cap", submitted.retrieval_cap)
    left = left - sum(t.retrieval_quota or 0 for t in submitted.topics)
    cut: list[str] = []
    topics: list[ResearchTopic] = []
    for topic in submitted.topics:
        if topic.retrieval_quota is not None:
            stated.append(f"{topic.name}.retrieval_quota")
            topics.append(topic)
            continue
        quota = budget.quota_for(topic.worker)
        if quota is None:
            unbudgeted.append(f"{topic.name} ({topic.worker})")
            topics.append(topic)
            continue
        filled.append(f"{topic.name}.retrieval_quota")
        if quota > left:
            cut.append(f"{topic.name} {quota} -> {max(left, 0)}")
            quota = max(left, 0)
        left -= quota
        topics.append(topic.model_copy(update={"retrieval_quota": quota}))
    update["topics"] = topics

    plan = submitted.model_copy(update=update)

    if cut:
        exhausted = [t.name for t in topics if t.retrieval_quota == 0]
        issues.append(
            Issue(
                code="research_cap_exhausted" if exhausted else "research_quota_cut_to_cap",
                severity="error" if exhausted else "warning",
                message=(
                    f"This run's earlier research plans allocated {allocated_before} of the "
                    f"{budget.name} budget's {budget.retrieval_cap} retrievals, so the "
                    f"budget's quotas were cut to what is left: {', '.join(cut)}."
                    + (
                        f" {', '.join(exhausted)} would get none, which is a topic that may "
                        "spend nothing; the plan is refused rather than saved with it."
                        if exhausted
                        else ""
                    )
                ),
                detail={
                    "allocated_before": allocated_before,
                    "run_cap": budget.retrieval_cap,
                    "cut": cut,
                    "exhausted": exhausted,
                },
            )
        )

    if unbudgeted:
        issues.append(
            Issue(
                code="research_quota_unbudgeted",
                severity="error",
                message=(
                    f"The {budget.name} research budget has no quota for "
                    f"{', '.join(unbudgeted)}, and the plan states none. An unbudgeted topic "
                    "is a topic whose spend is unknown, not one allowed to spend nothing, so "
                    "it is refused rather than allocated zero. Add the worker to the budget "
                    "in models/research.py, or state the quota in the plan."
                ),
                detail={
                    "budget": budget.name,
                    "topics": unbudgeted,
                    "workers_budgeted": sorted(budget.worker_quotas),
                },
            )
        )

    issues.append(
        Issue(
            code="research_budget_applied",
            severity="info",
            message=(
                f"The {budget.name} research budget supplied {len(filled)} of this plan's "
                f"figures: {', '.join(filled) or 'none'}. "
                + (
                    f"The plan stated {', '.join(stated)} itself, which overrides the budget."
                    if stated
                    else "The plan stated none of them itself."
                )
            ),
            detail={
                "budget": budget.name,
                "cap": budget.retrieval_cap,
                "worker_quotas": dict(budget.worker_quotas),
                "filled": filled,
                "stated_by_plan": stated,
            },
        )
    )
    return plan, issues


# The floor is one retrieval per candidate, spent on every candidate before
# any candidate's second (D-77); a stage-3 prefetched
# summary meets it without the quota.
CANDIDATE_FLOOR = 1
CANDIDATE_CAP_REASON = (
    "max(2, 2 x ceil(quota / candidates)): a starting figure (owner, 2026-11-17), so one "
    "candidate cannot take the topic's quota once every candidate has had its one."
)


def candidate_cap(quota: int, candidates: int) -> int:
    """X, the most retrievals one candidate may take: ``max(2, 2 x ceil(quota / candidates))``."""
    return max(2, 2 * math.ceil(quota / candidates))


def fill_candidate_caps(plan: ResearchPlan) -> tuple[ResearchPlan, list[Issue]]:
    """Fill each topic's per-candidate cap, and refuse what the floor cannot hold.

    D-36's quota bounds a topic and nothing inside it, so one candidate took
    the budget and starved the rest in every run measured before D-77. A topic
    with more candidates than retrievals cannot give each one, so it is
    refused: ranking and cutting the list is what comes before the deep pass.
    A cap the plan states itself overrides the figure and must say why, as an
    overridden run cap does; one with no reason is refused.
    """
    issues: list[Issue] = []
    over: list[dict[str, Any]] = []
    unexplained: list[str] = []
    stated: list[str] = []
    topics: list[ResearchTopic] = []
    for topic in plan.topics:
        quota, count = topic.retrieval_quota, len(topic.candidates)
        if quota is not None and count > quota * CANDIDATE_FLOOR:
            over.append({"topic": topic.name, "candidates": count, "quota": quota})
        if topic.candidate_cap is not None:
            stated.append(topic.name)
            if topic.candidate_cap_reason is None:
                unexplained.append(topic.name)
            topics.append(topic)
        elif quota is None or count == 0:
            topics.append(topic)
        else:
            topics.append(
                topic.model_copy(
                    update={
                        "candidate_cap": candidate_cap(quota, count),
                        "candidate_cap_reason": CANDIDATE_CAP_REASON,
                    }
                )
            )
    plan = plan.model_copy(update={"topics": topics})

    if over:
        listed = ", ".join(f"{o['topic']} lists {o['candidates']}" for o in over)
        issues.append(
            Issue(
                code="research_candidates_over_quota",
                severity="error",
                message=(
                    f"{listed} candidates against fewer retrievals, so not every candidate "
                    "can have its one. Cut the list to what the quota covers, stating in "
                    "each kept candidate's note why it was kept."
                ),
                detail={"topics": over, "floor": CANDIDATE_FLOOR},
            )
        )
    if unexplained:
        issues.append(
            Issue(
                code="research_candidate_cap_unexplained",
                severity="error",
                message=(
                    f"{', '.join(unexplained)} states its own candidate_cap without "
                    "candidate_cap_reason. An override has to say why, or the run cannot "
                    "tell it from a typo."
                ),
                detail={"topics": unexplained},
            )
        )
    elif stated:
        issues.append(
            Issue(
                code="research_candidate_cap_stated",
                severity="info",
                message=(
                    f"{', '.join(stated)} states its own candidate_cap, which overrides "
                    f"{CANDIDATE_CAP_REASON.split(':')[0]}."
                ),
                detail={
                    "topics": {
                        t.name: [t.candidate_cap, t.candidate_cap_reason]
                        for t in topics
                        if t.name in stated
                    }
                },
            )
        )
    return plan, issues


def review_research_plan(
    submitted: ResearchPlan,
    discovered: Sequence[places.Place],
    budget: ResearchBudget | None = None,
    allocated_before: int = 0,
) -> ResearchPlanReview:
    """Resolve the plan against ``discovered``, apply a budget, and check it.

    ``allocated_before`` is what the run's earlier research plans allocated:
    the budget's cap is the run's (D-64).

    ``discovered`` is the run's own places artifact, read by the caller so this
    module stays off the filesystem. ``budget`` is the named set of figures the
    plan's unstated cap and quotas are filled from; the default budget is used
    when the caller names none.
    """
    by_reference: dict[tuple[str, int], list[places.Place]] = {}
    for place in discovered:
        by_reference.setdefault((place.osm_type, place.osm_id), []).append(place)

    issues: list[Issue] = []
    missing: list[str] = []
    topics: list[ResearchTopic] = []
    for topic in submitted.topics:
        resolved: list[ResearchCandidate] = []
        for candidate in topic.candidates:
            found = by_reference.get((candidate.osm_type, candidate.osm_id))
            if not found:
                missing.append(f"{topic.name}: {candidate.osm_type}/{candidate.osm_id}")
                resolved.append(candidate)
                continue
            resolved.append(_resolved(candidate, found))
        topics.append(topic.model_copy(update={"candidates": resolved}))

    plan = submitted.model_copy(update={"topics": topics})
    plan, budget_issues = apply_budget(
        plan,
        budget if budget is not None else RESEARCH_BUDGETS[DEFAULT_BUDGET_NAME],
        allocated_before,
    )
    issues.extend(budget_issues)
    plan, cap_issues = fill_candidate_caps(plan)
    issues.extend(cap_issues)

    if missing:
        issues.append(
            Issue(
                code="research_candidate_not_discovered",
                severity="error",
                message=(
                    f"{len(missing)} candidates carry an OSM reference this run never "
                    f"discovered: {', '.join(missing[:10])}. A reference nothing in the run "
                    "holds is a fabrication or a transcription fault, and both are worse in "
                    "a plan than in a refusal."
                ),
                detail={"candidates": missing[:20], "total": len(missing)},
            )
        )

    issues.extend(_cap_issues(plan))
    issues.extend(_worker_issues(plan))
    issues.extend(_claim_issues(plan))
    issues.extend(_span_issues(plan))
    return ResearchPlanReview(plan=plan, issues=issues)


def _resolved(candidate: ResearchCandidate, found: Sequence[places.Place]) -> ResearchCandidate:
    """The candidate as discovery holds it: its name, categories and position.

    The label comes from the place rather than from the planner, which is what
    stops a retyped or folded name from reaching a plan at all. One object may
    have matched several categories; the label is taken from the first by name
    so that it does not depend on the order the artifact happens to list them.
    """
    first = min(found, key=lambda place: place.category)
    return candidate.model_copy(
        update={
            "name": label_for(found),
            "categories": sorted({place.category for place in found}),
            "at_km": first.at_km,
            "offset_m": first.offset_m,
        }
    )


def label_for(found: Sequence[places.Place]) -> str:
    """How discovery names this object: its own name, or what its tags say it is.

    One object may have matched several categories; the label is taken from the
    first by name so that it does not depend on the order the artifact happens
    to list them.
    """
    first = min(found, key=lambda place: place.category)
    category = places.CATEGORIES.get(first.category)
    if category is not None:
        return survey.place_label(first, category)
    # A category this build no longer defines. The place is still what the run
    # found, so it keeps its own name rather than being dropped.
    return first.name or f"Unnamed {first.category} (OSM {first.osm_type}/{first.osm_id})"


def _cap_issues(plan: ResearchPlan) -> list[Issue]:
    """What the quotas say against the cap, whether or not they exceed it.

    Silent when a figure is still unfilled: ``apply_budget`` has already
    refused that plan, and an arithmetic report built on an unknown quota
    would be the zero-default it refused.
    """
    if not plan.budgeted():
        return []
    allocated = plan.allocated()
    quotas = {topic.name: topic.retrieval_quota for topic in plan.topics}
    if allocated > plan.retrieval_cap:
        return [
            Issue(
                code="research_quota_over_cap",
                severity="error",
                message=(
                    f"The topics allocate {allocated} retrievals against a cap of "
                    f"{plan.retrieval_cap}. {plan.cap_reason} Two workers in flight cannot "
                    "read a shared counter, so a distribution over the cap is a cap that "
                    "would not hold."
                ),
                detail={
                    "allocated": allocated,
                    "cap": plan.retrieval_cap,
                    "quotas": quotas,
                },
            )
        ]
    return [
        Issue(
            code="research_cap_headroom",
            severity="info",
            message=(
                f"The topics allocate {allocated} of {plan.retrieval_cap} retrievals, "
                f"leaving {plan.retrieval_cap - allocated} unallocated. The cap is not a "
                "target: what it binds here is only what these quotas already say."
            ),
            detail={
                "allocated": allocated,
                "cap": plan.retrieval_cap,
                "unallocated": plan.retrieval_cap - allocated,
                "quotas": quotas,
            },
        )
    ]


def _worker_issues(plan: ResearchPlan) -> list[Issue]:
    """Two topics must be separable in the run, by name and by worker."""
    issues: list[Issue] = []
    repeated_names = sorted(
        name for name, count in Counter(topic.name for topic in plan.topics).items() if count > 1
    )
    if repeated_names:
        issues.append(
            Issue(
                code="research_topic_names_not_distinct",
                severity="error",
                message=(
                    f"Two topics are called {', '.join(repeated_names)}. A topic is referred "
                    "to by its name, in the brief and in what comes back, so two of one name "
                    "cannot be told apart."
                ),
                detail={"names": repeated_names},
            )
        )

    repeated_workers = sorted(
        worker
        for worker, count in Counter(topic.worker for topic in plan.topics).items()
        if count > 1
    )
    if repeated_workers:
        issues.append(
            Issue(
                code="research_topic_workers_not_distinct",
                severity="error",
                message=(
                    f"{', '.join(repeated_workers)} owns more than one topic. "
                    "save-worker-result derives a result's path from the worker's own name, "
                    "so the results of two topics one worker owns would not be attributable "
                    "to the topic that asked for them."
                ),
                detail={"workers": repeated_workers},
            )
        )
    return issues


def _claim_issues(plan: ResearchPlan) -> list[Issue]:
    """No two topics buy the same claim about the same place, and none twice."""
    issues: list[Issue] = []
    owners: dict[tuple[str, int, str], list[str]] = {}
    within: Counter[tuple[str, str, int]] = Counter()
    for topic in plan.topics:
        for candidate in topic.candidates:
            within[(topic.name, candidate.osm_type, candidate.osm_id)] += 1
            for claim in topic.claims:
                key = (candidate.osm_type, candidate.osm_id, claim)
                owners.setdefault(key, []).append(topic.name)

    overlapping = [
        {
            "osm_type": osm_type,
            "osm_id": osm_id,
            "claim": claim,
            "topics": sorted(set(names)),
        }
        for (osm_type, osm_id, claim), names in sorted(owners.items())
        if len(set(names)) > 1
    ]
    if overlapping:
        issues.append(
            Issue(
                code="research_claim_in_two_topics",
                severity="error",
                message=(
                    f"{len(overlapping)} place-and-claim pairs are in two topics, the first "
                    f"being {overlapping[0]['osm_type']}/{overlapping[0]['osm_id']} for "
                    f"{overlapping[0]['claim']!r}. Two topics may settle different claims "
                    "about one place; both buying the same claim spends two quotas on one "
                    "answer and leaves two answers nothing adjudicates."
                ),
                detail={"pairs": overlapping[:20], "total": len(overlapping)},
            )
        )

    listed_twice = sorted(
        f"{topic}: {osm_type}/{osm_id}"
        for (topic, osm_type, osm_id), count in within.items()
        if count > 1
    )
    if listed_twice:
        issues.append(
            Issue(
                code="research_candidate_listed_twice",
                severity="error",
                message=(
                    f"{len(listed_twice)} candidates appear twice in one topic: "
                    f"{', '.join(listed_twice[:10])}. A quota spent twice on one place is "
                    "a quota the topic does not have."
                ),
                detail={"candidates": listed_twice[:20], "total": len(listed_twice)},
            )
        )
    return issues


def _span_issues(plan: ResearchPlan) -> list[Issue]:
    """A candidate outside the span the plan states for the day.

    A warning rather than a refusal: the position comes from the run's own
    discovery pass and the span is the figure a planner typed, so the one in
    doubt is the span. It is reported because a candidate the day never rides
    past is a quota spent on nothing.
    """
    outside = [
        {
            "topic": topic.name,
            "osm_type": candidate.osm_type,
            "osm_id": candidate.osm_id,
            "at_km": candidate.at_km,
        }
        for topic in plan.topics
        for candidate in topic.candidates
        if candidate.at_km is not None and not (plan.from_km <= candidate.at_km <= plan.to_km)
    ]
    if not outside:
        return []
    return [
        Issue(
            code="research_candidate_outside_span",
            severity="warning",
            message=(
                f"{len(outside)} candidates sit outside km {plan.from_km:.1f}-"
                f"{plan.to_km:.1f}, the span this plan states for day {plan.day}. Either the "
                "span is wrong or the day does not ride past them."
            ),
            detail={"candidates": outside[:20], "total": len(outside)},
        )
    ]


def declined_issues(
    plan: ResearchPlan, declined: Sequence[str], request_path: str | None
) -> list[Issue]:
    """Refuse a plan carrying a place the rider declined (D-67).

    A declined place is the request's, kept across plan versions, so a later
    plan cannot bring it back by forgetting a note: a rider who changed their
    mind says so in a new request version.
    """
    refused = set(declined)
    carried = [
        {"topic": topic.name, "candidate_ref": candidate.ref(), "name": candidate.name}
        for topic in plan.topics
        for candidate in topic.candidates
        if candidate.ref() in refused
    ]
    if not carried:
        return []
    return [
        Issue(
            code="research_plan_declined_place",
            severity="error",
            message=(
                f"The plan carries {len(carried)} place(s) the rider declined in "
                f"{request_path or 'the request'}: "
                + ", ".join(c["name"] or c["candidate_ref"] for c in carried)
                + ". Take them out, or record the rider taking the decline back in a new "
                "request version."
            ),
            detail={"request_record": request_path, "candidates": carried},
        )
    ]


def _water_figure(water: Mapping[str, Any]) -> str:
    """The pass's water row as a figure: its sources, its gap, what was not searched."""
    gap = water.get("longest_gap")
    figure = f"water: from {', '.join(water.get('answered_from') or []) or 'nothing'}" + (
        f", longest gap km {gap['from_km']}-{gap['to_km']} ({gap['length_km']} km)" if gap else ""
    )
    if water.get("water_points") == "not_searched":
        figure += ", water points not searched"
    return figure


def not_delegated_result(
    topic: ResearchTopic,
    plan: ResearchPlan,
    categories: Mapping[str, Mapping[str, Any]],
    water: Mapping[str, Any] | None = None,
) -> WorkerResult:
    """The outcome of a topic the plan gave no candidates, written without a worker.

    The closest existing type is a ``WorkerResult`` a worker returns empty, and
    it cannot hold the invariant this exists for: **nothing was looked for**,
    as against a worker that looked and found nothing (procedure §5, *Done
    when*). So it carries ``delegated: false``, spends nothing, and states the
    planner's reason from the plan's ``notes`` beside the gap figures that
    reason rests on, read from the discovery pass rather than retyped (D-70).
    """
    figures = []
    for name, summary in sorted(categories.items()):
        if summary.get("status") == "not_searched":
            figures.append(f"{name}: not searched")
            continue
        if name == "water" and water is not None:
            # Water points have no gap of their own; the water row has it.
            figures.append(_water_figure(water))
            continue
        gap = summary.get("longest_gap")
        if not gap:
            figures.append(f"{name}: {summary.get('found')} found, no gap measured")
            continue
        covered = ", ".join(
            f"{entry['category']} {entry['count']}"
            for entry in summary.get("longest_gap_covered_by") or []
        )
        figures.append(
            f"{name}: longest gap km {gap['from_km']}-{gap['to_km']} ({gap['length_km']} km)"
            + (f", inside it {covered}" if covered else ", nothing else found inside it")
        )
    reason = plan.notes or "The plan states no reason."
    # A places file without per-category figures says so: unknown, not an
    # empty list that reads as a sentence cut short.
    rests_on = (
        "The discovery figures it rests on: " + "; ".join(figures) + "."
        if figures
        else "The discovery pass recorded no per-category figures, so what it rests on is unknown."
    )
    return WorkerResult(
        worker=topic.worker,
        task=(
            f"{topic.name} topic of research plan {plan.version}: no candidates, so no worker "
            "was delegated"
        ),
        retrievals_spent=0,
        research_plan_version=plan.version,
        delegated=False,
        budget_note=(
            f"Not delegated; 0 of {topic.retrieval_quota} retrievals spent. The planner's "
            f"reason, from the research plan: {reason} {rests_on}"
        ),
    )


def assign(plan: ResearchPlan, run_id: str, version: int) -> ResearchPlan:
    """Stamp the plan with where and when it was saved.

    Assigned here rather than taken from the submission, for the reason a
    plan's version is: a revision must not overwrite what it revises.
    """
    return plan.model_copy(
        update={"run_id": run_id, "version": version, "created_at": datetime.now(UTC)}
    )


def place_reference(
    discovered: Sequence[places.Place],
) -> dict[tuple[str, int], list[places.Place]]:
    """The discovered places by OSM reference, which is what a finding joins on."""
    by_reference: dict[tuple[str, int], list[places.Place]] = {}
    for place in discovered:
        by_reference.setdefault((place.osm_type, place.osm_id), []).append(place)
    return by_reference


@dataclass(frozen=True)
class Researched:
    """Which places a run's research settled something about, and which it did not.

    The weight component is keyed on the OSM reference alone, for the reason
    the merge is (D-37). ``without_a_source`` is kept because it is the
    interesting negative: a finding that cites nothing established nothing a
    reader can check (D-17, D-29), so it earns no weight, and a run where that
    is most of the findings should be able to see it rather than wonder why
    research changed no ordering.
    """

    references: frozenset[tuple[str, int]]
    names: dict[tuple[str, int], str]
    without_a_source: list[str]
    # Per reference, every source id its findings cite, so a stop that takes
    # the place cites what research established about it (D-64).
    source_ids: dict[tuple[str, int], list[str]] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.references)

    @classmethod
    def empty(cls) -> Researched:
        """What a run that has not researched anything weighs with."""
        return cls(references=frozenset(), names={}, without_a_source=[])

    def to_dict(self, path: Path | None = None) -> dict[str, Any]:
        """What the response says about the research a weight read."""
        return {
            "merged_candidates": None if path is None else str(path),
            "counted": sorted(f"{osm_type}/{osm_id}" for osm_type, osm_id in self.references),
            "names": [self.names[key] for key in sorted(self.names)],
            "findings_without_a_source": self.without_a_source,
            "weight": CANDIDATE_WEIGHTS["researched"],
            "basis": (
                "A candidate a worker settled something about, citing a source, carries one "
                "more weight component. It orders the candidates inside the reach budget "
                "and buys no reach (D-87). It says research happened, never that research "
                "was favourable: what a finding means is the coordinator's judgement."
            ),
        }


# The kinds of the research documents, as their manifest rows name them. A
# reader finds them through the rows rather than a glob over ``workers/``, which
# also holds the contract and anything an agent drops there (D-22): the
# agent's ``research-plan-draft.json`` crashed ``save-research-plan`` twice
# while the plans were counted off the directory.
RESEARCH_PLAN = "research-plan"
WORKER_RESULT = "worker-result"
MERGED_CANDIDATES = "merged-candidates"
# The funnel's documents before a plan, and the brief a plan emits per topic
# (D-78–D-80): ``places/ranking-v<N>``, ``workers/prefetch-<NNN>`` and
# ``workers/brief-<worker>-v<N>``.
RANKING = "ranking"
PREFETCH = "prefetch"
BRIEF = "brief"


def newest_plans(plans: Sequence[ResearchPlan]) -> list[ResearchPlan]:
    """The newest research plan of each day, in day order.

    Not every plan: one superseded unanswered by a later plan of its day is
    not owed an answer, since the later one redistributed its research.
    """
    newest: dict[int, ResearchPlan] = {}
    for plan in plans:
        held = newest.get(plan.day)
        if held is None or (plan.version or 0) >= (held.version or 0):
            newest[plan.day] = plan
    return [newest[day] for day in sorted(newest)]


def unanswered_topics(
    results: Sequence[WorkerResult], plans: Sequence[ResearchPlan]
) -> list[Issue]:
    """The topics of each day's newest plan no saved result answers (D-71).

    A result answers a topic when it carries the topic's worker and the plan's
    version, which ``save-worker-result`` stamps. A result from an earlier plan
    by the same worker does not answer it, however its places overlap: that is
    how a refused pass-2 result went unnoticed in a recorded run, the merge
    joining pass 1's result in its place. Research across plans is still merged
    whole (D-64); only the newest plan of each day has to be answered in full.

    Unanswered is no saved result, never a fact not found: a result whose
    every claim is ``not_found``, an empty one and a topic not delegated (D-70)
    each answer it, so what is unavailable never fails and the run can always
    mend a refusal. No claim's status is read here.
    """
    answered = {(result.worker, result.research_plan_version) for result in results}
    return [
        Issue(
            code="research_topic_unanswered",
            severity="error",
            message=(
                f"The {topic.name} topic of research plan {plan.version} (day {plan.day}) has "
                f"no saved result from {topic.worker}. Save its result with "
                "save-worker-result; a refused result is repaired and saved again, a worker "
                "that found nothing saves an empty result naming why."
            ),
            detail={
                "topic": topic.name,
                "worker": topic.worker,
                "research_plan": plan.version,
                "day": plan.day,
            },
        )
        for plan in newest_plans(plans)
        for topic in plan.topics
        if (topic.worker, plan.version) not in answered
    ]


def researched(merged: MergedCandidates) -> Researched:
    """The references whose findings cite a source, from a merged-candidates file.

    A candidate counts when a worker answered a claim about it citing at
    least one source id; the ids are those claims' (``settled``), never one
    cited beside them, which settled nothing about the place (D-64). Not every candidate in the file: one with no OSM
    reference cannot be joined to a discovered place, and one whose findings
    cite nothing is a claim with no record behind it.

    What a finding *says* is deliberately not read here. "Established something
    about this place" is as far as deterministic code can go -- a worker's note
    that a fort is an unschedulable ruin and one that it opens at nine are both
    findings, and telling them apart is judgement, which is the coordinator's
    (D-28). So this weight says research happened, never that it was
    favourable, and the plan carries the finding beside the stop that took it.
    """
    references: set[tuple[str, int]] = set()
    names: dict[tuple[str, int], str] = {}
    cited: dict[tuple[str, int], list[str]] = {}
    without_a_source: list[str] = []
    for candidate in merged.candidates:
        if candidate.osm_type is None or candidate.osm_id is None:
            continue
        key = (candidate.osm_type, candidate.osm_id)
        if any(finding.settled() for finding in candidate.findings):
            references.add(key)
            names[key] = candidate.name
            cited[key] = sorted({i for finding in candidate.findings for i in finding.settled()})
        elif candidate.findings:
            without_a_source.append(candidate.name)
    return Researched(
        references=frozenset(references),
        names=names,
        without_a_source=sorted(without_a_source),
        source_ids=cited,
    )


def unknown_references(
    result: WorkerResult, by_reference: Mapping[tuple[str, int], Sequence[places.Place]]
) -> list[str]:
    """References in ``result`` that nothing in the run holds."""
    return sorted(
        {
            f"{candidate.osm_type}/{candidate.osm_id}"
            for candidate in result.candidates
            if candidate.osm_type is not None
            and candidate.osm_id is not None
            and (candidate.osm_type, candidate.osm_id) not in by_reference
        }
    )


@dataclass(frozen=True)
class Merge:
    """Every worker's findings joined on the places the run discovered."""

    candidates: list[MergedCandidate]
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)


def topic_for(result: WorkerResult, plans: Sequence[ResearchPlan]) -> ResearchTopic | None:
    """The topic a result answered, among every research plan of the run (D-64).

    A result ``save-worker-result`` stamped names its plan (D-71), and the join
    is then exact: the worker's topic in that plan. A recorded run
    showed why the stamp is needed -- a place shortlisted in pass 1 and asked
    for again in pass 2 sits in both topics, the candidate join below was
    ambiguous, and pass 2's findings merged with no claims.

    An unstamped result joins by the worker and, where one worker owns topics
    in several plans, the candidates: the topic whose candidate list holds
    every place the result returned. Newest first, so a run with one plan joins
    exactly as before. Ambiguous is None, never a guess.
    """
    if result.research_plan_version is not None:
        stamped = [
            t
            for plan in plans
            if plan.version == result.research_plan_version
            for t in plan.topics
            if t.worker == result.worker
        ]
        return stamped[0] if len(stamped) == 1 else None
    owned = [t for plan in reversed(plans) for t in plan.topics if t.worker == result.worker]
    if len(owned) <= 1:
        return owned[0] if owned else None
    returned = {
        (c.osm_type, c.osm_id) for c in result.candidates if c.osm_type and c.osm_id is not None
    }
    holding = [t for t in owned if returned <= {(c.osm_type, c.osm_id) for c in t.candidates}]
    return holding[0] if returned and len(holding) == 1 else None


def merge_worker_results(
    results: Sequence[WorkerResult],
    plans: Sequence[ResearchPlan],
    discovered: Sequence[places.Place],
) -> Merge:
    """One candidate per OSM reference, with each worker's findings kept apart.

    The merge is where two results become one list, so it is also where a
    worker's spelling stops: a merged candidate's name, categories and position
    come from the places artifact. What each worker was asked is attributed
    from the research plan's topics, joined to the result by the worker's own
    name -- the same join ``save-worker-result`` uses for the result's path.

    A candidate no worker could identify is kept rather than dropped. It is the
    deliberate path for something discovery never positioned, and dropping it
    would lose a finding the run paid for.
    """
    by_reference = place_reference(discovered)

    merged: dict[tuple[str, int], MergedCandidate] = {}
    unidentified: list[MergedCandidate] = []
    issues: list[Issue] = []
    missing: list[str] = []
    workers_without_topic: list[str] = []

    for result in results:
        topic = topic_for(result, plans)
        if plans and topic is None:
            workers_without_topic.append(result.worker)
        for candidate in result.candidates:
            finding = CandidateFinding(
                worker=result.worker,
                task=result.task,
                topic=topic.name if topic else None,
                research_plan_version=result.research_plan_version,
                asked=list(topic.claims) if topic else [],
                claims=dict(candidate.claims),
                name_as_returned=candidate.name,
                kind=candidate.kind,
                source_ids=list(candidate.source_ids),
                notes=candidate.notes,
                uncertainty=candidate.uncertainty,
            )
            if candidate.osm_type is None or candidate.osm_id is None:
                unidentified.append(
                    MergedCandidate(
                        name=candidate.name,
                        name_from="worker",
                        source_ids=finding.cited(),
                        claims=merge_claims([finding]),
                        findings=[finding],
                    )
                )
                continue

            key = (candidate.osm_type, candidate.osm_id)
            found = by_reference.get(key)
            if not found:
                missing.append(f"{result.worker}: {candidate.osm_type}/{candidate.osm_id}")
                continue

            existing = merged.get(key)
            if existing is None:
                merged[key] = _merged_from(candidate.osm_type, candidate.osm_id, found, finding)
            else:
                findings = _newest_first([*existing.findings, finding])
                merged[key] = existing.model_copy(
                    update={
                        "source_ids": _union(existing.source_ids, finding.cited()),
                        "claims": merge_claims(findings),
                        "findings": findings,
                    }
                )

    if missing:
        issues.append(
            Issue(
                code="merged_candidate_not_discovered",
                severity="error",
                message=(
                    f"{len(missing)} candidates carry an OSM reference this run never "
                    f"discovered: {', '.join(missing[:10])}. save-worker-result refuses such "
                    "a candidate, so a result holding one was written some other way and the "
                    "merge cannot say what place it means."
                ),
                detail={"candidates": missing[:20], "total": len(missing)},
            )
        )

    ordered = sorted(
        merged.values(), key=lambda candidate: (candidate.at_km or 0.0, candidate.osm_id or 0)
    )
    candidates = [*ordered, *unidentified]

    issues.extend(_merge_issues(candidates, plans, workers_without_topic, unidentified))
    return Merge(candidates=candidates, issues=issues)


def _merged_from(
    osm_type: str, osm_id: int, found: Sequence[places.Place], finding: CandidateFinding
) -> MergedCandidate:
    """A merged candidate named and positioned by discovery, not by the worker."""
    first = min(found, key=lambda place: place.category)
    return MergedCandidate(
        osm_type=osm_type,
        osm_id=osm_id,
        name=label_for(found),
        name_from="discovery",
        categories=sorted({place.category for place in found}),
        at_km=first.at_km,
        offset_m=first.offset_m,
        source_ids=finding.cited(),
        claims=merge_claims([finding]),
        findings=[finding],
    )


def _newest_first(findings: Sequence[CandidateFinding]) -> list[CandidateFinding]:
    """The findings with the newest research plan's first, otherwise in the order read.

    Two findings on one claim about one place differ between passes, since two
    topics may not buy one claim (``_claim_issues``), so the newer pass is what
    a reader meets first. A finding with no plan version sorts last.
    """
    return sorted(findings, key=lambda f: -(f.research_plan_version or 0))


# Statuses that say something about the place. ``not_found`` says only that a
# worker found nothing, which is not nothing there, so it gives way to them.
_ASSERTING = ("lead", "confirmed", "contradicted", "not_applicable")


def merge_claims(findings: Sequence[CandidateFinding]) -> dict[str, ClaimFinding]:
    """Each claim the findings answer, merged without picking between them.

    Per claim: ``not_found`` gives way to any status that asserts something.
    Among those, findings agreeing on the value are one claim, at
    ``confirmed`` where one of them confirmed it and ``lead`` otherwise -- a
    lead a later pass confirmed is the staged path, not a disagreement. Any
    other difference, in status or in value, is ``contradicted`` with no
    value: each finding keeps its own, and choosing one would make the plan's
    figure a guess its findings contradict (D-76).
    Every source any finding cites for the claim is carried.
    """
    answered: dict[str, list[ClaimFinding]] = {}
    for finding in findings:
        for claim, found in finding.claims.items():
            answered.setdefault(claim, []).append(found)

    merged: dict[str, ClaimFinding] = {}
    for claim, found in answered.items():
        sources: list[str] = []
        for entry in found:
            sources = _union(sources, entry.source_ids)
        asserting = [entry for entry in found if entry.status in _ASSERTING]
        if not asserting:
            merged[claim] = ClaimFinding(status="not_found", source_ids=sources)
            continue
        statuses = {entry.status for entry in asserting}
        values = {_comparable(entry.value) for entry in asserting}
        if len(values) == 1 and (statuses <= {"lead", "confirmed"} or len(statuses) == 1):
            status = "confirmed" if "confirmed" in statuses else statuses.pop()
            merged[claim] = ClaimFinding(
                status=status, source_ids=sources, value=asserting[0].value
            )
        else:
            merged[claim] = ClaimFinding(status="contradicted", source_ids=sources)
    return merged


def _comparable(value: Any) -> Any:
    """A claim's value in the form two findings are compared in.

    Case, diacritics and spacing are not a disagreement (``text.fold``), and
    the order a worker listed the forms of visit in is not either.
    """
    if isinstance(value, str):
        return fold(value)
    if isinstance(value, list):
        return frozenset(fold(item) for item in value)
    return value


def _union(first: Sequence[str], second: Sequence[str]) -> list[str]:
    """Both lists, in order, without repeating an id."""
    seen: list[str] = list(first)
    seen.extend(entry for entry in second if entry not in seen)
    return seen


def claim_counts(candidates: Sequence[MergedCandidate]) -> dict[str, dict[str, int]]:
    """Per claim, how many merged candidates stand at each status, ``unasked`` left out.

    What the merge says about its claims in figures, so a lead is reported as
    a lead and not folded into "researched": a reader sees at once how much of
    what was asked came back confirmed.
    """
    counts: dict[str, Counter[str]] = {}
    for candidate in candidates:
        for claim, found in candidate.claims.items():
            counts.setdefault(claim, Counter())[found.status] += 1
    return {claim: dict(sorted(counts[claim].items())) for claim in sorted(counts)}


def _merge_issues(
    candidates: Sequence[MergedCandidate],
    plans: Sequence[ResearchPlan],
    workers_without_topic: Sequence[str],
    unidentified: Sequence[MergedCandidate],
) -> list[Issue]:
    """What a reader of the merged list has to know about how it was built."""
    issues: list[Issue] = []

    if not plans:
        issues.append(
            Issue(
                code="merged_without_research_plan",
                severity="warning",
                message=(
                    "No research plan was read, so no finding says which claim it answers. "
                    "The findings are still attributable to their worker, which is less "
                    "than the run recorded."
                ),
                detail={},
            )
        )
    elif workers_without_topic:
        issues.append(
            Issue(
                code="merged_worker_without_topic",
                severity="warning",
                message=(
                    f"{', '.join(sorted(set(workers_without_topic)))} owns no topic the "
                    "run's research plans can join it to, so its findings carry no claims. "
                    "Either no plan was written for it, the worker was briefed outside one, "
                    "or it owns topics in several plans and returned no place that tells "
                    "them apart."
                ),
                detail={"workers": sorted(set(workers_without_topic))},
            )
        )

    if unidentified:
        issues.append(
            Issue(
                code="merged_candidate_unpositioned",
                severity="warning",
                message=(
                    f"{len(unidentified)} candidates carry no OSM reference, so each is named "
                    "by the worker that returned it and has no position along the route. "
                    "They are a finding, not a stop a day can be built on."
                ),
                detail={
                    "candidates": [candidate.name for candidate in unidentified][:20],
                    "total": len(unidentified),
                },
            )
        )

    contradicted = [
        {"candidate": candidate.name, "osm_id": candidate.osm_id, "claim": claim}
        for candidate in candidates
        for claim, found in candidate.claims.items()
        if found.status == "contradicted"
    ]
    if contradicted:
        issues.append(
            Issue(
                code="merged_claim_contradicted",
                severity="warning",
                message=(
                    f"{len(contradicted)} claims are contradicted, the first being "
                    f"{contradicted[0]['claim']} on {contradicted[0]['candidate']}: the "
                    "findings disagree, or a worker found the claim does not hold. The merge "
                    "picks neither; each finding keeps its own, newest plan first."
                ),
                detail={"claims": contradicted[:20], "total": len(contradicted)},
            )
        )

    shared = [
        {
            "osm_type": candidate.osm_type,
            "osm_id": candidate.osm_id,
            "name": candidate.name,
            "topics": [finding.topic for finding in candidate.findings],
            "claims": [claim for finding in candidate.findings for claim in finding.asked],
        }
        for candidate in candidates
        if len(candidate.findings) > 1
    ]
    if shared:
        issues.append(
            Issue(
                code="merged_candidate_researched_twice",
                severity="info",
                message=(
                    f"{len(shared)} places were researched by more than one topic and are one "
                    "candidate here, citing every source. The claims each topic answered are "
                    "on its own finding; the research plan is what kept them from overlapping."
                ),
                detail={"candidates": shared[:20], "total": len(shared)},
            )
        )
    return issues


def claim_issues(
    result: WorkerResult,
    topic: ResearchTopic | None,
    sources: Mapping[str, Source],
    asked_per_candidate: Mapping[str, Sequence[str]] | None = None,
) -> list[Issue]:
    """What a result's claims say against what its topic asked and the bar each has.

    Reported rather than refused, as the spend is: the research is done by the
    time a result exists. Three things are named. A claim the topic did not ask
    for was bought outside the plan (part 2 refuses it against the brief). A
    claim it asked for that a returned candidate leaves out is unanswered,
    which reads as ``unasked`` downstream. A ``confirmed`` claim citing no
    source of a tier its bar admits (``CLAIMS``, D-29) is a lead whatever the
    worker called it; the result is saved as written and the merge carries the
    worker's status, so this is where the reader learns it.

    With ``asked_per_candidate`` -- the brief's claims per candidate ref -- a
    claim the brief did not ask for is refused rather than reported: the
    brief is what the worker was given (D-79).
    A candidate the brief does not hold is checked against the topic.
    """
    asked = set(topic.claims) if topic is not None else None
    not_asked: list[str] = []
    unreported: list[str] = []
    below_bar: list[dict[str, Any]] = []
    for candidate in result.candidates:
        label = (
            f"{candidate.osm_type}/{candidate.osm_id}"
            if candidate.osm_type is not None
            else candidate.name
        )
        own = (
            set(asked_per_candidate[candidate.ref()])
            if asked_per_candidate is not None and candidate.ref() in asked_per_candidate
            else asked
        )
        if own is not None:
            not_asked.extend(f"{label}: {c}" for c in candidate.claims if c not in own)
            unreported.extend(f"{label}: {c}" for c in sorted(own) if c not in candidate.claims)
        for claim, found in candidate.claims.items():
            if found.status != "confirmed":
                continue
            tiers = {
                sources[i].tier
                for i in found.source_ids
                if i in sources and sources[i].status == "used"
            }
            if not tiers & CLAIMS[claim].confirmed_by:
                below_bar.append(
                    {
                        "candidate": label,
                        "claim": claim,
                        "tiers": sorted(tiers),
                        "bar": sorted(CLAIMS[claim].confirmed_by),
                    }
                )

    issues: list[Issue] = []
    if not_asked:
        issues.append(
            Issue(
                code="worker_claim_not_asked",
                severity="error" if asked_per_candidate is not None else "warning",
                message=(
                    f"{len(not_asked)} claims were answered that the "
                    + ("brief" if asked_per_candidate is not None else "topic")
                    + f" {topic.name if topic else ''!r} did not ask for: "
                    f"{', '.join(not_asked[:10])}. Retrievals spent on them were spent "
                    "outside the plan."
                    + (
                        " Remove them and save again; a claim already settled is not asked."
                        if asked_per_candidate is not None
                        else ""
                    )
                ),
                detail={"claims": not_asked[:20], "total": len(not_asked)},
            )
        )
    if unreported:
        issues.append(
            Issue(
                code="worker_claim_unreported",
                severity="warning",
                message=(
                    f"{len(unreported)} claims the topic asked for carry no status on a "
                    f"candidate the worker returned: {', '.join(unreported[:10])}. Looked "
                    "for and found nothing is not_found; left out, the claim reads as unasked."
                ),
                detail={"claims": unreported[:20], "total": len(unreported)},
            )
        )
    if below_bar:
        issues.append(
            Issue(
                code="worker_claim_below_bar",
                severity="warning",
                message=(
                    f"{len(below_bar)} claims are confirmed on sources below their bar, the "
                    f"first being {below_bar[0]['claim']} on {below_bar[0]['candidate']}. "
                    "A claim confirmed by no source its bar admits is a lead (D-29, D-40)."
                ),
                detail={"claims": below_bar[:20], "total": len(below_bar)},
            )
        )
    return issues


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


@dataclass(frozen=True)
class ResearchQuery:
    """What the run's research returned for the candidates one query names (D-94).

    The closest existing type is :class:`~gpx_to_trip.models.MergedCandidate`,
    which holds each worker's findings; it cannot hold the invariant this exists
    for: **a candidate beside what research spent and failed on it**, read off
    the worker results the merge joined, so a reader quoting research to the
    rider does not join the merge and the results by script.
    """

    matched: int
    candidates: list[dict[str, Any]]
    unreached: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "matched": self.matched,
            "listed": len(self.candidates),
            "candidates": self.candidates,
            "unreached": self.unreached,
        }


def _merged_ref(candidate: MergedCandidate) -> str:
    if candidate.osm_type is None:
        return candidate.name
    return f"{candidate.osm_type}/{candidate.osm_id}"


def query_research(
    merged: MergedCandidates,
    results: Sequence[WorkerResult],
    spend_rows: Sequence[Mapping[str, Any]],
    *,
    name: str | None = None,
    refs: Sequence[str] = (),
    status: str | None = None,
    names: Mapping[str, str | None] | None = None,
    limit: int = 20,
) -> ResearchQuery:
    """The merged candidates a query names, each with its claims, spend and failures.

    ``spend_rows`` are :func:`spend_report`'s, so a candidate's retrievals are
    the same figure ``merge-research`` derives; it is None where no worker's
    topic or result names the candidate, since nothing then says what was
    spent. With no filter, every candidate in the merge's order. ``status``
    keeps a candidate holding at least one claim at it. ``unreached`` are the
    planned candidates no finding names, with what was spent on them and why
    a worker left them, named by ``names`` (the research plans' names, by ref).
    """
    wanted = fold(name) if name else None
    spent: dict[str, int] = {}
    for row in spend_rows:
        for entry in row.get("per_candidate") or []:
            ref = entry["candidate_ref"]
            spent[ref] = spent.get(ref, 0) + entry["retrievals"]
    failed: dict[str, list[dict[str, str]]] = {}
    left: dict[str, list[dict[str, str]]] = {}
    for result in results:
        for entry in result.failed_research:
            for ref in entry.candidate_refs:
                failed.setdefault(ref, []).append({"worker": result.worker, "what": entry.what})
        for entry in result.not_researched:
            left.setdefault(entry.candidate_ref, []).append(
                {"worker": result.worker, "reason": entry.reason}
            )

    def keep(candidate: MergedCandidate) -> bool:
        if refs and _merged_ref(candidate) not in refs:
            return False
        if wanted is not None and wanted not in fold(candidate.name):
            return False
        return status is None or any(f.status == status for f in candidate.claims.values())

    matched = [c for c in merged.candidates if keep(c)]
    rows = []
    for candidate in matched[:limit]:
        ref = _merged_ref(candidate)
        rows.append(
            {
                "ref": ref,
                "name": candidate.name,
                "at_km": candidate.at_km,
                "categories": candidate.categories,
                "workers": sorted({f.worker for f in candidate.findings}),
                "claims": {
                    claim: {
                        "status": found.status,
                        "value": found.value,
                        "source_ids": found.source_ids,
                    }
                    for claim, found in candidate.claims.items()
                },
                "source_ids": candidate.source_ids,
                "retrievals": spent.get(ref),
                "failed_research": failed.get(ref, []),
                "not_researched": left.get(ref, []),
            }
        )
    merged_refs = {_merged_ref(c) for c in merged.candidates}
    filtered = bool(refs) or wanted is not None or status is not None
    unreached = [
        {
            "ref": ref,
            "name": (names or {}).get(ref),
            "retrievals": spent.get(ref),
            "failed_research": failed.get(ref, []),
            "not_researched": left.get(ref, []),
        }
        for ref in dict.fromkeys([*spent, *left, *failed])
        if ref not in merged_refs and (not filtered or ref in refs)
    ]
    return ResearchQuery(len(matched), rows, unreached[:limit])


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


# --- A worker's result reviewed before it is saved ---------------------------


def allocated_by(plans: Sequence[ResearchPlan]) -> int:
    """What a run's budgeted research plans allocated, which a later plan's cap is left of (D-64)."""
    return sum(plan.allocated() for plan in plans if plan.budgeted())


def answered_brief(brief: WorkerBrief | None, plan: ResearchPlan | None) -> WorkerBrief | None:
    """The brief a result answers: the worker's newest, where the plan it is saved against
    emitted it (D-79); None otherwise."""
    if brief is None or plan is None:
        return None
    return brief if brief.research_plan_version == plan.version else None


# Why a refused result was refused, in the terms of the check that refused it.
REFUSAL_REASONS = {
    "worker_candidate_ref_unknown": (
        "a record names a candidate that is in neither the brief nor the result"
    ),
    "worker_source_ids_resolve": (
        "its citations resolve neither within it nor in the run's own discovery register"
    ),
    "worker_candidate_not_discovered": "a candidate names a place this run never discovered",
    "worker_candidate_positioned_without_identity": (
        "a candidate carries a position without the reference it would have come from"
    ),
    "worker_candidate_unverifiable_reference": (
        "its candidates name discovered places and there is nothing to check them against"
    ),
}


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


def merge_counts(candidates: Sequence[MergedCandidate]) -> dict[str, int]:
    """A merge in figures: candidates, findings, those two topics researched, unpositioned."""
    return {
        "candidates": len(candidates),
        "findings": sum(len(c.findings) for c in candidates),
        "researched_by_two_topics": sum(1 for c in candidates if len(c.findings) > 1),
        "unpositioned": sum(1 for c in candidates if c.osm_type is None),
    }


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
