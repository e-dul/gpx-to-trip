"""The steps that match the stops the rider named to a discovery pass (§3.1, D-55): resolve them, save the agent's edited version, settle one."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.places import SECOND_GROUP
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_change import SettledLine
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.models.stop_candidates import (
    DayEndReading,
    StopCandidates,
    StopReading,
    StopReadings,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.request.versions import line_successors
from gpx_to_trip.research.merge import prefetch_names
from gpx_to_trip.resolve.checks import minutes_source_issues
from gpx_to_trip.resolve.lines import read_lines, stop_lines
from gpx_to_trip.resolve.match import stop_window_km
from gpx_to_trip.resolve.revise import (
    check_candidate,
    named_by_research,
    parse_place_ref,
    revise_candidates,
    revised_ids,
    settled,
    settled_outcome,
)
from gpx_to_trip.resolve.stops import resolve_stops
from gpx_to_trip.route_table import density_bins_from_rows, pass_areas
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import Run
from gpx_to_trip.stage.readings import route_windows
from gpx_to_trip.steps.reading import (
    first_group_alone,
    outside_run_issues,
    read_discovered,
    read_model,
    revision_unchanged,
    run_sources,
)
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import DocumentRead
from gpx_to_trip.types.stops import Resolution


def checked_readings(
    run: Run, drafts: StopReadings, request: TripRequest, previous: StopCandidates | None
) -> tuple[list[StopReading | DayEndReading], list[Issue]] | Result:
    """Each drafted reading with its line from ``request``, and its repairs, or the refusal.

    ``request`` is passed rather than read, so the readings of a request not
    saved yet are checked before it is.
    """
    readings, read_issues = read_lines(
        drafts.readings, request, held=_held_line_ids(run), previous=previous
    )
    sources, _ = run_sources(run)
    refused = [i for i in read_issues if i.severity == "error"] or minutes_source_issues(
        readings, sources
    )
    if refused:
        return Result.from_issues("resolve-stops", "Nothing was resolved.", None, refused)
    return readings, read_issues


def resolve_readings(
    run: Run,
    drafts: StopReadings,
    *,
    draft: str,
    request: str | None = None,
    places: str | None = None,
) -> Result:
    """The rider's lines resolved against a pass from the agent's readings, as a new version (D-55).

    ``draft`` is the path the readings were read from, which the document's row
    records. ``request`` and ``places`` name a document of the run other than
    its newest.
    """
    command = "resolve-stops"
    outside = inputs_outside(run, [("request", request), ("places", places)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was resolved.", None, containment)

    request_read, trip = _read_request(run, request)
    previous_read, previous = _previous_candidates(run)
    resolved = _resolved(
        run,
        drafts,
        trip,
        previous,
        _line_successors(run, previous, request_read),
        newer_request=_newer_request(run, request_read),
        places=places,
    )
    if isinstance(resolved, Result):
        return resolved
    return _write_candidates(
        command,
        run,
        resolved.resolution,
        request_read=request_read,
        places_read=resolved.places_read,
        window_km=stop_window_km(trip),
        # The readings live outside the run by design, as save-request's draft
        # does, so they are a parameter of the call and not a `derived_from`.
        parameters={"readings": draft, "request": request, "places": places},
        derived_from=[
            str(read.row["path"])
            for read in (request_read, resolved.places_read, previous_read)
            if read is not None and read.row is not None
        ],
        lead="Resolved",
        extra={},
    )


@dataclass(frozen=True)
class _Resolved:
    """The rider's lines resolved against a pass, not written."""

    resolution: Resolution
    places_read: DocumentRead
    discovered: Discovered


def _resolved(
    run: Run,
    drafts: StopReadings,
    trip: TripRequest,
    previous: StopCandidates | None,
    successors: Mapping[tuple[str, str], str],
    *,
    newer_request: str | None = None,
    places: str | None = None,
) -> _Resolved | Result:
    """``drafts`` resolved for ``trip``, or their refusal; ``trip`` may be a request not saved yet."""
    checked = checked_readings(run, drafts, trip, previous)
    if isinstance(checked, Result):
        return checked
    readings, repairs = checked
    places_read, discovered = _read_pass(run, places)
    rows = _pass_rows(run, places_read)
    resolution = resolve_stops(
        readings,
        trip,
        discovered.places,
        newer_request=newer_request,
        previous=previous,
        successors=successors,
        windows=_pass_windows(run, places_read, rows),
        aside=discovered.set_aside,
        areas=pass_areas(rows, discovered, trip),
    )
    resolution = replace(resolution, issues=[*resolution.issues, *repairs])
    return _Resolved(resolution, places_read, discovered)


