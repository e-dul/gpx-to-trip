"""A smoke run's conversation held with the web UI's server, as its page holds it (testing § 13).

`smoke_run.py --web` uses it in place of the SDK's client. It starts a
session, listens to its events, asks for the state when told to, and sends each
message with the number of the question it answers (D-119). A message refused
because the planner wrote meanwhile is dropped and the rider asked again. A
permission prompt is refused, as a headless session's is. The server is stopped
and started once, between two turns, so the session is taken up again (D-120).

The server says when a turn ends; the words are read from the session's
transcript, by the dialogue export's reading, since the page's are rendered as
HTML. That the page shows the same newest message is checked after every turn
(``problems``). What the SDK's messages tell the other way (the calls, the
model, the cost) is read from the transcript at the end; the cost is therefore
an estimate (`session_cost.py`).

Standard library only, so the runner's environment needs nothing of the
server's.
"""

from __future__ import annotations

import json
import socket
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol, Self

START_S = 60
STOP_S = 40  # the harness is given up to 20 s to leave
QUIET_S = 5  # a silent stream is opened again after it, as by a page reloaded
LAG_S = 1  # how long the transcript may be behind the end of a turn


class WebError(Exception):
    """The server failed, or refused what it should have taken."""


class Refused(Exception):
    """A message the server did not take; the message says why."""


class Reached(Protocol):
    """A server: where it is, and how it is started again."""

    address: str

    def start(self) -> None: ...
    def stop(self) -> None: ...


class Server:
    """The web UI's server, run from a working directory with its own environment."""

    def __init__(self, work: Path, setup: dict[str, Any], kept: Path) -> None:
        """``kept``: where the setup and the server's output go, out of the planner's reach."""
        self.address = ""
        self._work = work
        self._setup = kept.with_suffix(".json")
        self._setup.write_text(json.dumps(setup), encoding="utf-8")
        self._log = kept.with_suffix(".log")
        self._process: subprocess.Popen | None = None

    def start(self) -> None:
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            port = free.getsockname()[1]
        self.address = f"http://127.0.0.1:{port}"
        script = self._work / "scripts" / "testing" / "smoke_server.py"
        python = self._work / ".venv" / "bin" / "python"
        with self._log.open("a", encoding="utf-8") as log:
            self._process = subprocess.Popen(
                [python, script, "--port", str(port), "--setup", self._setup],
                cwd=self._work,
                stdout=log,
                stderr=log,
            )
        until = time.monotonic() + START_S
        while time.monotonic() < until:
            if self._process.poll() is not None:
                break
            try:
                _get(f"{self.address}/api/runs")
                return
            except WebError:
                time.sleep(0.2)
        self.stop()
        raise WebError(f"the server did not start: {self._log.read_text(encoding='utf-8')[-800:]}")

    def stop(self) -> None:
        if self._process is None:
            return
        self._process.terminate()
        try:
            self._process.wait(STOP_S)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        self._process = None


def _get(address: str, body: dict | None = None) -> Any:
    """The answer's JSON, None where it holds none; `Refused` on a 409."""
    request = urllib.request.Request(
        address,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=START_S) as answer:
            held = answer.read()
    except urllib.error.HTTPError as problem:
        said = problem.read().decode(errors="replace")
        if problem.code == 409:
            raise Refused(json.loads(said)["detail"]) from problem
        raise WebError(f"{address}: {problem.code} {said[:300]}") from problem
    except OSError as problem:
        raise WebError(f"{address}: {problem}") from problem
    return json.loads(held) if held else None


