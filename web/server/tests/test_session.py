"""The planner's session against a stand-in client: who may write, and what each end leaves."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
import uvicorn
from fastapi.testclient import TestClient
from standin import NOTIFIED, StandIn

from gpx_to_trip_web.api.app import create_app
from gpx_to_trip_web.library.runs import Library, NotFound
from gpx_to_trip_web.session.launch import Setup, project_folder
from gpx_to_trip_web.session.sessions import RIDERS, Refused, Sessions


class Bench:
    """A folder with no run yet, and the stand-ins each server started there."""

    def __init__(self, work: Path, planner: type[StandIn] = StandIn) -> None:
        self._planner = planner
        self.cwd, self.runs = work / "repo", work / "repo" / "runs"
        self.projects, self.scratch = work / "projects", work / "scratch"
        self.runs.mkdir(parents=True)
        self.own = self.projects / project_folder(self.cwd)
        self.clients: list[StandIn] = []
        self.fails: Exception | None = None

    def server(self, setup: Setup = RIDERS) -> Sessions:
        """A server just started: it holds no planner."""
        library = Library(self.runs, self.projects)
        return Sessions(library, self._client, self.cwd, self.projects, self.scratch, setup)

    def _client(self, options) -> StandIn:
        self.clients.append(self._planner(options, self.own, self.fails))
        return self.clients[-1]

    @property
    def planner(self) -> StandIn:
        return self.clients[-1]

    def makes_run(self, source: Path) -> Path:
        """What `new-run` leaves, named in the transcript by the call that made it."""
        run = shutil.copytree(source, self.runs / source.name)
        self.sets(run, status="in_progress", planner_session=self.planner.session)
        events = run / "events.jsonl"
        kept = [x for x in events.read_text(encoding="utf-8").splitlines() if "run_closed" not in x]
        events.write_text("".join(line + "\n" for line in kept), encoding="utf-8")
        self.planner.says(f"Made {source.name}.", ends=False)
        return run

    def closes(self, run: Path) -> None:
        """What `close-run` leaves."""
        self.sets(run, status="complete")
        event = {"kind": "run_closed", "ts": datetime.now(UTC).isoformat()}
        with (run / "events.jsonl").open("a", encoding="utf-8") as events:
            events.write(json.dumps(event) + "\n")

    def sets(self, run: Path, **values) -> None:
        path = run / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8")) | values
        path.write_text(json.dumps(manifest), encoding="utf-8")


@pytest.fixture
def bench(tmp_path) -> Bench:
    return Bench(tmp_path)


async def until(holds: Callable[[], bool]) -> None:
    async with asyncio.timeout(5):
        while not holds():
            await asyncio.sleep(0)


async def asked(bench: Bench, server: Sessions) -> str:
    """A session whose first turn ended in a question."""
    session = await server.start("/plan-trip @example/a.gpx")
    bench.planner.says("Which castle?")
    await until(lambda: not server.live(session).working)
    return session


def test_a_message_is_taken_once_and_only_for_the_newest_question(bench):
    async def play() -> None:
        server = bench.server()
        session = await asked(bench, server)
        assert (server.live(session).question, server.live(session).cut) == (1, False)

        # Clicked twice, or sent from two tabs: one is taken.
        sent = [server.say(session, text, 1) for text in ("The first", "The first")]
        outcomes = await asyncio.gather(*sent, return_exceptions=True)
        assert [type(outcome) for outcome in outcomes] == [type(None), Refused]
        bench.planner.says("And the lunch?")
        await until(lambda: not server.live(session).working)

        # A page that has not seen the newer message.
        with pytest.raises(Refused, match="written since"):
            await server.say(session, "The second", 1)

        # A turn the planner started meanwhile: while it runs, and after it.
        bench.planner.wakes()
        await until(lambda: server.live(session).working)
        with pytest.raises(Refused, match="working"):
            await server.say(session, "At noon", 2)
        bench.planner.says("Research is back. Lunch where?", origin=NOTIFIED)
        await until(lambda: not server.live(session).working)
        with pytest.raises(Refused, match="written since"):
            await server.say(session, "At noon", 2)

        await server.say(session, "At noon", 3)
        assert bench.planner.heard[1:] == ["The first", "At noon"]
        await server.close()
        assert bench.planner.left

    asyncio.run(play())


def test_a_stop_leaves_the_turn_cut_until_a_message_or_a_background_return(bench):
    async def play() -> None:
        server = bench.server()
        session = await asked(bench, server)
        with pytest.raises(Refused, match="no turn"):
            await server.stop(session)
        await server.say(session, "The first", 1)
        bench.planner.sends_out("research", "local_agent")
        bench.planner.sends_out("discovery", "local_bash")
        bench.planner.streams("Looking ", "at it")
        await until(lambda: server.live(session).text == "Looking at it")
        assert [task.worker for task in server.live(session).background] == [True, False]

        await server.stop(session)
        bench.planner.returns("research", "stopped")
        await until(lambda: not server.live(session).working)
        await until(lambda: len(server.live(session).background) == 1)
        stopped = server.live(session)
        assert (stopped.cut, stopped.question, stopped.text) == (True, 1, "")
        assert stopped.problem is None

        bench.planner.returns("discovery")
        bench.planner.wakes()
        await until(lambda: server.live(session).working)
        assert not server.live(session).cut
        bench.planner.says("Discovery is back.", origin=NOTIFIED)
        await until(lambda: not server.live(session).working)

        await server.say(session, "Go on", 2)
        await server.stop(session)
        await until(lambda: server.live(session).cut)
        await server.say(session, "Go on", 2)
        assert server.live(session).working
        await server.close()

    asyncio.run(play())


def test_work_in_the_background_is_named_by_its_command(bench):
    """In the rider's words where the command is known, else as the planner called it."""

    async def play() -> None:
        server = bench.server()
        session = await asked(bench, server)
        planner = bench.planner
        planner.sends_out("a", "local_bash", "uv run gpx-to-trip find-places-along-route a.gpx")
        planner.sends_out("b", "local_bash", "uv run gpx-to-trip prefetch-references --day 2")
        planner.sends_out("c", "local_bash", "sleep 5")
        planner.sends_out("d", "local_agent")
        await until(lambda: len(server.live(session).background) == 4)
        assert [(t.description, t.search) for t in server.live(session).background] == [
            ("Searching for places along the route", True),
            ("Reading about the places, day 2", False),
            ("c's work", False),
            ("d's work", False),
        ]
        await server.close()

    asyncio.run(play())


