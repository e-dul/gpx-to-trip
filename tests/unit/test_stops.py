"""Tests for the placement step: the position, the reach cost and the weight.

Offline throughout. These were the stop-matching half of test_places.py until
the three criteria became one step (D-40).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import replace

import pytest

from gpx_to_trip.clock import add_hours
from gpx_to_trip.models import PlannedStop, StopPlacement
from gpx_to_trip.places import CATEGORIES, Place
from gpx_to_trip.schedule import Leg, ride_position
from gpx_to_trip.stops import (
    BACKUPS_PER_STRETCH,
    Discovered,
    StopPosition,
    arrival_times,
    cheapest_to_reach,
    day_backups,
    detour_min,
    discovered_places,
    match_stops,
    place_day_stops,
    place_decided,
    supplies_gaps,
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


def _at(km: float, kind: str = "meal", minutes: float = 30.0, **kwargs) -> StopPosition:
    """A rule-placed stop of ``minutes``; its window is a quarter hour either side at 16 km/h."""
    return StopPosition(
        index=kwargs.pop("index", 0), kind=kind, at_km=km, minutes=minutes, **kwargs
    )


def test_a_stop_takes_a_place_in_its_window_whose_detour_fits():
    matches = match_stops(
        [_at(21.867)],
        [_candidate("Dom pod twierdza", 21.887, offset_m=170.0)],
        {"meal": ["food"]},
    )

    assert matches[0].place is not None
    assert matches[0].place.name == "Dom pod twierdza"
    assert matches[0].delta_km == pytest.approx(0.02)
    assert matches[0].detour_min == pytest.approx(detour_min(matches[0].place, 16.0))


def test_the_detour_is_twice_the_offset_at_the_speed():
    """Out and back, a straight line, so a lower bound (D-86)."""
    place = _candidate("Zamek", 10.0, offset_m=1000.0)
    assert detour_min(place, 20.0) == pytest.approx(6.0)
    assert detour_min(place, 16.0) == pytest.approx(7.5)


def test_a_stop_with_nothing_in_its_window_stays_a_position():
    """The stop is never moved further to reach a place: that is the point."""
    matches = match_stops([_at(21.867)], [_candidate("Cafe", 30.0)], {"meal": ["food"]})

    assert matches[0].place is None
    assert matches[0].delta_km is None
    assert matches[0].beyond == ()
    # Still reported, because "the nearest is 8 km on" is actionable.
    assert [place.name for place in matches[0].nearest] == ["Cafe"]


def test_a_detour_longer_than_the_break_is_offered_not_placed():
    """A 5-minute break is not sent on a 7-minute ride out and back (D-86)."""
    viewpoint = _candidate("Platforma widokowa", 36.45, offset_m=915.0, category="attraction")

    short = match_stops([_at(36.32, "rest", 5.0)], [viewpoint], {"rest": ["attraction"]})
    long = match_stops([_at(36.32, "rest", 15.0)], [viewpoint], {"rest": ["attraction"]})

    assert short[0].place is None
    assert short[0].beyond == (viewpoint,)
    assert long[0].place is viewpoint  # the same place, for a stop that holds its detour


def test_a_better_place_past_the_bound_is_offered_beside_the_one_placed():
    castle = _candidate("Zamek", 20.2, offset_m=1500.0, category="attraction")
    bench = _candidate(None, 20.1, offset_m=20.0, category="rest")

    matches = match_stops(
        [_at(20.0, "rest", 5.0)], [castle, bench], {"rest": ["rest", "attraction"]}
    )

    assert matches[0].place is bench
    assert matches[0].beyond == (castle,)


def test_the_order_is_the_weight_then_the_smaller_detour():
    """A named place outranks an unnamed one nearer the track (D-32, D-86)."""
    unnamed_right_here = _candidate(None, 10.0, offset_m=10.0)
    named_further_on = _candidate("Cafe Przelecz", 10.3, offset_m=60.0)
    nearer_named = _candidate("Bar", 10.6, offset_m=30.0)

    first = match_stops(
        [_at(10.0, "rest", 10.0)], [unnamed_right_here, named_further_on], {"rest": ["food"]}
    )
    tie = match_stops(
        [_at(10.0, "rest", 10.0)], [named_further_on, nearer_named], {"rest": ["food"]}
    )

    assert first[0].place is named_further_on
    assert tie[0].place is nearer_named


def test_a_candidate_further_along_inside_the_window_costs_nothing_for_it():
    """The town a run on route 1 threw away: 2 km on, and nearer the track."""
    bielawa = _candidate("Bielawa Frankowskiego", 38.38, offset_m=14.0, category="rest")

    matches = match_stops([_at(36.32, "rest", 10.0)], [bielawa], {"rest": ["rest"]})

    assert matches[0].place is bielawa


def test_the_window_bounds_how_far_along_a_stop_may_settle():
    """A quarter hour of riding either side of the mark (A-18, D-86)."""
    window = (18.0, 22.0)
    just_inside = _candidate("Bar", 21.9, offset_m=0.0)
    just_outside = _candidate("Cafe", 22.1, offset_m=0.0)

    out = match_stops([_at(20.0, window=window)], [just_outside], {"meal": ["food"]})
    inside = match_stops([_at(20.0, window=window)], [just_inside], {"meal": ["food"]})

    assert out[0].place is None and out[0].beyond == ()
    assert inside[0].place is just_inside


def test_one_place_answers_one_stop():
    """Two breaks near one cafe do not both become it."""
    cafe = _candidate("Cafe", 21.9)
    matches = match_stops(
        [_at(21.8, index=0), _at(22.0, index=1)],
        [cafe],
        {"meal": ["food"]},
    )

    assert matches[0].place is cafe
    assert matches[1].place is None
    assert matches[1].taken_elsewhere is cafe


def test_a_stop_kind_with_no_target_categories_matches_nothing():
    """Water is not a match target, so a kind mapped to nothing stays a position."""
    matches = match_stops(
        [_at(21.9, "other")],
        [_candidate("Tap", 21.9, category="water")],
        {"meal": ["food"]},
    )

    assert matches[0].place is None
    assert matches[0].categories == ()


def test_matching_is_deterministic_for_identical_candidates():
    """Two places alike in every ranked term still order the same way each run."""
    pool = [_candidate("Cafe", 21.9, offset_m=50.0), _candidate("Cafe", 21.9, offset_m=50.0)]
    stop = [_at(21.9)]

    first = match_stops(stop, pool, {"meal": ["food"]})[0].place
    second = match_stops(stop, list(reversed(pool)), {"meal": ["food"]})[0].place

    assert first is not None and second is not None
    assert first.key == second.key


def test_the_roofed_place_wins_on_its_weight():
    """The route-1 case: two rest places a few metres apart; the shelter is the better stop."""
    shelter = _candidate(None, 10.536, offset_m=47.1, category="rest")
    shelter.tags["amenity"] = "shelter"
    picnic = _candidate(None, 10.536, offset_m=43.2, category="rest")
    picnic.tags["tourism"] = "picnic_site"

    matches = match_stops([_at(10.88, "rest", 10.0)], [shelter, picnic], {"rest": ["rest"]})

    assert matches[0].place is shelter
    assert matches[0].weight is not None
    assert matches[0].weight.components == ("roofed",)


def test_a_weight_orders_candidates_and_does_not_widen_the_window():
    far_but_sheltered = _candidate("Shelter", 26.0, offset_m=0.0, category="rest")
    far_but_sheltered.tags["shelter"] = "yes"

    matches = match_stops([_at(20.0, "rest", 10.0)], [far_but_sheltered], {"rest": ["rest"]})

    assert matches[0].place is None


# --- research as a weight component (D-32) -----------------------------------


def _reference(place: Place) -> tuple[str, int]:
    return (place.osm_type, place.osm_id)


def test_research_orders_two_candidates_in_the_window():
    """Both in the window; the one the run researched answers the stop."""
    researched = _candidate("Cafe Ratusz", 20.3, offset_m=200.0)
    plain = _candidate("Bar Mleczny", 20.2, offset_m=190.0)

    matches = match_stops(
        [_at(20.0)],
        [researched, plain],
        {"meal": ["food"]},
        researched={_reference(researched)},
    )

    assert matches[0].place is researched
    assert matches[0].researched is True
    assert matches[0].weight is not None
    assert "researched" in matches[0].weight.components


def test_research_does_not_shorten_a_detour():
    """A researched cafe 1.5 km off is still 11 minutes out and back for a 5-minute stop."""
    far = _candidate("Cafe Ratusz", 20.5, offset_m=1500.0)

    matches = match_stops(
        [_at(20.0, minutes=5.0)], [far], {"meal": ["food"]}, researched={_reference(far)}
    )

    assert matches[0].place is None
    assert matches[0].beyond == (far,)


def test_an_unresearched_match_carries_no_research_component():
    plain = _candidate("Bar Mleczny", 20.1, offset_m=100.0)

    matches = match_stops(
        [_at(20.0)],
        [plain],
        {"meal": ["food"]},
        researched={("node", 999999)},
    )

    assert matches[0].place is plain
    assert matches[0].researched is False
    assert matches[0].weight is not None
    assert matches[0].weight.components == ("eats", "named")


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


def test_a_matched_stop_records_the_detour_the_weight_and_its_components():
    """The criteria as figures, so the plan never has to be recomputed (D-40, D-86)."""
    cafe = _candidate("Cafe Ratusz", 20.1, offset_m=100.0)
    cafe.tags["website"] = "http://x"

    placed = _place_stops(_day(_derived(20.0)), _discovered(cafe), {"meal": ["food"]})

    placement = StopPlacement.model_validate(placed.stops[0]["placement"])
    assert placement.placed_by == "effort"
    assert placement.position_at_km == pytest.approx(20.0)
    assert placed.stops[0]["detour_min"] == round(detour_min(cafe, 16.0), 1)
    assert placement.within_stop_time is True
    assert placement.weight is not None
    assert placement.weight.components == ["eats", "named", "contactable"]
    assert placement.candidates_in_reach == 1
    assert placement.researched is False


def test_a_stop_that_stayed_a_position_carries_a_search_and_a_placement_without_a_place():
    """Which rule placed it is known (D-85); a detour to a place nothing took is not."""
    far = _candidate("Cafe", 26.0, offset_m=400.0)

    placed = _place_stops(_day(_derived(20.0)), _discovered(far), {"meal": ["food"]})

    placement = placed.stops[0]["placement"]
    assert placement["placed_by"] == "effort"
    assert placement["within_stop_time"] is None and placement["weight"] is None
    assert placed.stops[0].get("detour_min") is None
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
    assert stop["detour_min"] == pytest.approx(detour_min(fort, 16.0), abs=0.05)
    assert placement.within_stop_time is True
    assert placement.candidates_in_reach is None
    assert stop["duration_min"] == 40
    assert stop["name"] == "Fort Ostrog"
    assert "osm-attraction-1" in stop["source_ids"]


def test_a_decided_stops_detour_longer_than_its_minutes_is_reported_and_not_refused():
    """The rider's judgement outranks the weight; the detour is on the wire (D-86)."""
    far = _candidate("Zamek", 30.0, offset_m=900.0, category="attraction")
    stop = _decided(30.0, far.osm_id, duration_min=5)

    _, issues = place_decided(stop, _discovered(far))

    assert [issue.code for issue in issues] == ["detour_exceeds_stop_time"]
    assert issues[0].severity == "warning"
    assert issues[0].detail["detour_min"] == pytest.approx(6.8, abs=0.05)
    assert issues[0].detail["minutes"] == 5
    assert stop["placement"]["within_stop_time"] is False
    assert stop["at_km"] == pytest.approx(30.0)  # the decision stands