class Page:
    """What the page asks of the server for one session."""

    def __init__(self, server: Reached) -> None:
        self._server = server
        self.session = ""

    def start(self, text: str) -> None:
        self.session = _get(f"{self._server.address}/api/sessions", {"text": text})["session"]

    def state(self) -> dict[str, Any]:
        return _get(self._own())

    def say(self, text: str, answers: int) -> None:
        _get(f"{self._own()}/message", {"text": text, "answers": answers})

    def refuse(self, prompt: str) -> None:
        _get(f"{self._own()}/prompt/{prompt}", {"allowed": False})

    def newest_shown(self, run: str) -> datetime | None:
        """When the newest planner message the page shows was written."""
        run_at = f"{self._server.address}/api/runs/{run}"
        last = len(_get(run_at)["moments"]) - 1
        chat = _get(f"{run_at}/state/{last}")["chat"]
        said = [item["at"] for item in chat if item["kind"] == "planner"]
        return datetime.fromisoformat(said[-1]) if said else None

    def events(self, until: float) -> Iterator[str]:
        """Each event's name; the stream opened again where it falls silent, up to ``until``."""
        while time.monotonic() < until:
            try:
                with urllib.request.urlopen(f"{self._own()}/events", timeout=QUIET_S) as stream:
                    for line in stream:
                        if line.startswith(b"event: "):
                            yield line[7:].decode().strip()
                        if time.monotonic() >= until:
                            return
            except TimeoutError:
                continue
            except OSError as problem:
                raise WebError(f"the events: {problem}") from problem

    def _own(self) -> str:
        return f"{self._server.address}/api/sessions/{self.session}"


