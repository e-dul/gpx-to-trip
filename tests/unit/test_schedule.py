"""Tests for the speed model and daily schedule calculations."""

from __future__ import annotations

from dataclasses import replace
from datetime import time

import pytest

from gpx_to_trip.models import DailyLimits, StopRhythm
from gpx_to_trip.pacing import (
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    RestModel,
    SpeedModel,
    TripPacing,
)
from gpx_to_trip.result import Issue
from gpx_to_trip.schedule import (
    Leg,
    StopAddition,
    check_finish,
    check_limits,
    derive_stop_plan,
    evaluate_day,
    finish_window_h,
    ride_position,
)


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


# --- derived rest and meal stops ---------------------------------------------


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


def test_the_budget_is_ten_minutes_per_counted_hour():
    """Four hours ridden, the last excluded, leaves three hours of breaks owed."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert plan.activity_h == pytest.approx(4.0)
    assert plan.counted_h == pytest.approx(3.0)
    assert plan.break_budget_minutes == pytest.approx(30.0)


def test_a_meal_sits_beside_the_budget_not_inside_it():
    """The budget is the breaks'; the meal takes its own thirty (D-14)."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert plan.rest_minutes == pytest.approx(30.0)
    assert plan.meal_minutes == pytest.approx(30.0)
    assert plan.total_minutes == pytest.approx(60.0)
    assert sum(stop["duration_min"] for stop in plan.stops) == pytest.approx(60.0)


def test_three_counted_hours_are_two_breaks_around_the_meal():
    """The budget splits over the rest marks the meal leaves, not over the meal."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert [stop["kind"] for stop in plan.stops] == ["rest", "meal", "rest"]
    assert [stop["duration_min"] for stop in plan.stops] == [15.0, 30.0, 15.0]


def test_a_stated_five_minutes_an_hour_are_breaks_not_the_meals_budget():
    """Run 20261114T144756Z: 5 min an hour became 2 x 3-minute breaks.

    3.31 counted hours at 5 an hour and about 19 minutes of climbing made 36,
    and the meal took 30 of them first. Now the 36 are the breaks' alone.
    """
    legs = [Leg(from_km=float(i), to_km=float(i + 1), ascent_m=0.0) for i in range(86)]
    legs[0] = Leg(from_km=0.0, to_km=1.0, ascent_m=760.0)
    rider = RestModel(rest_minutes_per_hour=5.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model(), rest=rider))
    assert plan.counted_h == pytest.approx(3.3)
    assert plan.break_budget_minutes == pytest.approx(5.0 * 3.3 + 5.0 * 760.0 / 200.0)
    meals = [stop for stop in plan.stops if stop["kind"] == "meal"]
    rests = [stop for stop in plan.stops if stop["kind"] == "rest"]
    assert [stop["duration_min"] for stop in meals] == [30.0]
    assert [stop["duration_min"] for stop in rests] == [18.0, 18.0]


def test_a_climbing_figure_of_zero_removes_the_surcharge():
    legs = _flat_legs(80, ascent_m=0.0)
    legs[0] = Leg(from_km=0.0, to_km=1.0, ascent_m=400.0)
    rider = RestModel(rest_minutes_per_ascent_step=0.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model(), rest=rider))
    assert plan.counted_ascent_m == pytest.approx(400.0)
    assert plan.break_budget_minutes == pytest.approx(30.0)


def test_a_mark_the_budget_cannot_pay_for_is_not_a_stop():
    """A break of no length is not a break, so it is left out."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert all(stop["duration_min"] > 0 for stop in plan.stops)


def test_the_final_hour_carries_no_stop():
    """A day of an hour or less is ridden straight through."""
    plan = derive_stop_plan(_flat_legs(20), _pacing(_flat_model()))
    assert plan.counted_h == pytest.approx(0.0)
    assert plan.total_minutes == pytest.approx(0.0)
    assert plan.stops == []


def test_climbing_adds_five_minutes_per_two_hundred_metres():
    legs = _flat_legs(80, ascent_m=0.0)
    legs[0] = Leg(from_km=0.0, to_km=1.0, ascent_m=400.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    # Three counted hours at ten minutes, plus 400 m at five per 200 m.
    assert plan.counted_ascent_m == pytest.approx(400.0)
    assert plan.break_budget_minutes == pytest.approx(30.0 + 10.0)
    # The breaks take the whole budget; the meal its own thirty beside it.
    assert plan.meal_minutes == pytest.approx(30.0)
    assert plan.rest_minutes == pytest.approx(40.0)


def test_climbing_inside_the_final_hour_is_excluded():
    """The tail exclusion is applied along the day, not to its totals."""
    early = _flat_legs(80, ascent_m=0.0)
    early[0] = Leg(from_km=0.0, to_km=1.0, ascent_m=400.0)
    late = _flat_legs(80, ascent_m=0.0)
    late[-1] = Leg(from_km=79.0, to_km=80.0, ascent_m=400.0)

    climbs_early = derive_stop_plan(early, _pacing(_flat_model()))
    climbs_late = derive_stop_plan(late, _pacing(_flat_model()))

    assert climbs_early.counted_ascent_m == pytest.approx(400.0)
    assert climbs_late.counted_ascent_m == pytest.approx(0.0)
    assert climbs_late.rest_minutes < climbs_early.rest_minutes


def test_a_meal_stop_falls_at_every_second_hour():
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model()))
    assert plan.counted_h == pytest.approx(5.0)
    meals = [stop for stop in plan.stops if stop["kind"] == "meal"]
    assert [stop["after_h"] for stop in meals] == [2.0, 4.0]


