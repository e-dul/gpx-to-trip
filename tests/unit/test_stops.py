"""Tests for the placement step: the position, the reach cost and the weight.

Offline throughout. These were the stop-matching half of test_places.py until
the three criteria became one step (D-40).
"""

from __future__ import annotations

import datetime as dt

import pytest

from gpx_to_trip.models import StopPlacement
from gpx_to_trip.places import CATEGORIES, Place
from gpx_to_trip.stops import (
    DEFAULT_REACH_BUDGET_M,
    Discovered,
    StopPosition,
    arrival_times,
    cheapest_to_reach,
    match_stops,
    place_day_stops,
    place_decided,
    reach_cost_m,
)

# --- matching a stop to a place ---------------------------------------------


def _candidate(
    name: str | None, at_km: float, offset_m: float = 50.0, category: str = "food"
) -> Place:
    """A place at a position, identified by that position so keys stay distinct."""
    return Place(
        osm_type="node",
        osm_id=int(at_km * 1000) + int(offset_m),
        category=category,
        name=name,
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags={},
    )


def test_a_stop_takes_a_place_inside_its_reach_budget():
    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=21.867)],
        [_candidate("Dom pod twierdza", 21.887, offset_m=170.0)],
        {"meal": ["food"]},
    )

    assert matches[0].place is not None
    assert matches[0].place.name == "Dom pod twierdza"
    assert matches[0].delta_km == pytest.approx(0.02)


def test_a_stop_beyond_its_reach_budget_stays_a_position():
    """The stop is never moved further to reach a place: that is the point."""
    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=21.867)],
        [_candidate("Cafe", 30.0)],
        {"meal": ["food"]},
    )

    assert matches[0].place is None
    assert matches[0].delta_km is None
    # Still reported, because "the nearest is 8 km on" is actionable.
    assert [place.name for place in matches[0].nearest] == ["Cafe"]


def test_a_place_too_far_off_the_track_cannot_answer_a_stop():
    """A 2.5 km attraction corridor must not send a rider 2.5 km off the route.

    The corridor is how widely the route was searched. It is not how far a
    rider will ride for a fifteen-minute break, and no detour is costed
    anywhere in this project.
    """
    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=36.32)],
        [_candidate("Platforma widokowa", 36.45, offset_m=915.0, category="attraction")],
        {"rest": ["attraction"]},
    )

    assert matches[0].place is None
    assert matches[0].nearest[0].name == "Platforma widokowa"


def test_the_tie_break_weighs_a_detour_against_riding_on():
    """Two named candidates in the budget: the cheaper one wins.

    The detour counts double, being ridden out and back, while the route is
    ridden either way and so counts a fifth. A hundred metres nearer the track
    therefore does buy most of a kilometre of extra route -- which is the
    change D-31 made, and the reverse of what the gate it replaced decided.
    """
    near_track_far_on = _candidate("Pub Wacus", 22.817, offset_m=69.0)
    off_track_right_here = _candidate("Dom pod twierdza", 21.887, offset_m=170.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=21.867)],
        [near_track_far_on, off_track_right_here],
        {"meal": ["food"]},
    )

    assert matches[0].place is near_track_far_on
    assert matches[0].cost_m == pytest.approx(328.0)


def test_a_detour_still_outweighs_riding_further_along():
    """The weights are not equal: the point is which way they are unequal."""
    right_here_off_track = _candidate("Bar", 20.0, offset_m=300.0)
    further_on_the_route = _candidate("Cafe", 21.0, offset_m=0.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [right_here_off_track, further_on_the_route],
        {"meal": ["food"]},
    )

    assert matches[0].place is further_on_the_route
    assert matches[0].cost_m == pytest.approx(200.0)


