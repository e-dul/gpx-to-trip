"""The stops' steps called with values, no command line (§3.1, D-55)."""

from __future__ import annotations

import json

import pytest
from helpers.cli_helpers import _found, _searched_run

from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import StopCandidates, StopReadings
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.request import checked_request, save_request
from gpx_to_trip.steps.stops import (
    checked_readings,
    resolve_readings,
    save_candidates,
    settle_line,
)
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_OK, Result

LINES = ["Zamek Grodno", "Biedronka"]
CASTLE, SHOP = (candidate_id("mandatory_stops", line) for line in LINES)


def _record(lines: list[str]) -> dict:
    return {
        "request": {
            "title": "Bardo to Swidnica",
            "track": "example/single-day.gpx",
            "default_start_time": "08:00",
            "mandatory_stops": lines,
        },
        "stated": {"default_start_time": "eight in the morning"},
        "quotes": {"mandatory_stops": {line: [f"I want to see {line}"] for line in lines}},
        "source": "conversation with the rider",
    }


def _readings(*rows: tuple[str, str, str]) -> StopReadings:
    return StopReadings.model_validate(
        {
            "readings": [
                {"candidate_id": id_, "name": name, "kind": kind} for id_, name, kind in rows
            ]
        }
    )


BOTH = ((CASTLE, "Zamek Grodno", "attraction"), (SHOP, "Biedronka", "resupply"))


@pytest.fixture
def run(capsys, tmp_path, single_day_gpx) -> Run:
    run = open_run(
        _searched_run(
            capsys,
            tmp_path,
            single_day_gpx,
            [
                _found("Zamek Grodno", 38.0, category="attraction", osm_id=1),
                _found("Biedronka", 64.2, category="supplies", osm_id=2),
                _found("Biedronka", 64.6, category="supplies", osm_id=3),
            ],
            {"attraction": 500.0, "supplies": 300.0},
        )
    )
    assert save_request(run, _record(LINES), draft="record.json").exit_code == EXIT_OK
    return run


def _outcomes(run: Run) -> dict[str, str]:
    row = run.latest_document("stop-candidates")
    document = StopCandidates.model_validate_json((run.path / row["path"]).read_text("utf-8"))
    return {c.candidate_id: c.outcome.resolution for c in document.candidates}


def test_the_lines_are_resolved_then_one_settled_each_row_naming_its_call(run):
    resolved = resolve_readings(run, _readings(*BOTH), draft="readings.json")

    assert resolved.exit_code == EXIT_OK, resolved.to_dict()
    assert _outcomes(run) == {CASTLE: "place", SHOP: "unresolved"}
    assert run.latest_document("stop-candidates")["parameters"] == {
        "readings": "readings.json",
        "request": None,
        "places": None,
    }

    settled = settle_line(run, SHOP, place="node/3")

    assert settled.exit_code == EXIT_OK, settled.to_dict()
    assert _outcomes(run) == {CASTLE: "place", SHOP: "place"}
    assert run.latest_document("stop-candidates")["parameters"] == {
        "candidate_id": SHOP,
        "place": "node/3",
        "position": None,
        "category": None,
        "candidates": None,
    }


def test_a_line_settles_to_a_position(run):
    resolve_readings(run, _readings(*BOTH), draft="readings.json")

    assert settle_line(run, SHOP, position=50.0).exit_code == EXIT_OK

    assert _outcomes(run)[SHOP] == "position"


def test_an_edited_version_is_saved_as_a_revision(run):
    resolve_readings(run, _readings(*BOTH), draft="readings.json")
    path = run.path / run.latest_document("stop-candidates")["path"]
    edited = StopCandidates.model_validate(json.loads(path.read_text("utf-8")))

    result = save_candidates(run, edited, draft="edited.json")

    # Nothing in it changed, so the current version stands (D-44).
    assert result.exit_code == EXIT_OK, result.to_dict()
    assert "revision_unchanged" in [issue.code for issue in result.issues]


def test_readings_are_checked_against_a_request_that_is_not_saved(run):
    """A new line's reading is checked before the version holding the line exists."""
    resolve_readings(run, _readings(*BOTH), draft="readings.json")
    held = [row["path"] for row in run.documents()]
    line = "Muzeum Kolejnictwa"
    new = (candidate_id("mandatory_stops", line), line, "attraction")
    checked = checked_request(run, _record([*LINES, line]), draft="record.json", amend=False)
    assert not isinstance(checked, Result)
    later: TripRequest = checked.record.request

    readings, _ = checked_readings(run, _readings(new), later, None)
    unknown = checked_readings(run, _readings(("nothing-0000", "x", "attraction")), later, None)

    assert [reading.line for reading in readings] == [line]
    assert isinstance(unknown, Result) and unknown.exit_code == EXIT_CHECKS_FAILED
    assert [row["path"] for row in run.documents()] == held
