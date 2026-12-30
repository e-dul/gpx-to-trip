"""The runs listed, and the session found for each."""

from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

import pytest

from gpx_to_trip_web.library.conversation import spoken
from gpx_to_trip_web.library.recording import load
from gpx_to_trip_web.library.runs import KEPT_OPEN, Library, NotFound
from gpx_to_trip_web.view.conversation import moments
from gpx_to_trip_web.view.state import state_at

LAST = "The report is written."


@pytest.fixture
def runs(replayed_files, tmp_path) -> Path:
    """The replayed run, an older one with no transcript, one with no dialogue, a stray folder."""
    run, _ = replayed_files
    folder = tmp_path / "runs"
    shutil.copytree(run, folder / run.name)
    older = shutil.copytree(run, folder / "20200101T000000Z-older")
    _change_manifest(older, created_at="2020-01-01T00:00:00+00:00")
    (older / "dialogue.jsonl").write_text(
        '{"ts": "2020-01-01T00:00:00.000Z", "role": "rider", "text": "Hello"}\n', encoding="utf-8"
    )
    silent = shutil.copytree(run, folder / "20990101T000000Z-no-dialogue")
    (silent / "dialogue.jsonl").unlink()
    (folder / "stray").mkdir()
    return folder


def _change_manifest(run: Path, **values) -> None:
    path = run / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) | values
    path.write_text(json.dumps(manifest), encoding="utf-8")


def test_the_list_holds_the_runs_with_a_dialogue(replayed_files, runs):
    run, transcript = replayed_files
    newest, older = Library(runs, transcript.parent.parent).entries()
    assert (newest.name, newest.title, newest.problem) == (run.name, "multi-day-short", None)
    assert newest.session is None
    assert (older.title, older.problem) == ("older", "its transcript is not here")


def test_a_run_opens_by_its_name_and_no_other_folder_does(replayed_files, runs):
    run, transcript = replayed_files
    library = Library(runs, transcript.parent.parent)
    assert library.open(run.name).folder == runs / run.name
    assert library.open(run.name) is library.open(run.name)
    for refused in ("20200101T000000Z-older", "20990101T000000Z-no-dialogue", "stray", "../runs"):
        with pytest.raises(NotFound):
            library.open(refused)


def test_a_run_closed_since_is_listed(replayed_files, tmp_path):
    run, transcript = replayed_files
    library = Library(tmp_path / "later", transcript.parent.parent)
    assert library.entries() == []
    shutil.copytree(run, tmp_path / "later" / run.name)
    assert [entry.name for entry in library.entries()] == [run.name]


def test_a_run_kept_elsewhere_is_listed_with_its_transcript(replayed_files, tmp_path):
    run, transcript = replayed_files
    library = Library(tmp_path, tmp_path, {run: transcript})
    assert [(e.name, e.problem) for e in library.entries()] == [(run.name, None)]
    assert library.open(run.name).messages
    with pytest.raises(NotFound, match="no run in"):
        library.add(tmp_path)


def test_a_session_that_only_names_the_run_is_not_its_transcript(replayed_files, runs, tmp_path):
    run, transcript = replayed_files
    projects = tmp_path / "projects"
    (projects / "a").mkdir(parents=True)
    review = projects / "a" / "review.jsonl"
    review.write_text(f'{{"text":"a review that names {run.name}"}}\n', encoding="utf-8")
    assert Library(runs, projects).entries()[0].problem == "its transcript is not here"
    for copy in ("one", "two"):
        shutil.copy(transcript, projects / "a" / f"{copy}.jsonl")
    assert Library(runs, projects).entries()[0].problem == "several transcripts hold it"


SESSION = "5dcd04fb-94d5-42aa-b74e-5514581ee305"


def _cut(run: Path, transcript: Path, work: Path, until: datetime) -> Library:
    """The run as it stood at a moment, in progress, its session in the middle of a line."""
    folder = shutil.copytree(run, work / "runs" / run.name)
    _change_manifest(folder, status="in_progress", planner_session=SESSION)
    (folder / "dialogue.jsonl").unlink()
    session = work / "projects" / "a" / f"{SESSION}.jsonl"
    session.parent.mkdir(parents=True)
    for source, target, key in (
        (run / "events.jsonl", folder / "events.jsonl", "ts"),
        (run / "documents.jsonl", folder / "documents.jsonl", "written_at"),
        (transcript, session, "timestamp"),
    ):
        lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [x for x in lines if datetime.fromisoformat(json.loads(x)[key]) <= until]
        target.write_text("".join(kept), encoding="utf-8")
    with session.open("a", encoding="utf-8") as stream:
        stream.write('{"type": "assistant", "mess')
    return Library(work / "runs", work / "projects")


def test_an_open_run_shows_what_the_closed_one_shows_at_that_moment(replayed_files, tmp_path):
    run, transcript = replayed_files
    closed = load(run, transcript)
    # The rider's request and the planner's first words come before the run itself.
    points = [m for m in moments(closed) if m.at >= closed.created_at and m.label != LAST]
    assert len(points) > 5
    for moment in points:
        library = _cut(run, transcript, tmp_path / str(moment.index), moment.at)
        (entry,) = library.entries()
        assert (entry.in_progress, entry.problem) == (True, None)
        held = library.open(run.name)
        assert not held.closed
        found = moments(held)
        assert found == moments(closed)[: len(found)]
        assert found[-1].at == moment.at
        assert state_at(held, found[-1]) == state_at(closed, moments(closed)[len(found) - 1])


