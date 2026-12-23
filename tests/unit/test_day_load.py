"""A day's time budget and its verdict against the limits."""

from __future__ import annotations

from datetime import time

import pytest

from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H
from gpx_to_trip.day.load import check_finish, check_limits, evaluate_day
from gpx_to_trip.models.request import DailyLimits
from gpx_to_trip.stops.plan import derive_stop_plan
from gpx_to_trip.types.pacing import RestModel, SpeedModel, TripPacing
from gpx_to_trip.types.route import Leg
from gpx_to_trip.types.stops import StopAddition
from gpx_to_trip.utils.clock import finish_window_h


def _codes(violations) -> set[str]:
    return {violation.code for violation in violations}


def _flat_legs(count: int, km_each: float = 1.0, ascent_m: float = 0.0):
    """``count`` consecutive legs, each ``km_each`` long."""
    return [
        Leg(from_km=i * km_each, to_km=(i + 1) * km_each, ascent_m=ascent_m) for i in range(count)
    ]


def _flat_model() -> SpeedModel:
    return SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0)


def _pacing(
    speed: SpeedModel | None = None,
    rest: RestModel | None = None,
    buffer_h: float = DEFAULT_BUFFER_H,
) -> TripPacing:
    return TripPacing(speed=speed or SpeedModel(), rest=rest or RestModel(), buffer_h=buffer_h)


def _visit(minutes: float = 40.0, **overrides) -> StopAddition:
    fields = {
        "name": "Fortress",
        "minutes": minutes,
        "placed_by": "A researched visit the rider asked for; 40 min from the worker's result.",
        "at_km": 19.6,
        "source_ids": ["web-1"],
    }
    fields.update(overrides)
    return StopAddition(**fields)


def test_assumptions_are_reported_with_every_estimate():
    """An estimated riding time must never appear without its parameters."""
    schedule = evaluate_day(day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=300)
    # The day records no pacing of its own: the trip's is recorded once.
    assert "pacing" not in schedule.assumptions
    pacing = TripPacing().assumptions()
    assert pacing["model"] == "trip-pacing"
    assert pacing["speed"]["model"] == "flat-speed-with-ascent-penalty"
    assert "flat_speed_kmh" in pacing["speed"]
    assert "ascent_penalty_h_per_1000m" in pacing["speed"]
    assert pacing["buffer_h"] == DEFAULT_BUFFER_H
    assert pacing["rest"]["model"] == "hourly-rest-with-ascent-surcharge"
    assert "not calibrated" in pacing["speed"]["basis"].lower()


def test_day_budget_sums_riding_stops_and_buffer():
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=60.0,
        ascent_m=0,
        stop_minutes=90,
        pacing=_pacing(
            SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0), buffer_h=0.5
        ),
    )
    assert schedule.riding_time_h == pytest.approx(3.0)
    assert schedule.stop_time_h == pytest.approx(1.5)
    assert schedule.buffer_h == pytest.approx(0.5)
    assert schedule.total_time_h == pytest.approx(5.0)
    assert schedule.finish_time == "14:00"
    assert schedule.finish_date_offset_days == 0
    # Buffer-free, as a stop's arrival is (D-86).
    assert schedule.end_arrival == "13:30"
    assert schedule.end_arrival_date_offset_days == 0


def test_finish_time_rolls_over_past_midnight():
    schedule = evaluate_day(
        day=1,
        start_time=time(22, 0),
        distance_km=60.0,
        ascent_m=0,
        pacing=_pacing(
            SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0), buffer_h=0.0
        ),
    )
    assert schedule.finish_time == "01:00"
    assert schedule.finish_date_offset_days == 1


def test_an_undefined_ascent_is_considered_flat_and_warned_of():
    """D-09: the same day as a flat one, with the warning beside it."""
    undefined = evaluate_day(day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=None)
    flat = evaluate_day(day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=0.0)

    assert undefined.total_time_h == flat.total_time_h
    assert _codes(undefined.violations) == {"no_elevation"}
    assert flat.violations == []


def test_start_time_is_echoed_in_output():
    schedule = evaluate_day(day=2, start_time=time(10, 30), distance_km=10.0)
    assert schedule.start_time == "10:30"
    assert schedule.day == 2


