"""Tests for the checks on a plan's days as a chain."""

from __future__ import annotations

from helpers.validate_helpers import (
    _check,
    _checks,
    _day,
    _plan,
)

from gpx_to_trip.validate import validate_plan


def test_empty_plan_fails():
    report = validate_plan(_plan([]))
    assert report.failed
    assert _checks(report)["has_days"] == "fail"


def test_duplicate_day_numbers_fail():
    report = validate_plan(_plan([_day(1), _day(1)]))
    assert _checks(report)["has_days"] == "fail"


def test_chained_days_pass_as_one_journey():
    plan = _plan([_day(1), _day(2, start_km=60.0, end_km=120.0)])
    check = _check(validate_plan(plan), "trip_is_continuous")
    assert check.status == "pass"
    assert check.detail["covered_km"] == 120.0


def test_a_gap_between_days_fails():
    """R-01: a stretch of the supplied track in no day at all means route is lost."""
    plan = _plan([_day(1), _day(2, start_km=75.0, end_km=135.0)])
    report = validate_plan(plan)
    check = _check(report, "trip_is_continuous")
    assert report.failed
    assert check.status == "fail"
    assert check.detail["breaks"][0]["reason"] == "gap"
    assert check.detail["breaks"][0]["size_km"] == 15.0


def test_overlapping_days_fail():
    plan = _plan([_day(1), _day(2, start_km=50.0, end_km=110.0)])
    check = _check(validate_plan(plan), "trip_is_continuous")
    assert check.status == "fail"
    assert check.detail["breaks"][0]["reason"] == "overlap"


def test_snapped_boundaries_are_not_treated_as_a_gap():
    """Day boundaries snap to recorded track points (D-07), so they never line up exactly."""
    plan = _plan([_day(1), _day(2, start_km=60.2, end_km=120.2)])
    assert _check(validate_plan(plan), "trip_is_continuous").status == "pass"


def test_a_missing_day_number_fails():
    plan = _plan([_day(1), _day(3, start_km=60.0, end_km=120.0)])
    assert _check(validate_plan(plan), "trip_is_continuous").status == "fail"


def test_days_given_out_of_order_still_chain():
    """The check reads the day numbers, not the order they happen to be stored in."""
    plan = _plan([_day(2, start_km=60.0, end_km=120.0), _day(1)])
    assert _check(validate_plan(plan), "trip_is_continuous").status == "pass"


def test_a_trip_not_starting_at_the_route_start_warns():
    plan = _plan([_day(1, start_km=20.0, end_km=80.0)])
    check = _check(validate_plan(plan), "trip_is_continuous")
    assert check.status == "warn"
    assert check.detail["first_day_starts_at_km"] == 20.0


def test_per_day_checks_alone_do_not_catch_a_broken_trip():
    """Every day is internally sound here; only the whole-trip check sees the problem."""
    plan = _plan([_day(1), _day(2, start_km=100.0, end_km=160.0)])
    checks = _checks(validate_plan(plan))
    assert checks["distances_consistent"] == "pass"
    assert checks["hard_limits_respected"] == "pass"
    assert checks["trip_is_continuous"] == "fail"


def test_missing_start_time_fails():
    """Procedure requires every riding day to have an explicit start time."""
    report = validate_plan(_plan([_day(start_time=None)]))
    assert report.failed
    assert _checks(report)["explicit_start_times"] == "fail"


def test_missing_start_time_names_the_day():
    report = validate_plan(_plan([_day(1), _day(2, start_time=None)]))
    check = next(c for c in report.checks if c.code == "explicit_start_times")
    assert check.detail["days"] == [2]


def test_inconsistent_distance_fails():
    report = validate_plan(_plan([_day(start_km=0, end_km=60, distance_km=95)]))
    assert _checks(report)["distances_consistent"] == "fail"


def test_reversed_day_span_fails():
    report = validate_plan(_plan([_day(start_km=60, end_km=0, distance_km=60)]))
    assert _checks(report)["distances_consistent"] == "fail"
