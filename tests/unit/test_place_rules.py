"""Tests for the category vocabulary and the place types every place module shares."""

from __future__ import annotations

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.place_rules import (
    category_priority_rank,
    interest_names,
    minor_kind,
    priority_rank,
    set_aside_kind,
)


def test_a_category_row_reads_as_what_was_searched_for():
    """CATEGORIES carried descriptions nothing used, so rows were generated."""
    assert CATEGORIES["food"].description == "Restaurants, cafes, bars, pubs and takeaways"
    # An enumeration, not a caveat: the caveats belong to a source's
    # limitations, where a reader looks for them (D-35).
    assert "verification" not in CATEGORIES["attraction"].description


def test_a_minor_kind_is_a_name_over_the_tag_values_that_make_it():
    """D-84: the sweep's values are grouped under kind names."""
    kinds = {
        ("historic", "wayside_cross"): "wayside_cross",
        ("historic", "wayside_shrine"): "wayside_shrine",
        ("historic", "monument"): "memorial",
        ("historic", "tomb"): "memorial",
        ("historic", "grave"): "memorial",
        ("historic", "boundary_stone"): "marker",
        ("historic", "stone"): "marker",
        ("historic", "milestone"): "marker",
        ("historic", "cannon"): "exhibit",
        ("historic", "locomotive"): "exhibit",
        ("tourism", "artwork"): "artwork",
    }
    for (key, value), kind in kinds.items():
        assert minor_kind({key: value}) == kind
    assert minor_kind({"historic": "castle"}) is None
    assert minor_kind({"historic": "ruins", "tourism": "attraction"}) is None


def test_a_tag_of_several_values_matches_by_any_of_them():
    """Route 1's Pomnik poległych, `memorial;monument`, escaped an exact match."""
    assert minor_kind({"historic": "memorial;monument"}) == "memorial"
    assert minor_kind({"historic": "castle; stone"}) == "marker"
    assert minor_kind({"historic": "memorials"}) is None


def test_a_place_is_set_aside_unless_the_request_names_its_kind():
    tomb = {"historic": "tomb"}
    assert set_aside_kind(tomb, ()) == "memorial"
    assert set_aside_kind(tomb, ["memorial"]) is None
    assert set_aside_kind(tomb, ["marker"]) == "memorial"


def test_an_interest_names_a_place_by_category_class_kind_and_reference():
    palace = {"historic": "manor"}
    assert interest_names("attraction", palace) == {"attraction", "historic"}
    assert interest_names("attraction", {"tourism": "viewpoint"}) == {"attraction", "viewpoint"}
    assert interest_names("attraction", {"tourism": "gallery"}) == {"attraction", "museum"}
    assert interest_names("attraction", {"historic": "boundary_stone"}) >= {"marker", "historic"}
    assert interest_names("natural", {}, "node/7") == {"natural", "node/7"}


def test_priority_reads_what_a_place_is_not_its_category_alone():
    castle = {"historic": "castle"}
    lookout = {"tourism": "viewpoint"}
    assert priority_rank("attraction", ["historic"], castle) == 0
    assert priority_rank("attraction", ["historic"], lookout) == 1
    assert priority_rank("attraction", ["attraction"], lookout) == 0
    assert priority_rank("natural", ["attraction"], {}) == 1
    assert priority_rank("natural", ["node/7"], {}, "node/7") == 0
    assert priority_rank(["food", "attraction"], ["food"]) == 0


def test_a_category_counts_as_prioritised_where_a_class_or_kind_inside_it_is_named():
    """*Historic places* still lead a break reading with attractions (D-53, D-65)."""
    assert category_priority_rank("attraction", ["historic"]) == 0
    assert category_priority_rank("attraction", ["wayside_shrine"]) == 0
    assert category_priority_rank("attraction", ["attraction"]) == 0
    assert category_priority_rank("natural", ["historic"]) == 1
    assert category_priority_rank("food", ["food"]) == 0
