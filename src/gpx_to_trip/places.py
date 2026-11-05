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
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from math import ceil
from typing import Any

from .geo import Point, ProfileBin, project_onto_track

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
    # What the category matches, as prose a rider can act on rather than a
    # label. It is what a source register's row reads as (D-35), so it names
    # the kinds of place the tags above actually select instead of restating
    # the category's own name -- and it stays an enumeration, because a caveat
    # inside it would read as part of what was searched for. The caveats belong
    # to the source's ``limitations``, where a reader looks for them.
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
        description="Hotels, guest houses, hostels, campsites and huts",
    ),
    "water": Category(
        radius_m=400.0,
        tags=[("amenity", ["drinking_water", "water_point"]), ("man_made", ["water_tap"])],
        description="Drinking water: public taps, fountains and water points",
    ),
    "food": Category(
        radius_m=1200.0,
        tags=[("amenity", ["restaurant", "cafe", "fast_food", "bar", "pub"])],
        description="Restaurants, cafes, bars, pubs and takeaways",
    ),
    "supplies": Category(
        radius_m=1500.0,
        tags=[
            ("shop", ["supermarket", "convenience", "bakery", "greengrocer"]),
            ("amenity", ["marketplace"]),
        ],
        description="Supermarkets, convenience shops, bakeries, greengrocers and markets",
    ),
    "attraction": Category(
        radius_m=2500.0,
        tags=[("tourism", ["attraction", "viewpoint", "museum", "artwork"]), ("historic", None)],
        description="Attractions, viewpoints, museums, artworks and anything tagged historic",
    ),
    "rest": Category(
        radius_m=600.0,
        tags=[
            ("amenity", ["shelter", "bench"]),
            ("tourism", ["picnic_site"]),
            ("leisure", ["park", "picnic_table"]),
            # A roofed bench by the road is the best rest spot on a back road in
            # rain, and it is mapped as a bus stop rather than as a shelter. The
            # pole with no roof matches too, which is why KEPT_TAGS carries
            # shelter, covered and bench: the answer says which one it is rather
            # than the category pretending every match is somewhere to sit.
            ("highway", ["bus_stop"]),
            ("public_transport", ["platform"]),
        ],
        description=(
            "Somewhere to stop without a service: shelters, benches, picnic sites, parks "
            "and bus stops, roofed or not"
        ),
    ),
    "toilets": Category(
        radius_m=600.0,
        tags=[("amenity", ["toilets"])],
        description="Public toilets",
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

# What reaching a place may cost a stop, in metres of equivalent riding. One
# budget, weighed against one cost, replacing the two gates that ran before any
# cost was computed (D-31). A candidate is admissible when
#
#     0.2 * |metres along the route| + 2 * offset_m  <=  budget
#
# A thousand metres is where the bounds it replaces already stood: 500 m off
# the track, ridden out and back, was the most expensive thing they admitted on
# its own. It also fixes how far along the route a match may reach -- five
# kilometres with no detour -- which is what still keeps a match from moving a
# break relative to the fatigue that placed it.
DEFAULT_REACH_BUDGET_M = 1000.0

# The two weights the cost is made of. They are the rule rather than the
# decision, which is why the budget is a flag and these are not: changing them
# changes what the cost *means*, and a figure in one unit is only comparable
# against a budget in the same one.
#
# The detour counts double because it is ridden out and back. The distance
# along the route counts a fifth, not in full: the rider rides it either way,
# and a candidate further along distorts nothing but the break's position
# within the day. Weighing it in full was the error the earlier rule made in
# the form of a gate -- it discarded exactly what the cost exists to weigh, and
# on the slice-4 route it threw away a town 1.8 km ahead whose places were
# nearer the track than anything the stop rejected for being off it.
#
# Both weights are fitted to three cases on one route and are the first thing a
# second route has to test (docs/plan/slice-8.md).
ALONG_ROUTE_COST_WEIGHT = 0.2
OFFSET_COST_WEIGHT = 2.0

# What makes a stretch dense enough to spend an allowance in, rather than to
# visit one place in. Both figures are relative to something that means
# something, because an absolute count per kilometre is a number nothing can
# justify: a route's own candidates are the only scale it has.
#
# The core factor is against the route's mean count per kilometre that holds
# any candidate at all. Measured over one 65 km route, 2, 3 and 4 all select
# exactly the two town centres a rider would name, so the factor is not
# load-bearing over that range -- which is the property an absolute threshold
# cannot have.
DEFAULT_DENSITY_CORE_FACTOR = 2.0

# The occupancy an allowance needs, stated in the unit the decision is in: an
# hour's wandering at roughly ten minutes a look. This is what keeps a route
# with no cluster from promoting its own noise -- where the mean is 1.5, a
# kilometre holding 3 clears twice the mean and fails this.
DEFAULT_DENSITY_MIN_CANDIDATES = 6


# What a candidate's own tags are worth, as increments on a base of 1.0. Not a
# score of how good a place is, which nothing here could justify: each entry
# names a tag that was *retained* at discovery and says what its presence is
# worth, so a weight is always readable back as the tags that produced it.
#
# The case that asked for them: at km 10.54 of the slice-4 route a shelter and
# a picnic site sat at the same kilometre, and 7.8 metres of reach cost chose
# between them. In rain the shelter is far the better stop, the discrimination
# was available in the tags KEPT_TAGS already retains, and match time was
# exactly where it did not happen.
#
# ``opening_hours`` is deliberately absent rather than overlooked. L-08
# measured it across two runs: both values had to be verified anyway and both
# were misleading, so a place carrying one is not a better stop for carrying
# it. A crowd-sourced statement of what a place *is* ages well; one of when it
# is *open* does not.
CANDIDATE_WEIGHTS: dict[str, float] = {
    # A roof is the one quality that changes what a stop is for in bad
    # weather. ``amenity=shelter`` is the place itself; ``shelter`` and
    # ``covered`` are what separate a roofed bus stop from a bare pole.
    "roofed": 0.5,
    # Somewhere to sit, where the tags say so rather than the category
    # implying it.
    "seating": 0.25,
    # Restores what A-15's named-first precedence was written to protect, as a
    # weight a cost can outweigh rather than an order no cost can (D-31): an
    # unnamed bench is not somewhere a rider can be told to meet.
    "named": 0.5,
    # A candidate with a record of its own, from tags D-27 already names as
    # needing no research to use.
    "documented": 0.25,
    # The tag that paid, measured: a website let a worker fetch the operator
    # directly instead of searching for them (L-08).
    "contactable": 0.25,
    # The one component that does not come from a tag: a worker settled
    # something about this place against a source it cited. Worth more than
    # ``documented``, which is a tag saying a record exists somewhere, because
    # this is a record the run has read. It orders candidates inside the budget
    # and buys no reach, for the reason the tag weights buy none (D-32); what
    # the figure should be is docs/plan/slice-8.md's question, like every other
    # weight here.
    "researched": 0.5,
}


def candidate_weight(place: Place, researched: bool = False) -> CandidateWeight:
    """What ``place``'s tags are worth, and which of them said so.

    ``researched`` is what the run's own research established about this place,
    which no tag can say. The caller decides it, because the weight is computed
    in a module that knows nothing about worker results (D-32).
    """
    components: list[str] = []
    tags = place.tags
    if tags.get("amenity") == "shelter" or "yes" in (tags.get("shelter"), tags.get("covered")):
        components.append("roofed")
    if tags.get("bench") == "yes":
        components.append("seating")
    if place.name:
        components.append("named")
    if any(key in tags for key in ("heritage", "wikidata", "wikipedia")):
        components.append("documented")
    if "website" in tags:
        components.append("contactable")
    if researched:
        components.append("researched")
    return CandidateWeight(
        value=1.0 + sum(CANDIDATE_WEIGHTS[name] for name in components),
        components=tuple(components),
    )


def is_researched(place: Place, researched: Collection[tuple[str, int]]) -> bool:
    """Whether the run's research settled something about ``place`` itself.

    The join is the OSM reference and nothing else, for the reason the merge
    joins on it (D-37): a name is the one field a worker can return folded or
    retyped, and a weight keyed on one would credit the wrong place.
    """
    return (place.osm_type, place.osm_id) in researched


def bin_candidate_weights(
    places: Sequence[Place],
    category: str,
    bins: Sequence[DensityBin],
    researched: Collection[tuple[str, int]] = (),
) -> dict[int, float]:
    """The mean candidate weight per bin, for the density rule's window score.

    Derived where an area is read rather than written into the bins table: that
    table is per track and shared by every run over it (D-23, D-27). A bin with
    no candidate of the category is absent rather than 1.0, so a caller cannot
    read a missing weight as an average one.

    ``researched`` is the OSM references the run's research settled something
    about. It is threaded here as well as into the match because one weight is
    used at both places a candidate is weighed, and a component that reached
    only one of them would leave the other quietly reading a different figure
    (D-32).
    """
    totals: dict[int, list[float]] = {}
    for place in places:
        if place.category != category:
            continue
        for index, bin_ in enumerate(bins):
            if bin_.from_km <= place.at_km < bin_.to_km:
                weighed = candidate_weight(place, is_researched(place, researched))
                totals.setdefault(index, []).append(weighed.value)
                break
    return {index: sum(values) / len(values) for index, values in totals.items()}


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
class GapCoverage:
    """What another category found inside a gap this one reports.

    A gap is a gap in *one* category, and reporting it alone invites the
    reading that the stretch has nothing. On the slice-4 route the day warned
    about 43.7 km with no water while the rider passed 26 shops within 300 m of
    the track, several with recorded opening hours.
    """

    category: str
    count: int
    # The candidate nearest the track rather than nearest a point inside the
    # gap: a gap has no reference position, and what a rider can act on is how
    # far off the route the closest of them is.
    nearest_km: float
    nearest_offset_m: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "count": self.count,
            "nearest_km": round(self.nearest_km, 2),
            "nearest_offset_m": round(self.nearest_offset_m, 1),
        }