def test_the_budget_is_what_admits_a_candidate_not_its_distance_along_the_route():
    """The town slice 4's run threw away: 2 km on, and nearer the track.

    The bound it replaced ran before the cost and discarded exactly what the
    cost exists to weigh: this candidate was rejected on 1.0 km of along-track
    tolerance while sitting 14 m from the track.
    """
    bielawa = _candidate("Bielawa Frankowskiego", 38.38, offset_m=14.0, category="rest")

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=36.32)],
        [bielawa],
        {"rest": ["rest"]},
    )

    assert matches[0].place is bielawa
    assert matches[0].cost_m == pytest.approx(440.0, abs=0.5)


def test_a_candidate_outside_the_budget_is_rejected_on_cost():
    """And the cost is reported, so the refusal is in the rule's own terms."""
    viewpoint = _candidate("Platforma widokowa", 36.45, offset_m=1470.0, category="attraction")

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=36.32)],
        [viewpoint],
        {"rest": ["attraction"]},
    )

    assert matches[0].place is None
    assert reach_cost_m(viewpoint, 36.32) == pytest.approx(2966.0)


def test_the_order_is_cost_alone_and_a_name_does_not_outrank_it():
    """A-15's precedence is gone with the gate that bounded it (D-31).

    Deliberate, and incomplete: "an unnamed bench is not somewhere a rider can
    be told to meet" was a real point, and this is the behaviour until what a
    name is worth is a weight on the candidate that a cost can be traded
    against. Asserted rather than left implicit so that the gap is visible in
    the suite, not only in the decision.
    """
    unnamed_right_here = _candidate(None, 10.0, offset_m=10.0)
    named_further_on = _candidate("Cafe Przelecz", 10.3, offset_m=60.0)

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=10.0)],
        [unnamed_right_here, named_further_on],
        {"rest": ["food"]},
    )

    assert matches[0].place is unnamed_right_here
    assert reach_cost_m(unnamed_right_here, 10.0) == pytest.approx(20.0)
    assert reach_cost_m(named_further_on, 10.0) == pytest.approx(180.0)


def test_one_place_answers_one_stop():
    """Two breaks near one cafe do not both become it."""
    cafe = _candidate("Cafe", 21.9)
    matches = match_stops(
        [
            StopPosition(index=0, kind="meal", at_km=21.8),
            StopPosition(index=1, kind="meal", at_km=22.0),
        ],
        [cafe],
        {"meal": ["food"]},
    )

    assert matches[0].place is cafe
    assert matches[1].place is None
    assert matches[1].taken_elsewhere is cafe


def test_a_stop_kind_with_no_target_categories_matches_nothing():
    """Water is not a match target, so a kind mapped to nothing stays a position."""
    matches = match_stops(
        [StopPosition(index=0, kind="other", at_km=21.9)],
        [_candidate("Tap", 21.9, category="water")],
        {"meal": ["food"]},
    )

    assert matches[0].place is None
    assert matches[0].categories == ()


def test_matching_is_deterministic_for_identical_candidates():
    """Two places alike in every ranked term still order the same way each run."""
    pool = [_candidate("Cafe", 21.9, offset_m=50.0), _candidate("Cafe", 21.9, offset_m=50.0)]
    stop = [StopPosition(index=0, kind="meal", at_km=21.9)]

    first = match_stops(stop, pool, {"meal": ["food"]})[0].place
    second = match_stops(stop, list(reversed(pool)), {"meal": ["food"]})[0].place

    assert first is not None and second is not None
    assert first.key == second.key


def test_the_budget_fixes_the_along_route_reach_at_five_kilometres():
    """One number bounds both directions, which is the point of one number."""
    just_inside = _candidate("Bar", 24.9, offset_m=0.0)
    just_outside = _candidate("Cafe", 25.1, offset_m=0.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [just_outside],
        {"meal": ["food"]},
    )
    assert matches[0].place is None

    inside = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [just_inside],
        {"meal": ["food"]},
    )
    assert inside[0].place is just_inside
    assert inside[0].cost_m == pytest.approx(980.0)


