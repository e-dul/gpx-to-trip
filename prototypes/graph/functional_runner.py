"""The procedure on LangGraph's Functional API: `do` is a task, `ask` an interrupt."""

from __future__ import annotations

import os
from typing import Any

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.func import entrypoint, task
from langgraph.types import Command, interrupt
from nodes import Steps
from procedure import choose_nights

DATABASE = "functional.sqlite"
THREAD = {"configurable": {"thread_id": "run"}}


def build(steps: Steps, saver: SqliteSaver):
    def do(name: str, *args: Any) -> Any:
        return task(getattr(steps, name), name=name)(*args).result()

    @entrypoint(checkpointer=saver)
    def nights(_: dict[str, Any]) -> str:
        choose_nights(do, interrupt)
        return "done"

    return nights


def advance(steps: Steps, answer: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Run to the next pause, or the end (None). Without an answer: start, or go on after a crash."""
    with SqliteSaver.from_conn_string(str(steps.work / DATABASE)) as saver:
        nights = build(steps, saver)
        held = nights.get_state(THREAD)
        if answer is not None:
            if not held.interrupts:
                raise ValueError("no question is waiting for an answer")
            nights.invoke(Command(resume=answer), THREAD, durability="sync")
        elif not held.created_at:
            nights.invoke({}, THREAD, durability="sync")
        elif held.next:
            # Cut off or only waiting: the state shows the question in both cases,
            # so run it again. Unanswered, it stops at the same question.
            nights.invoke(None, THREAD, durability="sync")
        waiting = nights.get_state(THREAD).interrupts
        return waiting[0].value if waiting else None


def pending(steps: Steps) -> dict[str, Any] | None:
    """The question waiting, read by a process that runs nothing.

    Also shown while an answer already given is worked on, or was cut off: the
    interrupt stays in the state until the function pauses again or ends.
    """
    with SqliteSaver.from_conn_string(str(steps.work / DATABASE)) as saver:
        waiting = build(steps, saver).get_state(THREAD).interrupts
        return waiting[0].value if waiting else None