def test_no_bound_applies_along_the_route_to_a_stop_the_rider_named():
    far_along = _candidate("Zamek", 45.0, offset_m=100.0, category="attraction")
    stop = _decided(30.0, far_along.osm_id)

    _, issues = place_decided(stop, _discovered(far_along))

    assert "detour_exceeds_stop_time" not in [issue.code for issue in issues]


def test_a_decided_stop_naming_no_discovered_place_has_unknown_figures():
    """Unknown is unknown: a place discovery never matched is not a cost of zero."""
    stop = _decided(30.0, 999)

    place, issues = place_decided(stop, _discovered())

    assert place is None
    assert [issue.code for issue in issues] == ["decided_stop_place_not_discovered"]
    placement = StopPlacement.model_validate(stop["placement"])
    assert stop.get("detour_min") is None
    assert placement.weight is None
    assert placement.within_stop_time is None
    assert placement.unknown is not None


def test_a_position_naming_no_place_raises_no_reading():
    """Bardo and Świdnica, town walks at the route's ends, read it on every proposal."""
    stop = _decided(64.651, None, name="Świdnica", source_ids=["osm-settlement-1"])

    place, issues = place_decided(stop, _discovered())

    assert (place, issues) == (None, [])
    assert StopPlacement.model_validate(stop["placement"]).unknown is not None


