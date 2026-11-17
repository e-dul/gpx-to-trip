"""Stages 1 and 2 of the research funnel: what is cut, and the order of the rest.

Code ranks and the planner selects (docs/plan/slice-8a.md § *The funnel*). Per
topic, over one day's span:

1. **Stage 1, a cut on facts discovery already holds.** Out of reach, a minor
   kind, or -- for the places to see -- unnamed. What the cut drops is not
   deleted: it stays in the ranking with its reason, a discovery candidate
   eligible for placement and for the pass-by list, and the planner may still
   take one with a note.
2. **Stage 2, an order by the rider's priority, then spread.** No score on the
   tags: a tag score put the fortress 39th (docs/plan/engineering.md
   § *Systematic candidate selection*). The day is cut into one equal span per
   retrieval of the topic's quota and the spans are filled round-robin in
   priority order, so the order bites where the ranking holds more than the
   quota admits. A run of dense kilometres is a cluster, ranked once.

Three figures here are starting figures, fitted at slice 8a's run:
``REACH_OFFSET_M`` (from D-31), ``CLUSTER_FACTOR`` and the minor kinds.
Pure but for ``read_ranking``: no network.
"""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import (
    CandidateRanking,
    ClusterBin,
    RankedCluster,
    RankedPlace,
    ResearchPlan,
    ResearchTopic,
    TopicRanking,
)
from .places import Place, priority_rank
from .result import Issue
from .stops import DEFAULT_REACH_BUDGET_M, OFFSET_COST_WEIGHT

__all__ = [
    "CLUSTER_FACTOR",
    "FUNNELS",
    "MINOR_KINDS",
    "NEAR_REACH_OFFSET_M",
    "PASS_BY_PER_DAY",
    "REACH_OFFSET_M",
    "Funnel",
    "apply_ranking",
    "rank_candidates",
    "read_ranking",
]

# D-31's reach budget with no stop yet has no along-route term, so it reduces
# to the offset term alone: 2 x offset_m <= 1000, so offset_m <= 500. The runs
# slice 8a measured used 800 m; the ranking reports what sits between the two
# (``near_reach``) so the figure is decided from what it cut.
REACH_OFFSET_M = DEFAULT_REACH_BUDGET_M / OFFSET_COST_WEIGHT
NEAR_REACH_OFFSET_M = 800.0

# A place of a kind that is a glance, not a visit: research spends nothing on
# it. Counted per tag in the ranking, so a wrong cut is visible; a rider's
# interest restores one through the plan's note (slice 8a stage 1).
MINOR_KINDS: tuple[tuple[str, str], ...] = (
    ("historic", "wayside_cross"),
    ("historic", "wayside_shrine"),
    ("historic", "memorial"),
    ("tourism", "artwork"),
)

# A cluster is a run of consecutive 1 km bins (D-23) each holding at least this
# many times the day's median count per occupied kilometre, counted in reach.
# A starting figure, measured on two routes (slice 8a): x3 to x4 holds Bardo,
# the fortress, Krzyżowa and Świdnica on route 1; above x3 route 2 loses
# Skarszyn, then Pałac Kornów. The test runs fit it.
CLUSTER_FACTOR = 3.0
CLUSTER_BIN_KM = 1.0
# A centre is several places to see, not one: a dense kilometre whose places
# stage 1 cut all but one of (unnamed ponds and a viewpoint) is no cluster.
CLUSTER_MIN_MEMBERS = 2
# The bins a ranking reports beside its clusters: the dense ones and those
# within this share of the threshold, so a near-miss is visible when fitting.
CLUSTER_REPORT_SHARE = 0.5

# The tags that make a cluster member fetchable at stage 3, which is what
# chooses the member that stands for the cluster.
REFERENCE_TAGS = frozenset({"wikipedia", "wikidata"})

# What a pass-by is: a place with a view and nothing to settle. Unnamed, so
# stage 1 kept it from research, and in reach, so the day passes it.
PASS_BY_KINDS: tuple[tuple[str, str], ...] = (
    ("tourism", "viewpoint"),
    ("natural", "peak"),
    ("natural", "saddle"),
    ("mountain_pass", "yes"),
)
# D-27's handful: a list longer than this is a list, which the slice must not
# become.
PASS_BY_PER_DAY = 5


