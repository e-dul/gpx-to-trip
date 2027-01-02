"""Tests for §3.1's stops resolved, sightseeing time in an area included (D-55, D-83)."""

from __future__ import annotations

import pytest
from helpers.resolve_helpers import _one, _place, _reading, _request
from pydantic import ValidationError

from gpx_to_trip.models.stop_candidates import (
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.resolve.stops import resolve_stops

# --- the rider's minutes (D-55) -------------------------------------


def test_the_riders_minutes_travel_with_the_candidate_and_an_absent_figure_stays_absent():
    places = [_place("Twierdza Srebrna Góra", 20.0, osm_id=1)]
    line = "two hours at the fortress"
    request = _request(mandatory=["Twierdza Srebrna Góra"], locked=[line])
    readings = [
        _reading("Twierdza Srebrna Góra", name="Twierdza Srebrna Góra"),
        _reading(line, field="locked_decisions", name="Twierdza Srebrna Góra", minutes=120),
    ]
    resolution = _one(readings, places, request=request)

    unstated, stated = resolution.candidates
    assert stated.reading.minutes == 120
    # Unknown is not zero: a line with no figure carries none.
    assert unstated.reading.minutes is None
    dumped = unstated.model_dump(mode="json")
    assert dumped["reading"]["minutes"] is None


def test_a_settlement_is_no_stop_lines_match_until_a_town_line_is_read():
    """D-83: a town in ``name`` is no match; the agent reads it into ``settlement``."""
    places = [_place("Bielawa", 40.0, osm_id=1, category="settlement")]
    outcome = _one([_reading("stop in Bielawa", name="Bielawa")], places).candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered == []


def _sights(count: int) -> list:
    """Named sights 100 m apart along the track from km 10, the second the nearest to it."""
    return [
        _place(f"Sight {i}", 10.0 + i * 0.1, osm_id=i + 1, offset_m=40.0 if i == 1 else 300.0)
        for i in range(count)
    ]


def test_time_in_a_dense_area_is_a_position_at_its_nearest_sight_with_its_figures():
    resolution = _one([_reading("1 h in the old town", dense_area="node/4")], _sights(7))

    outcome = resolution.candidates[0].outcome
    assert (outcome.resolution, outcome.at_km) == ("position", 10.1)
    assert (outcome.area.ref, outcome.area.sights) == ("node/2", 7)
    assert (outcome.area.from_km, outcome.area.to_km) == (10.0, 10.6)


def test_a_ref_in_no_dense_area_is_unresolved_and_says_so():
    resolution = _one([_reading("1 h in the old town", dense_area="node/4")], _sights(5))

    outcome = resolution.candidates[0].outcome
    assert outcome.resolution == "unresolved"
    assert "No dense area of the pass holds node/4" in outcome.reason


def test_a_dense_area_says_where_the_stop_is_alone():
    for part in ({"at_km": 10.0}, {"settlement": "Town"}, {"category": "attraction"}):
        with pytest.raises(ValidationError, match="dense_area says where the stop is"):
            _reading("1 h in the old town", dense_area="node/4", **part)


def _town(**parts) -> StopReading:
    return _reading("1 h of sights after the ride", settlement="Town", minutes=60, **parts)


def _town_sights(count: int = 7) -> list:
    return [*_sights(count), _place("Town", 10.2, osm_id=99, category="settlement")]


def _offered(resolution) -> list:
    return [i for i in resolution.issues if i.code == "stop_without_places"]


def test_sightseeing_time_in_a_town_with_no_place_picked_names_its_first_sights():
    """Run 20270102T082147Z: an hour in Olkusz, nine sights mapped there, showed none."""
    (issue,) = _offered(_one([_town()], _town_sights()))

    assert issue.severity == "info"
    assert issue.detail["dense_area"]["sights"] == 7
    assert [p["ref"] for p in issue.detail["places"]][:2] == ["node/2", "node/1"]
    assert len(issue.detail["places"]) == 5


@pytest.mark.parametrize("name", [None, "The hill of caves"])
def test_time_in_a_dense_area_with_no_place_picked_is_told_too(name):
    """An area with no town is called by a name of its own."""
    assert _offered(_one([_reading("1 h there", dense_area="node/4", name=name)], _town_sights()))


@pytest.mark.parametrize(
    ("parts", "count"),
    [
        ({"places": [{"ref": "node/1", "called": "Sight"}]}, 7),
        ({"kind": "meal"}, 7),
        ({"name": "Window Rock"}, 7),
        ({}, 5),
    ],
    ids=["places picked", "a meal", "a stop named by its subject", "no group of sights"],
)
def test_no_sights_are_offered_where_none_are_owed(parts, count):
    resolution = resolve_stops(
        [reading := _town(**parts)], _request(mandatory=[reading.line]), _town_sights(count)
    )

    assert not _offered(resolution)


def test_a_declined_sight_is_not_among_those_offered():
    reading = _town()
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/2"]

    (issue,) = _offered(resolve_stops([reading], request, _town_sights()))

    assert "node/2" not in {p["ref"] for p in issue.detail["places"]}
    assert issue.detail["dense_area"]["sights"] == 6