def test_at_equal_cost_the_roofed_place_wins():
    """The slice-4 case: 7.8 m of reach cost chose between these two."""
    shelter = _candidate(None, 10.536, offset_m=47.1, category="rest")
    shelter.tags["amenity"] = "shelter"
    picnic = _candidate(None, 10.536, offset_m=43.2, category="rest")
    picnic.tags["tourism"] = "picnic_site"

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=10.88)],
        [shelter, picnic],
        {"rest": ["rest"]},
    )

    # The shelter is the dearer of the two to reach, and still the better stop.
    assert reach_cost_m(shelter, 10.88) > reach_cost_m(picnic, 10.88)
    assert matches[0].place is shelter
    assert matches[0].weight is not None
    assert matches[0].weight.components == ("roofed",)


def test_a_weight_orders_candidates_and_does_not_buy_reach():
    """Admissibility stays on the unweighted cost, or the budget would drift."""
    far_but_sheltered = _candidate("Shelter", 26.0, offset_m=0.0, category="rest")
    far_but_sheltered.tags["shelter"] = "yes"

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=20.0)],
        [far_but_sheltered],
        {"rest": ["rest"]},
    )

    assert reach_cost_m(far_but_sheltered, 20.0) == pytest.approx(1200.0)
    assert matches[0].place is None


# --- research as a weight component, not reach (D-32) ------------------------


def _reference(place: Place) -> tuple[str, int]:
    return (place.osm_type, place.osm_id)


def test_research_orders_two_candidates_already_in_reach():
    """Both reachable; the one the run researched answers the stop."""
    researched = _candidate("Cafe Ratusz", 20.3, offset_m=200.0)
    plain = _candidate("Bar Mleczny", 20.2, offset_m=190.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [researched, plain],
        {"meal": ["food"]},
        researched={_reference(researched)},
    )

    # The researched place is the dearer of the two to reach, and still chosen.
    assert reach_cost_m(researched, 20.0) > reach_cost_m(plain, 20.0)
    assert matches[0].place is researched
    assert matches[0].researched is True
    assert matches[0].weight is not None
    assert "researched" in matches[0].weight.components


def test_research_does_not_make_a_candidate_reachable():
    """A researched cafe three kilometres off-route is still three kilometres off."""
    far = _candidate("Cafe Ratusz", 23.0, offset_m=1500.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [far],
        {"meal": ["food"]},
        researched={_reference(far)},
    )

    assert reach_cost_m(far, 20.0) > DEFAULT_REACH_BUDGET_M
    assert matches[0].place is None


def test_an_unresearched_match_carries_no_research_component():
    plain = _candidate("Bar Mleczny", 20.1, offset_m=100.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [plain],
        {"meal": ["food"]},
        researched={("node", 999999)},
    )

    assert matches[0].place is plain
    assert matches[0].researched is False
    assert matches[0].weight is not None
    assert matches[0].weight.components == ("named",)


def test_a_negative_reach_budget_is_refused():
    with pytest.raises(ValueError, match="reach_budget_m"):
        match_stops([], [], {}, reach_budget_m=-1.0)


# --- one step places every stop (D-40) ---------------------------------------


def _discovered(*found: Place) -> Discovered:
    return Discovered(
        places=list(found),
        radius_m={place.category: CATEGORIES[place.category].radius_m for place in found},
        source_ids={place.category: [f"osm-{place.category}-1"] for place in found},
    )


def _place_stops(day: dict, *args, **kwargs):
    """The one placement step over a day given no legs, so its stops keep their marks."""
    return place_day_stops(day, [], [], *args, **kwargs)


def _day(*stops: dict) -> dict:
    """A day response with no span, so the stops keep the marks they were given."""
    return {"day": 1, "stops": list(stops)}


def _derived(at_km: float, kind: str = "meal") -> dict:
    return {
        "kind": kind,
        "name": "Meal stop",
        "duration_min": 30,
        "at_km": at_km,
        "after_h": 2.0,
        "derived": True,
        "notes": "Nothing has been looked up here yet.",
    }


