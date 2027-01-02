"""Tests for §3.1's structural checks (D-55)."""

from __future__ import annotations

import pytest
from helpers.resolve_helpers import _codes, _one, _place, _reading, _request

from gpx_to_trip.models.stop_candidates import (
    StopReading,
    StopReadings,
)
from gpx_to_trip.resolve.checks import minutes_source_issues
from gpx_to_trip.resolve.stops import resolve_stops


def test_a_line_naming_a_place_the_request_declines_is_refused():
    """A recorded run: the request says both stop there and not there."""
    places = [_place("Zamek Grodno", 38.0, osm_id=1)]
    reading = _reading("Zamek Grodno", name="Zamek Grodno")
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/1"]

    resolution = resolve_stops([reading], request, places)

    assert resolution.refused
    assert resolution.candidates == []
    assert _codes(resolution) == {"stop_line_names_declined_place"}


# --- the structural checks ------------------------------------------------------


def test_a_reading_of_a_line_the_request_does_not_hold_is_refused_and_lists_the_lines():
    request = _request(mandatory=["Zamek Grodno"])
    resolution = resolve_stops([_reading("Grodno castle", name="Zamek Grodno")], request, [])
    assert resolution.refused
    assert resolution.candidates == []
    issue = next(i for i in resolution.issues if i.code == "stop_line_not_in_request")
    assert issue.detail["lines"] == ["Zamek Grodno"]
    assert "'Zamek Grodno'" in issue.message


def test_a_mandatory_line_with_no_reading_is_refused_and_a_locked_one_is_not():
    request = _request(
        mandatory=["Zamek Grodno", "somewhere scenic for coffee"],
        locked=["start at 8:00", "two hours at the fortress"],
    )
    readings = [
        _reading("Zamek Grodno", name="Zamek Grodno"),
        _reading("two hours at the fortress", field="locked_decisions", name="Twierdza"),
    ]
    resolution = resolve_stops(readings, request, [])
    assert _codes(resolution) == {"mandatory_stop_unread"}
    assert resolution.issues[0].detail["line"] == "somewhere scenic for coffee"

    fixed = resolve_stops([*readings, _reading("somewhere scenic for coffee")], request, [])
    assert not fixed.refused
    # In the request's order, mandatory lines first.
    assert [c.reading.line for c in fixed.candidates] == [
        "Zamek Grodno",
        "somewhere scenic for coffee",
        "two hours at the fortress",
    ]


def test_two_lines_on_one_place_is_a_warning():
    places = [_place("Bielawa Rynek", 40.0, osm_id=1)]
    request = _request(mandatory=["lunch at Bielawa Rynek", "see Bielawa Rynek"])
    resolution = _one(
        [
            _reading("lunch at Bielawa Rynek", name="Bielawa Rynek"),
            _reading("see Bielawa Rynek", name="Bielawa Rynek"),
        ],
        places,
        request=request,
    )
    assert _codes(resolution) == {"stops_share_place"}


def test_a_request_with_no_stop_lines_resolves_to_nothing_without_refusing():
    resolution = resolve_stops([], _request(), [])
    assert not resolution.refused
    assert resolution.candidates == []


def test_a_newer_request_version_is_a_warning():
    resolution = _one([], [], request=_request(), newer_request="input/request-record-v2.json")
    assert _codes(resolution) == {"request_superseded"}


def test_sourced_minutes_must_cite_a_source_the_run_holds():
    reading = _reading("Fort, 40 min", minutes=40, minutes_source_ids=["w-1", "osm-food-1"])

    (issue,) = minutes_source_issues([reading], held={"osm-food-1"})

    assert issue.code == "minutes_source_not_recorded"
    assert issue.detail["readings"] == [{"line": "Fort, 40 min", "source_ids": ["w-1"]}]
    assert minutes_source_issues([reading], held={"w-1", "osm-food-1"}) == []


