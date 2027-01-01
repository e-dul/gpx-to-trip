"""A run planned from the first pass's two groups, on recorded answers (D-84).

The nights are offered from the first group; breaks wait for the second; and
what is proposed then is what one search of everything proposes.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from helpers.cli_helpers import _issue_codes, _run
from helpers.paths import REPO_ROOT

from gpx_to_trip.runs import open_run

TRACK = "example/multi-day-short.gpx"
INPUTS = REPO_ROOT / "tests/fixtures/scenarios/multi-day-short/inputs"
RECORDINGS = REPO_ROOT / "tests/fixtures/recordings/multi-day-short"


@pytest.fixture
def call(capsys, monkeypatch):
    monkeypatch.chdir(REPO_ROOT)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(RECORDINGS))
    return lambda *argv: _run(capsys, *map(str, argv))


def _started(call, folder: Path) -> Path:
    _, envelope = call("new-run", "--track", TRACK, "--runs-dir", folder)
    run = Path(envelope["data"]["path"])
    return run


def _save(call, run: Path, name: str, *more: str) -> None:
    draft = run / "drafts" / name
    draft.parent.mkdir(exist_ok=True)
    shutil.copy(INPUTS / name, draft)
    _, envelope = call("save-request", draft, "--run", run, *more)
    assert envelope["status"] != "error", envelope


def _resolve(call, run: Path, name: str) -> dict:
    _, envelope = call("resolve-stops", INPUTS / name, "--run", run)
    assert envelope["status"] != "error", envelope
    return envelope


def _newest(run: Path, kind: str) -> dict:
    opened = open_run(run)
    return json.loads((run / opened.latest_document(kind)["path"]).read_text("utf-8"))


def test_nights_come_from_the_first_group_and_breaks_wait_for_the_second(call, tmp_path):
    one, two = _started(call, tmp_path / "one"), _started(call, tmp_path / "two")
    search = ("find-places-along-route", TRACK, "--run")

    # The search starts before the request is saved, and holds places to stay.
    _, first = call(*search, two, "--first-group")
    assert first["data"]["detail"]["parameters"]["first_group"] is True
    for run in (one, two):
        _save(call, run, "003-request-record.json")
    call(*search, one)
    for run in (one, two):
        _resolve(call, run, "007-readings.json")
        _, offered = call("propose-stages", "--run", run)
        assert offered["status"] != "error", offered
    assert _newest(two, "stages")["outline"] == _newest(one, "stages")["outline"]

    for run in (one, two):
        _save(call, run, "013-amendment-1.json", "--amend")
        _resolve(call, run, "015-readings.json")
    _, waiting = call("propose-stages", "--run", two)
    assert waiting["status"] != "error"
    assert "breaks_still_searching" in _issue_codes(waiting)
    assert "split_to_pin" not in _issue_codes(waiting)
    assert waiting["data"]["outline"] and not waiting["data"]["variants"]

    _, second = call(*search, two)
    assert "first_group" not in second["data"]["detail"]["parameters"]
    empty = tmp_path / "empty.json"
    empty.write_text("{}")
    _, changed = call("apply-change", empty, "--run", two)
    assert [step["command"] for step in changed["data"]["steps"]] == [
        "resolve-stops",
        "propose-stages",
    ]
    call("propose-stages", "--run", one)
    assert _newest(two, "stages")["variants"] == _newest(one, "stages")["variants"]
    assert _newest(two, "stages")["variants"]


def test_an_unmatched_line_is_still_searched_until_the_second_group_is_in(call, tmp_path):
    run = _started(call, tmp_path)
    call("find-places-along-route", TRACK, "--run", run, "--first-group")
    _save(call, run, "003-request-record.json")
    readings = json.loads((INPUTS / "007-readings.json").read_text("utf-8"))
    readings["readings"][0].update(name="Jezioro Nigdzie", category="natural")
    readings["readings"][0].pop("settlement", None)
    draft = tmp_path / "readings.json"
    draft.write_text(json.dumps(readings))

    _, before = call("resolve-stops", draft, "--run", run)
    assert {"stop_unresolved", "stops_still_searching"} <= _issue_codes(before)

    call("find-places-along-route", TRACK, "--run", run)
    _, after = call("resolve-stops", draft, "--run", run)
    assert "stop_unresolved" in _issue_codes(after)
    assert "stops_still_searching" not in _issue_codes(after)
