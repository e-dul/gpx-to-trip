"""The subcommands that match the stops the rider named to a discovery pass (§3.1, D-55): resolve them, save the agent's reading, settle one."""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import (
    call_parameters,
    outside_run_issues,
    read_discovered,
    read_model,
    revision_unchanged,
    run_sources,
)
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.models.stop_candidates import StopCandidates, StopReadings
from gpx_to_trip.request.versions import line_successors
from gpx_to_trip.research.merge import prefetch_names
from gpx_to_trip.resolve import (
    check_candidate,
    minutes_source_issues,
    named_by_research,
    parse_place_ref,
    read_lines,
    resolve_stops,
    revise_candidates,
    revised_ids,
    settled,
    settled_outcome,
    stop_lines,
)
from gpx_to_trip.resolve_match import stop_window_km
from gpx_to_trip.route_table import density_bins_from_rows, pass_areas
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.stage.readings import route_windows
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Refusal, Result
from gpx_to_trip.types.runs import DocumentRead
from gpx_to_trip.types.stops import Resolution

__all__ = ["add_subcommands"]


def _read_draft(path: str, model: Any) -> Any:
    """The agent's draft, or the refusal that says why it is not one."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refusal("draft_unreadable", f"Could not read {path}: {exc}") from exc
    payload = document.get("data", document) if isinstance(document, dict) else document
    return model.model_validate(payload)


def _read_request(run: Run, given: str | None) -> tuple[DocumentRead, TripRequest]:
    read = document_read(run, "request-record", given)
    if read.path is None:
        raise Refusal(
            "request_missing",
            "This run holds no request record, so there is no line to resolve. Run "
            "save-request first.",
        )
    record = read_model(
        read.path, RequestRecord, "request_unreadable", f"the request record {read.path}"
    )
    return read, record.request


def _read_pass(run: Run, given: str | Path | None) -> tuple[DocumentRead, Discovered]:
    read = document_read(run, "places", given)
    if read.path is None:
        raise Refusal(
            "places_unreadable",
            "This run holds no discovery pass, so there is nothing to resolve a stop against. "
            "Run find-places-along-route first.",
        )
    try:
        return read, read_discovered(run, read.path)
    except (OSError, ValueError, KeyError) as exc:
        raise Refusal(
            "places_unreadable", f"Could not read discovered places from {read.path}: {exc}"
        ) from exc


def _pass_rows(run: Run, places_read: DocumentRead) -> list[dict[str, Any]]:
    """The route-bins table built from the pass, as its rows; empty where it has none."""
    if places_read.path is None or places_read.row is None:
        return []
    built = [
        row
        for row in run.documents("route-bins")
        if places_read.row.get("path") in (row.get("derived_from") or [])
    ]
    if not built:
        return []
    try:
        rows = json.loads((run.path / str(built[-1]["path"])).read_text(encoding="utf-8"))["bins"]
    except (OSError, ValueError, KeyError):
        return []
    return rows


def _pass_windows(run: Run, places_read: DocumentRead, rows: list[dict[str, Any]]) -> list[Any]:
    """The pass's labelled D-27 windows, from the route-bins table built from it.

    What a town's extent is read from (D-83). Empty where the
    pass has no table, and a town's places are then those near its node.
    """
    if not rows:
        return []
    return route_windows(density_bins_from_rows(rows), read_discovered(run, places_read.path))


def _newer_request(run: Run, read: DocumentRead) -> str | None:
    """The run's newest request record, where it is not the one read."""
    newest = run.latest_document("request-record")
    if newest is None or read.row is None or newest.get("path") == read.row.get("path"):
        return None
    return str(newest.get("path"))


