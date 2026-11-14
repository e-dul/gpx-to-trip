"""Tests for what a candidate place is worth: its tag weights and its research."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _candidate, _reference

from gpx_to_trip.places import Place
from gpx_to_trip.weights import candidate_weight, is_researched


def test_a_candidate_weight_names_the_tags_that_produced_it():
    """A bare multiplier would be a score; the components make it checkable."""
    sheltered_stop = Place(
        osm_type="node",
        osm_id=1,
        category="rest",
        name="Bielawa Plac Koscielny",
        lat=0.0,
        lon=0.0,
        at_km=38.3,
        offset_m=20.0,
        tags={"highway": "bus_stop", "shelter": "yes", "bench": "yes", "website": "http://x"},
    )

    weight = candidate_weight(sheltered_stop)

    assert weight.components == ("roofed", "seating", "named", "contactable")
    assert weight.value == pytest.approx(2.5)


def test_an_opening_hours_tag_is_worth_nothing():
    """L-08 measured it: both values had to be verified and both misled."""
    with_hours = _candidate("Cafe", 10.0, offset_m=10.0)
    with_hours.tags["opening_hours"] = "Mo-Su 09:00-17:00"

    assert candidate_weight(with_hours).components == ("named",)


def test_the_research_join_is_the_osm_reference_and_not_the_name():
    """A worker's spelling cannot credit the wrong place (D-37)."""
    place = _candidate("Katedra św. Jana", 20.1, offset_m=100.0)

    assert is_researched(place, {_reference(place)}) is True
    assert is_researched(place, {("way", place.osm_id)}) is False
    assert candidate_weight(place, researched=True).components == ("named", "researched")
