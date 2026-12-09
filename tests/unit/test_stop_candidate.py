"""Tests for §3.1's contracts: the agent's readings and the candidates they become."""

from __future__ import annotations

import subprocess
import sys

import pytest
from pydantic import ValidationError

from gpx_to_trip.models import MODELS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    StopCandidate,
    StopReading,
    StopReadings,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id


def _reading(**overrides) -> dict:
    reading = {
        "field": "mandatory_stops",
        "line": "Lunch in Bielawa",
        "name": "Bielawa",
        "kind": "meal",
    }
    reading.update(overrides)
    return reading


def _place() -> dict:
    return {
        "resolution": "place",
        "osm_type": "node",
        "osm_id": 123,
        "category": "food",
        "name": "Restauracja Bielawa",
        "at_km": 31.2,
        "offset_m": 140.0,
    }


def _candidate(outcome: dict, **reading) -> dict:
    read = _reading(**reading)
    return {
        "candidate_id": candidate_id(read["field"], read["line"]),
        "reading": read,
        "outcome": outcome,
    }


# --- the id -------------------------------------------------------------------


def test_the_id_is_a_readable_slug_of_the_line_and_a_hash():
    assert candidate_id("mandatory_stops", "Lunch in Bielawa").startswith("stop-lunch-in-bielawa-")
    assert len(candidate_id("mandatory_stops", "Lunch in Bielawa").rsplit("-", 1)[1]) == 6


def test_the_id_depends_on_the_field_and_the_line_and_nothing_else():
    """An unchanged line keeps its id; an edited one is a new candidate."""
    line = "Lunch in Bielawa"
    assert candidate_id("mandatory_stops", line) == candidate_id("mandatory_stops", line)
    assert candidate_id("mandatory_stops", line) != candidate_id("locked_decisions", line)
    assert candidate_id("mandatory_stops", line) != candidate_id(
        "mandatory_stops", "Lunch in Bielawa, by the river"
    )


def test_the_id_is_stable_across_processes():
    """``hash()`` is salted per process; an id built on it would change every run."""
    script = (
        "from gpx_to_trip.models.stops import candidate_id;"
        "print(candidate_id('mandatory_stops', 'Lunch in Bielawa'))"
    )
    other = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    ).stdout.strip()

    assert other == candidate_id("mandatory_stops", "Lunch in Bielawa")


def test_a_line_with_nothing_to_slug_still_has_an_id():
    assert candidate_id("mandatory_stops", "!!!").startswith("stop-line-")
    assert candidate_id("mandatory_stops", "Świdnica").startswith("stop-swidnica-")


def test_the_slug_folds_as_every_compared_name_does():
    """A recorded run: "Pałac Kornów" was ``paac-kornow``, the ł dropped by an ASCII encoding."""
    assert candidate_id("mandatory_stops", "Pałac Kornów").startswith("stop-palac-kornow-")


def test_a_long_line_gives_a_bounded_slug():
    slug = candidate_id("mandatory_stops", "a" * 200).removeprefix("stop-").rsplit("-", 1)[0]
    assert len(slug) <= 24


# --- the reading --------------------------------------------------------------


def test_a_reading_may_carry_neither_a_name_nor_a_kilometre():
    """A line that names no place is still read; it comes back unresolved."""
    reading = StopReading.model_validate(
        _reading(line="Point out anything worth a look", name=None, kind="other")
    )
    assert reading.name is None
    assert reading.at_km is None


def test_a_reading_needs_its_purpose():
    with pytest.raises(ValidationError):
        StopReading.model_validate({"field": "mandatory_stops", "line": "Lunch in Bielawa"})


def test_a_reading_names_only_a_field_section_3_1_resolves():
    with pytest.raises(ValidationError):
        StopReading.model_validate(_reading(field="interests"))


def test_a_category_outside_the_discovery_vocabulary_is_refused():
    with pytest.raises(ValidationError):
        StopReading.model_validate(_reading(category="restaurant"))


def test_a_reading_line_must_be_one_line():
    with pytest.raises(ValidationError, match="single line"):
        StopReading.model_validate(_reading(line="Lunch\nin Bielawa"))


def _draft(field: str = "mandatory_stops", **overrides) -> dict:
    """A draft reading: the line named by its id, never quoted."""
    reading = _reading(**overrides)
    del reading["field"]
    return {"candidate_id": candidate_id(field, reading.pop("line")), **reading}