def test_a_matched_stop_records_the_cost_the_weight_and_its_components():
    """The three criteria as figures, so the plan never has to be recomputed."""
    cafe = _candidate("Cafe Ratusz", 20.1, offset_m=100.0)
    cafe.tags["website"] = "http://x"

    placed = _place_stops(_day(_derived(20.0)), _discovered(cafe), {"meal": ["food"]})

    placement = StopPlacement.model_validate(placed.stops[0]["placement"])
    assert placement.placed_by == "rule"
    assert placement.position_at_km == pytest.approx(20.0)
    assert placement.reach_cost_m == pytest.approx(reach_cost_m(cafe, 20.0), rel=1e-3)
    assert placement.within_budget is True
    assert placement.weight is not None
    assert placement.weight.components == ["named", "contactable"]
    assert placement.weighted_cost_m == pytest.approx(
        placement.reach_cost_m / placement.weight.value, rel=1e-3
    )
    assert placement.candidates_in_reach == 1
    assert placement.researched is False


def test_a_stop_that_stayed_a_position_carries_a_search_and_no_placement():
    """A placement there would report a cost against a place nothing took."""
    far = _candidate("Cafe", 26.0, offset_m=400.0)

    placed = _place_stops(_day(_derived(20.0)), _discovered(far), {"meal": ["food"]})

    assert "placement" not in placed.stops[0]
    assert placed.stops[0]["search"]["categories"] == ["food"]


def test_the_number_of_candidates_in_reach_is_recorded():
    """One out of one and one out of three are not the same statement."""
    near = _candidate("Near", 20.05, offset_m=20.0)
    middle = _candidate("Middle", 20.2, offset_m=60.0)
    far = _candidate("Far", 26.0, offset_m=400.0)

    placed = _place_stops(_day(_derived(20.0)), _discovered(near, middle, far), {"meal": ["food"]})

    assert placed.stops[0]["placement"]["candidates_in_reach"] == 2


def _decided(at_km: float | None, osm_id: int | None, **overrides) -> dict:
    stop = {
        "kind": "attraction",
        "name": "Fort Ostrog",
        "duration_min": 40,
        "at_km": at_km,
        "derived": False,
        "source_ids": ([f"osm-node-{osm_id}"] if osm_id is not None else []) + ["w-sights-1"],
        "notes": "Taken on the sights worker's finding.",
    }
    stop.update(overrides)
    return stop


def test_a_decided_stop_is_placed_by_the_same_arithmetic_and_keeps_its_place():
    """The decision stands; the figures it was made without are now reported."""
    fort = _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction")

    placed = _place_stops(
        _day(_derived(20.0)),
        _discovered(fort),
        {"meal": ["food"]},
        decided=[("plans/visit.json", {"stops": [_decided(30.2, fort.osm_id)]})],
    )

    stop = placed.stops[-1]
    placement = StopPlacement.model_validate(stop["placement"])
    assert placement.placed_by == "decision"
    assert placement.reach_cost_m == pytest.approx(360.0)
    assert placement.within_budget is True
    assert placement.candidates_in_reach is None
    assert stop["duration_min"] == 40
    assert stop["name"] == "Fort Ostrog"
    assert "osm-attraction-1" in stop["source_ids"]


def test_a_decided_stop_over_the_budget_is_reported_and_not_refused():
    """The rider's judgement outranks the weight; the detour is on the wire."""
    far = _candidate("Zamek", 30.0, offset_m=900.0, category="attraction")

    _, issues = place_decided(
        _decided(30.0, far.osm_id), _discovered(far), reach_budget_m=DEFAULT_REACH_BUDGET_M
    )

    codes = [issue.code for issue in issues]
    assert codes == ["decided_stop_beyond_reach_budget"]
    assert issues[0].severity == "warning"


def test_a_decided_stop_naming_no_discovered_place_has_unknown_figures():
    """Unknown is unknown: a place discovery never matched is not a cost of zero."""
    stop = _decided(30.0, None)

    place, issues = place_decided(stop, _discovered(), reach_budget_m=DEFAULT_REACH_BUDGET_M)

    assert place is None
    assert [issue.code for issue in issues] == ["decided_stop_place_not_discovered"]
    placement = StopPlacement.model_validate(stop["placement"])
    assert placement.reach_cost_m is None
    assert placement.weight is None
    assert placement.within_budget is None
    assert placement.unknown is not None


