"""The discovery pass: what is found near the route, and what it is called.

The discovery pass this module supports runs *before* stage boundaries are
chosen (D-10): a boundary picked without knowing where the next settlement lies
cannot become an overnight area. It is deliberately cheap. It establishes
roughly what is where, and leaves judgement, opening hours, and verification to
the research that follows.

A count of zero is a negative search result, never an absence: it means nothing
carrying the matched tags is in OpenStreetMap within the radius searched. A
category whose query failed reports None, so a lost query cannot be read as an
empty stretch of road.

Pure: no network and no filesystem, so the parsing and the gap arithmetic are
tested against recorded responses. ``gaps`` returns every stretch between
consecutive places, before the first and after the last included, and the
summary counts only those past the warning threshold, the longest exactly.
``gap_coverage`` says which *other* categories hold candidates inside a gap,
and which cannot say because their own query failed (D-35); its nearest
covering candidate is the one nearest the track, since a gap has no reference
position inside it.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from math import ceil
from typing import Any

from .geo import Point, TrackIndex
from .places import LABEL_CATEGORIES, Category, CategoryResult, Place, TagFilter
from .text import fold

# A stretch without a given service longer than this is worth the caller's
# attention rather than being left in the figures.
DEFAULT_GAP_WARNING_KM = 30.0

# Where water is answered from, in the order a row names them: shops and food
# places first, water points once fetched (D-35).
WATER_SOURCES: tuple[str, ...] = ("supplies", "food", "water")


# Query geometry is thinned to this fraction of the category's search radius.
# A corridor is a buffer around the thinned line, so spacing has to be read
# against the radius and not in metres: between two vertices this far apart the
# corridor's half-width still holds about 93% of the radius on a straight
# track. That is not a guarantee: a winding track leaves the line between two
# vertices, and a place within the radius of the track can fall outside every
# circle (measured: 5 `attraction` objects). It is the rule wherever the query floor below does not apply.
VERTEX_SPACING_FRACTION = 0.75


# A category searched within less than this is queried at this radius and
# filtered back to its own (D-52). Below about a kilometre an exact-match
# statement costs the same whatever its radius, so the wider circle is nearly
# free, and its margin over the category's radius buys sparse vertices with a
# guarantee: spaced ``query - radius`` apart, every track point is within the
# margin of a vertex, so every place within the radius of the track is within
# the query radius of a vertex, however the track winds.
QUERY_RADIUS_FLOOR_M = 1200.0


def query_radius_for(radius_m: float) -> float:
    """The radius sent to the server when searching within ``radius_m`` (D-52).

    The floor applies only where its guaranteed spacing, ``floor - radius``, is
    no denser than the default ``VERTEX_SPACING_FRACTION`` of the radius,
    which holds up to about 686 m. Just under the floor the margin would shrink towards zero
    and the vertex count grow without bound, so a radius there, as from a
    ``--radius`` override, is queried as it stands.
    """
    if radius_m <= 0:
        raise ValueError("radius_m must be positive")
    margin = QUERY_RADIUS_FLOOR_M - radius_m
    return QUERY_RADIUS_FLOOR_M if margin >= radius_m * VERTEX_SPACING_FRACTION else radius_m


def vertex_spacing_for(radius_m: float) -> float:
    """How far apart query vertices may be when searching within ``radius_m``.

    The query floor's margin where the floor applies, which guarantees the
    radius is covered (D-52); ``VERTEX_SPACING_FRACTION`` of the radius
    elsewhere, which does not.
    """
    query_m = query_radius_for(radius_m)
    if query_m > radius_m:
        return query_m - radius_m
    return radius_m * VERTEX_SPACING_FRACTION


def centre_tolerance_for(radius_m: float) -> float:
    """How far past ``radius_m`` a way's reported centre may lie and still be kept.

    ``within_radius``'s allowance for an object reported by its centre. It was
    the vertex spacing until D-52 separated the two; it stays at the fraction
    of the radius it always was, so a wider query does not widen what a
    category accepts.
    """
    return radius_m * VERTEX_SPACING_FRACTION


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
    reading that the stretch has nothing. On route 1 the day warned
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

    The second return is the categories whose own query failed or was never
    sent: inside this stretch they are unknown rather than empty, and a reader told only about
    the covering categories would take their silence for absence (D-04).
    """
    covering: list[GapCoverage] = []
    unknown: list[str] = []
    for result in results:
        # A village node is not water: a label category covers nothing.
        if result.name == exclude or result.name in LABEL_CATEGORIES:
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


