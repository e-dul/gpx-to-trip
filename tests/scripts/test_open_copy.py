"""The open-copy script: a closed run's copy answers a query or goes on from an earlier call."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from helpers.cli_helpers import MINIMAL_GPX, _found, _run, _searched_run
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip.runs import close_run, open_run
from gpx_to_trip_tools import replay_scenario

_SCRIPT = REPO_ROOT / "scripts" / "testing" / "open_copy.py"
_spec = importlib.util.spec_from_file_location("open_copy", _SCRIPT)
open_copy = importlib.util.module_from_spec(_spec)
sys.modules["open_copy"] = open_copy
_spec.loader.exec_module(open_copy)


def test_a_query_refused_on_the_closed_run_answers_on_its_copy(capsys, tmp_path):
    gpx = tmp_path / "track.gpx"
    gpx.write_text(MINIMAL_GPX, encoding="utf-8")
    run = Path(_searched_run(capsys, tmp_path / "a", gpx, [_found("Bar", 2.0)], {"food": 100.0}))
    close_run(open_run(run), "complete")
    manifest = (run / "manifest.json").read_bytes()
    code, refused = _run(capsys, "query-places", "--run", str(run))
    assert code != 0 and refused["issues"][0]["code"] == "run_closed"

    assert open_copy.main([str(run), str(tmp_path / "b")]) == open_copy.EXIT_OK
    copy = Path(capsys.readouterr().out.strip())
    assert copy == tmp_path / "b" / run.name

    code, answered = _run(capsys, "query-places", "--run", str(copy))
    assert code == 0, answered
    assert [p["name"] for p in answered["data"]["places"]] == ["Bar"]
    assert (run / "manifest.json").read_bytes() == manifest


def test_a_folder_without_a_manifest_is_refused(capsys, tmp_path):
    assert open_copy.main([str(tmp_path), str(tmp_path / "b")]) == open_copy.EXIT_FAILED
    assert "no manifest.json" in capsys.readouterr().err


@pytest.fixture(scope="module")
def replayed(tmp_path_factory):
    """Route 2 replayed and closed: a run whose calls and documents are known."""
    work = tmp_path_factory.mktemp("route-2")
    return replay_scenario.replay(FIXTURES / "scenarios" / "route-2", work).run


def _calls(run: Path, command: str) -> list[dict]:
    lines = (run / "events.jsonl").read_text(encoding="utf-8").splitlines()
    return [e for e in map(json.loads, lines) if e.get("command") == command]


def _paths(run: Path) -> list[str]:
    return [row["path"] for row in open_run(run).documents()]


def test_a_call_run_again_on_the_rewound_copy_writes_the_same_documents(
    replayed, capsys, tmp_path, monkeypatch
):
    call = _calls(replayed, "propose-stages")[-1]
    files = sorted(p for p in replayed.rglob("*") if p.is_file())
    assert open_copy.main([str(replayed), str(tmp_path), "--before", str(call["seq"])]) == 0
    place, setting = capsys.readouterr().out.splitlines()
    copy = Path(place)
    name, _, folder = setting.partition("=")
    assert name == "GPX_TO_TRIP_RECORDINGS" and list(Path(folder).iterdir()) == []
    kept = _paths(copy)
    assert 0 < len(kept) < len(_paths(replayed))
    assert not list(copy.glob("report/report-v*")) and not list(copy.glob("exports/*"))
    assert all((copy / path).is_file() for path in kept)
    assert max(e["seq"] for e in open_run(copy).events()) < call["seq"]
    assert sorted(p for p in replayed.rglob("*") if p.is_file()) == files

    monkeypatch.setenv(name, folder)
    monkeypatch.chdir(REPO_ROOT)
    code, answered = _run(capsys, "propose-stages", "--run", str(copy))
    assert code == 0, answered
    written = [path for path in _paths(copy) if path not in kept]
    assert written and set(written) <= set(_paths(replayed))
    assert replay_scenario.against_run(copy, replayed) == {}


@pytest.mark.parametrize("seq", ["0", "9999"])
def test_a_number_that_is_no_call_leaves_no_copy(replayed, capsys, tmp_path, seq):
    assert open_copy.main([str(replayed), str(tmp_path), "--before", seq]) == open_copy.EXIT_FAILED
    assert "is no call" in capsys.readouterr().err and not list(tmp_path.iterdir())


def test_a_run_whose_rows_are_in_its_manifest_is_not_rewound(capsys, tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    (old / "manifest.json").write_text('{"documents": []}', encoding="utf-8")
    assert open_copy.main([str(old), str(tmp_path / "b"), "--before", "1"]) == open_copy.EXIT_FAILED
    assert "documents.jsonl" in capsys.readouterr().err


def test_a_call_still_running_at_the_cut_is_named(capsys, tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "manifest.json").write_text("{}", encoding="utf-8")
    rows = [("a.json", "10:00:02"), ("b.json", "10:00:06")]
    (run / "documents.jsonl").write_text(
        "".join(
            json.dumps({"path": p, "kind": "k", "written_at": f"2027-01-02T{at}+00:00"}) + "\n"
            for p, at in rows
        ),
        encoding="utf-8",
    )
    events = [(1, "slow", "10:00:08", 7000), (2, "quick", "10:00:07", 2000)]
    (run / "events.jsonl").write_text(
        "".join(
            json.dumps(
                {
                    "seq": seq,
                    "ts": f"2027-01-02T{at}+00:00",
                    "kind": "tool_call",
                    "command": command,
                    "duration_ms": ms,
                }
            )
            + "\n"
            for seq, command, at, ms in events
        ),
        encoding="utf-8",
    )
    for path, _ in rows:
        (run / path).write_text("{}", encoding="utf-8")
    assert open_copy.main([str(run), str(tmp_path / "b"), "--before", "2"]) == open_copy.EXIT_OK
    told = capsys.readouterr()
    assert "call 1, slow, was still running" in told.err
    copy = tmp_path / "b" / "run"
    assert (copy / "a.json").is_file() and not (copy / "b.json").exists()
