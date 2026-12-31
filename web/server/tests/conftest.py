"""The runs the tests read: a conversation written for them, and a replayed scenario.

No recorded conversation is tracked: it holds a rider's own words. The replayed
run is a tracked scenario's, with a dialogue and a transcript written here.
WEB_RUN and WEB_TRANSCRIPT name a recorded run to test against as well.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from gpx_to_trip.runs import close_run, open_run
from gpx_to_trip_web.library.recording import Agent, Command, Document, Message, Recording, load

ROOT = Path(__file__).resolve().parents[3]
SCENARIO = ROOT / "tests" / "fixtures" / "scenarios" / "multi-day-short"
START = datetime(2027, 5, 1, 9, 0, tzinfo=UTC)


def at(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


@pytest.fixture
def written(tmp_path: Path) -> Recording:
    """A request, work, a stop while a worker runs, a reply; no track, so no map."""
    plan = tmp_path / "workers" / "research-plan-001.json"
    plan.parent.mkdir()
    plan.write_text(json.dumps({"day": 2}), encoding="utf-8")
    job = {"worker": "research-sights", "research_plan": 1}
    return Recording(
        run_id="written",
        folder=tmp_path,
        created_at=at(500),
        messages=[
            Message(at(0), "rider", "Plan this <b>track</b>"),
            Message(at(10), "planner", "I'll look at the route first.", ends_turn=False),
            Message(at(40), "planner", "Research is running."),
            Message(at(90), "planner", "Research is back. Which castle?"),
            Message(at(120), "rider", "The first"),
        ],
        documents=[
            Document(at(30), "research-plan", "workers/research-plan-001.json", 1),
            Document(at(31), "brief", "workers/brief.json", 1, job),
            Document(at(80), "worker-result", "workers/result.json", 1, job),
        ],
        commands=[
            Command(at(5), "new-run"),
            Command(at(12), "inspect-route"),
            Command(at(13), "query-places"),
            Command(at(14), "inspect-route"),
            Command(at(130), "close-run"),
        ],
        agents=[Agent(at(33), '{"prompt": "Your brief is at /r/workers/brief.json"}')],
        track=[],
    )


@pytest.fixture(scope="session")
def replayed_files(tmp_path_factory) -> tuple[Path, Path]:
    """A scenario's run closed with a dialogue, and the transcript of its session."""
    work = tmp_path_factory.mktemp("replayed")
    script = ROOT / "scripts" / "testing" / "replay_scenario.py"
    subprocess.run(
        [sys.executable, script, SCENARIO, "--work", work],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    (run,) = (work / "runs").iterdir()
    documents = [json.loads(line) for line in (run / "documents.jsonl").open(encoding="utf-8")]
    first, last = (datetime.fromisoformat(documents[i]["written_at"]) for i in (0, -1))
    middle = first + (last - first) / 2
    seconds = timedelta(seconds=1)
    said = [
        (first - 2 * seconds, "rider", "Plan this track over two days"),
        (first - seconds, "planner", "I'll read the route."),
        (middle, "planner", "Which night suits you?"),
        (middle + seconds / 10, "rider", "This session is being continued."),
        (middle + seconds / 5, "rider", "The first one"),
        (last + seconds, "planner", "The report is written."),
    ]
    transcript = work / "projects" / "a-project" / "session.jsonl"
    transcript.parent.mkdir(parents=True)
    with (
        (run / "dialogue.jsonl").open("w", encoding="utf-8") as dialogue,
        transcript.open("w", encoding="utf-8") as session,
    ):
        for number, (when, role, text) in enumerate(said):
            ts = when.isoformat().replace("+00:00", "Z")
            dialogue.write(json.dumps({"ts": ts, "role": role, "text": text}) + "\n")
            session.write(_entry(number, ts, role, text, run) + "\n")
    held, closing = open_run(run), last + seconds / 2
    close_run(held, "complete", now=closing)
    held.append_event("tool_call", now=closing, command="close-run", status="ok")
    return run, transcript


def _entry(number: int, ts: str, role: str, text: str, run: Path) -> str:
    """A line as the harness writes it; the first answer calls a command on the run."""
    entry: dict = {"uuid": str(number), "timestamp": ts, "entrypoint": "cli"}
    if role == "rider":
        summary = {"isCompactSummary": True} if "continued" in text else {}
        entry |= {"type": "user", "origin": {"kind": "human"}, **summary}
        entry["message"] = {"role": "user", "content": text}
    else:
        content: list[dict] = [{"type": "text", "text": text}]
        if number == 1:
            command = {"command": f"uv run gpx-to-trip inspect-route runs/{run.name}"}
            content.append({"type": "tool_use", "id": "call", "name": "Bash", "input": command})
        elif number == 5:
            command = {"command": f"uv run gpx-to-trip close-run runs/{run.name}"}
            content.append({"type": "tool_use", "id": "close", "name": "Bash", "input": command})
        entry["type"] = "assistant"
        entry["message"] = {
            "id": f"m{number}",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "stop_reason": "tool_use" if number == 1 else "end_turn",
            "usage": {"input_tokens": 10, "output_tokens": 5},
            "content": content,
        }
    return json.dumps(entry, separators=(",", ":"))


@pytest.fixture(scope="session")
def replayed(replayed_files) -> Recording:
    return load(*replayed_files)


@pytest.fixture(scope="session", params=["replayed", "recorded"])
def played(request, replayed) -> Recording:
    """The replayed run, then the recorded one where one is named."""
    if request.param == "replayed":
        return replayed
    run, transcript = os.environ.get("WEB_RUN"), os.environ.get("WEB_TRANSCRIPT")
    if not run or not transcript:
        pytest.skip("WEB_RUN and WEB_TRANSCRIPT name no recorded run")
    return load(Path(run), Path(transcript))
