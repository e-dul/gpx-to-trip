"""The category vocabulary a request and discovery share, with its row shapes.

``Category.description`` is what a source register's row reads as, so it names
the kinds of place the category's tags select and stays an enumeration: a
caveat inside it would read as part of what was searched, and caveats belong to
a ``Source``'s ``limitations``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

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


# What is fetched only on demand (D-84).
ON_DEMAND: tuple[str, ...] = tuple(name for name, c in CATEGORIES.items() if not c.first_pass)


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


MINOR_KIND_NAMES: tuple[str, ...] = tuple(MINOR_KINDS)


# The classes inside ``attraction`` a request may name beside the categories
# (D-53): what ``weights.place_class`` already told apart, in the order a tag
# is tested -- a viewpoint, then anything with a ``historic`` tag, then a place
# with a door. ``attraction`` still names all of them.
ATTRACTION_CLASSES: tuple[str, ...] = ("historic", "viewpoint", "museum")