def test_evaluate_day_rejects_negative_inputs():
    for kwargs in (
        {"distance_km": -1.0},
        {"distance_km": 10.0, "stop_minutes": -5},
    ):
        with pytest.raises(ValueError):
            evaluate_day(day=1, start_time=time(9, 0), **kwargs)
    with pytest.raises(ValueError):
        TripPacing(buffer_h=-1)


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


def test_an_undefined_ascent_meets_an_ascent_limit_as_flat_with_a_warning():
    """D-09: nothing but the warning can be said of it."""
    violations = check_limits(50.0, None, 5.0, DailyLimits(max_ascent_m=1000.0))
    assert _codes(violations) == {"no_elevation"}
    assert violations[0].severity == "warning"
    assert "considered flat" in violations[0].message


def test_ascent_limit_breach_is_an_error():
    violations = check_limits(50.0, 1500.0, 5.0, DailyLimits(max_ascent_m=1000.0))
    assert _codes(violations) == {"max_ascent_exceeded"}
    assert violations[0].severity == "error"


def test_duration_limit_breach_is_an_error():
    violations = check_limits(50.0, 0, 9.0, DailyLimits(max_day_duration_h=8.0))
    assert _codes(violations) == {"max_duration_exceeded"}
    assert violations[0].severity == "error"


def test_a_finish_time_bounds_the_whole_day_from_its_start():
    """D-74: "finish 15:00 at latest" from an 08:00 start is a 7-hour whole day."""
    limits = DailyLimits(preferred_finish_time=time(14, 0), max_finish_time=time(15, 0))

    assert finish_window_h(time(15, 0), time(8, 0)) == 7.0
    assert finish_window_h(None, time(8, 0)) is None
    assert check_finish(time(8, 0), 5.9, limits) == []
    (late,) = check_finish(time(8, 0), 6.5, limits)
    assert (late.code, late.severity) == ("preferred_finish_exceeded", "warning")
    codes = {(i.code, i.severity) for i in check_finish(time(8, 0), 7.25, limits)}
    assert codes == {("preferred_finish_exceeded", "warning"), ("max_finish_exceeded", "error")}
    assert check_finish(time(8, 0), 7.25, limits)[-1].detail["actual"] == "15:15"


def test_a_finish_seconds_past_the_limit_is_quoted_past_it():
    """Stages v4 read "The day ends at 16:40, after the hard finish of 16:40"."""
    limits = DailyLimits(max_finish_time=time(16, 40))
    seconds_over = 8 + 40 / 60 + 20 / 3600  # 08:00 to 16:40:20

    (late,) = check_finish(time(8, 0), seconds_over, limits)

    assert "ends at 16:41, 1 min after the hard finish of 16:40" in late.message
    assert (late.detail["actual"], late.detail["over_min"]) == ("16:41", 1)
    assert late.detail["window_h"] == pytest.approx(8 + 40 / 60, abs=1e-4)
    assert check_finish(time(8, 0), 8 + 40 / 60, limits) == []


def test_the_schedules_end_reads_past_a_finish_its_check_says_it_misses():
    """12-23 at 19 km/h: the check said «ending 17:01 against 17:00», the day's
    ``finish_time`` «17:00», so a planner reading the field saw no break (D-74)."""
    limits = DailyLimits(max_finish_time=time(16, 40))
    km = 20.0 * (8 + 40 / 60 + 20 / 3600)  # 08:00 to 16:40:20 at 20 km/h, no stops

    schedule = evaluate_day(
        day=1,
        start_time=time(8, 0),
        distance_km=km,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
        limits=limits,
    )

    (late,) = [v for v in schedule.violations if v.code == "max_finish_exceeded"]
    assert late.detail["actual"] == "16:41"
    assert (schedule.finish_time, schedule.day_end_time) == ("16:41", "16:41")


