"""The lines §3.1 reads, and a draft's readings of them (D-55).

A reading names its line by id and the line is written in from the request; the
draft is repaired where the run determines the repair (D-96).

Pure: the request, the draft and the previous version come in as values.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence

from gpx_to_trip.constants.stops import LOCKED_DECISIONS, STOP_LINE_FIELDS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    DayEndLineReading,
    DayEndReading,
    LineReading,
    StopCandidates,
    StopReading,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.types.result import Issue

__all__ = [
    "read_lines",
    "stop_lines",
]


def stop_lines(request: TripRequest) -> list[dict[str, str]]:
    """Each line §3.1 may read, with the id a reading names it by, in the request's order."""
    return [
        {"candidate_id": candidate_id(name, line), "field": name, "line": line}
        for name in STOP_LINE_FIELDS
        for line in getattr(request, name)
    ]


def read_lines(
    drafts: Sequence[LineReading | DayEndLineReading],
    request: TripRequest,
    *,
    held: Collection[str] = (),
    previous: StopCandidates | None = None,
) -> tuple[list[StopReading | DayEndReading], list[Issue]]:
    """Each draft reading with its line written in from ``request``, or why one has none.

    A reading names its line by id, and the line stored is the request's, so
    it is never retyped. The draft is repaired where the run determines the
    repair (D-96), each repair an info issue: a reading of a line the run held
    and this version no longer does (``held``, every earlier version's line
    ids) is dropped, and so is a lock's reading where the lock is a stop line,
    read once from ``mandatory_stops`` (D-72). A line ``previous`` read under
    the same id, unchanged since, with no reading here takes the reading
    stored there. An id the run never held is refused, with the version's
    lines and ids; a new or edited line with no reading is left to
    ``line_issues``, which refuses a mandatory one.
    """
    lines = {row["candidate_id"]: row for row in stop_lines(request)}
    gone = [
        d.candidate_id for d in drafts if d.candidate_id not in lines and d.candidate_id in held
    ]
    twice = [
        d.candidate_id
        for d in drafts
        if d.candidate_id in lines
        and lines[d.candidate_id]["field"] == LOCKED_DECISIONS
        and lines[d.candidate_id]["line"] in request.mandatory_stops
    ]
    drafts = [d for d in drafts if d.candidate_id not in {*gone, *twice}]
    read = {d.candidate_id for d in drafts}
    carried = [
        c.reading
        for c in (previous.candidates if previous is not None else [])
        if c.candidate_id in lines and c.candidate_id not in read and c.candidate_id not in twice
    ]
    repairs = _reading_repairs(gone, twice, [candidate_id(r.field, r.line) for r in carried])
    unknown = [d.candidate_id for d in drafts if d.candidate_id not in lines]
    if unknown:
        listed = "; ".join(f"{i} = {row['line']!r}" for i, row in lines.items()) or "none"
        return [], [
            Issue(
                "stop_line_not_in_request",
                "error",
                f"{', '.join(unknown)} names no line of the request version read: a line "
                f"edited since has a new id. The version's lines: {listed}.",
                {"candidate_ids": unknown, "lines": list(lines.values())},
            )
        ]
    misread = [
        d.candidate_id
        for d in drafts
        if isinstance(d, DayEndLineReading) and lines[d.candidate_id]["field"] != LOCKED_DECISIONS
    ]
    if misread:
        return [], [
            Issue(
                "day_end_not_a_lock",
                "error",
                f"{', '.join(misread)} is read as a day's end and is not a locked_decisions "
                "line: a pin is the rider's decision, recorded as a lock (D-103). Read a "
                "mandatory stop as a stop.",
                {"candidate_ids": misread},
            )
        ]
    return [
        *(
            (DayEndReading if isinstance(d, DayEndLineReading) else StopReading)(
                field=lines[d.candidate_id]["field"],
                line=lines[d.candidate_id]["line"],
                **d.model_dump(exclude={"candidate_id"}, exclude_defaults=True),
            )
            for d in drafts
        ),
        *carried,
    ], repairs


# Each repair of a readings draft (D-96): its code, and what the message says was done.
_REPAIRS = {
    "stop_reading_line_gone": (
        "{ids}: a reading of a line an earlier request version held and this one does not "
        "(a line edited since has a new id); dropped."
    ),
    "stop_reading_lock_is_stop": (
        "{ids}: a reading of a locked_decisions line identical to a mandatory_stops line, "
        "which locks that stop and is read once, from mandatory_stops (D-72); dropped."
    ),
    "stop_reading_carried": (
        "{ids}: no reading given for a line unchanged since the previous stop candidates; "
        "the reading stored there is carried."
    ),
}


def _reading_repairs(gone: list[str], twice: list[str], carried: list[str]) -> list[Issue]:
    """One info issue per kind of repair made, naming the lines' ids."""
    made = dict(zip(_REPAIRS, (gone, twice, carried), strict=True))
    return [
        Issue(code, "info", _REPAIRS[code].format(ids=", ".join(ids)), {"candidate_ids": ids})
        for code, ids in made.items()
        if ids
    ]
