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


def _view(data, paths):
    projected, absent = project(data, paths)
    assert not absent, absent
    return projected


def test_project_reads_dotted_paths_with_list_indexes():
    data = {"stops": [{"at_km": 1.5}, {"at_km": 7.0}], "day": {"n": 2}}

    assert _view(data, ["stops.0.at_km", "stops.-1.at_km", "day.n"]) == {
        "stops.0.at_km": 1.5,
        "stops.-1.at_km": 7.0,
        "day.n": 2,
    }


def test_rows_at_every_wildcard_one_shape_for_one_path_or_several():
    data = {"days": [{"stops": [{"name": "A"}, {"name": "B"}]}, {"stops": [{"name": "C"}]}]}

    assert _view(data, ["days.*.stops.*.name", "days.0.stops.*.name"]) == {
        "days": [{"stops": [{"name": "A"}, {"name": "B"}]}, {"stops": [{"name": "C"}]}],
        "days.0.stops": [{"name": "A"}, {"name": "B"}],
    }
    assert _view({"stops": []}, ["stops.*.name"]) == {"stops": []}
    # A path ending in * is the list whole.
    assert _view({"stops": [1, 2]}, ["stops.*"]) == {"stops.*": [1, 2]}


def test_a_topics_filter_nests_its_rows():
    """A recorded run's filter: the topic beside its places' names, one call."""
    data = {
        "topics": [
            {"topic": "sights", "places": [{"name": "A", "rank": 1}, {"name": "B", "rank": 2}]},
            {"topic": "services", "places": [{"name": "C", "rank": 1}]},
        ]
    }

    assert _view(data, ["topics.*.topic", "topics.*.places.*.name"]) == {
        "topics": [
            {"topic": "sights", "places": [{"name": "A"}, {"name": "B"}]},
            {"topic": "services", "places": [{"name": "C"}]},
        ]
    }
    # One path alone has the same shape.
    assert _view(data, ["topics.*.places.*.name"]) == {
        "topics": [{"places": [{"name": "A"}, {"name": "B"}]}, {"places": [{"name": "C"}]}]
    }


def test_an_item_lacking_a_path_leaves_it_out_of_its_row_and_is_counted():
    """A recorded run: an unresolved candidate has no position, and the call failed."""
    data = {
        "candidates": [
            {"candidate_id": "a", "outcome": {"at_km": 12.0}},
            {"candidate_id": "b", "outcome": {"options": []}},
            {"candidate_id": "c", "outcome": {"at_km": 30.5}},
        ]
    }

    projected, absent = project(data, ["candidates.*.candidate_id", "candidates.*.outcome.at_km"])

    assert projected == {
        "candidates": [
            {"candidate_id": "a", "outcome.at_km": 12.0},
            {"candidate_id": "b"},
            {"candidate_id": "c", "outcome.at_km": 30.5},
        ]
    }
    assert absent == {"candidates.*.outcome.at_km": 1}


def test_a_path_no_item_holds_is_refused():
    stops = {"stops": [{"at_km": 1}, {"at_km": 2}]}
    with pytest.raises(FieldPathError) as refused:
        project(stops, ["stops.*.name"])
    assert "'stops.0.name' is not a field" in str(refused.value)
    assert "No item holds it: 2 lacked it." in str(refused.value)
    # * maps over a list only: on an object it is a field name like any other.
    with pytest.raises(FieldPathError, match="'day.\\*' is not a field"):
        project({"day": {"n": 2}}, ["day.*"])
    with pytest.raises(FieldPathError, match="'day.\\*' is not a field"):
        project({"day": {"n": 2}}, ["day.*.n"])


def test_several_paths_under_one_wildcard_come_back_as_rows():
    data = {
        "places": [{"name": "A", "at_km": 1.0, "tags": {"x": "1"}}, {"name": "B", "at_km": 2.0}],
        "count": 2,
    }
    assert _view(data, ["places.*.name", "places.*.at_km", "count"]) == {
        "places": [{"name": "A", "at_km": 1.0}, {"name": "B", "at_km": 2.0}],
        "count": 2,
    }
    # A path under another path named is in that one's value: the wider is kept.
    assert _view(data, ["places", "places.*.name"]) == {"places": data["places"]}
    with pytest.raises(FieldPathError):
        project(data, ["places", "places.*.nmae"])


def test_project_keeps_a_value_that_is_none():
    # An unknown figure resolves to None; only a missing field is an error.
    assert _view({"ascent_m": None}, ["ascent_m"]) == {"ascent_m": None}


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


@pytest.mark.parametrize(
    ("flag", "clause"),
    [
        ("--places", "A discovery pass in the run, a places.json find-places-along-route wrote"),
        ("--bin-km", "Width of one bin of "),
        ("--ascent-threshold-m", "Elevation change below this is treated as noise and not"),
    ],
)
def test_a_shared_option_says_its_shared_clause_in_every_command(flag, clause):
    """Declared once in ``cli.parsing``: each command adds only its own reason."""
    parser = _build_parser()
    (subparsers,) = (a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    helps = {
        name: " ".join(action.help.split())
        for name, command in subparsers.choices.items()
        for action in command._actions
        if flag in action.option_strings
    }
    assert len(helps) >= 2
    assert all(text.startswith(clause) for text in helps.values()), helps
