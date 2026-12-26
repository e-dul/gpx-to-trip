"""Command line interface for the deterministic tools.

Every subcommand prints one JSON object to stdout, in the shape defined by
:class:`gpx_to_trip.types.result.Result`: a status, the command, a one-line message,
the command's data, and a list of issues. A caller reads the outcome from the
same place whatever it called, including when the call itself was wrong.

This is the interface an agent harness uses, which keeps the calculation and
validation logic free of any dependency on a harness or model provider.

Exit codes:
    0  status ok or warning
    1  the call could not be carried out: bad arguments, input, or I/O
    3  the checks ran and did not pass

Argparse failures are routed through the same envelope, so a usage error is
reported as JSON with exit 1 rather than as plain text with argparse's own
exit 2. ``--help`` and ``--version`` are the exception: those remain argparse's
own plain-text output, since they describe the tool rather than answer a call.

The help is the caller's reference. The top level lists the commands by
planning step and states once what every command shares: the envelope,
``--run``, ``--field`` and which commands use the network. A command's own help
is its arguments; ``--help --verbose`` adds what it reads, writes and
implements, and ``--field`` in full. ``--verbose`` means nothing without
``--help``, so it is refused there like any unknown argument.
"""

from __future__ import annotations

import argparse
import os
import sys
import textwrap
import time as time_module
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from gpx_to_trip import __version__
from gpx_to_trip.cli import adjust as cli_adjust
from gpx_to_trip.cli import deliverables as cli_deliverables
from gpx_to_trip.cli import local_facts as cli_local_facts
from gpx_to_trip.cli import merge_research as cli_merge_research
from gpx_to_trip.cli import places as cli_places
from gpx_to_trip.cli import plan as cli_plan
from gpx_to_trip.cli import prefetch as cli_prefetch
from gpx_to_trip.cli import query_places as cli_query_places
from gpx_to_trip.cli import research as cli_research
from gpx_to_trip.cli import research_plan as cli_research_plan
from gpx_to_trip.cli import route as cli_route
from gpx_to_trip.cli import run as cli_run
from gpx_to_trip.cli import stages as cli_stages
from gpx_to_trip.cli import stop_candidates as cli_stop_candidates
from gpx_to_trip.cli import worker_results as cli_worker_results
from gpx_to_trip.cli.parsing import (
    FieldPathError,
    JsonArgumentParser,
    add_field_option,
    emit,
    project,
)
from gpx_to_trip.cli.short import short, widened
from gpx_to_trip.constants.network import ENVIRONMENT
from gpx_to_trip.gpx_io import GpxError
from gpx_to_trip.recorded import RecordingMissing
from gpx_to_trip.runs import RunClosedError, open_run
from gpx_to_trip.types.result import (
    EXIT_CHECKS_FAILED,
    EXIT_INPUT_ERROR,
    EXIT_OK,
    Issue,
    Refusal,
    Result,
)
from gpx_to_trip.utils.output import dumps

__all__ = ["EXIT_CHECKS_FAILED", "EXIT_INPUT_ERROR", "EXIT_OK", "main"]


def main(argv: Sequence[str] | None = None, *, full: bool = False) -> int:
    """Entry point for the ``gpx-to-trip`` console script.

    ``full`` prints the whole data where the short view would be printed: for a
    caller in the same process that reads a response as data, a test or a
    replay, never a flag of the command line (the short view's ``omitted`` and
    ``--field`` are the caller's way to the rest).
    """
    arguments = list(sys.argv[1:] if argv is None else argv)
    verbose = VERBOSE in arguments and bool(HELP & set(arguments))
    if verbose:
        arguments = [argument for argument in arguments if argument != VERBOSE]
    parser = _build_parser(verbose=verbose)
    # Argparse's top-level parser rejects the arguments a subcommand left over,
    # after the subcommand is known, and would report the program as the
    # command; they are refused here under the subcommand's name (D-02).
    args, unrecognized = parser.parse_known_args(arguments)
    command = args.command
    if unrecognized:
        result = Result.input_error(
            command, "invalid_arguments", f"unrecognized arguments: {' '.join(unrecognized)}"
        )
        emit(result.to_dict())
        raise SystemExit(EXIT_INPUT_ERROR)

    refusal = _closed_run_refusal(args)
    if refusal is not None:
        # Refused before the handler and left unlogged: the log is a write too,
        # and a closed run takes none, whatever the command (D-47).
        result = refusal
    else:
        started = time_module.perf_counter()
        call = _dispatch(args)
        duration_ms = (time_module.perf_counter() - started) * 1000.0
        result = _record_call(args, call, _viewed(args, call, full=full), duration_ms)
    # Every response that named a run says which one, read from the manifest
    # rather than from the path the caller typed (D-46). Applied after the
    # recording, because a log failure rebuilds the result.
    if refusal is not None:
        result = _viewed(args, result, full=full)
    result = result.in_run(_named_run_id(args, result))
    emit(result.to_dict())
    return result.exit_code