@dataclass(frozen=True)
class Funnel:
    """One topic's funnel: its categories and how stage 1 reads a name."""

    name: str
    categories: tuple[str, ...]
    # Funnel A: an unnamed place has nothing searchable and leaves research.
    # Funnel B: a drinking-water tap is unnamed and still the answer, so it
    # stays and ranks below a named shop.
    unnamed_is_cut: bool
    minor_kinds: bool
    clusters: bool


# Keyed by the worker, as the research budget is: the identity a plan already
# requires to be distinct across topics.
FUNNELS: dict[str, Funnel] = {
    "research-sights": Funnel(
        name="places_to_see",
        categories=("attraction", "natural"),
        unnamed_is_cut=True,
        minor_kinds=True,
        clusters=True,
    ),
    "research-services": Funnel(
        name="services",
        categories=("food", "supplies", "water"),
        unnamed_is_cut=False,
        minor_kinds=False,
        clusters=False,
    ),
}


def rank_candidates(
    discovered: Sequence[Place],
    source_ids: Mapping[str, Sequence[str]],
    *,
    day: int,
    from_km: float,
    to_km: float,
    quotas: Mapping[str, int | None],
    budget: str,
    places_path: str,
    priority: Sequence[str] = (),
    cluster_factor: float = CLUSTER_FACTOR,
) -> CandidateRanking:
    """Each funnel's cut and order over the day's span, and the day's pass-by list.

    ``quotas`` is the budget's quota per worker: a topic's spans are one per
    retrieval, so the spread is the quota's. ``source_ids`` are the discovery
    sources per category, carried so a brief cites them (D-41).
    """
    topics = [
        _rank_topic(
            worker,
            funnel,
            discovered,
            source_ids,
            from_km=from_km,
            to_km=to_km,
            quota=quotas.get(worker),
            priority=priority,
            cluster_factor=cluster_factor,
        )
        for worker, funnel in FUNNELS.items()
    ]
    to_see = next(t for t in topics if t.funnel == "places_to_see")
    pass_by, omitted = _pass_by(to_see, from_km, to_km)
    return CandidateRanking(
        day=day,
        from_km=from_km,
        to_km=to_km,
        places=places_path,
        budget=budget,
        priority=list(priority),
        reach_offset_m=REACH_OFFSET_M,
        near_reach_offset_m=NEAR_REACH_OFFSET_M,
        cluster_factor=cluster_factor,
        topics=topics,
        pass_by=pass_by,
        pass_by_omitted=omitted,
    )


def _entries(
    discovered: Sequence[Place],
    categories: Sequence[str],
    source_ids: Mapping[str, Sequence[str]],
) -> list[RankedPlace]:
    """One entry per OSM object in the funnel's categories, both categories kept."""
    found: dict[tuple[str, int], list[Place]] = {}
    for place in discovered:
        if place.category in categories:
            found.setdefault((place.osm_type, place.osm_id), []).append(place)
    entries = []
    for (osm_type, osm_id), matched in found.items():
        first = min(matched, key=lambda place: place.category)
        tags: dict[str, str] = {}
        for place in matched:
            tags.update(place.tags)
        names = sorted({c for c in (p.category for p in matched)})
        entries.append(
            RankedPlace(
                ref=f"{osm_type}/{osm_id}",
                osm_type=osm_type,  # type: ignore[arg-type]
                osm_id=osm_id,
                name=next((p.name for p in matched if p.name), None),
                categories=names,
                at_km=round(first.at_km, 3),
                offset_m=round(first.offset_m, 1),
                lat=first.lat,
                lon=first.lon,
                tags=tags,
                source_ids=sorted({i for c in names for i in source_ids.get(c, ())}),
            )
        )
    return sorted(entries, key=lambda e: (e.at_km, e.osm_id))