def test_every_meal_takes_its_own_minutes():
    """Five flat hours owe fifty minutes of breaks, and two full meals beside them."""
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model()))
    assert plan.break_budget_minutes == pytest.approx(50.0)
    assert plan.meal_minutes == pytest.approx(60.0)
    meals = [stop for stop in plan.stops if stop["kind"] == "meal"]
    assert [stop["duration_min"] for stop in meals] == [30.0, 30.0]


def test_a_meal_replaces_the_rest_stop_at_the_same_mark():
    """Two stops never land on the same mark; the meal is the longer one."""
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    rests = [stop["after_h"] for stop in plan.stops if stop["kind"] == "rest"]
    meals = [stop["after_h"] for stop in plan.stops if stop["kind"] == "meal"]
    assert rests == [1.0, 3.0, 5.0]
    assert meals == [2.0, 4.0]
    marks = [stop["after_h"] for stop in plan.stops]
    assert len(marks) == len(set(marks))
    assert marks == sorted(marks)


def test_a_hilly_days_breaks_grow_and_its_meal_does_not():
    """2,000 m counted: 100 minutes of breaks over three marks, the meal still 30."""
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    by_kind = {stop["kind"]: stop["duration_min"] for stop in plan.stops}
    assert by_kind["meal"] == 30.0
    assert by_kind["rest"] == 33.0


def test_the_rest_budget_is_spread_across_the_rest_stops():
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    rests = [stop for stop in plan.stops if stop["kind"] == "rest"]
    assert sum(stop["duration_min"] for stop in rests) == pytest.approx(plan.rest_minutes)
    assert sum(stop["duration_min"] for stop in plan.stops) == pytest.approx(plan.total_minutes)


def test_a_short_counted_stretch_still_gets_one_break():
    """Ninety minutes of riding owes a break even though no hour mark fits."""
    plan = derive_stop_plan(_flat_legs(30), _pacing(_flat_model()))
    assert plan.counted_h == pytest.approx(0.5)
    assert [stop["kind"] for stop in plan.stops] == ["rest"]
    assert plan.stops[0]["duration_min"] == pytest.approx(plan.total_minutes)


def test_stops_are_placed_along_the_track():
    legs = _flat_legs(80, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    # One hour at 20 km/h is 20 km in, measured from the track positions.
    first = plan.stops[0]
    assert first["after_h"] == pytest.approx(1.0)
    assert first["at_km"] == pytest.approx(20.0)
    assert all(stop["derived"] is True for stop in plan.stops)


def test_legs_keep_their_absolute_positions():
    """A stop is placed against the track, not against the day."""
    legs = [Leg(from_km=100.0 + i, to_km=101.0 + i, ascent_m=20.0) for i in range(80)]
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    assert plan.stops[0]["after_h"] == pytest.approx(1.0)
    assert plan.stops[0]["at_km"] == pytest.approx(120.0)


def test_a_stop_duration_is_rounded_and_says_what_it_is():
    """13.785585942258145 minutes is a remainder, and it read as advice."""
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))

    rests = [stop for stop in plan.stops if stop["kind"] == "rest"]
    assert all(stop["duration_min"] == round(stop["duration_min"]) for stop in plan.stops)
    assert "a share of a budget, not a recommended length" in rests[0]["notes"]
    assert f"{rests[0]['duration_min']:.0f} minutes" in rests[0]["notes"]


def test_the_days_stop_time_is_what_its_stops_take():
    """Two figures differing by seconds would put a day at odds with itself."""
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))

    assert plan.total_minutes == pytest.approx(sum(s["duration_min"] for s in plan.stops))
    assert plan.rest_minutes == pytest.approx(
        sum(s["duration_min"] for s in plan.stops if s["kind"] == "rest")
    )
    # And the rule's own figure is kept, so the derivation stays checkable.
    assert plan.derived_total_minutes == pytest.approx(100.0 + 60.0)
    assert plan.rounding_min == pytest.approx(plan.total_minutes - 160.0)