def test_a_prompt_holds_the_call_until_it_is_answered_once(bench):
    async def play() -> None:
        server = bench.server()
        session = await server.start("/plan-trip")
        for call, allowed in (("one", True), ("two", False)):
            asking = asyncio.create_task(bench.planner.asks(call, f"/elsewhere/{call}"))
            await until(lambda: bool(server.live(session).prompts))
            (prompt,) = server.live(session).prompts
            assert (prompt.id, prompt.tool, prompt.subject) == (call, "Write", f"/elsewhere/{call}")
            server.answer(session, call, allowed)
            with pytest.raises(Refused):
                server.answer(session, call, True)
            assert await asking is allowed
            assert server.live(session).prompts == []

        asking = asyncio.create_task(bench.planner.asks("three", "/elsewhere/three"))
        await until(lambda: bool(server.live(session).prompts))
        await server.stop(session)
        assert await asking is False
        await server.close()

    asyncio.run(play())


def test_a_restarted_server_goes_on_with_the_run_at_the_riders_message(bench, replayed_files):
    async def play() -> None:
        first = bench.server()
        session = await asked(bench, first)
        await first.say(session, "The first", 1)
        run = bench.makes_run(replayed_files[0])
        await until(lambda: first.live(session).run == run.name)
        await first.close()
        for folder in (bench.own, bench.scratch / bench.own.name):
            for name in (session, "another"):
                (folder / name).mkdir(parents=True)

        second = bench.server()
        found = second.live(session)
        assert (found.run, found.working, found.cut, found.question) == (run.name, False, True, 1)
        assert len(bench.clients) == 1  # looking at it starts nothing

        await second.say(session, "Go on", 1)
        assert len(bench.clients) == 2
        options = bench.planner.options
        assert (options.resume, options.session_id) == (session, None)
        assert options.env["GPX_TO_TRIP_PLANNER_SESSION"] == session
        denied = json.loads(options.settings)["sandbox"]["filesystem"]["denyRead"]
        assert [Path(p).name for p in denied] == ["another", "another"]

        # The result a resumed session sends first is not the end of the rider's
        # turn, which has not opened yet: a second click finds the planner working.
        await until(lambda: bench.planner.read)
        await asyncio.sleep(0)
        with pytest.raises(Refused, match="working"):
            await second.say(session, "Go on", 1)
        bench.planner.opens()
        bench.planner.says("Which lunch?")
        await until(lambda: not second.live(session).working)
        assert (second.live(session).question, second.live(session).cut) == (2, False)
        await second.close()

    asyncio.run(play())


