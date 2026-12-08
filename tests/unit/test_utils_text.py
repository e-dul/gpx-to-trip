"""Tests for the shared text normalisation."""

from __future__ import annotations

from gpx_to_trip.utils.text import fold, slug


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
