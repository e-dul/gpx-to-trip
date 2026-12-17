"""Tests for a stop a decision placed: it keeps its place, its figures reported (D-40)."""

from __future__ import annotations

import datetime as dt

import pytest
from helpers.place_helpers import _candidate, _reference
from helpers.stop_helpers import (
    _day,
    _decided,
    _derived,
    _discovered,
    _place_stops,
    _timed_day,
    _with_hours,
)

from gpx_to_trip.models.stops import StopPlacement
from gpx_to_trip.reach import detour_min
from gpx_to_trip.stops.decided import place_decided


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
    # 14:50 over the breaks, and half the 3.5-minute ride out to it (D-86).
    assert visit["placement"]["hours"]["checked_at"] == "Fri 2026-11-06 14:52"
    # The riding time alone would have read 13:52 -- the same midday gap, but
    # not the hour the rider is there, and on another value a different answer.
    assert visit["placement"]["hours"]["reading"] == "shut"
