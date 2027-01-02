"""One connection to a planner's session: what it is doing now, and what it is told.

It knows only what no file holds yet: the text being written, a permission
prompt waiting, the background work out, and whether a turn is running. What
was said is read from the transcript (D-113). The connection is held by one
task, since the SDK's client must be left by the task that entered it.
"""

from __future__ import annotations

import asyncio
import json
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Literal, Protocol, Self

from claude_agent_sdk import (
    TERMINAL_TASK_STATUSES,
    AssistantMessage,
    CanUseTool,
    ClaudeAgentOptions,
    PermissionResultAllow,
    PermissionResultDeny,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TaskNotificationMessage,
    TaskStartedMessage,
    TaskUpdatedMessage,
    TextBlock,
    ToolPermissionContext,
    ToolUseBlock,
)

from gpx_to_trip_web.library.recording import SEARCH
from gpx_to_trip_web.shown import Shown
from gpx_to_trip_web.view.conversation import running

Event = Literal["changed", "text", "prompt", "ended"]
Tell = Callable[[Event], None]
Options = Callable[[CanUseTool, Callable[[str], None]], ClaudeAgentOptions]

STOPPED = ("aborted_streaming", "aborted_tools")
STDERR_LINES = 10


class Client(Protocol):
    """What is used of the SDK's client."""

    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *problem: object) -> Any: ...
    async def query(self, prompt: str) -> None: ...
    async def interrupt(self) -> None: ...
    def receive_messages(self) -> Any: ...


class Lost(Exception):
    """The planner's session did not start, or stopped by itself; the message says why."""


class Prompt(Shown):
    """A call the rules ask about. ``subject``: the path, command or address it is about."""

    id: str
    tool: str
    subject: str
    worker: bool


class Background(Shown):
    """Work that outlives the turn. ``worker``: a stop loses it; a command goes on.

    ``search``: it is the search for places, whose finds the run's state tells.
    """

    description: str
    started: datetime
    worker: bool
    search: bool


