"""Legs: where a day's riding time falls along them (D-39)."""

from __future__ import annotations

import pytest

from gpx_to_trip.legs import Leg, ride_position


def test_leg_rejects_a_backwards_span():
    with pytest.raises(ValueError, match="cannot end before"):
        Leg(from_km=10.0, to_km=5.0, ascent_m=0.0)


def test_the_boundary_is_whether_riding_follows_not_a_distance():
    assert ride_position(32.0, 0.0, 64.7) == "in_ride"
    assert ride_position(64.651, 0.0, 64.7) == "after_ride"
    assert ride_position(0.05, 0.0, 64.7) == "before_ride"
    # A position nothing can place is unplaced, never assumed to be a break.
    assert ride_position(None, 0.0, 64.7) == "unknown"
    assert ride_position(32.0, None, None) == "unknown"