def test_a_meal_at_the_ceiling_says_so_rather_than_claiming_a_share():
    plan = derive_stop_plan(_flat_legs(120, ascent_m=20.0), _pacing(_flat_model()))

    meal = next(stop for stop in plan.stops if stop["kind"] == "meal")
    assert meal["duration_min"] == pytest.approx(30.0)
    assert "beside the breaks' budget rather than out of it" in meal["notes"]


def test_a_break_that_rounds_away_is_reported_rather_than_vanishing():
    """Dropping it silently would lose a break the budget did owe."""
    thin = RestModel(rest_minutes_per_hour=0.2)
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model(), rest=thin))

    assert [stop["kind"] for stop in plan.stops] == ["meal", "meal"]
    assert "rest_stops_rounded_away" in _codes(plan.findings)
    finding = next(f for f in plan.findings if f.code == "rest_stops_rounded_away")
    assert finding.severity == "warning"
    assert 0 < finding.detail["minutes_each"] < 0.5


def test_a_meal_that_rounds_away_is_reported_rather_than_vanishing():
    """The meal's own minutes, under half of one, would leave a meal of none unsaid."""
    thin = RestModel(meal_minutes=0.4)
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model(), rest=thin))

    assert "meal_stops_rounded_away" in _codes(plan.findings)
    finding = next(f for f in plan.findings if f.code == "meal_stops_rounded_away")
    assert finding.detail["marks"] >= 1
    assert finding.detail["minutes_each"] == pytest.approx(0.4)


def test_a_derived_position_is_stated_to_the_metre():
    """A kilometre to the micrometre asserts a precision GPS does not have."""
    plan = derive_stop_plan(_flat_legs(80, ascent_m=20.0), _pacing(_flat_model()))

    for stop in plan.stops:
        assert stop["at_km"] == round(stop["at_km"], 3)


def test_every_derived_stop_says_what_placed_it():
    """A riding-time mark is the whole criterion, and the stop has to say so."""
    legs = _flat_legs(80, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))

    first = plan.stops[0]
    criterion = first["criterion"]
    assert criterion["rule"] == "riding-time mark"
    assert criterion["mark_h"] == pytest.approx(1.0)
    assert criterion["placement_reads_terrain"] is False
    assert first["notes"].startswith("Placed at the 1.0 h riding mark, which falls at km 20.00.")
    assert "the rule did not read" in first["notes"]


def test_the_terrain_a_stop_follows_is_stated_at_leg_resolution():
    """The stretch runs from the previous stop, over whole legs.

    Whole legs because prorating one would assume its climbing is spread
    evenly, which the leg does not say -- so the bounds reported are the legs'
    own and the figure matches them exactly.
    """
    legs = [Leg(from_km=float(i), to_km=float(i + 1), ascent_m=10.0 * (i + 1)) for i in range(40)]
    plan = derive_stop_plan(legs, _pacing(_flat_model()))

    terrain = plan.stops[0]["criterion"]["terrain"]
    assert (terrain["from_km"], terrain["to_km"]) == (0.0, terrain["to_km"])
    assert terrain["ascent_m"] == pytest.approx(
        sum(10.0 * (i + 1) for i in range(int(terrain["to_km"])))
    )
    assert terrain["steepest_leg"]["ascent_m"] == pytest.approx(10.0 * terrain["to_km"])
    assert f"steepest kilometre km {terrain['to_km'] - 1:.0f}" in plan.stops[0]["notes"]


def test_a_day_given_as_bare_figures_says_its_terrain_is_unresolved():
    """One leg and no distribution: the stop cannot say what it follows."""
    plan = derive_stop_plan([Leg(from_km=0.0, to_km=80.0, ascent_m=800.0)], _pacing(_flat_model()))

    first = plan.stops[0]
    assert first["criterion"]["terrain"] is None
    assert "not resolved at this day's resolution" in first["notes"]


def test_rest_model_reports_its_parameters():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assumptions = plan.assumptions
    assert assumptions["rest_minutes_per_hour"] == 10.0
    assert assumptions["rest_minutes_per_ascent_step"] == 5.0
    assert assumptions["meal_interval_h"] == 2.0
    assert "not calibrated" in assumptions["basis"].lower()


def test_rest_model_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="meal_interval_h"):
        RestModel(meal_interval_h=0.0)
    with pytest.raises(ValueError, match="ascent_step_m"):
        RestModel(ascent_step_m=0.0)
    with pytest.raises(ValueError, match="rest_minutes_per_hour"):
        RestModel(rest_minutes_per_hour=-1.0)


def test_leg_rejects_a_backwards_span():
    with pytest.raises(ValueError, match="cannot end before"):
        Leg(from_km=10.0, to_km=5.0, ascent_m=0.0)


