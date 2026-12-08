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
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from gpx_to_trip import places, survey
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.research import (
    DEFAULT_BUDGET_NAME,
    RESEARCH_BUDGETS,
    ResearchBudget,
    ResearchCandidate,
    ResearchPlan,
    ResearchTopic,
    WorkerResult,
)
from gpx_to_trip.research_constants import CANDIDATE_CAP_REASON, CANDIDATE_FLOOR, CLAIM_ORDER
from gpx_to_trip.result import Issue

__all__ = [
    "ResearchPlanReview",
    "apply_budget",
    "assign",
    "candidate_cap",
    "declined_issues",
    "fill_candidate_caps",
    "label_for",
    "not_delegated_result",
    "place_reference",
    "review_research_plan",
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
    outside: list[str] = []
    topics: list[ResearchTopic] = []
    for topic in submitted.topics:
        resolved: list[ResearchCandidate] = []
        for candidate in topic.candidates:
            listed = candidate.claims if candidate.claims is not None else topic.claims
            outside.extend(
                f"{topic.name}: {candidate.ref()} {c}" for c in listed if c not in topic.claims
            )
            candidate = candidate.model_copy(
                update={"claims": sorted(listed, key=CLAIM_ORDER.index)}
            )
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

    if outside:
        issues.append(
            Issue(
                code="research_candidate_claims_outside_topic",
                severity="error",
                message=(
                    f"{len(outside)} candidate claims are not their topic's: "
                    f"{', '.join(outside[:10])}. A candidate's claims narrow its topic's "
                    "list; a claim the topic does not settle is another topic's."
                ),
                detail={"claims": outside[:20], "total": len(outside)},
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
    category = CATEGORIES.get(first.category)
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
            for claim in candidate.claims or topic.claims:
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