def gap_coverage(
    results: Sequence[CategoryResult], gap: Gap, exclude: str
) -> tuple[list[GapCoverage], list[str]]:
    """Which other categories hold candidates inside ``gap``, and which cannot say.

    The second return is the categories whose own query failed: inside this
    stretch they are unknown rather than empty, and a reader told only about
    the covering categories would take their silence for absence (D-04).
    """
    covering: list[GapCoverage] = []
    unknown: list[str] = []
    for result in results:
        if result.name == exclude:
            continue
        if result.places is None:
            unknown.append(result.name)
            continue
        inside = [p for p in result.places if gap.from_km <= p.at_km <= gap.to_km]
        if not inside:
            continue
        nearest = min(inside, key=lambda p: (p.offset_m, p.at_km))
        covering.append(
            GapCoverage(
                category=result.name,
                count=len(inside),
                nearest_km=nearest.at_km,
                nearest_offset_m=nearest.offset_m,
            )
        )
    covering.sort(key=lambda entry: (-entry.count, entry.category))
    return covering, sorted(unknown)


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
    # What separates a rest place from a roadside object of the same kind: a
    # roofed bus stop with a bench is a place to wait out a shower, a bare pole
    # is not, and only the tags tell them apart.
    "shelter",
    "covered",
    "bench",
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