def test_a_decided_stop_takes_the_position_of_the_place_it_names():
    """The one correction the step makes, and the same one a match makes."""
    fort = _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction")
    stop = _decided(28.0, fort.osm_id)

    _, issues = place_decided(stop, _discovered(fort), reach_budget_m=DEFAULT_REACH_BUDGET_M)

    assert stop["at_km"] == pytest.approx(30.2)
    assert stop["placement"]["position_at_km"] == pytest.approx(28.0)
    assert "decided_stop_moved_to_its_place" in [issue.code for issue in issues]


def test_research_is_one_component_of_a_decided_stop_s_weight_too():
    """The same weight at every place a candidate is weighed (D-32)."""
    fort = _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction")
    stop = _decided(30.2, fort.osm_id)

    place_decided(
        stop,
        _discovered(fort),
        reach_budget_m=DEFAULT_REACH_BUDGET_M,
        researched={_reference(fort)},
    )

    assert stop["placement"]["researched"] is True
    assert "researched" in stop["placement"]["weight"]["components"]


def test_every_stop_comes_out_of_one_call_ordered_along_the_route():
    """One call places every stop the day has, whatever placed it."""
    cafe = _candidate("Cafe Ratusz", 20.1, offset_m=100.0)
    fort = _candidate("Fort Ostrog", 10.5, offset_m=120.0, category="attraction")

    placed = _place_stops(
        _day(_derived(20.0)),
        _discovered(cafe, fort),
        {"meal": ["food"]},
        decided=[("plans/visit.json", {"stops": [_decided(10.5, fort.osm_id)]})],
    )

    assert [stop["name"] for stop in placed.stops] == ["Fort Ostrog", "Cafe Ratusz"]
    assert all(stop["placement"] for stop in placed.stops)


def test_a_decided_stop_does_not_claim_a_place_another_stop_took():
    """A decision is not ranked, so the claim rule cannot apply to it."""
    cafe = _candidate("Cafe Ratusz", 20.1, offset_m=100.0)

    placed = _place_stops(
        _day(_derived(20.0)),
        _discovered(cafe),
        {"meal": ["food"]},
        decided=[("plans/visit.json", {"stops": [_decided(20.1, cafe.osm_id, kind="food")]})],
    )

    assert placed.stops[0]["placement"]["placed_by"] in ("rule", "decision")
    assert len(placed.stops) == 2


# --- the hours the run already holds, read at the arrival (D-40) --------------


def _timed_day(after_h: float = 2.0, at_km: float = 20.0, **overrides) -> dict:
    """A day with a start time, so its stops have an hour the rider arrives at."""
    day = {
        "day": 1,
        "start_time": "09:00",
        "riding_start_time": "09:00",
        "stops": [{**_derived(at_km), "after_h": after_h}],
    }
    day.update(overrides)
    return day


def _with_hours(place: Place, value: str) -> Place:
    place.tags["opening_hours"] = value
    return place


def test_an_open_candidate_outranks_one_mapped_shut_at_the_arrival():
    """The slice-6 fault: a midday meal given to a place mapped Mo-Th off.

    Half a weight, not a veto: it decides between candidates of comparable
    cost, which is where the fault happened, and a shut place much nearer than
    anything else still answers the stop.
    """
    shut = _with_hours(
        _candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off; Fr-Sa 16:00-24:00"
    )
    open_further = _candidate("Bar Mleczny", 20.0, offset_m=25.0)

    placed = _place_stops(
        _timed_day(),
        _discovered(shut, open_further),
        {"meal": ["food"]},
        date=dt.date(2026, 11, 5),
    )

    stop = placed.stops[0]
    assert stop["name"] == "Bar Mleczny"
    assert stop["placement"]["hours"]["reading"] == "unknown"
    # The cheaper candidate to reach was the shut one: the weight ordered it
    # behind without touching what either cost.
    assert reach_cost_m(shut, 20.0) < reach_cost_m(open_further, 20.0)


