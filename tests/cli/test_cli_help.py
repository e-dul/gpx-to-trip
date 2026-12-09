"""The help is the caller's reference: the commands by step, and each one's manual.

The top-level help lists every command once, under its planning step, and
states what every command shares. A command's ``--help --verbose`` ends with
what it reads, writes and implements; its plain ``--help`` does not.
"""

from __future__ import annotations

import argparse

import pytest
from helpers.cli_helpers import _issue_codes, _run_exiting

from gpx_to_trip.cli import main
from gpx_to_trip.cli.app import COMMAND_GROUPS, _build_parser
from gpx_to_trip.cli.support import FIELD_HELP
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
