"""What a place found near the route is: the category vocabulary and the place.

The types every module about places shares -- ``Category`` and
``CATEGORIES``, ``Place``, a category's ``CategoryResult``, and what makes a
rest place sheltered. ``survey`` finds and summarises places, ``weights`` says
what a candidate is worth, and ``route_table`` builds the per-kilometre route
table and the density rule. Each depends on this module, and the one other
edge among them is ``weights`` reading ``route_table.DensityBin``.

Nothing here touches the network or the filesystem. Query building and HTTP
live in ``overpass``; the artifacts are written by the ``cli_`` modules.

Three things this module keeps straight. A failed category is ``None`` and an
empty one ``[]``, because no answer and nothing there are different facts
(D-04). An object may be in two categories -- a guest house with a restaurant
-- so ``Place.key`` includes the category. And ``offset_m`` is a straight line
to the nearest recorded track point, never a riding cost; a detour is
``stops``' (D-86).

``Category.description`` is what a source register's row reads as, so it names
the kinds of place the category's tags select and stays an enumeration: a
caveat inside it would read as part of what was searched, and caveats belong to
a ``Source``'s ``limitations``. ``is_sheltered`` is the one tag judgement made
here, and it reads only tags that establish a roof.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

# Tag filters per category. The value is the list of accepted values for that
# key, or None to accept any value the key carries.
TagFilter = tuple[str, list[str] | None]


@dataclass(frozen=True)
class TagGroup:
    """A set of tag filters queried together: the unit a query is built from.

    Each group is thinned with its category and chunked from its own filter
    count, so adding a group to a category costs that group's queries and
    leaves every other group's query text, and so its cache entries, as they
    were (D-24). A category's first group is named after
    the category; any other is named ``<category>-<what it adds>``, which is
    what its evidence files and source ids carry.
    """

    name: str
    tags: list[TagFilter]


@dataclass(frozen=True)
class Category:
    """What one category looks for, and how far from the route it may be.

    The radius is part of the category because the planning tolerance is: a town
    four kilometres off the route is a legitimate overnight area, while a tap
    four kilometres away is not a water point on this ride.

    One or more tag groups, every one at the category's radius; what they find
    is one category's places, merged by ``survey.dedupe``.
    """

    radius_m: float
    groups: tuple[TagGroup, ...]
    # What the category matches, as prose a rider can act on rather than a
    # label. It is what a source register's row reads as (D-35), so it names
    # the kinds of place the tags above actually select instead of restating
    # the category's own name -- and it stays an enumeration, because a caveat
    # inside it would read as part of what was searched for. The caveats belong
    # to the source's ``limitations``, where a reader looks for them.
    description: str
    # False for a category whose places are labels, not somewhere to stop: a
    # settlement names a stretch (D-83). Such a category has no
    # gaps of its own, covers no other category's, gets no density windows,
    # and is no stop line's match.
    service: bool = True
    # False for a category fetched on demand: only where the request asks for
    # it, never by default (D-84). Until it is fetched it reads
    # as not searched, never as none found (D-04).
    first_pass: bool = True

    @property
    def tags(self) -> list[TagFilter]:
        """Every group's filters, in group order: what a found place is matched
        and labelled against, whichever group's query returned it."""
        return [tag_filter for group in self.groups for tag_filter in group.tags]


