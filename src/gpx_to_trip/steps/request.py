"""The step that saves a request drafted from the rider's words, or a correction of it (procedure §1)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.stops import LOCKED_DECISIONS
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.request.draft import drafted_record, refusal_reason, set_fields
from gpx_to_trip.request.review import save_issues
from gpx_to_trip.resolve.lines import stop_lines
from gpx_to_trip.runs import (
    Run,
)
from gpx_to_trip.steps.reading import revision_unchanged
from gpx_to_trip.types.result import Issue, Result
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.clock import date_text


@dataclass(frozen=True)
class CheckedRequest:
    """A draft that passed its checks, as ``save_request`` writes it; nothing is written yet."""

    record: RequestRecord
    issues: list[Issue]
    track: Path
    previous_path: str | None


def checked_request(run: Run, payload: Any, *, draft: str, amend: bool) -> CheckedRequest | Result:
    """The record ``payload`` becomes against the run's newest version, or its refusal.

    Apart from the save, so a caller holding more than the request can refuse
    the whole of it before anything is written.
    """
    # The previous version is the run's newest, read before this one is
    # written: an amendment applies to it, and a new version keeps its locks.
    previous_row = run.latest_document("request-record")
    previous = previous_path = None
    if previous_row is not None:
        previous_path = previous_row["path"]
        previous = RequestRecord.model_validate(
            json.loads((run.path / previous_path).read_text(encoding="utf-8"))
        )
    record, drafted = drafted_record(payload, draft, previous, amend)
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
    return CheckedRequest(record, issues, resolved, previous_path)


def save_request(run: Run, payload: Any, *, draft: str, amend: bool = False) -> Result:
    """Validate a drafted request and write it into the run as its own input.

    §1 takes the rider's own words, not a JSON file, so the request a run plans
    from is normally one the agent drafted for them. That is fine and it is
    also where the fault lives: a limit the rider stated and a limit the
    planner supplied are the same field in a ``TripRequest``, and §1's whole
    instruction is not to plan around a silence. So the record says which is
    which, this refuses one that leaves a value unaccounted for, and the run
    carries the answer where a reader and a check can both see it (D-42).

    ``payload`` is the draft's content and ``draft`` the path it was read from,
    which the document's row records.
    """
    checked = checked_request(run, payload, draft=draft, amend=amend)
    if isinstance(checked, Result):
        return checked
    record, previous_path = checked.record, checked.previous_path

    # A revision: each save supersedes the last, and both survive (D-42, D-44).
    # The draft lives outside the run by design, so it is a parameter of the
    # call rather than a `derived_from` -- that relation names run documents.
    document = run.write_revision(
        "request-record",
        record.model_dump(mode="json"),
        directory="input",
        parameters={"record": draft, **({"amend": True} if amend else {})},
        # An amendment is the previous version with the correction applied, so
        # it names that version; a whole record stands on its own.
        derived_from=[previous_path] if amend and previous_path else (),
    )
    return Result.from_issues(
        "save-request",
        _saved_message(record, document),
        saved_data(record, document.path, document.number, checked.track, previous_path),
        [*checked.issues, *revision_unchanged(document)],
    )


def _saved_message(record: RequestRecord, document: Document) -> str:
    return (
        f"Saved the request for {record.request.title!r}: {accounted(record)}. {document.stated}."
    )


def accounted(record: RequestRecord) -> str:
    """How the record accounts for its values, as both commands' messages say it."""
    return (
        f"{len(record.stated)} field(s) and "
        f"{sum(len(items) for items in record.quotes.values())} list item(s) in the rider's "
        "own words, "
        f"{len(record.derived)} worked out from their words, "
        f"{len(record.assumed)} assumed and labelled, "
        f"{len(record.open_questions)} question(s) still open"
    )


def saved_data(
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