def test_a_stop_plan_replaces_stated_stop_minutes_rather_than_adding():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_minutes=600.0,
        stop_plan=plan,
        pacing=_pacing(_flat_model(), buffer_h=0.0),
    )
    assert schedule.stop_time_h == pytest.approx(plan.total_minutes / 60.0)
    assert schedule.stops == plan.stops


def test_a_derived_stop_plan_reports_its_basis_in_the_schedule():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0,
        stop_plan=plan,
        pacing=_pacing(_flat_model()),
    )
    budget = schedule.assumptions["stop_budget"]
    assert budget["counted_time_h"] == pytest.approx(3.0)
    assert budget["excluded_tail_h"] == pytest.approx(1.0)
    assert schedule.assumptions["stops"]["model"] == "hourly-rest-with-ascent-surcharge"


def test_stated_stop_time_says_it_was_not_derived():
    schedule = evaluate_day(
        day=1, start_time=time(9, 0), distance_km=50.0, ascent_m=0, stop_minutes=45.0
    )
    assert "stated by the caller" in schedule.assumptions["stops"]
    assert schedule.stops == []


def test_stop_plan_findings_reach_the_schedule():
    plan = derive_stop_plan(_flat_legs(80, ascent_m=0.0), _pacing(_flat_model()))
    finding = Issue(code="a_finding", severity="warning", message="Found by the rule.")
    schedule = evaluate_day(
        day=1,
        start_time=time(9, 0),
        distance_km=80.0,
        ascent_m=0.0,
        stop_plan=replace(plan, findings=[finding]),
        pacing=_pacing(_flat_model()),
    )
    assert finding in schedule.violations


def test_a_small_budget_keeps_every_meal_whole():
    """No meal is given up or shortened for the breaks' budget (D-85)."""
    tight = RestModel(rest_minutes_per_hour=7.0)
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model(), rest=tight))

    assert plan.counted_h == pytest.approx(5.0)
    meals = [stop for stop in plan.stops if stop["kind"] == "meal"]
    assert [stop["after_h"] for stop in meals] == [2.0, 4.0]
    assert [stop["duration_min"] for stop in meals] == [30.0, 30.0]
    # 35 minutes over three breaks is 11.67 each, 12 once rounded (D-34).
    assert plan.derived_total_minutes == pytest.approx(35.0 + 60.0)
    assert plan.total_minutes == pytest.approx(36.0 + 60.0)
    assert plan.rounding_min == pytest.approx(1.0)


def test_every_derived_meal_takes_the_meals_length():
    """Across day lengths, the rule's meal is never shortened for the breaks."""
    model = RestModel()
    for kilometres in range(40, 200, 10):
        plan = derive_stop_plan(_flat_legs(kilometres), _pacing(_flat_model()))
        for stop in plan.stops:
            if stop["kind"] == "meal":
                assert stop["duration_min"] == model.meal_minutes


def test_a_stated_meal_length_stands_with_no_floor_of_its_own():
    """A meal length under A-12's 30 is the meal: placed and not reported (A-12)."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model(), RestModel(meal_minutes=15.0)))

    (meal,) = [stop for stop in plan.stops if stop["kind"] == "meal"]
    assert meal["duration_min"] == 15.0
    assert meal["minutes_origin"] == "effort"  # a RestModel set here, not the rider's request
    assert "stop_time_below_effort_floor" not in _codes(plan.findings)


def test_the_meal_length_is_reported_with_the_parameters():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert plan.assumptions["meal_minutes"] == 30.0
    assert "min_meal_minutes" not in plan.assumptions


# --- a named addition beside the derived budget (D-38) -----------------------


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


# --- a stop with no riding after it (D-39) -----------------------------------


def test_the_boundary_is_whether_riding_follows_not_a_distance():
    assert ride_position(32.0, 0.0, 64.7) == "in_ride"
    assert ride_position(64.651, 0.0, 64.7) == "after_ride"
    assert ride_position(0.05, 0.0, 64.7) == "before_ride"
    # A position nothing can place is unplaced, never assumed to be a break.
    assert ride_position(None, 0.0, 64.7) == "unknown"
    assert ride_position(32.0, None, None) == "unknown"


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
    assert schedule.riding_start_time == "09:00"
    assert schedule.finish_time == "14:00"
    assert schedule.day_end_time == "14:40"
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
    assert schedule.finish_time == "14:30"
    assert schedule.day_end_time == "14:30"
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


def test_a_stated_average_replaces_the_model_rather_than_tuning_it():
    """P4: the rider's own average already contains what their climbing costs."""
    stated = SpeedModel(avg_speed_kmh=20.0)

    assert stated.riding_time_h(60.0, 1000.0) == pytest.approx(3.0)
    # The same distance with no climbing is the same time: the ascent carries
    # no penalty on top of a figure that already contains it.
    assert stated.riding_time_h(60.0, None) == pytest.approx(3.0)
    assert stated.model_name == "stated-average-speed"

    assumptions = stated.assumptions()
    assert assumptions["model"] == "stated-average-speed"
    assert assumptions["avg_speed_kmh"] == 20.0
    assert "flat_speed_kmh" not in assumptions
    assert "no penalty" in assumptions["basis"]