def test_the_readings_read_each_line_once_and_name_no_request_version():
    """The version comes by `resolve-stops --request`, never inside the draft."""
    readings = {"readings": [_draft(), _draft(name="Bielawa town")]}
    with pytest.raises(ValidationError, match="read more than once"):
        StopReadings.model_validate(readings)

    readings["readings"] = [_draft(), _draft(field="locked_decisions")]
    assert len(StopReadings.model_validate(readings).readings) == 2

    with pytest.raises(ValidationError, match="request_record"):
        StopReadings.model_validate({**readings, "request_record": "input/request-record-v1.json"})


def test_a_draft_names_its_line_and_never_quotes_it():
    with pytest.raises(ValidationError, match="Extra inputs"):
        StopReadings.model_validate({"readings": [_reading()]})


# --- the candidate ------------------------------------------------------------


def test_each_outcome_is_told_apart_by_its_shape():
    place = StopCandidate.model_validate(_candidate(_place()))
    position = StopCandidate.model_validate(
        _candidate(
            {"resolution": "position", "at_km": 30.0},
            line="After 30 km, fifteen minutes off the bike",
            name=None,
            at_km=30.0,
            kind="rest",
        )
    )
    unresolved = StopCandidate.model_validate(
        _candidate(
            {
                "resolution": "unresolved",
                "reason": "No place named Bielawa within the pass",
                "considered": [
                    {
                        "osm_type": "way",
                        "osm_id": 9,
                        "category": "food",
                        "name": "Bielawka",
                        "at_km": 44.0,
                        "offset_m": 300.0,
                        "rejected_because": "a different name",
                    }
                ],
            }
        )
    )

    assert isinstance(place.outcome, PlaceResolution)
    assert position.outcome.resolution == "position"
    assert isinstance(unresolved.outcome, UnresolvedResolution)
    assert unresolved.outcome.considered[0].distance_from_implied_km is None


def test_a_place_outcome_without_its_reference_is_refused():
    """The schema cannot describe a place with no OSM identity (D-37)."""
    outcome = _place()
    del outcome["osm_id"]
    with pytest.raises(ValidationError):
        StopCandidate.model_validate(_candidate(outcome))


def test_an_unresolved_line_that_names_no_place_has_nothing_considered():
    candidate = StopCandidate.model_validate(
        _candidate(
            {"resolution": "unresolved", "reason": "The line names no place"},
            line="Point out anything worth a look",
            name=None,
            kind="other",
        )
    )
    assert candidate.outcome.considered == []


def test_an_id_that_is_not_the_lines_is_refused():
    """A candidate cannot be renamed, or moved onto another line."""
    document = _candidate(_place())
    document["candidate_id"] = "stop-bielawa-000000"
    with pytest.raises(ValidationError, match="not the one this line has"):
        StopCandidate.model_validate(document)


def test_the_place_outcome_uses_places_field_names():
    """So the place reference can be extracted later by a move, not a rename."""
    place_fields = {"osm_type", "osm_id", "category", "name", "at_km", "offset_m"}
    assert place_fields <= set(PlaceResolution.model_fields)


def test_both_contracts_are_published():
    for name in ("stop-reading", "stop-readings", "stop-candidate"):
        assert name in MODELS
    schema = MODELS["stop-candidate"].model_json_schema()
    assert "discriminator" in schema["properties"]["outcome"]


# --- the request line a candidate is derived from ------------------------------


def _request(**fields) -> dict:
    return {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        **fields,
    }


@pytest.mark.parametrize("field", ["mandatory_stops", "locked_decisions"])
def test_a_line_repeated_within_a_stop_field_is_refused(field):
    """Two equal lines would share an id; the rider is asked which they meant."""
    with pytest.raises(ValidationError, match="Ask the rider"):
        TripRequest.model_validate(_request(**{field: ["Lunch in Bielawa", "Lunch in Bielawa"]}))


def test_the_same_line_in_both_stop_fields_is_two_candidates():
    request = TripRequest.model_validate(
        _request(mandatory_stops=["Lunch in Bielawa"], locked_decisions=["Lunch in Bielawa"])
    )
    assert candidate_id("mandatory_stops", request.mandatory_stops[0]) != candidate_id(
        "locked_decisions", request.locked_decisions[0]
    )