def test_a_smoke_runs_setup_narrows_the_session_and_a_riders_is_the_launchers(bench, tmp_path):
    async def settings_of(setup: Setup) -> tuple[dict, dict]:
        server = bench.server(setup)
        await server.start("/plan-trip")
        await server.close()
        return json.loads(bench.planner.options.settings), bench.planner.options.env

    rider, _ = asyncio.run(settings_of(RIDERS))
    assert rider["sandbox"]["network"]["allowedDomains"] == ["*"]
    hidden = tmp_path / "hidden"
    hidden.mkdir()
    setup = Setup(denied=[str(hidden)], domains=[], env={"UV_OFFLINE": "1"}, model="opus")
    narrowed, env = asyncio.run(settings_of(setup))
    assert narrowed["sandbox"]["network"]["allowedDomains"] == []
    assert str(hidden) in narrowed["sandbox"]["filesystem"]["denyRead"]
    assert f"Read(/{hidden}/**)" in narrowed["permissions"]["deny"]
    assert (env["UV_OFFLINE"], env["GPX_TO_TRIP_PLANNER_MODEL"]) == ("1", "opus")
    assert bench.planner.options.model == "opus"


def test_a_session_open_in_another_process_is_not_taken_up(bench, replayed_files):
    """D-120: two planners would write to one run."""
    listed = bench.projects.parent / "sessions"
    listed.mkdir()
    ended = subprocess.Popen([sys.executable, "-c", ""])
    ended.wait()

    def lists(session: str, pid: int, **more) -> None:
        entry = {"pid": pid, "sessionId": session} | more
        (listed / f"{pid}.json").write_text(json.dumps(entry), encoding="utf-8")

    async def play() -> None:
        first = bench.server()
        session = await asked(bench, first)
        lists(session, os.getpid())  # the server's own planner is listed as well
        assert not first.live(session).elsewhere
        await first.say(session, "The first", 1)
        bench.makes_run(replayed_files[0])
        await until(lambda: first.live(session).run is not None)
        await first.close()

        second = bench.server()
        found = second.live(session)
        assert (found.elsewhere, found.cut) == (True, False)
        with pytest.raises(Refused, match="open elsewhere"):
            await second.say(session, "Go on", 1)
        assert len(bench.clients) == 1

        # Not held: its pid is another process's now, it has ended, it is another
        # session's, or the list is not what it was.
        if Path("/proc/self/stat").exists():
            lists(session, os.getpid(), procStart="1")
            assert not second.live(session).elsewhere
        lists("another", os.getpid())
        lists(session, ended.pid)
        (listed / "1.json").write_text("[]", encoding="utf-8")
        (listed / "2.json").write_text("{", encoding="utf-8")
        assert (second.live(session).elsewhere, second.live(session).cut) == (False, True)
        await second.say(session, "Go on", 1)
        assert len(bench.clients) == 2
        await second.close()

    asyncio.run(play())


def test_a_conversation_with_no_run_is_shown_and_is_lost_at_a_restart(bench):
    async def play() -> None:
        first = bench.server()
        session = await asked(bench, first)
        assert [(i.kind, i.text) for i in first.live(session).chat] == [
            ("rider", "/plan-trip @example/a.gpx"),
            ("planner", "Which castle?"),
        ]
        await first.close()
        second = bench.server()
        for ask in (second.live, lambda s: asyncio.run(second.say(s, "x", 1))):
            with pytest.raises(NotFound, match="start again"):
                await asyncio.to_thread(ask, session)

    asyncio.run(play())


def test_the_session_is_left_when_the_run_closes(bench, replayed_files):
    async def play() -> None:
        server = bench.server()
        session = await server.start("/plan-trip")
        run = bench.makes_run(replayed_files[0])
        bench.closes(run)
        await asyncio.sleep(0)
        assert not bench.planner.left  # its closing words are still to come
        bench.planner.says("Have a good ride.")
        await until(lambda: bench.planner.left)
        await until(lambda: not server.live(session).working)
        left = server.live(session)
        assert (left.closed, left.cut, left.problem) == (True, False, None)
        with pytest.raises(Refused, match="closed"):
            await server.say(session, "One more thing", 1)

    asyncio.run(play())


