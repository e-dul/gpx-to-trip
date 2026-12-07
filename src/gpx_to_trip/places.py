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

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

# Tag filters per category. The value is the list of accepted values for that
# key, or None to accept any value the key carries.
TagFilter = tuple[str, list[str] | None]


@dataclass(frozen=True)
class Narrowing:
    """What one filter's statement also asks, so the server leaves the rest out (D-84).

    ``required`` keys the object must carry (a ``name``); ``excluded``
    ``(key, value)`` pairs it must not. Neither adds a statement: they narrow
    the one the filter already is (D-51).
    """

    required: tuple[str, ...] = ()
    excluded: tuple[tuple[str, str], ...] = ()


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
    # Per filter, ``key=value`` or a bare ``key`` for a key-only one: what its
    # statement also asks (D-84). A filter with none is sent as it stands.
    narrowing: Mapping[str, Narrowing] = field(default_factory=dict)

    def narrowing_for(self, key: str, value: str | None) -> Narrowing:
        """The narrowing of one filter, or none."""
        return self.narrowing.get(key if value is None else f"{key}={value}", Narrowing())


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
                [
                    ("tourism", ["attraction", "viewpoint", "museum", "artwork"]),
                    ("historic", None),
                    ("historic", ["building"]),
                ],
                # An unnamed historic building is never researched (87 of 107
                # on route 1), so it is not fetched (D-84): every other
                # historic value, and a historic building only with a name.
                narrowing={
                    "historic": Narrowing(excluded=(("historic", "building"),)),
                    "historic=building": Narrowing(required=("name",)),
                },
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
                # Water only with a name, and not a channel or a basin: 92-96%
                # of what was found was unnamed and none of it researched; a
                # rider asks for a lake by name (D-84).
                narrowing={
                    "natural=water": Narrowing(
                        required=("name",),
                        excluded=tuple(
                            ("water", value)
                            for value in ("wastewater", "basin", "river", "stream", "canal")
                        ),
                    )
                },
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


# A place of a kind that is a glance, not a visit, by the name a request gives
# the kind and the tag values that make one (A-19, D-84). The pass sets it aside
# unless the request names the kind in ``extra_categories``; a settlement's
# names leave it out (D-83). Kept, a glance is an ordinary place of its class
# ``glance`` (``weights``), first only where the request also names the kind in
# ``interest_categories``. A tag holding several values (``memorial;monument``)
# matches by any of them.
MINOR_KINDS: dict[str, tuple[tuple[str, str], ...]] = {
    "wayside_cross": (("historic", "wayside_cross"),),
    "wayside_shrine": (("historic", "wayside_shrine"),),
    "memorial": tuple(("historic", value) for value in ("memorial", "monument", "tomb", "grave")),
    "marker": tuple(("historic", value) for value in ("stone", "boundary_stone", "milestone")),
    "exhibit": tuple(
        ("historic", value)
        for value in (
            "cannon",
            "aircraft",
            "tank",
            "locomotive",
            "railway_car",
            "vehicle",
            "plough",
            "roadroller",
        )
    ),
    "artwork": (("tourism", "artwork"),),
}

# Each minor kind by the name a request gives it, with what it holds, as the
# response names a kind it set aside (D-84).
MINOR_KIND_DESCRIPTIONS: dict[str, str] = {
    "wayside_cross": "Roadside crosses",
    "wayside_shrine": "Roadside shrines and chapels",
    "memorial": "Memorials, monuments, tombs and graves",
    "marker": "Penance crosses, boundary stones and milestones",
    "exhibit": "Cannons, aircraft, tanks and other vehicles on display",
    "artwork": "Artwork: sculptures, murals and statues",
}
MINOR_KIND_NAMES: tuple[str, ...] = tuple(MINOR_KINDS)

