"""The subcommands that create, annotate and close a run directory."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.constants.runs import DEFAULT_RUNS_DIR, REQUIRED_FOR_COMPLETE
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.runs import (
    close_run,
    create_run,
    export_of_another_plan,
    missing_required_commands,
    open_run,
    slug_for_track,
)
from gpx_to_trip.steps.request import accounted, save_request, saved_data
from gpx_to_trip.types.result import Issue, Refusal, Result

__all__ = ["add_subcommands"]


def _add_new_run(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "new-run",
        "Create a timestamped run directory and copy the inputs into it.",
        reads="the request and the track",
        writes="runs/<timestamp>-<slug>/: input/, exports/, workers/, manifest.json",
        decisions="D-06, D-46",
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


# Set by the launcher that starts a planning session (scripts/runtime/plan_trip.sh):
# the coordinator's model, effort and session id, which no command can read for itself.
PLANNER_MODEL_ENV = "GPX_TO_TRIP_PLANNER_MODEL"
PLANNER_EFFORT_ENV = "GPX_TO_TRIP_PLANNER_EFFORT"
PLANNER_SESSION_ENV = "GPX_TO_TRIP_PLANNER_SESSION"


def _planner_setting(name: str) -> str | None:
    """The launcher's setting, or None where the session was started without it."""
    return os.environ.get(name, "").strip() or None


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
        planner_model=_planner_setting(PLANNER_MODEL_ENV),
        planner_effort=_planner_setting(PLANNER_EFFORT_ENV),
        planner_session=_planner_setting(PLANNER_SESSION_ENV),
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

# A phase spelled as the procedure's topic file names its step: a planner read
# corrections.md and was refused `--phase corrections`. Stored as the phase.
_PHASE_SPELLINGS = {"corrections": "correction"}


def _phase(value: str) -> str:
    return _PHASE_SPELLINGS.get(value, value)


def _add_append_note(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "append-note",
        "Append a working note to the run's notes.md and its event log.",
        reads="nothing",
        writes="notes.md, and an event",
        decisions="D-06c",
    )
    parser.add_argument(
        "--phase",
        required=True,
        type=_phase,
        choices=NOTE_PHASES,
        help="Which step this note belongs to (corrections reads as correction).",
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
        reads="the event log",
        writes="the manifest's status",
        decisions="D-06b, D-47",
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
    missing = missing_required_commands(run) if args.status == "complete" else []
    if missing:
        return Result.input_error(
            "close-run",
            "required_calls_missing",
            f"This run has no successful {', '.join(missing)} call, so it cannot close as "
            "complete: a call the run does not record did not happen as far as any reader "
            "of the run is concerned. Make the call with --run, or close the run as "
            "abandoned and say in a note where it stopped.",
            detail={"missing": missing, "required": list(REQUIRED_FOR_COMPLETE)},
        )

    # Before the close, not after it: a closed run takes no further export (D-47).
    stale = export_of_another_plan(run) if args.status == "complete" else None
    if stale is not None:
        exported = ", ".join(stale["exported"]) or "boundaries stated by hand"
        return Result.input_error(
            "close-run",
            "export_of_another_plan",
            f"The day GPX files are of {exported}, and the newest plan is {stale['plan']}, so "
            "the run is still open. Call export-days again, then close: a day that did not "
            "change keeps its file.",
            detail=stale,
        )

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


def _add_save_request(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-request",
        "Check a request drafted from the rider's own words and save it in a run.",
        reads="a request-record, or a request-amendment with --amend; the run's newest version",
        writes="input/request-record-v<N>.json",
        decisions="D-42, D-53, D-54, D-69, D-72, D-81, D-99",
    )
    parser.add_argument(
        "record",
        help=(
            "A request record: the request, plus what the rider said for each field it "
            "sets and why anything else was assumed. See schema --model request-record. "
            "A bare request is accepted too, and is then a request nothing accounts for."
        ),
    )
    parser.add_argument(
        "--amend",
        action="store_true",
        help=(
            "The file is a correction of the run's newest request record: only the fields it "
            "changes, each with its words. See schema --model request-amendment."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_save_request)


def _handle_save_request(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    try:
        document = json.loads(Path(args.record).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "save-request", "request_unreadable", f"Could not read the request record: {exc}"
        )
    payload = document.get("data", document) if isinstance(document, dict) else document
    return save_request(run, payload, draft=args.record, amend=args.amend)


def _add_query_request(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "query-request",
        "Read a saved request record as save-request answered it: its stop lines, locks and terms.",
        reads="the run's newest request record, or --version's",
        writes="nothing",
        decisions="D-02e, D-42, D-44",
        detail=(
            "The data save-request returned for that version, read and never checked again: "
            "stop_lines with each line's candidate_id, locked_decisions, open_questions, and "
            "the request itself by --field (request.day_terms). locks_checked_against is the "
            "version before it; track.resolved is resolved against the caller's directory, "
            "as every reader of the track resolves it."
        ),
    )
    parser.add_argument(
        "--version",
        type=int,
        default=None,
        help="The record input/request-record-v<N>.json to read (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_request)


def _handle_query_request(args: argparse.Namespace) -> Result:
    """A saved request record as ``save-request`` answered it, from ``saved_data``.

    Read alone: the checks ran when it was saved, and a record that passed them
    then is the run's request whatever a check says today (D-42). The version
    before it is the one its locks were checked against.
    """
    run = open_run(args.run)
    rows = sorted(run.documents("request-record"), key=lambda row: row.get("number") or 0)
    if not rows:
        raise Refusal(
            "request_missing",
            "This run holds no request record. Save one with save-request first.",
        )
    if args.version is None:
        row = rows[-1]
    else:
        row = next((r for r in rows if r.get("number") == args.version), None)
        if row is None:
            held = ", ".join(str(r.get("number")) for r in rows)
            raise Refusal(
                "request_version_unknown",
                f"This run holds no request record v{args.version}; its versions: {held}.",
            )
    version = int(row["number"])
    earlier = [r for r in rows if (r.get("number") or 0) < version]
    path = run.path / str(row["path"])
    record = RequestRecord.model_validate_json(path.read_text(encoding="utf-8"))
    track = Path(record.request.track)
    resolved = track if track.is_absolute() else Path.cwd() / track
    newest = int(rows[-1]["number"])
    return Result.ok(
        "query-request",
        (
            f"Request record v{version} of {newest} for {record.request.title!r}: "
            f"{accounted(record)}. Read from {row['path']}."
        ),
        saved_data(record, path, version, resolved, str(earlier[-1]["path"]) if earlier else None),
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_new_run(subparsers)
    _add_save_request(subparsers)
    _add_query_request(subparsers)
    _add_append_note(subparsers)
    _add_close_run(subparsers)
