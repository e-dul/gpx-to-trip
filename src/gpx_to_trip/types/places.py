"""The places records: what a discovery pass found, and what is read from it.

One object may be in two categories -- a guest house with a restaurant -- so
``Place.key`` includes the category. ``offset_m`` is a straight line to the
nearest recorded track point, never a riding cost; a detour is ``stops``'
(D-86).

Beside them: ``Gap``, a stretch with no place of one category near it, and
``GapCoverage``, what another category holds inside it (D-35);
``CandidateWeight``, a candidate's worth with the tags that produced it
(D-87); and ``PlacesAnswer``, the places answering one query, with those
listed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from math import ceil
from typing import Any

from gpx_to_trip.constants.places import DEFAULT_GAP_WARNING_KM
from gpx_to_trip.models.base import OsmReferenced
from gpx_to_trip.models.sources import Source


@dataclass(frozen=True)
class Place(OsmReferenced):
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
class Discovered:
    """The places a run found, with the radius each category was searched at.

    ``source_ids`` are each category's searches and, under its ref, the lookup
    of a place looked up by name; ``place_rules.sources_of`` reads a place's.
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
            found.setdefault(place.osm_key, place)
        return found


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
class PlacesAnswer:
    """The places of a pass that answer a query, and the ones it lists.

    ``listed`` is the quickest to reach with each one's detour in minutes;
    ``breakdown`` counts every match by the tags the categories query on, and
    is empty where nothing was cut.
    """

    matched: list[Place]
    listed: list[tuple[Place, float]]
    breakdown: list[tuple[str, int]]
    speed_kmh: float

    @property
    def cut(self) -> bool:
        return len(self.listed) < len(self.matched)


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
    def status(self) -> str:
        if not self.searched:
            return "not_searched"
        return "failed" if self.places is None else "ok"

    @property
    def found(self) -> int | None:
        return None if self.places is None else len(self.places)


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


@dataclass(frozen=True)
class CategoryAnswer:
    """One category as this call answered it.

    ``unasked`` counts the places the endpoint returned from outside the
    rectangles asked for.
    """

    result: CategoryResult
    sources: list[Source]
    unasked: int


@dataclass
class Searched:
    """A pass's categories as searched or carried, with the sources behind them."""

    results: list[CategoryResult] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    discarded: dict[str, int] = field(default_factory=dict)
    fetched: list[str] = field(default_factory=list)