def test_a_session_that_does_not_start_or_breaks_says_why(bench):
    async def play() -> None:
        server = bench.server()
        bench.fails = RuntimeError("the harness exited")
        with pytest.raises(Refused, match="the harness exited\nbwrap: no permission"):
            await server.start("/plan-trip")
        bench.fails = None

        session = await asked(bench, server)
        await server.say(session, "The first", 1)
        bench.planner.result(subtype="error", is_error=True, result="Not logged in")
        await until(lambda: not server.live(session).working)
        assert "Not logged in" in server.live(session).problem
        await server.say(session, "The first", 1)
        assert server.live(session).problem is None

        bench.planner.breaks(RuntimeError("killed"))
        await until(lambda: not server.live(session).working)
        assert (server.live(session).cut, "killed" in server.live(session).problem) == (True, True)
        await server.say(session, "Go on", 1)
        assert bench.planner.options.resume == session
        await server.close()

    asyncio.run(play())


def test_a_page_is_told_what_happens_and_that_the_files_grew(bench, monkeypatch):
    monkeypatch.setattr("gpx_to_trip_web.session.sessions.LOOK_S", 0.01)

    async def play() -> None:
        server = bench.server()
        session = await server.start("/plan-trip")
        told = server.events(session)

        async def next_of(kind: str) -> None:
            async with asyncio.timeout(5):
                while await anext(told) != kind:
                    pass

        await next_of("changed")
        bench.planner.streams("Which")
        await next_of("text")
        assert server.text(session) == "Which"
        bench.planner.says("Which castle?")
        await next_of("ended")
        with bench.planner.transcript.open("a", encoding="utf-8") as lines:
            lines.write("\n")
        await next_of("changed")
        await told.aclose()
        await server.close()

        # Another process takes the session and leaves it: no file of the run changes.
        told = server.events(session)
        assert await anext(told) == "changed"
        listed = bench.projects.parent / "sessions" / "1.json"
        listed.parent.mkdir()
        listed.write_text(json.dumps({"pid": os.getpid(), "sessionId": session}), encoding="utf-8")
        await next_of("changed")
        assert server.live(session).elsewhere
        listed.unlink()
        await next_of("changed")
        assert not server.live(session).elsewhere

        # The server stops: the stream ends by itself.
        server.leave()
        async with asyncio.timeout(5):
            assert [kind async for kind in told if kind != "changed"] == []

    asyncio.run(play())


def test_the_routes_answer_as_the_session_does(bench):
    app = create_app(Library(bench.runs, bench.projects), sessions=bench.server())
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.post("/api/sessions", json={"text": "  "}).status_code == 422
        session = client.post("/api/sessions", json={"text": "/plan-trip"}).json()["session"]
        address = f"/api/sessions/{session}"
        assert client.get(address).json()["working"] is True
        refused = client.post(f"{address}/message", json={"text": "Hello", "answers": 0})
        assert (refused.status_code, refused.json()["detail"]) == (409, "the planner is working")
        assert client.post(f"{address}/prompt/none", json={"allowed": True}).status_code == 409
        assert client.post(f"{address}/stop").status_code == 204
        for unknown in ("/api/sessions/another", "/api/sessions/another/events"):
            assert client.get(unknown).status_code == 404
        # D-115: a page elsewhere starts no planner and stops none.
        for path in ("/api/sessions", f"{address}/stop"):
            elsewhere = {"Origin": "https://elsewhere.example"}
            assert client.post(path, json={"text": "x"}, headers=elsewhere).status_code == 403
        nameless = client.post(f"{address}/stop", headers={"Origin": "null"})
        assert nameless.status_code == 403
        here = {"Origin": "http://127.0.0.1:5173"}
        assert client.get(address, headers=here).status_code == 200
    assert (len(bench.clients), bench.planner.left) == (1, True)


def test_the_stream_reaches_a_page_and_does_not_hold_the_server_open(bench):
    """Over a real connection: the test client gives no answer before it ends."""
    app = create_app(Library(bench.runs, bench.projects), sessions=bench.server())
    config = uvicorn.Config(app, port=0, log_level="error", timeout_graceful_shutdown=1)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        while not server.started:
            assert thread.is_alive()
            time.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=5) as client:
            session = client.post("/api/sessions", json={"text": "/plan-trip"}).json()["session"]
            with client.stream("GET", f"/api/sessions/{session}/events") as events:
                assert events.headers["content-type"].startswith("text/event-stream")
                lines = events.iter_lines()
                assert next(lines) == "event: changed"
                server.should_exit = True
                thread.join(timeout=8)
                assert not thread.is_alive()
    finally:
        server.should_exit = True
        thread.join(timeout=8)
    assert bench.planner.left