def test_an_off_ride_item_names_its_day_and_the_trip_has_it():
    """D-107: the day of an item off the ride is the planner's reading; the run cannot
    infer it, so a reading with none is refused, as is a day the trip does not have."""
    line = "Góra Zborów after the ride, 20 min"
    places = [_place("Góra Zborów", 68.2, osm_id=7)]
    request = _request(mandatory=[line]).model_copy(update={"days": 3})

    unread = resolve_stops([_reading(line, day_part="after_ride")], request, places)
    assert unread.refused and _codes(unread) == {"off_ride_stop_without_day"}

    past = resolve_stops([_reading(line, day_part="after_ride", day=4)], request, places)
    assert past.refused and _codes(past) == {"off_ride_stop_past_last_day"}

    (read,) = _one([_reading(line, day_part="after_ride", day=1)], places, request).candidates
    assert (read.reading.day_part, read.reading.day) == ("after_ride", 1)


def test_a_day_is_read_only_beside_an_off_ride_part():
    """A stop on the ride is the day whose riding passes it (D-107); a pin has no kind."""
    with pytest.raises(ValueError, match="off-ride item"):
        _reading("Zamek", day_part="ride", day=1)
    with pytest.raises(ValueError, match="off-ride item"):
        _reading("Zamek", day=1)
    # With a kind it is a stop, its day beside it; without one a pin (D-103).
    readings = StopReadings.model_validate(
        {
            "readings": [
                {"candidate_id": "a", "kind": "meal", "day_part": "after_ride", "day": 2},
                {"candidate_id": "b", "day": 1, "settlement": "Olkusz"},
            ]
        }
    )
    stop, pin = readings.readings
    assert (type(stop).__name__, stop.day) == ("LineReading", 2)
    assert type(pin).__name__ == "DayEndLineReading"


def test_a_lock_on_a_stop_line_is_one_stop_read_once():
    """D-72: "exactly lock that" of a proposed stop is a lock identical to its line."""
    line = "Fort Ostróg, 10 min"
    request = _request(mandatory=[line], locked=[line])
    places = [_place("Fort Ostróg", 17.8, osm_id=5, category="attraction")]
    stop = _reading(line, name="Fort Ostróg")

    resolution = resolve_stops([stop], request, places)

    assert not resolution.refused
    assert [c.reading.field for c in resolution.candidates] == ["mandatory_stops"]

    twice = resolve_stops(
        [stop, _reading(line, field="locked_decisions", name="Fort Ostróg")], request, places
    )
    assert twice.refused and twice.candidates == []
    assert _codes(twice) == {"stop_lock_read_twice"}


# --- the places inside a stop (D-83) ------------------------------------------


def _with_places(*refs, **parts) -> StopReading:
    return _reading(
        "1 h in the town",
        at_km=10.0,
        places=[{"ref": ref, "called": f"Sight {i}"} for i, ref in enumerate(refs)],
        **parts,
    )


def test_a_place_inside_a_stop_is_named_by_the_pass_one_set_aside_included():
    castle, mural = _place("Zamek", 10.1, osm_id=1), _place("Mural", 10.2, osm_id=2)

    resolution = _one([_with_places("node/1", "node/2", None)], [castle], aside=[mural])

    (candidate,) = resolution.candidates
    assert [p.name for p in candidate.reading.places] == ["Zamek", "Mural", None]


def test_a_place_inside_a_stop_the_pass_lacks_is_refused():
    reading = _with_places("node/1", "node/9")

    resolution = resolve_stops(
        [reading], _request(mandatory=[reading.line]), [_place("Zamek", 10.1, osm_id=1)]
    )

    assert resolution.refused
    (issue,) = [i for i in resolution.issues if i.code == "stop_place_not_in_pass"]
    assert issue.detail["ref"] == "node/9"


def test_a_place_inside_a_stop_the_request_declines_is_refused():
    reading = _with_places("node/1")
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/1"]

    resolution = resolve_stops([reading], request, [_place("Zamek", 10.1, osm_id=1)])

    assert [i.code for i in resolution.issues] == ["stop_line_names_declined_place"]


def test_a_place_is_listed_once_inside_a_stop():
    with pytest.raises(ValueError, match="node/1 listed more than once"):
        _with_places("node/1", "node/1")


def test_a_reading_with_no_places_is_stored_as_before():
    stored = _reading("Zamek", name="Zamek").model_dump(mode="json")

    assert "places" not in stored and "called" not in stored