def _closed_run_refusal(args: argparse.Namespace) -> Result | None:
    """The ``run_closed`` refusal of a call whose ``--run`` is closed, or None.

    One check before any handler, so no command has a case of its own: a read
    is refused as a write is, and a finished run is inspected on a copy
    (D-47). A ``--run`` that is not a run passes, for the handler to report.
    """
    run = getattr(args, "run", None)
    if not run:
        return None
    try:
        open_run(run).refuse_if_closed("this call was refused and nothing was recorded")
    except RunClosedError as exc:
        return Result.input_error(args.command, "run_closed", str(exc))
    except (OSError, ValueError):
        return None
    return None


def _dispatch(args: argparse.Namespace) -> Result:
    """Run the subcommand's handler, turning what it raises into a refusal."""
    command = args.command
    try:
        result = args.handler(args)
    except GpxError as exc:
        result = Result.input_error(command, "invalid_gpx", str(exc))
    except Refusal as exc:
        result = Result.input_error(command, exc.code, exc.message, exc.detail)
    except ValidationError as exc:
        result = Result.input_error(
            command,
            "invalid_plan",
            f"The input does not match the expected structure: {exc}",
        )
    except FileNotFoundError as exc:
        result = Result.input_error(command, "not_found", str(exc))
    except FileExistsError as exc:
        result = Result.input_error(command, "target_exists", str(exc))
    except RunClosedError as exc:
        # Refused at the write (D-47), so the envelope says which rule stopped
        # it rather than reporting a generic bad input.
        result = Result.input_error(command, "run_closed", str(exc))
    except RecordingMissing as exc:
        # A hole in a test's recordings, never a failed category or fetch (D-100).
        result = Result.input_error(
            command,
            "recording_missing",
            str(exc),
            detail={"service": exc.service, "recordings": str(exc.directory)},
        )
    except OSError as exc:
        # Unwritable directories, full disks, read-only filesystems. Without
        # this the process would exit on a traceback and print no JSON at all.
        result = Result.input_error(command, "io_error", str(exc))
    except ValueError as exc:
        result = Result.input_error(command, "invalid_input", str(exc))
    return result


def _run_dir(args: argparse.Namespace) -> Path | None:
    """The run the call named, resolved, for the short view's relative paths."""
    run = getattr(args, "run", None)
    return Path(run).resolve() if run else None


def _viewed(args: argparse.Namespace, result: Result, *, full: bool = False) -> Result:
    """The response the caller gets: its short view, or ``data`` narrowed to ``--field``.

    With no ``--field``, ``data`` is the command's short view (:mod:`.short`):
    what the next step reads, and the paths it left out in ``omitted``.

    ``--field`` reads the whole data and, where the short view adds a key the
    data lacks, that key too (:func:`.short.widened`): a key the caller saw in
    one response is one it can name in the next.

    The envelope keeps its five keys and only ``data`` narrows. The paths an
    item of a list lacked are counted in one ``field_absent`` info, so ``data``
    stays the projection. A path that does not resolve is a usage error,
    because a projection that answered a mistyped path with silence is the
    failure this option exists to remove. The call has run by then, and may
    have written a document, so the error keeps the call's own message and
    issues beside ``field_unknown``: a reply that read only as an error sent
    the caller calling again, each call a new version of what the first had
    written. A call that carries no data -- a refusal -- has nothing to project
    and is returned as it is: replacing it put ``field_unknown`` where
    ``run_closed`` was, and the caller retried other paths instead of stopping.

    The run records the call with this view's status, exit and issue codes,
    the ones the caller got, and the call's own message and size (D-02e).
    """
    paths = getattr(args, "field", None)
    if result.data is None or (not paths and full):
        return result
    if not paths:
        return replace(result, data=short(result.command, result.to_dict()["data"], _run_dir(args)))
    whole = result.to_dict()["data"]
    try:
        data, absent = project(
            widened(whole, short(result.command, whole, _run_dir(args))), list(paths)
        )
    except FieldPathError as exc:
        return Result(
            command=result.command,
            status="error",
            message=f"{exc} The call itself ran ({result.status}): {result.message}",
            data=None,
            issues=[
                *result.issues,
                Issue(
                    code="field_unknown",
                    severity="error",
                    message=str(exc),
                    detail={"path": exc.path},
                ),
            ],
            exit_code=EXIT_INPUT_ERROR,
            run_id=result.run_id,
        )
    if not absent:
        return replace(result, data=data)
    counts = "; ".join(f"{path}: {n}" for path, n in absent.items())
    note = Issue(
        code="field_absent",
        severity="info",
        message=(
            f"Some items of a list lack a path asked for, and their rows leave it out "
            f"(absent, not null): {counts}."
        ),
        detail={"absent": absent},
    )
    return replace(result, data=data, issues=[*result.issues, note])


