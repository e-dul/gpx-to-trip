"""A stand-in for the Agent SDK's client: a planner whose turns the test plays.

Its messages are the SDK's own types, in the order a live session sent them
(CLI 2.1.357, SDK 0.2.205), and it writes the transcript as the harness does:
the rider's message as it is taken, the planner's text before its result.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Self

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    PermissionResultAllow,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TaskNotificationMessage,
    TaskStartedMessage,
    TextBlock,
    ToolPermissionContext,
    ToolUseBlock,
)

NOTIFIED = {"kind": "task-notification"}


class StandIn:
    """``fails``: what connecting raises, where the session does not start."""

    def __init__(self, options: ClaudeAgentOptions, folder: Path, fails: Exception | None = None):
        self.options = options
        self.session = options.resume or options.session_id
        self.transcript = folder / f"{self.session}.jsonl"
        self.heard: list[str] = []
        self.left = False
        self.interrupts = 0
        self._fails = fails
        self._sent: asyncio.Queue[Any] = asyncio.Queue()

    async def __aenter__(self) -> Self:
        if self._fails is not None:
            self.options.stderr("bwrap: no permission")
            raise self._fails
        if self.options.resume:
            # What was out when the session was cut is told first, and nothing said to it.
            self._send(SystemMessage("init", {}))
            self.result(origin=NOTIFIED)
        return self

    async def __aexit__(self, *problem: object) -> None:
        self.left = True

    async def receive_messages(self) -> AsyncIterator[Any]:
        while True:
            message = await self._sent.get()
            if message is None:
                return
            if isinstance(message, Exception):
                raise message
            yield message

    async def query(self, prompt: str) -> None:
        self.heard.append(prompt)
        self._write("user", prompt)
        if not self.options.resume:  # there the test plays the gap before the turn: `opens`
            self.opens()

    async def interrupt(self) -> None:
        self.interrupts += 1
        self._write("user", "[Request interrupted by user]")
        self.result(terminal_reason="aborted_streaming", is_error=True)

    # --- what the test plays ---

    def opens(self) -> None:
        """The turn a message starts."""
        self._send(SystemMessage("init", {}))

    @property
    def read(self) -> bool:
        """Whether all that was sent has been taken."""
        return self._sent.empty()

    def wakes(self) -> None:
        """A turn the planner starts itself, a background task having returned."""
        self._write("user", "<task-notification>", origin=NOTIFIED)
        self._send(SystemMessage("init", {}))

    def streams(self, *parts: str) -> None:
        self._send(StreamEvent("u", self.session, {"type": "message_start"}))
        for part in parts:
            event = {"type": "content_block_delta", "delta": {"type": "text_delta", "text": part}}
            self._send(StreamEvent("u", self.session, event))

    def says(self, text: str, ends: bool = True, **result: Any) -> None:
        self._write("assistant", text, stop_reason="end_turn" if ends else "tool_use")
        self._send(AssistantMessage([TextBlock(text)], "a-model"))
        if ends:
            self.result(**result)

    def result(self, **fields: Any) -> None:
        given = {"subtype": "success", "is_error": False} | fields
        self._send(
            ResultMessage(
                duration_ms=1, duration_api_ms=1, num_turns=1, session_id=self.session, **given
            )
        )

    def sends_out(self, task: str, kind: str, command: str | None = None) -> None:
        """A task put in the background, its shell call before it where one is given."""
        if command is not None:
            block = ToolUseBlock(f"call-{task}", "Bash", {"command": command})
            self._send(AssistantMessage([block], "a-model"))
        self._send(
            TaskStartedMessage(
                "task_started", {}, task, f"{task}'s work", "u", self.session, f"call-{task}", kind
            )
        )

    def returns(self, task: str, status: str = "completed") -> None:
        self._send(
            TaskNotificationMessage(
                "task_notification", {}, task, status, "", "", "u", self.session
            )
        )

    def breaks(self, problem: Exception | None = None) -> None:
        """The harness stops: by itself, or with an error."""
        self._sent.put_nowait(problem)

    async def asks(self, call: str, path: str) -> bool:
        context = ToolPermissionContext(tool_use_id=call)
        answer = await self.options.can_use_tool("Write", {"file_path": path}, context)
        return isinstance(answer, PermissionResultAllow)

    def _send(self, message: Any) -> None:
        self._sent.put_nowait(message)

    def _write(self, role: str, text: str, origin: dict | None = None, **message: Any) -> None:
        self.transcript.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "type": role,
            "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "entrypoint": "sdk-py",
            "message": {"role": role, "content": [{"type": "text", "text": text}]} | message,
        }
        if origin is not None:
            record["origin"] = origin
        with self.transcript.open("a", encoding="utf-8") as lines:
            lines.write(json.dumps(record) + "\n")
