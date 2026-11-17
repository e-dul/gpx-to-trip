"""Shared pieces of the command line interface.

The response envelope every subcommand prints, the parser that reports a usage
error inside that envelope, the projection a caller reads one figure through,
and the options every subcommand declares the same way. Separate from
:mod:`gpx_to_trip.cli` so a command module can use them without importing the
module that imports it.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any, NoReturn

from .models import RequestRecord, TripRequest
from .output import dumps
from .result import EXIT_INPUT_ERROR, Issue, Result
from .runs import Run, document_read

__all__ = [
    "FieldPathError",
    "JsonArgumentParser",
    "add_command",
    "add_field_option",
    "add_run_option",
    "call_parameters",
    "emit",
    "outside_run_issues",
    "progress",
    "project",
]


def outside_run_issues(
    command: str,
    rows: list[dict[str, Any]],
    run_path: str,
) -> list[Issue]:
    """The envelope's statement about inputs taken from outside the named run.

    One issue per severity, so a call that mixes a foreign schedule with a
    judgement kept beside the code reports the break and the note separately
    rather than averaging them.

    ``rows`` are ``runs.inputs_outside``'s, passed as data: this module's one
    dependency is ``result``, and the helper that produces them writes through
    a run.
    """
    issues: list[Issue] = []
    for severity, codes in (
        ("error", "input_outside_the_run"),
        ("warning", "input_not_in_the_run"),
    ):
        named = [row for row in rows if row["severity"] == severity]
        if not named:
            continue
        listed = ", ".join(f"{row['role']} ({row['path']})" for row in named)
        issues.append(
            Issue(
                code=codes,
                severity=severity,  # type: ignore[arg-type]
                message=(
                    f"{len(named)} input(s) of this call are not in the run: {listed}. "
                    + (
                        "A document a tool writes is addressable in the run it was "
                        "written into, so one taken from elsewhere is a provenance break: "
                        "the run would record a figure read from a document it cannot "
                        "show. Pass the run's own."
                        if severity == "error"
                        else "The call was carried out, and the run now records a path a "
                        "later reader may not be able to open. Whether that path is "
                        "durable is yours to judge; a document of this run's own is not."
                    )
                ),
                detail={"inputs": named, "run": run_path},
            )
        )
    return issues


def call_parameters(args: argparse.Namespace, *names: str) -> dict[str, Any]:
    """The options that distinguish this call, as a document's row records them.

    The one line that turns a parser's ``Namespace`` into the parameter
    mapping ``Run.write_document`` writes. It lives here rather than in
    ``runs`` because the argparse shape is the command line's, and the helper
    that writes the document must not depend on it.

    An option the parser does not carry is ``None``: unset, which is what a
    reader of the row needs to see rather than a key that is simply absent.
    """
    return {name: getattr(args, name, None) for name in names}


def emit(data: Any) -> None:
    """Write the response to stdout.

    Errors go to stdout alongside successes, so a caller parses one stream
    whatever the outcome. ``default=str`` renders dates and times.
    """
    sys.stdout.write(dumps(data) + "\n")


def progress(message: str) -> None:
    """Say what a slow call is waiting on, without touching the response.

    Network calls take tens of seconds each, and a tool that prints nothing
    until it is finished is indistinguishable from one that has hung. This goes
    to stderr so the JSON envelope on stdout stays machine-readable.
    """
    print(f"... {message}", file=sys.stderr, flush=True)


class FieldPathError(ValueError):
    """A ``--field`` path that does not resolve against a response's data."""


def add_field_option(parser: argparse.ArgumentParser) -> None:
    """Add ``--field``, the read-only projection over a response's ``data``.

    Registered once for every subcommand from :mod:`gpx_to_trip.cli` rather
    than declared per command: it is a property of the envelope (D-02e), so a
    command that returns data gets it by existing and cannot forget it.
    """
    parser.add_argument(
        "--field",
        action="append",
        default=None,
        metavar="PATH",
        help=(
            "Print only these paths of the response's data, repeatable: a dotted path "
            "relative to data, with list indexes, as in stops.0.at_km. The envelope is "
            "unchanged -- status, command, message and issues are all still there -- and "
            "the run records the call, not the view. A path that does not resolve is an "
            "error, so a mistyped field cannot read as a missing figure."
        ),
    )


def project(data: Any, paths: list[str]) -> dict[str, Any]:
    """The values at ``paths`` within ``data``, keyed by the path as given.

    Read-only and data-relative: nothing above ``data`` is addressable, because
    `status` and `issues` are in every response anyway and a projection that
    could drop them is how a warning goes unread.

    A path that does not resolve raises :class:`FieldPathError` rather than
    resolving to ``None``. An unknown figure and a figure that is unknown are
    different answers, and a projection that conflated them would be the
    failure mode this option exists to remove.
    """
    projected: dict[str, Any] = {}
    for path in paths:
        current = data
        walked: list[str] = []
        for step in path.split("."):
            walked.append(step)
            here = ".".join(walked)
            if isinstance(current, dict):
                if step not in current:
                    raise FieldPathError(
                        f"{path!r} does not resolve: {here!r} is not a field of this "
                        f"response's data. Available at that level: "
                        f"{', '.join(sorted(map(str, current))) or 'nothing'}."
                    )
                current = current[step]
            elif isinstance(current, list):
                if not step.lstrip("-").isdigit():
                    raise FieldPathError(
                        f"{path!r} does not resolve: {here!r} indexes a list of "
                        f"{len(current)}, so that step has to be a number."
                    )
                index = int(step)
                if not -len(current) <= index < len(current):
                    raise FieldPathError(
                        f"{path!r} does not resolve: {here!r} is out of range for a list "
                        f"of {len(current)}."
                    )
                current = current[index]
            else:
                raise FieldPathError(
                    f"{path!r} does not resolve: {'.'.join(walked[:-1])!r} is a value, "
                    f"not a field or a list."
                )
        projected[path] = current
    return projected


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


def newest_request(run: Run) -> tuple[TripRequest | None, str | None]:
    """The run's newest ``TripRequest`` and its record's path; ``(None, None)`` where none reads.

    For a command that reads the request where the run holds one and works
    without it -- rank-candidates, the stretch view -- and says so itself.
    """
    read = document_read(run, "request-record")
    if read.path is None:
        return None, None
    try:
        record = RequestRecord.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    return record.request, str(read.row["path"]) if read.row else None
