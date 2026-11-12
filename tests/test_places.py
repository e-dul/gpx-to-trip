"""Tests for the category vocabulary and the place types every place module shares."""

from __future__ import annotations

from gpx_to_trip.places import CATEGORIES


def test_a_category_row_reads_as_what_was_searched_for():
    """CATEGORIES carried descriptions nothing used, so rows were generated."""
    assert CATEGORIES["food"].description == "Restaurants, cafes, bars, pubs and takeaways"
    # An enumeration, not a caveat: the caveats belong to a source's
    # limitations, where a reader looks for them (D-35).
    assert "verification" not in CATEGORIES["attraction"].description
