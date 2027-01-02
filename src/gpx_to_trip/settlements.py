"""A settlement as a label: what a window, an area break or a stop is called by.

D-83. A window's label is every ``place`` node whose ``at_km``
falls inside its span, by rank and then route order; a point stop's is the
nearest node within the ``settlement`` radius. What is *in* a label is the
places inside the span, or those within that radius of the stop, nearest
first. With no node, the label is the town most addresses there give
(``majority_town``): a city's node lies far from a track through its edge.
Neither, and the stretch stays a kilometre range, never called a town (D-83).

The distance from a stop to a place is the straight line from the stop's
point on the route, ``hypot(along, offset_m)``: the along-route distance and
the place's offset from the track. Not a detour -- whether a road follows it is
unknown, as for every offset (D-11).

Pure: the places come in as values.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from math import degrees, hypot

from gpx_to_trip.constants.places import (
    LABEL_CATEGORIES,
    SETTLEMENT_RADIUS_M,
    SETTLEMENT_RANKS,
)
from gpx_to_trip.models.stops import NearbyPlaces, SettlementGroup, StopSpan
from gpx_to_trip.place_rules import minor_kind
from gpx_to_trip.types.places import Place
from gpx_to_trip.utils.geo import EARTH_RADIUS_M, Point, haversine_m
from gpx_to_trip.utils.text import fold

__all__ = [
    "addressed_in",
    "empty_reading",
    "group_windows",
    "label_group",
    "label_point",
    "label_span",
    "majority_town",
    "near_point",
    "near_span",
    "town_sources",
]

# How many addresses have to give a town before it names anything.
_LEAST_ADDRESSES = 2


# About a tenth of a millimetre: more than rounding can move a latitude.
_BAND_MARGIN_DEG = 1e-9

# How many names a category's entry carries; the count carries the rest.
_MAX_NAMES = 3

# The rank a label orders by: a city names a stretch before the hamlet in it.
_RANK = {rank: order for order, rank in enumerate(SETTLEMENT_RANKS)}


def distance_m(place: Place, at_km: float) -> float:
    """The straight line from the route at ``at_km`` to ``place``, in metres."""
    return hypot((place.at_km - at_km) * 1000.0, place.offset_m)


def _nodes(places: Iterable[Place]) -> list[Place]:
    return [p for p in places if p.category in LABEL_CATEGORIES and p.name]


def majority_town(cities: Iterable[str]) -> str | None:
    """The town most of ``cities``, one address each, give: two at least and no tie (D-83).

    Spellings are counted together, folded as names are, and the commonest shown.
    """
    spelled: dict[str, Counter[str]] = {}
    for city in cities:
        if city.strip():
            spelled.setdefault(fold(city), Counter())[city.strip()] += 1
    ranked = sorted(spelled.values(), key=lambda c: -c.total())
    if not ranked or ranked[0].total() < _LEAST_ADDRESSES:
        return None
    if len(ranked) > 1 and ranked[1].total() == ranked[0].total():
        return None
    return min(ranked[0].items(), key=lambda item: (-item[1], item[0]))[0]


def _addressed(places: Iterable[Place]) -> list[Place]:
    """The places with a town in their address, an object of two categories once."""
    found = {
        (p.osm_type, p.osm_id): p
        for p in places
        if p.contact.get("addr:city") and p.category not in LABEL_CATEGORIES
    }
    return list(found.values())


def addressed_in(places: Iterable[Place], town: str) -> list[Place]:
    """The places whose address gives ``town``, along the route; none where too few do."""
    wanted = fold(town)
    found = [p for p in _addressed(places) if fold(p.contact["addr:city"]) == wanted]
    found.sort(key=lambda p: (p.at_km, p.key))
    return found if len(found) >= _LEAST_ADDRESSES else []


def _by_address(places: Iterable[Place]) -> list[str]:
    town = majority_town(p.contact["addr:city"] for p in _addressed(places))
    return [town] if town is not None else []


def town_sources(
    places: Sequence[Place], source_ids: Mapping[str, Sequence[str]], town: str
) -> list[str]:
    """The discovery records a town's name rests on: its node's, else its addresses' places'."""
    if any(p.name == town for p in _nodes(places)):
        return list(source_ids.get("settlement", []))
    categories = sorted({p.category for p in addressed_in(places, town)})
    return [i for category in categories for i in source_ids.get(category, [])]


def nearest(places: Iterable[Place], place: Place) -> tuple[Place, float] | None:
    """The named settlement nearest ``place`` in a straight line, and its distance in metres.

    A search term, not membership (D-83): no radius, so a café 2.7 km out of
    a village is still searched by the village, and the distance says how far.
    """
    here = Point(lat=place.lat, lon=place.lon)
    found = [(haversine_m(here, Point(lat=s.lat, lon=s.lon)), s.at_km, s) for s in _nodes(places)]
    if not found:
        return None
    distance, _, settlement = min(found, key=lambda f: (f[0], f[1]))
    return settlement, distance


def label_span(places: Sequence[Place], from_km: float, to_km: float) -> list[str]:
    """Every named settlement inside the span, by rank then along the route.

    With none, the town most addresses in it give, within the settlement radius
    of the track.
    """
    inside = [p for p in _nodes(places) if from_km <= p.at_km <= to_km]
    inside.sort(key=lambda p: (_RANK.get(p.tags.get("place", ""), len(_RANK)), p.at_km))
    names: list[str] = []
    for place in inside:
        if place.name not in names:
            names.append(place.name or "")
    return names or _by_address(
        p for p in places if from_km <= p.at_km <= to_km and p.offset_m <= SETTLEMENT_RADIUS_M
    )


def label_point(places: Sequence[Place], at_km: float) -> list[str]:
    """The nearest named settlement within the settlement radius of a stop.

    With none, the town most addresses within that radius give, or nothing.
    """
    near = [p for p in _nodes(places) if distance_m(p, at_km) <= SETTLEMENT_RADIUS_M]
    if not near:
        return _by_address(p for p in places if distance_m(p, at_km) <= SETTLEMENT_RADIUS_M)
    return [min(near, key=lambda p: (distance_m(p, at_km), p.at_km)).name or ""]


def label_group(
    places: Sequence[Place], points: Sequence[Point], reach_m: float, least: int
) -> str | None:
    """The town a group of points on the ground is in, or None (D-83).

    The named settlement with ``least`` of the points within ``reach_m`` of its
    node, the highest rank first and then the one with most of them: a hamlet
    beside one end of a long group names nothing. With none, the town most
    addresses within that reach of ``least`` of them give.

    The places are the whole route's: one out of reach of every point by its
    latitude alone is left out before a distance is measured.
    """
    if not points:
        return None
    # Rounded outwards, so a place at the reach itself is always measured.
    band = degrees(reach_m / EARTH_RADIUS_M) + _BAND_MARGIN_DEG
    south = min(point.lat for point in points) - band
    north = max(point.lat for point in points) + band

    def among(place: Place) -> int:
        if not south <= place.lat <= north:
            return 0
        here = Point(place.lat, place.lon)
        return sum(1 for point in points if haversine_m(here, point) <= reach_m)

    nodes = [(p, held) for p in _nodes(places) if (held := among(p)) >= least]
    if nodes:
        best = min(
            nodes,
            key=lambda n: (_RANK.get(n[0].tags.get("place", ""), len(_RANK)), -n[1], n[0].key),
        )
        return best[0].name
    return next(iter(_by_address(p for p in _addressed(places) if among(p) >= least)), None)


def _summarise(
    places: Iterable[Place], categories: Collection[str], order: dict[tuple, float]
) -> dict[str, NearbyPlaces]:
    """Per searched category, its count and up to three names, nearest first.

    A minor kind -- a memorial, a wayside cross or shrine, an artwork (D-78) --
    is counted and never named: a town's names led by its memorials tell a
    rider nothing about what is there to stop for (D-83).
    """
    by_category: dict[str, list[Place]] = {name: [] for name in sorted(categories)}
    for place in places:
        if place.category in by_category:
            by_category[place.category].append(place)
    summary = {}
    for name, found in by_category.items():
        found.sort(key=lambda p: (order[p.key], p.at_km))
        named: list[str] = []
        for place in found:
            if place.name and place.name not in named and minor_kind(place.tags) is None:
                named.append(place.name)
        summary[name] = NearbyPlaces(count=len(found), names=named[:_MAX_NAMES])
    return summary


def _service_categories(searched: Collection[str]) -> set[str]:
    return {name for name in searched if name not in LABEL_CATEGORIES}


def near_span(
    places: Sequence[Place], searched: Collection[str], from_km: float, to_km: float
) -> dict[str, NearbyPlaces]:
    """What each searched category holds inside the span, nearest the track first."""
    inside = [p for p in places if from_km <= p.at_km <= to_km]
    return _summarise(inside, _service_categories(searched), {p.key: p.offset_m for p in inside})


def near_point(
    places: Sequence[Place], searched: Collection[str], at_km: float
) -> dict[str, NearbyPlaces]:
    """What each searched category holds within the settlement radius of a stop."""
    inside = [p for p in places if distance_m(p, at_km) <= SETTLEMENT_RADIUS_M]
    return _summarise(
        inside, _service_categories(searched), {p.key: distance_m(p, at_km) for p in inside}
    )


def empty_reading(
    settlements: Sequence[str] | None, near: dict[str, NearbyPlaces] | None
) -> str | None:
    """What a labelled stop says where nothing searched is mapped around it (D-83).

    The one case the category adds what no density measure can: *a mapped
    settlement, nothing mapped in it* is a village whose shop, if it has one,
    nobody mapped -- not a stretch of road with nothing there. With no node
    either, it is the latter. None where something is mapped, which the counts
    already say, or where nothing was searched to say it with (D-04).
    """
    if settlements is None or not near or any(entry.count for entry in near.values()):
        return None
    if settlements:
        return f"{', '.join(settlements)}: a mapped settlement, nothing mapped in it."
    return "Nothing mapped here, not even a settlement."


# The window categories that make a settlement group worth listing in a day:
# somewhere to stop for. A group of ``natural`` windows alone -- ponds around a
# village -- is left out of the day's list and keeps its label (D-83).
_NOTHING_TO_STOP_FOR = frozenset({"natural"})


def group_windows(windows: Sequence[StopSpan]) -> list[SettlementGroup]:
    """The labelled windows grouped by their label: one entry per name, in route order.

    A group is listed only where one of its windows is of a category to stop
    for, a service or an attraction; one of ``natural`` windows alone is left
    out. The windows keep their labels either way.
    """
    groups: dict[tuple[str, ...], SettlementGroup] = {}
    for window in sorted(windows, key=lambda w: (w.from_km, w.category)):
        if not window.settlements:
            continue
        key = tuple(window.settlements)
        group = groups.get(key)
        if group is None:
            groups[key] = SettlementGroup(
                settlements=list(key),
                from_km=window.from_km,
                to_km=window.to_km,
                categories=[window.category],
            )
            continue
        group.from_km = min(group.from_km, window.from_km)
        group.to_km = max(group.to_km, window.to_km)
        if window.category not in group.categories:
            group.categories.append(window.category)
    return [g for g in groups.values() if not set(g.categories) <= _NOTHING_TO_STOP_FOR]
