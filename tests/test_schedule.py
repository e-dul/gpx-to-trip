"""Tests for the speed model and daily schedule calculations."""

from __future__ import annotations

from datetime import time

import pytest

from gpx_to_trip.models import DailyLimits
from gpx_to_trip.schedule import SpeedModel, check_limits, evaluate_day


def _codes(violations) -> set[str]:
    return {violation.code for violation in violations}


def test_riding_time_on_flat_terrain():
    model = SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0)
    assert model.riding_time_h(60.0, 0) == pytest.approx(3.0)


def test_ascent_penalty_adds_time():
    model = SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=1.0)
    assert model.riding_time_h(60.0, 500) == pytest.approx(3.5)


def test_unknown_ascent_adds_no_penalty():
    model = SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=1.0)
    assert model.riding_time_h(60.0, None) == pytest.approx(3.0)


def test_zero_distance_takes_no_riding_time():
    assert SpeedModel().riding_time_h(0.0, 0) == 0.0


def test_speed_model_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="flat_speed_kmh"):
        SpeedModel(flat_speed_kmh=0.0)
    with pytest.raises(ValueError, match="ascent_penalty"):
        SpeedModel(ascent_penalty_h_per_1000m=-1.0)


def test_riding_time_rejects_negative_distance():
    with pytest.raises(ValueError, match="distance_km"):
        SpeedModel().riding_time_h(-1.0, 0)


def test_assumptions_are_reported_with_every_estimate():
    """An estimated riding time must never appear without its parameters."""
    schedule = evaluate_day(day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=300)
    assumptions = schedule.assumptions
    assert assumptions["model"] == "flat-speed-with-ascent-penalty"
    assert "flat_speed_kmh" in assumptions
    assert "ascent_penalty_h_per_1000m" in assumptions
    assert "buffer_h" in assumptions
    assert "not calibrated" in assumptions["basis"].lower()


def test_day_budget_sums_riding_stops_and_buffer():
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=60.0,
        ascent_m=0,
        stop_minutes=90,
        buffer_h=0.5,
        speed_model=SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0),
    )
    assert schedule.riding_time_h == pytest.approx(3.0)
    assert schedule.stop_time_h == pytest.approx(1.5)
    assert schedule.buffer_h == pytest.approx(0.5)
    assert schedule.total_time_h == pytest.approx(5.0)
    assert schedule.finish_time == "14:00"
    assert schedule.finish_date_offset_days == 0


def test_finish_time_rolls_over_past_midnight():
    schedule = evaluate_day(
        day=1,
        start_time=time(22, 0),
        distance_km=60.0,
        ascent_m=0,
        buffer_h=0.0,
        speed_model=SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0),
    )
    assert schedule.finish_time == "01:00"
    assert schedule.finish_date_offset_days == 1


def test_unknown_ascent_is_recorded_not_assumed_zero():
    schedule = evaluate_day(day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=None)
    assert schedule.ascent_known is False
    assert "optimistic" in schedule.assumptions["ascent"]


def test_start_time_is_echoed_in_output():
    schedule = evaluate_day(day=2, start_time=time(10, 30), distance_km=10.0)
    assert schedule.start_time == "10:30"
    assert schedule.day == 2


def test_evaluate_day_rejects_negative_inputs():
    for kwargs in (
        {"distance_km": -1.0},
        {"distance_km": 10.0, "stop_minutes": -5},
        {"distance_km": 10.0, "buffer_h": -1},
    ):
        with pytest.raises(ValueError):
            evaluate_day(day=1, start_time=time(9, 0), **kwargs)


def test_schedule_is_json_serialisable():
    import json

    schedule = evaluate_day(day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=200)
    json.dumps(schedule.to_dict())


def test_preference_breach_is_a_warning_not_an_error():
    """A preferred distance and a hard maximum must not be treated alike."""
    limits = DailyLimits(preferred_distance_km=70.0, max_distance_km=90.0)
    violations = check_limits(80.0, 0, 5.0, limits)
    assert _codes(violations) == {"preferred_distance_exceeded"}
    assert violations[0].severity == "warning"


def test_hard_limit_breach_is_an_error():
    limits = DailyLimits(preferred_distance_km=70.0, max_distance_km=90.0)
    violations = check_limits(95.0, 0, 5.0, limits)
    assert "max_distance_exceeded" in _codes(violations)
    errors = [v for v in violations if v.severity == "error"]
    assert len(errors) == 1
    assert errors[0].detail == {"limit": 90.0, "actual": 95.0}


def test_within_limits_reports_no_violations():
    limits = DailyLimits(preferred_distance_km=70.0, max_distance_km=90.0)
    assert check_limits(65.0, 0, 5.0, limits) == []


def test_unknown_ascent_against_a_hard_ascent_limit_is_unverifiable():
    """A limit that cannot be checked must be surfaced, not silently passed."""
    violations = check_limits(50.0, None, 5.0, DailyLimits(max_ascent_m=1000.0))
    assert _codes(violations) == {"max_ascent_unverifiable"}
    assert violations[0].severity == "warning"


def test_ascent_limit_breach_is_an_error():
    violations = check_limits(50.0, 1500.0, 5.0, DailyLimits(max_ascent_m=1000.0))
    assert _codes(violations) == {"max_ascent_exceeded"}
    assert violations[0].severity == "error"


def test_duration_limit_breach_is_an_error():
    violations = check_limits(50.0, 0, 9.0, DailyLimits(max_day_duration_h=8.0))
    assert _codes(violations) == {"max_duration_exceeded"}
    assert violations[0].severity == "error"


def test_no_limits_means_no_violations():
    assert check_limits(500.0, 9000.0, 24.0, DailyLimits()) == []


def test_violations_appear_in_the_day_schedule():
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=100.0,
        ascent_m=0,
        limits=DailyLimits(max_distance_km=90.0),
    )
    assert "max_distance_exceeded" in _codes(schedule.violations)
