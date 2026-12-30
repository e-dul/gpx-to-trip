"""D-97: the dialogue export the skill runs before a close (scripts/runtime/export_dialogue.py).

Read as a module, on small transcripts built in a temporary directory. The
export is a record and gates nothing: whether the rider had a turn on the last
saved plan is a grader's test, tests/scripts/test_grade_run.py.
"""

from __future__ import annotations

import importlib.util
import json
import os
import stat
import sys
from pathlib import Path

import pytest
from helpers.paths import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "runtime" / "export_dialogue.py"
_spec = importlib.util.spec_from_file_location("export_dialogue", SCRIPT)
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
    return _user(minute, f"{export.INVOKED}\n<command-args>{arguments}</command-args>")


def _queued(minute, *texts, origin="human"):
    prompt = [{"type": "text", "text": text} for text in texts]
    attachment = {
        "type": "queued_command",
        "commandMode": "prompt",
        "prompt": prompt,
        "origin": {"kind": origin},
    }
    return {"type": "attachment", "timestamp": _at(minute), "attachment": attachment}


def _rejected(minute, reason):
    text = (
        "The user doesn't want to proceed with this tool use. The tool use was rejected. "
        f"{export.REJECTED} {reason}"
    )
    content = [{"type": "tool_result", "content": text, "is_error": True}]
    return {
        "type": "user",
        "timestamp": _at(minute),
        "message": {"content": content},
        "toolUseResult": "User rejected tool use",
    }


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


def _make_run(directory: Path, created: str = "2026-11-21T10:02:00.000000+00:00", **manifest):
    directory.mkdir(parents=True)
    body = {"run_id": directory.name, "created_at": created, "status": "in_progress", **manifest}
    (directory / "manifest.json").write_text(json.dumps(body), encoding="utf-8")
    (directory / "events.jsonl").write_text("", encoding="utf-8")
    return directory


def _close(directory: Path, ts: str = "2026-11-21T10:10:00.000000+00:00"):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    manifest["status"] = "complete"
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    _log(directory, {"kind": "run_closed", "ts": ts})


def _log(directory: Path, *events: dict):
    with (directory / "events.jsonl").open("a", encoding="utf-8") as stream:
        stream.writelines(json.dumps(event) + "\n" for event in events)


@pytest.fixture
def project(tmp_path) -> Path:
    return tmp_path / "work"


@pytest.fixture
def run(project) -> Path:
    return _make_run(project / "runs" / RUN)


def _transcript(tmp_path, records, name="session.jsonl"):
    path = tmp_path / name
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return path


# --- the dialogue --------------------------------------------------------------


def test_the_dialogue_is_the_riders_and_planners_text_from_the_first_naming_to_the_close(
    tmp_path, run
):
    until = export._instant("2026-11-21T10:10:00+00:00")
    assert export.dialogue(_transcript(tmp_path, _session()), run, until) == [
        {"ts": _at(1), "role": "rider", "text": "@track.gpx full day,\nstart 9:00"},
        {"ts": _at(3), "role": "planner", "text": "What date?", "ends_turn": False},
        {"ts": _at(5), "role": "rider", "text": "Monday, «Przełęcz»  as  typed\n"},
        {"ts": _at(8), "role": "rider", "text": "why <system-reminder> in my own words?"},
        {"ts": _at(9), "role": "planner", "text": "Closing.", "ends_turn": False},
    ]


def test_a_queued_message_and_a_rejections_reason_are_the_riders(tmp_path, run):
    records = [
        _invoked(1, "a trip"),
        _planner(3, _text(f"working in runs/{RUN}")),
        _queued(4, "<ide_opened_file>a file</ide_opened_file>", "also the lake, 20 min"),
        _queued(4, "[Subagent hand-back] a report", origin="peer"),
        _rejected(5, "keep the 10 minutes"),
        {
            "type": "user",
            "timestamp": _at(5),
            "message": {"content": [{"type": "tool_result", "content": "refused by a rule"}]},
            "toolUseResult": "Error",
        },
    ]

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert [(row["role"], row["text"]) for row in rows] == [
        ("rider", "a trip"),
        ("planner", f"working in runs/{RUN}"),
        ("rider", "also the lake, 20 min"),
        ("rider", "keep the 10 minutes"),
    ]


def _stopping(record, reason):
    record["message"]["stop_reason"] = reason
    return record


def test_a_planner_row_says_whether_the_planner_stopped_there(tmp_path, run):
    call = {"type": "tool_use", "name": "Bash", "input": {"command": f"R=runs/{RUN}"}}
    records = [
        _invoked(1, "@track.gpx"),
        _stopping(_planner(2, _text("I'll read the route."), call), "tool_use"),
        _stopping(_planner(3, _text("Which night?")), "end_turn"),
        _user(4, "the first"),
    ]
    rows = export.dialogue(_transcript(tmp_path, records), run)
    assert [row.get("ends_turn") for row in rows] == [None, False, True, None]