def test_the_default_model_still_reads_distance_and_ascent():
    default = SpeedModel()

    assert default.riding_time_h(60.0, 1000.0) > default.riding_time_h(60.0, None)
    assert default.model_name == "flat-speed-with-ascent-penalty"
    assert default.assumptions()["flat_speed_kmh"] == DEFAULT_FLAT_SPEED_KMH


def test_a_stated_average_of_zero_is_refused():
    with pytest.raises(ValueError):
        SpeedModel(avg_speed_kmh=0.0)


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


# --- one merge of marks (D-85) ---------------------------------

_MERGE_LEGS = [Leg(float(km), float(km + 1), 20.0) for km in range(80)]  # climbing pays
_MERGE_PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))  # 1 km = 3 riding minutes


def _merged(*rider_stops: StopAddition, legs=_MERGE_LEGS, **rhythms):
    pacing = replace(_MERGE_PACING, **rhythms)
    return derive_stop_plan(legs, pacing, rider_stops)


def _rule_km(plan, kind: str) -> list[float]:
    return [s["at_km"] for s in plan.stops if s["kind"] == kind]


def test_without_rider_stops_the_effort_model_places_as_before():
    plan = _merged()
    assert [(s["kind"], s["after_h"]) for s in plan.stops] == [
        ("rest", 1.0),
        ("meal", 2.0),
        ("rest", 3.0),
    ]
    assert all(s["rule"] == "effort" for s in plan.stops)
    assert plan.stops[1]["purposes"] == ["meal", "rest"]  # the 2 h rest folded into it


def _stated(
    name: str, minutes: float, at_km: float, kind: str = "attraction", origin: str = "rider"
) -> StopAddition:
    """A line with a figure, as the proposal passes one (D-90)."""
    return StopAddition(name, minutes, "the rider", at_km=at_km, kind=kind, minutes_origin=origin)


def test_a_rider_stop_pushes_a_rhythm_break_along():
    """km 24 pushes a 28 km rhythm's break to km 52, not km 28."""
    legs = [Leg(float(km), float(km + 1), 0.0) for km in range(100)]
    rhythm = StopRhythm(every={"km": 28}, minutes=5)
    # The rider's lunch at km 60 is the day's meal, so no effort meal at km 40
    # stops between the two -- a stop of any kind resets the break clock.
    lunch = StopAddition("Lunch", 40.0, "the rider", at_km=60.0, kind="meal")
    alone = _merged(lunch, legs=legs, break_every=rhythm)
    with_stop = _merged(
        StopAddition("Platforma", 5.0, "the rider", at_km=24.0, kind="rest"),
        lunch,
        legs=legs,
        break_every=rhythm,
    )

    assert _rule_km(alone, "rest")[0] == pytest.approx(28.0)
    assert _rule_km(with_stop, "rest")[0] == pytest.approx(52.0)
    assert _rule_km(_merged(legs=legs, break_every=rhythm), "meal")[0] == pytest.approx(40.0)
    assert all(
        s["rule"] == "rhythm" and s["duration_min"] == 5 for s in alone.stops if s["kind"] == "rest"
    )


def test_a_rest_mark_just_before_a_visit_folds_into_it():
    """Run 20261114T144756Z v3: a break fell 2.8 km before the fortress visit."""
    plan = _merged(StopAddition("Fortress", 40.0, "the rider", at_km=22.8, kind="attraction"))

    assert 20.0 not in _rule_km(plan, "rest")
    (fortress,) = plan.additions
    assert fortress.purposes == ["attraction", "rest"]
    assert fortress.minutes == 40.0  # its own, the longer
    assert plan.absorbed_minutes > 0
    assert "break_absorbed_by_rider_stop" in _codes(plan.findings)
    assert plan.total_minutes == pytest.approx(
        plan.derived_total_minutes + plan.rounding_min - plan.absorbed_minutes
    )


def test_a_rider_line_without_minutes_keeps_the_meal_that_folds_into_it():
    """The lock case (run 20261116T161840Z): 'stop at 48.0 is obligatory' kept the meal's 30."""
    plan = _merged(StopAddition("Dino", 0.0, "the rider", at_km=40.0, kind="other"))

    assert "meal" not in [s["kind"] for s in plan.stops]
    (dino,) = plan.additions
    assert dino.purposes[0] == "other" and "meal" in dino.purposes
    assert dino.minutes == 30.0
    assert "keeps that mark's 30 minutes" in dino.placed_by