def test_time_off_the_bike_counts_against_the_finish_time():
    """Route 2: a 20-minute walk before the ride is inside a 15:00 train, not outside it."""
    walk = _visit(minutes=20.0, at_km=0.0)
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
        stop_additions=[walk],
        ride_from_km=0.0,
        ride_to_km=80.0,
        limits=DailyLimits(max_finish_time=time(10, 0)),
    )
    (issue,) = [v for v in schedule.violations if v.code == "max_finish_exceeded"]
    assert issue.detail["whole_day_h"] == pytest.approx(schedule.total_time_h, abs=1e-3)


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


def test_an_addition_adds_to_the_derived_budget_without_restating_it():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
        stop_additions=[_visit()],
    )
    assert schedule.stop_budget_minutes == pytest.approx(plan.total_minutes)
    assert schedule.stop_addition_minutes == pytest.approx(40.0)
    assert schedule.stop_time_h == pytest.approx((plan.total_minutes + 40.0) / 60.0)
    # The derivation A-12 produced survives the addition: this is the whole
    # point of the mode, and the figure a run on route 1 lost.
    budget = schedule.assumptions["stop_budget"]
    assert budget["total_minutes"] == pytest.approx(plan.total_minutes)
    assert budget["counted_time_h"] == pytest.approx(3.0)
    assert "stated by the caller" not in str(schedule.assumptions["stops"])


def test_an_addition_says_what_placed_it_in_the_day():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
        stop_additions=[_visit()],
    )
    reported = schedule.assumptions["stop_additions"]
    assert reported["budget_from"] == "derived"
    assert reported["budget_minutes"] == pytest.approx(plan.total_minutes)
    assert reported["added_minutes"] == pytest.approx(40.0)
    assert reported["total_minutes"] == pytest.approx(plan.total_minutes + 40.0)
    # The additions are listed once, in the schedule's own stop_additions (D-94).
    assert "additions" not in reported
    (addition,) = schedule.to_dict()["stop_additions"]
    assert addition["name"] == "Fortress"
    assert "researched visit" in addition["placed_by"]
    assert addition["source_ids"] == ["web-1"]


def test_additions_also_add_to_a_stated_budget():
    """A stated budget overrides the derivation, not the additions beside it."""
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_minutes=30.0,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
        stop_additions=[_visit()],
    )
    assert schedule.stop_time_h == pytest.approx(70.0 / 60.0)
    assert schedule.assumptions["stop_additions"]["budget_from"] == "stated"


def test_a_day_without_additions_reports_none():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
    )
    assert schedule.stop_additions == []
    assert schedule.stop_addition_minutes == 0.0
    assert schedule.stop_budget_minutes == pytest.approx(plan.total_minutes)
    assert "stop_additions" not in schedule.assumptions


def test_an_addition_counts_against_the_day_limit():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
        stop_additions=[_visit(minutes=90.0)],
        limits=DailyLimits(max_day_duration_h=6.0),
    )
    assert "max_duration_exceeded" in _codes(schedule.violations)


def test_an_addition_must_be_named_and_say_what_placed_it():
    with pytest.raises(ValueError, match="must be named"):
        _visit(name="  ")
    with pytest.raises(ValueError, match="what placed it"):
        _visit(placed_by="")
    with pytest.raises(ValueError, match="minutes"):
        _visit(minutes=-1.0)


def test_an_after_ride_activity_leaves_the_riding_day_without_vanishing():
    """A recorded case: a 40-minute visit at the end of the track."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
        stop_additions=[_visit(at_km=80.0)],
        ride_from_km=0.0,
        ride_to_km=80.0,
    )
    # Out of the breaks, into a figure of its own, and still in the day.
    assert schedule.stop_time_h == pytest.approx(plan.total_minutes / 60.0)
    assert schedule.off_ride_time_h == pytest.approx(40.0 / 60.0)
    assert schedule.riding_day_h == pytest.approx(4.0 + plan.total_minutes / 60.0)
    assert schedule.total_time_h == pytest.approx(schedule.riding_day_h + 40.0 / 60.0)
    # The riding day ends when the riding does; the rider is free later.
    # Four hours ridden and 75 minutes of stops: two 15-minute breaks and a
    # 45-minute meal.
    assert schedule.riding_start_time == "09:00"
    assert schedule.finish_time == "14:15"
    assert schedule.day_end_time == "14:55"
    assert schedule.stop_additions[0]["position"] == "after_ride"
    assert schedule.assumptions["off_ride"]["after_ride_minutes"] == pytest.approx(40.0)


def test_a_before_ride_activity_pushes_the_whole_ride_back():
    """The arrival time an opening hour is checked against must not be lost."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
        stop_additions=[_visit(at_km=0.0, minutes=30.0)],
        ride_from_km=0.0,
        ride_to_km=80.0,
    )
    assert schedule.riding_start_time == "09:30"
    assert schedule.finish_time == "14:45"
    assert schedule.day_end_time == "14:45"
    assert schedule.assumptions["off_ride"]["before_ride_minutes"] == pytest.approx(30.0)


