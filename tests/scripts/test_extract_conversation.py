"""The conversation a planner trial's conversation restart reads: the rider's and the planner's words.

Each entry placed after the command logged before it; the harness's own text, the
workers' records and everything after the run's close left out.
"""

from __future__ import annotations

import importlib.util
import json
import sys

from helpers.paths import REPO_ROOT

_spec = importlib.util.spec_from_file_location(
    "extract_conversation", REPO_ROOT / "scripts" / "testing" / "extract_conversation.py"
)
extract_conversation = importlib.util.module_from_spec(_spec)
sys.modules["extract_conversation"] = extract_conversation
_spec.loader.exec_module(extract_conversation)


def _user(at: str, content) -> dict:
    return {"type": "user", "timestamp": f"2026-12-16T10:{at}Z", "message": {"content": content}}


def _said(at: str, *texts: str, sidechain: bool = False) -> dict:
    blocks = [{"type": "text", "text": t} for t in texts] + [{"type": "tool_use", "name": "Bash"}]
    return {
        "type": "assistant",
        "isSidechain": sidechain,
        "timestamp": f"2026-12-16T10:{at}Z",
        "message": {"id": at, "content": blocks},
    }


def test_the_words_are_kept_in_order_each_after_its_step(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    events = [
        {"seq": 1, "ts": "2026-12-16T10:00:30+00:00", "kind": "tool_call", "command": "new-run"},
        {"seq": 2, "ts": "2026-12-16T10:01:30+00:00", "kind": "overpass_query"},
        {
            "seq": 3,
            "ts": "2026-12-16T10:02:30+00:00",
            "kind": "tool_call",
            "command": "save-request",
        },
        {"seq": 4, "ts": "2026-12-16T10:05:00+00:00", "kind": "tool_call", "command": "close-run"},
    ]
    (run / "events.jsonl").write_text("\n".join(json.dumps(e) for e in events), "utf-8")
    opening = (
        "<command-message>plan-trip</command-message>\n<command-name>/plan-trip</command-name>\n"
        "<command-args>plan my day, call +48 600 700 800</command-args>"
    )
    records = [
        _user("00:00", opening),
        _user("00:01", [{"type": "text", "text": "Base directory for this skill: …"}]),
        _said("01:00", "Run open."),
        _said("01:10", "Drafting the request."),
        _said("01:20", "a worker's words", sidechain=True),
        _user("02:00", "<ide_opened_file>a file</ide_opened_file>\n1. 30min"),
        _user("02:10", "<task-notification>done</task-notification>"),
        _user("02:20", "Another Claude session sent a message: …"),
        _said("03:00", "Saved as v2."),
        _said("06:00", "Closed."),
        _user("06:10", "now something else"),
    ]
    session = tmp_path / "s.jsonl"
    session.write_text("\n".join(json.dumps(r) for r in records), "utf-8")
    logged, closed = extract_conversation.steps_logged(run)
    assert [seq for _, seq in logged] == [1, 3, 4]
    assert extract_conversation.entries(session, logged, closed) == [
        {"role": "rider", "after_step": 0, "text": "plan my day, call <phone>"},
        {"role": "planner", "after_step": 1, "text": "Run open.\n\nDrafting the request."},
        {"role": "rider", "after_step": 1, "text": "1. 30min"},
        {"role": "planner", "after_step": 3, "text": "Saved as v2."},
    ]
