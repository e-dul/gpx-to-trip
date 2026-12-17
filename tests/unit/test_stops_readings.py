"""Tests for the readings that are never applied (D-65)."""

from __future__ import annotations

from helpers.place_helpers import _candidate
from helpers.stop_helpers import _day, _discovered, _place_stops

from gpx_to_trip.types.places import Place


def _lunch_at(place: Place) -> tuple[str, dict]:
    return (
        "stop-candidates",
        {
            "stops": [
                {
                    "kind": "meal",
                    "name": "Lunch by the lake",
                    "duration_min": 30,
                    "at_km": place.at_km,
                    "osm_type": place.osm_type,
                    "osm_id": place.osm_id,
                }
            ]
        },
    )


def test_a_riders_lunch_at_a_lake_lists_the_places_that_serve_it():
    """Today's run: 'lunch close to Bielawa Lake' named a lake, and the restaurants were found by hand."""
    lake = _candidate("Jezioro", 40.66, offset_m=330.0, category="natural")
    restaurant = _candidate("Przystan", 39.94, offset_m=38.0)
    shop = _candidate("Zabka", 40.1, offset_m=20.0, category="supplies")
    far = _candidate("Elsewhere", 52.0, offset_m=10.0)

    placed = _place_stops(
        _day(),
        _discovered(lake, restaurant, shop, far),
        {"meal": ["food", "supplies"]},
        decided=[_lunch_at(lake)],
        reading_h=0.25,
    )

    (lunch,) = placed.stops
    assert lunch["name"] == "Lunch by the lake"  # the rider's place stands
    assert [option["name"] for option in lunch["alternatives"]] == ["Przystan", "Zabka"]
    assert "in the window around it: 1 food, 1 supplies" in lunch["notes"]
    assert "Elsewhere" not in str(lunch["alternatives"])


def test_an_unnamed_place_is_counted_and_never_offered():
    """A rest at Przełęcz Wilcza was offered an unnamed viewpoint, stone and manor."""
    lake = _candidate("Jezioro", 40.66, offset_m=330.0, category="natural")
    unnamed = _candidate(None, 40.0, offset_m=5.0)
    restaurant = _candidate("Przystan", 39.94, offset_m=38.0)

    placed = _place_stops(
        _day(),
        _discovered(lake, unnamed, restaurant),
        {"meal": ["food"]},
        decided=[_lunch_at(lake)],
        reading_h=0.25,
    )

    (lunch,) = placed.stops
    assert [option["name"] for option in lunch["alternatives"]] == ["Przystan"]
    assert "in the window around it: 2 food" in lunch["notes"]


def test_a_riders_lunch_at_a_restaurant_adds_nothing():
    restaurant = _candidate("Przystan", 39.94, offset_m=38.0)

    placed = _place_stops(
        _day(),
        _discovered(restaurant),
        {"meal": ["food", "supplies"]},
        decided=[_lunch_at(restaurant)],
        reading_h=0.25,
    )

    assert "alternatives" not in placed.stops[0]


def test_without_a_reading_hour_nothing_is_read():
    lake = _candidate("Jezioro", 40.66, offset_m=330.0, category="natural")

    placed = _place_stops(_day(), _discovered(lake), {"meal": ["food"]}, decided=[_lunch_at(lake)])

    assert "alternatives" not in placed.stops[0]