@dataclass(frozen=True)
class DensityBin:
    """One stretch of route and what was counted in it, for density alone.

    Deliberately not a ``RouteBin``: density asks nothing of the terrain or the
    accrued stop time, and taking the whole row would make every caller rebuild
    a profile it does not read. ``counts`` omits a category whose query failed,
    so a missing key is unknown and a zero is a negative result.
    """

    from_km: float
    to_km: float
    counts: Mapping[str, int]


def density_bins_from_rows(rows: Iterable[Mapping[str, Any]]) -> list[DensityBin]:
    """The density bins of a ``route-bins-<track>.json`` artifact, as written."""
    return [
        DensityBin(
            from_km=row["from_km"],
            to_km=row["to_km"],
            counts=dict(row.get("counts") or {}),
        )
        for row in rows
    ]


@dataclass(frozen=True)
class DensityWindow:
    """A stretch of route dense enough in one category to be spent time in.

    A window rather than a bin: a cluster is a run of route, not a row in a
    table, and a count over a stated span is the only form in which the density
    can be read back. ``weight`` is the sum of the candidates' weights and
    equals ``count`` while every weight is one; it is carried separately so
    that ranking candidates later changes what the score says without changing
    its shape -- a single museum and sixty wayside crosses are not the same
    hour, and nothing here can tell them apart yet.
    """

    category: str
    from_km: float
    to_km: float
    count: int
    weight: float
    background_per_km: float

    @property
    def span_km(self) -> float:
        return self.to_km - self.from_km

    @property
    def per_km(self) -> float | None:
        """Weight per kilometre of route, or None for a span of zero length."""
        return None if self.span_km <= 0 else self.weight / self.span_km

    def per_km2(self, radius_m: float) -> float | None:
        """Weight per square kilometre of the corridor that was searched.

        The corridor is the span by twice the radius, which is what makes two
        categories comparable: a 400 m water search and a 2.5 km attraction
        search cover areas six times apart over the same kilometre.
        """
        if self.span_km <= 0 or radius_m <= 0:
            return None
        return self.weight / (self.span_km * 2.0 * radius_m / 1000.0)