VERBOSE = "--verbose"
HELP = frozenset({"-h", "--help"})

# The commands by planning step, as the top-level help lists them. Every
# registered command is in exactly one group; _build_parser refuses otherwise,
# so a new command is placed here or the CLI does not start.
COMMAND_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Open the run, take the request (§0, §1)", ("new-run", "save-request", "query-request")),
    ("Inspect the route (§2)", ("inspect-route",)),
    ("Discover places (§3)", ("find-places-along-route", "query-places")),
    (
        "Resolve what the rider named (§3.1)",
        ("resolve-stops", "save-stop-candidates", "settle-stop"),
    ),
    ("Propose stages and choose one (§4)", ("propose-stages", "select-variant", "query-stages")),
    (
        "Ask the rider, research (§4.1, §5)",
        (
            "rank-candidates",
            "query-ranking",
            "prefetch-references",
            "fit-stops",
            "save-research-plan",
            "save-worker-result",
            "merge-research",
            "query-research",
        ),
    ),
    ("Adjust the selected variant (§6)", ("adjust-variant", "query-break")),
    (
        "Save, validate, export, report (§8, §9)",
        ("save-plan", "validate-plan", "export-days", "save-report"),
    ),
    ("Close the run (§10)", ("close-run",)),
    ("At any step", ("schema", "append-note")),
    ("Development only", ("query-local-facts", "save-local-facts", "merge-local-facts")),
)

_SHARED = """\
Every command prints one JSON object: status (ok, warning or error, from the
gravest issue), command, run_id, message, data (null when the call could not
be carried out) and issues. Exit 0: ok or warning; 1: the call could not be
carried out; 3: the checks ran and did not pass.

  --run RUN     Record the call in the run's events.jsonl. Required where the
                run is the subject; elsewhere a call without it goes
                unrecorded.
  --field PATH  On every command: narrow data to the paths named, the rest of
                the envelope unchanged (<command> --help --verbose for the
                rules).

Network: find-places-along-route sends the route's coordinates to a public
Overpass server (data (c) OpenStreetMap contributors, ODbL);
prefetch-references and save-research-plan fetch the candidates' own
Wikipedia and website pages. Every other command is offline.

<command> --help for a command's arguments; <command> --help --verbose for
what it reads, writes and implements. docs/development/tools.md holds the
response contract and how a command is built."""