def test_the_mark_of_a_stopped_turn_is_not_the_riders(tmp_path, run):
    """As a headless session writes it: a user record with no origin."""
    said = "Why «[Request interrupted by user]»?"
    marks = ["[Request interrupted by user]", "[Request interrupted by user for tool use]"]
    records = [
        _user(1, f"plan runs/{RUN}", origin=None, entrypoint="sdk-py"),
        *(_user(2, mark, origin=None, entrypoint="sdk-py") for mark in marks),
        _user(3, said, origin=None, entrypoint="sdk-py"),
    ]
    rows = export.dialogue(_transcript(tmp_path, records), run)
    assert [row["text"] for row in rows] == [f"plan runs/{RUN}", said]


def test_a_line_the_session_is_still_writing_is_left_for_later(tmp_path, run):
    whole = _transcript(tmp_path, [_invoked(1, "@track.gpx"), _planner(2, _text(f"runs/{RUN}"))])
    rows = export.dialogue(whole, run)
    line = json.dumps(_planner(3, _text("Przełęcz")), ensure_ascii=False).encode()
    middle = line.index("ł".encode()) + 1  # inside a letter
    with whole.open("ab") as stream:
        stream.write(line[:middle])
    assert export.dialogue(whole, run) == rows


def test_a_session_without_plan_trip_starts_at_the_riders_message_before_the_run(tmp_path, run):
    records = [
        _user(0, "an earlier question"),
        _planner(0, _text("an earlier answer")),
        _user(1, "plan a day from track.gpx"),
        _planner(3, _text(f"Created runs/{RUN}")),
    ]

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert rows[0] == {"ts": _at(1), "role": "rider", "text": "plan a day from track.gpx"}
    assert len(rows) == 2


def test_a_session_that_did_not_create_the_run_is_marked_partial(tmp_path, project):
    run = _make_run(project / "runs" / RUN, created="2026-11-21T09:00:00+00:00")
    records = [_user(1, f"continue runs/{RUN}"), _planner(2, _text("Picking it up."))]

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert rows[0]["role"] == "note"
    assert rows[0]["text"].startswith("Partial:")
    assert [row["role"] for row in rows[1:]] == ["rider", "planner"]


@pytest.mark.parametrize("named", ["another-run", f"{RUN}-alt", f"{RUN}-dialogue.jsonl"])
def test_another_sessions_transcript_is_refused(tmp_path, run, named):
    records = [_invoked(1, "a trip"), _planner(3, _text(f"working in runs/{named}"))]

    with pytest.raises(ValueError, match="never names"):
        export.dialogue(_transcript(tmp_path, records), run)


# --- the export ------------------------------------------------------------------


def _main(run, transcript=None, environ=None) -> int:
    argv = [str(run)] + ([] if transcript is None else ["--transcript", str(transcript)])
    return export.main(argv, environ or {})


def _saved(run: Path, minute: int, exit_code: int = 0):
    event = {"kind": "tool_call", "command": "save-plan", "exit_code": exit_code}
    _log(run, {**event, "ts": f"2026-11-21T10:{minute:02d}:00+00:00"})


def test_an_open_run_gets_its_dialogue_inside_replaced_on_a_retry(tmp_path, run):
    assert _main(run, _transcript(tmp_path, _session())) == export.EXIT_OK

    written = run / "dialogue.jsonl"
    assert len(written.read_text(encoding="utf-8").splitlines()) == 7  # to the session's end
    assert stat.S_IMODE(written.stat().st_mode) == 0o600
    assert _main(run, _transcript(tmp_path, _session()[:4])) == export.EXIT_OK
    assert len(written.read_text(encoding="utf-8").splitlines()) == 2


def test_a_closed_run_gets_it_beside_never_inside_never_replaced(tmp_path, run):
    _close(run)
    inside = {path.name: path.read_bytes() for path in run.iterdir()}
    beside = run.parent / f"{RUN}-dialogue.jsonl"

    assert _main(run, _transcript(tmp_path, _session())) == export.EXIT_OK

    assert len(beside.read_text(encoding="utf-8").splitlines()) == 5  # to the close
    assert stat.S_IMODE(beside.stat().st_mode) == 0o600
    assert {path.name: path.read_bytes() for path in run.iterdir()} == inside
    assert _main(run, _transcript(tmp_path, _session())) == export.EXIT_FAILED
    assert len(beside.read_text(encoding="utf-8").splitlines()) == 5


def test_no_rider_row_after_the_last_saved_plan_exits_0_all_the_same(tmp_path, run):
    """D-98: the dialogue is a record; the turn is the grader's to test afterwards."""
    _saved(run, 4)
    _saved(run, 9)

    assert _main(run, _transcript(tmp_path, _session()[:-3])) == export.EXIT_OK
    assert (run / "dialogue.jsonl").is_file()


def _headless(records, entrypoint="sdk-py"):
    """The same records as a headless session writes them: no ``origin``, an entrypoint."""
    out = []
    for record in records:
        record = {key: value for key, value in record.items() if key != "origin"}
        out.append({**record, "entrypoint": entrypoint})
    return out


