"""Tests for §4's stage variants: day counts, overnight areas and the splits (slice 7e task 8)."""

from __future__ import annotations

from datetime import date, time

import pytest

from gpx_to_trip.models import DailyLimits, TripRequest
from gpx_to_trip.pacing import SpeedModel, TripPacing
from gpx_to_trip.route_table import ViewBin
from gpx_to_trip.schedule import Leg, day_load, derive_stop_plan
from gpx_to_trip.stages import (
    STRATEGIES,
    day_counts,
    minimum_days,
    overnight_areas,
    propose_variants,
)

PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))


def _view(length_km: int, overnight: dict[int, int] | None = None, ascent=10.0) -> list[ViewBin]:
    """One bin per kilometre; ``overnight`` maps a bin's start km to its candidates."""
    overnight = overnight or {}
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=ascent(km) if callable(ascent) else ascent,
            counts={"overnight": overnight.get(km, 0)},
            riding_min=3.0,
            overnight_offset_m=200.0 if overnight.get(km) else None,
        )
        for km in range(length_km)
    ]


def _request(**limits) -> TripRequest:
    days = limits.pop("days", None)
    return TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        start_date=date(2026, 6, 12),
        days=days,
        limits=DailyLimits(**limits),
    )


# --- overnight areas -------------------------------------------------------------


def test_an_area_is_a_run_of_adjacent_bins_with_overnight_candidates():
    areas = overnight_areas(_view(10, {2: 1, 3: 4, 7: 2}))

    assert [(a.from_km, a.to_km, a.candidates, a.isolated) for a in areas] == [
        (2.0, 4.0, 5, False),
        (7.0, 8.0, 2, True),
    ]
    assert areas[0].nearest_offset_m == 200.0


# --- how many days -----------------------------------------------------------------


def test_distance_and_ascent_minimums_are_ceilings_of_an_even_split():
    view = _view(170, ascent=10.0)  # 1700 m over 170 km
    minimum = minimum_days(view, DailyLimits(max_distance_km=80.0, max_ascent_m=600.0), PACING)
    assert minimum == {"max_distance_km": 3, "max_ascent_m": 3}


def test_an_ascent_minimum_over_unmeasured_climbing_is_unknown_not_partial():
    view = _view(100, ascent=lambda km: None if km == 50 else 10.0)
    minimum = minimum_days(view, DailyLimits(max_ascent_m=300.0), PACING)
    assert minimum == {"max_ascent_m": None}


def test_the_duration_minimum_is_the_first_even_day_that_fits():
    """An estimate: riding, A-12's budget and the buffer, as check_limits counts."""
    view = _view(160, ascent=0.0)
    days = minimum_days(view, DailyLimits(max_day_duration_h=6.0), PACING)["max_day_duration_h"]

    def riding_day(n: int) -> float:
        span = 160.0 / n
        plan = derive_stop_plan([Leg(0.0, span, 0.0)], PACING)
        return day_load(span, 0.0, pacing=PACING, stop_plan=plan).riding_day_h

    assert riding_day(days) <= 6.0 < riding_day(days - 1)


def test_day_counts_run_from_the_minimum_to_the_natural_count_plus_one():
    # 170 km at a preferred 60: ceil gives 3, so 3 and 4 after a minimum of 3.
    assert day_counts(170.0, _request(preferred_distance_km=60.0), {"max_distance_km": 3}) == [
        3,
        4,
    ]
    # No preferred distance: the minimum and one more.
    assert day_counts(170.0, _request(max_distance_km=80.0), {"max_distance_km": 3}) == [3, 4]
    # Capped.
    assert len(day_counts(500.0, _request(preferred_distance_km=20.0), {})) == 4


def test_a_fixed_day_count_is_the_base_and_the_minimum_is_added_where_it_falls_short():
    assert day_counts(170.0, _request(days=3), {"max_distance_km": 3}) == [3]
    assert day_counts(170.0, _request(days=2, max_distance_km=80.0), {"max_distance_km": 3}) == [
        2,
        3,
    ]


def test_a_request_that_bounds_nothing_tries_a_few_counts():
    assert day_counts(170.0, _request(), {}) == [1, 2, 3]


# --- where a day ends ----------------------------------------------------------------


