"""The experimental dialogue export, on a small transcript built in a temporary directory."""

from __future__ import annotations

import importlib.util
import json
import stat
import sys

import pytest
from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "export_dialogue.py"
_spec = importlib.util.spec_from_file_location("export_dialogue", _SCRIPT)
export = importlib.util.module_from_spec(_spec)
sys.modules["export_dialogue"] = export
_spec.loader.exec_module(export)

RUN = "20261121T100200Z-single-day"


def _at(minute):
    return f"2026-11-21T10:{minute:02d}:00.000Z"


def _user(minute, *texts, origin="human", **extra):
    content = [{"type": "text", "text": text} for text in texts]
    record = {"type": "user", "timestamp": _at(minute), "message": {"content": content}, **extra}
    return {**record, "origin": {"kind": origin}} if origin else record


def _planner(minute, *blocks, model="a-model", **extra):
    message = {"model": model, "content": list(blocks)}
    return {"type": "assistant", "timestamp": _at(minute), "message": message, **extra}


def _text(text):
    return {"type": "text", "text": text}


def _invoked(minute, arguments):
    command = f"{export.INVOKED}\n<command-args>{arguments}</command-args>"
    return _user(minute, command)


def _session():
    return [
        _invoked(0, "an earlier trip"),
        _invoked(1, "@track.gpx full day,\nstart 9:00"),
        _user(1, "Base directory for this skill", origin=None, isMeta=True),
        _planner(
            3,
            {"type": "thinking", "thinking": "private"},
            _text("What date?"),
            {"type": "tool_use", "name": "Bash", "input": {"command": f"R=runs/{RUN}"}},
        ),
        {"type": "queue-operation", "timestamp": _at(3), "operation": "enqueue"},
        {
            "type": "user",
            "timestamp": _at(4),
            "message": {"content": [{"type": "tool_result", "content": "output"}]},
        },
        _user(
            5,
            "<ide_opened_file>a file</ide_opened_file>",
            "<system-reminder>a reminder</system-reminder>",
            "Monday, «Przełęcz»  as  typed\n",
        ),
        _user(6, "<task-notification>done</task-notification>", origin="task-notification"),
        _user(6, "a worker's hand-back", origin="peer", isMeta=True),
        _planner(7, _text("worker prose"), isSidechain=True),
        _planner(7, _text("No response requested."), model="<synthetic>"),
        _user(8, "why <system-reminder> in my own words?"),
        _planner(9, _text("Closing.")),
        _planner(11, _text("after the close")),
        _user(12, "development talk"),
    ]


@pytest.fixture
def run(tmp_path):
    directory = tmp_path / RUN
    directory.mkdir()
    manifest = {"created_at": "2026-11-21T10:02:00.000000+00:00"}
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    closed = {"kind": "run_closed", "ts": "2026-11-21T10:10:00.000000+00:00"}
    (directory / "events.jsonl").write_text(json.dumps(closed) + "\n", encoding="utf-8")
    return directory


def _transcript(tmp_path, records):
    path = tmp_path / "session.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return path


def _output(run):
    return run.parent / f"{RUN}-dialogue.jsonl"


def test_the_dialogue_is_the_riders_and_planners_text_from_the_call_to_the_close(tmp_path, run):
    assert export.dialogue(_transcript(tmp_path, _session()), run) == [
        {"ts": _at(1), "role": "rider", "text": "@track.gpx full day,\nstart 9:00"},
        {"ts": _at(3), "role": "planner", "text": "What date?"},
        {"ts": _at(5), "role": "rider", "text": "Monday, «Przełęcz»  as  typed\n"},
        {"ts": _at(8), "role": "rider", "text": "why <system-reminder> in my own words?"},
        {"ts": _at(9), "role": "planner", "text": "Closing."},
    ]


def test_it_writes_a_private_file_beside_the_run_and_nothing_inside(tmp_path, run):
    inside = {path.name: path.read_bytes() for path in run.iterdir()}

    assert export.main([str(_transcript(tmp_path, _session())), str(run)]) == 0

    assert len(_output(run).read_text(encoding="utf-8").splitlines()) == 5
    assert stat.S_IMODE(_output(run).stat().st_mode) == 0o600
    assert {path.name: path.read_bytes() for path in run.iterdir()} == inside


def test_it_never_overwrites_a_dialogue(tmp_path, run):
    _output(run).write_text("kept", encoding="utf-8")

    assert export.main([str(_transcript(tmp_path, _session())), str(run)]) == 2
    assert _output(run).read_text(encoding="utf-8") == "kept"


def test_a_run_that_is_not_closed_is_refused(tmp_path, run, capsys):
    (run / "events.jsonl").write_text("", encoding="utf-8")

    assert export.main([str(_transcript(tmp_path, _session())), str(run)]) == 2
    assert "is not closed" in capsys.readouterr().err
    assert not _output(run).exists()


@pytest.mark.parametrize("named", ["another-run", f"{RUN}-alt"])
def test_another_sessions_transcript_is_refused(tmp_path, run, capsys, named):
    records = [_invoked(1, "a trip"), _planner(3, _text(f"working in runs/{named}"))]

    assert export.main([str(_transcript(tmp_path, records)), str(run)]) == 2
    assert "never names" in capsys.readouterr().err
    assert not _output(run).exists()


def test_a_session_without_the_call_is_refused(tmp_path, run, capsys):
    records = [_planner(3, _text(f"reviewing runs/{RUN}"))]

    assert export.main([str(_transcript(tmp_path, records)), str(run)]) == 2
    assert "no /plan-trip call" in capsys.readouterr().err
    assert not _output(run).exists()