def test_frequent_breaks_never_push_the_meal_back():
    rhythm = StopRhythm(every={"km": 10}, minutes=5)  # a break every half hour
    plan = _merged(break_every=rhythm)

    meals = [s for s in plan.stops if s["kind"] == "meal"]
    assert [m["after_h"] for m in meals] == [2.0]
    assert "rest" in meals[0]["purposes"]


def test_a_rhythm_without_a_length_takes_the_effort_budgets_share():
    plan = _merged(break_every=StopRhythm(every={"km": 28}))

    rests = [s for s in plan.stops if s["kind"] == "rest"]
    assert len(rests) == 2
    assert {s["duration_min"] for s in rests} == {round(plan.break_budget_minutes / 2)}


def test_a_rhythm_places_into_the_final_hour():
    """The effort model leaves the last hour unbroken; the rider's rhythm does not (D-85)."""
    plan = _merged(break_every=StopRhythm(every={"km": 28}, minutes=5))

    assert max(s["after_h"] for s in plan.stops if s["kind"] == "rest") > plan.counted_h


def test_a_rider_meal_is_the_days_meal():
    plan = _merged(StopAddition("Bistro", 45.0, "the rider", at_km=50.0, kind="meal"))

    assert "meal" not in [s["kind"] for s in plan.stops]
    assert plan.additions[0].minutes == 45.0  # the rider's, never lengthened to A-12's


def test_a_short_rider_meal_keeps_the_riders_minutes():
    """A stated meal replaces the mark; it does not take A-12's 30 (D-90)."""
    plan = _merged(StopAddition("Kiosk", 15.0, "the rider", at_km=50.0, kind="meal"))

    assert plan.additions[0].minutes == 15.0
    assert plan.additions[0].purposes == ["meal"]


def test_a_break_due_at_a_rider_meal_folds_into_it_and_the_riders_minutes_stand():
    plan = _merged(_stated("Kiosk", 5.0, 40.0, kind="meal"))
    share = next(s["duration_min"] for s in plan.stops if s["kind"] == "rest")

    assert plan.additions[0].purposes == ["meal", "rest"]
    assert share > 5.0
    assert plan.additions[0].minutes == 5.0


@pytest.mark.parametrize("origin", ["rider", "source"])
@pytest.mark.parametrize("rate_source", ["default", "request"])
def test_a_stated_length_stands_over_an_effort_mark_folded_into_it(origin, rate_source):
    """The rider's 10 minutes at Fort Ostróg became the break's 18 (D-85, D-90)."""
    pacing = replace(
        _MERGE_PACING,
        rest=RestModel(rest_minutes_per_hour=12.0),
        sources={"rest_minutes_per_hour": rate_source},
    )
    fort = _stated("Fort", 10.0, 22.0, origin=origin)
    plan = derive_stop_plan([Leg(float(km), km + 1.0, 8.0) for km in range(80)], pacing, [fort])

    (stop,) = plan.additions
    assert "rest" in stop.purposes
    assert (stop.minutes, stop.minutes_origin) == (10.0, origin)
    (fold,) = [f for f in plan.findings if f.code == "break_absorbed_by_rider_stop"]
    assert fold.severity == "info"
    assert fold.detail["folded_minutes"] > fold.detail["rider_stop_minutes"] == 10.0
    assert f"({fold.detail['folded_minutes']:.0f} min)" in fold.message
    assert "10 min)" in fold.message and "?" not in fold.message
    assert plan.total_minutes == pytest.approx(
        plan.derived_total_minutes + plan.rounding_min - plan.absorbed_minutes
    )


def test_a_stops_own_figure_stands_over_the_riders_trip_wide_figures():
    """A line is more specific than a rhythm's minutes or a meal length (D-85)."""
    meal = replace(
        _MERGE_PACING, rest=RestModel(meal_minutes=20.0), sources={"meal_minutes": "request"}
    )
    steep = [Leg(float(km), km + 1.0, 40.0) for km in range(80)]
    dino = derive_stop_plan(steep, meal, [_stated("Dino", 15.0, 40.0, kind="resupply")])
    rhythm = StopRhythm(every={"km": 28}, minutes=12)
    fort = _merged(_stated("Fort", 5.0, 29.0), break_every=rhythm)
    ridden_past = _merged(_stated("Fort", 0.0, 29.0), break_every=rhythm)

    assert "meal" in dino.additions[0].purposes
    assert (dino.additions[0].minutes, dino.additions[0].minutes_origin) == (15.0, "rider")
    assert "keeps that mark's" not in dino.additions[0].placed_by
    assert "rest" in fort.additions[0].purposes
    assert (fort.additions[0].minutes, fort.additions[0].minutes_origin) == (5.0, "rider")
    assert ridden_past.additions[0].minutes == 0.0


def test_a_line_with_no_figure_takes_what_the_marks_it_holds_are_owed():
    """The lock case and a meal line without minutes are one rule (D-90)."""
    plan = _merged(StopAddition("Inn", 0.0, "the rider", at_km=40.0, kind="other"))

    assert "meal" in plan.additions[0].purposes
    assert plan.additions[0].minutes == 30.0
    assert plan.additions[0].minutes_origin == "effort"