def test_closeness_to_the_preferred_distance_beats_a_denser_area():
    """Preferred 60, max 80: an area at 58-62 beats a denser one at 40."""
    view = _view(120, {40: 20, 58: 1, 59: 1, 60: 1, 61: 1})
    variants = propose_variants(view, _request(preferred_distance_km=60.0), PACING, [2])

    preferred = next(v for v in variants if "preferred" in v.strategies)
    assert preferred.days[0].end_km == pytest.approx(60.0)
    assert preferred.days[0].overnight.at_km == pytest.approx(60.0)


def test_areas_within_one_bin_of_each_other_tie_and_the_larger_count_wins():
    view = _view(120, {58: 1, 61: 9})  # bins ending at 59 and 62, target 60
    variants = propose_variants(view, _request(preferred_distance_km=60.0), PACING, [2])

    preferred = next(v for v in variants if "preferred" in v.strategies)
    assert preferred.days[0].end_km == pytest.approx(62.0)


def test_identical_splits_are_one_variant_carrying_every_strategy():
    view = _view(100, {49: 3})  # a single area: every strategy ends day 1 there
    variants = propose_variants(view, _request(preferred_distance_km=50.0), PACING, [2])

    assert len(variants) == 1
    assert variants[0].strategies == list(STRATEGIES)


def test_long_first_and_short_first_mirror_each_other():
    """120 km at max 80 with areas ending at 40 and 80: 80+40 one way, 40+80 the other."""
    view = _view(120, {39: 2, 79: 2})
    variants = propose_variants(view, _request(max_distance_km=80.0), PACING, [2])

    by_tag = {tag: v for v in variants for tag in v.strategies}
    assert [d.distance_km for d in by_tag["long-first"].days] == [80.0, 40.0]
    assert [d.distance_km for d in by_tag["short-first"].days] == [40.0, 80.0]


def test_a_split_that_breaks_a_limit_is_still_proposed():
    """No area fits an 80 km day: the variant stands, and its days say how far over."""
    view = _view(170, {90: 4})
    variants = propose_variants(view, _request(max_distance_km=80.0), PACING, [2])

    assert variants
    assert all(v.days[0].distance_km == pytest.approx(91.0) for v in variants)


def test_a_day_count_with_too_few_areas_has_no_variant():
    assert propose_variants(_view(150), _request(preferred_distance_km=50.0), PACING, [3]) == []


def test_a_single_day_route_has_one_split_no_overnight_and_every_strategy():
    variants = propose_variants(_view(60, {30: 5}), _request(), PACING, [1])

    (variant,) = variants
    assert variant.variant_id == "1d-preferred"
    assert variant.strategies == list(STRATEGIES)
    assert variant.days[0].overnight is None
    assert variant.day_characteristics[0].overnight is None


# --- what each day carries --------------------------------------------------------------


def test_a_day_carries_its_dates_times_and_figures():
    climbing = {k: 100.0 if 70 <= k < 75 else 0.0 for k in range(150)}
    view = _view(150, {79: 2, 55: 1}, ascent=lambda km: climbing[km])
    variants = propose_variants(view, _request(preferred_distance_km=60.0), PACING, [2])

    long_day = next(v for v in variants if v.days[0].end_km == pytest.approx(80.0))
    first = long_day.days[0]
    assert (first.date, first.start_time) == (date(2026, 6, 12), time(9, 0))
    assert long_day.days[1].date == date(2026, 6, 13)
    figures = long_day.day_characteristics[0]
    assert figures.preferred_delta_km == pytest.approx(20.0)
    assert figures.ascent_vs_mean_m == pytest.approx(500.0 - 250.0)
    assert (figures.steepest_from_km, figures.steepest_to_km) == (70.0, 71.0)
    assert figures.overnight.candidates == 2
    # A long day says what a shorter one would have ended in.
    assert figures.previous_area_to_km == 56.0
    assert long_day.day_characteristics[1].overnight is None


def test_a_day_over_unmeasured_climbing_has_no_ascent_figures():
    view = _view(100, {49: 2}, ascent=lambda km: None if km == 20 else 5.0)
    (variant,) = propose_variants(view, _request(), PACING, [2])

    assert variant.days[0].ascent_m is None
    assert variant.day_characteristics[0].ascent_vs_mean_m is None
    assert variant.days[1].ascent_m == pytest.approx(250.0)
