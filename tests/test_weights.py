"""Tests for what a candidate place is worth: its tag weights and its research."""

from __future__ import annotations

import pytest
from place_helpers import _candidate, _reference

from gpx_to_trip.places import Place
from gpx_to_trip.route_table import DensityBin
from gpx_to_trip.weights import bin_candidate_weights, candidate_weight, is_researched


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


def test_bin_weights_are_a_mean_and_an_empty_bin_has_none():
    """A bin with no candidate is absent, not 1.0: unknown is not average."""
    bins = [
        DensityBin(from_km=0.0, to_km=1.0, counts={"rest": 2}),
        DensityBin(from_km=1.0, to_km=2.0, counts={"rest": 0}),
    ]
    plain = _candidate(None, 0.2, offset_m=10.0, category="rest")
    named_and_roofed = _candidate("Shelter", 0.8, offset_m=10.0, category="rest")
    named_and_roofed.tags["shelter"] = "yes"

    weights = bin_candidate_weights([plain, named_and_roofed], "rest", bins)

    assert weights == {0: pytest.approx((1.0 + 2.0) / 2)}


def test_the_research_join_is_the_osm_reference_and_not_the_name():
    """A worker's spelling cannot credit the wrong place (D-37)."""
    place = _candidate("Katedra św. Jana", 20.1, offset_m=100.0)

    assert is_researched(place, {_reference(place)}) is True
    assert is_researched(place, {("way", place.osm_id)}) is False
    assert candidate_weight(place, researched=True).components == ("named", "researched")


def test_research_reaches_a_window_score_as_well_as_a_match():
    """One weight, used at both places a candidate is weighed (D-32)."""
    bins = [DensityBin(from_km=0.0, to_km=1.0, counts={"rest": 1})]
    place = _candidate(None, 0.5, offset_m=10.0, category="rest")

    assert bin_candidate_weights([place], "rest", bins) == {0: pytest.approx(1.0)}
    weighted = bin_candidate_weights([place], "rest", bins, researched={_reference(place)})
    assert weighted == {0: pytest.approx(1.5)}