def test_a_mapped_closure_does_not_cost_a_candidate_its_reach():
    """Admissibility stays on the unweighted cost, as for every other weight."""
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")

    placed = _place_stops(
        _timed_day(), _discovered(only), {"meal": ["food"]}, date=dt.date(2026, 11, 5)
    )

    stop = placed.stops[0]
    assert stop["name"] == "Restauracja"
    assert stop["placement"]["hours"]["reading"] == "shut"
    assert "shut_on_arrival" in stop["placement"]["weight"]["components"]
    assert stop["placement"]["weight"]["value"] == pytest.approx(1.0)
    assert [issue.code for issue in placed.issues] == ["stop_place_mapped_shut_on_arrival"]


def test_a_place_with_no_mapped_hours_is_unknown_and_weighs_nothing_either_way():
    """The normal case, and never read as a closure (D-04)."""
    plain = _candidate("Bar Mleczny", 20.1, offset_m=60.0)

    placed = _place_stops(
        _timed_day(), _discovered(plain), {"meal": ["food"]}, date=dt.date(2026, 11, 5)
    )

    hours_record = placed.stops[0]["placement"]["hours"]
    assert hours_record["reading"] == "unknown"
    assert hours_record["opening_hours"] is None
    assert "shut_on_arrival" not in placed.stops[0]["placement"]["weight"]["components"]
    assert placed.issues == []


def test_without_a_date_a_weekday_value_is_unknown_rather_than_guessed():
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")

    placed = _place_stops(_timed_day(), _discovered(only), {"meal": ["food"]})

    assert placed.stops[0]["placement"]["hours"]["reading"] == "unknown"
    assert placed.issues == []


def test_a_day_with_no_start_time_reads_every_candidate_s_hours_as_unknown():
    """An arrival nothing derived is unknown, and so is what the hours say at it."""
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")
    day = _timed_day()
    del day["start_time"]
    del day["riding_start_time"]

    placed = _place_stops(day, _discovered(only), {"meal": ["food"]}, date=dt.date(2026, 11, 5))

    assert placed.stops[0]["placement"]["hours"]["reading"] == "unknown"
    assert placed.stops[0]["placement"]["hours"]["checked_at"] is None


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


def test_an_addition_at_the_same_mark_is_one_break_with_the_stop():
    """At one position they are the same break, so neither delays the other."""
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


def test_a_decided_stop_is_read_against_its_own_arrival_and_still_stands():
    """The decision is the rider's; the contradiction is reported, not applied."""
    fort = _with_hours(
        _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction"),
        "Apr-Oct 09:00-17:00",
    )

    placed = _place_stops(
        _timed_day(),
        _discovered(fort),
        {"meal": ["food"]},
        decided=[("plans/visit.json", {"stops": [_decided(30.2, fort.osm_id, after_h=3.0)]})],
        date=dt.date(2026, 11, 5),
    )

    visit = next(stop for stop in placed.stops if stop["name"] == "Fort Ostrog")
    assert visit["placement"]["hours"]["reading"] == "shut"
    assert "shut_on_arrival" in visit["placement"]["weight"]["components"]
    assert "stop_place_mapped_shut_on_arrival" in [issue.code for issue in placed.issues]
    assert "may be wrong" in visit["notes"]


def test_a_decided_stop_names_its_place_with_an_osm_reference():
    """Where a decision states the join: the pair a Candidate carries (D-37).

    Not in source_ids. A place reference is not a source record, and a plan
    citing one fails source_ids_resolve -- which the slice-6a run met on the
    first real decided stop.
    """
    fort = _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction")
    stop = {
        "kind": "attraction",
        "name": "Fort Ostrog",
        "duration_min": 40,
        "at_km": 30.2,
        "osm_type": fort.osm_type,
        "osm_id": fort.osm_id,
        "source_ids": ["w-sights-1"],
        "notes": "Taken on the sights worker's finding.",
    }

    place, issues = place_decided(stop, _discovered(fort), reach_budget_m=DEFAULT_REACH_BUDGET_M)

    assert place is fort
    assert stop["placement"]["reach_cost_m"] == pytest.approx(360.0)
    assert issues == []


