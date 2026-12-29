"""A day's longest stretch with no shop and with no food, over the route at discovery's distance."""

from __future__ import annotations

from gpx_to_trip.report.gaps import day_service_gaps
from gpx_to_trip.types.report import ServiceGap


def _pass(supplies_km, food_km, *, supplies="ok", food="ok"):
    return {
        "gap_warning_km": 30.0,
        "categories": {
            "supplies": {"status": supplies, "radius_m": 1500.0},
            "food": {"status": food, "radius_m": 1200.0},
        },
        "places": [{"category": "supplies", "at_km": km} for km in supplies_km]
        + [{"category": "food", "at_km": km} for km in food_km],
    }


def test_the_longest_stretch_is_read_over_the_days_km_its_ends_included():
    """Single-day-alt's day: 56.5 km with no food, the stretch to the day's end."""
    supplies, food = day_service_gaps(_pass([10.0, 22.3, 48.0, 70.0], [5.0, 24.6]), 0.0, 81.1)

    assert supplies == ServiceGap("supplies", "searched", 1500.0, 22.3, 48.0, 30.0)
    assert not supplies.consider
    assert (food.from_km, food.to_km) == (24.6, 81.1) and food.consider


def test_a_place_outside_the_day_counts_for_no_day_but_its_own():
    """Day 2 runs km 60–100: the shop at km 50 is day 1's."""
    supplies, _ = day_service_gaps(_pass([50.0, 80.0], [70.0]), 60.0, 100.0)

    assert (supplies.from_km, supplies.to_km) == (60.0, 80.0)


def test_a_category_not_searched_or_failed_is_unknown_never_none():
    supplies, food = day_service_gaps(
        _pass([], [], supplies="not_searched", food="failed"), 0.0, 40.0
    )

    assert (supplies.status, supplies.from_km) == ("not_searched", None)
    assert (food.status, food.from_km) == ("failed", None)
    assert not supplies.consider and not food.consider


def test_a_day_with_none_found_is_its_whole_length():
    supplies, _ = day_service_gaps(_pass([], [1.0]), 0.0, 35.0)

    assert (supplies.from_km, supplies.to_km) == (0.0, 35.0) and supplies.consider


def test_without_the_pass_there_are_no_figures():
    assert day_service_gaps(None, 0.0, 40.0) is None
