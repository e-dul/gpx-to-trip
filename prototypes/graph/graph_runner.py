"""The steps as a LangGraph graph: the position is a checkpoint in SQLite."""

from __future__ import annotations

import os
from typing import Any, TypedDict

# LangGraph brings LangSmith with it: its tracing would send the run out.
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from nodes import Steps

THREAD = {"configurable": {"thread_id": "run"}}


class State(TypedDict, total=False):
    """What no run document holds: the rider's last answer, mapped or as typed."""

    answer: dict[str, Any] | None


def build(steps: Steps) -> StateGraph:
    def propose(state: State) -> State:
        answer = state.get("answer") or {}
        steps.propose(answer["draft"] if answer.get("kind") == "split" else None)
        return {}

    def ask(state: State) -> State:
        # A resumed node runs again from its first line: nothing may come before interrupt().
        last = state.get("answer") or {}
        escalated = {"escalated": last["why"]} if last.get("kind") == "escalate" else {}
        answer = interrupt({**steps.question(), **escalated})
        steps.record_answer(answer)
        return {"answer": answer}

    def map_message(state: State) -> State:
        answer = steps.map_message(state["answer"])
        steps.record_answer(answer)
        return {"answer": answer}

    def save_request(state: State) -> State:
        steps.save_request(state["answer"]["draft"])
        return {}

    def resolve(state: State) -> State:
        steps.resolve()
        return {}

    def select(state: State) -> State:
        steps.select()
        return {}

    def kind(state: State) -> str:
        return (state.get("answer") or {}).get("kind", "none")

    def nights_chosen(state: State) -> bool:
        return kind(state) == "nights"

    graph = StateGraph(State)
    for node in (propose, ask, map_message, save_request, resolve, select):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "propose")
    graph.add_conditional_edges("propose", nights_chosen, {True: "select", False: "ask"})
    after = {"nights": "save_request", "split": "propose", "message": "map_message"}
    graph.add_conditional_edges("ask", kind, after)
    # Stands in for the large model: an escalation goes back to the rider, saying why.
    graph.add_conditional_edges("map_message", nights_chosen, {True: "save_request", False: "ask"})
    graph.add_edge("save_request", "resolve")
    graph.add_edge("resolve", "propose")
    graph.add_edge("select", END)
    return graph


def advance(steps: Steps, answer: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Run to the next pause, or the end (None). Without an answer: start, or go on after a crash."""
    with SqliteSaver.from_conn_string(str(steps.work / "checkpoints.sqlite")) as saver:
        app = build(steps).compile(checkpointer=saver)
        held = app.get_state(THREAD)
        if answer is not None:
            if not held.interrupts:
                raise ValueError("no question is waiting for an answer")
            app.invoke(Command(resume=answer), THREAD, durability="sync")
        elif not held.created_at:
            app.invoke({"answer": None}, THREAD, durability="sync")
        elif held.next:
            app.invoke(None, THREAD, durability="sync")
        waiting = app.get_state(THREAD).interrupts
        return waiting[0].value if waiting else None


def pending(steps: Steps) -> dict[str, Any] | None:
    """The question waiting, read by a process that runs nothing."""
    with SqliteSaver.from_conn_string(str(steps.work / "checkpoints.sqlite")) as saver:
        waiting = build(steps).compile(checkpointer=saver).get_state(THREAD).interrupts
        return waiting[0].value if waiting else None


def history(steps: Steps) -> list[dict[str, Any]]:
    """Every checkpoint, oldest first: what ran next, and the state it held."""
    with SqliteSaver.from_conn_string(str(steps.work / "checkpoints.sqlite")) as saver:
        app = build(steps).compile(checkpointer=saver)
        states = list(app.get_state_history(THREAD))
    return [{"next": list(s.next), "values": s.values} for s in reversed(states)]


def mermaid(steps: Steps) -> str:
    return build(steps).compile().get_graph().draw_mermaid()
