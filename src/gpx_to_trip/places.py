"""Places found near the route: categories, deduplication, binning, and gaps.

The discovery pass this module supports runs *before* stage boundaries are
chosen (D-10): a boundary picked without knowing where the next settlement lies
cannot become an overnight area. It is deliberately cheap. It establishes
roughly what is where, and leaves judgement, opening hours, and verification to
the research that follows.

Nothing here touches the network or the filesystem. Query building and HTTP live
in ``overpass``; the artifacts are written by ``cli``.

A count of zero is a negative search result, never an absence: it means nothing
carrying the matched tags is in OpenStreetMap within the radius searched. A
category whose query failed reports None, so a lost query cannot be read as an
empty stretch of road.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from math import ceil
from typing import Any

from .geo import Point, project_onto_track

# Tag filters per category. The value is the list of accepted values for that
# key, or None to accept any value the key carries.
TagFilter = tuple[str, list[str] | None]


@dataclass(frozen=True)
class Category:
    """What one category looks for, and how far from the route it may be.

    The radius is part of the category because the planning tolerance is: a town
    four kilometres off the route is a legitimate overnight area, while a tap
    four kilometres away is not a water point on this ride.
    """

    radius_m: float
    tags: list[TagFilter]
    description: str


CATEGORIES: dict[str, Category] = {
    "overnight": Category(
        radius_m=4000.0,
        tags=[
            (
                "tourism",
                [
                    "hotel",
                    "guest_house",
                    "hostel",
                    "motel",
                    "apartment",
                    "chalet",
                    "camp_site",
                    "caravan_site",
                    "alpine_hut",
                    "wilderness_hut",
                ],
            )
        ],
        description="Places to stay, as evidence that an area is worth considering overnight.",
    ),
    "water": Category(
        radius_m=400.0,
        tags=[("amenity", ["drinking_water", "water_point"]), ("man_made", ["water_tap"])],
        description="Drinking water.",
    ),
    "food": Category(
        radius_m=1200.0,
        tags=[("amenity", ["restaurant", "cafe", "fast_food", "bar", "pub"])],
        description="Places to eat.",
    ),
    "supplies": Category(
        radius_m=1500.0,
        tags=[
            ("shop", ["supermarket", "convenience", "bakery", "greengrocer"]),
            ("amenity", ["marketplace"]),
        ],
        description="Shops for resupply.",
    ),
    "attraction": Category(
        radius_m=2500.0,
        tags=[("tourism", ["attraction", "viewpoint", "museum", "artwork"]), ("historic", None)],
        description="Candidate sights, as a starting point for attraction research.",
    ),
    "rest": Category(
        radius_m=600.0,
        tags=[
            ("amenity", ["shelter", "bench"]),
            ("tourism", ["picnic_site"]),
            ("leisure", ["park"]),
        ],
        description="Somewhere to stop without a service.",
    ),
    "toilets": Category(
        radius_m=600.0,
        tags=[("amenity", ["toilets"])],
        description="Public toilets.",
    ),
}

# A stretch without a given service longer than this is worth the caller's
# attention rather than being left in the figures.
DEFAULT_GAP_WARNING_KM = 30.0

# Query geometry is thinned to this fraction of the category's search radius.
# A corridor is a buffer around the thinned line, so spacing has to be read
# against the radius and not in metres: between two vertices this far apart the
# corridor's half-width still holds about 93% of the radius, which is ample for
# a pass that only locates candidates. A fixed spacing instead makes a wide
# search pay for vertices it does not need -- and a query carrying hundreds of
# them is the one the server is most likely to answer with nothing at all.
VERTEX_SPACING_FRACTION = 0.75


def vertex_spacing_for(radius_m: float) -> float:
    """How far apart query vertices may be when searching within ``radius_m``."""
    if radius_m <= 0:
        raise ValueError("radius_m must be positive")
    return radius_m * VERTEX_SPACING_FRACTION


@dataclass(frozen=True)
class Place:
    """One place found near the route, positioned against it."""

    osm_type: str
    osm_id: int
    category: str
    name: str | None
    lat: float
    lon: float
    at_km: float
    offset_m: float
    tags: dict[str, str]

    @property
    def key(self) -> tuple[str, int, str]:
        """Identity for deduplication.

        The category is part of it: one object can legitimately match two
        categories, such as a guest house with a restaurant.
        """
        return (self.osm_type, self.osm_id, self.category)

    def to_dict(self) -> dict[str, Any]:
        return {
            "osm_type": self.osm_type,
            "osm_id": self.osm_id,
            "category": self.category,
            "name": self.name,
            "lat": self.lat,
            "lon": self.lon,
            "at_km": round(self.at_km, 3),
            "offset_m": round(self.offset_m, 1),
            "tags": self.tags,
        }


@dataclass(frozen=True)
class Gap:
    """A stretch of route with no place of one category found near it."""

    from_km: float
    to_km: float

    @property
    def length_km(self) -> float:
        return self.to_km - self.from_km

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_km": round(self.from_km, 1),
            "to_km": round(self.to_km, 1),
            "length_km": round(self.length_km, 1),
        }


@dataclass(frozen=True)
class CategoryResult:
    """What the pass established about one category.

    ``places`` is None when the query failed. That is not the same as an empty
    list, and the difference must survive into the response: an empty list says
    the route has no such service in OpenStreetMap, while None says this run
    does not know.
    """

    name: str
    radius_m: float
    places: list[Place] | None
    error: str | None = None
    # The spacing of the geometry this category was queried with, derived from
    # its own radius. Recorded because it is what the corridor's shape and the
    # tolerance on ``offset_m`` both rest on.
    vertex_spacing_m: float | None = None

    @property
    def status(self) -> str:
        return "failed" if self.places is None else "ok"

    @property
    def found(self) -> int | None:
        return None if self.places is None else len(self.places)


def place_from_element(
    element: dict[str, Any],
    category: str,
    filters: Sequence[TagFilter],
    points: Sequence[Point],
) -> Place | None:
    """Build a :class:`Place` from one Overpass element.

    Returns None for an element with no usable coordinate. Ways and relations
    are returned with ``center`` by the query; one without it cannot be placed
    on the route and is dropped rather than guessed at.
    """
    lat = element.get("lat")
    lon = element.get("lon")
    if lat is None or lon is None:
        center = element.get("center") or {}
        lat, lon = center.get("lat"), center.get("lon")
    if lat is None or lon is None:
        return None

    tags = element.get("tags") or {}
    position = project_onto_track(points, Point(lat=lat, lon=lon))

    return Place(
        osm_type=str(element.get("type", "node")),
        osm_id=int(element["id"]),
        category=category,
        name=tags.get("name"),
        lat=lat,
        lon=lon,
        at_km=position.at_km,
        offset_m=position.offset_m,
        tags=_matched_tags(tags, filters),
    )


# Tags kept beyond the ones a category matched on, because something
# downstream needs them and re-finding them costs a search each.
#
# An OSM object can carry dozens of tags and a whole tag soup does not belong
# in an artifact, but these are not soup. The first four say how significant a
# place is, which is what lets code rank candidates instead of leaving the
# choice to unrecorded judgement; `ref:nid` is the Polish national heritage
# register and `heritage` the general listing status. The last two are what a
# research worker would otherwise spend its budget rediscovering -- on one
# run, twelve searches went on opening hours and official pages that were in
# the response already and had been dropped before anything could read them.
KEPT_TAGS: tuple[str, ...] = (
    "heritage",
    "ref:nid",
    "wikidata",
    "wikipedia",
    "website",
    "opening_hours",
)


def _matched_tags(tags: dict[str, Any], filters: Sequence[TagFilter]) -> dict[str, str]:
    """The tags the category matched on, plus the ones in ``KEPT_TAGS``."""
    matched = {}
    for key, values in filters:
        value = tags.get(key)
        if value is None:
            continue
        if values is None or value in values:
            matched[key] = str(value)

    for key in KEPT_TAGS:
        value = tags.get(key)
        if value is not None:
            matched[key] = str(value)

    return matched


def within_radius(
    places: Iterable[Place],
    radius_m: float,
    tolerance_m: float,
) -> tuple[list[Place], list[Place]]:
    """Split ``places`` into those inside the searched corridor and those not.

    The server is asked for a radius and is trusted to respect it, but the
    result is checked rather than assumed: a stub, a proxy, or a server
    answering a different query than the one sent would otherwise put a place
    ten kilometres away into a four-hundred-metre category, and every figure
    derived from it would be wrong while looking reasonable.

    The tolerance exists because the two distances are not the same
    measurement. Every vertex queried is a recorded track point, so a matched
    node cannot be further from the track than the radius -- but ``out center``
    reports a way or relation by its centre, and a long wall or a large estate
    can enter the corridor while its centre stays outside it. The tolerance is
    the room given to that, not to the query's geometry.
    """
    limit = radius_m + tolerance_m
    inside, outside = [], []
    for place in places:
        (inside if place.offset_m <= limit else outside).append(place)
    return inside, outside


def dedupe(places: Iterable[Place]) -> list[Place]:
    """One entry per object per category, ordered along the route.

    Long routes are queried in chunks whose corridors overlap, so the same
    object comes back more than once. The occurrence closest to the track is
    kept, since that is the one whose position is least distorted by the chunk
    boundary.
    """
    best: dict[tuple[str, int, str], Place] = {}
    for place in places:
        existing = best.get(place.key)
        if existing is None or place.offset_m < existing.offset_m:
            best[place.key] = place
    return sorted(best.values(), key=lambda p: (p.at_km, p.osm_id))


def gaps(places: Sequence[Place], length_km: float) -> list[Gap]:
    """Stretches of the route with no place among ``places``.

    Every stretch between consecutive places is returned, however short, so the
    longest of them is exact. Counting them is not useful on its own -- forty
    water points produce forty-one stretches -- so a summary counts only those
    past the warning threshold.

    The stretch before the first place and the one after the last are included:
    a route whose first water point is 40 km in has a 40 km gap, and reporting
    only the stretches between places would miss exactly the ones a rider
    starts and finishes on.
    """
    if length_km <= 0:
        return []
    if not places:
        return [Gap(from_km=0.0, to_km=length_km)]

    marks = sorted({min(max(p.at_km, 0.0), length_km) for p in places})
    edges = [0.0, *marks, length_km]
    found = [
        Gap(from_km=start, to_km=end) for start, end in itertools.pairwise(edges) if end > start
    ]
    return found


def longest_gap(found: Sequence[Gap]) -> Gap | None:
    """The gap that most constrains where a day can end."""
    return max(found, key=lambda gap: gap.length_km) if found else None


@dataclass(frozen=True)
class PlaceSurvey:
    """Everything the discovery pass established for one route."""

    length_km: float
    bin_km: float
    endpoint: str
    results: list[CategoryResult]
    gap_warning_km: float = DEFAULT_GAP_WARNING_KM
    # Set by the caller once it knows where the detail artifact was written.
    detail: dict[str, Any] | None = field(default=None)

    @property
    def places(self) -> list[Place]:
        """Every place found, across categories, ordered along the route."""
        return sorted(
            (place for result in self.results for place in (result.places or [])),
            key=lambda p: (p.at_km, p.category, p.osm_id),
        )

    @property
    def bin_count(self) -> int:
        return max(1, ceil(self.length_km / self.bin_km)) if self.length_km else 0

    def category_summary(self) -> dict[str, dict[str, Any]]:
        """Per-category totals and the gap that matters, keyed by category."""
        summary: dict[str, dict[str, Any]] = {}
        for result in self.results:
            entry: dict[str, Any] = {
                "found": result.found,
                "radius_m": result.radius_m,
                "vertex_spacing_m": result.vertex_spacing_m,
                "status": result.status,
            }
            if result.places is None:
                entry["error"] = result.error
            else:
                found = gaps(result.places, self.length_km)
                worst = longest_gap(found)
                entry["longest_gap"] = worst.to_dict() if worst is not None else None
                entry["gaps_over_warning"] = sum(
                    1 for gap in found if gap.length_km >= self.gap_warning_km
                )
                entry["gap_warning_km"] = self.gap_warning_km
            summary[result.name] = entry
        return summary

    def bins(self) -> list[dict[str, Any]]:
        """Per-bin counts, with the nearest named place in each.

        A category with nothing in a bin is left out of that bin rather than
        written as a zero: the absence is already reported per category, and
        repeating it for every empty bin would be most of the payload.

        Bins are half-open, except the last, which takes everything from its
        start onwards. A place beyond the final track point projects onto the
        end of the route, and a destination town supplies many of them; the
        projection runs along the thinned line, so such a position can also
        land marginally past the measured length. Bounded above, the last bin
        would drop them, and the busiest stretch of the route would report the
        fewest candidates while the per-bin counts failed to add up to the
        total found.
        """
        rows: list[dict[str, Any]] = []
        for index in range(self.bin_count):
            from_km = index * self.bin_km
            to_km = min((index + 1) * self.bin_km, self.length_km)
            last = index == self.bin_count - 1
            row: dict[str, Any] = {"from_km": round(from_km, 1), "to_km": round(to_km, 1)}

            for result in self.results:
                inside = [
                    p
                    for p in (result.places or [])
                    if from_km <= p.at_km and (last or p.at_km < to_km)
                ]
                if not inside:
                    continue
                named = [p for p in inside if p.name]
                nearest = min(named or inside, key=lambda p: p.offset_m)
                row[result.name] = {
                    "n": len(inside),
                    "nearest": {
                        "name": nearest.name,
                        "at_km": round(nearest.at_km, 1),
                        "offset_m": round(nearest.offset_m),
                    },
                }
            rows.append(row)
        return rows

    def to_dict(self) -> dict[str, Any]:
        """The response payload: gaps and counts, not the places themselves."""
        return {
            "length_km": round(self.length_km, 1),
            "bin_km": self.bin_km,
            "bin_count": self.bin_count,
            "endpoint": self.endpoint,
            "categories": self.category_summary(),
            "bins": self.bins(),
            "detail": self.detail,
        }

    def detail_dict(self) -> dict[str, Any]:
        """The artifact payload: every place found, with names and coordinates."""
        return {
            "length_km": round(self.length_km, 3),
            "endpoint": self.endpoint,
            "categories": {
                result.name: {
                    "radius_m": result.radius_m,
                    "vertex_spacing_m": result.vertex_spacing_m,
                    "status": result.status,
                    "error": result.error,
                    "found": result.found,
                }
                for result in self.results
            },
            "note": (
                "offset_m is the straight-line distance to the nearest recorded track point, "
                "not a detour distance. A count of zero means nothing with the matched tags "
                "is in OpenStreetMap within the radius searched; it does not mean none exists."
            ),
            "places": [place.to_dict() for place in self.places],
        }
