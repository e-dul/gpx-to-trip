"""§4: how many days, and where each day ends."""

from __future__ import annotations

from datetime import date, time

from gpx_to_trip.day_load import day_load
from gpx_to_trip.day_split import day_counts, minimum_days
from gpx_to_trip.legs import Leg
from gpx_to_trip.models import (
    DailyLimits,
    TripRequest,
)
from gpx_to_trip.pacing import SpeedModel, TripPacing
from gpx_to_trip.route_table import ViewBin
from gpx_to_trip.stop_plan import derive_stop_plan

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


def test_distance_and_ascent_minimums_are_ceilings_of_an_even_split():
    view = _view(170, ascent=10.0)  # 1700 m over 170 km
    minimum = minimum_days(view, DailyLimits(max_distance_km=80.0, max_ascent_m=600.0), PACING)
    assert minimum == {"max_distance_km": 3, "max_ascent_m": 3}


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
