"""A day's derived rest, meal and resupply stops and what they are owed (A-12, D-14)."""

from __future__ import annotations

from dataclasses import replace
from datetime import time

import pytest

from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H
from gpx_to_trip.day.load import evaluate_day
from gpx_to_trip.models.request import StopRhythm
from gpx_to_trip.stops.plan import derive_stop_plan
from gpx_to_trip.types.pacing import RestModel, SpeedModel, TripPacing
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Leg
from gpx_to_trip.types.stops import StopAddition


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


_MERGE_LEGS = [Leg(float(km), float(km + 1), 20.0) for km in range(80)]  # climbing pays


_MERGE_PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))  # 1 km = 3 riding minutes


def _merged(*rider_stops: StopAddition, legs=_MERGE_LEGS, **rhythms):
    pacing = replace(_MERGE_PACING, **rhythms)
    return derive_stop_plan(legs, pacing, rider_stops)


def _stated(
    name: str, minutes: float, at_km: float, kind: str = "attraction", origin: str = "rider"
) -> StopAddition:
    """A line with a figure, as the proposal passes one (D-90)."""
    return StopAddition(name, minutes, "the rider", at_km=at_km, kind=kind, minutes_origin=origin)


def _day(hours: float) -> list[Leg]:
    """``hours`` of riding at 20 km/h on the flat, in half-kilometre legs."""
    return [Leg(i * 0.5, (i + 1) * 0.5, 0.0) for i in range(int(hours * 40))]


def _plan(hours: float, *rider_stops: StopAddition, **pacing):
    return derive_stop_plan(
        _day(hours), replace(TripPacing(speed=_flat_model()), **pacing), rider_stops
    )


def _meals(plan) -> list[tuple[float, float]]:
    return [(round(s["after_h"], 2), s["duration_min"]) for s in plan.stops if s["kind"] == "meal"]


def test_the_budget_is_ten_minutes_per_counted_hour():
    """Four hours ridden, the last excluded, leaves three hours of breaks owed."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert plan.activity_h == pytest.approx(4.0)
    assert plan.counted_h == pytest.approx(3.0)
    assert plan.break_budget_minutes == pytest.approx(30.0)


def test_a_meal_sits_beside_the_budget_not_inside_it():
    """The budget is the breaks'; food is its own rate beside it (A-12, D-14)."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert plan.rest_minutes == pytest.approx(30.0)
    # Three counted hours at fifteen minutes of food each, the day's one meal.
    assert plan.food_floor_minutes == pytest.approx(45.0)
    assert plan.meal_minutes == pytest.approx(45.0)
    assert plan.total_minutes == pytest.approx(75.0)
    assert sum(stop["duration_min"] for stop in plan.stops) == pytest.approx(75.0)


def test_three_counted_hours_are_two_breaks_around_the_meal():
    """The budget splits over the rest marks the meal leaves, not over the meal."""
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert [stop["kind"] for stop in plan.stops] == ["rest", "meal", "rest"]
    assert [stop["duration_min"] for stop in plan.stops] == [15.0, 45.0, 15.0]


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
    # The meal is the day's food, 15 a counted hour, out of nothing the breaks hold.
    assert [stop["duration_min"] for stop in meals] == [round(15.0 * 3.3)]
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
    # The breaks take the whole budget; the meal the day's food beside it,
    # which climbing does not change.
    assert plan.meal_minutes == pytest.approx(45.0)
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


def test_the_meals_share_the_days_food():
    """Five flat hours owe fifty minutes of breaks, and seventy-five of food over two meals."""
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model()))
    assert plan.break_budget_minutes == pytest.approx(50.0)
    assert plan.food_floor_minutes == pytest.approx(75.0)
    meals = [stop for stop in plan.stops if stop["kind"] == "meal"]
    assert [stop["duration_min"] for stop in meals] == [38.0, 38.0]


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
    """2,000 m counted: 100 minutes of breaks over three marks; the meals as on the flat."""
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    by_kind = {stop["kind"]: stop["duration_min"] for stop in plan.stops}
    assert by_kind["meal"] == 38.0
    assert by_kind["rest"] == 33.0


def test_the_rest_budget_is_spread_across_the_rest_stops():
    legs = _flat_legs(120, ascent_m=20.0)
    plan = derive_stop_plan(legs, _pacing(_flat_model()))
    rests = [stop for stop in plan.stops if stop["kind"] == "rest"]
    assert sum(stop["duration_min"] for stop in rests) == pytest.approx(plan.rest_minutes)
    assert sum(stop["duration_min"] for stop in plan.stops) == pytest.approx(plan.total_minutes)