def place_from_element(
    element: dict[str, Any],
    category: str,
    filters: Sequence[TagFilter],
    track: TrackIndex,
) -> Place | None:
    """Build a :class:`Place` from one Overpass element, positioned against ``track``.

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
    position = track.project(Point(lat=lat, lon=lon))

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
    # Whether a visit costs entry: a lead for the worker researching it, and
    # for the report. In the Overpass answer already, so keeping it changes no
    # query and no cache entry.
    "fee",
    # The names §3.1 compares a rider's with (D-55). They are in the Overpass
    # answer already, so keeping them changes no query and no cache entry.
    "alt_name",
    "official_name",
    "short_name",
    # What separates a rest place from a roadside object of the same kind: a
    # roofed bus stop with a bench is a place to wait out a shower, a bare pole
    # is not, and only the tags tell them apart.
    "shelter",
    "covered",
    "bench",
    # The chain a shop belongs to, which the store of local facts' chain facts
    # are matched on (D-101). In the Overpass answer already.
    "brand",
    "brand:wikidata",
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
                "query_radius_m": result.query_radius_m,
                "status": result.status,
            }
            if not result.searched:
                # Not asked for this pass (D-84): no figure of
                # any kind, and nothing that reads as an empty search.
                pass
            elif result.places is None:
                entry["error"] = result.error
            elif result.name in LABEL_CATEGORIES:
                # Kilometres without a settlement are not a service gap.
                pass
            elif result.name == "water":
                # Water points are one source of water among three: the gap
                # is the water row's, over all of them (D-35), never the taps' alone.
                pass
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

    def water_summary(self) -> dict[str, Any] | None:
        """Where water comes from along the route: one row over every source of it.

        Supplies and food answer it, and water points join them once fetched
        (D-35): on route 2 one broken tap made a 95.7 km
        water gap while 52 shops and 32 food places stood inside it. The gap
        is over the union of the sources answered; a source that failed or
        was not searched is named, never counted as empty (D-04). None where
        the pass holds none of the sources at all.
        """
        by_name = {result.name: result for result in self.results}
        sources = [by_name[name] for name in WATER_SOURCES if name in by_name]
        if not sources:
            return None
        answered = [result for result in sources if result.places is not None]
        row: dict[str, Any] = {
            "answered_from": [result.name for result in answered],
            "unknown_categories": [r.name for r in sources if r.places is None],
            "water_points": by_name["water"].status if "water" in by_name else "not_searched",
            "found": sum(len(result.places or []) for result in answered),
            "gap_warning_km": self.gap_warning_km,
        }
        if not answered:
            row["longest_gap"] = None
            return row
        found = gaps([p for result in answered for p in result.places or []], self.length_km)
        worst = longest_gap(found)
        row["longest_gap"] = worst.to_dict() if worst is not None else None
        row["gaps_over_warning"] = sum(1 for gap in found if gap.length_km >= self.gap_warning_km)
        return row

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
            "water": self.water_summary(),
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
            "water": self.water_summary(),
            "note": (
                "offset_m is the straight-line distance to the nearest recorded track point, "
                "not a detour distance. A count of zero means nothing with the matched tags "
                "is in OpenStreetMap within the radius searched; it does not mean none exists."
            ),
            "places": [place.to_dict() for place in self.places],
        }


def query_places(
    places: Iterable[Place],
    *,
    categories: Sequence[str] = (),
    from_km: float | None = None,
    to_km: float | None = None,
    name: str | None = None,
    tags: Sequence[tuple[str, str | None]] = (),
) -> list[Place]:
    """The places of a pass matching every filter given, along the route.

    A view for the agent's questions -- the candidates near a point or along a
    stretch (procedure §3), the shops near a kilometre, a candidate's tags for a
    brief -- so no run answers them with its own script over the whole pass.
    It selects and never ranks or matches: ``name`` is the folded words of a
    name occurring in it, which D-55 refuses for a match and a reader asking
    "which palaces are there" needs. A tag filter is ``(key, value)``, or
    ``(key, None)`` for any value.
    """
    wanted = fold(name) if name else None
    matched: list[Place] = []
    for place in places:
        if categories and place.category not in categories:
            continue
        if from_km is not None and place.at_km < from_km:
            continue
        if to_km is not None and place.at_km > to_km:
            continue
        if wanted is not None and wanted not in fold(place.name or ""):
            continue
        if any(
            key not in place.tags or (value is not None and place.tags[key] != value)
            for key, value in tags
        ):
            continue
        matched.append(place)
    return sorted(matched, key=lambda place: (place.at_km, place.key))


def tag_breakdown(places: Iterable[Place], keys: Iterable[str]) -> list[tuple[str, int]]:
    """How many of ``places`` carry each ``key=value`` of the given keys, most first.

    What a cut list of :func:`query_places` cannot show: what the places left
    out *are*. "147 match, 20 listed" says only that there is more; "historic=
    wayside_cross 61, historic=castle 9" says which ``--tag`` narrows it to the
    nine. ``keys`` are the ones the discovery categories query on, so a name or
    a website never reads as a kind of place. A place counts once per pair it
    carries, so the counts may sum past the number of places.
    """
    wanted = set(keys)
    counts: dict[str, int] = {}
    for place in places:
        for key, value in place.tags.items():
            if key in wanted:
                pair = f"{key}={value}"
                counts[pair] = counts.get(pair, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))
