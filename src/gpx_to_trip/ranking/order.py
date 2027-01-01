"""The order of a topic's ranked places, and the clusters and pass-by list read from it (D-78).

The order: the rider's interest, then whether research can start from the
place (a ``wikipedia`` or ``wikidata`` tag), then the day's spread
(``ranking.cut`` fills it). A cluster is a dense core of sights on the ground, ranked once,
its representative the member the order puts first, so clusters and the order
live together. The pass-by list is what the cut left out that the day still
passes: a view and nothing to settle.

Pure, like ``ranking.cut``: no file or network input or output.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from gpx_to_trip.constants.research import CLUSTER_CORE_SIGHTS, CLUSTER_REACH_M
from gpx_to_trip.models.ranking import RankedCluster, RankedPlace, TopicRanking
from gpx_to_trip.models.stops import DenseArea
from gpx_to_trip.name_rule import name_match
from gpx_to_trip.place_rules import priority_rank
from gpx_to_trip.utils.geo import Point, haversine_m

__all__ = [
    "alternatives",
    "cluster_at",
    "cluster_places",
    "dense_area",
    "find_clusters",
    "order_group",
    "order_key",
    "pass_by_list",
]

# The tags research can start from, and the prefetch can fetch: what puts a
# place in the first band of the order and chooses the member that stands for a
# cluster. ``website`` is not one: it lifted a restaurant in a listed building.
_REFERENCE_TAGS = frozenset({"wikipedia", "wikidata"})

# The services that are a shop. Water is an addition beside them, not the
# base: inside a stretch a shop ranks before a tap.
_SHOP_CATEGORIES = frozenset({"food", "supplies"})

# How many of a cluster's places the rider is shown, in the ranked order (D-78a).
_CLUSTER_SHOWN = 10

# Within this a place the name rule matches to a pick is the pick mapped again,
# not its alternative: one fort was three objects at one kilometre (D-78). The
# geosearch's radius, the distance the name rule is already trusted over.
_SAME_PLACE_M = 300.0

# What a pass-by is: a place with a view and nothing to settle. Unnamed, so
# the cut kept it from research, and in reach, so the day passes it.
_PASS_BY_KINDS: tuple[tuple[str, str], ...] = (
    ("tourism", "viewpoint"),
    ("natural", "peak"),
    ("natural", "saddle"),
    ("mountain_pass", "yes"),
)
# D-27's handful: a list longer than this is a list, which the slice must not
# become.
_PASS_BY_PER_DAY = 5


def _band(entry: RankedPlace) -> int:
    """0 for a place research can start from (``_REFERENCE_TAGS``), 1 for the rest."""
    return 0 if _REFERENCE_TAGS & entry.tags.keys() else 1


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
        0 if not shops_first or _SHOP_CATEGORIES & set(entry.categories) else 1,
        band,
        0 if entry.name else 1,
        0 if entry.tags.get("heritage") == "1" else 1,
        entry.offset_m,
        entry.at_km,
        entry.osm_id,
    )


def find_clusters(entries: Sequence[RankedPlace], priority: Sequence[str]) -> list[RankedCluster]:
    """The dense cores among the sights the cut kept, each a ranking entry of its own (D-78a).

    A sight is **core** when ``CLUSTER_CORE_SIGHTS`` of them, itself included,
    are within ``CLUSTER_REACH_M`` of it. Core sights within that reach of each
    other are one cluster, however far it runs; a sight within reach of a core
    one is its edge, which extends it no further, and goes to the nearest core
    where two clusters reach it. So a place is in one cluster at most, and one
    left with fewer sights than a core needs is none. Distances are on the
    ground: two places passed at one kilometre, far apart on either side of the
    track, are not neighbours.

    The representative is the member the order puts first (``order_key``): the
    rider's interest, then a reference the prefetch can fetch, then a name,
    then a world heritage site, then the nearer. Not a prominence score: which
    member is the most notable is not decided here.
    """
    kept = sorted((e for e in entries if e.cut is None), key=lambda e: (e.lat, e.lon, e.ref))
    near = _neighbours(kept)
    core = [len(reached) + 1 >= CLUSTER_CORE_SIGHTS for reached in near]
    group: dict[int, int] = {}
    for start in range(len(kept)):
        if not core[start] or start in group:
            continue
        group[start] = start
        waiting = [start]
        while waiting:
            for other in near[waiting.pop()]:
                if core[other] and other not in group:
                    group[other] = start
                    waiting.append(other)
    members: dict[int, list[RankedPlace]] = {}
    for index, entry in enumerate(kept):
        home = group.get(index)
        if home is None:
            cores = [(metres, other) for other, metres in near[index].items() if core[other]]
            if not cores:
                continue
            home = group[min(cores)[1]]
        members.setdefault(home, []).append(entry)
    clusters = []
    for found in members.values():
        if len(found) < CLUSTER_CORE_SIGHTS:
            continue
        found.sort(key=lambda e: order_key(e, priority))
        clusters.append(
            RankedCluster(
                # By its representative: two clusters can share their kilometres.
                id=f"cluster-{found[0].ref.replace('/', '-')}",
                from_km=min(e.at_km for e in found),
                to_km=max(e.at_km for e in found),
                members=[e.ref for e in found],
                representative=found[0].ref,
            )
        )
    return sorted(clusters, key=lambda c: (c.from_km, c.to_km, c.id))


def _neighbours(places: Sequence[RankedPlace]) -> list[dict[int, float]]:
    """Each place's others within ``CLUSTER_REACH_M``, by index, in metres; ``places`` by latitude."""
    points = [Point(lat=p.lat, lon=p.lon) for p in places]
    near: list[dict[int, float]] = [{} for _ in places]
    for i, here in enumerate(points):
        for j in range(i + 1, len(points)):
            # Past the reach by latitude alone: every later one is too.
            if haversine_m(here, Point(lat=points[j].lat, lon=here.lon)) > CLUSTER_REACH_M:
                break
            metres = haversine_m(here, points[j])
            if metres <= CLUSTER_REACH_M:
                near[i][j] = near[j][i] = metres
    return near