class WebTalk:
    """The conversation, filling the runner's recorder as the SDK's messages do.

    ``rows_of`` gives the session's dialogue rows, ``tokens_of`` the planner's
    output so far; ``transcript_of`` its transcript by the session's id.
    """

    def __init__(
        self,
        server: Reached,
        recorder: Any,
        transcript_of: Callable[[str], Path],
        rows_of: Callable[[Path], list[dict]],
        tokens_of: Callable[[Path], int],
        limit_s: float,
    ) -> None:
        self._server, self._recorder = server, recorder
        self._transcript_of, self._rows_of, self._tokens_of = transcript_of, rows_of, tokens_of
        self._limit_s = limit_s
        self._page = Page(server)
        self._question = 0
        self._taken = 0  # the dialogue's rows already in the recorder
        self._run: str | None = None
        self.streamed = 0
        self.restarts = 0
        self.refused: list[str] = []
        self.prompts: list[dict] = []
        self.problems: list[str] = []

    async def __aenter__(self) -> Self:
        await _in_thread(self._server.start)
        return self

    async def __aexit__(self, *problem: object) -> None:
        import anyio

        with anyio.CancelScope(shield=True):  # an interrupted runner leaves no server behind
            await _in_thread(self._server.stop)

    async def say(self, text: str, kind: str) -> bool:
        """Send a rider's message and wait for the turn's end; False where it was not taken."""
        return await _in_thread(self._say, text, kind)

    async def own_turn(self, seconds: float) -> bool:
        """Wait for a turn the planner starts itself; False where none came in time."""
        return await _in_thread(self._own_turn, seconds)

    def record(self) -> dict[str, Any]:
        return {
            "streamed": self.streamed,
            "restarts": self.restarts,
            "refused": self.refused,
            "prompts": self.prompts,
            "problems": self.problems,
        }

    def _say(self, text: str, kind: str) -> bool:
        if self._page.session and not self.restarts and self._run and not self._out():
            self._restart()
        self._recorder.start(text, kind)
        if not self._page.session:
            self._page.start(text)
            self._recorder.init = {"session_id": self._page.session}
        else:
            try:
                self._page.say(text, self._question)
            except Refused as reason:
                self._not_taken(str(reason))
                return False
        self._collect(self._settled(time.monotonic() + self._limit_s))
        return True

    def _not_taken(self, reason: str) -> None:
        self.refused.append(reason)
        self._recorder.messages.pop()
        self._recorder.dialogue.pop()
        asked = self._question
        self._recorder.resume()
        self._collect(self._settled(time.monotonic() + self._limit_s))
        if self._question == asked:
            raise WebError(f"a message was refused and nothing newer was written: {reason}")

    def _own_turn(self, seconds: float) -> bool:
        self._recorder.resume()
        until = time.monotonic() + seconds
        for _ in self._told(until):
            state = self._state()
            if state["working"]:
                continue
            if state["question"] == self._question and not state["background"]:
                time.sleep(LAG_S)  # a return starts its turn a moment after
                state = self._state()
                if state["working"]:
                    continue
                if state["question"] == self._question:
                    self._recorder.messages.pop()
                    self._recorder.open_tasks = set()
                    return True
            if state["question"] > self._question:
                self._collect(state)
                return True
        if self._state()["working"]:
            self._collect(self._settled(time.monotonic() + self._limit_s))
            return True
        self._recorder.messages.pop()
        return False

    def _settled(self, until: float) -> dict[str, Any]:
        """The state once no turn runs; a TimeoutError where one runs past ``until``."""
        for _ in self._told(until):
            state = self._state()
            if not state["working"] and state["cut"]:
                time.sleep(LAG_S)
                state = self._state()
            if not state["working"]:
                if state["problem"]:
                    raise WebError(state["problem"])
                return state
        raise TimeoutError(f"no end of the turn in {self._limit_s} s")

    def _told(self, until: float) -> Iterator[str]:
        for event in self._page.events(until):
            if event == "text":
                self.streamed += 1
            else:
                yield event

    def _state(self) -> dict[str, Any]:
        state = self._page.state()
        for prompt in state["prompts"]:
            self.prompts.append({k: prompt[k] for k in ("tool", "subject", "worker")})
            self._page.refuse(prompt["id"])
        return state

    def _out(self) -> bool:
        return bool(self._state()["background"])

    def _collect(self, state: dict[str, Any]) -> None:
        """What the planner wrote since the last time, into the recorder's current message."""
        transcript = self._transcript_of(self._page.session)
        rows = self._rows_of(transcript)
        new = [row["text"] for row in rows[self._taken :] if row["role"] == "planner"]
        self._taken = len(rows)
        self._question, self._run = state["question"], state["run"]
        recorder = self._recorder
        recorder.open_tasks = {task["description"] for task in state["background"]}
        recorder.output_tokens = self._tokens_of(transcript)
        reply = "\n\n".join(new)
        ended = round(time.monotonic() - recorder.sent, 2)
        recorder.messages[-1].update(reply=reply, ended_s=ended)
        if reply:
            stamp = next(row["ts"] for row in reversed(rows) if row["role"] == "planner")
            recorder.dialogue.append({"ts": stamp, "role": "planner", "text": reply})
        if self._run:
            self._check_shown(rows)

    def _check_shown(self, rows: list[dict]) -> None:
        said = [row["ts"] for row in rows if row.get("ends_turn")]
        try:
            shown = self._page.newest_shown(self._run)
        except WebError as problem:
            self.problems.append(str(problem))
            return
        if said and (shown is None or shown < datetime.fromisoformat(said[-1])):
            self.problems.append(f"the page shows {shown} as the newest message, not {said[-1]}")

    def _restart(self) -> None:
        self._server.stop()
        self._server.start()
        self.restarts += 1
        state = self._state()
        if (state["question"], state["run"]) != (self._question, self._run):
            self.problems.append(
                f"after the restart: question {state['question']}, run {state['run']}; "
                f"before it {self._question}, {self._run}"
            )


async def _in_thread(work: Callable, *given: Any) -> Any:
    import anyio

    return await anyio.to_thread.run_sync(work, *given, abandon_on_cancel=True)


def calls_of(records: list[dict]) -> dict[str, dict]:
    """The planner's calls by id, each with its result, as the runner's recorder keeps them."""
    calls: dict[str, dict] = {}
    for record in records:
        content = (record.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else ():
            if block.get("type") == "tool_use":
                calls[block["id"]] = {"tool": block["name"], "input": block["input"]}
            elif block.get("type") == "tool_result":
                call = calls.setdefault(block["tool_use_id"], {})
                call["is_error"] = bool(block.get("is_error"))
                call["result"] = str(block.get("content"))[:600]
    return calls
