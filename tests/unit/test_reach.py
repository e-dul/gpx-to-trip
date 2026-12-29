"""Tests for what reaching a place costs and the candidates in reach."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _candidate

from gpx_to_trip.reach import cheapest_to_reach, detour_min


def test_the_detour_is_twice_the_offset_at_the_speed():
    """Out and back, a straight line, so a lower bound (D-86)."""
    place = _candidate("Zamek", 10.0, offset_m=1000.0)
    assert detour_min(place, 20.0) == pytest.approx(6.0)
    assert detour_min(place, 16.0) == pytest.approx(7.5)


def test_a_cut_keeps_the_cheapest_to_reach_and_lists_them_along_the_route():
    """Not the first along the route: a cut must not drop one end of a stretch."""
    places = [
        _candidate("Start, far off", 60.0, offset_m=900.0),
        _candidate("Middle", 65.0, offset_m=100.0),
        _candidate("End, by the track", 70.0, offset_m=20.0),
    ]

    kept = cheapest_to_reach(places, 2)

    assert [place.name for place, _ in kept] == ["Middle", "End, by the track"]
    assert [round(detour, 2) for _, detour in kept] == [0.75, 0.15]  # minutes at 16 km/h


def test_from_a_point_the_smaller_detour_comes_first_then_the_nearer():
    near_far_off = _candidate("Near, far off", 48.1, offset_m=700.0)
    on_far_along = _candidate("Further on, by the track", 49.5, offset_m=60.0)

    kept = cheapest_to_reach([near_far_off, on_far_along], 1, at_km=48.0)

    ((place, detour),) = kept
    assert place.name == "Further on, by the track"
    assert detour == pytest.approx(detour_min(on_far_along, 16.0))