def _build_parser(verbose: bool = False) -> argparse.ArgumentParser:
    """The top-level parser, with every subcommand its module registers.

    Each command module registers its own subcommands, so adding one touches
    the module that owns the concern rather than a list here. The modules are
    asked in reading order: what a route is, what is along it, how a day is
    budgeted and assembled, what is saved and checked, and the run that holds
    all of it. ``verbose`` is ``--help --verbose``: each command's help then
    ends with its manual, and ``--field``'s help is given in full.
    """
    parser = JsonArgumentParser(
        prog="gpx-to-trip",
        description="Deterministic route, schedule, validation, and export tools.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"gpx-to-trip {__version__}")
    subparsers = parser.add_subparsers(
        dest="command", required=True, metavar="<command>", help="one of the commands below"
    )

    cli_route.add_subcommands(subparsers)
    cli_places.add_subcommands(subparsers)
    cli_query_places.add_subcommands(subparsers)
    cli_stop_candidates.add_subcommands(subparsers)
    cli_stages.add_subcommands(subparsers)
    cli_adjust.add_subcommands(subparsers)
    cli_research.add_subcommands(subparsers)
    cli_prefetch.add_subcommands(subparsers)
    cli_research_plan.add_subcommands(subparsers)
    cli_worker_results.add_subcommands(subparsers)
    cli_merge_research.add_subcommands(subparsers)
    cli_plan.add_subcommands(subparsers)
    cli_deliverables.add_subcommands(subparsers)
    cli_run.add_subcommands(subparsers)
    cli_local_facts.add_subcommands(subparsers)

    # --field is added here, once, for every subcommand a module registered,
    # rather than by each parser declaring it: it is a property of the
    # envelope and not of any command's own arguments (D-02e), so a new
    # subcommand gets it by existing and a reader finds it in every --help.
    for name, subparser in subparsers.choices.items():
        add_field_option(subparser, verbose=verbose, command=name)
        subparser.verbose = verbose

    parser.epilog = _command_list(subparsers.choices) + "\n\n" + _SHARED
    return parser


def _command_list(commands: dict[str, Any]) -> str:
    """The top-level help's commands, by planning step, each with its line."""
    grouped = [name for _, names in COMMAND_GROUPS for name in names]
    if sorted(grouped) != sorted(commands):
        raise RuntimeError(
            "COMMAND_GROUPS and the registered commands differ: "
            f"{sorted(set(grouped) ^ set(commands))}"
        )
    blocks = []
    for title, names in COMMAND_GROUPS:
        lines = [f"{title}:"]
        for name in names:
            summary = commands[name].summary or ""
            lines.append(
                textwrap.fill(
                    summary,
                    width=79,
                    initial_indent=f"  {name:<24}",
                    subsequent_indent=" " * 26,
                    break_on_hyphens=False,
                )
            )
        blocks.append("\n".join(lines))
    return "commands, by planning step:\n\n" + "\n\n".join(blocks)


def _record_call(
    args: argparse.Namespace, call: Result, seen: Result, duration_ms: float
) -> Result:
    """Record this call in the run's event log, when the call named a run.

    Every subcommand is logged from here rather than by each handler, so the
    log also covers the calls that failed, which are the ones most worth seeing
    afterwards. Argparse failures are the exception: they are rejected before
    the arguments are parsed, so no run is known. The arguments are recorded as
    given -- paths, spans, and parameters -- never file contents.

    ``call`` is what the handler returned and ``seen`` what the caller gets
    (:func:`_viewed`). The event keeps the call's message and response size,
    and takes the status, exit and issue codes the caller got, so a
    ``--field`` refused after the call ran reads as the caller saw it, with the
    path refused (D-02e).

    Returns ``seen``. A log that cannot be written, including a ``--run``
    pointing at something that is not a run, is reported as a warning on an
    otherwise clean call: losing the record silently would make the log
    untrustworthy. It never turns a usable result into a failure.
    """
    run_path = _run_for_logging(args, call)
    if run_path is None:
        return seen

    refused = next(
        (issue.detail.get("path") for issue in seen.issues if issue.code == "field_unknown"),
        None,
    )
    try:
        open_run(run_path).append_event(
            "tool_call",
            command=call.command,
            status=seen.status,
            exit_code=seen.exit_code,
            duration_ms=round(duration_ms, 1),
            response_bytes=len(dumps(call.to_dict()).encode("utf-8")),
            message=call.message,
            issue_codes=[issue.code for issue in seen.issues],
            args=_logged_arguments(args),
            # The path a projection refused: the codes say that one was (D-02e).
            **({"refused_path": refused} if refused else {}),
            # A call answered from recordings says so, and which (D-100).
            **({"replayed": os.environ[ENVIRONMENT]} if os.environ.get(ENVIRONMENT) else {}),
        )
    except OSError as exc:
        if seen.exit_code != EXIT_OK:
            return seen
        return Result.from_issues(
            seen.command,
            seen.message,
            seen.data,
            [
                *seen.issues,
                Issue(
                    code="run_log_unwritable",
                    severity="warning",
                    message=f"The call succeeded but could not be recorded in the run log: {exc}",
                    detail={"run": str(run_path)},
                ),
            ],
            run_id=seen.run_id,
        )

    return seen


def _named_run_id(args: argparse.Namespace, result: Result) -> str | None:
    """The ``run_id`` of the run this call named, or None where it named none.

    The manifest's own field, not the directory name and not the ``--run``
    argument: ``--run`` is a path (D-46), and a path a caller typed is not an
    identity. A path that is not a run, or a manifest that cannot be read,
    leaves it None -- the call is already reported as a failure or carries
    ``run_log_unwritable``, and a guessed id would be worse than none.
    """
    run_path = _run_for_logging(args, result)
    if run_path is None:
        return None
    try:
        return open_run(run_path).run_id
    except (OSError, ValueError):
        return None


def _run_for_logging(args: argparse.Namespace, result: Result) -> Path | None:
    """The run directory this call should be logged into, if any.

    ``new-run`` has no run to be given: it logs its own creation into the run
    it just made. Every other subcommand logs only when ``--run`` says where.
    """
    if result.command == "new-run":
        path = (result.data or {}).get("path")
        return Path(path) if path else None

    run = getattr(args, "run", None)
    return Path(run) if run else None


# Arguments that say where to log or how to dispatch, rather than what the
# call did. Recording them would add noise to every event. ``text`` is a note's
# prose, which belongs in notes.md and in the note event, not in both.
_UNLOGGED_ARGUMENTS = frozenset({"command", "handler", "run", "text"})


def _logged_arguments(args: argparse.Namespace) -> dict[str, Any]:
    """The call's arguments, as the event log records them."""
    return {
        name: value
        for name, value in sorted(vars(args).items())
        if name not in _UNLOGGED_ARGUMENTS and value is not None
    }


if __name__ == "__main__":
    raise SystemExit(main())
