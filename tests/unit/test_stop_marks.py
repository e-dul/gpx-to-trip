"""The merge of marks: rule stops beside the rider's own (D-85)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from gpx_to_trip.models.request import StopRhythm
from gpx_to_trip.pacing import (
    RestModel,
    SpeedModel,
    TripPacing,
)
from gpx_to_trip.stop_marks import StopAddition
from gpx_to_trip.stop_plan import derive_stop_plan
from gpx_to_trip.types.route import Leg


def _codes(violations) -> set[str]:
    return {violation.code for violation in violations}


def _flat_legs(count: int, km_each: float = 1.0, ascent_m: float = 0.0):
    """``count`` consecutive legs, each ``km_each`` long."""
    return [
        Leg(from_km=i * km_each, to_km=(i + 1) * km_each, ascent_m=ascent_m) for i in range(count)
    ]


_MERGE_LEGS = [Leg(float(km), float(km + 1), 20.0) for km in range(80)]  # climbing pays


_MERGE_PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))  # 1 km = 3 riding minutes


def _merged(*rider_stops: StopAddition, legs=_MERGE_LEGS, **rhythms):
    pacing = replace(_MERGE_PACING, **rhythms)
    return derive_stop_plan(legs, pacing, rider_stops)


def _rule_km(plan, kind: str) -> list[float]:
    return [s["at_km"] for s in plan.stops if s["kind"] == kind]


def _stated(
    name: str, minutes: float, at_km: float, kind: str = "attraction", origin: str = "rider"
) -> StopAddition:
    """A line with a figure, as the proposal passes one (D-90)."""
    return StopAddition(name, minutes, "the rider", at_km=at_km, kind=kind, minutes_origin=origin)


def test_without_rider_stops_the_effort_model_places_as_before():
    plan = _merged()
    assert [(s["kind"], s["after_h"]) for s in plan.stops] == [
        ("rest", 1.0),
        ("meal", 2.0),
        ("rest", 3.0),
    ]
    assert all(s["rule"] == "effort" for s in plan.stops)
    assert plan.stops[1]["purposes"] == ["meal", "rest"]  # the 2 h rest folded into it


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
    """The lock case (run 20261116T161840Z): 'stop at 48.0 is obligatory' kept the meal's share."""
    plan = _merged(StopAddition("Dino", 0.0, "the rider", at_km=40.0, kind="other"))

    assert "meal" not in [s["kind"] for s in plan.stops]
    (dino,) = plan.additions
    assert dino.purposes[0] == "other" and "meal" in dino.purposes
    assert dino.minutes == plan.food_floor_minutes == 45.0
    assert "keeps that mark's 45 minutes" in dino.placed_by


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
    """A meal line's figure replaces the mark; it does not take the day's share (D-90)."""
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
    """A line is more specific than a rhythm's minutes, a break's or a meal's (D-85)."""
    meals = StopRhythm(every={"minutes": 120}, minutes=20)
    steep = [Leg(float(km), km + 1.0, 40.0) for km in range(80)]
    dino = derive_stop_plan(
        steep,
        replace(_MERGE_PACING, meal_every=meals),
        [_stated("Dino", 15.0, 40.0, kind="resupply")],
    )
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
    assert plan.additions[0].minutes == plan.food_floor_minutes == 45.0
    assert plan.additions[0].minutes_origin == "effort"


def test_a_snack_is_not_the_days_meal():
    """Only a meal line or the rule's meal mark is a meal (D-85): food keeps the meal."""
    plan = _merged(_stated("Żabka", 10.0, 30.0, kind="food"))

    meals = [s for s in plan.stops if s["kind"] == "meal"]
    # The snack is food time beside the meal, and shortens it in nothing (A-12).
    assert [(s["after_h"], s["duration_min"]) for s in meals] == [(2.0, 45.0)]
    codes = _codes(plan.findings)
    assert "stop_time_below_effort_floor" not in codes
    assert "food_time_below_model" not in codes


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
