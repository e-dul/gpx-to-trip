"""The parser every command is built on, and what it prints.

Usage errors reported in the response envelope, each command's one line and
its manual for ``--help --verbose``, ``emit`` for the one JSON object a call
prints, and the options every command shares: ``--run`` and ``--field`` with
its projection over a response's ``data`` (D-02e), and the options several
share, ``--places``, ``--bin-km`` and ``--ascent-threshold-m``: each declared
once here, the command passing in what is its own (why it reads the option, a
default of its own). Split from ``cli.support``, which keeps what a handler
needs to read a run.
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from dataclasses import dataclass
from typing import Any, NoReturn

from gpx_to_trip.types.result import EXIT_INPUT_ERROR, Result
from gpx_to_trip.utils.geo import DEFAULT_ASCENT_THRESHOLD_M
from gpx_to_trip.utils.output import dumps

__all__ = [
    "FIELD_EXAMPLES",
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
    """A ``--field`` path that does not resolve against a response's data.

    ``path`` is the path as the caller gave it: the run's event records it
    (D-02e), since the message is for the caller and not a key to group by.
    """

    def __init__(self, message: str, path: str) -> None:
        super().__init__(message)
        self.path = path


# The envelope's keys besides ``data``. A path naming one is the caller
# reaching for the envelope, which ``--field`` never narrows: the error says
# so, since one run asked for ``message`` five times in one call.
ENVELOPE_KEYS = frozenset({"status", "command", "run_id", "message", "issues"})

FIELD_HELP = (
    "Print only these paths of the response's data, repeatable: a dotted path "
    "relative to data, with list indexes, as in stops.0.at_km, or * for every item "
    "of a list. A list a * steps into comes back as rows, one object an item, at "
    "every * and for one path as for several: places.*.name and places.*.at_km give "
    "places, a list of objects with name and at_km; topics.*.topic with "
    "topics.*.places.*.name gives topics, each with its topic and its places' names. "
    "An item lacking a path leaves it out of its row, and a field_absent info counts "
    "those items. The envelope is unchanged -- status, command, message and issues "
    "are all still there. A path no item holds, or that does not resolve, is an error "
    "naming the keys at that level, so a mistyped field cannot read as a missing figure."
)

FIELD_HELP_SHORT = (
    "Print only these paths of data, repeatable; a path this response does not hold is "
    "refused with the keys it has (--help --verbose for the rules)."
)

# An example path per command, one that resolves on that command's own data: the
# short help printed one example for every command, and a run tried it three
# times on query-stages, whose data it did not fit (20261223T082700Z). A command
# with no example here prints none rather than one that misleads; each is tested.
# An example a command's other flags shape names them after the path, in brackets:
# schema's data is one model's, and `$defs` alone was refused three times in a run.
# query-local-facts' country help named chains.Żabka, a chain the store does not hold.
FIELD_EXAMPLES = {
    "propose-stages": "variants.*.days.*.finish_time",
    "query-stages": "variant.days.*.stops.*.name",
    "schema": "models.plan.schema.$defs.DayPlan.properties (with --model plan)",
    "query-local-facts": "chains.Biedronka (with the country PL)",
}


def add_field_option(
    parser: argparse.ArgumentParser, verbose: bool = False, command: str | None = None
) -> None:
    """Add ``--field``, the read-only projection over a response's ``data``.

    Registered once for every subcommand from :mod:`gpx_to_trip.cli` rather
    than declared per command: it is a property of the envelope (D-02e), so a
    command that returns data gets it by existing and cannot forget it. Its
    help is one line, with the command's own example path where
    ``FIELD_EXAMPLES`` holds one, and the rules with ``--help --verbose``.
    """
    example = FIELD_EXAMPLES.get(command or "")
    short = FIELD_HELP_SHORT + (f" For example: {example}." if example else "")
    parser.add_argument(
        "--field",
        action="append",
        default=None,
        metavar="PATH",
        help=FIELD_HELP if verbose else short,
    )


def project(data: Any, paths: list[str]) -> tuple[dict[str, Any], dict[str, int]]:
    """The values at ``paths`` within ``data``, and how many items lacked each path.

    Read-only and data-relative: nothing above ``data`` is addressable, because
    `status` and `issues` are in every response anyway and a projection that
    could drop them is how a warning goes unread (D-02e).

    **Rows at every ``*``.** A list a ``*`` steps into comes back as rows, one
    object an item, keyed by the list's path; each row holds the rest of every
    path under that ``*``, and a rest with a ``*`` of its own is rows again.
    ``topics.*.topic`` with ``topics.*.places.*.name`` gives ``{"topics":
    [{"topic": ..., "places": [{"name": ...}]}]}``, the same shape for one path
    as for several. A path with no ``*`` is keyed by itself, a value; a path
    ending in ``*`` is the list whole. A path under another path named is in
    that one's value already, so the wider one is kept.

    **Absent is not unknown.** An item lacking a path's rest leaves it out of
    its row, and the second value counts, per path, the items that lacked it:
    the items of a list may differ in their keys, as a resolution's outcome
    does. A path no item holds, or one that does not resolve outside any
    ``*``, raises :class:`FieldPathError` rather than resolving to ``None``:
    an unknown figure and a figure that is unknown are different answers. A
    value that is ``None`` is a value.
    """
    tally: dict[str, _Tally] = {path: _Tally() for path in paths}
    covered = [path for path in paths if any(path.startswith(f"{other}.") for other in paths)]
    for path in covered:
        # Checked so a mistyped narrower path still fails, then left out of the view.
        _rows(data, [(path, path.split("."))], [], False, tally)
    kept = [path for path in paths if path not in covered]
    projected = _rows(data, [(path, path.split(".")) for path in kept], [], False, tally)
    for path in paths:
        if tally[path].held == 0 and tally[path].first is not None:
            first = tally[path].first
            raise FieldPathError(
                f"{first} No item holds it: {tally[path].absent} lacked it."
                if tally[path].absent > 1
                else str(first),
                path,
            )
    return projected, {path: t.absent for path, t in tally.items() if t.absent}


@dataclass
class _Tally:
    """One path's outcome across the items it was read on."""

    held: int = 0
    absent: int = 0
    first: FieldPathError | None = None