@dataclass(frozen=True)
class DensityBinScore:
    """One kilometre of route with the density figures the rule computed for it.

    Every bin, not only the ones that ended up in a window. A reader checking
    why a stretch was or was not selected needs the figure the rule saw for
    each kilometre and the threshold it was compared against; recomputing both
    from the counts is not review, it is doing the work again.

    ``count`` is None where the category was never counted in this bin, which
    is unknown and not zero. ``per_km`` divides by the bin's own length, so the
    short final bin of a route is not read as though it were a full kilometre.
    """

    from_km: float
    to_km: float
    count: int | None
    per_km: float | None
    ratio_to_background: float | None
    role: str
    window: int | None


@dataclass(frozen=True)
class DensityScan:
    """Every window the density rule considered, and what it decided about each.

    The rejected windows are carried, not dropped, for the reason an unmatched
    stop carries its search: a stretch that reached the core and then held too
    little to fill an allowance is a measured negative result, and a reader who
    cannot see it cannot tell a route with no centre from a rule that was never
    close. ``core_per_km`` is recorded rather than left to be recomputed from
    the factor and the background.
    """

    category: str
    background_per_km: float
    core_per_km: float
    min_candidates: int
    accepted: list[DensityWindow]
    rejected: list[DensityWindow]
    # Every bin the rule looked at, in route order, with what it computed for
    # each. The accepted windows are a filter over this; the scan keeps the
    # input to that filter so the filtering can be checked.
    bins: list[DensityBinScore]


def density_scan(
    bins: Sequence[DensityBin],
    category: str,
    core_factor: float = DEFAULT_DENSITY_CORE_FACTOR,
    min_candidates: int = DEFAULT_DENSITY_MIN_CANDIDATES,
    weights: Mapping[int, float] | None = None,
) -> DensityScan | None:
    """Run the density rule over ``bins`` and keep what it rejected as well.

    None where the category was never searched, which is not the same as a
    route with no dense stretch: a bin omits a category whose query failed, so
    a count that is nowhere is unknown rather than zero.
    """
    if core_factor <= 0:
        raise ValueError("core_factor must be positive")
    counts = [bin_.counts.get(category) for bin_ in bins]
    occupied = [count for count in counts if count]
    if not occupied:
        return None

    background = sum(occupied) / len(occupied)
    core = background * core_factor

    accepted: list[DensityWindow] = []
    rejected: list[DensityWindow] = []
    # role and window index per bin, filled as the windows are walked, so the
    # per-bin table says which window a kilometre ended up in rather than
    # leaving that to be inferred from the spans.
    roles: list[str] = [
        "unknown" if count is None else "core" if count >= core else "below" for count in counts
    ]
    membership: list[int | None] = [None] * len(bins)

    index = 0
    while index < len(bins):
        if (counts[index] or 0) < core:
            index += 1
            continue
        start = end = index
        while start > 0 and (counts[start - 1] or 0) >= background:
            start -= 1
        while end + 1 < len(bins) and (counts[end + 1] or 0) >= background:
            end += 1

        total = sum(counts[position] or 0 for position in range(start, end + 1))
        weighted = (
            total
            if weights is None
            else sum(
                (counts[position] or 0) * weights.get(position, 1.0)
                for position in range(start, end + 1)
            )
        )
        window = DensityWindow(
            category=category,
            from_km=bins[start].from_km,
            to_km=bins[end].to_km,
            count=total,
            weight=float(weighted),
            background_per_km=background,
        )
        (accepted if total >= min_candidates else rejected).append(window)
        number = len(accepted) + len(rejected)
        for position in range(start, end + 1):
            membership[position] = number
            if roles[position] != "core":
                roles[position] = "shoulder"
        index = end + 1

    scored = [
        DensityBinScore(
            from_km=bin_.from_km,
            to_km=bin_.to_km,
            count=count,
            per_km=(
                None
                if count is None or bin_.to_km <= bin_.from_km
                else count / (bin_.to_km - bin_.from_km)
            ),
            ratio_to_background=None if count is None else count / background,
            role=roles[position],
            window=membership[position],
        )
        for position, (bin_, count) in enumerate(zip(bins, counts, strict=True))
    ]

    return DensityScan(
        category=category,
        background_per_km=background,
        core_per_km=core,
        min_candidates=min_candidates,
        accepted=accepted,
        rejected=rejected,
        bins=scored,
    )