CATEGORIES: dict[str, Category] = {
    "overnight": Category(
        radius_m=4000.0,
        groups=(
            TagGroup(
                "overnight",
                [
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
            ),
        ),
        description="Hotels, guest houses, hostels, campsites and huts",
        first_pass=False,
    ),
    "water": Category(
        radius_m=400.0,
        groups=(
            TagGroup(
                "water",
                [("amenity", ["drinking_water", "water_point"]), ("man_made", ["water_tap"])],
            ),
        ),
        description="Drinking water: public taps, fountains and water points",
        first_pass=False,
    ),
    "food": Category(
        radius_m=1200.0,
        groups=(
            TagGroup(
                "food",
                [("amenity", ["restaurant", "cafe", "fast_food", "bar", "pub"])],
            ),
        ),
        description="Restaurants, cafes, bars, pubs and takeaways",
    ),
    "supplies": Category(
        radius_m=1500.0,
        groups=(
            TagGroup(
                "supplies",
                [
                    ("shop", ["supermarket", "convenience", "bakery", "greengrocer"]),
                    ("amenity", ["marketplace"]),
                ],
            ),
        ),
        description="Supermarkets, convenience shops, bakeries, greengrocers and markets",
    ),
    "attraction": Category(
        radius_m=2500.0,
        groups=(
            TagGroup(
                "attraction",
                [("tourism", ["attraction", "viewpoint", "museum", "artwork"]), ("historic", None)],
            ),
        ),
        description="Attractions, viewpoints, museums, artworks and anything tagged historic",
    ),
    "rest": Category(
        radius_m=600.0,
        groups=(
            TagGroup(
                "rest",
                [
                    # A bare bench is not queried (D-73): on both routes
                    # benches were most of the category (315 of 498 rest places on the
                    # first) and none of what a question or a break asked for. A bus
                    # stop's `bench=yes` is still kept, as what makes it a seat.
                    ("amenity", ["shelter"]),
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
            ),
        ),
        description=(
            "Somewhere to stop without a service: shelters, picnic sites, parks and bus "
            "stops, roofed or not"
        ),
    ),
    "toilets": Category(
        radius_m=600.0,
        groups=(
            TagGroup(
                "toilets",
                [("amenity", ["toilets"])],
            ),
        ),
        description="Public toilets",
        first_pass=False,
    ),
    # A feature the rider names as the stop itself -- "next stop lake in
    # Bielawa ~20min" -- which no other category can retrieve: pass 2 placed
    # that stop on a campsite 15 m off the track, the only object near the
    # reservoir anything here could find, and the day stayed provisional on it.
    #
    # A pass is the same kind of stop: "it should be at Przełęcz Wilcza" named a
    # saddle no category retrieved, and the stop was settled on a bus stop
    # partway up the climb. A pass is mapped as ``natural=saddle`` or, where a
    # road crosses it, ``mountain_pass=yes`` on the road's node; both are asked.
    #
    # Six values, so six exact statements per vertex (D-51) against
    # ``overpass.DEFAULT_QUERY_BUDGET``. As a regex this category timed out at
    # 120 s; matched exactly, ten vertices answered in 3 s. The radius is the
    # attraction tolerance: a named feature is a thing to go and look
    # at, not a service the day depends on passing.
    #
    # Most of these are mapped as ways or relations, so the position is the
    # feature's centre (``out center``), not where the route meets it. For a
    # long lake that centre can sit kilometres from the track and the
    # candidate's reach cost says so -- which is the honest reading, and the
    # reason this category cannot be matched by position alone.
    "natural": Category(
        radius_m=2500.0,
        groups=(
            TagGroup(
                "natural",
                [
                    ("natural", ["water", "peak", "beach", "saddle"]),
                    ("landuse", ["reservoir"]),
                    ("mountain_pass", ["yes"]),
                ],
            ),
        ),
        description="Lakes, reservoirs, summits, mountain passes and beaches",
    ),
    # The settlements the route passes, as labels for its stretches and stops
    # (D-83): a window, an area break or a stop is called by
    # the ``place`` nodes it holds, and never promises the services a town
    # usually has (D-11, D-29, L-08). The radius is the ``supplies`` one, as a
    # starting figure. ``place`` is the filter's key, so the rank is kept.
    "settlement": Category(
        radius_m=1500.0,
        groups=(TagGroup("settlement", [("place", ["city", "town", "village", "hamlet"])]),),
        description="Cities, towns, villages and hamlets",
        service=False,
    ),
}

# What every pass searches, and what is fetched only on demand (D-84).
FIRST_PASS: tuple[str, ...] = tuple(name for name, c in CATEGORIES.items() if c.first_pass)
ON_DEMAND: tuple[str, ...] = tuple(name for name, c in CATEGORIES.items() if not c.first_pass)


def searched_categories(days: int | None, extra: Sequence[str], has_request: bool) -> list[str]:
    """The categories a pass searches, in vocabulary order (D-84).

    The first pass always; with a request, ``overnight`` unless the request is
    a single day -- where a day ends is read from it -- and the on-demand
    categories the request names in ``extra_categories``. Without a request,
    the first pass alone: discovery starts before §1 has one.
    """
    wanted = set(FIRST_PASS)
    if has_request:
        wanted.update(extra)
        if days != 1:
            wanted.add("overnight")
    return [name for name in CATEGORIES if name in wanted]


# A place of a kind that is a glance, not a visit: research spends nothing on
# it (D-78), and a settlement's names leave it out while its counts keep it
# (D-83). Counted per tag in the ranking, so a wrong cut is visible; a rider's
# interest restores one through the plan's note.
MINOR_KINDS: tuple[tuple[str, str], ...] = (
    ("historic", "wayside_cross"),
    ("historic", "wayside_shrine"),
    ("historic", "memorial"),
    ("tourism", "artwork"),
)


def minor_kind(tags: Mapping[str, str]) -> str | None:
    """The minor-kind tag ``tags`` carry, as ``key=value``, or None."""
    for key, value in MINOR_KINDS:
        if tags.get(key) == value:
            return f"{key}={value}"
    return None


# The categories that label the route rather than serve the rider.
LABEL_CATEGORIES: frozenset[str] = frozenset(
    name for name, category in CATEGORIES.items() if not category.service
)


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
class CategoryResult:
    """What the pass established about one category.

    ``places`` is None when the query failed or was never sent. That is not
    the same as an empty list, and the difference must survive into the response: an empty list says
    the route has no such service in OpenStreetMap, while None says this run
    does not know.
    """

    name: str
    radius_m: float
    places: list[Place] | None
    error: str | None = None
    # The spacing of the geometry this category was queried with, derived from
    # its own radius. Recorded because it is what the corridor's shape rests on.
    vertex_spacing_m: float | None = None
    # The radius actually sent, wider than ``radius_m`` under the query floor
    # (D-52); places beyond ``radius_m`` were filtered out locally.
    query_radius_m: float | None = None
    # False for a category this pass was not asked for (D-84):
    # ``places`` is None, and it reads as not searched -- neither none found
    # nor a failure.
    searched: bool = True

    @property
    def status(self) -> str:
        if not self.searched:
            return "not_searched"
        return "failed" if self.places is None else "ok"

    @property
    def found(self) -> int | None:
        return None if self.places is None else len(self.places)


# Tags that establish a rest place is under a roof. Nothing else is read as
# evidence of one: a picnic site is frequently roofed and nothing in its tags
# says so, and a bus stop silent about a shelter is unknown rather than open to
# the sky -- forty-five of the ninety-five on the example track say nothing
# either way (D-04).
SHELTER_TAGS: tuple[tuple[str, str], ...] = (("shelter", "yes"), ("covered", "yes"))


def priority_rank(category: str, priority: Sequence[str]) -> int:
    """0 for a category the rider prioritises, 1 for any other (D-53).

    The one priority helper every ordering reads -- ``stops``, ``resolve`` and
    ``ranking`` (the order, D-78) -- so the rule cannot drift between three
    copies. Binary on purpose: ``interest_categories`` is a priority, not an
    exclusion and not a ranking among the named ones, so a category the rider
    left out still sorts after, never away, and each caller breaks the tie on
    its own terms.
    """
    return 0 if category in priority else 1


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
class Discovered:
    """The places a run found, with the radius each category was searched at.

    ``radius_m`` holds the categories the pass answered. ``failed`` names those
    whose query failed, which a reader says apart from not searched (D-84).
    """

    places: list[Place]
    radius_m: dict[str, float]
    source_ids: dict[str, list[str]]
    failed: frozenset[str] = frozenset()


def discovered_places(
    document: Mapping[str, Any], recorded: Sequence[Mapping[str, Any]]
) -> Discovered:
    """A discovery pass's document and its register, as places, radii and source ids.

    A matched stop's ``source_ids`` name every source of its category rather
    than the one chunk the place came from: a place carries no chunk index, and
    naming the category's whole discovery pass is accurate where guessing a
    chunk would not be.

    ``recorded`` is the register the same pass wrote, which the caller resolves
    because the run is what resolves a document's path (D-43); an empty one
    leaves every category without source ids.
    """
    found = [
        Place(
            osm_type=entry["osm_type"],
            osm_id=entry["osm_id"],
            category=entry["category"],
            name=entry.get("name"),
            lat=entry["lat"],
            lon=entry["lon"],
            at_km=entry["at_km"],
            offset_m=entry["offset_m"],
            tags=entry.get("tags", {}),
        )
        for entry in document["places"]
    ]
    # A category the pass has no answer for -- not searched, or its query
    # failed -- is left out, which is how every reader of ``radius_m`` reads
    # it as unknown rather than none found (D-84).
    categories = document.get("categories") or {}
    radius = {
        name: detail["radius_m"]
        for name, detail in categories.items()
        if detail.get("radius_m") is not None
        and detail.get("status") not in ("not_searched", "failed")
    }
    failed = frozenset(name for name, d in categories.items() if d.get("status") == "failed")

    ids: dict[str, list[str]] = {}
    for source in recorded:
        identifier = source.get("id", "")
        for name in radius:
            if identifier.startswith(f"osm-{name}-"):
                ids.setdefault(name, []).append(identifier)
    return Discovered(places=found, radius_m=radius, source_ids=ids, failed=failed)
