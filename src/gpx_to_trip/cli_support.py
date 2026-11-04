"""Shared pieces of the command line interface.

The response envelope every subcommand prints, the parser that reports a usage
error inside that envelope, and the two options every subcommand declares the
same way. Separate from :mod:`gpx_to_trip.cli` so a command module can use
them without importing the module that imports it.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, NoReturn

from .result import EXIT_INPUT_ERROR, Result

__all__ = ["JsonArgumentParser", "add_command", "add_run_option", "emit", "progress"]


def emit(data: Any) -> None:
    """Write the response to stdout.

    Errors go to stdout alongside successes, so a caller parses one stream
    whatever the outcome. ``default=str`` renders dates and times.
    """
    json.dump(data, sys.stdout, indent=2, ensure_ascii=False, default=str)
    sys.stdout.write("\n")


def progress(message: str) -> None:
    """Say what a slow call is waiting on, without touching the response.

    Network calls take tens of seconds each, and a tool that prints nothing
    until it is finished is indistinguishable from one that has hung. This goes
    to stderr so the JSON envelope on stdout stays machine-readable.
    """
    print(f"... {message}", file=sys.stderr, flush=True)


class JsonArgumentParser(argparse.ArgumentParser):
    """An argument parser that reports usage errors in the response envelope.

    Argparse writes plain text to stderr and exits 2, which would break the
    promise that every invocation prints one JSON object to stdout.
    """

    def __init__(self, *args: Any, command: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # The subcommand this parser belongs to, so a usage error names the
        # command the same way a successful call does. Argparse's own ``prog``
        # would say "gpx-to-trip inspect-route" where a result says
        # "inspect-route". The top-level parser has no subcommand and falls
        # back to the program name, since a call naming no valid subcommand
        # has none to report.
        self.command_name = command

    def error(self, message: str) -> NoReturn:
        result = Result.input_error(self.command_name or self.prog, "invalid_arguments", message)
        emit(result.to_dict())
        raise SystemExit(EXIT_INPUT_ERROR)


def add_command(subparsers: Any, name: str, help_text: str) -> argparse.ArgumentParser:
    """Add a subcommand whose usage errors report ``name`` as the command."""
    return subparsers.add_parser(name, command=name, help=help_text)


def add_run_option(parser: argparse.ArgumentParser, required: bool = False) -> None:
    """Add ``--run``, which says where to record the call.

    Optional for the calculation tools: an exploratory call outside a run is
    legitimate and simply goes unrecorded. Required where the run *is* the
    subject of the call.
    """
    parser.add_argument(
        "--run",
        required=required,
        default=None,
        help=(
            "Path to a run directory created by new-run. The call is recorded in the run's "
            "event log" + ("." if required else ", and goes unrecorded when omitted.")
        ),
    )
