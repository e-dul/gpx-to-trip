"""The order of a topic's ranked places, and the clusters and pass-by list read from it (D-78).

The order: the rider's interest, then whether research can start from the
place (a ``wikipedia`` or ``wikidata`` tag), then the day's spread
(``ranking`` fills it). A cluster is a run of dense kilometres, ranked once,
its representative the member the order puts first, so clusters and the order
live together. The pass-by list is what the cut left out that the day still
passes: a view and nothing to settle.

Pure, like ``ranking``: no file or network input or output.
"""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Sequence
from typing import Any

from gpx_to_trip.models.ranking import ClusterBin, RankedCluster, RankedPlace, TopicRanking
from gpx_to_trip.name_rule import name_match
from gpx_to_trip.place_rules import priority_rank
from gpx_to_trip.utils.geo import Point, haversine_m

__all__ = [
    "CLUSTER_FACTOR",
    "PASS_BY_PER_DAY",
    "REFERENCE_TAGS",
    "SHOP_CATEGORIES",
    "SUMMARY_TIER_SIZE",
    "alternatives",
    "find_clusters",
    "name_only",
    "order_group",
    "order_key",
    "pass_by_list",
    "summary_tier",
]

# A cluster is a run of consecutive 1 km bins (D-23) each holding at least this
# many times the day's median count per occupied kilometre, counted in reach.
# A starting figure, measured on two routes (D-78): x3 to x4 holds Bardo,
# the fortress, Krzyżowa and Świdnica on route 1; above x3 route 2 loses
# Skarszyn, then Pałac Kornów. Kept at x3 after route 2's two runs (D-78).
CLUSTER_FACTOR = 3.0
CLUSTER_BIN_KM = 1.0
# A centre is several places to see, not one: a dense kilometre whose places
# the cut removed all but one of (unnamed ponds and a viewpoint) is no cluster.
CLUSTER_MIN_MEMBERS = 2
# The bins a ranking reports beside its clusters: the dense ones and those
# within this share of the threshold, so a near-miss is visible when fitting.
CLUSTER_REPORT_SHARE = 0.5

# The tags research can start from, and the prefetch can fetch: what puts a
# place in the first band of the order and chooses the member that stands for a
# cluster. ``website`` is not one: it lifted a restaurant in a listed building.
REFERENCE_TAGS = frozenset({"wikipedia", "wikidata"})

# The services that are a shop. Water is an addition beside them, not the
# base: inside a stretch a shop ranks before a tap.
SHOP_CATEGORIES = frozenset({"food", "supplies"})

# A cluster's tier 2: the members after the representative carrying a
# reference, given their summary and no research (D-78). Ten, monitored: five
# cut Świdnica's tagged members after its fifth, Kościół Pokoju sixth before
# the heritage key, at +2 fetches on route 1 and none on route 2 for ten.
SUMMARY_TIER_SIZE = 10

# Within this a place the name rule matches to a pick is the pick mapped again,
# not its alternative: one fort was three objects at one kilometre (D-78). The
# geosearch's radius, the distance the name rule is already trusted over.
SAME_PLACE_M = 300.0

# What a pass-by is: a place with a view and nothing to settle. Unnamed, so
# the cut kept it from research, and in reach, so the day passes it.
PASS_BY_KINDS: tuple[tuple[str, str], ...] = (
    ("tourism", "viewpoint"),
    ("natural", "peak"),
    ("natural", "saddle"),
    ("mountain_pass", "yes"),
)
# D-27's handful: a list longer than this is a list, which the slice must not
# become.
PASS_BY_PER_DAY = 5


def _band(entry: RankedPlace) -> int:
    """0 for a place research can start from (``REFERENCE_TAGS``), 1 for the rest."""
    return 0 if REFERENCE_TAGS & entry.tags.keys() else 1


def order_group(entry: RankedPlace, priority: Sequence[str]) -> tuple[int, int]:
    """The rider's interest, then the starting point: the rounds the spread runs in."""
    return (
        min(priority_rank(c, priority, entry.tags, entry.ref) for c in entry.categories),
        _band(entry),
    )


