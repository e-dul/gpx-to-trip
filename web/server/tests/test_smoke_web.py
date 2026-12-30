"""The smoke run's conversation with this server: the real app, a stand-in planner behind it.

The runner's side is `scripts/testing/smoke_run.py --web`; the rider model is
played here, so nothing is asked of a model.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import ClassVar

import pytest
import uvicorn
from standin import NOTIFIED, StandIn
from test_session import Bench

from gpx_to_trip_web.api.app import create_app
from gpx_to_trip_web.library.runs import Library

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "smoke_run", ROOT / "scripts" / "testing" / "smoke_run.py"
)
smoke_run = importlib.util.module_from_spec(_spec)
sys.modules["smoke_run"] = smoke_run
_spec.loader.exec_module(smoke_run)
smoke_web = smoke_run.smoke_web


class Playing(StandIn):
    """A planner that answers each message with what the test wrote for it."""

    turns: ClassVar[list] = []

    async def query(self, prompt: str) -> None:
        self.loop = asyncio.get_running_loop()
        await super().query(prompt)
        if self.options.resume and len(self.heard) == 1:
            self.opens()
        self.task = asyncio.create_task(self.turns.pop(0)(self))


class Served:
    """The app over a real connection, started and stopped as the runner's own server is."""

    def __init__(self, bench: Bench) -> None:
        self.address = ""
        self._bench = bench

    def start(self) -> None:
        library = Library(self._bench.runs, self._bench.projects)
        app = create_app(library, "", sessions=self._bench.server())
        config = uvicorn.Config(app, port=0, log_level="error", timeout_graceful_shutdown=1)
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run)
        self._thread.start()
        while not self._server.started:
            assert self._thread.is_alive()
            time.sleep(0.01)
        port = self._server.servers[0].sockets[0].getsockname()[1]
        self.address = f"http://127.0.0.1:{port}"

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=10)
        assert not self._thread.is_alive()


@pytest.fixture
def bench(tmp_path, monkeypatch) -> Bench:
    monkeypatch.setattr(smoke_web, "LAG_S", 0.05)
    monkeypatch.setattr(Playing, "turns", [])
    return Bench(tmp_path, Playing)


def _talk(bench: Bench, recorder) -> smoke_web.WebTalk:
    return smoke_web.WebTalk(
        Served(bench),
        recorder,
        lambda session: bench.own / f"{session}.jsonl",
        smoke_run.rows_of,
        lambda transcript: 7,
        limit_s=10,
    )


def _converse(bench: Bench, talk, recorder, monkeypatch, rider) -> dict:
    monkeypatch.setattr(smoke_run.rider_model, "rider_turn", rider)
    scenario = {
        "opening": "/plan-trip @example/a.gpx",
        "rider": [],
        "turns": [],
        "stop": {"rider_messages": 20, "output_tokens": 1000, "wall_s": 60},
    }
    return asyncio.run(smoke_run.converse(scenario, talk, recorder, bench.cwd, bench.cwd, "none"))


def test_a_whole_conversation_goes_through_the_server(bench, replayed_files, monkeypatch):
    recorder = smoke_run.Recorder()
    talk = _talk(bench, recorder)
    runs: list[Path] = []

    async def opens_the_run(planner: Playing) -> None:
        run = bench.makes_run(replayed_files[0])
        bench.sets(run, created_at=datetime.now(UTC).isoformat())
        runs.append(run)
        assert not await planner.asks("write", "/elsewhere/notes.md")
        planner.streams("Which ", "castle?")
        await asyncio.sleep(0.2)  # written over time, not in the instant the turn ends
        planner.says("Which castle?")

    async def researches(planner: Playing) -> None:
        planner.sends_out("research", "local_agent")
        planner.says("Research is running.")
        await asyncio.sleep(0.3)
        planner.returns("research")
        planner.wakes()
        planner.says("Research is back.", ends=False)
        planner.says("Lunch where?", origin=NOTIFIED)

    async def closes(planner: Playing) -> None:
        bench.closes(runs[0])
        planner.says("Have a good ride.")

    Playing.turns = [opens_the_run, researches, closes]
    seen: list[str] = []

    async def rider(brief, dialogue, cwd, **_) -> dict:
        seen.append(dialogue[-1]["text"])
        if len(seen) == 2:  # the planner writes while the rider does

            def writes() -> None:
                bench.planner.wakes()
                bench.planner.says("And what buffer?", origin=NOTIFIED)

            bench.planner.loop.call_soon_threadsafe(writes)
            await asyncio.sleep(0.2)
        return {"reply": f"Answer {len(seen)}"}

    outcome = _converse(bench, talk, recorder, monkeypatch, rider)
    assert outcome["stop"] == "closed"
    first = f"Made {runs[0].name}.\n\nWhich castle?"  # every text of the turn is heard
    assert seen == [first, "Research is back.\n\nLunch where?", "And what buffer?"]
    assert [(row["role"], row["text"]) for row in recorder.dialogue] == [
        ("rider", "/plan-trip @example/a.gpx"),
        ("planner", first),
        ("rider", "Answer 1"),
        ("planner", "Research is running."),
        ("planner", "Research is back.\n\nLunch where?"),
        ("planner", "And what buffer?"),
        ("rider", "Answer 3"),
        ("planner", "Have a good ride."),
    ]
    kinds = [message["kind"] for message in recorder.messages]
    assert kinds == ["opening", "rider", "continued", "continued", "rider"]
    told = talk.record()
    assert told.pop("streamed") > 0
    assert told == {
        "restarts": 1,
        "refused": ["the planner has written since"],
        "prompts": [{"tool": "Write", "subject": "/elsewhere/notes.md", "worker": False}],
        "problems": [],
    }
    assert [client.options.resume for client in bench.clients] == [None, bench.planner.session]