# The classes inside ``attraction`` a request may name beside the categories
# (D-53): what ``weights.place_class`` already told apart, in the order a tag
# is tested -- a viewpoint, then anything with a ``historic`` tag, then a place
# with a door. ``attraction`` still names all of them.
VISIT_TOURISM = frozenset({"museum", "gallery", "zoo", "aquarium", "theme_park"})
ATTRACTION_CLASSES: tuple[str, ...] = ("historic", "viewpoint", "museum")


def _tag_values(tags: Mapping[str, str], key: str) -> set[str]:
    """The values of one tag, a ``;`` list split."""
    return {part.strip() for part in tags.get(key, "").split(";") if part.strip()}


def minor_kind(tags: Mapping[str, str]) -> str | None:
    """The name of the minor kind ``tags`` make a place, or None."""
    for kind, pairs in MINOR_KINDS.items():
        if any(value in _tag_values(tags, key) for key, value in pairs):
            return kind
    return None


def attraction_class(tags: Mapping[str, str]) -> str:
    """What an attraction is, in the classes a request and the weight name (A-19, D-53).

    ``historic`` is any ``historic`` tag; ``attraction`` is the rest.
    """
    if tags.get("tourism") == "viewpoint":
        return "viewpoint"
    if "historic" in tags:
        return "historic"
    if tags.get("tourism") in VISIT_TOURISM:
        return "museum"
    return "attraction"


def interest_names(
    categories: Collection[str] | str, tags: Mapping[str, str], ref: str | None = None
) -> frozenset[str]:
    """Every name a rider's interest may know a place by (D-53).

    Its categories, its class inside ``attraction`` and its minor kind: a
    rider who names ``historic`` means the castle, not the viewpoint beside it.
    ``ref`` is the place's own OSM reference (``node/1``), the name a place the
    rider picked for research is listed under beside the request's interests
    (D-67).
    """
    names = {categories} if isinstance(categories, str) else set(categories)
    if ref is not None:
        names.add(ref)
    if "attraction" in names:
        names.add(attraction_class(tags))
    kind = minor_kind(tags)
    if kind is not None:
        names.add(kind)
    return frozenset(names)


def set_aside(places: Sequence[Place], kept: Collection[str]) -> tuple[list[Place], list[Place]]:
    """``places`` split into those the pass keeps and those it sets aside (D-84)."""
    keep: list[Place] = []
    aside: list[Place] = []
    for place in places:
        (aside if set_aside_kind(place.tags, kept) else keep).append(place)
    return keep, aside


def set_aside_kind(tags: Mapping[str, str], kept: Collection[str]) -> str | None:
    """The minor kind a place is set aside as, by name, or None where it stays (D-84).

    ``kept`` are the kinds the request names; a place of any other minor kind
    is set aside.
    """
    kind = minor_kind(tags)
    return kind if kind is not None and kind not in kept else None


# The categories that label the route rather than serve the rider.
LABEL_CATEGORIES: frozenset[str] = frozenset(
    name for name, category in CATEGORIES.items() if not category.service
)


# A place's address and how to reach it: kept apart from its tags (``Place.contact``).
CONTACT_TAG_PREFIXES: tuple[str, ...] = ("addr:", "contact:")
CONTACT_TAGS: tuple[str, ...] = ("phone", "email")


