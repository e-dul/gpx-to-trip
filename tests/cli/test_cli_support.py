"""`cli_support` directly: the projection, the run-provenance issues, and the
parser that keeps a usage error inside the envelope."""

from __future__ import annotations

import argparse
import json

import pytest

from gpx_to_trip.cli_support import (
    FieldPathError,
    JsonArgumentParser,
    add_command,
    add_run_option,
    call_parameters,
    outside_run_issues,
    project,
)
from gpx_to_trip.result import EXIT_INPUT_ERROR


def test_project_reads_dotted_paths_with_list_indexes():
    data = {"stops": [{"at_km": 1.5}, {"at_km": 7.0}], "day": {"n": 2}}

    assert project(data, ["stops.0.at_km", "stops.-1.at_km", "day.n"]) == {
        "stops.0.at_km": 1.5,
        "stops.-1.at_km": 7.0,
        "day.n": 2,
    }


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
    add_run_option(add_command(subparsers, "save-report", "help"), required=True)

    with pytest.raises(SystemExit) as raised:
        parser.parse_args(["save-report"])

    assert raised.value.code == EXIT_INPUT_ERROR
    envelope = json.loads(capsys.readouterr().out)
    assert envelope["command"] == "save-report"
    assert [issue["code"] for issue in envelope["issues"]] == ["invalid_arguments"]