def test_a_decided_stop_s_note_keeps_mapped_hours_apart_from_its_research():
    """Slice 7e run 1: a verified opening sat beside "opening hours are unknown".

    The reading is of the mapped value alone, so the note says so and names the
    research sources it did not read.
    """
    fort = _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction")
    stop = {
        "kind": "attraction",
        "name": "Fort Ostrog",
        "duration_min": 40,
        "at_km": 30.2,
        "osm_type": fort.osm_type,
        "osm_id": fort.osm_id,
        "source_ids": ["w-sights-1"],
    }

    place_decided(
        stop,
        _discovered(fort),
        reach_budget_m=DEFAULT_REACH_BUDGET_M,
        at_time=dt.datetime(2026, 11, 5, 12, 0),
    )

    assert "mapped opening hours are unknown" in stop["notes"]
    assert "w-sights-1" in stop["notes"]
    assert "osm-attraction-1" not in stop["notes"].split("does not read:")[1]


def test_a_decided_stop_s_arrival_counts_the_day_s_earlier_breaks():
    """The slice-6a run measured this: 13:52 for a stop the rider reaches at 14:50."""
    fort = _with_hours(
        _candidate("Katedra", 64.651, offset_m=460.0, category="attraction"),
        "10:00-12:00,15:30-17:45",
    )
    day = {
        "day": 1,
        "riding_start_time": "09:00",
        "stops": [
            {"kind": "rest", "name": "Rest stop", "duration_min": 14.0, "after_h": 1.0},
            {"kind": "meal", "name": "Meal stop", "duration_min": 30.0, "after_h": 2.0},
            {"kind": "rest", "name": "Second rest", "duration_min": 14.0, "after_h": 3.0},
        ],
    }
    stop = _decided(64.651, fort.osm_id, after_h=4.878)

    placed = _place_stops(
        day,
        _discovered(fort),
        {},
        decided=[("plans/visit.json", {"stops": [stop]})],
        date=dt.date(2026, 11, 6),
    )

    visit = placed.decided[0].stop
    assert visit["placement"]["hours"]["checked_at"] == "Fri 2026-11-06 14:50"
    # The riding time alone would have read 13:52 -- the same midday gap, but
    # not the hour the rider is there, and on another value a different answer.
    assert visit["placement"]["hours"]["reading"] == "shut"


# --- a rider's stop: does the place serve its purpose? (slice 7b, D-65) ------------


def _lunch_at(place: Place) -> tuple[str, dict]:
    return (
        "stop-candidates",
        {
            "stops": [
                {
                    "kind": "meal",
                    "name": "Lunch by the lake",
                    "duration_min": 30,
                    "at_km": place.at_km,
                    "osm_type": place.osm_type,
                    "osm_id": place.osm_id,
                }
            ]
        },
    )


def test_a_riders_lunch_at_a_lake_lists_the_places_that_serve_it():
    """Today's run: 'lunch close to Bielawa Lake' named a lake, and the restaurants were found by hand."""
    lake = _candidate("Jezioro", 40.66, offset_m=330.0, category="natural")
    restaurant = _candidate("Przystan", 39.94, offset_m=38.0)
    shop = _candidate("Zabka", 40.1, offset_m=20.0, category="supplies")
    far = _candidate("Elsewhere", 52.0, offset_m=10.0)

    placed = _place_stops(
        _day(),
        _discovered(lake, restaurant, shop, far),
        {"meal": ["food", "supplies"]},
        decided=[_lunch_at(lake)],
        reading_h=0.25,
    )

    (lunch,) = placed.stops
    assert lunch["name"] == "Lunch by the lake"  # the rider's place stands
    assert [option["name"] for option in lunch["alternatives"]] == ["Przystan", "Zabka"]
    assert "within reach of it: 1 food, 1 supplies" in lunch["notes"]
    assert "Elsewhere" not in str(lunch["alternatives"])


