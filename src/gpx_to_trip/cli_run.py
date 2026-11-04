"""The subcommands that create, annotate and close a run directory."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
from typing import Any

from .cli_support import add_command, add_run_option
from .result import Issue, Result
from .runs import DEFAULT_RUNS_DIR, close_run, create_run, open_run, slug_for_track

__all__ = ["add_subcommands"]


def _add_new_run(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "new-run",
        "Create a timestamped run directory and copy the inputs into it.",
    )
    parser.add_argument(
        "--slug",
        default=None,
        help="Short name for the run (default: the track filename).",
    )
    parser.add_argument("--request", default=None, help="Path to a request JSON file.")
    parser.add_argument("--track", default=None, help="Path to the GPX track.")
    parser.add_argument("--runs-dir", default=DEFAULT_RUNS_DIR)
    parser.set_defaults(handler=_handle_new_run)


def _git_output(package_dir: Path, *arguments: str) -> str | None:
    """One git command's stdout, or ``None`` if it could not be run."""
    try:
        finished = subprocess.run(
            ["git", *arguments],
            cwd=package_dir,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return finished.stdout if finished.returncode == 0 else None


def _source_provenance() -> tuple[str | None, bool | None]:
    """The commit this code was run from, and whether its tree was modified.

    Both are unknown outside a checkout: a deployed package has no repository
    to ask, and `tool_version` identifies the code in that case. Unknown is
    reported as unknown (D-04); nothing here guesses a commit.

    The lookup is anchored to this package's own directory, not the process
    working directory. A call made from inside an unrelated repository would
    otherwise record that repository's commit, and a provenance that is wrong
    is worse than one that is absent, because nothing later can tell.
    """
    package_dir = Path(__file__).resolve().parent
    toplevel = _git_output(package_dir, "rev-parse", "--show-toplevel")
    if toplevel is None or not package_dir.is_relative_to(Path(toplevel.strip())):
        return None, None
    commit = _git_output(package_dir, "rev-parse", "HEAD")
    status = _git_output(package_dir, "status", "--porcelain")
    if commit is None or status is None:
        return None, None
    return commit.strip(), bool(status.strip())


def _handle_new_run(args: argparse.Namespace) -> Result:
    slug = args.slug
    if slug is None:
        if args.track is None:
            raise ValueError("Pass --slug, or --track to name the run after the track.")
        slug = slug_for_track(args.track)

    source_commit, source_dirty = _source_provenance()
    run = create_run(
        slug=slug,
        runs_dir=args.runs_dir,
        request_path=args.request,
        track_path=args.track,
        source_commit=source_commit,
        source_dirty=source_dirty,
    )
    data = {
        "run_id": run.run_id,
        "path": str(run.path),
        "status": "in_progress",
        "input_dir": str(run.input_dir),
        "exports_dir": str(run.exports_dir),
        "workers_dir": str(run.workers_dir),
        "manifest": str(run.manifest_path),
        "events": str(run.events_path),
        "notes": str(run.notes_path),
    }
    message = (
        f"Created run {run.run_id} at {run.path}. "
        "Pass --run to record later calls in its event log."
    )
    return Result.ok("new-run", message, data)


# The steps of the trip-planning procedure, so a note says which part of
# planning it belongs to, plus "lesson" for an observation worth carrying
# beyond this run.
NOTE_PHASES = (
    "request",
    "route",
    "discovery",
    "stages",
    "research",
    "schedule",
    "validation",
    "report",
    "correction",
    "lesson",
)


def _add_append_note(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "append-note",
        "Append a working note to the run's notes.md and its event log.",
    )
    parser.add_argument(
        "--phase", required=True, choices=NOTE_PHASES, help="Which step this note belongs to."
    )
    parser.add_argument(
        "--text",
        required=True,
        help=(
            "The note. Record why a decision was made, what was rejected, and what is still "
            "unresolved. Anything the plan depends on belongs in the plan as well."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_append_note)


def _handle_append_note(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    event = run.append_note(phase=args.phase, text=args.text)

    data = {
        "run_id": run.run_id,
        "notes": str(run.notes_path),
        "phase": args.phase,
        "seq": event["seq"],
    }
    issues = []
    if args.phase == "lesson":
        issues.append(
            Issue(
                code="lesson_not_yet_promoted",
                severity="info",
                message=(
                    "Recorded in this run only. A lesson that should change how planning works "
                    "has to be promoted into docs/trip-planning/lessons.md by a person."
                ),
            )
        )
    return Result.from_issues(
        "append-note",
        f"Appended a {args.phase} note to {run.notes_path}.",
        data,
        issues,
    )


def _add_close_run(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "close-run",
        "Record that a run is finished, and whether it completed or was abandoned.",
    )
    parser.add_argument(
        "--status",
        required=True,
        choices=("complete", "abandoned"),
        help="How the run ended. A run stays in_progress until this is set.",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_close_run)


def _handle_close_run(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    manifest = close_run(run, status=args.status)

    data = {
        "run_id": run.run_id,
        "status": manifest["status"],
        "closed_at": manifest["closed_at"],
        "artifacts": manifest["artifacts"],
    }
    return Result.ok(
        "close-run",
        f"Closed run {run.run_id} as {manifest['status']} with "
        f"{len(manifest['artifacts'])} artifacts.",
        data,
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_new_run(subparsers)
    _add_append_note(subparsers)
    _add_close_run(subparsers)