def _minor_kind(entry: RankedPlace) -> str | None:
    """The minor-kind tag this place carries, as ``key=value``, or None."""
    for key, value in MINOR_KINDS:
        if entry.tags.get(key) == value:
            return f"{key}={value}"
    return None


def _cut(entry: RankedPlace, funnel: Funnel) -> str | None:
    """Stage 1's reason for keeping ``entry`` out of research, or None."""
    if entry.offset_m > REACH_OFFSET_M:
        return "out_of_reach"
    if funnel.minor_kinds and _minor_kind(entry) is not None:
        return "minor_kind"
    if funnel.unnamed_is_cut and not entry.name:
        return "unnamed"
    return None


def _key(entry: RankedPlace, priority: Sequence[str]) -> tuple[Any, ...]:
    """Stage 2's order inside a span: the rider's priority, a name, then the nearer."""
    return (
        min(priority_rank(c, priority) for c in entry.categories),
        0 if entry.name else 1,
        entry.offset_m,
        entry.at_km,
        entry.osm_id,
    )


def _rank_topic(
    worker: str,
    funnel: Funnel,
    discovered: Sequence[Place],
    source_ids: Mapping[str, Sequence[str]],
    *,
    from_km: float,
    to_km: float,
    quota: int | None,
    priority: Sequence[str],
    cluster_factor: float,
) -> TopicRanking:
    everything = _entries(discovered, funnel.categories, source_ids)
    inside = [e for e in everything if from_km <= e.at_km <= to_km]

    cut_counts: Counter[str] = Counter()
    minor: Counter[str] = Counter()
    near: list[str] = []
    entries: list[RankedPlace] = []
    for entry in inside:
        reason = _cut(entry, funnel)
        if reason is not None:
            cut_counts[reason] += 1
            if reason == "minor_kind":
                minor[_minor_kind(entry) or ""] += 1
            if reason == "out_of_reach" and entry.offset_m <= NEAR_REACH_OFFSET_M:
                near.append(entry.ref)
        entries.append(entry.model_copy(update={"cut": reason}))

    clusters, cluster_bins, threshold = (
        _clusters(entries, from_km, to_km, priority, cluster_factor)
        if funnel.clusters
        else ([], [], None)
    )
    member_of = {ref: c.id for c in clusters for ref in c.members}
    entries = [e.model_copy(update={"cluster": member_of.get(e.ref)}) for e in entries]
    representatives = {c.representative for c in clusters if c.representative}
    units = [
        e for e in entries if e.cut is None and (e.cluster is None or e.ref in representatives)
    ]

    spans = max(1, quota or 1)
    width = (to_km - from_km) / spans if to_km > from_km else 1.0
    by_span: dict[int, list[RankedPlace]] = {}
    for unit in units:
        index = min(int((unit.at_km - from_km) / width), spans - 1) if width else 0
        by_span.setdefault(index, []).append(unit)
    for members in by_span.values():
        members.sort(key=lambda e: _key(e, priority))

    ranks: dict[str, tuple[int, int]] = {}
    depth = 0
    while len(ranks) < len(units):
        for index in sorted(by_span):
            if depth < len(by_span[index]):
                ranks[by_span[index][depth].ref] = (len(ranks) + 1, index)
        depth += 1

    entries = [
        e.model_copy(update={"rank": ranks[e.ref][0], "span": ranks[e.ref][1]})
        if e.ref in ranks
        else e
        for e in entries
    ]
    return TopicRanking(
        worker=worker,
        funnel=funnel.name,  # type: ignore[arg-type]
        categories=list(funnel.categories),
        quota=quota,
        spans=spans,
        places=entries,
        clusters=clusters,
        cluster_threshold=threshold,
        cluster_bins=cluster_bins,
        cut_counts=dict(sorted(cut_counts.items())),
        minor_kinds_cut=dict(sorted(minor.items())),
        near_reach=near,
        outside_span=len(everything) - len(inside),
    )


