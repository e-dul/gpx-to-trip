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

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from . import places
from .models import ResearchCandidate, ResearchPlan, ResearchTopic
from .result import Issue

__all__ = ["ResearchPlanReview", "claim_key", "review_research_plan"]

_WHITESPACE = re.compile(r"\s+")


def claim_key(claim: str) -> str:
    """The form two topics' claims are compared in.

    Case and spacing are not a distinction between claims, so comparing the
    raw strings would let "Opening hours" and "opening hours" past a check
    whose whole purpose is to notice that both topics bought the same answer.
    The stored claim keeps the planner's own wording.
    """
    return _WHITESPACE.sub(" ", claim.strip()).casefold()


@dataclass(frozen=True)
class ResearchPlanReview:
    """A research plan with its candidates resolved, and what is wrong with it."""

    plan: ResearchPlan
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        """Whether anything found makes the plan unsaveable."""
        return any(issue.severity == "error" for issue in self.issues)


def review_research_plan(
    submitted: ResearchPlan, discovered: Sequence[places.Place]
) -> ResearchPlanReview:
    """Resolve the plan against ``discovered`` and check it.

    ``discovered`` is the run's own places artifact, read by the caller so this
    module stays off the filesystem.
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
    category = places.CATEGORIES.get(first.category)
    if category is not None:
        name = places.place_label(first, category)
    else:
        # A category this build no longer defines. The place is still what the
        # run found, so it keeps its own name rather than being dropped.
        name = first.name or f"Unnamed {first.category} (OSM {first.osm_type}/{first.osm_id})"
    return candidate.model_copy(
        update={
            "name": name,
            "categories": sorted({place.category for place in found}),
            "at_km": first.at_km,
            "offset_m": first.offset_m,
        }
    )


def _cap_issues(plan: ResearchPlan) -> list[Issue]:
    """What the quotas say against the cap, whether or not they exceed it."""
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
                key = (candidate.osm_type, candidate.osm_id, claim_key(claim))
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


def assign(plan: ResearchPlan, run_id: str, version: int) -> ResearchPlan:
    """Stamp the plan with where and when it was saved.

    Assigned here rather than taken from the submission, for the reason a
    plan's version is: a revision must not overwrite what it revises.
    """
    return plan.model_copy(
        update={"run_id": run_id, "version": version, "created_at": datetime.now(UTC)}
    )