def density_windows(
    bins: Sequence[DensityBin],
    category: str,
    core_factor: float = DEFAULT_DENSITY_CORE_FACTOR,
    min_candidates: int = DEFAULT_DENSITY_MIN_CANDIDATES,
    weights: Mapping[int, float] | None = None,
) -> list[DensityWindow]:
    """The stretches of ``bins`` dense enough in ``category`` to be an allowance.

    A core of kilometres at or above ``core_factor`` times the route's own mean
    count per occupied kilometre, extended outward while kilometres stay at or
    above that mean. Two levels of one background figure rather than two
    constants: the core is where a rider would say the town is, and the shoulder
    is the approach to it, which a bin threshold alone clips off.

    Accepted only when the window holds at least ``min_candidates``. That bound
    is the one stated in the unit of the decision -- enough to occupy an hour at
    roughly ten minutes a look -- and it is what stops a route with no cluster
    from promoting its own noise.

    ``weights`` maps a bin's index to the weight of its candidates, for when
    ranking can say that one place is worth more than sixty. Absent, every
    candidate weighs one and the score is the count.

    Only the accepted windows. ``density_scan`` is the same rule keeping what
    it rejected, which is what a caller writing an artifact wants.
    """
    scan = density_scan(bins, category, core_factor, min_candidates, weights)
    return [] if scan is None else scan.accepted


@dataclass(frozen=True)
class CandidateWeight:
    """One candidate's weight, with the tags that produced it.

    The components travel with the figure because a bare multiplier is a score
    the project cannot justify, while "roofed, named" is a statement a reader
    can check against the place's own tags.
    """

    value: float
    components: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {"value": round(self.value, 3), "components": list(self.components)}


@dataclass(frozen=True)
class StopPosition:
    """Where a rule placed a stop, and what kind of stop it is.

    The input to matching, kept to the three fields the arithmetic needs, so
    this module stays independent of how a day is scheduled.
    """

    index: int
    kind: str
    at_km: float


@dataclass(frozen=True)
class StopMatch:
    """What a discovered place did or did not establish at one stop's position.

    ``place`` is the match, None when nothing of a target category was in
    reach. ``nearest`` carries the closest candidate of every category
    searched, in reach or not, because a rider can act on "the nearest water is
    3.2 km further on" and cannot act on silence.
    """

    stop: StopPosition
    categories: tuple[str, ...]
    place: Place | None
    nearest: tuple[Place, ...]
    taken_elsewhere: Place | None = None
    # Whether the run's research settled something about the match. Carried on
    # the match rather than looked up again, so the weight a reader is shown is
    # the weight the choice was made on.
    researched: bool = False

    @property
    def weight(self) -> CandidateWeight | None:
        """What the match was worth, and which of its tags and findings said so."""
        return None if self.place is None else candidate_weight(self.place, self.researched)

    @property
    def delta_km(self) -> float | None:
        """Signed distance along the route from the stop's position to the match."""
        return None if self.place is None else self.place.at_km - self.stop.at_km

    @property
    def cost_m(self) -> float | None:
        """What the match cost against the budget, so a reader never recomputes it."""
        return None if self.place is None else reach_cost_m(self.place, self.stop.at_km)