def _write_candidates(
    command: str,
    run: Run,
    resolution: Resolution,
    *,
    request_read: DocumentRead,
    places_read: DocumentRead,
    window_km: float | None,
    parameters: dict[str, Any],
    derived_from: list[str],
    lead: str,
    extra: Mapping[str, Any],
) -> Result:
    if resolution.refused:
        return Result.from_issues(
            command,
            f"Refused: {resolution.issues[0].message} Nothing was written.",
            None,
            resolution.issues,
        )
    merged_read, names = _research_names(run)
    if names:
        resolution = replace(resolution, candidates=named_by_research(resolution.candidates, names))
        if merged_read.row is not None:
            derived_from = [*derived_from, str(merged_read.row["path"])]
    document = StopCandidates(
        request_record=str((request_read.row or {}).get("path")),
        places=str((places_read.row or {}).get("path")),
        window_km=window_km,
        candidates=resolution.candidates,
    )
    written = run.write_revision(
        "stop-candidates",
        document.model_dump(mode="json"),
        directory="stops",
        parameters=parameters,
        derived_from=derived_from,
    )
    counts = resolution.counts()
    message = (
        f"{lead} {len(resolution.candidates)} line(s): {counts['place']} matched a place, "
        f"{counts['position']} a position, "
        + (f"{counts['area']} a night's overnight area, " if counts.get("area") else "")
        + f"{counts['unresolved']} unresolved"
        + (
            " -- each with the options it considered, for the agent or the rider to settle"
            if counts["unresolved"]
            else ""
        )
        + f". {written.stated}."
    )
    data = {
        **resolution.to_dict(),
        "path": str(written.path),
        "version": written.number,
        "request_record": request_read.to_dict(),
        "places_read": places_read.to_dict(),
        "window_km": window_km,
        **extra,
    }
    return Result.from_issues(
        command, message, data, [*resolution.issues, *revision_unchanged(written)]
    )


def _research_names(run: Run) -> tuple[DocumentRead, dict[tuple[str, int], str]]:
    """The run's newest merge, and the places it names from the prefetch, by reference (D-41)."""
    read = document_read(run, MERGED_CANDIDATES)
    if read.path is None:
        return read, {}
    try:
        merged = MergedCandidates.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refusal(
            "research_unreadable", f"Could not read the run's research from {read.path}: {exc}."
        ) from exc
    return read, prefetch_names(merged)


def _held_line_ids(run: Run) -> set[str]:
    """The id of every stop line any request version of the run holds.

    What tells a reading of a line edited or dropped since, which a readings
    draft's repair drops, from an id the run never held, which is refused (D-96).
    """
    ids: set[str] = set()
    for row in run.documents("request-record"):
        record = read_model(
            run.path / str(row.get("path")),
            RequestRecord,
            "request_unreadable",
            f"the request record {row.get('path')}, whose lines a reading may still name",
        )
        ids.update(line["candidate_id"] for line in stop_lines(record.request))
    return ids


def _previous_candidates(run: Run) -> tuple[DocumentRead | None, StopCandidates | None]:
    """The run's newest stop candidates, whose decided outcomes a new call keeps.

    None where the run holds none yet. An unreadable version is refused rather
    than skipped: skipping it would drop its decisions in silence (D-55).
    """
    read = document_read(run, "stop-candidates")
    if read.path is None:
        return None, None
    previous = read_model(
        read.path,
        StopCandidates,
        "stop_candidates_unreadable",
        f"the previous stop candidates {read.path}, whose decisions this call keeps",
    )
    return read, previous


def _line_successors(
    run: Run, previous: StopCandidates | None, request_read: DocumentRead
) -> dict[tuple[str, str], str]:
    """Where each line the previous stop candidates read went, by the request versions' edits.

    The versions after the one ``previous`` read, up to the one this call
    reads, each name the lines they edit (``replaces``, D-55). None between
    them, or a version read that is not newer, follows nothing.
    """
    if previous is None or request_read.row is None:
        return {}
    rows = sorted(run.documents("request-record"), key=lambda row: row.get("number") or 0)
    paths = [str(row.get("path")) for row in rows]
    if previous.request_record not in paths or str(request_read.row.get("path")) not in paths:
        return {}
    start = paths.index(previous.request_record)
    end = paths.index(str(request_read.row.get("path")))
    records = [
        read_model(
            run.path / path,
            RequestRecord,
            "request_unreadable",
            f"the request record {path}, whose edits say which line a decided stop is now",
        )
        for path in paths[start + 1 : end + 1]
    ]
    return line_successors(records)