def test_a_failed_turn_ends_the_conversation_with_its_reason(bench, monkeypatch):
    async def fails(planner: Playing) -> None:
        planner.result(subtype="error", is_error=True, result="usage limit reached")

    Playing.turns = [fails]
    recorder = smoke_run.Recorder()
    with pytest.raises(smoke_web.WebError, match="usage limit reached"):
        _converse(bench, _talk(bench, recorder), recorder, monkeypatch, None)
    assert bench.planner.left


def test_a_wait_with_no_turn_of_the_planners_ends_in_time(bench):
    async def leaves_work_out(planner: Playing) -> None:
        planner.sends_out("discovery", "local_bash")
        planner.says("Discovery is running.")

    Playing.turns = [leaves_work_out]
    recorder = smoke_run.Recorder()

    async def play() -> None:
        async with _talk(bench, recorder) as talk:
            await talk.say("/plan-trip", "opening")
            assert recorder.open_tasks == {"discovery's work"}
            assert await talk.own_turn(0.3) is False
            bench.planner.loop.call_soon_threadsafe(bench.planner.returns, "discovery")
            assert await talk.own_turn(5) is True  # returned, and nothing was said of it
        assert (recorder.open_tasks, len(recorder.messages)) == (set(), 1)

    asyncio.run(play())


def test_the_runners_server_starts_from_a_checkout_with_no_run_open(tmp_path, monkeypatch):
    """The script itself, with the setup the runner writes for it."""
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))
    setup = smoke_run.web_setup(
        ROOT, tmp_path, tmp_path, "recorded", {"model": "sonnet", "effort": None}, True
    )
    server = smoke_web.Server(ROOT, setup, tmp_path / "server")
    server.start()
    try:
        assert smoke_web._get(f"{server.address}/api/runs")["opened"] == ""
        with pytest.raises(smoke_web.WebError, match="404"):
            smoke_web._get(f"{server.address}/api/sessions/none")
    finally:
        server.stop()
    (tmp_path / "server.json").write_text('{"unknown": 1}', encoding="utf-8")
    with pytest.raises(smoke_web.WebError, match="did not start"):
        server.start()


def test_what_the_sdk_would_tell_is_read_from_the_transcript(tmp_path):
    usage = {"input_tokens": 1_000_000, "output_tokens": 100_000}
    use = {"type": "tool_use", "id": "c", "name": "Bash", "input": {"command": "python3 x.py"}}
    result = {
        "type": "tool_result",
        "tool_use_id": "c",
        "content": "no such file",
        "is_error": True,
    }
    records = [
        {
            "type": "assistant",
            "version": "2.1.357",
            "message": {
                "id": "m",
                "model": "claude-sonnet-5-6",
                "usage": usage,
                "content": [use],
            },
        },
        {"type": "user", "message": {"content": [result]}},
    ]
    transcript = tmp_path / "s.jsonl"
    lines = [json.dumps(r | {"timestamp": "2026-12-30T10:00:00Z"}) + "\n" for r in records]
    transcript.write_text("".join(lines), encoding="utf-8")
    recorder = smoke_run.Recorder()
    smoke_run.take_transcript(recorder, transcript)
    call = recorder.calls["c"]
    assert (call["tool"], call["is_error"], call["result"]) == ("Bash", True, "no such file")
    assert recorder.init == {"claude_code_version": "2.1.357", "model": "claude-sonnet-5-6"}
    assert recorder.result == {
        "total_cost_usd": pytest.approx(3.0),
        "model_usage": {"sonnet": {"costUSD": pytest.approx(3.0)}},
    }
