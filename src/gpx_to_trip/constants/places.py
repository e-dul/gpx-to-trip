"""The figures and vocabularies about places, with the category table's row shapes.

The category vocabulary a request and discovery share, the tag values that name a
kind or a class, the parameters of a discovery pass and what a candidate is worth.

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


# The settlement ranks, as OpenStreetMap's `place` tag names them, most
# important first: what the settlement category searches for, what a label
# orders by (D-83), and what an overnight area is cut between and named by
# down to a village (D-57).
SETTLEMENT_RANKS: tuple[str, ...] = ("city", "town", "village", "hamlet")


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
                    # pole with no roof matches too, which is why _KEPT_TAGS carries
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
    # ``constants.network.DEFAULT_QUERY_BUDGET``. As a regex this category timed out at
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
        groups=(TagGroup("settlement", [("place", list(SETTLEMENT_RANKS))]),),
        description="Cities, towns, villages and hamlets",
        service=False,
    ),
}


# What every pass searches, and what is fetched only on demand (D-84).
FIRST_PASS: tuple[str, ...] = tuple(name for name, c in CATEGORIES.items() if c.first_pass)

# The first pass in two groups (D-84): what a first proposal is made from,
# then what can follow it. ``overnight`` is the first group's, though the
# request decides whether the trip needs it.
FIRST_GROUP: tuple[str, ...] = ("overnight", "settlement", "food", "supplies", "attraction")
SECOND_GROUP: tuple[str, ...] = ("natural", "rest")

# The ways a pass can be asked (D-24), and the groups each asks broadly: one
# request for the group, its shared keys asked with any value. Every other
# category is asked exactly, in a request of its own with every value named.
QUERY_FORMS: dict[str, tuple[tuple[str, ...], ...]] = {
    "mixed": (FIRST_GROUP,),
    "exact": (),
    "broad": (FIRST_GROUP, SECOND_GROUP),
}
DEFAULT_QUERY_FORM = "mixed"

# The keys a broad request may ask with any value. Never ``natural``, which
# returns every mapped tree, nor ``highway``, every road.
BROAD_KEYS = frozenset({"amenity", "tourism", "shop", "leisure", "historic"})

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

# How many of a group's sights are named for sightseeing time the rider picked
# no place for, in the ranked order (D-83).
SIGHTS_TOLD = 5


# The classes inside ``attraction`` a request may name beside the categories
# (D-53): what ``weights.place_class`` already told apart, in the order a tag
# is tested -- a viewpoint, then anything with a ``historic`` tag, then a place
# with a door. ``attraction`` still names all of them.
ATTRACTION_CLASSES: tuple[str, ...] = ("historic", "viewpoint", "museum")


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

# The tourism values of a place with a door, the class ``museum`` (D-53).
VISIT_TOURISM = frozenset({"museum", "gallery", "zoo", "aquarium", "theme_park"})

# The categories that label the route rather than serve the rider.
LABEL_CATEGORIES: frozenset[str] = frozenset(
    name for name, category in CATEGORIES.items() if not category.service
)

# A place's address and how to reach it: kept apart from its tags (``Place.contact``).
CONTACT_TAG_PREFIXES: tuple[str, ...] = ("addr:", "contact:")
CONTACT_TAGS: tuple[str, ...] = ("phone", "email")

# Tags that establish a rest place is under a roof. Nothing else is read as
# evidence of one: a picnic site is frequently roofed and nothing in its tags
# says so, and a bus stop silent about a shelter is unknown rather than open to
# the sky -- forty-five of the ninety-five on the example track say nothing
# either way (D-04).
SHELTER_TAGS: tuple[tuple[str, str], ...] = (("shelter", "yes"), ("covered", "yes"))


# The parameters a pass's places depend on: a previous pass is carried only
# where every one of them matches this call's.
CARRY_PARAMETERS: tuple[str, ...] = ("radius", "segment_km", "query_budget", "endpoint")

# How far off the track a place the rider names is looked for, and how far
# around an article the map's own names are read (D-123).
LOOKUP_REACH_M = 5000.0
LOOKUP_AROUND_M = 300.0

# Route kilometres per rectangle (D-11): the fastest of 2.5, 5 and 10 km for
# every category on both example routes (2026-12-03), since shorter stretches
# at a wide radius overlap and the server scans the same ground again.
DEFAULT_SEGMENT_KM = 10.0


SETTLEMENT_RADIUS_M = CATEGORIES["settlement"].radius_m

# The settlement ranks an overnight area is cut between and named by (D-57):
# what a rider names a night by, down to a village. A hamlet is neither.
AREA_NAME_RANKS: tuple[str, ...] = SETTLEMENT_RANKS[: SETTLEMENT_RANKS.index("village") + 1]

# The categories counted inside an overnight area, for the evening and the
# next morning: food, a shop, things to see (D-104). Counts, never findings.
AREA_COUNTED_CATEGORIES: tuple[str, ...] = ("food", "supplies", "attraction")


# A stretch without a given service longer than this is worth the caller's
# attention rather than being left in the figures.
DEFAULT_GAP_WARNING_KM = 30.0

# How far past its radius a way's reported centre may lie, as a fraction of
# the radius: what a category accepts, not a property of the query's shape
# (D-11). It was the circles' vertex spacing until the two were separated.
CENTRE_TOLERANCE_FRACTION = 0.75


# What a candidate's own tags are worth, as increments on a base of 1.0. Not a
# score of how good a place is, which nothing here could justify: each entry
# names a tag that was *retained* at discovery and says what its presence is
# worth, so a weight is always readable back as the tags that produced it.
#
# The case that asked for them: at km 10.54 of route 1 a shelter and
# a picnic site sat at the same kilometre, and 7.8 metres of reach cost chose
# between them. In rain the shelter is far the better stop, the discrimination
# was available in the tags _KEPT_TAGS already retains, and match time was
# exactly where it did not happen.
#
# The *presence* of ``opening_hours`` is deliberately worth nothing. L-08
# measured it across two runs: both values had to be verified anyway and both
# were misleading, so a place carrying one is not a better stop for carrying
# it. A crowd-sourced statement of what a place *is* ages well; one of when it
# is *open* does not.
#
# What a mapped value *says* is a different question, and ``shut_on_arrival``
# is the answer to it: the one component below that subtracts. A value this run
# already holds, read against the hour the day arrives and saying the place is
# shut then, orders that candidate behind an open one -- and no further, since
# the value is a lead and the reading is of a syntax read in part (D-40).
CANDIDATE_WEIGHTS: dict[str, float] = {
    # A roof is the one quality that changes what a stop is for in bad
    # weather. ``amenity=shelter`` is the place itself; ``shelter`` and
    # ``covered`` are what separate a roofed bus stop from a bare pole.
    "roofed": 0.5,
    # Somewhere to sit, where the tags say so rather than the category
    # implying it.
    "seating": 0.25,
    # Restores what A-15's named-first precedence was written to protect: an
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
    # this is a record the run has read. It orders candidates inside a stop's
    # window and widens nothing (D-87, D-86).
    "researched": 0.5,
    # The rider's interest: a place of a category, a class or a minor kind they
    # prioritised, or a place they named for research, is worth more to any of
    # their stops (D-87, revisiting D-65's choice to keep the priority out of
    # the weight).
    "priority": 0.5,
    # A category the stop itself asked for: a break rhythm's ``prefer`` ("joined
    # with resupply or viewpoint"), or supplies for a break that is also the
    # resupply (D-85). Worth more than the priority, being this stop's words.
    "preferred": 0.75,
    # The only component that subtracts, and the only one read against a
    # moment rather than off the place alone: the hours the run already holds
    # say this place is shut when the day reaches it. Half, not a veto: the
    # value is crowd-sourced and often wrong -- a run on route 1 met an
    # ``Apr-Oct`` that was wrong about November -- so it orders the candidate
    # behind an open one inside the same window and takes nothing else away.
    # An absent or unreadable value is unknown and carries no component at
    # all, which is how it stays distinct from a mapped closure (D-04).
    "shut_on_arrival": -0.5,
}
