"""Days, discoveries and placements the tests of the stop modules share."""

from __future__ import annotations

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.stops.placement import place_day_stops
from gpx_to_trip.types.places import Discovered, Place


def _discovered(*found: Place) -> Discovered:
    return Discovered(
        places=list(found),
        radius_m={place.category: CATEGORIES[place.category].radius_m for place in found},
        source_ids={place.category: [f"osm-{place.category}-1"] for place in found},
    )


def _place_stops(day: dict, *args, **kwargs):
    """The one placement step over a day given no legs, so its stops keep their marks."""
    return place_day_stops(day, [], [], *args, **kwargs)


def _day(*stops: dict) -> dict:
    """A day response with no span, so the stops keep the marks they were given."""
    return {"day": 1, "stops": list(stops)}


def _derived(at_km: float, kind: str = "meal") -> dict:
    return {
        "kind": kind,
        "name": "Meal stop",
        "duration_min": 30,
        "at_km": at_km,
        "after_h": 2.0,
        "derived": True,
        "notes": "Nothing has been looked up here yet.",
    }


def _decided(at_km: float | None, osm_id: int | None, **overrides) -> dict:
    stop = {
        "kind": "attraction",
        "name": "Fort Ostrog",
        "duration_min": 40,
        "at_km": at_km,
        "derived": False,
        "source_ids": ([f"osm-node-{osm_id}"] if osm_id is not None else []) + ["w-sights-1"],
        "notes": "Taken on the sights worker's finding.",
    }
    stop.update(overrides)
    return stop


def _timed_day(after_h: float = 2.0, at_km: float = 20.0, **overrides) -> dict:
    """A day with a start time, so its stops have an hour the rider arrives at."""
    day = {
        "day": 1,
        "start_time": "09:00",
        "riding_start_time": "09:00",
        "stops": [{**_derived(at_km), "after_h": after_h}],
    }
    day.update(overrides)
    return day


def _with_hours(place: Place, value: str) -> Place:
    place.tags["opening_hours"] = value
    return place