@pytest.mark.parametrize("entrypoint", ["sdk-py", "sdk-cli"])
def test_a_headless_sessions_rider_has_no_origin_and_is_still_the_rider(tmp_path, run, entrypoint):
    """D-97: `claude -p` and the Agent SDK record the rider's message with no origin."""
    records = _headless(
        [
            _invoked(1, "a trip"),
            _user(1, "Base directory for this skill", origin=None, isMeta=True),
            _planner(3, _text(f"working in runs/{RUN}")),
            _user(4, "make the middle part a bit shorter"),
            _planner(5, _text("Which middle part?")),
            _user(6, "accept, close the run"),
        ],
        entrypoint,
    )

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert [(row["role"], row["text"]) for row in rows] == [
        ("rider", "a trip"),
        ("planner", f"working in runs/{RUN}"),
        ("rider", "make the middle part a bit shorter"),
        ("planner", "Which middle part?"),
        ("rider", "accept, close the run"),
    ]


def test_a_headless_sessions_compaction_summary_is_not_the_riders(tmp_path, run):
    """An auto-compaction writes its summary as a ``user`` record marked ``isCompactSummary``."""
    records = _headless(
        [
            _invoked(1, "a trip"),
            _planner(3, _text(f"working in runs/{RUN}")),
            _user(4, "start day 2 at 10:00"),
            _user(
                5,
                "This session is being continued from a previous conversation that ran out "
                "of context. Summary: the rider asked to start day 2 at 10:00.",
                isCompactSummary=True,
                isVisibleInTranscriptOnly=True,
            ),
            _planner(6, _text("Day 2 now starts at 10:00.")),
        ]
    )

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert [(row["role"], row["text"]) for row in rows] == [
        ("rider", "a trip"),
        ("planner", f"working in runs/{RUN}"),
        ("rider", "start day 2 at 10:00"),
        ("planner", "Day 2 now starts at 10:00."),
    ]


def test_a_headless_sessions_message_queued_mid_turn_is_the_riders(tmp_path, run):
    """D-97: the 2026-12-23 smoke run lost «… I want 1 h walking Głogów old town», sent while
    the planner worked: the Agent SDK queued it with no origin, beside the planner's own task
    notifications, which carry one."""
    queued = _queued(4, "and 1 h in the old town after the ride")
    del queued["attachment"]["origin"]
    notice = _queued(4, "<task-notification>a worker returned</task-notification>")
    notice["attachment"].update(
        commandMode="task-notification",
        origin={"kind": "task-notification", "producer": "session-task"},
    )
    records = _headless(
        [_invoked(1, "a trip"), _planner(3, _text(f"working in runs/{RUN}")), notice, queued]
    )

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert [(row["role"], row["text"]) for row in rows] == [
        ("rider", "a trip"),
        ("planner", f"working in runs/{RUN}"),
        ("rider", "and 1 h in the old town after the ride"),
    ]


def test_a_tool_result_quoting_the_rejection_phrase_is_not_a_rejection(tmp_path, run):
    """D-97: a planner printed this script's source, phrase and all."""
    output = f'source of the exporter: REJECTED = "{export.REJECTED}" and more'
    records = [
        _invoked(1, "a trip"),
        _planner(3, _text(f"working in runs/{RUN}")),
        {
            "type": "user",
            "timestamp": _at(4),
            "message": {"content": [{"type": "tool_result", "content": output}]},
            "toolUseResult": {"stdout": output},
        },
    ]

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert [row["role"] for row in rows] == ["rider", "planner"]


def test_an_interactive_record_without_origin_is_not_the_rider(tmp_path, run):
    """The headless rule reads the entrypoint; an interactive record keeps the origin rule."""
    records = [
        _invoked(1, "a trip"),
        _planner(3, _text(f"working in runs/{RUN}")),
        _user(4, "harness text", origin=None, entrypoint="claude-vscode"),
        _user(5, "no entrypoint at all", origin=None),
    ]

    rows = export.dialogue(_transcript(tmp_path, records), run)

    assert [row["role"] for row in rows] == ["rider", "planner"]


def test_nothing_to_export_exits_1_and_writes_nothing(tmp_path, run):
    assert _main(run, tmp_path / "absent.jsonl") == export.EXIT_FAILED
    assert _main(tmp_path / "not-a-run", _transcript(tmp_path, _session())) == export.EXIT_FAILED
    assert not (run / "dialogue.jsonl").exists()


def test_the_session_is_the_newest_transcript_of_the_project_naming_the_run(tmp_path, project):
    run = _make_run(project / "runs" / RUN)
    sessions = tmp_path / "config" / "projects" / str(project.resolve()).replace("/", "-")
    sessions.mkdir(parents=True)
    older = _transcript(sessions, _session(), name="older.jsonl")
    newer = _transcript(sessions, _session(), name="newer.jsonl")
    other = _transcript(sessions, [_planner(3, _text("runs/another-run"))], name="other.jsonl")
    os.utime(older, (1, 1))
    os.utime(newer, (2, 2))
    os.utime(other, (3, 3))

    environ = {"CLAUDE_CONFIG_DIR": str(tmp_path / "config")}
    assert export.find_transcript(run, environ) == newer
    assert _main(run, environ=environ) == export.EXIT_OK
