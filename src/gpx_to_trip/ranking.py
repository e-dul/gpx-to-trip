"""The cut and the order of the research funnel: what is cut, and the order of the rest.

Code ranks and the planner selects (D-78). Per
topic, over one day's span:

1. **The cut, on facts discovery already holds.** Declined by the rider
   (D-67), or -- for the places to see -- unnamed. A minor kind is no reason:
   the pass holds one only where the request asked for it (D-84). What the cut
   drops is not deleted: it stays in the ranking with its reason, a discovery
   candidate eligible for placement and for the pass-by list, and the planner
   may still take one with a note -- all but a declined place, which nothing
   offers again.
2. **The order: the rider's stops, then priority, then a starting point, then
   spread.** No score on the tags: a tag score put the fortress 39th (D-78).
   The stops of the selected day a request line asked for head each topic, in
   route order, a cluster standing for the position inside it. The rest is
   ordered by the rider's interest (D-53) and then by whether research can
   start from the place (a ``wikipedia`` or ``wikidata`` tag); inside each of
   those bands the day is cut into one equal span per retrieval of the topic's
   quota and the spans are filled round-robin, so the order bites where the
   ranking holds more than the quota admits. A run of dense kilometres is a
   cluster, ranked once, its representative the member the order puts first.

Funnel B, the services, ranks first where the selected day turns on a
service (D-88): the day's meal (``meal``), then the one option of each
stretch between its stops whose backups hold one (``sole_backup``). A stretch
whose backups hold none is reported with nothing to research. The trigger is
the ranking's, not the worker's.

``CLUSTER_FACTOR`` is a starting figure, kept unfitted after two runs on
route 2 (D-78 records what the runs showed). No offset cuts a place: the category radius discovery
searched is the one bound (D-86).
No file or network input or output: the caller reads the documents.
"""

from __future__ import annotations

import statistics
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .models.plan import DayPlan
from .models.ranking import CandidateRanking, ClusterBin, RankedCluster, RankedPlace, TopicRanking
from .models.request import RouteInterval
from .models.research import ResearchPlan, ResearchTopic
from .models.stages import StageVariant
from .models.stops import PlannedStop, StretchBackups
from .pacing import DEFAULT_FLAT_SPEED_KMH
from .places import Place, priority_rank
from .result import Issue, Refusal
from .text import fold

__all__ = [
    "CLUSTER_FACTOR",
    "FUNNELS",
    "PASS_BY_PER_DAY",
    "Funnel",
    "RankingQuery",
    "apply_ranking",
    "interval_km",
    "query_checks",
    "query_ranking",
    "rank_candidates",
    "ranked_day",
    "ranking_issues",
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
    selected: DayPlan | None = None,
    selection: str | None = None,
    variant_id: str | None = None,
    meal_window_km: float | None = None,
    declined: Sequence[str] = (),
) -> CandidateRanking:
    """Each funnel's cut and order over the day's span, and the day's pass-by list.

    ``quotas`` is the budget's quota per worker: a topic's spans are one per
    retrieval. ``source_ids`` are the discovery sources per category, carried
    so a brief cites them (D-41). ``selected`` is the selected variant's day,
    whose meal and backups trigger the services (D-88); ``selection`` and
    ``variant_id`` name where it was read. ``meal_window_km`` is the merge
    window either side of a meal, A-18's quarter hour at the trip's pace: where
    the meal's food is looked for when its place serves no meal. ``declined``
    are the request's declined refs, cut under their own reason.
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
            selected=selected,
            meal_window_km=meal_window_km,
            declined=frozenset(declined),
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
        selection=selection,
        variant_id=variant_id,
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


def _cut(entry: RankedPlace, funnel: Funnel, declined: frozenset[str]) -> str | None:
    """The cut's reason for keeping ``entry`` out of research, or None.

    The rider's decline comes first: it is the one reason no note overrides.
    """
    if entry.ref in declined:
        return "declined"
    if funnel.unnamed_is_cut and not entry.name:
        return "unnamed"
    return None


def _band(entry: RankedPlace) -> int:
    """0 for a place research can start from (``REFERENCE_TAGS``), 1 for the rest."""
    return 0 if REFERENCE_TAGS & entry.tags.keys() else 1


def _group(entry: RankedPlace, priority: Sequence[str]) -> tuple[int, int]:
    """The rider's interest, then the starting point: the rounds the spread runs in."""
    return (
        min(priority_rank(c, priority, entry.tags, entry.ref) for c in entry.categories),
        _band(entry),
    )