def test_a_short_counted_stretch_still_gets_one_break_and_one_meal():
    """Ninety minutes of riding owes a break and food though no mark fits.

    Both fall in the middle, so the day stops once, and the stop keeps both
    shares, each counted to its own floor (D-85).
    """
    plan = derive_stop_plan(_flat_legs(30), _pacing(_flat_model()))
    assert plan.counted_h == pytest.approx(0.5)
    (stop,) = plan.stops
    assert stop["kind"] == "meal" and stop["purposes"] == ["meal", "rest"]
    assert stop["after_h"] == pytest.approx(0.25)
    assert stop["duration_min"] == round(plan.break_budget_minutes) + round(7.5)
    assert "the day's only break" in stop["notes"]
    codes = _codes(plan.findings)
    assert "stop_time_below_effort_floor" not in codes
    assert "food_time_below_model" not in codes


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
    assert plan.derived_total_minutes == pytest.approx(100.0 + 75.0)
    assert plan.rounding_min == pytest.approx(plan.total_minutes - 175.0)


def test_a_meal_says_it_is_a_share_of_the_days_food():
    plan = derive_stop_plan(_flat_legs(120, ascent_m=20.0), _pacing(_flat_model()))

    meal = next(stop for stop in plan.stops if stop["kind"] == "meal")
    assert meal["duration_min"] == pytest.approx(38.0)
    assert "share of the food the effort model owes" in meal["notes"]
    assert meal["minutes_origin"] == "effort"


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
    """A share under half a minute would leave a meal of none unsaid (D-14)."""
    thin = RestModel(food_minutes_per_hour=0.1)
    plan = derive_stop_plan(_flat_legs(120), _pacing(_flat_model(), rest=thin))

    assert "meal" not in [stop["kind"] for stop in plan.stops]
    finding = next(f for f in plan.findings if f.code == "meal_stops_rounded_away")
    assert finding.severity == "warning"
    assert finding.detail["marks"] == 2
    assert finding.detail["minutes_each"] == pytest.approx(0.25)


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
    assert [stop["duration_min"] for stop in meals] == [38.0, 38.0]
    # 35 minutes over three breaks is 11.67 each, 12 once rounded, and 37.5
    # per meal 38 (D-34).
    assert plan.derived_total_minutes == pytest.approx(35.0 + 75.0)
    assert plan.total_minutes == pytest.approx(36.0 + 76.0)
    assert plan.rounding_min == pytest.approx(2.0)


def test_every_days_meals_take_its_food_and_no_more():
    """Across day lengths, the rule's meals share the food owed, never short of it."""
    for kilometres in range(60, 200, 10):
        plan = derive_stop_plan(_flat_legs(kilometres), _pacing(_flat_model()))
        meals = [stop["duration_min"] for stop in plan.stops if stop["kind"] == "meal"]
        assert sum(meals) == pytest.approx(plan.food_floor_minutes, abs=0.5 * len(meals))
        assert "food_time_below_model" not in _codes(plan.findings)


def test_a_meal_rhythms_minutes_are_each_meals_and_a_shortfall_is_told():
    """A rider's 15-minute meals stand; the day's food below the model is told (D-14, D-81)."""
    rhythm = StopRhythm(every={"minutes": 120}, minutes=15)
    plan = derive_stop_plan(_flat_legs(80), replace(_pacing(_flat_model()), meal_every=rhythm))

    (meal,) = [stop for stop in plan.stops if stop["kind"] == "meal"]
    assert (meal["duration_min"], meal["minutes_origin"], meal["rule"]) == (15.0, "rider", "rhythm")
    (finding,) = [f for f in plan.findings if f.code == "food_time_below_model"]
    assert finding.severity == "warning"
    assert (finding.detail["food_minutes"], finding.detail["floor_minutes"]) == (15.0, 45.0)
    assert finding.detail["meals"][0]["minutes_origin"] == "rider"
    assert "stop_time_below_effort_floor" not in _codes(plan.findings)


def test_the_food_rate_is_reported_with_the_parameters():
    plan = derive_stop_plan(_flat_legs(80), _pacing(_flat_model()))
    assert plan.assumptions["food_minutes_per_hour"] == 15.0
    assert plan.assumptions["meal_interval_h"] == 2.0
    assert "meal_minutes" not in plan.assumptions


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
    assert finding.message.startswith("The breaks total 10 min. The model suggests about")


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
        "The breaks total 35 min. The model suggests about 41 for this day: 10 min for each "
        "of the 2 h 14 min of riding it counts (22), plus 5 min per 200 m over 742 m of "
        "climbing (19). It doesn't count the last 1 h of riding."
    )
    detail = finding.detail
    assert (detail["break_minutes"], detail["riding_part_minutes"]) == (35.0, 22)
    assert (detail["climbing_part_minutes"], detail["counted_riding_minutes"]) == (19, 134)
    assert detail["counted_ascent_m"] == 742
    assert (detail["rest_minutes_per_hour"], detail["rest_minutes_per_climb_step"]) == (10, 5)
    assert (detail["ascent_step_m"], detail["unbroken_tail_h"]) == (200, 1)


