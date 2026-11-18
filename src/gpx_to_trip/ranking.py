"""Stages 1 and 2 of the research funnel: what is cut, and the order of the rest.

Code ranks and the planner selects (D-78). Per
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

Funnel B, the services, has two rules of its own (§ *Funnel B*): the
rider's ``resupply_every`` cuts the day into stretches and the best of each
ranks first (``need``), and a long gap in one service that the others cover
once makes that one place a ``dependency``. The trigger is the ranking's,
not the worker's.

Four figures here are starting figures, kept unfitted after slice 8a's two
runs on route 2 (D-78 and D-82 record what the runs showed):
``REACH_OFFSET_M`` (from D-31), ``CLUSTER_FACTOR``, ``LONG_GAP_KM`` and the
minor kinds.
Pure but for ``read_ranking``: no network.
"""

from __future__ import annotations

import itertools
import math
import statistics
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import (
    CandidateRanking,
    ClusterBin,
    DependencyGap,
    RankedCluster,
    RankedPlace,
    ResearchPlan,
    ResearchTopic,
    RouteInterval,
    TopicRanking,
)
from .pacing import DEFAULT_FLAT_SPEED_KMH
from .places import Place, priority_rank
from .result import Issue
from .stops import DEFAULT_REACH_BUDGET_M, OFFSET_COST_WEIGHT

__all__ = [
    "CLUSTER_FACTOR",
    "FUNNELS",
    "LONG_GAP_KM",
    "MINOR_KINDS",
    "NEAR_REACH_OFFSET_M",
    "PASS_BY_PER_DAY",
    "REACH_OFFSET_M",
    "Funnel",
    "apply_ranking",
    "interval_km",
    "rank_candidates",
    "read_ranking",
]

# D-31's reach budget with no stop yet has no along-route term, so it reduces
# to the offset term alone: 2 x offset_m <= 1000, so offset_m <= 500. The runs
# slice 8a measured used 800 m; the ranking reports what sits between the two
# (``near_reach``) so the figure is decided from what it cut. Kept at 500 m
# after route 2's two runs: nothing in the band was wanted (D-78).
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
# Skarszyn, then Pałac Kornów. Kept at x3 after route 2's two runs (D-78).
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

# A gap in one service longer than this, which the other services cover with
# one place or none, makes that place a dependency (funnel B). The starting
# figure is discovery's gap warning (survey.DEFAULT_GAP_WARNING_KM); route 2's
# food gap was 56.5 km and its supplies gap 25.6 km. Kept, unexercised, after
# route 2's two runs: no dependency fired (D-82).
LONG_GAP_KM = 30.0

# The services that are a shop. Water is an addition beside them, not the
# base: inside a stretch a shop ranks before a tap.
SHOP_CATEGORIES = frozenset({"food", "supplies"})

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
    # Funnel B: the rider's resupply rhythm and the long gaps trigger, and a
    # shop ranks before a tap.
    resupply: bool = False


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
        resupply=True,
    ),
}


def interval_km(
    every: RouteInterval | None, speed_kmh: float | None
) -> tuple[float | None, float | None]:
    """An interval as a distance, and the speed minutes were turned at.

    Minutes are turned at the rider's own average speed where they gave one,
    else the project's flat speed: a figure for spacing stretches, not a
    schedule, and the caller records which speed it took.
    """
    if every is None:
        return None, None
    if every.km is not None:
        return every.km, None
    speed = speed_kmh or DEFAULT_FLAT_SPEED_KMH
    return round(speed * (every.minutes or 0) / 60.0, 3), speed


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
    resupply_every: RouteInterval | None = None,
    speed_kmh: float | None = None,
    long_gap_km: float = LONG_GAP_KM,
    searched: Collection[str] | None = None,
) -> CandidateRanking:
    """Each funnel's cut and order over the day's span, and the day's pass-by list.

    ``quotas`` is the budget's quota per worker: a topic's spans are one per
    retrieval, so the spread is the quota's -- except for the services when
    the rider stated ``resupply_every``, whose spans are its stretches.
    ``source_ids`` are the discovery sources per category, carried so a brief
    cites them (D-41). ``speed_kmh`` is the rider's own, for a rhythm in
    minutes. ``searched`` is the categories the pass searched, None for all: a
    service it did not search has no gap, since none of its places is known
    (slice 8b decision 8).
    """
    every_km, speed = interval_km(resupply_every, speed_kmh)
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
            stretch_km=every_km if funnel.resupply else None,
            long_gap_km=long_gap_km,
            searched=searched,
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
        resupply_every=resupply_every,
        resupply_every_km=every_km,
        resupply_speed_kmh=speed,
        long_gap_km=long_gap_km,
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