def test_a_riders_lunch_at_a_restaurant_adds_nothing():
    restaurant = _candidate("Przystan", 39.94, offset_m=38.0)

    placed = _place_stops(
        _day(),
        _discovered(restaurant),
        {"meal": ["food", "supplies"]},
        decided=[_lunch_at(restaurant)],
        reading_h=0.25,
    )

    assert "alternatives" not in placed.stops[0]


def test_without_a_reading_hour_nothing_is_read():
    lake = _candidate("Jezioro", 40.66, offset_m=330.0, category="natural")

    placed = _place_stops(_day(), _discovered(lake), {"meal": ["food"]}, decided=[_lunch_at(lake)])

    assert "alternatives" not in placed.stops[0]


# --- the cheapest to reach, for a query (query-places) ---------------------------


def test_a_cut_keeps_the_cheapest_to_reach_and_lists_them_along_the_route():
    """Not the first along the route: a cut must not drop one end of a stretch."""
    places = [
        _candidate("Start, far off", 60.0, offset_m=900.0),
        _candidate("Middle", 65.0, offset_m=100.0),
        _candidate("End, by the track", 70.0, offset_m=20.0),
    ]

    kept = cheapest_to_reach(places, 2)

    assert [place.name for place, _ in kept] == ["Middle", "End, by the track"]
    assert [cost for _, cost in kept] == [200.0, 40.0]


def test_from_a_point_the_cost_is_the_one_a_break_is_matched_on():
    near_far_off = _candidate("Near, far off", 48.1, offset_m=700.0)
    on_far_along = _candidate("Further on, by the track", 49.5, offset_m=60.0)

    kept = cheapest_to_reach([near_far_off, on_far_along], 1, at_km=48.0)

    ((place, cost),) = kept
    assert place.name == "Further on, by the track"
    assert cost == pytest.approx(reach_cost_m(on_far_along, 48.0))


def test_a_placed_break_is_counted_where_it_was_placed_before_a_stop_just_past_it():
    """Pass 8b-1 P1-13, `stages-v2`: the rule meal matched at km 39.904 for its 2.00 h mark
    and the rider's lunch at km 39.94 both read 12:14; the lunch is after the meal's 30 min."""
    from gpx_to_trip.schedule import Leg

    legs = [Leg(from_km=float(i), to_km=float(i + 1), ascent_m=0.0) for i in range(80)]
    leg_times = [0.05] * len(legs)  # 20 km/h
    bar = _candidate(None, 39.904, offset_m=30.0)
    lake = _candidate("Przystań. Tu", 39.94, offset_m=38.0)
    day = {
        "day": 1,
        "start_time": "09:00",
        "riding_start_time": "09:00",
        "stops": [{**_derived(40.0), "after_h": 2.0}],
    }
    lunch = {
        "kind": "meal",
        "name": "Przystań. Tu",
        "duration_min": 20,
        "at_km": 39.94,
        "osm_type": lake.osm_type,
        "osm_id": lake.osm_id,
        "derived": False,
        "notes": "The rider's line.",
    }

    placed = place_day_stops(
        day,
        legs,
        leg_times,
        Discovered(places=[bar], radius_m={"food": 1200.0}, source_ids={}),
        {"meal": ["food"]},
        decided=[("stop-candidates", {"stops": [lunch]})],
        reach_budget_m=DEFAULT_REACH_BUDGET_M,
    )

    meal = next(stop for stop in placed.stops if stop.get("at_km") == pytest.approx(39.904))
    rider = placed.decided[0].stop
    # 39.904 km at 20 km/h is 1.995 h of riding; 39.94 km 1.997 h.
    assert meal["arrival"] == "10:59"
    assert rider["arrival"] == "11:29"