def cluster_at(
    at_km: float, clusters: Sequence[RankedCluster], entries: Sequence[RankedPlace]
) -> RankedCluster | None:
    """The cluster a position on the track stands in, or None (D-78).

    A position is a kilometre and no point on the ground, so it is in reach of
    a cluster where the track passes one of its members within
    ``CLUSTER_REACH_M`` of it. Of several, the one with the member nearest to
    get to: along the track, then out to it.
    """
    by_ref = {e.ref: e for e in entries}
    reached = []
    for cluster in clusters:
        ways = [
            (along + by_ref[ref].offset_m, cluster.id)
            for ref in cluster.members
            if (along := abs(by_ref[ref].at_km - at_km) * 1000.0) <= CLUSTER_REACH_M
        ]
        if ways:
            reached.append((min(ways), cluster))
    return min(reached, key=lambda found: found[0])[1] if reached else None


def pass_by_list(topic: TopicRanking, from_km: float, to_km: float) -> tuple[list[str], int]:
    """A handful of unnamed views the day passes, spread over it (D-27)."""
    eligible = [
        p
        for p in topic.places
        if p.cut == "unnamed" and any(p.tags.get(k) == v for k, v in _PASS_BY_KINDS)
    ]
    if not eligible:
        return [], 0
    width = (to_km - from_km) / _PASS_BY_PER_DAY if to_km > from_km else 1.0
    by_span: dict[int, list[RankedPlace]] = {}
    for place in eligible:
        index = min(int((place.at_km - from_km) / width), _PASS_BY_PER_DAY - 1)
        by_span.setdefault(index, []).append(place)
    chosen = [min(members, key=lambda p: p.offset_m).ref for _, members in sorted(by_span.items())]
    return chosen, len(eligible) - len(chosen)


def cluster_places(cluster: RankedCluster, topic: TopicRanking) -> tuple[list[RankedPlace], int]:
    """What the rider is shown of a cluster, its first places in ranked order, and how many more.

    The representative is one of them and marked as nothing: the rider picks
    (D-78a). A member ranked on its own, a place the rider named, is theirs
    already and neither shown nor counted.
    """
    by_ref = {p.ref: p for p in topic.places}
    held = [
        place
        for ref in cluster.members
        if (place := by_ref.get(ref)) is not None
        and (place.rank is None or ref == cluster.representative)
    ]
    return held[:_CLUSTER_SHOWN], max(0, len(held) - _CLUSTER_SHOWN)


def dense_area(cluster: RankedCluster, entries: Iterable[RankedPlace]) -> DenseArea:
    """A cluster as the area a rider is offered: its town, its stretch, its sights (D-78a, D-83).

    Named by the sight nearest the track, where the rider would turn off to it.
    """
    members = set(cluster.members)
    nearest = min((e for e in entries if e.ref in members), key=lambda e: (e.offset_m, e.ref))
    return DenseArea(
        ref=nearest.ref,
        settlement=cluster.settlement,
        from_km=cluster.from_km,
        to_km=cluster.to_km,
        sights=len(cluster.members),
        offset_m=nearest.offset_m,
    )


def _same_place(a: RankedPlace, b: RankedPlace) -> bool:
    """Whether ``b`` is ``a`` mapped as another object: the name rule's match, near."""
    if not (a.name and b.name):
        return False
    if haversine_m(Point(a.lat, a.lon), Point(b.lat, b.lon)) > _SAME_PLACE_M:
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
