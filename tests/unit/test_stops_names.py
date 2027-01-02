"""The name a stop is shown by and named back by (D-16, D-83)."""

from __future__ import annotations

from gpx_to_trip.models.stops import PlannedStop, candidate_id
from gpx_to_trip.stops.names import place_kind, planned_stop_name, shown_name


def test_a_place_is_worded_from_its_tags_a_yes_by_its_key():
    """The 12-21 run's day table: «Złota Perła», «Odido», «Wieża starościńska» carried none."""
    assert place_kind("amenity=restaurant") == "restaurant"
    assert place_kind("shop=convenience") == "convenience shop"
    assert place_kind("historic=yes") == "historic place"
    assert place_kind("tourism=attraction, historic=castle") == "attraction"
    assert place_kind(None) is None


def test_a_place_is_shown_with_what_it_is_unless_its_name_says_it():
    common = {"kind": "meal", "position": False, "settlement": None, "at_km": 35.8}
    assert shown_name("Złota Perła", what="amenity=restaurant", **common) == (
        "Złota Perła (restaurant)"
    )
    assert shown_name("Dworek Restaurant", what="amenity=restaurant", **common) == (
        "Dworek Restaurant"
    )


def test_a_position_is_shown_by_its_purpose_and_town_else_its_km():
    common = {"position": True, "at_km": 72.2, "what": None}
    assert shown_name("Olkusz", kind="attraction", settlement="Olkusz", **common) == (
        "Sightseeing in Olkusz"
    )
    assert shown_name("after the climb", kind="rest", settlement=None, **common) == (
        "Break at km 72.2"
    )


def test_a_planned_stop_is_named_as_the_day_view_shows_it():
    """12-23: the plan held «Olkusz» and a climb break by the rider's line; the
    chat and the report showed «Sightseeing in Olkusz» and «Break at km 72.2»."""
    line = "5 min stop after the climb at km 70.1-72.2 on day 2"
    lines = {candidate_id("mandatory_stops", line): line}
    town = PlannedStop(
        name="Olkusz", kind="attraction", resolution="position", town="Olkusz", at_km=127.6
    )
    climb = PlannedStop(
        name=line,
        kind="rest",
        resolution="position",
        candidate_id=candidate_id("mandatory_stops", line),
        at_km=72.2,
    )
    place = PlannedStop(name="Lewiatan", kind="resupply", what="shop=convenience", at_km=118.3)

    assert planned_stop_name(town, lines) == "Sightseeing in Olkusz"
    assert planned_stop_name(climb, lines) == "Break at km 72.2"
    assert planned_stop_name(place, lines) == "Lewiatan (convenience shop)"


def test_the_riders_word_stands_before_the_maps_name():
    """D-83: «Fort remains (Relikty …)» without what it is; once where the two are the same."""
    fort = PlannedStop(
        name="Relikty założenia obronnego",
        called="Fort remains",
        what="historic=archaeological_site",
    )
    shop = PlannedStop(name="Biedronka", called="biedronka", what="shop=supermarket")

    assert planned_stop_name(fort, {}) == "Fort remains (Relikty założenia obronnego)"
    assert planned_stop_name(shop, {}) == "Biedronka (supermarket)"
