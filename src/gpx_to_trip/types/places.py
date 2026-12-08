"""A place found near the route, and the places a run found.

One object may be in two categories -- a guest house with a restaurant -- so
``Place.key`` includes the category. ``offset_m`` is a straight line to the
nearest recorded track point, never a riding cost; a detour is ``stops``'
(D-86).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any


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
