"""`examples`: each draft's worked example is valid and names no real place."""

from __future__ import annotations

import json
import re

import pytest

from gpx_to_trip import examples
from gpx_to_trip.constants.runs import EXAMPLE_STOP_LINES, PLAN_TOOL_FIELDS
from gpx_to_trip.models import MODELS
from gpx_to_trip.models.stages import BreakAdjustment
from gpx_to_trip.request.draft import example_record

BUILDERS = {
    "day-judgement": examples.example_day_judgement,
    "plan": examples.example_plan,
    "request-amendment": examples.example_request_amendment,
    "research-plan": examples.example_research_plan,
    "stage-adjustment": examples.example_stage_adjustment,
    "stage-selection": examples.example_stage_selection,
    "stop-fit": examples.example_stop_fit,
    "stop-readings": examples.example_stop_readings,
}


@pytest.mark.parametrize("model", sorted(BUILDERS))
def test_each_example_is_valid_by_its_model(model):
    example = BUILDERS[model]()
    if model == "plan":
        assert not PLAN_TOOL_FIELDS & set(example)
        example = {**example, "request": example_record()["request"]}
    MODELS[model].model_validate(example)


def test_the_judgement_example_holds_every_field_a_judgement_takes():
    from gpx_to_trip.models.plan import DayJudgement

    assert set(examples.example_day_judgement()) == set(DayJudgement.model_fields)


def test_the_adjustment_example_shows_each_action():
    actions = [a["action"] for a in examples.example_stage_adjustment()["adjustments"]]
    assert sorted(actions) == sorted(BreakAdjustment.model_fields["action"].annotation.__args__)


def test_the_readings_example_shows_a_name_a_kilometre_and_a_settlement():
    readings = examples.example_stop_readings()["readings"]
    assert any("name" in r for r in readings)
    assert any("at_km" in r and "name" not in r for r in readings)
    assert any("settlement" in r for r in readings)
    # The rider's word for a place, and places to see with a reference and with none (D-83).
    assert any("called" in r for r in readings)
    (places,) = [r["places"] for r in readings if "places" in r]
    assert [p["ref"] for p in places] == ["way/12", None]


def test_the_readings_example_names_its_lines_by_the_ids_a_request_gives_them():
    from gpx_to_trip.models.request import TripRequest
    from gpx_to_trip.models.stop_candidates import StopReadings
    from gpx_to_trip.resolve.lines import read_lines

    request = TripRequest.model_validate(
        {
            **example_record()["request"],
            "mandatory_stops": list(EXAMPLE_STOP_LINES),
            "day_terms": {},
        }
    )
    drafts = StopReadings.model_validate(examples.example_stop_readings()).readings
    readings, refused = read_lines(drafts, request)
    assert refused == []
    assert [r.line for r in readings] == list(EXAMPLE_STOP_LINES)


@pytest.mark.parametrize("model", sorted(BUILDERS))
def test_no_example_names_a_real_place(model):
    """A recorded run: a real name in an example became a worker's search query."""
    text = json.dumps(BUILDERS[model](), ensure_ascii=False)
    # Every capitalised place-like name in an example is an Example one.
    for name in re.findall(r"Example [A-Z][a-z]+", text):
        assert name.split()[1] in {"Town", "Lake", "Village", "Castle"}
    for osm_id in re.findall(r'"osm_id": (\d+)', text):
        assert int(osm_id) < 100


def test_the_request_example_names_its_track_outside_any_run():
    """A planner copied the example's `input/example.gpx` as the run's own copy, which
    resolves against the run's folder rather than the commands' and was refused."""
    from pathlib import PurePosixPath

    from gpx_to_trip.models.request import TripRequest

    track = PurePosixPath(example_record()["request"]["track"])
    assert track.parts[0] not in ("input", "runs")
    assert "new-run --track" in TripRequest.model_fields["track"].description