def test_a_snack_is_not_the_days_meal():
    """Only a meal line or the rule's meal mark is a meal (D-85): food keeps the meal."""
    plan = _merged(_stated("Żabka", 10.0, 30.0, kind="food"))

    meals = [s for s in plan.stops if s["kind"] == "meal"]
    assert [(s["after_h"], s["duration_min"]) for s in meals] == [(2.0, 30.0)]
    assert "stop_time_below_effort_floor" not in _codes(plan.findings)


def test_a_stated_zero_stands_through_a_fold():
    """0 is a figure like any other: the rider rides past (D-85)."""
    plan = _merged(_stated("Fortress", 0.0, 20.0))

    (fortress,) = plan.additions
    assert "rest" in fortress.purposes
    assert (fortress.minutes, fortress.minutes_origin) == (0.0, "rider")
    assert "break_absorbed_by_rider_stop" in _codes(plan.findings)


def test_a_stated_zero_nothing_folded_into_resets_no_clock():
    """Made 1, it removed run 20261121T181202Z's 20-minute break."""
    legs = _flat_legs(100)
    past = _merged(_stated("Fortress", 0.0, 10.0), legs=legs)

    assert past.additions[0].minutes == 0.0
    assert _rule_km(past, "rest") == _rule_km(_merged(legs=legs), "rest")
    paused = _merged(_stated("Fortress", 1.0, 10.0), legs=legs)
    assert _rule_km(paused, "rest") != _rule_km(past, "rest")


def test_a_meal_mark_beside_a_visit_folds_into_the_visit():
    """Decision 3 generalises D-63: lower folds into higher, whatever the kind."""
    plan = _merged(StopAddition("Castle", 120.0, "the rider", at_km=41.0, kind="attraction"))

    assert "meal" not in [s["kind"] for s in plan.stops]
    assert "meal" in plan.additions[0].purposes
    assert plan.additions[0].minutes == 120.0


def test_a_distant_rider_stop_resets_the_break_clock_and_folds_nothing():
    plan = _merged(StopAddition("Fortress", 60.0, "the rider", at_km=30.0, kind="attraction"))

    assert plan.additions[0].purposes == ["attraction"]
    assert plan.absorbed_minutes == 0
    # The next break falls an hour of riding after the fortress, at km 50.
    assert plan.stops[0]["kind"] == "rest" and plan.stops[0]["at_km"] == pytest.approx(20.0)
    assert plan.stops[1]["after_h"] == pytest.approx(2.0)  # the meal, from the last meal
    assert plan.stops[1]["kind"] == "meal"


def test_a_stop_off_the_ride_takes_part_in_no_merge():
    plan = _merged(StopAddition("Hotel breakfast", 30.0, "the rider", at_km=0.0, kind="meal"))

    assert "meal" in [s["kind"] for s in plan.stops]
    assert plan.additions[0].purposes == ["meal"]


def test_a_resupply_rhythm_with_minutes_places_stops_and_without_none():
    stops = _merged(resupply_every=StopRhythm(every={"km": 15}, minutes=10))
    backups = _merged(resupply_every=StopRhythm(every={"km": 15}))

    resupplies = [s for s in stops.stops if "resupply" in s["purposes"]]
    assert resupplies and all(s["rule"] == "rhythm" or s["kind"] != "resupply" for s in resupplies)
    assert stops.resupply_minutes > 0
    assert not [s for s in backups.stops if "resupply" in s["purposes"]]
    assert backups.stops == _merged().stops


# --- the effort floor (D-14, D-85) ------------------------------


def test_the_effort_models_own_day_is_never_below_its_floor():
    """Across lengths and climbing, with the rider's stops folding in or not."""
    for kilometres in range(20, 200, 7):
        for climb in (0.0, 15.0, 40.0):
            legs = [Leg(float(km), float(km + 1), climb) for km in range(kilometres)]
            for riders in (
                (),
                (_stated("Kiosk", 15.0, kilometres * 0.5, kind="meal"),),
                (StopAddition("Dino", 0.0, "the rider", at_km=kilometres * 0.25, kind="other"),),
            ):
                plan = derive_stop_plan(legs, _MERGE_PACING, riders)
                codes = _codes(plan.findings)
                # A meal line holding the day's only break: the break is the
                # meal's, and no rule break is left to take its share.
                owed = any(
                    a.kind == "meal" and "rest" in a.purposes for a in plan.additions
                ) and not any(s["kind"] == "rest" for s in plan.stops)
                assert ("stop_time_below_effort_floor" in codes) == owed, (
                    kilometres,
                    climb,
                    riders,
                )