def _key(entry: RankedPlace, priority: Sequence[str], shops_first: bool = False) -> tuple[Any, ...]:
    """Stage 2's order inside a span: the rider's priority, a name, then the nearer.

    For the services a shop comes before a tap after the priority: water is an
    addition beside the shops, not the base.
    """
    return (
        min(priority_rank(c, priority) for c in entry.categories),
        0 if not shops_first or SHOP_CATEGORIES & set(entry.categories) else 1,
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
    stretch_km: float | None = None,
    long_gap_km: float = LONG_GAP_KM,
    searched: Collection[str] | None = None,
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

    if stretch_km and to_km > from_km:
        spans = max(1, math.ceil((to_km - from_km) / stretch_km - 1e-9))
        width = stretch_km
    else:
        spans = max(1, quota or 1)
        width = (to_km - from_km) / spans if to_km > from_km else 1.0
    by_span: dict[int, list[RankedPlace]] = {}
    span_of: dict[str, int] = {}
    for unit in units:
        index = min(int((unit.at_km - from_km) / width), spans - 1) if width else 0
        by_span.setdefault(index, []).append(unit)
        span_of[unit.ref] = index
    for members in by_span.values():
        members.sort(key=lambda e: _key(e, priority, funnel.resupply))

    dependencies = (
        _dependencies(
            entries,
            [c for c in funnel.categories if searched is None or c in searched],
            from_km,
            to_km,
            long_gap_km,
        )
        if funnel.resupply
        else []
    )
    ranks: dict[str, tuple[int, int]] = {}
    triggers: dict[str, str] = {}

    def take(entry: RankedPlace, trigger: str) -> None:
        if entry.ref not in ranks:
            ranks[entry.ref] = (len(ranks) + 1, span_of[entry.ref])
            triggers[entry.ref] = trigger

    # Funnel B: the rider's stated need first, the best of each stretch; then
    # the safety trigger, each long gap's one cover along the route.
    if funnel.resupply and stretch_km:
        for index in sorted(by_span):
            take(by_span[index][0], "need")
    by_ref = {u.ref: u for u in units}
    for gap in dependencies:
        if gap.covered_by in by_ref:
            take(by_ref[gap.covered_by], "dependency")
    depth = 0
    while len(ranks) < len(units):
        for index in sorted(by_span):
            if depth < len(by_span[index]):
                take(by_span[index][depth], "spread")
        depth += 1

    entries = [
        e.model_copy(
            update={
                "rank": ranks[e.ref][0],
                "span": ranks[e.ref][1],
                "trigger": triggers[e.ref] if funnel.resupply else None,
            }
        )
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
        stretch_km=stretch_km if funnel.resupply else None,
        dependencies=dependencies,
    )


def _dependencies(
    entries: Sequence[RankedPlace],
    categories: Sequence[str],
    from_km: float,
    to_km: float,
    long_gap_km: float,
) -> list[DependencyGap]:
    """Each service's long gaps among the kept places, and their single cover.

    A gap runs between consecutive kept places of one service, the day's ends
    included. Past ``long_gap_km``, the kept places of the other services
    inside it are D-35's coverage; one is a dependency, none is a gap nothing
    covers -- reported, with nothing to research.
    """
    kept = [e for e in entries if e.cut is None]
    found: list[DependencyGap] = []
    for category in categories:
        marks = sorted(e.at_km for e in kept if category in e.categories)
        bounds = [from_km, *marks, to_km]
        for lo, hi in itertools.pairwise(bounds):
            if hi - lo <= long_gap_km:
                continue
            covering = sorted(
                (e for e in kept if category not in e.categories and lo < e.at_km < hi),
                key=lambda e: e.at_km,
            )
            if len(covering) > 1:
                continue
            found.append(
                DependencyGap(
                    category=category,
                    from_km=round(lo, 3),
                    to_km=round(hi, 3),
                    length_km=round(hi - lo, 3),
                    covered_by=covering[0].ref if covering else None,
                )
            )
    return sorted(found, key=lambda g: (g.from_km, g.category))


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
    unsearchable: list[dict[str, Any]] = []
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
            if held and held.cut == "unnamed":
                unsearchable.append(
                    {
                        "topic": topic.name,
                        "candidate_ref": candidate.ref(),
                        "selected_by": candidate.selected_by,
                    }
                )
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
    if unsearchable:
        refs = ", ".join(u["candidate_ref"] for u in unsearchable[:10])
        issues.append(
            Issue(
                code="research_candidate_unsearchable",
                severity="warning",
                message=(
                    f"{len(unsearchable)} candidates the ranking cut as unnamed are in the "
                    f"plan: {refs}. An unnamed place has nothing to search, so a worker "
                    "spends nothing on it and reports it nothing_searchable. A rider who "
                    "wants the stop gets it through resolve-stops and placement; the "
                    "ranking's pass_by list offers such places unresearched."
                ),
                detail={"candidates": unsearchable[:20], "total": len(unsearchable)},
            )
        )
    return plan, issues