def match_stops(
    stops: Sequence[StopPosition],
    places: Sequence[Place],
    targets: Mapping[str, Sequence[str]],
    reach_budget_m: float = DEFAULT_REACH_BUDGET_M,
    researched: Collection[tuple[str, int]] = (),
) -> list[StopMatch]:
    """Resolve each rule-placed stop against the places discovered near it.

    A stop keeps the position the rule gave it and takes a place only if one
    is in reach, which is one question and not two: whether ``reach_cost_m``
    against that position is within ``reach_budget_m`` (D-31). Admissibility
    and the tie-break are therefore the same figure, which is the point --
    narrowing the candidates by raw distance along the route first would
    discard exactly what the cost exists to weigh.

    It does not hunt: moving a stop until it reaches a place would distort a
    schedule the riding time determined, and naming a place nothing
    established would be worse. So the outcome is an attempt, and a stop that
    stays a position is a correct answer rather than a failure.

    ``targets`` maps a stop kind to the categories admissible for it. It is a
    parameter rather than a table in this module because which category may
    answer which kind is planning guidance, not arithmetic -- the same boundary
    candidate ranking draws.

    One place matches one stop. Where two stops reach the same place the first
    in ``stops`` takes it and the second records that the nearest candidate was
    taken, rather than both claiming it.

    ``researched`` is the OSM references the run's research settled something
    about. It is one more component of the candidate weight, so it orders the
    candidates inside the budget and cannot make one reachable: a researched
    cafe three kilometres off-route is still three kilometres off-route (D-32).

    Within the budget the tie-break is a named place first -- an unnamed bench
    is not somewhere a rider can be told to meet -- and then the smallest cost.
    The cost stays in metres rather than minutes so that re-running the speed
    model cannot change which places matched. Neither term is a detour cost in
    the reported sense: ``offset_m`` is a straight line, and nothing here
    claims a road exists along it.
    """
    if reach_budget_m < 0:
        raise ValueError("reach_budget_m must not be negative")

    by_category: dict[str, list[Place]] = {}
    for place in places:
        by_category.setdefault(place.category, []).append(place)

    claimed: set[tuple[str, int, str]] = set()
    matches: list[StopMatch] = []
    for stop in stops:
        categories = tuple(targets.get(stop.kind, ()))
        pool = [place for name in categories for place in by_category.get(name, [])]

        nearest: list[Place] = []
        for name in categories:
            candidates = by_category.get(name)
            if candidates:
                nearest.append(min(candidates, key=lambda p: (abs(p.at_km - stop.at_km), p.key)))

        # Admissibility is the unweighted cost. A weight orders what is in
        # reach and never buys reach, which is as true of the research
        # component as of the tag weights (D-31, D-32).
        in_reach = [p for p in pool if reach_cost_m(p, stop.at_km) <= reach_budget_m]
        free = [p for p in in_reach if p.key not in claimed]

        def rank(place: Place, at_km: float = stop.at_km) -> tuple[float, tuple[str, int, str]]:
            return _match_rank(place, at_km, is_researched(place, researched))

        chosen = min(free, key=rank) if free else None
        if chosen is not None:
            claimed.add(chosen.key)

        taken = None
        if chosen is None and in_reach:
            taken = min(in_reach, key=rank)

        matches.append(
            StopMatch(
                stop=stop,
                categories=categories,
                place=chosen,
                nearest=tuple(nearest),
                taken_elsewhere=taken,
                researched=chosen is not None and is_researched(chosen, researched),
            )
        )
    return matches


def identifying_tags(place: Place, category: Category) -> dict[str, str]:
    """The tags that say what ``place`` is, as opposed to what was kept about it.

    The ones the category matched on, in the order the category lists its
    filters, so the answer is stable. These are the whole of what identifies an
    unnamed place: "picnic site" and "bus stop with no shelter" are both
    ``rest`` matches and are not the same offer to a rider, and a stop that
    says only "unnamed rest" has dropped the one thing that distinguishes them.
    """
    return {
        key: place.tags[key]
        for key, values in category.tags
        if key in place.tags and (values is None or place.tags[key] in values)
    }


def place_label(place: Place, category: Category) -> str:
    """How a stop names ``place``: its own name, or what the tags say it is.

    An OSM reference alone is not a name a rider can act on, and neither is the
    bare category: this falls back to the matched tag's value, which is the
    level at which a picnic site stops being indistinguishable from a bench.
    """
    if place.name:
        return place.name
    identifying = identifying_tags(place, category)
    if identifying:
        what = next(iter(identifying.values())).replace("_", " ")
        return f"{what[:1].upper()}{what[1:]} (unnamed, OSM {place.osm_type}/{place.osm_id})"
    return f"Unnamed {place.category} (OSM {place.osm_type}/{place.osm_id})"


def _match_rank(
    place: Place, at_km: float, researched: bool = False
) -> tuple[float, tuple[str, int, str]]:
    """The order within the budget: weighted cost, with ``key`` to make it total.

    A named place no longer wins ahead of the cost. That precedence was the
    other half of A-15, and with the gate gone it decided more than it was
    written to: on the slice-4 route it preferred a named village 2.1 km back
    along the route to an unnamed picnic site 340 m away, because the gate used
    to keep the village out of the comparison entirely. What a name is worth is
    now one component of a weight, beside what the place's other tags say it
    is and what the run's research established about it, where a cost can
    outweigh any of them (D-31, D-32).
    """
    return (match_cost_m(place, at_km, researched), place.key)


