"""Places and tracks the tests of `place_rules`, `survey`, `weights` and `route_table` share."""

from __future__ import annotations

import json

from gpx_to_trip.types.places import Place
from gpx_to_trip.utils.geo import Point
from helpers.paths import FIXTURES


def _line(count: int = 200) -> list[Point]:
    """A straight north-going track, roughly 200 m between points."""
    return [Point(49.4717 + i * 0.0018, 20.0192) for i in range(count)]


def _place(at_km: float, category: str = "water", osm_id: int = 1, **overrides) -> Place:
    defaults = {
        "osm_type": "node",
        "osm_id": osm_id,
        "category": category,
        "name": None,
        # On a track due north, so places kilometres apart along it are on the ground too.
        "lat": 49.0 + at_km / 111.195,
        "lon": 20.0,
        "at_km": at_km,
        "offset_m": 100.0,
        "tags": {},
    }
    return Place(**{**defaults, **overrides})


def _candidate(
    name: str | None, at_km: float, offset_m: float = 50.0, category: str = "food"
) -> Place:
    """A place at a position, identified by that position so keys stay distinct."""
    return Place(
        osm_type="node",
        osm_id=int(at_km * 1000) + int(offset_m),
        category=category,
        name=name,
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags={},
    )


def _reference(place: Place) -> tuple[str, int]:
    return (place.osm_type, place.osm_id)


def _fixture(name: str) -> dict:
    path = FIXTURES / "overpass" / name
    return json.loads(path.read_text(encoding="utf-8"))
