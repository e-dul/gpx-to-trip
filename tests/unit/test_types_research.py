"""The research records: what refuses one, and what it says of why."""

from __future__ import annotations

from gpx_to_trip.types.research import Merge, Researched
from gpx_to_trip.types.result import Issue


def test_an_error_refuses_a_merge_and_a_warning_does_not():
    assert not Merge([], [Issue("c", "warning", "m")]).refused
    assert Merge([], [Issue("c", "error", "m")]).refused


def test_a_run_without_research_counts_nothing():
    empty = Researched.empty()

    assert len(empty) == 0
    data = empty.to_dict()
    assert data["merged_candidates"] is None
    assert data["counted"] == []
