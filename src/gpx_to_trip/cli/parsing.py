"""The parser every command is built on, and what it prints.

Usage errors reported in the response envelope, each command's one line and
its manual for ``--help --verbose``, ``emit`` for the one JSON object a call
prints, and the options every command shares: ``--run`` and ``--field`` with
its projection over a response's ``data`` (D-02e). Split from ``cli.support``,
which keeps what a handler needs to read a run.
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from dataclasses import dataclass
from typing import Any, NoReturn

from gpx_to_trip.types.result import EXIT_INPUT_ERROR, Result
from gpx_to_trip.utils.output import dumps

__all__ = [
    "FieldPathError",
    "JsonArgumentParser",
    "Manual",
    "add_command",
    "add_field_option",
    "add_run_option",
    "emit",
    "project",
]


def emit(data: Any) -> None:
    """Write the response to stdout.

    Errors go to stdout alongside successes, so a caller parses one stream
    whatever the outcome. ``default=str`` renders dates and times.
    """
    sys.stdout.write(dumps(data) + "\n")


class FieldPathError(ValueError):
    """A ``--field`` path that does not resolve against a response's data."""


# The envelope's keys besides ``data``. A path naming one is the caller
# reaching for the envelope, which ``--field`` never narrows: the error says
# so, since one run asked for ``message`` five times in one call.
ENVELOPE_KEYS = frozenset({"status", "command", "run_id", "message", "issues"})

FIELD_HELP = (
    "Print only these paths of the response's data, repeatable: a dotted path "
    "relative to data, with list indexes, as in stops.0.at_km, or * for every item "
    "of a list, as in days.*.stops.*.name, which gives a list per list. Two or more "
    "paths under one * list come back as rows: places.*.name and places.*.at_km give "
    "places, a list of objects with name and at_km. The "
    "envelope is unchanged -- status, command, message and issues are all still there -- "
    "and the run records the call, not the view. A path that does not resolve is an "
    "error naming the keys at that level, and for a * the first item that lacks it, "
    "so a mistyped field cannot read as a missing figure."
)

FIELD_HELP_SHORT = (
    "Print only these paths of data, repeatable: stops.0.at_km, days.*.stops.*.name "
    "(--help --verbose for the rules)."
)


def add_field_option(parser: argparse.ArgumentParser, verbose: bool = False) -> None:
    """Add ``--field``, the read-only projection over a response's ``data``.

    Registered once for every subcommand from :mod:`gpx_to_trip.cli` rather
    than declared per command: it is a property of the envelope (D-02e), so a
    command that returns data gets it by existing and cannot forget it. Its
    help is one line, and the rules with ``--help --verbose``.
    """
    parser.add_argument(
        "--field",
        action="append",
        default=None,
        metavar="PATH",
        help=FIELD_HELP if verbose else FIELD_HELP_SHORT,
    )


def project(data: Any, paths: list[str]) -> dict[str, Any]:
    """The values at ``paths`` within ``data``, keyed by the path as given.

    Read-only and data-relative: nothing above ``data`` is addressable, because
    `status` and `issues` are in every response anyway and a projection that
    could drop them is how a warning goes unread.

    A ``*`` step maps the rest of the path over every item of a list, so
    ``days.*.stops.*.name`` is a list of each day's names: one call where a
    run wrote a filter script for each response it read a stop row from. Every
    item has to resolve, so one stop missing a field is an error, not a gap;
    the error names the first item that lacks it and how many hold it.

    Two or more paths under one ``*`` list come back as rows: ``places.*.name``
    and ``places.*.at_km`` give ``{"places": [{"name": ..., "at_km": ...}]}``,
    one object an item, keyed by the rest of each path, where parallel lists
    left the caller pairing them by index. The list's key is the path before
    its ``*``; a path that names that key itself keeps the lists apart.

    A path that does not resolve raises :class:`FieldPathError` rather than
    resolving to ``None``. An unknown figure and a figure that is unknown are
    different answers, and a projection that conflated them would be the
    failure mode this option exists to remove.
    """
    resolved = {path: _resolve(data, path, path.split("."), []) for path in paths}
    lists: dict[str, list[str]] = {}
    for path in paths:
        prefix, star, rest = path.partition(".*.")
        if star and "*" not in prefix and rest:
            lists.setdefault(prefix, []).append(path)
    projected: dict[str, Any] = {}
    for path in paths:
        prefix = path.partition(".*.")[0]
        group = lists.get(prefix, [])
        if path not in group or len(group) < 2 or prefix in paths:
            projected[path] = resolved[path]
        elif prefix not in projected:
            keys = [member.partition(".*.")[2] for member in group]
            columns = [resolved[member] for member in group]
            projected[prefix] = [
                dict(zip(keys, row, strict=True)) for row in zip(*columns, strict=True)
            ]
    return projected