class Planner:
    """``finished`` says, at a turn's end, whether the run is closed and the session over."""

    def __init__(
        self,
        options: Options,
        client: Callable[[ClaudeAgentOptions], Client],
        tell: Tell,
        finished: Callable[[], bool],
    ) -> None:
        self.working = False
        self.text = ""
        self.problem: str | None = None
        self._make = lambda: client(options(self._ask, self._said_aside))
        self._tell = tell
        self._finished = finished
        self._waiting = False  # a rider's message the planner has not begun to answer
        self._prompts: dict[str, tuple[Prompt, asyncio.Future[bool]]] = {}
        self._background: dict[str, Background] = {}
        self._calls: dict[str, str] = {}  # the shell calls worth naming while they run
        self._stderr: deque[str] = deque(maxlen=STDERR_LINES)
        self._client: Client | None = None
        self._task: asyncio.Task[None] | None = None

    @property
    def connected(self) -> bool:
        return self._client is not None

    @property
    def prompts(self) -> list[Prompt]:
        return [prompt for prompt, _ in self._prompts.values()]

    @property
    def background(self) -> list[Background]:
        return list(self._background.values())

    async def start(self, text: str) -> None:
        """Connect and send the first message; `Lost` where the session did not start."""
        self._begin()
        sent: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        self._task = asyncio.create_task(self._hold(text, sent))
        await sent

    async def say(self, text: str) -> None:
        self._begin()
        try:
            await self._client.query(text)
        except Exception as problem:
            self.working = False
            raise Lost(self._why(problem)) from problem

    async def stop(self) -> None:
        """Cut the turn; its result, which follows, ends it. A worker asking goes with it."""
        await self._client.interrupt()
        for prompt in self.prompts:
            self.answer(prompt.id, False)

    def answer(self, prompt: str, allowed: bool) -> bool:
        """False where no such prompt waits."""
        waiting = self._prompts.get(prompt)
        if waiting is None or waiting[1].done():
            return False
        waiting[1].set_result(allowed)
        return True

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)

    def _begin(self) -> None:
        self.working = self._waiting = True
        self.problem = None

    async def _hold(self, text: str, sent: asyncio.Future[None]) -> None:
        try:
            async with self._make() as client:
                await client.query(text)
                self._client = client
                if not sent.done():
                    sent.set_result(None)
                async for message in client.receive_messages():
                    self._take(message)
                    if not self.working and self._finished():
                        return
            self.problem = self._why(None)
        except Exception as problem:  # noqa: BLE001 - whatever ended it, the page says so
            self.problem = self._why(problem)
        finally:
            self._client = None
            self.working = self._waiting = False
            self.text = ""
            self._background.clear()
            self._calls.clear()
            if not sent.done():
                sent.set_exception(Lost(self.problem or "the planner's session was closed"))
            self._tell("ended")

    def _take(self, message: Any) -> None:
        if getattr(message, "parent_tool_use_id", None):
            return  # a worker's own
        if isinstance(message, StreamEvent):
            self._write(message.event)
        elif isinstance(message, AssistantMessage):
            self._waiting = False
            for block in message.content:
                if isinstance(block, ToolUseBlock) and running(str(block.input.get("command"))):
                    self._calls[block.id] = block.input["command"]
            if any(isinstance(block, TextBlock) for block in message.content):
                self.text = ""  # the transcript holds it now
            self._tell("changed")
        elif isinstance(message, TaskStartedMessage):
            call = self._calls.pop(message.tool_use_id or "", "")
            self._background[message.task_id] = Background(
                description=running(call) or message.description,
                search=SEARCH in call,
                started=datetime.now(UTC),
                worker=message.task_type == "local_agent",
            )
            self._tell("changed")
        elif isinstance(message, TaskNotificationMessage) or (
            isinstance(message, TaskUpdatedMessage) and message.status in TERMINAL_TASK_STATUSES
        ):
            self._background.pop(message.task_id, None)
            self._tell("changed")
        elif isinstance(message, SystemMessage) and message.subtype == "init":
            # Every turn opens with one, those the planner starts itself included.
            self.working = True
            self._tell("changed")
        elif isinstance(message, ResultMessage):
            self._end(message)

    def _write(self, event: dict[str, Any]) -> None:
        if event.get("type") == "message_start":
            self.text = ""
        written = (event.get("delta") or {}).get("text")
        if event.get("type") == "content_block_delta" and written:
            self.text += written
            self._tell("text")

    def _end(self, result: ResultMessage) -> None:
        """A result ends the turn, but for the one a resumed session sends first.

        That one is a background task's notification from before, with nothing
        said, and the rider's message is still to be answered.
        """
        stopped = result.terminal_reason in STOPPED
        notified = (result.origin or {}).get("kind") == "task-notification"
        if self._waiting and notified and not stopped:
            return
        self.working = self._waiting = False
        self.text = ""
        if result.is_error and not stopped:
            said = result.result or "; ".join(result.errors or []) or result.subtype
            self.problem = f"the planner's turn failed: {said}"
        self._tell("ended")

    async def _ask(
        self, tool: str, given: dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow | PermissionResultDeny:
        """The page's answer to a permission prompt; the call waits for it."""
        answer: asyncio.Future[bool] = asyncio.get_running_loop().create_future()
        prompt = Prompt(
            id=context.tool_use_id or "",
            tool=tool,
            subject=_subject(given, context.blocked_path),
            worker=context.agent_id is not None,
        )
        self._prompts[prompt.id] = prompt, answer
        self._tell("prompt")
        try:
            allowed = await answer
        finally:  # the harness cancels it where the turn is stopped
            del self._prompts[prompt.id]
            self._tell("prompt")
        if allowed:
            return PermissionResultAllow()
        return PermissionResultDeny(message="The rider refused this.")

    def _said_aside(self, line: str) -> None:
        self._stderr.append(line)

    def _why(self, problem: Exception | None) -> str:
        said = [str(problem)] if problem is not None else []
        return "\n".join(["the planner's session stopped", *said, *self._stderr])


def _subject(given: dict[str, Any], blocked: str | None) -> str:
    for key in ("file_path", "path", "command", "url", "query"):
        if given.get(key):
            return str(given[key])
    return blocked or json.dumps(given, ensure_ascii=False)
