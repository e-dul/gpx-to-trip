"""The names and figures the research modules share.

The run files by kind, the least a candidate is given, the reasons a worker
result may be refused, each topic's funnel and how dense a cluster is.
"""

from __future__ import annotations

from dataclasses import dataclass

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
class Funnel:
    """One topic's funnel: its categories and how the cut reads a name."""

    name: str
    categories: tuple[str, ...]
    # Funnel A: an unnamed place has nothing searchable and leaves research.
    # Funnel B: a drinking-water tap is unnamed and still the answer, so it
    # stays and ranks below a named shop.
    unnamed_is_cut: bool
    clusters: bool
    # Funnel B: the selected day's meal and thin stretches trigger, and a shop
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


# A cluster is a run of consecutive 1 km bins (D-23) each holding at least this
# many times the day's median count per occupied kilometre, counted in reach.
# A starting figure, measured on two routes (D-78): x3 to x4 holds Bardo,
# the fortress, Krzyżowa and Świdnica on route 1; above x3 route 2 loses
# Skarszyn, then Pałac Kornów. Kept at x3 after route 2's two runs (D-78).
CLUSTER_FACTOR = 3.0
