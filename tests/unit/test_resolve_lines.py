"""Tests for §3.1's lines and a draft's readings of them, repaired (D-55, D-96)."""

from __future__ import annotations

import pytest
from helpers.resolve_helpers import _reading, _request

from gpx_to_trip.models.stop_candidates import (
    LineReading,
    StopCandidates,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.resolve.lines import read_lines, stop_lines
from gpx_to_trip.resolve.stops import resolve_stops

# --- the readings draft's repairs (D-96) ----------------------------------------

_STOP, _LOCK = "Zamek Grodno, 15 min", "start at 8:00 at Bardo station"


_EDITED = "Zamek Grodno, 20 min"


def _draft(field, line, **parts) -> LineReading:
    return LineReading(
        candidate_id=candidate_id(field, line), kind=parts.pop("kind", "attraction"), **parts
    )


def _previous_of(request, readings) -> StopCandidates:
    return StopCandidates(
        request_record="input/request-record-v1.json",
        places="places/places-001.json",
        window_km=4.0,
        candidates=resolve_stops(readings, request, []).candidates,
    )


# Each line state by whether the draft reads it and whether the previous stop
# candidates hold its reading: the reading used, by its minutes (the draft's 30,
# the stored 15), or None; and the repair or refusal said.
_SWEEP = [
    # A line of this version: the agent's reading wins; none given, the stored one is carried.
    ("stop", True, True, 30, None),
    ("stop", True, False, 30, None),
    ("stop", False, True, 15, "stop_reading_carried"),
    ("stop", False, False, None, "mandatory_stop_unread"),
    ("lock", True, True, 30, None),
    ("lock", False, True, 15, "stop_reading_carried"),
    ("lock", False, False, None, None),
    # A lock identical to a stop line is read once, from the stop line.
    ("lock_is_stop", True, False, None, "stop_reading_lock_is_stop"),
    # A line an earlier version held: its reading is dropped, never carried.
    ("gone", True, True, None, "stop_reading_line_gone"),
    ("gone", True, False, None, "stop_reading_line_gone"),
    ("gone", False, True, None, None),
    # An id the run never held is refused, as before.
    ("never", True, False, None, "stop_line_not_in_request"),
]


@pytest.mark.parametrize(("state", "given", "stored", "minutes", "said"), _SWEEP)
def test_a_readings_draft_is_repaired_where_the_run_determines_it(
    state, given, stored, minutes, said
):
    field, line = {
        "stop": ("mandatory_stops", _STOP),
        "lock": ("locked_decisions", _LOCK),
        "lock_is_stop": ("locked_decisions", _STOP),
        "gone": ("mandatory_stops", _EDITED),
        "never": ("mandatory_stops", "Grodno castle"),
    }[state]
    before = _request(mandatory=[_EDITED if state == "gone" else _STOP], locked=[_LOCK])
    now = _request(mandatory=[_STOP], locked=[_LOCK, _STOP] if state == "lock_is_stop" else [_LOCK])
    reads_stop = (field, line) == ("mandatory_stops", _STOP)
    others = [] if reads_stop else [_draft("mandatory_stops", _STOP, minutes=30)]
    drafts = [*others, *([_draft(field, line, minutes=30)] if given else [])]
    previous = (
        _previous_of(
            before,
            [_reading(line, field=field, minutes=15)]
            + ([] if field == "mandatory_stops" else [_reading(_STOP, minutes=15)]),
        )
        if stored and state != "lock_is_stop"
        else None
    )
    held = {candidate_id(r["field"], r["line"]) for r in stop_lines(before)} | {
        candidate_id(r["field"], r["line"]) for r in stop_lines(now)
    }

    readings, issues = read_lines(drafts, now, held=held, previous=previous)
    if not any(i.severity == "error" for i in issues):
        issues += resolve_stops(readings, now, []).issues

    used = [r.minutes for r in readings if (r.field, r.line) == (field, line)]
    assert used == ([minutes] if minutes is not None else [])
    codes = {i.code for i in issues} - {"stop_unresolved"}
    assert codes == ({said} if said else set())
    if said and said.startswith("stop_reading"):
        assert all(i.severity == "info" for i in issues if i.code == said)


def test_a_repaired_draft_names_each_line_it_repaired():
    request = _request(mandatory=[_STOP, "somewhere scenic"])
    previous = _previous_of(request, [_reading(_STOP, minutes=15), _reading("somewhere scenic")])
    gone = candidate_id("mandatory_stops", _EDITED)

    readings, issues = read_lines(
        [_draft("mandatory_stops", "somewhere scenic"), _draft("mandatory_stops", _EDITED)],
        request,
        held={gone},
        previous=previous,
    )

    assert [r.line for r in readings] == ["somewhere scenic", _STOP]
    by_code = {i.code: i.detail["candidate_ids"] for i in issues}
    assert by_code == {
        "stop_reading_line_gone": [gone],
        "stop_reading_carried": [candidate_id("mandatory_stops", _STOP)],
    }
