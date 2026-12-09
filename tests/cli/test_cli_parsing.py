"""The parser every command is built on: the `--field` projection, usage errors, the help.

The top-level help lists every command once, under its planning step, and
states what every command shares. A command's ``--help --verbose`` ends with
what it reads, writes and implements; its plain ``--help`` does not.
"""

from __future__ import annotations

import argparse
import json

import pytest
from helpers.cli_helpers import _issue_codes, _run_exiting

from gpx_to_trip.cli import main
from gpx_to_trip.cli.app import COMMAND_GROUPS, _build_parser
from gpx_to_trip.cli.parsing import (
    FIELD_HELP,
    FieldPathError,
    JsonArgumentParser,
    add_command,
    add_run_option,
    project,
)
from gpx_to_trip.types.result import EXIT_INPUT_ERROR


def _commands() -> list[str]:
    parser = _build_parser()
    (subparsers,) = (a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return list(subparsers.choices)


def _help(capsys, *argv: str) -> str:
    with pytest.raises(SystemExit) as excinfo:
        main(list(argv))
    assert excinfo.value.code == 0
    return " ".join(capsys.readouterr().out.split())


def test_every_command_is_in_exactly_one_step():
    grouped = [name for _, names in COMMAND_GROUPS for name in names]
    assert sorted(grouped) == sorted(_commands())


def test_the_top_level_help_lists_every_command_and_what_they_share(capsys):
    text = _help(capsys, "--help")
    for name in _commands():
        assert f" {name} " in text, name
    for title, _ in COMMAND_GROUPS:
        assert " ".join(title.split()) in text
    for shared in ("--run RUN", "--field PATH", "Network:", "Exit 0"):
        assert shared in text


@pytest.mark.parametrize("command", _commands())
def test_each_command_states_its_manual_only_when_verbose(capsys, command):
    plain = _help(capsys, command, "--help")
    verbose = _help(capsys, command, "--help", "--verbose")
    for label in ("Reads:", "Writes:", "Decisions:"):
        assert label not in plain
        assert label in verbose
    assert " ".join(FIELD_HELP.split()) in verbose
    assert " ".join(FIELD_HELP.split()) not in plain
    assert "--verbose with --help" in plain


def test_verbose_after_or_before_help_is_the_same(capsys):
    assert _help(capsys, "close-run", "--verbose", "--help") == _help(
        capsys, "close-run", "--help", "--verbose"
    )


def test_verbose_without_help_is_refused(capsys, tmp_path):
    """Only the help has a verbose form; a response does not."""
    code, envelope = _run_exiting(
        capsys,
        "append-note",
        "--run",
        str(tmp_path),
        "--phase",
        "request",
        "--text",
        "x",
        "--verbose",
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--verbose" in envelope["message"]


# --- the projection and the usage error -----------------------------------------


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
    # One stop without the field is an error, never a gap in the list, and the
    # error names the item and how many hold the field: the items of a list
    # may differ in their keys, as a resolution's outcome does.
    stops = {"stops": [{"name": "A"}, {"at_km": 1}, {"at_km": 2}, {"name": "D"}]}
    with pytest.raises(FieldPathError) as refused:
        project(stops, ["stops.*.name"])
    assert "'stops.1.name' is not a field" in str(refused.value)
    assert "2 of the 4 items of 'stops.*' lack it, the first item 1; 2 hold it." in str(
        refused.value
    )
    # * maps over a list only: on an object it is a field name like any other.
    with pytest.raises(FieldPathError, match="'day.\\*' is not a field"):
        project({"day": {"n": 2}}, ["day.*"])


def test_several_paths_under_one_wildcard_come_back_as_rows():
    data = {
        "places": [{"name": "A", "at_km": 1.0, "tags": {"x": "1"}}, {"name": "B", "at_km": 2.0}],
        "count": 2,
    }
    assert project(data, ["places.*.name", "places.*.at_km", "count"]) == {
        "places": [{"name": "A", "at_km": 1.0}, {"name": "B", "at_km": 2.0}],
        "count": 2,
    }
    # One path under a list stays a list; a path naming the list itself keeps
    # the paths apart rather than overwrite it.
    assert project(data, ["places.*.name"]) == {"places.*.name": ["A", "B"]}
    both = project(data, ["places", "places.*.name", "places.*.at_km"])
    assert both["places"] == data["places"] and both["places.*.name"] == ["A", "B"]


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