def order_key(
    entry: RankedPlace, priority: Sequence[str], shops_first: bool = False
) -> tuple[Any, ...]:
    """The order inside a span: the rider's priority, a starting point, a name, then the nearer.

    For the services a shop comes before a tap after the priority: water is an
    addition beside the shops, not the base. A ``heritage=1`` place, a world
    heritage site, comes before the nearer among places alike so far: by
    distance alone Świdnica's Kościół Pokoju came 7th of its cluster's 37
    (D-78). The one key orders a span and chooses a cluster's
    representative.
    """
    interest, band = order_group(entry, priority)
    return (
        interest,
        0 if not shops_first or SHOP_CATEGORIES & set(entry.categories) else 1,
        band,
        0 if entry.name else 1,
        0 if entry.tags.get("heritage") == "1" else 1,
        entry.offset_m,
        entry.at_km,
        entry.osm_id,
    )


def find_clusters(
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
    a cluster and left the fortress out at every factor (D-78). A run
    with fewer than ``CLUSTER_MIN_MEMBERS`` places the cut kept is no cluster.

    The members are what the cut kept, and the representative is the member
    the order puts first (``_key``): the rider's interest, then a reference the
    prefetch can fetch (``wikipedia``, ``wikidata``), then a name, then a
    world heritage site, then the nearer. A centre's brief is settled from its representative's summary, and
    on route 2 the nearest member stood for Żmigród where the castle carried
    the article; under an attraction priority a peak with a Wikidata tag no
    longer stands for a cluster of attractions. Not a prominence score: which
    member is the most notable is not decided here.

    Also returned: the dense and near-miss bins with their counts, and the
    threshold, so the factor can be fitted from the ranking itself.
    """

    def bin_of(entry: RankedPlace) -> int:
        return int(entry.at_km // CLUSTER_BIN_KM)

    counts: Counter[int] = Counter(bin_of(e) for e in entries)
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
        inside = [e for e in entries if run[0] <= bin_of(e) <= run[-1]]
        kept = sorted((e for e in inside if e.cut is None), key=lambda e: order_key(e, priority))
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


def pass_by_list(topic: TopicRanking, from_km: float, to_km: float) -> tuple[list[str], int]:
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


def summary_tier(
    cluster: RankedCluster, entries: Sequence[RankedPlace], own: Sequence[str] = ()
) -> list[str]:
    """A cluster's tier 2: the next members after its representative with a reference.

    In the cluster's own order, up to ``SUMMARY_TIER_SIZE``. ``own`` are the
    members the rider named, each its own entry and so no tier's (D-78).
    """
    by_ref = {e.ref: e for e in entries}
    tier = []
    for ref in cluster.members:
        entry = by_ref.get(ref)
        if ref == cluster.representative or ref in own or entry is None:
            continue
        if REFERENCE_TAGS & entry.tags.keys():
            tier.append(ref)
        if len(tier) == SUMMARY_TIER_SIZE:
            break
    return tier


def name_only(cluster: RankedCluster, topic: TopicRanking) -> int:
    """How many members are tier 3, the name alone: not the representative, tier 2, or ranked."""
    tier = set(cluster.summary_tier)
    return sum(
        1
        for ref in cluster.members
        if ref != cluster.representative
        and ref not in tier
        and (entry := topic.place(ref)) is not None
        and entry.rank is None
    )


def _same_place(a: RankedPlace, b: RankedPlace) -> bool:
    """Whether ``b`` is ``a`` mapped as another object: the name rule's match, near."""
    if not (a.name and b.name):
        return False
    if haversine_m(Point(a.lat, a.lon), Point(b.lat, b.lon)) > SAME_PLACE_M:
        return False
    return name_match(a.name, b.name) is None or name_match(b.name, a.name) is None


def alternatives(ranked: Sequence[RankedPlace], reach: int) -> dict[str, str]:
    """Each sight pick's alternative, by ref: the next of its span that is not a pick (D-78).

    The picks are the first ``reach`` of ``ranked`` (in rank order). A rider's
    stop has none: the rider chose it. Every other pick takes the next place of
    its span by rank that is no pick, no other pick's alternative, and not the
    pick itself mapped again (``_same_place``); where its span runs out it has
    none, never one from a neighbouring span.
    """
    picks = list(ranked[:reach])
    taken = {p.ref for p in picks}
    found: dict[str, str] = {}
    for pick in picks:
        if pick.trigger == "rider":
            continue
        for entry in ranked[reach:]:
            if entry.span != pick.span or entry.ref in taken or _same_place(pick, entry):
                continue
            found[pick.ref] = entry.ref
            taken.add(entry.ref)
            break
    return found