def reach_cost_m(place: Place, at_km: float) -> float:
    """What reaching ``place`` from a stop at ``at_km`` costs, in metres ridden.

    ``OFFSET_COST_WEIGHT * offset_m + ALONG_ROUTE_COST_WEIGHT * metres along``.
    The detour counts double because it is ridden out and back; the distance
    along the route counts a fifth because the rider covers it either way and
    only the break's position within the day moves. Not a detour cost in the
    reported sense -- ``offset_m`` is a straight line, and whether a road
    follows it is unknown.
    """
    along_m = abs(place.at_km - at_km) * 1000.0
    return OFFSET_COST_WEIGHT * place.offset_m + ALONG_ROUTE_COST_WEIGHT * along_m


def match_cost_m(place: Place, at_km: float, researched: bool = False) -> float:
    """The reach cost divided by what the candidate is worth (D-32).

    What orders the candidates inside the budget. Admissibility stays on the
    unweighted cost: a weight says which of two reachable places answers the
    stop better, and letting it buy reach would make the budget mean something
    different for a place carrying more tags -- or for one the run happened to
    research.
    """
    return reach_cost_m(place, at_km) / candidate_weight(place, researched).value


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


# Tags that establish a rest place is under a roof. Nothing else is read as
# evidence of one: a picnic site is frequently roofed and nothing in its tags
# says so, and a bus stop silent about a shelter is unknown rather than open to
# the sky -- forty-five of the ninety-five on the example track say nothing
# either way (D-04).
SHELTER_TAGS: tuple[tuple[str, str], ...] = (("shelter", "yes"), ("covered", "yes"))


def is_sheltered(place: Place) -> bool:
    """Whether this place is established to be under a roof.

    ``amenity=shelter`` is one by definition; anything else needs a tag that
    says so. A bench, a park or a picnic site is somewhere to stop and not
    somewhere to wait out a shower, which is the distinction a rider in rain
    needs and the flat ``rest`` count cannot make.
    """
    if place.tags.get("amenity") == "shelter":
        return True
    return any(place.tags.get(key) == value for key, value in SHELTER_TAGS)


@dataclass(frozen=True)
class RouteBin:
    """Terrain, candidate density, and accrued stop time over one stretch.

    The three readings are kept side by side and never combined. Flat and dense
    is a stop, steep and empty is not, and a climb whose top has a shelter is a
    different day from one whose top has nothing; a single score would decide in
    advance which of those questions is being asked.

    ``counts`` omits a category whose query failed, which is why
    ``RouteBinTable.categories`` carries each category's status: a missing key is
    unknown and a zero is a negative search result.
    """

    profile: ProfileBin
    counts: dict[str, int]
    riding_min: float | None
    rest_min_accrued: float | None
    rest_min_cumulative: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.profile.to_dict(),
            "counts": dict(self.counts),
            "riding_min": _round_or_none(self.riding_min, 1),
            "rest_min_accrued": _round_or_none(self.rest_min_accrued, 1),
            "rest_min_cumulative": _round_or_none(self.rest_min_cumulative, 1),
        }


def _round_or_none(value: float | None, places: int) -> float | None:
    return None if value is None else round(value, places)


@dataclass(frozen=True)
class RouteBinTable:
    """Every bin of a route, with what the discovery pass found in each.

    One table rather than a density file beside the profile: the reading a day
    is made from is terrain and density together, and two files would have to be
    joined by whoever read them. ``route/profile-*.json`` is left exactly as the
    route step wrote it -- this table recomputes the terrain from the same track
    with the same function instead of editing another step's artifact (L-09),
    so the two cannot drift apart while both remain regenerable.
    """

    bin_km: float
    length_km: float
    ascent_threshold_m: float
    categories: dict[str, dict[str, Any]]
    bins: list[RouteBin]
    assumptions: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "bin_km": self.bin_km,
            "bin_count": len(self.bins),
            "length_km": round(self.length_km, 3),
            "ascent_threshold_m": self.ascent_threshold_m,
            "categories": self.categories,
            "assumptions": self.assumptions,
            "note": (
                "counts are candidates found with the bin, per category: a zero is a "
                "negative search result within that category's radius and a category "
                "absent from counts had no answer at all. rest_min_accrued is the stop "
                "time the rest rule accrues over this bin, measured from the route "
                "start with no day boundary and no final-hour exclusion applied: a "
                "schedule applies those when the day is known."
            ),
            "bins": [bin_.to_dict() for bin_ in self.bins],
        }