def test_an_off_ride_activity_is_outside_the_day_limit():
    """max_day_duration_h bounds the day the rider rides, and says so."""
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_minutes=0.0,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
        stop_additions=[_visit(at_km=80.0, minutes=90.0)],
        ride_from_km=0.0,
        ride_to_km=80.0,
        limits=DailyLimits(max_day_duration_h=4.5),
    )
    assert "max_duration_exceeded" not in _codes(schedule.violations)
    assert "off_ride_time_passes_the_day_limit" in _codes(schedule.violations)
    assert schedule.riding_day_h == pytest.approx(4.0)
    assert schedule.total_time_h == pytest.approx(5.5)


def test_an_off_ride_activity_inside_the_limit_still_names_the_scope():
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_minutes=0.0,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
        stop_additions=[_visit(at_km=80.0, minutes=20.0)],
        ride_from_km=0.0,
        ride_to_km=80.0,
        limits=DailyLimits(max_day_duration_h=8.0),
    )
    assert "day_limit_excludes_off_ride_time" in _codes(schedule.violations)


def test_an_unplaceable_addition_stays_in_the_stop_budget_and_says_so():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
        stop_additions=[_visit(at_km=None)],
    )
    assert "stop_addition_position_unknown" in _codes(schedule.violations)
    assert schedule.off_ride_time_h == 0.0
    assert schedule.stop_time_h == pytest.approx((plan.total_minutes + 40.0) / 60.0)
    assert schedule.stop_additions[0]["position"] == "unknown"


def test_the_rest_rule_never_places_a_break_outside_the_ride():
    """A-12's excluded final hour and D-39 are one rule read at two scales."""
    for count in (30, 60, 80, 140, 200):
        plan = derive_stop_plan(_flat_legs(count), _pacing(_flat_model()))
        schedule = evaluate_day(
            day=1,
            start_time=time(9, 0),
            distance_km=float(count),
            ascent_m=0,
            stop_plan=plan,
            pacing=_pacing(_flat_model()),
            ride_from_km=0.0,
            ride_to_km=float(count),
        )
        assert "derived_stop_outside_the_ride" not in _codes(schedule.violations)
        assert schedule.off_ride_time_h == 0.0


def test_a_day_with_no_off_ride_time_reads_exactly_as_before():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
        ride_from_km=0.0,
        ride_to_km=80.0,
    )
    assert schedule.off_ride_time_h == 0.0
    assert schedule.riding_day_h == pytest.approx(schedule.total_time_h)
    assert schedule.day_end_time == schedule.finish_time
    assert schedule.riding_start_time == schedule.start_time
    assert "off_ride" not in schedule.assumptions


def test_an_unknown_ascent_leaves_a_stated_averages_time_as_it_is():
    """A-05a: the average holds the climbing, so only the other model drops a component."""
    stated = evaluate_day(
        day=1,
        start_time=time(8, 0),
        distance_km=60.0,
        ascent_m=None,
        stop_minutes=30.0,
        pacing=_pacing(SpeedModel(avg_speed_kmh=20.0)),
    )
    default = evaluate_day(
        day=1,
        start_time=time(8, 0),
        distance_km=60.0,
        ascent_m=None,
        stop_minutes=30.0,
    )

    assert stated.riding_time_h == pytest.approx(3.0)
    assert default.riding_time_h == pytest.approx(60.0 / 16.0)