def test_a_decided_stop_takes_the_position_of_the_place_it_names():
    """The one correction the step makes, and the same one a match makes."""
    fort = _candidate("Fort Ostrog", 30.2, offset_m=180.0, category="attraction")
    stop = _decided(28.0, fort.osm_id)

    _, issues = place_decided(stop, _discovered(fort))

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

    assert placed.stops[0]["placement"]["placed_by"] in ("effort", "decision")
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
    """A recorded fault: a midday meal given to a place mapped Mo-Th off.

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
    # The nearer candidate to the track was the shut one: the weight ordered it
    # behind without touching its detour.
    assert shut.offset_m < open_further.offset_m


def test_a_mapped_closure_does_not_cost_a_candidate_its_reach():
    """A weight orders what is in the window and decides no admission, as for every other."""
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")

    placed = _place_stops(
        _timed_day(), _discovered(only), {"meal": ["food"]}, date=dt.date(2026, 11, 5)
    )

    stop = placed.stops[0]
    assert stop["name"] == "Restauracja"
    assert stop["placement"]["hours"]["reading"] == "shut"
    assert "shut_on_arrival" in stop["placement"]["weight"]["components"]
    # 1 + eats 1.0 + named 0.5 - shut 0.5, for a meal (A-19).
    assert stop["placement"]["weight"]["value"] == pytest.approx(2.0)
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


def test_an_addition_at_the_same_mark_comes_after_the_break():
    """D-39: at one position the break is first, so the addition does not delay it."""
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
    citing one fails source_ids_resolve -- which a run on route 1 met on the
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

    place, issues = place_decided(stop, _discovered(fort))

    assert place is fort
    assert stop["detour_min"] == pytest.approx(detour_min(fort, 16.0), abs=0.05)
    assert issues == []


def test_a_decided_stop_s_note_keeps_mapped_hours_apart_from_its_research():
    """A recorded run: a verified opening sat beside "opening hours are unknown".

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
        at_time=dt.datetime(2026, 11, 5, 12, 0),
    )

    assert "mapped opening hours are unknown" in stop["notes"]
    assert "w-sights-1" in stop["notes"]
    assert "osm-attraction-1" not in stop["notes"].split("does not read:")[1]


