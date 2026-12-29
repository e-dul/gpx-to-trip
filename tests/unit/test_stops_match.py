"""Tests for matching a rule-placed stop to a place in its window (D-25, D-86, D-87)."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _candidate, _reference
from helpers.stop_helpers import _day, _derived, _discovered, _place_stops

from gpx_to_trip.models.stops import StopPlacement
from gpx_to_trip.reach import detour_min
from gpx_to_trip.stops.match import match_detour_min, match_issues, match_stops, match_weight
from gpx_to_trip.types.stops import StopPosition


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
    assert match_detour_min(matches[0]) == pytest.approx(detour_min(matches[0].place, 16.0))


def test_a_stop_with_nothing_in_its_window_stays_a_position():
    """The stop is never moved further to reach a place: that is the point."""
    matches = match_stops([_at(21.867)], [_candidate("Cafe", 30.0)], {"meal": ["food"]})

    assert matches[0].place is None
    assert matches[0].delta_km is None
    assert matches[0].beyond == ()
    # Still reported, because "the nearest is 8 km on" is actionable.
    assert [place.name for place in matches[0].nearest] == ["Cafe"]


def test_a_stop_left_a_position_is_said_with_what_it_searched():
    """Said as info, with the categories searched and how many places lie beyond reach."""
    viewpoint = _candidate("Platforma widokowa", 36.45, offset_m=915.0, category="attraction")
    empty = match_stops([_at(21.867)], [_candidate("Cafe", 30.0)], {"meal": ["food"]})
    beyond = match_stops([_at(36.32, "rest", 5.0)], [viewpoint], {"rest": ["attraction"]})

    (nothing,) = match_issues(empty)
    (offered,) = match_issues(beyond)

    assert (nothing.code, nothing.severity) == ("stop_has_no_place_in_reach", "info")
    assert nothing.detail["categories"] == ["food"] and nothing.detail["offered"] == 0
    assert nothing.message.endswith("was found there.")
    assert offered.detail["offered"] == 1
    assert "1 better place(s) are offered" in offered.message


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
    assert match_weight(matches[0]) is not None
    assert match_weight(matches[0]).components == ("roofed",)


def test_a_weight_orders_candidates_and_does_not_widen_the_window():
    far_but_sheltered = _candidate("Shelter", 26.0, offset_m=0.0, category="rest")
    far_but_sheltered.tags["shelter"] = "yes"

    matches = match_stops([_at(20.0, "rest", 10.0)], [far_but_sheltered], {"rest": ["rest"]})

    assert matches[0].place is None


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
    assert match_weight(matches[0]) is not None
    assert "researched" in match_weight(matches[0]).components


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
    assert match_weight(matches[0]) is not None
    assert match_weight(matches[0]).components == ("eats", "named")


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