def test_quick_rhythm_breaks_below_the_floor_are_put_to_the_rider():
    """Route 2's request: 5-minute breaks every 28 km, on a climbing day."""
    plan = _merged(break_every=StopRhythm(every={"km": 28}, minutes=5))

    (finding,) = [f for f in plan.findings if f.code == "stop_time_below_effort_floor"]
    assert finding.severity == "warning"
    assert finding.detail["floor_minutes"] == pytest.approx(plan.break_budget_minutes, abs=0.1)
    assert finding.detail["break_minutes"] == 10.0
    assert finding.detail["shortfall_minutes"] == pytest.approx(
        plan.break_budget_minutes - 10.0, abs=0.1
    )
    assert "breaks_at_km" not in finding.detail
    assert finding.message.startswith("The breaks total 10 min against the effort model's")


def test_a_rider_visit_is_rest_and_counts_toward_the_floor():
    rhythm = StopRhythm(every={"km": 28}, minutes=5)
    short = _merged(break_every=rhythm)
    visited = _merged(
        StopAddition("Fortress", 120.0, "the rider", at_km=50.0, kind="attraction"),
        break_every=rhythm,
    )

    assert "stop_time_below_effort_floor" in _codes(short.findings)
    assert "stop_time_below_effort_floor" not in _codes(visited.findings)


def test_a_shortfall_carries_the_facts_the_rider_is_told_and_names_no_stop():
    """A-12: the minutes held, the model's figure and its assumptions; the planner words them."""
    counted_km = 20.0 * (2 + 14 / 60)
    legs = [Leg(0.0, counted_km, 742.0), Leg(counted_km, counted_km + 20.0, 0.0)]
    plan = _merged(_stated("Twierdza", 35.0, 20.0), legs=legs)

    (finding,) = [f for f in plan.findings if f.code == "stop_time_below_effort_floor"]
    assert finding.message == (
        "The breaks total 35 min against the effort model's 41 for this day: 22 for "
        "2 h 14 min of riding counted, 19 for 742 m of climbing."
    )
    detail = finding.detail
    assert (detail["break_minutes"], detail["riding_part_minutes"]) == (35.0, 22)
    assert (detail["climbing_part_minutes"], detail["counted_riding_minutes"]) == (19, 134)
    assert detail["counted_ascent_m"] == 742
    assert (detail["rest_minutes_per_hour"], detail["rest_minutes_per_climb_step"]) == (10, 5)
    assert (detail["ascent_step_m"], detail["unbroken_tail_h"]) == (200, 1)


def test_a_minute_counts_once_the_meals_share_first():
    """A 40-minute visit holding the meal gives it 30 and the breaks 10 (A-12)."""
    rhythm = StopRhythm(every={"km": 28}, minutes=5)
    plan = _merged(_stated("Castle", 40.0, 40.0), break_every=rhythm)

    assert "meal" in plan.additions[0].purposes
    (finding,) = [f for f in plan.findings if f.code == "stop_time_below_effort_floor"]
    rule_breaks = sum(s["duration_min"] for s in plan.stops if s["kind"] == "rest")
    assert finding.detail["break_minutes"] == rule_breaks + 10.0
    assert finding.detail["meals"] == []


def test_stated_stops_that_cover_the_floor_raise_no_finding():
    """The rider's own stops count, however short the one that took the break (A-12)."""
    plan = _merged(_stated("Fort", 10.0, 22.0), _stated("Pałac", 25.0, 30.0))

    assert plan.additions[0].minutes == 10.0 and "rest" in plan.additions[0].purposes
    assert "stop_time_below_effort_floor" not in _codes(plan.findings)


def test_a_short_stop_that_took_the_meal_mark_is_a_short_meal():
    """The effort model's 30 no longer lengthens it, so the meal is checked against it."""
    plan = _merged(_stated("Castle", 10.0, 40.0))

    assert "meal" in plan.additions[0].purposes
    (finding,) = [f for f in plan.findings if f.code == "stop_time_below_effort_floor"]
    assert finding.detail["meals"] == [{"at_km": 40.0, "minutes": 10.0, "meal_minutes": 30.0}]
    assert "A stop holding the meal is 10 min against a meal's 30." in finding.message
    assert "Castle" not in finding.message


def test_the_floor_never_places_a_stop():
    rhythm = StopRhythm(every={"km": 28}, minutes=5)
    plan = _merged(break_every=rhythm)
    assert {s["duration_min"] for s in plan.stops if s["kind"] == "rest"} == {5.0}


def test_a_rider_meal_line_is_a_meal_of_its_own_figure():
    """The rider's figure is their meal, with no floor of its own (A-12, D-90)."""
    plan = _merged(StopAddition("Kiosk", 15.0, "the rider", at_km=50.0, kind="meal"))

    assert "stop_time_below_effort_floor" not in _codes(plan.findings)
    assert plan.additions[0].minutes == 15.0