def _resolve(current: Any, path: str, steps: list[str], walked: list[str]) -> Any:
    """The value ``steps`` reach from ``current``; ``*`` maps the rest over a list."""
    if not steps:
        return current
    step, rest = steps[0], steps[1:]
    walked = [*walked, step]
    here = ".".join(walked)
    if isinstance(current, dict):
        if step not in current:
            envelope = (
                f" {step!r} is in every response's envelope, beside data, whatever --field names."
                if len(walked) == 1 and step in ENVELOPE_KEYS
                else ""
            )
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} is not a field of this "
                f"response's data. Available at that level: "
                f"{', '.join(sorted(map(str, current))) or 'nothing'}.{envelope}"
            )
        return _resolve(current[step], path, rest, walked)
    if isinstance(current, list):
        if step == "*":
            return _each(current, path, rest, walked)
        if not step.lstrip("-").isdigit():
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} indexes a list of "
                f"{len(current)}, so that step has to be a number or *."
            )
        index = int(step)
        if not -len(current) <= index < len(current):
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} is out of range for a list of {len(current)}."
            )
        return _resolve(current[index], path, rest, walked)
    raise FieldPathError(
        f"{path!r} does not resolve: {'.'.join(walked[:-1])!r} is a value, not a field or a list."
    )


def _each(items: list[Any], path: str, rest: list[str], walked: list[str]) -> list[Any]:
    """``rest`` resolved on every item; one that lacks it is named, with how many hold it."""
    values: list[Any] = []
    missing: list[tuple[int, FieldPathError]] = []
    for index, item in enumerate(items):
        try:
            values.append(_resolve(item, path, rest, [*walked[:-1], str(index)]))
        except FieldPathError as error:
            missing.append((index, error))
    if not missing:
        return values
    index, first = missing[0]
    held = len(items) - len(missing)
    raise FieldPathError(
        f"{first} {len(missing)} of the {len(items)} items of {'.'.join(walked)!r} "
        f"{'lacks' if len(missing) == 1 else 'lack'} it, the first item {index}; "
        f"{held} {'holds' if held == 1 else 'hold'} it."
    )


@dataclass(frozen=True)
class Manual:
    """What a command reads, writes and implements, for ``--help --verbose``.

    The caller's reference for a command lives with its parser, so a command
    cannot be added without it and the help cannot drift from a copy kept
    elsewhere. ``detail`` is a paragraph for a command whose use the three
    lines do not cover.
    """

    reads: str
    writes: str
    decisions: str
    detail: str | None = None

    def lines(self) -> list[tuple[str, str]]:
        """The labelled lines the verbose help appends, in order."""
        lines = [("Reads", self.reads), ("Writes", self.writes), ("Decisions", self.decisions)]
        return lines + ([("Detail", self.detail)] if self.detail else [])


class _VerboseWithoutHelp(argparse.Action):
    """``--verbose`` named without ``--help``: refused, since only the help has it."""

    def __call__(self, parser: Any, namespace: Any, values: Any, option: Any = None) -> None:
        parser.error("--verbose goes with --help; a response has no verbose form")


class JsonArgumentParser(argparse.ArgumentParser):
    """An argument parser that reports usage errors in the response envelope.

    Argparse writes plain text to stderr and exits 2, which would break the
    promise that every invocation prints one JSON object to stdout.

    A subcommand's parser also carries its one-line ``summary`` and its
    :class:`Manual`; with ``verbose`` set, its help ends with the manual.
    """

    def __init__(
        self,
        *args: Any,
        command: str | None = None,
        summary: str | None = None,
        manual: Manual | None = None,
        add_help: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, add_help=False, **kwargs)
        if add_help:
            # -h and --verbose side by side, first in every options list.
            # main() strips --verbose where --help is present, so this action
            # runs only on a call that names it without --help.
            self.add_argument("-h", "--help", action="help", help="show this help message and exit")
            self.add_argument(
                "--verbose",
                action=_VerboseWithoutHelp,
                nargs=0,
                help="with --help: also what the command reads, writes and implements",
            )
        # The subcommand this parser belongs to, so a usage error names the
        # command the same way a successful call does. Argparse's own ``prog``
        # would say "gpx-to-trip inspect-route" where a result says
        # "inspect-route". The top-level parser has no subcommand and falls
        # back to the program name, since a call naming no valid subcommand
        # has none to report.
        self.command_name = command
        self.summary = summary
        self.manual = manual
        self.verbose = False

    def error(self, message: str) -> NoReturn:
        result = Result.input_error(self.command_name or self.prog, "invalid_arguments", message)
        emit(result.to_dict())
        raise SystemExit(EXIT_INPUT_ERROR)

    def format_help(self) -> str:
        text = super().format_help()
        if not (self.verbose and self.manual):
            return text
        width = self._get_formatter()._width
        blocks = [
            textwrap.fill(
                f"{label}: {value}", width=width, subsequent_indent="  ", break_on_hyphens=False
            )
            for label, value in self.manual.lines()
        ]
        return text + "\n" + "\n".join(blocks) + "\n"


def add_command(
    subparsers: Any,
    name: str,
    help_text: str,
    *,
    reads: str,
    writes: str,
    decisions: str,
    detail: str | None = None,
) -> argparse.ArgumentParser:
    """Add a subcommand whose usage errors report ``name`` as the command.

    ``help_text`` is the command's line in the top-level help and the opening
    of its own; ``reads``, ``writes`` and ``decisions`` are its manual, shown
    by ``--help --verbose``. Each is required, so a new command states them.
    """
    return subparsers.add_parser(
        name,
        command=name,
        description=help_text,
        summary=help_text,
        manual=Manual(reads=reads, writes=writes, decisions=decisions, detail=detail),
    )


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