def test_a_decided_stop_s_arrival_counts_the_day_s_earlier_breaks():
    """A recorded run measured this: 13:52 for a stop the rider reaches at 14:50."""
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


# --- a rider's stop: does the place serve its purpose? (D-65) ------------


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
    assert "in the window around it: 1 food, 1 supplies" in lunch["notes"]
    assert "Elsewhere" not in str(lunch["alternatives"])


def test_an_unnamed_place_is_counted_and_never_offered():
    """A rest at Przełęcz Wilcza was offered an unnamed viewpoint, stone and manor."""
    lake = _candidate("Jezioro", 40.66, offset_m=330.0, category="natural")
    unnamed = _candidate(None, 40.0, offset_m=5.0)
    restaurant = _candidate("Przystan", 39.94, offset_m=38.0)

    placed = _place_stops(
        _day(),
        _discovered(lake, unnamed, restaurant),
        {"meal": ["food"]},
        decided=[_lunch_at(lake)],
        reading_h=0.25,
    )

    (lunch,) = placed.stops
    assert [option["name"] for option in lunch["alternatives"]] == ["Przystan"]
    assert "in the window around it: 2 food" in lunch["notes"]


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
    assert [round(detour, 2) for _, detour in kept] == [0.75, 0.15]  # minutes at 16 km/h


