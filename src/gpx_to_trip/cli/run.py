"""The subcommands that create, annotate and close a run directory."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import call_parameters, revision_unchanged
from gpx_to_trip.constants.runs import DEFAULT_RUNS_DIR, REQUIRED_FOR_COMPLETE
from gpx_to_trip.constants.stops import LOCKED_DECISIONS
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.request.draft import drafted_record, refusal_reason, set_fields
from gpx_to_trip.request.review import save_issues
from gpx_to_trip.resolve import stop_lines
from gpx_to_trip.runs import (
    close_run,
    create_run,
    missing_required_commands,
    open_run,
    slug_for_track,
)
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.clock import date_text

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
    """Validate a drafted request and write it into the run as its own input.

    §1 takes the rider's own words, not a JSON file, so the request a run plans
    from is normally one the agent drafted for them. That is fine and it is
    also where the fault lives: a limit the rider stated and a limit the
    planner supplied are the same field in a ``TripRequest``, and §1's whole
    instruction is not to plan around a silence. So the record says which is
    which, this refuses one that leaves a value unaccounted for, and the run
    carries the answer where a reader and a check can both see it (D-42).
    """
    run = open_run(args.run)
    try:
        document = json.loads(Path(args.record).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "save-request", "request_unreadable", f"Could not read the request record: {exc}"
        )
    payload = document.get("data", document) if isinstance(document, dict) else document
    # The previous version is the run's newest, read before this one is
    # written: an amendment applies to it, and a new version keeps its locks.
    previous_row = run.latest_document("request-record")
    previous = previous_path = None
    if previous_row is not None:
        previous_path = previous_row["path"]
        previous = RequestRecord.model_validate(
            json.loads((run.path / previous_path).read_text(encoding="utf-8"))
        )
    record, drafted = drafted_record(payload, str(args.record), previous, args.amend)
    if record is None:
        return Result.from_issues(
            "save-request", "Refused to amend the request. Nothing was written.", None, drafted
        )

    # Whether the track resolves is decided here, where the filesystem is, and
    # refused here too: a path that resolves to nothing fails at §2 and at
    # every step after it, so the cheapest place to catch it is before the run
    # has spent a query or a retrieval on it.
    track = Path(record.request.track)
    resolved = track if track.is_absolute() else Path.cwd() / track
    # The draft's repairs (D-96) are said beside what the review finds.
    issues = [*drafted, *save_issues(record, previous, previous_path, resolved.is_file())]
    if any(issue.severity == "error" for issue in issues):
        return Result.from_issues(
            "save-request",
            (
                f"Refused to save the request: {refusal_reason(issues)}. Nothing was "
                "written, and the fix is to ask the rider rather than to fill the field in."
            ),
            None,
            issues,
        )

    # A revision: each save supersedes the last, and both survive (D-42, D-44).
    # The draft lives outside the run by design, so it is a parameter of the
    # call rather than a `derived_from` -- that relation names run documents.
    document = run.write_revision(
        "request-record",
        record.model_dump(mode="json"),
        directory="input",
        parameters=call_parameters(args, *(("record", "amend") if args.amend else ("record",))),
        # An amendment is the previous version with the correction applied, so
        # it names that version; a whole record stands on its own.
        derived_from=[previous_path] if args.amend and previous_path else (),
    )
    return Result.from_issues(
        "save-request",
        _saved_message(record, document),
        _saved_data(record, document.path, document.number, resolved, previous_path),
        [*issues, *revision_unchanged(document)],
    )


def _saved_message(record: RequestRecord, document: Document) -> str:
    return (
        f"Saved the request for {record.request.title!r}: {_accounted(record)}. {document.stated}."
    )


def _accounted(record: RequestRecord) -> str:
    """How the record accounts for its values, as both commands' messages say it."""
    return (
        f"{len(record.stated)} field(s) and "
        f"{sum(len(items) for items in record.quotes.values())} list item(s) in the rider's "
        "own words, "
        f"{len(record.derived)} worked out from their words, "
        f"{len(record.assumed)} assumed and labelled, "
        f"{len(record.open_questions)} question(s) still open"
    )


def _saved_data(
    record: RequestRecord, path: Path, version: int, resolved: Path, previous_path: str | None
) -> dict[str, Any]:
    """What ``save-request`` answers, and ``query-request`` for a saved version."""
    return {
        "path": str(path),
        "version": version,
        "request": record.request.model_dump(mode="json"),
        # The resolved path as well as the rider's own spelling of it: the
        # request records what they gave (§1), and a later call needs one that
        # works from wherever it runs.
        "track": {"given": record.request.track, "resolved": str(resolved.resolve())},
        # The ride date with its weekday, as the report states it; null where the
        # request fixes none (request_has_no_start_date).
        "start_date_text": date_text(record.request.start_date),
        "fields_with_a_value": set_fields(record.request),
        "stated": sorted(record.stated),
        "quoted_items": {key: len(items) for key, items in sorted(record.quotes.items())},
        "replaces": [entry.model_dump(mode="json") for entry in record.replaces],
        "derived": sorted(record.derived),
        "assumed": sorted(record.assumed),
        "open_questions": list(record.open_questions),
        LOCKED_DECISIONS: list(record.request.locked_decisions),
        # The id a stop reading names each line by (resolve-stops).
        "stop_lines": stop_lines(record.request),
        "released": [release.line for release in record.released],
        "locks_checked_against": previous_path,
        "source": record.source,
        "note": (
            "Saving checks that every value in the request is the rider's, is worked out from "
            "their words, or is labelled as assumed. It establishes nothing about whether the request is a good trip, and "
            "an assumption recorded here still has to reach the plan's own assumptions."
        ),
    }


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
    """A saved request record as ``save-request`` answered it, from ``_saved_data``.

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
            f"{_accounted(record)}. Read from {row['path']}."
        ),
        _saved_data(record, path, version, resolved, str(earlier[-1]["path"]) if earlier else None),
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_new_run(subparsers)
    _add_save_request(subparsers)
    _add_query_request(subparsers)
    _add_append_note(subparsers)
    _add_close_run(subparsers)