def _key(entry: RankedPlace, priority: Sequence[str], shops_first: bool = False) -> tuple[Any, ...]:
    """The order inside a span: the rider's priority, a starting point, a name, then the nearer.

    For the services a shop comes before a tap after the priority: water is an
    addition beside the shops, not the base. The one key orders a span and
    chooses a cluster's representative.
    """
    interest, band = _group(entry, priority)
    return (
        interest,
        0 if not shops_first or SHOP_CATEGORIES & set(entry.categories) else 1,
        band,
        0 if entry.name else 1,
        entry.offset_m,
        entry.at_km,
        entry.osm_id,
    )


def _rider_stops(
    selected: DayPlan,
    entries: Sequence[RankedPlace],
    clusters: Sequence[RankedCluster],
) -> tuple[list[str], list[str]]:
    """What the rider's stops lift, in route order: the places, and the units that stand for them.

    A stop a request line asked for (``candidate_id``): resolved to a place it
    lifts that place as its own entry, a cluster's member included -- the rider
    named it, not the centre; resolved to a position inside a cluster's span it
    lifts the cluster, by its representative; a position outside every cluster
    lifts nothing. Only what the topic holds and the cut kept can be lifted: a
    declined or unnamed place stays cut. Returns the refs of the lifted places
    and, in order, the refs the topic ranks first.
    """
    held = {e.ref: e for e in entries if e.cut is None}
    places: list[str] = []
    lifted: list[str] = []
    for stop in sorted(
        (s for s in selected.stops if s.candidate_id is not None), key=lambda s: s.at_km or 0.0
    ):
        ref: str | None = None
        if stop.resolution == "place" and stop.placement and stop.placement.place_ref in held:
            ref = stop.placement.place_ref
            places.append(ref)
        elif stop.resolution == "position" and stop.at_km is not None:
            cluster = next((c for c in clusters if c.from_km <= stop.at_km <= c.to_km), None)
            ref = cluster.representative if cluster is not None else None
        if ref is not None and ref not in lifted:
            lifted.append(ref)
    return places, lifted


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
    selected: DayPlan | None = None,
    meal_window_km: float | None = None,
    declined: frozenset[str] = frozenset(),
) -> TopicRanking:
    everything = _entries(discovered, funnel.categories, source_ids)
    inside = [e for e in everything if from_km <= e.at_km <= to_km]

    cut_counts: Counter[str] = Counter()
    entries: list[RankedPlace] = []
    for entry in inside:
        reason = _cut(entry, funnel, declined)
        if reason is not None:
            cut_counts[reason] += 1
        entries.append(entry.model_copy(update={"cut": reason}))

    clusters, cluster_bins, threshold = (
        _clusters(entries, from_km, to_km, priority, cluster_factor)
        if funnel.clusters
        else ([], [], None)
    )
    member_of = {ref: c.id for c in clusters for ref in c.members}
    entries = [e.model_copy(update={"cluster": member_of.get(e.ref)}) for e in entries]
    representatives = {c.representative for c in clusters if c.representative}
    rider_places, rider_lift = (
        _rider_stops(selected, entries, clusters) if selected is not None else ([], [])
    )
    # A place the rider named is its own entry even where a cluster absorbed it.
    units = [
        e
        for e in entries
        if e.cut is None
        and (e.cluster is None or e.ref in representatives or e.ref in rider_places)
    ]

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

    thin = _thin_stretches(selected) if selected is not None and funnel.resupply else []
    ranks: dict[str, tuple[int, int]] = {}
    triggers: dict[str, str] = {}

    def take(entry: RankedPlace, trigger: str) -> None:
        if entry.ref not in ranks:
            ranks[entry.ref] = (len(ranks) + 1, span_of[entry.ref])
            triggers[entry.ref] = trigger

    by_ref = {u.ref: u for u in units}
    # The rider's stops head the funnel, in route order (D-78).
    for ref in rider_lift:
        if ref in by_ref:
            take(by_ref[ref], "rider")
    # Funnel B: where the selected day turns on a service (D-88) -- its meal,
    # then the one option of each stretch between its stops that holds one.
    if selected is not None and funnel.resupply:
        for stop in _meals(selected):
            meal = _meal_place(stop, units, priority, meal_window_km)
            if meal is not None:
                take(meal, "meal")
        for stretch in thin:
            sole = _backup_ref(stretch)
            if sole in by_ref:
                take(by_ref[sole], "sole_backup")
    # The spread runs once per round -- the rider's interest, then the starting
    # point -- so every place of an earlier round ranks before any of a later one.
    for group in sorted({_group(u, priority) for u in units}):
        rounds = {
            index: [u for u in members if _group(u, priority) == group]
            for index, members in by_span.items()
        }
        for depth in range(max(map(len, rounds.values()), default=0)):
            for index in sorted(rounds):
                if depth < len(rounds[index]):
                    take(rounds[index][depth], "spread")

    entries = [
        e.model_copy(
            update={
                "rank": ranks[e.ref][0],
                "span": ranks[e.ref][1],
                "trigger": triggers[e.ref]
                if funnel.resupply or triggers[e.ref] == "rider"
                else None,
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
        outside_span=len(everything) - len(inside),
        thin_stretches=thin,
    )


def _thin_stretches(selected: DayPlan) -> list[StretchBackups]:
    """The day's stretches between stops whose backups hold one option or none."""
    return [stretch for stretch in selected.backups or [] if stretch.found <= 1]


def _backup_ref(stretch: StretchBackups) -> str | None:
    """The OSM ref of a stretch's one backup."""
    if stretch.found != 1 or not stretch.places:
        return None
    backup = stretch.places[0]
    return f"{backup.osm_type}/{backup.osm_id}"


def _meals(selected: DayPlan) -> list[PlannedStop]:
    """The day's stops that are its meal, a merged one included (D-85)."""
    return [stop for stop in selected.stops if stop.kind == "meal" or "meal" in stop.purposes]


def _meal_place(
    stop: PlannedStop,
    units: Sequence[RankedPlace],
    priority: Sequence[str],
    window_km: float | None = None,
) -> RankedPlace | None:
    """What research takes for a meal: its own place, else the best food in its window.

    The place the meal took where it is a service. Otherwise the first food
    place by the order inside the meal's window: an area's span, a
    position's search window, or ``window_km`` either side of a place that
    serves no meal -- the rider's lake, which a meal folded into (D-85). None
    where the window holds no food, or none is known.
    """
    by_ref = {u.ref: u for u in units}
    if stop.placement is not None and stop.placement.place_ref in by_ref:
        return by_ref[stop.placement.place_ref]
    if stop.span is not None:
        lo, hi = stop.span.from_km, stop.span.to_km
    elif stop.search is not None and stop.search.window_km:
        lo, hi = stop.search.window_km
    elif stop.at_km is not None and window_km is not None:
        lo, hi = stop.at_km - window_km, stop.at_km + window_km
    else:
        return None
    food = [u for u in units if "food" in u.categories and lo <= u.at_km <= hi]
    return min(food, key=lambda u: _key(u, priority, True)) if food else None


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
    a cluster and left the fortress out at every factor (D-78). A run
    with fewer than ``CLUSTER_MIN_MEMBERS`` places the cut kept is no cluster.

    The members are what the cut kept, and the representative is the member
    the order puts first (``_key``): the rider's interest, then a reference the
    prefetch can fetch (``wikipedia``, ``wikidata``), then a name, then the
    nearer. A centre's brief is settled from its representative's summary, and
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
        kept = sorted((e for e in inside if e.cut is None), key=lambda e: _key(e, priority))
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


@dataclass(frozen=True)
class RankingQuery:
    """The entries of a stored ranking that answer one query, per topic (D-94).

    The closest existing type is :class:`~gpx_to_trip.models.TopicRanking`,
    which holds every entry of a topic; it cannot hold the invariant this
    exists for: **one bounded page of it, each entry with its standing** --
    ranked, cut, or absorbed into a cluster and which member stands for it --
    so a reader finds rank 16 or a missing name without reading the document.
    """

    topics: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {"topics": self.topics}


def _standing(place: RankedPlace) -> str:
    if place.rank is not None:
        return "ranked"
    if place.cut is not None:
        return "cut"
    if place.cluster is not None:
        return "absorbed"
    return "unranked"


def _ranking_row(topic: TopicRanking, place: RankedPlace) -> dict[str, Any]:
    cluster = next((c for c in topic.clusters if c.id == place.cluster), None)
    representative = (
        topic.place(cluster.representative)
        if cluster is not None and cluster.representative not in (None, place.ref)
        else None
    )
    return {
        "ref": place.ref,
        "name": place.name,
        "at_km": place.at_km,
        "offset_m": place.offset_m,
        "categories": place.categories,
        "standing": _standing(place),
        "rank": place.rank,
        "cut": place.cut,
        "cluster": place.cluster,
        "represented_by": (
            {"ref": representative.ref, "name": representative.name}
            if representative is not None
            else None
        ),
        "trigger": place.trigger,
    }


def query_ranking(
    ranking: CandidateRanking,
    *,
    topic: str | None = None,
    from_rank: int = 1,
    name: str | None = None,
    refs: Sequence[str] = (),
    limit: int = 20,
) -> RankingQuery:
    """One page of a stored ranking per topic, or the entries a name or ref finds.

    With neither ``name`` nor ``refs``, a topic's ranked entries in rank order
    from ``from_rank``, ``limit`` of them, and ``next_rank`` for the page after
    (None at the end). With either, every entry of the topic it matches,
    whatever its standing, so an entry the order does not hold says why: cut,
    or absorbed into a cluster another member stands for. A name matches by
    its folded words, as ``query-places``' does.
    """
    wanted = fold(name) if name else None
    out = []
    for entry in ranking.topics:
        if topic is not None and entry.worker != topic:
            continue
        if wanted is None and not refs:
            matched = [p for p in entry.ranked() if (p.rank or 0) >= from_rank]
        else:
            matched = [
                p
                for p in entry.places
                if p.ref in refs or (wanted is not None and wanted in fold(p.name or ""))
            ]
            matched.sort(key=lambda p: (p.rank is None, p.rank or 0, p.at_km))
        listed = matched[:limit]
        rest = matched[limit:]
        out.append(
            {
                "worker": entry.worker,
                "ranked": len(entry.ranked()),
                "matched": len(matched),
                "listed": len(listed),
                "next_rank": (rest[0].rank if wanted is None and not refs and rest else None),
                "entries": [_ranking_row(entry, p) for p in listed],
            }
        )
    return RankingQuery(out)


def apply_ranking(
    plan: ResearchPlan, ranking: CandidateRanking | None, ranking_path: str | None
) -> tuple[ResearchPlan, list[Issue]]:
    """Name the ranking the plan selected from, rank its candidates, report departures.

    A plan with no ranking in the run is refused: the cut and the order are the deep
    pass's precondition (D-77). So is a ranking of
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
        # The rider's lifted entries head the order and are the rider's reason:
        # the planner's candidates are counted past them, never among them.
        lifted = sum(1 for p in order.values() if p.trigger == "rider")
        within = lifted + sum(
            1 for c in planner if c.ref() in order and order[c.ref()].trigger != "rider"
        )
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
            if candidate.selected_by != "planner" or (entry and entry.trigger == "rider"):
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


def ranked_day(variant: StageVariant, day: int) -> DayPlan:
    """The selected variant's day a ranking is for, or the refusal naming the days it has."""
    found = next((d for d in variant.days if d.day == day), None)
    if found is None:
        raise Refusal(
            "ranking_day_not_selected",
            f"The selected variant {variant.variant_id} has "
            f"{len(variant.days)} day(s) and no day {day}.",
        )
    return found


def ranking_issues(day: DayPlan, ranking: CandidateRanking) -> list[Issue]:
    """A day with no backups to trigger services from, or stretches whose backups hold none.

    Without backups only the day's meal triggers a service (D-88); a stretch
    whose backups found nothing has nothing to research, and the report lists it.
    """
    if day.backups is None:
        return [
            Issue(
                code="ranking_without_backups",
                severity="warning",
                message=(
                    f"Day {day.day} of the selection carries no backups: it was proposed "
                    "without a discovery pass. Only its meal triggers a "
                    "service; propose-stages and select-variant again for the rest (D-88)."
                ),
                detail={"day": day.day},
            )
        ]
    services = ranking.topic("research-services")
    empty = [s for s in services.thin_stretches if s.found == 0] if services else []
    if not empty:
        return []
    return [
        Issue(
            code="stretch_without_backups",
            severity="info",
            message=(
                f"{len(empty)} stretch(es) between day {day.day}'s stops hold no "
                "food or supplies discovered: "
                + ", ".join(f"km {s.from_km:g}-{s.to_km:g}" for s in empty[:10])
                + ". Nothing to research there; the report lists them."
            ),
            detail={"stretches": [s.model_dump() for s in empty[:20]]},
        )
    ]


def query_checks(ranking: CandidateRanking, topic: str | None, from_rank: int) -> None:
    """Refuse a topic the ranking does not hold, or a first rank below one."""
    workers = [t.worker for t in ranking.topics]
    if topic is not None and topic not in workers:
        raise Refusal(
            "unknown_topic",
            f"The ranking holds no topic {topic!r}; its topics are {', '.join(workers)}.",
        )
    if from_rank < 1:
        raise Refusal("from_rank_invalid", "--from-rank is at least 1.")
