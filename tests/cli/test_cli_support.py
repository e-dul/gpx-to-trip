"""`cli_support` directly: the projection, the run-provenance issues, and the
parser that keeps a usage error inside the envelope."""

from __future__ import annotations

import argparse
import json

import pytest
from helpers.paths import FIXTURES

from gpx_to_trip.cli.support import (
    FieldPathError,
    JsonArgumentParser,
    add_command,
    add_run_option,
    call_parameters,
    outside_run_issues,
    project,
    read_discovered,
    read_model,
)
from gpx_to_trip.models.stages import StageSelection
from gpx_to_trip.runs import create_run
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, Refusal


def test_project_reads_dotted_paths_with_list_indexes():
    data = {"stops": [{"at_km": 1.5}, {"at_km": 7.0}], "day": {"n": 2}}

    assert project(data, ["stops.0.at_km", "stops.-1.at_km", "day.n"]) == {
        "stops.0.at_km": 1.5,
        "stops.-1.at_km": 7.0,
        "day.n": 2,
    }


def test_project_maps_a_wildcard_over_every_item_of_a_list():
    data = {"days": [{"stops": [{"name": "A"}, {"name": "B"}]}, {"stops": [{"name": "C"}]}]}
    assert project(data, ["days.*.stops.*.name", "days.0.stops.*.name"]) == {
        "days.*.stops.*.name": [["A", "B"], ["C"]],
        "days.0.stops.*.name": ["A", "B"],
    }
    assert project({"stops": []}, ["stops.*.name"]) == {"stops.*.name": []}


def test_project_refuses_a_wildcard_with_an_item_that_does_not_resolve():
    # One stop without the field is an error, never a gap in the list.
    with pytest.raises(FieldPathError, match="'stops.\\*.name' is not a field"):
        project({"stops": [{"name": "A"}, {"at_km": 1}]}, ["stops.*.name"])
    # * maps over a list only: on an object it is a field name like any other.
    with pytest.raises(FieldPathError, match="'day.\\*' is not a field"):
        project({"day": {"n": 2}}, ["day.*"])


def test_project_keeps_a_value_that_is_none():
    # An unknown figure resolves to None; only a missing field is an error.
    assert project({"ascent_m": None}, ["ascent_m"]) == {"ascent_m": None}


@pytest.mark.parametrize(
    ("path", "fragment"),
    [
        ("missing", "is not a field"),
        ("stops.x", "has to be a number"),
        ("stops.5", "out of range"),
        ("day.n.deeper", "is a value"),
    ],
)
def test_project_refuses_a_path_that_does_not_resolve(path, fragment):
    with pytest.raises(FieldPathError, match=fragment):
        project({"stops": [1], "day": {"n": 2}}, [path])


def test_outside_run_issues_reports_one_issue_per_severity():
    rows = [
        {"severity": "error", "role": "schedule", "path": "/elsewhere/a.json"},
        {"severity": "error", "role": "plan", "path": "/elsewhere/b.json"},
        {"severity": "warning", "role": "request", "path": "/notes/r.json"},
    ]

    issues = outside_run_issues("save-plan", rows, "runs/x")

    assert [(i.code, i.severity) for i in issues] == [
        ("input_outside_the_run", "error"),
        ("input_not_in_the_run", "warning"),
    ]
    assert len(issues[0].detail["inputs"]) == 2
    assert issues[0].detail["run"] == "runs/x"
    assert outside_run_issues("save-plan", [], "runs/x") == []


def test_call_parameters_records_an_absent_option_as_none():
    args = argparse.Namespace(day=2)

    assert call_parameters(args, "day", "variant") == {"day": 2, "variant": None}


def test_a_usage_error_is_reported_in_the_envelope(capsys):
    parser = JsonArgumentParser(prog="gpx-to-trip")
    subparsers = parser.add_subparsers(parser_class=JsonArgumentParser)
    command = add_command(subparsers, "save-report", "help", reads="-", writes="-", decisions="-")
    add_run_option(command, required=True)

    with pytest.raises(SystemExit) as raised:
        parser.parse_args(["save-report"])

    assert raised.value.code == EXIT_INPUT_ERROR
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["command"] == "save-report"
    assert [issue["code"] for issue in envelope["issues"]] == ["invalid_arguments"]


def _pass(run, source_ids):
    places = run.write_document(
        "places",
        {
            "places": [
                {
                    "osm_type": "node",
                    "osm_id": 1,
                    "category": "food",
                    "name": "Bar",
                    "lat": 50.0,
                    "lon": 16.0,
                    "at_km": 3.0,
                    "offset_m": 40.0,
                }
            ],
            "categories": {"food": {"status": "ok", "radius_m": 500.0}},
        },
        directory="places",
    )
    run.write_document(
        "sources",
        [{"id": source_id} for source_id in source_ids],
        directory="places",
        derived_from=[places.relative],
    )
    return places


def test_a_pass_is_read_with_the_register_its_manifest_row_names(tmp_path):
    """The register is found by provenance, not by renaming the file (D-43)."""
    run = create_run("register", runs_dir=tmp_path)
    first = _pass(run, ["osm-food-1"])
    second = _pass(run, ["osm-food-2"])

    assert read_discovered(run, first.path).source_ids == {"food": ["osm-food-1"]}
    assert read_discovered(run, second.path).source_ids == {"food": ["osm-food-2"]}


def test_a_pass_without_a_recorded_register_has_no_source_ids(tmp_path):
    run = create_run("register", runs_dir=tmp_path)
    places = _pass(run, ["osm-food-1"])
    outside = tmp_path / "places-001.json"
    outside.write_text(places.path.read_text(encoding="utf-8"), encoding="utf-8")

    discovered = read_discovered(run, outside)

    assert [place.osm_id for place in discovered.places] == [1]
    assert discovered.source_ids == {}


def test_read_model_returns_the_document_as_its_model(tmp_path):
    draft = FIXTURES / "scenarios" / "route-1" / "inputs" / "066-selection-draft.json"

    selection = read_model(draft, StageSelection, "selection_invalid", "the draft")

    assert selection == StageSelection.model_validate_json(draft.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("content", "reason"),
    [(None, "No such file"), ("{not json", "Invalid JSON"), ("{}", "validation error")],
    ids=["missing", "not-json", "wrong-shape"],
)
def test_read_model_refuses_what_it_cannot_read_under_the_code_it_was_given(
    tmp_path, content, reason
):
    path = tmp_path / "draft.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")

    with pytest.raises(Refusal) as refused:
        read_model(path, StageSelection, "selection_invalid", "the selection draft")

    assert refused.value.code == "selection_invalid"
    assert refused.value.message.startswith("Could not read the selection draft: ")
    assert reason in refused.value.message