def test_from_a_point_the_smaller_detour_comes_first_then_the_nearer():
    near_far_off = _candidate("Near, far off", 48.1, offset_m=700.0)
    on_far_along = _candidate("Further on, by the track", 49.5, offset_m=60.0)

    kept = cheapest_to_reach([near_far_off, on_far_along], 1, at_km=48.0)

    ((place, detour),) = kept
    assert place.name == "Further on, by the track"
    assert detour == pytest.approx(detour_min(on_far_along, 16.0))


def test_a_placed_break_is_counted_where_it_was_placed_before_a_stop_just_past_it():
    """A recorded run, `stages-v2`: the rule meal matched at km 39.904 for its 2.00 h mark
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
    )

    meal = next(stop for stop in placed.stops if stop.get("at_km") == pytest.approx(39.904))
    rider = placed.decided[0].stop
    # 39.904 km at 20 km/h is 1.995 h of riding; 39.94 km 1.997 h.
    assert meal["arrival"] == "10:59"
    assert rider["arrival"] == "11:29"


# --- backups between stops (D-88, A-20) ---------------------------


def _shop(at_km: float, osm_id: int, offset_m: float = 100.0, category: str = "supplies") -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category=category,
        name=f"Shop {osm_id}",
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags={"shop": "convenience"} if category == "supplies" else {"amenity": "cafe"},
    )


def _services(*places: Place) -> Discovered:
    return Discovered(
        places=list(places), radius_m={"supplies": 1500.0, "food": 1200.0}, source_ids={}
    )


def test_backups_cut_the_day_at_its_stops_and_leave_the_stops_own_places_out():
    meal = PlannedStop(
        name="Shop 2",
        kind="meal",
        at_km=30.0,
        placement=StopPlacement(placed_by="effort", place_ref="node/2"),
    )
    discovered = _services(
        _shop(10.0, 1),
        _shop(30.0, 2, category="food"),
        _shop(45.0, 3, offset_m=400.0),
        _shop(46.0, 4, offset_m=50.0, category="food"),
    )

    stretches = day_backups([meal], discovered, 0.0, 60.0, speed_kmh=20.0)

    assert [(s.from_km, s.to_km, s.found) for s in stretches] == [(0.0, 30.0, 1), (30.0, 60.0, 2)]
    # By detour: the café 50 m off before the shop 400 m off.
    assert [p.osm_id for p in stretches[1].places] == [4, 3]
    assert stretches[1].places[0].detour_min == 0.3
    assert stretches[1].places[0].delta_km == 16.0


def test_backups_are_capped_and_count_what_the_cap_left_out():
    discovered = _services(*(_shop(10.0 + i, i + 1, offset_m=100.0 + i) for i in range(5)))

    (stretch,) = day_backups([], discovered, 0.0, 60.0)

    assert stretch.found == 5
    assert len(stretch.places) == BACKUPS_PER_STRETCH
    assert [p.osm_id for p in stretch.places] == [1, 2, 3]


def test_one_object_in_both_categories_is_one_backup():
    shop, cafe = _shop(10.0, 7), _shop(10.0, 7, category="food")

    (stretch,) = day_backups([], _services(shop, cafe), 0.0, 60.0)

    assert stretch.found == 1


def test_a_stop_at_the_days_end_makes_no_empty_stretch():
    end = PlannedStop(name="Done", kind="rest", at_km=60.0)

    stretches = day_backups([end], _services(_shop(10.0, 1)), 0.0, 60.0)

    assert [(s.from_km, s.to_km) for s in stretches] == [(0.0, 60.0)]


def test_a_supplies_gap_is_read_between_shops_and_unknown_where_none_was_searched():
    discovered = _services(_shop(10.0, 1), _shop(45.0, 2), _shop(20.0, 3, category="food"))

    assert supplies_gaps(discovered, 0.0, 60.0, longer_than_km=20.0) == [(10.0, 45.0)]
    assert supplies_gaps(discovered, 0.0, 60.0, longer_than_km=35.0) == []
    unsearched = Discovered(places=[], radius_m={"food": 1200.0}, source_ids={})
    assert supplies_gaps(unsearched, 0.0, 60.0, longer_than_km=20.0) is None


# --- stops taken one after another (D-39) ------------------------------------


def _sixty_km_day(*visits: tuple[str, float, float], stops=(), start="09:00"):
    """The day and the decided stops as ``stages`` hands them over, at 15 km/h."""
    legs = [Leg(float(km), float(km + 1), 0.0) for km in range(60)]
    times = [1 / 15.0] * 60
    additions = [
        {"name": name, "minutes": minutes, "at_km": km, "position": ride_position(km, 0.0, 60.0)}
        for name, km, minutes in visits
    ]
    before = sum(a["minutes"] for a in additions if a["position"] == "before_ride")
    day = {
        "start_time": start,
        "riding_start_time": add_hours(dt.time.fromisoformat(start), before / 60.0)[0].isoformat(
            timespec="minutes"
        ),
        "stops": list(stops),
        "stop_additions": additions,
    }
    entries = [{"name": n, "at_km": km, "duration_min": m} for n, km, m in visits]
    return day, legs, times, [("stop-candidates", {"stops": entries})]


def _minutes_of(clock: str) -> int:
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


@pytest.mark.parametrize("how", ["matched", "settled"])
@pytest.mark.parametrize("km", [10.0, 20.0, 30.0, 40.0])
def test_a_break_on_a_riders_stop_comes_first_whatever_its_mark_rounds_to(km, how):
    """They shared an arrival where ``after_h`` rounded up, at km 10 and 40."""
    shelter = _candidate("Wiata", km, offset_m=0.0, category="rest")
    mark_km = km - 1.0
    rule = {
        "kind": "rest",
        "name": "Rest stop",
        "duration_min": 10.0,
        "at_km": mark_km,
        "after_h": mark_km / 15.0,
    }
    day, legs, times, decided = _sixty_km_day(("Fort", km, 20.0), stops=[rule])

    placed = place_day_stops(
        day,
        legs,
        times,
        _discovered(shelter),
        {"rest": ["rest"]},
        decided,
        speed_kmh=15.0,
        settle={0: shelter} if how == "settled" else None,
    )

    rest, fort = placed.stops
    assert (rest["name"], fort["name"]) == ("Wiata", "Fort")
    assert _minutes_of(fort["arrival"]) - _minutes_of(rest["arrival"]) == pytest.approx(10, abs=1)
    # No stop counts its own minutes: the break is there when the riding is.
    assert _minutes_of(rest["arrival"]) == pytest.approx(9 * 60 + km * 4, abs=1)


def test_two_rider_stops_at_one_position_follow_each_other_in_their_order():
    day, legs, times, decided = _sixty_km_day(("Fort", 30.0, 25.0), ("Cafe", 30.0, 15.0))

    placed = place_day_stops(day, legs, times, _discovered(), {}, decided)

    assert [(s["name"], s["arrival"]) for s in placed.stops] == [
        ("Fort", "11:00"),
        ("Cafe", "11:25"),
    ]


def test_visits_before_the_ride_keep_the_lines_order_with_rising_arrivals():
    """Listed at km 0.08 then 0.0, they printed 09:30 above 09:00."""
    day, legs, times, decided = _sixty_km_day(("Rynek", 0.08, 30.0), ("Bakery", 0.0, 10.0))

    placed = place_day_stops(day, legs, times, _discovered(), {}, decided)

    assert [(s["name"], s["arrival"]) for s in placed.stops] == [
        ("Rynek", "09:00"),
        ("Bakery", "09:30"),
    ]


@pytest.mark.parametrize("kms", [(59.92, 59.99), (59.99, 59.92)])
def test_visits_after_the_ride_follow_each_other_in_the_lines_order(kms):
    day, legs, times, decided = _sixty_km_day(
        ("Fort", 30.0, 20.0), ("Walk", kms[0], 90.0), ("Shop", kms[1], 10.0)
    )

    placed = place_day_stops(day, legs, times, _discovered(), {}, decided)

    fort, walk, shop = placed.stops
    assert (fort["name"], walk["name"], shop["name"]) == ("Fort", "Walk", "Shop")
    # Four hours of riding and the fort's 20 minutes; then the walk's 90.
    assert _minutes_of(walk["arrival"]) == pytest.approx(13 * 60 + 20, abs=1)
    assert _minutes_of(shop["arrival"]) - _minutes_of(walk["arrival"]) == pytest.approx(90, abs=1)


def test_a_shop_after_a_walk_reads_its_hours_after_the_walk():
    """A recorded run: both at 14:09, and a shop closing at 15:00 read open."""
    shop = _with_hours(_candidate("Zabka", 59.99, category="supplies"), "Mo-Su 06:00-13:30")
    day, legs, times, decided = _sixty_km_day(("Walk", 59.95, 90.0), ("Zabka", 59.99, 5.0))
    decided[0][1]["stops"][1].update(osm_type=shop.osm_type, osm_id=shop.osm_id)

    placed = place_day_stops(
        day, legs, times, _discovered(shop), {}, decided, date=dt.date(2026, 11, 20)
    )

    assert placed.stops[-1]["placement"]["hours"]["reading"] == "shut"
    assert "stop_place_mapped_shut_on_arrival" in {issue.code for issue in placed.issues}


def test_an_after_ride_visit_counts_the_detour_of_the_one_before_it():
    """The rows, the arrivals and the detours are in one order."""
    far = _candidate("Muzeum", 59.99, offset_m=1600.0, category="attraction")
    day, legs, times, decided = _sixty_km_day(("Muzeum", 59.99, 30.0), ("Rynek", 59.92, 10.0))
    decided[0][1]["stops"][0].update(osm_type=far.osm_type, osm_id=far.osm_id)

    placed = place_day_stops(day, legs, times, _discovered(far), {}, decided, speed_kmh=16.0)

    museum, square = placed.stops
    assert (museum["name"], square["name"]) == ("Muzeum", "Rynek")
    # 30 minutes there and the 12 out to it and back.
    assert _minutes_of(square["arrival"]) - _minutes_of(museum["arrival"]) == pytest.approx(
        42, abs=1
    )


def test_a_failed_category_is_not_a_searched_one():
    """D-84: a failure read as searched with none found (D-04)."""
    document = {
        "places": [],
        "categories": {
            "rest": {"radius_m": 400.0, "status": "failed"},
            "food": {"radius_m": 1200.0, "status": "ok"},
            "water": {"radius_m": 400.0, "status": "not_searched"},
        },
    }
    discovered = discovered_places(document, [])
    day = _day(_derived(20.0, kind="rest"))

    placed = _place_stops(day, discovered, {"rest": ["rest", "food", "water"]})

    search = placed.stops[0]["search"]
    assert search["categories"] == ["food"]
    assert search["not_searched"] == ["rest", "water"]
    notes = placed.stops[0]["notes"]
    assert "Not searched in this run: water" in notes
    assert "failed in this run for rest" in notes


def test_a_break_with_only_a_failed_category_claims_no_search():
    discovered = discovered_places(
        {"places": [], "categories": {"rest": {"radius_m": 400.0, "status": "failed"}}}, []
    )

    placed = _place_stops(_day(_derived(20.0, kind="rest")), discovered, {"rest": ["rest"]})

    assert placed.stops[0]["search"]["categories"] == []
    assert "was answered in this run" in placed.stops[0]["notes"]
    assert "failed in this run for rest" in placed.stops[0]["notes"]


def test_a_decline_keeps_what_failed():
    bar = _candidate("Bar", 20.1)
    discovered = replace(_discovered(bar), failed=frozenset({"rest"}))

    placed = _place_stops(
        _day(_derived(20.0)),
        discovered,
        {"meal": ["food", "rest"]},
        exclude={(bar.osm_type, bar.osm_id)},
    )

    assert "failed in this run for rest" in placed.stops[0]["notes"]