def _rows(
    current: Any,
    entries: list[tuple[str, list[str]]],
    walked: list[str],
    lenient: bool,
    tally: dict[str, _Tally],
) -> dict[str, Any]:
    """``entries`` (a path and its steps left) read from ``current``, as one row.

    Steps up to a path's first ``*`` name the row's key; the paths sharing it
    are read on every item of that list, each item a row (``lenient``: a path
    an item lacks is left out of the row and counted). Outside any ``*`` a
    path that does not resolve raises.
    """
    row: dict[str, Any] = {}
    groups: dict[str, list[tuple[str, list[str]]]] = {}
    for path, steps in entries:
        if "*" not in steps or steps[-1] == "*" and steps.count("*") == 1:
            try:
                row[".".join(steps)] = _resolve(current, path, steps, walked)
                tally[path].held += 1
            except FieldPathError as error:
                if not lenient:
                    raise
                _absent(tally[path], error)
            continue
        star = steps.index("*")
        groups.setdefault(".".join(steps[:star]), []).append((path, steps))
    for key, members in groups.items():
        prefix = key.split(".")
        try:
            items = _resolve(current, members[0][0], prefix, walked)
            if not isinstance(items, list):
                _resolve(items, members[0][0], ["*"], [*walked, *prefix])
        except FieldPathError as error:
            if not lenient:
                raise
            for path, _ in members:
                _absent(tally[path], error)
            continue
        rest = [(path, steps[len(prefix) + 1 :]) for path, steps in members]
        row[key] = [
            _rows(item, rest, [*walked, *prefix, str(index)], True, tally)
            for index, item in enumerate(items)
        ]
    return row


def _absent(tally: _Tally, error: FieldPathError) -> None:
    tally.absent += 1
    if tally.first is None:
        tally.first = error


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
                f"{', '.join(sorted(map(str, current))) or 'nothing'}.{envelope}",
                path,
            )
        return _resolve(current[step], path, rest, walked)
    if isinstance(current, list):
        if step == "*" and not rest:
            return current
        if not step.lstrip("-").isdigit():
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} indexes a list of "
                f"{len(current)}, so that step has to be a number or *.",
                path,
            )
        index = int(step)
        if not -len(current) <= index < len(current):
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} is out of range for a list of {len(current)}.",
                path,
            )
        return _resolve(current[index], path, rest, walked)
    raise FieldPathError(
        f"{path!r} does not resolve: {'.'.join(walked[:-1])!r} is a value, not a field or a list.",
        path,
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


def add_places_option(
    parser: argparse.ArgumentParser, why: str = "", default: str = "the run's newest"
) -> None:
    """Add ``--places``, a discovery pass in the run; ``why`` is why the command reads it."""
    parser.add_argument(
        "--places",
        default=None,
        help=f"A discovery pass in the run, a places.json find-places-along-route wrote "
        f"(default: {default})." + (f" {why}" if why else ""),
    )


def add_bin_km_option(
    parser: argparse.ArgumentParser, default: float, of: str, why: str = ""
) -> None:
    """Add ``--bin-km``, the width of the bins ``of`` names; each command keeps its own default."""
    parser.add_argument(
        "--bin-km",
        type=float,
        default=default,
        help=f"Width of one bin of {of}, in km (default: {default})." + (f" {why}" if why else ""),
    )


def add_ascent_threshold_option(parser: argparse.ArgumentParser, why: str = "") -> None:
    """Add ``--ascent-threshold-m``, below which a change in height is noise."""
    parser.add_argument(
        "--ascent-threshold-m",
        type=float,
        default=DEFAULT_ASCENT_THRESHOLD_M,
        help="Elevation change below this is treated as noise and not counted as ascent "
        f"(default: {DEFAULT_ASCENT_THRESHOLD_M})." + (f" {why}" if why else ""),
    )