def check_stops(
    run: Run,
    drafts: StopReadings,
    settled_lines: Sequence[SettledLine],
    *,
    request: RequestRecord | None = None,
    resolve: bool = True,
) -> Result | None:
    """Why these readings, then these settled lines, would be refused; None where they are not.

    Resolves and settles as ``resolve_readings`` and ``settle_line`` do, and
    writes nothing. ``request`` is a version not saved yet, the run's newest
    where None. Without ``resolve`` the lines are settled in the run's newest
    candidates. What it cannot read it raises, as those steps do.
    """
    command = "resolve-stops"
    if resolve:
        _, previous = _previous_candidates(run)
        if request is None:
            read, trip = _read_request(run, None)
            successors = _line_successors(run, previous, read)
        else:
            trip = request.request
            successors = _line_successors(run, previous, None, pending=request)
        resolved = _resolved(run, drafts, trip, previous, successors)
        if isinstance(resolved, Result):
            return resolved
        if resolved.resolution.refused:
            return Result.from_issues(
                command, "Nothing was resolved.", None, resolved.resolution.issues
            )
        discovered = resolved.discovered
        version = "the request as it would be"
        current = StopCandidates(
            request_record=version,
            places=str((resolved.places_read.row or {}).get("path")),
            window_km=stop_window_km(trip),
            candidates=resolved.resolution.candidates,
        )
    elif settled_lines:
        revised = _revised_version("settle-stop", run, None)
        if isinstance(revised, Result):
            return revised
        read, current = revised
        version = str(read.row["path"])  # type: ignore[index]
        _, trip = _read_request(run, str(run.path / current.request_record))
        _, discovered = _read_pass(run, run.path / current.places)
    for line in settled_lines:
        draft = _settled_version(
            current,
            candidate_id(line.field, line.line),
            line.place,
            line.position,
            line.category,
            discovered.named,
            version,
        )
        resolution = revise_candidates(current, draft, trip, discovered.named)
        if resolution.refused:
            return Result.from_issues(
                "settle-stop", "Nothing was settled.", None, resolution.issues
            )
        current = current.model_copy(update={"candidates": resolution.candidates})
    return None


def save_candidates(
    run: Run, edited: StopCandidates, *, draft: str, candidates: str | None = None
) -> Result:
    """The agent's edited version saved as the revision of ``candidates``, the newest by default (D-55).

    ``draft`` is the path ``edited`` was read from, which the document's row records.
    """
    command = "save-stop-candidates"
    revised = _revised_version(command, run, candidates)
    if isinstance(revised, Result):
        return revised
    previous_read, previous = revised
    return _save_revision(
        command,
        run,
        previous_read,
        previous,
        edited,
        {"candidates_draft": draft, "candidates": candidates},
    )


def settle_line(
    run: Run,
    line_id: str,
    *,
    place: str | None = None,
    position: float | None = None,
    category: str | None = None,
    candidates: str | None = None,
) -> Result:
    """One line's outcome changed, the rest of the version carried as it was (D-55).

    The same revision ``save-stop-candidates`` makes from a whole edited
    document, through the same checks: the place is refilled from the pass by
    its reference, and the outcome is marked decided so a later
    ``resolve-stops`` keeps it (D-55).
    """
    command = "settle-stop"
    revised = _revised_version(command, run, candidates)
    if isinstance(revised, Result):
        return revised
    previous_read, previous = revised
    version = str(previous_read.row["path"])
    check_candidate(previous, line_id, version)
    places: Sequence[Place] = ()
    if place is not None and position is None:
        parse_place_ref(place)
        places = _read_pass(run, run.path / previous.places)[1].named
    draft = _settled_version(previous, line_id, place, position, category, places, version)
    return _save_revision(
        command,
        run,
        previous_read,
        previous,
        draft,
        {
            "candidate_id": line_id,
            "place": place,
            "position": position,
            "category": category,
            "candidates": candidates,
        },
    )


def _settled_version(
    previous: StopCandidates,
    line_id: str,
    place: str | None,
    position: float | None,
    category: str | None,
    places: Sequence[Place],
    version: str,
) -> StopCandidates:
    """``previous`` with one line's outcome as chosen, or the refusal of the choice."""
    check_candidate(previous, line_id, version)
    outcome = settled_outcome(
        place=parse_place_ref(place) if place is not None else None,
        position=position,
        category=category,
        places=places,
        pass_name=previous.places,
    )
    return settled(previous, line_id, outcome, version)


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
    if counts["unresolved"] and first_group_alone(places_read):
        resolution = replace(
            resolution,
            issues=[
                *resolution.issues,
                Issue(
                    code="stops_still_searching",
                    severity="info",
                    message=(
                        f"{' and '.join(SECOND_GROUP)} are not searched yet, so an unresolved line "
                        "naming a lake, a peak or a shelter is still being searched, not missing. "
                        "It is matched again once the second search is in."
                    ),
                ),
            ],
        )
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
    run: Run,
    previous: StopCandidates | None,
    request_read: DocumentRead | None,
    *,
    pending: RequestRecord | None = None,
) -> dict[tuple[str, str], str]:
    """Where each line the previous stop candidates read went, by the request versions' edits.

    The versions after the one ``previous`` read, up to the one this call
    reads, each name the lines they edit (``replaces``, D-55). None between
    them, or a version read that is not newer, follows nothing. ``pending`` is
    the version this call reads where it is not saved yet, after every stored one.
    """
    if previous is None or (pending is None and (request_read is None or request_read.row is None)):
        return {}
    rows = sorted(run.documents("request-record"), key=lambda row: row.get("number") or 0)
    paths = [str(row.get("path")) for row in rows]
    last = paths[-1] if pending is not None else str(request_read.row.get("path"))  # type: ignore[union-attr]
    if previous.request_record not in paths or last not in paths:
        return {}
    start = paths.index(previous.request_record)
    end = paths.index(last)
    records = [
        read_model(
            run.path / path,
            RequestRecord,
            "request_unreadable",
            f"the request record {path}, whose edits say which line a decided stop is now",
        )
        for path in paths[start + 1 : end + 1]
    ]
    return line_successors([*records, *([pending] if pending is not None else [])])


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
