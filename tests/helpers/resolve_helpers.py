"""Builders for the tests of §3.1's stop lines (`resolve`): a place, a request, a reading, a resolution."""

from __future__ import annotations

from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    StopReading,
)
from gpx_to_trip.resolve.stops import resolve_stops
from gpx_to_trip.types.places import Place


def _place(name, at_km, *, osm_id, category="attraction", offset_m=50.0, tags=None) -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category=category,
        name=name,
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags=tags or {},
    )


def _request(mandatory=(), locked=(), interest_categories=()) -> TripRequest:
    return TripRequest(
        title="Bardo to Swidnica",
        track="example/single-day.gpx",
        default_start_time="08:00",
        mandatory_stops=list(mandatory),
        locked_decisions=list(locked),
        preferences={"interest_categories": list(interest_categories)},
    )


def _reading(line, *, field="mandatory_stops", **parts) -> StopReading:
    return StopReading(field=field, line=line, kind=parts.pop("kind", "attraction"), **parts)


def _one(readings, places, request=None, **kwargs):
    request = request or _request(mandatory=[r.line for r in readings])
    resolution = resolve_stops(readings, request, places, **kwargs)
    assert not resolution.refused, resolution.issues
    return resolution


def _codes(resolution) -> set[str]:
    return {issue.code for issue in resolution.issues}
