"""The names and figures the research modules share.

The run files by kind, the least a candidate is given, the reasons a worker
result may be refused, each topic's funnel and how dense a cluster is; the
research budget (A-17) and the claim table (D-29, D-76).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# The floor is one retrieval per candidate, spent on every candidate before
# any candidate's second (D-77). A prefetched page is no retrieval: it only
# takes the claims it answered off the candidate's list (D-80).
CANDIDATE_FLOOR = 1


# A candidate's claims in the order they are asked and researched: a
# candidate stops where its premise fails, so ``hours`` comes after an
# ``access`` that may be open (D-77). The brief lists them so, its ``order``
# deals them out in rounds, and the intake fills the claims after a failed
# premise.
CLAIM_ORDER: tuple[str, ...] = (
    "identity",
    "access",
    "hours",
    "water_available",
    "visit_minutes",
    "visit_forms",
)


CANDIDATE_CAP_REASON = (
    "max(2, 2 x ceil(quota / candidates)): a starting figure (owner, 2026-11-17), so one "
    "candidate cannot take the topic's quota once every candidate has had its one."
)


# The kinds of the research documents, as their rows name them (D-45). A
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
    "worker_brief_unnamed": "it names no brief, and more than one of its worker's briefs stands",
}


@dataclass(frozen=True)
class Funnel:
    """One topic's funnel: its categories and how the cut reads a name."""

    name: str
    categories: tuple[str, ...]
    # Funnel A: an unnamed place has nothing searchable and leaves research.
    # Funnel B: a drinking-water tap is unnamed and still the answer, so it
    # stays and ranks below a named shop.
    unnamed_is_cut: bool
    clusters: bool
    # Funnel B: the selected day's thin stretches trigger, and a shop
    # ranks before a tap.
    resupply: bool = False


# Keyed by the worker, as the research budget is: the identity a plan already
# requires to be distinct across topics.
FUNNELS: dict[str, Funnel] = {
    "research-sights": Funnel(
        name="places_to_see",
        categories=("attraction", "natural"),
        unnamed_is_cut=True,
        clusters=True,
    ),
    "research-services": Funnel(
        name="services",
        categories=("food", "supplies", "water"),
        unnamed_is_cut=False,
        clusters=False,
        resupply=True,
    ),
}


# A cluster is a dense core of the sights the cut kept, measured on the ground:
# a sight with at least this many of them, itself included, within the reach is
# core (D-78a). Six sights fill an hour (D-27). The reach is a starting figure:
# over 17 recorded days, 400 to 700 m with 5 to 8 sights kept the same centres,
# and less than 700 m split Częstochowa (owner, 2027-01-01).
CLUSTER_CORE_SIGHTS = 6
CLUSTER_REACH_M = 700.0


# The research budget: A-17's cap and the per-worker quotas that fit inside it.
# It is here, as figures, and not in the skill as prose, because it is the one
# thing a planner must not type: a quota a model states is a number nothing
# measured (D-04). A plan that states a figure itself keeps it and says so, so
# raising the budget stays visible in the artifact.
#
# A-17: a development-stage guard rather than a measured figure. The quotas are
# the shape the first recorded research spend supports -- it spent 18 on the sights and 3 on the
# services -- and they deliberately leave the cap binding nothing.
DEFAULT_RETRIEVAL_CAP = 40

RETRIEVAL_CAP_REASON = (
    f"A-17: one day's research is capped at {DEFAULT_RETRIEVAL_CAP} retrievals across all "
    "workers, a development-stage guard rather than a measured figure."
)

DEFAULT_WORKER_QUOTAS: dict[str, int] = {
    "research-sights": 12,
    "research-services": 5,
}


@dataclass(frozen=True)
class ResearchBudget:
    """The research figures: the cap, its reason, and the quotas.

    A budget is keyed by *worker* rather than by topic name: the worker is the
    identity ``save-research-plan`` already requires to be distinct across
    topics, while a topic's name is free text a planner chooses.
    """

    retrieval_cap: int
    cap_reason: str
    worker_quotas: dict[str, int]

    def quota_for(self, worker: str) -> int | None:
        """The quota for ``worker``, or None when it has none.

        None is unknown and not zero: a worker the budget says nothing about
        gets no quota, and the plan is refused rather than silently allocated
        nothing.
        """
        return self.worker_quotas.get(worker)


RESEARCH_BUDGET = ResearchBudget(
    retrieval_cap=DEFAULT_RETRIEVAL_CAP,
    cap_reason=RETRIEVAL_CAP_REASON,
    worker_quotas=DEFAULT_WORKER_QUOTAS,
)


@dataclass(frozen=True)
class ClaimRule:
    """Where a claim is settled and what may settle it (D-29).

    ``asked_by`` is the funnel step that asks it (D-76): the prefetch's shallow
    confirm, or the research a worker does.
    ``confirmed_by`` is the bar: the source tiers a ``confirmed`` status may
    rest on. A claim citing only lower tiers is a lead whatever the worker
    called it, and ``save-worker-result`` says so.
    ``dated``: what the claim settles holds on a date, so findings for
    different dates are merged apart and never compared (D-109).
    """

    asked_by: Literal["prefetch", "research"]
    confirmed_by: frozenset[str]
    bar: str
    dated: bool = False


CLAIMS: dict[str, ClaimRule] = {
    "identity": ClaimRule(
        "prefetch",
        frozenset({"official", "editorial", "crowd_sourced"}),
        "Still there, and what it is. An encyclopedia entry settles it; a closure is "
        "contradicted, and a lead until an official source settles it (D-40).",
    ),
    "access": ClaimRule(
        "research",
        frozenset({"official"}),
        "Whether and how the public gets in, on the ride date: the operator's or the "
        "authority's own word (D-29).",
        dated=True,
    ),
    "visit_forms": ClaimRule(
        "research",
        frozenset({"official", "editorial"}),
        "The forms of visit the place offers -- seen from outside, a walk in the grounds, "
        "a guided tour -- as a list.",
    ),
    "hours": ClaimRule(
        "research",
        frozenset({"official"}),
        "The hours that apply on the ride date, from an official source whose period "
        "covers it (D-29). not_applicable where no hours apply.",
        dated=True,
    ),
    "visit_minutes": ClaimRule(
        "research",
        frozenset({"official", "editorial"}),
        "What a visit costs in minutes, as a number a source states. An impression is not "
        "a source.",
    ),
    "water_available": ClaimRule(
        "research",
        frozenset({"official"}),
        "Whether a tap gives water on the ride date; often seasonal.",
        dated=True,
    ),
}

DATED_CLAIMS = frozenset(claim for claim, rule in CLAIMS.items() if rule.dated)