def test_a_stop_holding_the_meal_counts_to_food_alone():
    """A 30-minute visit holding the meal is food time; the breaks get none of it (D-85)."""
    rhythm = StopRhythm(every={"km": 28}, minutes=5)
    plan = _merged(_stated("Castle", 30.0, 40.0), break_every=rhythm)

    assert "meal" in plan.additions[0].purposes
    rest = next(f for f in plan.findings if f.code == "stop_time_below_effort_floor")
    rule_breaks = sum(s["duration_min"] for s in plan.stops if s["kind"] == "rest")
    assert rest.detail["break_minutes"] == rule_breaks
    assert "meals" not in rest.detail
    food = next(f for f in plan.findings if f.code == "food_time_below_model")
    assert food.detail["food_minutes"] == 30.0


def test_stated_stops_that_cover_the_floor_raise_no_finding():
    """The rider's own stops count, however short the one that took the break (A-12)."""
    plan = _merged(_stated("Fort", 10.0, 22.0), _stated("Pałac", 25.0, 30.0))

    assert plan.additions[0].minutes == 10.0 and "rest" in plan.additions[0].purposes
    assert "stop_time_below_effort_floor" not in _codes(plan.findings)


def test_a_short_stop_that_took_the_meal_mark_is_told_as_food_below_the_model():
    """The model's share no longer lengthens it, so the day's food is read against it."""
    plan = _merged(_stated("Castle", 10.0, 40.0))

    assert "meal" in plan.additions[0].purposes
    assert "stop_time_below_effort_floor" not in _codes(plan.findings)
    (finding,) = [f for f in plan.findings if f.code == "food_time_below_model"]
    assert finding.detail["meals"] == [
        {
            "name": "Castle",
            "at_km": 40.0,
            "minutes": 10.0,
            "minutes_origin": "rider",
            "kind": "attraction",
        }
    ]
    assert finding.detail["shortfall_minutes"] == pytest.approx(35.0)
    assert finding.message == (
        "The day's food stops total 10 min. For a day like this the model plans about 45 min "
        "of food stops: 15 min for each of the 3 h of riding it counts, leaving out the "
        "last 1 h."
    )


def test_the_floor_never_places_a_stop():
    rhythm = StopRhythm(every={"km": 28}, minutes=5)
    plan = _merged(break_every=rhythm)
    assert {s["duration_min"] for s in plan.stops if s["kind"] == "rest"} == {5.0}


def test_a_rider_meal_line_is_a_meal_of_its_own_figure():
    """The rider's figure is their meal: kept, never asked about, only told (D-14, D-90)."""
    plan = _merged(StopAddition("Kiosk", 15.0, "the rider", at_km=50.0, kind="meal"))

    assert "stop_time_below_effort_floor" not in _codes(plan.findings)
    assert plan.additions[0].minutes == 15.0
    (finding,) = [f for f in plan.findings if f.code == "food_time_below_model"]
    assert finding.severity == "warning"


def test_the_meals_lengths_follow_the_rest_models_own_shape():
    """The meal model is the rest model at twice the scale and a rate of its own (A-12, D-85)."""
    expected = {
        3.0: [(2.0, 30.0)],
        4.81: [(2.0, 57.0)],
        5.06: [(2.0, 30.0), (4.0, 30.0)],
        7.0: [(2.0, 30.0), (4.0, 30.0), (6.0, 30.0)],
    }
    for hours, meals in expected.items():
        assert _meals(_plan(hours)) == meals, hours


def test_a_stated_food_rate_replaces_a12s_fifteen():
    plan = _plan(6.0, rest=RestModel(food_minutes_per_hour=20.0))
    assert plan.food_floor_minutes == pytest.approx(100.0)
    assert _meals(plan) == [(2.0, 50.0), (4.0, 50.0)]


def test_a_meal_rhythm_places_the_meals_as_a_break_rhythm_places_the_breaks():
    """Its spacing, into the final hour, no middle meal, a share without minutes (D-81, D-85)."""
    every_three = StopRhythm(every={"minutes": 180})
    assert _meals(_plan(6.5, meal_every=every_three)) == [(3.0, 41.0), (6.0, 41.0)]
    assert all(
        s["rule"] == "rhythm"
        for s in _plan(6.5, meal_every=every_three).stops
        if s["kind"] == "meal"
    )
    # Into the final hour, which the effort model's meal marks stay out of.
    every_two = StopRhythm(every={"minutes": 120}, minutes=20)
    assert _meals(_plan(4.81, meal_every=every_two)) == [(2.0, 20.0), (4.0, 20.0)]
    # By distance, as the rider gave it.
    by_km = StopRhythm(every={"km": 50}, minutes=30)
    assert _meals(_plan(3.0, meal_every=by_km)) == [(2.5, 30.0)]
    # No middle meal under a rhythm: the day's food is told short instead.
    short = _plan(2.0, meal_every=every_three)
    assert _meals(short) == []
    assert "food_time_below_model" in _codes(short.findings)