def contact_tags(tags: Mapping[str, Any]) -> dict[str, str]:
    """The address and contact tags of an OSM element's tags.

    One level under a prefix only: `addr:city:simc` and `addr:street:sym_ul`
    are the Polish register's codes, no search term.
    """
    return {
        key: str(value)
        for key, value in tags.items()
        if key in CONTACT_TAGS or (key.startswith(CONTACT_TAG_PREFIXES) and key.count(":") == 1)
    }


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
    # Its address and contact tags (``CONTACT_TAG_PREFIXES``, ``CONTACT_TAGS``),
    # apart from ``tags``: a worker's search terms and the number that closes a
    # lead, which nothing ranks or filters on, so neither the ranking nor
    # `query-places` carries them (D-79).
    contact: dict[str, str] = field(default_factory=dict)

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
            **({"contact": self.contact} if self.contact else {}),
        }

    @classmethod
    def from_dict(cls, entry: Mapping[str, Any]) -> Place:
        """A place as ``to_dict`` wrote it into a pass."""
        return cls(
            osm_type=entry["osm_type"],
            osm_id=entry["osm_id"],
            category=entry["category"],
            name=entry.get("name"),
            lat=entry["lat"],
            lon=entry["lon"],
            at_km=entry["at_km"],
            offset_m=entry["offset_m"],
            tags=entry.get("tags", {}),
            contact=entry.get("contact", {}),
        )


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
    # The route kilometres per rectangle this category was queried with (D-11);
    # None for a category not fetched. A pass is carried only at the same one.
    segment_km: float | None = None
    # False for a category this pass was not asked for (D-84):
    # ``places`` is None, and it reads as not searched -- neither none found
    # nor a failure.
    searched: bool = True
    # The minor kinds the pass set aside, which no reader reads but the carry
    # (D-84): searched, so never *not searched*, and out of ``places``.
    set_aside: list[Place] = field(default_factory=list)

    @property
    def set_aside_counts(self) -> dict[str, int]:
        """How many were set aside, per kind name."""
        counts: dict[str, int] = {}
        for place in self.set_aside:
            kind = set_aside_kind(place.tags, ())
            if kind is not None:
                counts[kind] = counts.get(kind, 0) + 1
        return dict(sorted(counts.items()))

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


def category_priority_rank(category: str, priority: Sequence[str]) -> int:
    """0 for a category the rider prioritises in whole or in part, 1 for any other (D-53).

    For an ordering of categories, not of places (a break reading's bins, an
    area's options): ``attraction`` counts where the rider named it or a class
    or a minor kind inside it, so *historic places* still leads with
    attractions. A place is read by ``priority_rank``, which tells the castle
    from the viewpoint.
    """
    if category in priority:
        return 0
    inside = set(ATTRACTION_CLASSES) | set(MINOR_KIND_NAMES)
    return 0 if category == "attraction" and inside & set(priority) else 1


def priority_rank(
    categories: Collection[str] | str,
    priority: Sequence[str],
    tags: Mapping[str, str] | None = None,
    ref: str | None = None,
) -> int:
    """0 for a place the rider prioritises, 1 for any other (D-53).

    The one priority predicate every ordering reads -- ``stops``, ``resolve`` and
    ``ranking`` (the order, D-78) -- so the rule cannot drift between copies. It
    reads what the place is, not its category alone: a name in ``priority`` may
    be a category, a class inside ``attraction`` or a minor kind
    (``interest_names``). Binary on purpose: ``interest_categories`` is a
    priority, not an exclusion and not a ranking among the named ones, so a
    place the rider left out still sorts after, never away, and each caller
    breaks the tie on its own terms.
    """
    return 0 if interest_names(categories, tags or {}, ref) & set(priority) else 1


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
    ``set_aside`` holds the minor kinds the pass left out unless asked for: a
    rider naming one by name asks for it, so a stop line can match it, and a
    stop matched to one is looked up in ``by_reference`` (D-84). Nothing else
    counts or lists them.
    """

    places: list[Place]
    radius_m: dict[str, float]
    source_ids: dict[str, list[str]]
    failed: frozenset[str] = frozenset()
    set_aside: list[Place] = field(default_factory=list)

    @property
    def named(self) -> list[Place]:
        """Every place a stop can be matched to: the kept places, then those set aside."""
        return [*self.places, *self.set_aside]

    def by_reference(self) -> dict[tuple[str, int], Place]:
        """Each place a stop can name, by OSM reference; a kept place wins."""
        found: dict[tuple[str, int], Place] = {}
        for place in self.named:
            found.setdefault((place.osm_type, place.osm_id), place)
        return found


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
    found = [Place.from_dict(entry) for entry in document["places"]]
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
    aside = [Place.from_dict(entry) for entry in document.get("set_aside") or []]
    return Discovered(places=found, radius_m=radius, source_ids=ids, failed=failed, set_aside=aside)