def _clusters(
    entries: Sequence[RankedPlace],
    from_km: float,
    to_km: float,
    priority: Sequence[str],
    factor: float,
) -> tuple[list[RankedCluster], list[ClusterBin], float | None]:
    """Runs of consecutive dense 1 km bins, each a ranking entry of its own.

    The density counts the funnel's places **in reach**, cut by kind or name
    or not: 80 wayside chapels around Bardo are what says Bardo is a centre,
    though none is researched, while ponds and hills 2 km off the track are
    not -- counted, they raised route 1's median to 9.5, made Przełęcz Wilcza
    a cluster and left the fortress out at every factor (slice 8a). A run
    with fewer than ``CLUSTER_MIN_MEMBERS`` places stage 1 kept is no cluster.

    The members are what stage 1 kept, and the representative is the first of
    them in stage 2's order **that carries a reference stage 3 can fetch**
    (``wikipedia``, ``wikidata``), else the first: a centre's brief is settled
    from its representative's summary, and on route 2 the nearest member
    stood for Żmigród where the castle carried the article. Searchable, as
    stage 1's name rule is; not a prominence score.

    Also returned: the dense and near-miss bins with their counts, and the
    threshold, so the factor can be fitted from the ranking itself.
    """

    def bin_of(entry: RankedPlace) -> int:
        return int(entry.at_km // CLUSTER_BIN_KM)

    near = [e for e in entries if e.cut != "out_of_reach"]
    counts: Counter[int] = Counter(bin_of(e) for e in near)
    if not counts:
        return [], [], None
    threshold = factor * statistics.median(counts.values())
    dense = sorted(b for b, n in counts.items() if n >= threshold and n > 1)
    runs: list[list[int]] = []
    for index in dense:
        if runs and index == runs[-1][-1] + 1:
            runs[-1].append(index)
        else:
            runs.append([index])

    everywhere: Counter[int] = Counter(bin_of(e) for e in entries)
    kept_count: Counter[int] = Counter(bin_of(e) for e in entries if e.cut is None)
    clusters = []
    too_few: set[int] = set()
    for run in runs:
        lo = max(from_km, run[0] * CLUSTER_BIN_KM)
        hi = min(to_km, (run[-1] + 1) * CLUSTER_BIN_KM)
        inside = [e for e in near if run[0] <= bin_of(e) <= run[-1]]
        kept = sorted(
            (e for e in inside if e.cut is None),
            key=lambda e: (0 if REFERENCE_TAGS & e.tags.keys() else 1, *_key(e, priority)),
        )
        if len(kept) < CLUSTER_MIN_MEMBERS:
            too_few.update(run)
            continue
        clusters.append(
            RankedCluster(
                id=f"cluster-km-{lo:g}-{hi:g}",
                from_km=lo,
                to_km=hi,
                count=len(inside),
                bins=[counts.get(b, 0) for b in range(run[0], run[-1] + 1)],
                threshold=round(threshold, 2),
                members=[e.ref for e in kept],
                representative=kept[0].ref,
            )
        )
    reported = [
        ClusterBin(
            km=b * CLUSTER_BIN_KM,
            all=everywhere.get(b, 0),
            in_reach=n,
            kept=kept_count.get(b, 0),
            dense=b in dense,
            too_few_members=b in too_few,
        )
        for b, n in sorted(counts.items())
        if n >= CLUSTER_REPORT_SHARE * threshold and n > 1
    ]
    return clusters, reported, round(threshold, 2)


def _pass_by(topic: TopicRanking, from_km: float, to_km: float) -> tuple[list[str], int]:
    """A handful of unnamed views the day passes, spread over it (D-27)."""
    eligible = [
        p
        for p in topic.places
        if p.cut == "unnamed" and any(p.tags.get(k) == v for k, v in PASS_BY_KINDS)
    ]
    if not eligible:
        return [], 0
    width = (to_km - from_km) / PASS_BY_PER_DAY if to_km > from_km else 1.0
    by_span: dict[int, list[RankedPlace]] = {}
    for place in eligible:
        index = min(int((place.at_km - from_km) / width), PASS_BY_PER_DAY - 1)
        by_span.setdefault(index, []).append(place)
    chosen = [min(members, key=lambda p: p.offset_m).ref for _, members in sorted(by_span.items())]
    return chosen, len(eligible) - len(chosen)


def read_ranking(path: Path) -> CandidateRanking:
    """A ranking document read back."""
    return CandidateRanking.model_validate_json(path.read_text(encoding="utf-8"))


def apply_ranking(
    plan: ResearchPlan, ranking: CandidateRanking | None, ranking_path: str | None
) -> tuple[ResearchPlan, list[Issue]]:
    """Name the ranking the plan selected from, rank its candidates, report departures.

    A plan with no ranking in the run is refused: stages 1 and 2 are the deep
    pass's precondition (slice 8a § *A floor and a cap*). So is a ranking of
    another day. A planner's candidate carried from outside the topic's ranked
    order -- cut, absorbed into a cluster, or never held -- or ahead of one it
    skipped is a departure, and a departure states why in its note; one that
    does not is reported. A rider's candidate is the rider's reason.
    """
    if ranking is None:
        return plan, [
            Issue(
                code="research_plan_without_ranking",
                severity="error",
                message=(
                    "This run holds no ranking. Run rank-candidates for the day first: the "
                    "plan selects from what it ranked, and states where it departs from it."
                ),
                detail={"day": plan.day},
            )
        ]
    if ranking.day != plan.day:
        return plan, [
            Issue(
                code="research_ranking_other_day",
                severity="error",
                message=(
                    f"The run's newest ranking is of day {ranking.day}, and this plan is of day "
                    f"{plan.day}. Rank day {plan.day} first."
                ),
                detail={"ranking_day": ranking.day, "plan_day": plan.day},
            )
        ]

    departures: list[dict[str, Any]] = []
    topics: list[ResearchTopic] = []
    for topic in plan.topics:
        ranked = ranking.topic(topic.worker)
        order = {p.ref: p for p in ranked.ranked()} if ranked else {}
        planner = [c for c in topic.candidates if c.selected_by == "planner"]
        within = sum(1 for c in planner if c.ref() in order)
        candidates = []
        for candidate in topic.candidates:
            entry = order.get(candidate.ref())
            held = ranked.place(candidate.ref()) if ranked else None
            update = {
                "rank": entry.rank if entry else None,
                "cluster": held.cluster if held else None,
            }
            candidates.append(candidate.model_copy(update=update))
            if candidate.selected_by != "planner":
                continue
            if entry is None:
                why = (
                    f"cut: {held.cut}"
                    if held and held.cut
                    else f"member of {held.cluster}"
                    if held and held.cluster
                    else "not in the topic's ranking"
                )
            elif (entry.rank or 0) > within:
                why = f"rank {entry.rank}, past the {within} the plan takes"
            else:
                continue
            departures.append(
                {
                    "topic": topic.name,
                    "candidate_ref": candidate.ref(),
                    "departure": why,
                    "note": candidate.note,
                }
            )
        topics.append(topic.model_copy(update={"candidates": candidates}))

    plan = plan.model_copy(
        update={"topics": topics, "ranking": ranking_path, "ranking_version": ranking.version}
    )
    unexplained = [d for d in departures if not d["note"]]
    issues: list[Issue] = []
    if unexplained:
        issues.append(
            Issue(
                code="research_departure_unexplained",
                severity="warning",
                message=(
                    f"{len(unexplained)} candidates depart from the ranking without a note: "
                    + ", ".join(
                        f"{d['candidate_ref']} ({d['departure']})" for d in unexplained[:10]
                    )
                    + ". Code ranks and the planner selects; a departure says why."
                ),
                detail={"departures": unexplained[:20], "total": len(unexplained)},
            )
        )
    elif departures:
        issues.append(
            Issue(
                code="research_departures",
                severity="info",
                message=(
                    f"{len(departures)} candidates depart from the ranking, each with its "
                    "note: " + ", ".join(d["candidate_ref"] for d in departures[:10]) + "."
                ),
                detail={"departures": departures[:20], "total": len(departures)},
            )
        )
    return plan, issues