def test_food_stops_add_to_food_and_leave_the_rest_floor():
    """A resupply rhythm's minutes are food time: they shorten no meal and hold no rest (A-12)."""
    resupply = StopRhythm(every={"km": 30}, minutes=10)
    plain = _plan(6.0)
    resupplied = _plan(6.0, resupply_every=resupply)
    assert _meals(resupplied) == _meals(plain)
    assert resupplied.resupply_minutes > 0
    assert "food_time_below_model" not in _codes(resupplied.findings)

    # Quick breaks short of the rest floor stay as short with the shop stops.
    quick = StopRhythm(every={"km": 27}, minutes=5)

    def rest_short(plan) -> float:
        (finding,) = [f for f in plan.findings if f.code == "stop_time_below_effort_floor"]
        return finding.detail["shortfall_minutes"]

    breaks_only = _plan(6.0, break_every=quick)
    with_shops = _plan(6.0, break_every=quick, resupply_every=resupply)
    assert rest_short(with_shops) >= rest_short(breaks_only)


def test_a_meal_line_of_its_own_figure_leaves_the_later_meals_what_is_left():
    """Lunch in Bielawa, 45 min: a 6-hour day's second meal takes the other 30 of 75 (Q-F3)."""
    lunch = _stated("Lunch", 45.0, 40.0, kind="meal")
    plan = _plan(6.0, lunch)
    assert plan.additions[0].minutes == 45.0
    assert _meals(plan) == [(4.0, 30.0)]
    assert "food_time_below_model" not in _codes(plan.findings)


def test_a_later_meal_with_nothing_left_is_no_stop_and_is_said():
    """A 75-minute lunch on a 6-hour day takes all its food (Q-F2)."""
    plan = _plan(6.0, _stated("Lunch", 75.0, 40.0, kind="meal"))
    assert _meals(plan) == []
    finding = next(f for f in plan.findings if f.code == "meal_stops_rounded_away")
    assert finding.detail["given_minutes"] == 75.0


def test_a_meal_line_without_a_figure_takes_its_share_and_says_so():
    """Entry 13's 'make supply stop at 48km as meal': the line is the day's one meal (D-90)."""
    line = StopAddition(
        "Rabat", 0.0, "the rider's line", at_km=40.0, kind="meal", minutes_origin="effort"
    )
    plan = _plan(4.81, line)
    (rabat,) = plan.additions
    assert (rabat.minutes, rabat.minutes_origin) == (57.0, "effort")
    assert "its share of the food the effort model owes" in rabat.placed_by
    assert _meals(plan) == []


def test_a_meal_line_without_a_figure_off_the_ride_keeps_a12s_meal():
    """Off the ride it is in no merge and no share (D-39): A-12's 30, as before."""
    line = StopAddition(
        "Hotel lunch", 0.0, "the rider's line", at_km=0.0, kind="meal", minutes_origin="effort"
    )
    plan = _plan(4.0, line)
    assert (plan.additions[0].minutes, plan.additions[0].minutes_origin) == (30.0, "effort")


def test_a_meal_folded_into_a_stated_stop_is_reported_with_what_it_was_owed():
    """The lake keeps the rider's 30; the fold still says the meal's 45 went into it (D-85, D-89)."""
    plan = _merged(_stated("Lake", 30.0, 40.0))

    (lake,) = plan.additions
    assert (lake.minutes, lake.minutes_origin) == (30.0, "rider")
    (fold,) = [f for f in plan.findings if f.code == "break_absorbed_by_rider_stop"]
    assert "meal" in fold.detail["folded"]
    assert fold.detail["folded_minutes"] == plan.food_floor_minutes == 45.0
    assert fold.detail["folded_at_km"]
    assert plan.total_minutes == pytest.approx(
        plan.derived_total_minutes + plan.rounding_min - plan.absorbed_minutes
    )


def test_a_shortfall_of_five_minutes_or_less_is_not_said():
    """40 against 41 and 30 against 33 asked nothing and were said anyway (D-14a)."""
    counted_km = 20.0 * (2 + 14 / 60)
    legs = [Leg(0.0, counted_km, 742.0), Leg(counted_km, counted_km + 20.0, 0.0)]
    short = _merged(_stated("Twierdza", 35.0, 20.0), legs=legs)
    close = _merged(_stated("Twierdza", 36.0, 20.0), legs=legs)

    # 41 owed: 35 is 6 short and said, 36 is 5 short and not.
    assert "stop_time_below_effort_floor" in _codes(short.findings)
    assert "stop_time_below_effort_floor" not in _codes(close.findings)