def test_a_task_lost_is_read_with_its_call(replayed_files, tmp_path):
    """As the harness writes them: the call, then the notification of its end, queued."""
    run, transcript = replayed_files

    def call(name: str) -> dict:
        block = {
            "type": "tool_use",
            "id": name,
            "name": "Agent",
            "input": {"prompt": f"{name}.json"},
        }
        message = {"role": "assistant", "stop_reason": "tool_use", "content": [block]}
        return {"type": "assistant", "timestamp": "2100-01-01T00:00:00Z", "message": message}

    def ended(name: str, status: str, second: int, operation: str = "enqueue") -> dict:
        content = (
            f"<task-notification>\n<task-id>x</task-id>\n<tool-use-id>{name}</tool-use-id>\n"
            f"<status>{status}</status>\n</task-notification>"
        )
        stamp = f"2100-01-01T00:00:{second:02}Z"
        return {
            "type": "queue-operation",
            "operation": operation,
            "timestamp": stamp,
            "content": content,
        }

    rows = [
        *(call(name) for name in ("back", "killed", "stopped")),
        ended("back", "completed", 10),
        ended("killed", "killed", 20),
        ended("killed", "killed", 50, "remove"),
        ended("stopped", "stopped", 30),
    ]
    session = tmp_path / "session.jsonl"
    session.write_text(transcript.read_text(encoding="utf-8"), encoding="utf-8")
    assert load(run, session).losses == []
    with session.open("a", encoding="utf-8") as lines:
        lines.writelines(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
    lost = load(run, session).losses
    assert [(loss.at.second, loss.call) for loss in lost] == [
        (20, '{"prompt": "killed.json"}'),
        (30, '{"prompt": "stopped.json"}'),
    ]


def test_an_open_run_is_read_again_when_it_grows(replayed_files, tmp_path):
    run, transcript = replayed_files
    closed = load(run, transcript)
    library = _cut(run, transcript, tmp_path, moments(closed)[3].at)
    before = library.open(run.name)
    assert library.open(run.name) is before
    with (tmp_path / "runs" / run.name / "events.jsonl").open("a", encoding="utf-8") as events:
        event = {"kind": "tool_call", "ts": "2100-01-01T00:00:00Z", "command": "fit-stops"}
        events.write(json.dumps(event | {"status": "ok"}) + "\n")
    assert len(library.open(run.name).commands) == len(before.commands) + 1


def test_a_call_that_ran_steps_is_recorded_as_its_steps(replayed_files, tmp_path):
    run, transcript = replayed_files
    copy = shutil.copytree(run, tmp_path / run.name)
    before = load(run, transcript)
    steps = [
        {"command": "save-request", "status": "ok"},
        {"command": "propose-stages", "status": "error"},
    ]
    call = {"kind": "tool_call", "ts": "2100-01-01T00:00:00Z", "command": "apply-change"}
    with (copy / "events.jsonl").open("a", encoding="utf-8") as events:
        events.write(json.dumps(call | {"status": "error", "steps": steps}) + "\n")
    after = load(copy, transcript)
    assert [c.name for c in after.commands[len(before.commands) :]] == ["save-request"]
    assert [c.name for c in after.failed[len(before.failed) :]] == ["propose-stages"]


def test_a_run_without_its_transcript_is_shown_where_its_dialogue_tells_the_turns(
    replayed_files, tmp_path
):
    run, transcript = replayed_files
    whole = load(run, transcript)
    folder = shutil.copytree(run, tmp_path / "runs" / run.name)
    _change_manifest(folder, planner_session=SESSION)
    rows = [json.dumps(row) + "\n" for row in spoken(transcript, run, None)]
    (folder / "dialogue.jsonl").write_text("".join(rows), encoding="utf-8")
    library = Library(tmp_path / "runs", tmp_path / "projects")
    assert [entry.problem for entry in library.entries()] == [None]
    alone = library.open(run.name)
    assert (alone.messages, alone.transcript) == (whole.messages, None)


def test_a_session_cleared_since_its_launch_is_found_by_time(replayed_files, tmp_path):
    """The run names the session the launcher started; the one that planned it has another id."""
    run, transcript = replayed_files
    folder = shutil.copytree(run, tmp_path / "runs" / run.name)
    _change_manifest(folder, planner_session=SESSION)
    projects = tmp_path / "projects"
    (projects / "a").mkdir(parents=True)
    (projects / "a" / f"{SESSION}.jsonl").write_text("{}\n", encoding="utf-8")
    shutil.copy(transcript, projects / "a" / "after-clear.jsonl")
    opened = Library(tmp_path / "runs", projects).open(run.name)
    assert opened.transcript.name == "after-clear.jsonl"


def test_the_planners_words_after_the_close_are_kept_and_later_talk_is_not(
    replayed_files, tmp_path
):
    run, transcript = replayed_files
    longer = shutil.copy(transcript, tmp_path / "longer.jsonl")
    later = {
        "type": "user",
        "timestamp": "2100-01-01T00:00:00Z",
        "origin": {"kind": "human"},
        "message": {"content": "now fix the code"},
    }
    with longer.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(later) + "\n")
    assert load(run, longer).messages[-1].text == LAST


def test_only_the_last_few_runs_are_kept_in_memory(replayed_files, tmp_path):
    run, transcript = replayed_files
    for number in range(KEPT_OPEN + 1):
        shutil.copytree(run, tmp_path / f"run-{number}")
    library = Library(tmp_path, transcript.parent.parent)
    first = library.open("run-0")
    for number in range(1, KEPT_OPEN + 1):
        library.open(f"run-{number}")
    assert library.open("run-0") is not first
