"""Tests for when the rider reaches each stop of a day (D-38, D-39)."""

from __future__ import annotations

import datetime as dt

from gpx_to_trip.arrivals import arrival_times


def test_the_arrival_counts_the_stops_the_rider_already_took():
    """A break at the second hour is reached later than the riding time alone."""
    day = {
        "day": 1,
        "riding_start_time": "09:00",
        "stops": [
            {"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "after_h": 1.0},
            {"kind": "meal", "name": "Meal stop", "duration_min": 30.0, "after_h": 2.0},
        ],
    }

    arrivals = arrival_times(day, dt.date(2026, 11, 5))

    assert arrivals[0] == dt.datetime(2026, 11, 5, 10, 0)
    assert arrivals[1] == dt.datetime(2026, 11, 5, 11, 20)


def test_the_arrival_counts_the_days_stop_additions_too():
    """A visit taken at the first hour is an hour spent by the second (P1, D-38)."""
    day = {
        "day": 1,
        "riding_start_time": "09:00",
        "stops": [
            {"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "after_h": 1.0},
            {"kind": "meal", "name": "Meal stop", "duration_min": 30.0, "after_h": 2.0},
        ],
        "stop_additions": [
            {
                "name": "Fort",
                "minutes": 60.0,
                "placed_by": "The rider asked for it.",
                "after_h": 1.5,
                "position": "in_ride",
            }
        ],
    }

    arrivals = arrival_times(day, dt.date(2026, 11, 5))

    # The rest stop is before the visit, so its arrival is unchanged.
    assert arrivals[0] == dt.datetime(2026, 11, 5, 10, 0)
    # The meal is after it: 11:20 by the stops alone, an hour later in fact.
    assert arrivals[1] == dt.datetime(2026, 11, 5, 12, 20)


def test_an_addition_outside_the_ride_is_not_counted_twice():
    """A before-ride activity is already in riding_start_time (D-39)."""
    day = {
        "riding_start_time": "10:00",
        "start_time": "09:00",
        "stops": [{"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "after_h": 1.0}],
        "stop_additions": [
            {
                "name": "Museum",
                "minutes": 60.0,
                "placed_by": "Opens at nine.",
                "after_h": 0.0,
                "position": "before_ride",
            },
            {
                "name": "Dinner",
                "minutes": 60.0,
                "placed_by": "At the end.",
                "after_h": 4.0,
                "position": "after_ride",
            },
        ],
    }

    assert arrival_times(day, dt.date(2026, 11, 5))[0] == dt.datetime(2026, 11, 5, 11, 0)


def test_an_addition_at_the_same_mark_comes_after_the_break():
    """D-39: at one position the break is first, so the addition does not delay it."""
    day = {
        "riding_start_time": "09:00",
        "stops": [{"kind": "meal", "name": "Meal stop", "duration_min": 30.0, "after_h": 2.0}],
        "stop_additions": [
            {
                "name": "Fort",
                "minutes": 45.0,
                "placed_by": "The rider asked for it.",
                "after_h": 2.0,
                "position": "in_ride",
            }
        ],
    }

    assert arrival_times(day, dt.date(2026, 11, 5))[0] == dt.datetime(2026, 11, 5, 11, 0)


def test_an_addition_nothing_places_makes_every_arrival_unknown():
    """The minutes are spent at a position nothing recorded (D-04)."""
    day = {
        "riding_start_time": "09:00",
        "stops": [{"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "after_h": 1.0}],
        "stop_additions": [
            {"name": "Fort", "minutes": 60.0, "placed_by": "Asked for.", "position": "in_ride"}
        ],
    }

    assert arrival_times(day, dt.date(2026, 11, 5)) == {}


def test_a_stop_with_no_riding_mark_has_no_arrival():
    day = {"riding_start_time": "09:00", "stops": [{"kind": "rest", "name": "Rest stop"}]}

    assert arrival_times(day, dt.date(2026, 11, 5)) == {}