def _revised_version(
    command: str, run: Run, given: str | None
) -> tuple[DocumentRead, StopCandidates] | Result:
    """The stop-candidates version a revision supersedes: the one named, or the newest."""
    outside = inputs_outside(run, [("stop-candidates", given)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was revised.", None, containment)

    previous_read = document_read(run, "stop-candidates", given)
    if previous_read.path is None or previous_read.row is None:
        raise Refusal(
            "stop_candidates_missing",
            "This run holds no stop candidates to revise. Run resolve-stops first.",
        )
    previous = read_model(
        previous_read.path,
        StopCandidates,
        "stop_candidates_unreadable",
        f"the stop candidates {previous_read.path}",
    )
    return previous_read, previous


def _save_revision(
    command: str,
    run: Run,
    previous_read: DocumentRead,
    previous: StopCandidates,
    draft: StopCandidates,
    parameters: dict[str, Any],
) -> Result:
    """Write ``draft`` as the revision of ``previous``, through revise_candidates' checks."""

    # A revision is resolved against what the version it supersedes read: a
    # newer request or pass is a new resolve-stops call, not a revision.
    request_read, trip = _read_request(run, str(run.path / previous.request_record))
    places_read, discovered = _read_pass(run, run.path / previous.places)
    places = discovered.named

    resolution = revise_candidates(
        previous,
        draft,
        trip,
        places,
        newer_request=_newer_request(run, request_read),
    )
    return _write_candidates(
        command,
        run,
        resolution,
        request_read=request_read,
        places_read=places_read,
        window_km=previous.window_km,
        parameters=parameters,
        derived_from=[previous.request_record, previous.places, str(previous_read.row["path"])],
        lead="Revised",
        extra={
            "supersedes": str(previous_read.row["path"]),
            # Which outcomes the draft changed, read off the two versions rather
            # than declared by the agent.
            "revised": revised_ids(previous, resolution.candidates),
        },
    )


def _add_resolve_stops(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "resolve-stops",
        "Resolve the stops the rider named against a discovery pass, from the agent's readings.",
        reads=(
            "the agent's stop-readings, the request (--request), a pass (--places), the newest"
            " stop candidates, the newest merged candidates (a place's name from its article, "
            "D-41)"
        ),
        writes="stops/stop-candidates-v<N>.json",
        decisions="D-41, D-55, D-72, D-90, D-99",
    )
    parser.add_argument(
        "readings",
        help=(
            "The agent's reading of every mandatory_stops line, and of each locked_decisions "
            "line it read as a stop, each line named by its candidate_id from save-request's "
            "stop_lines. See schema --model stop-readings --example."
        ),
    )
    parser.add_argument(
        "--request",
        default=None,
        help="A request record in the run (default: the run's newest).",
    )
    parser.add_argument(
        "--places",
        default=None,
        help="A discovery pass in the run (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_resolve_stops)


def _add_save_stop_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-stop-candidates",
        "Record the agent's or the rider's choice for stop candidates resolve-stops wrote.",
        reads=(
            "the edited draft, the version it revises (--candidates), the newest merged candidates"
        ),
        writes="stops/stop-candidates-v<N>.json",
        decisions="D-41, D-55",
    )
    parser.add_argument(
        "candidates_draft",
        metavar="draft",
        help=(
            "The stop-candidates version revised, edited: every candidate handed back, "
            "readings unchanged, outcomes as decided. A place is refilled from the pass by "
            "its OSM reference. See schema --model stop-candidates."
        ),
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The candidates version revised (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_save_stop_candidates)


def _add_settle_stop(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "settle-stop",
        "Settle one stop line to a discovered place or a position, revising the stop candidates.",
        reads="the stop candidates (--candidates) and their pass, the newest merged candidates",
        writes="stops/stop-candidates-v<N>.json",
        decisions="D-41, D-55",
    )
    parser.add_argument("candidate_id", help="The candidate resolve-stops assigned to the line.")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument(
        "--place",
        default=None,
        help="A place of the discovery pass, as TYPE/ID (node/123, way/45, relation/6).",
    )
    where.add_argument(
        "--position",
        type=float,
        default=None,
        help="A kilometre along the route, for a line no single place answers.",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="With --place: the category, where the pass holds the object under several.",
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The candidates version revised (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_settle_stop)


def _handle_resolve_stops(args: argparse.Namespace) -> Result:
    command = "resolve-stops"
    run = open_run(args.run)
    drafts = _read_draft(args.readings, StopReadings)

    outside = inputs_outside(run, [("request", args.request), ("places", args.places)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was resolved.", None, containment)

    request_read, trip = _read_request(run, args.request)
    previous_read, previous = _previous_candidates(run)
    readings, read_issues = read_lines(
        drafts.readings, trip, held=_held_line_ids(run), previous=previous
    )
    sources, _ = run_sources(run)
    refused = [i for i in read_issues if i.severity == "error"] or minutes_source_issues(
        readings, sources
    )
    if refused:
        return Result.from_issues(command, "Nothing was resolved.", None, refused)
    repairs = read_issues
    places_read, discovered = _read_pass(run, args.places)
    rows = _pass_rows(run, places_read)

    successors = _line_successors(run, previous, request_read)

    resolution = resolve_stops(
        readings,
        trip,
        discovered.places,
        newer_request=_newer_request(run, request_read),
        previous=previous,
        successors=successors,
        windows=_pass_windows(run, places_read, rows),
        aside=discovered.set_aside,
        areas=pass_areas(rows, discovered, trip),
    )
    resolution = replace(resolution, issues=[*resolution.issues, *repairs])
    return _write_candidates(
        command,
        run,
        resolution,
        request_read=request_read,
        places_read=places_read,
        window_km=stop_window_km(trip),
        # The readings live outside the run by design, as save-request's draft
        # does, so they are a parameter of the call and not a `derived_from`.
        parameters=call_parameters(args, "readings", "request", "places"),
        derived_from=[
            str(read.row["path"])
            for read in (request_read, places_read, previous_read)
            if read is not None and read.row is not None
        ],
        lead="Resolved",
        extra={},
    )


def _handle_save_stop_candidates(args: argparse.Namespace) -> Result:
    command = "save-stop-candidates"
    run = open_run(args.run)
    draft = _read_draft(args.candidates_draft, StopCandidates)
    revised = _revised_version(command, run, args.candidates)
    if isinstance(revised, Result):
        return revised
    previous_read, previous = revised
    return _save_revision(
        command,
        run,
        previous_read,
        previous,
        draft,
        call_parameters(args, "candidates_draft", "candidates"),
    )


def _handle_settle_stop(args: argparse.Namespace) -> Result:
    """One line's outcome changed, the rest of the version carried as it was (D-55).

    The same revision ``save-stop-candidates`` makes from a whole edited
    document, through the same checks: the place is refilled from the pass by
    its reference, and the outcome is marked decided so a later
    ``resolve-stops`` keeps it (D-55).
    """
    command = "settle-stop"
    run = open_run(args.run)
    revised = _revised_version(command, run, args.candidates)
    if isinstance(revised, Result):
        return revised
    previous_read, previous = revised
    version = str(previous_read.row["path"])
    check_candidate(previous, args.candidate_id, version)
    place = parse_place_ref(args.place) if args.place is not None else None
    places: list = []
    if place is not None and args.position is None:
        places = _read_pass(run, run.path / previous.places)[1].named
    outcome = settled_outcome(
        place=place,
        position=args.position,
        category=args.category,
        places=places,
        pass_name=previous.places,
    )
    draft = settled(previous, args.candidate_id, outcome, version)
    return _save_revision(
        command,
        run,
        previous_read,
        previous,
        draft,
        call_parameters(args, "candidate_id", "place", "position", "category", "candidates"),
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_resolve_stops(subparsers)
    _add_save_stop_candidates(subparsers)
    _add_settle_stop(subparsers)
