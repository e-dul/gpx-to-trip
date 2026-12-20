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
The order and the clusters are ``ranking.order``; reading a ranking back and
applying a plan to it is ``ranking.selection``.
No file or network input or output: the caller reads the documents.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence

from gpx_to_trip.constants.research import CLUSTER_FACTOR, FUNNELS, Funnel
from gpx_to_trip.day.stops import day_part_on
from gpx_to_trip.models.base import place_ref
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.ranking import CandidateRanking, RankedCluster, RankedPlace, TopicRanking
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stops import PlannedStop, StretchBackups
from gpx_to_trip.name_rule import picks_reach
from gpx_to_trip.ranking.order import (
    alternatives,
    find_clusters,
    order_group,
    order_key,
    pass_by_list,
    summary_tier,
)
from gpx_to_trip.types.places import Place

# The overnight areas a day starts from and ends in, and whether it is the last.
DayAreas = tuple[StageArea | None, StageArea | None, bool]

__all__ = [
    "rank_candidates",
]


def rank_candidates(
    discovered: Sequence[Place],
    source_ids: Mapping[str, Sequence[str]],
    *,
    day: int,
    from_km: float,
    to_km: float,
    quotas: Mapping[str, int | None],
    places_path: str,
    priority: Sequence[str] = (),
    cluster_factor: float = CLUSTER_FACTOR,
    selected: DayPlan | None = None,
    selection: str | None = None,
    variant_id: str | None = None,
    meal_window_km: float | None = None,
    declined: Sequence[str] = (),
    areas: DayAreas = (None, None, False),
) -> CandidateRanking:
    """Each funnel's cut and order over the day's span, and the day's pass-by list.

    ``quotas`` is the budget's quota per worker: a topic's spans are one per
    retrieval. ``source_ids`` are the discovery sources per category, carried
    so a brief cites them (D-41). ``selected`` is the selected variant's day,
    whose meal and backups trigger the services (D-88); ``selection`` and
    ``variant_id`` name where it was read. ``meal_window_km`` is the merge
    window either side of a meal, A-18's quarter hour at the trip's pace: where
    the meal's food is looked for when its place serves no meal. ``declined``
    are the request's declined refs, cut under their own reason. ``areas`` are
    the overnight areas the day starts from and ends in, and whether it is
    the last: a place's day is ``day_part_on``'s, so the area the day ends in
    is ranked as its evening past the night's kilometre, and a place of the
    area it starts from is cut as the evening before (D-107, D-109).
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
            areas=areas,
        )
        for worker, funnel in FUNNELS.items()
    ]
    to_see = next(t for t in topics if t.funnel == "places_to_see")
    pass_by, omitted = pass_by_list(to_see, from_km, to_km)
    return CandidateRanking(
        day=day,
        from_km=from_km,
        to_km=to_km,
        places=places_path,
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
            found.setdefault(place.osm_key, []).append(place)
    entries = []
    for (osm_type, osm_id), matched in found.items():
        first = min(matched, key=lambda place: place.category)
        tags: dict[str, str] = {}
        for place in matched:
            tags.update(place.tags)
        names = sorted({c for c in (p.category for p in matched)})
        entries.append(
            RankedPlace(
                ref=place_ref(osm_type, osm_id),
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
    areas: DayAreas = (None, None, False),
) -> TopicRanking:
    everything = _entries(discovered, funnel.categories, source_ids)
    start_area, end_area, last = areas

    def ours(entry: RankedPlace) -> bool:
        return day_part_on(entry.at_km, None, from_km, to_km, last, end_area, start_area)[0]

    # The day's own places, and those of the night it starts from that its
    # kilometres hold: the evening before's, listed so the cut says why (D-107).
    before = [
        e
        for e in everything
        if start_area is not None
        and max(from_km, start_area.from_km) <= e.at_km <= start_area.to_km
        and not ours(e)
    ]
    inside = [e for e in everything if ours(e)] + before
    held = {e.ref for e in before}

    cut_counts: Counter[str] = Counter()
    entries: list[RankedPlace] = []
    for entry in inside:
        reason = "evening_before" if entry.ref in held else _cut(entry, funnel, declined)
        if reason is not None:
            cut_counts[reason] += 1
        entries.append(entry.model_copy(update={"cut": reason}))

    clusters, cluster_bins, threshold = (
        find_clusters(entries, from_km, to_km, priority, cluster_factor)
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
        members.sort(key=lambda e: order_key(e, priority, funnel.resupply))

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
    for group in sorted({order_group(u, priority) for u in units}):
        rounds = {
            index: [u for u in members if order_group(u, priority) == group]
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
    # The sights' funnel beyond research (D-78): each pick's alternative, and
    # each cluster's tier 2.
    if funnel.clusters:
        ordered = sorted((e for e in entries if e.rank is not None), key=lambda e: e.rank or 0)
        swaps = alternatives(ordered, picks_reach(quota))
        entries = [
            e.model_copy(update={"alternative": swaps[e.ref]}) if e.ref in swaps else e
            for e in entries
        ]
        clusters = [
            c.model_copy(update={"summary_tier": summary_tier(c, entries, rider_places)})
            for c in clusters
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
    return backup.place_ref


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
    return min(food, key=lambda u: order_key(u, priority, True)) if food else None
