"""Tests for the shared text normalisation."""

from __future__ import annotations

from gpx_to_trip.utils.text import extend_distinct, fold, join_numbers, slug


def test_folding_equals_a_riders_ascii_spelling_of_letters_nfkd_leaves_whole():
    """NFKD alone turns *Łódź* into *odz*; the table is what makes it *lodz*."""
    assert fold("Łódź") == fold("Lodz") == "lodz"
    assert fold("Øresund") == "oresund"
    assert fold("Straße") == fold("STRASSE")
    assert fold("  Zamek   Grodno ") == "zamek grodno"


def test_a_slug_follows_the_same_fold():
    """Run 2's "Pałac Kornów" became ``paac-kornow``: an ASCII encoding dropped the ł."""
    assert slug("5 min at Pałac Kornów", "line") == "5-min-at-palac-kornow"
    assert slug("Żmigród", "run") == "zmigrod"
    assert slug("—", "worker") == "worker"


def test_numbers_join_in_ascending_order():
    assert join_numbers([3, 1, 2]) == "1, 2, 3"


def test_a_list_is_extended_in_order_without_new_repeats():
    assert extend_distinct(["b", "a"], ["c", "a", "c"]) == ["b", "a", "c"]
    assert extend_distinct([], ["b", "a", "b"]) == ["b", "a"]
    # A repeat the first list already holds is not this function's to remove.
    assert extend_distinct(["a", "a"], ["a"]) == ["a", "a"]