# Counts reported per bin beyond the categories searched, each derived from
# places already found rather than from a query of its own.
DERIVED_COUNTS: dict[str, tuple[str, Callable[[Place], bool]]] = {
    "rest_sheltered": ("rest", is_sheltered),
}


def route_bins(
    profile_bins: Sequence[ProfileBin],
    results: Sequence[CategoryResult],
    *,
    bin_km: float,
    length_km: float,
    ascent_threshold_m: float,
    riding_minutes: Callable[[float, float | None], float | None],
    rest_minutes: Callable[[float | None, float | None], float | None],
    assumptions: dict[str, Any] | None = None,
) -> RouteBinTable:
    """Join the terrain, the candidate counts, and the accrued stop time.

    The two rules arrive as callables rather than as models so that this module
    keeps its single dependency on ``geo``: the speed model and the rest rule
    live in ``schedule``, which sits below it, and importing them here would
    reverse the dependency for two pieces of arithmetic.
    """
    rows: list[RouteBin] = []
    cumulative = 0.0
    cumulative_known = True
    last = len(profile_bins) - 1

    for index, profile in enumerate(profile_bins):
        counts: dict[str, int] = {}
        for result in results:
            if result.places is None:
                continue
            inside = _places_in_bin(result.places, profile, final=index == last)
            counts[result.name] = len(inside)
            for label, (category, predicate) in DERIVED_COUNTS.items():
                if category == result.name:
                    counts[label] = sum(1 for place in inside if predicate(place))

        riding = riding_minutes(profile.to_km - profile.from_km, profile.ascent_m)
        accrued = rest_minutes(riding, profile.ascent_m)
        if accrued is None:
            # One unmeasured bin makes every later cumulative figure a
            # understatement, so the running total stops being reported rather
            # than silently continuing without it (D-04).
            cumulative_known = False
        else:
            cumulative += accrued
        rows.append(
            RouteBin(
                profile=profile,
                counts=counts,
                riding_min=riding,
                rest_min_accrued=accrued,
                rest_min_cumulative=cumulative if cumulative_known else None,
            )
        )

    return RouteBinTable(
        bin_km=bin_km,
        length_km=length_km,
        ascent_threshold_m=ascent_threshold_m,
        categories={
            result.name: {
                "radius_m": result.radius_m,
                "status": result.status,
                "found": result.found,
            }
            for result in results
        },
        bins=rows,
        assumptions=assumptions or {},
    )


def _places_in_bin(places: Sequence[Place], profile: ProfileBin, *, final: bool) -> list[Place]:
    """The places of one category inside one bin.

    The final bin takes everything from its start onwards, as
    :meth:`PlaceSurvey.bins` does and for the same reason: a place beyond the
    last track point projects onto the end of the route, so a bounded final bin
    would drop the busiest stretch and the per-bin counts would stop summing to
    the number found.
    """
    return [
        place
        for place in places
        if profile.from_km <= place.at_km and (final or place.at_km < profile.to_km)
    ]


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
                if worst is not None:
                    # What else is in the stretch this category has nothing in.
                    # A gap in one category is not a gap in everything, and a
                    # report that does not say so warns a rider off a stretch
                    # holding a supermarket 43 m from the track.
                    covering, unknown = gap_coverage(self.results, worst, result.name)
                    entry["longest_gap_covered_by"] = [c.to_dict() for c in covering]
                    entry["longest_gap_unknown_categories"] = unknown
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
        """The artifact payload: every place found, with names and coordinates.

        It carries the same per-category summary the response does, gaps
        included. The summary used to exist only in the response, so a reader
        opening a closed run could see that ``long_service_gap`` had fired and
        not what the gap was or which categories covered it -- the event log
        records an issue's code and not its detail. Recomputing it from
        ``places`` is doing the work again rather than reading what the run
        established, which is the same argument that keeps an unmatched stop's
        whole search (D-25) and the density rule's rejected windows (D-27).
        """
        return {
            "length_km": round(self.length_km, 3),
            "endpoint": self.endpoint,
            "gap_warning_km": self.gap_warning_km,
            "categories": self.category_summary(),
            "note": (
                "offset_m is the straight-line distance to the nearest recorded track point, "
                "not a detour distance. A count of zero means nothing with the matched tags "
                "is in OpenStreetMap within the radius searched; it does not mean none exists."
            ),
            "places": [place.to_dict() for place in self.places],
        }
