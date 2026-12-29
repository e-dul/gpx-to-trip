"""Research workers at once, each an agent of several turns, cut off halfway: what is paid again.

    uv run python research.py --engine langgraph --work work/r
    PROTOTYPE_CRASH=3:4 uv run python research.py --engine langgraph --work work/r   # worker 3, turn 4

A stand-in for the days' research: the model is no model, it asks for one
search a turn and then writes its result. Every model call and every search
adds a line to `ledger.txt` when it starts, as a paid call would. Run the
command again after a crash to go on.

- `pydantic`: Pydantic AI's loop; a finished worker's result is saved.
- `pydantic-turns`: the same, and the worker's messages saved after each step.
- `langgraph`: LangChain's agent, its checkpoints in SQLite, saved at each step.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Searches each worker makes; its turns are one more. Recorded workers took 5-18.
WORKERS = {1: 3, 2: 6, 3: 8, 4: 10}
MODEL_S, SEARCH_S = 0.15, 0.05


class Paid:
    """The calls of one worker, written down as they start; the crash happens in one of them."""

    def __init__(self, work: Path, worker: int):
        self.ledger, self.worker = work / "ledger.txt", worker

    def _line(self, kind: str, turn: int) -> None:
        with self.ledger.open("a", encoding="utf-8") as ledger:
            ledger.write(f"{self.worker} {kind} {turn}\n")

    def model(self, turn: int) -> str | None:
        """What to search for next, or None when the worker has enough."""
        self._line("model", turn)
        time.sleep(MODEL_S)
        if os.environ.get("PROTOTYPE_CRASH") == f"{self.worker}:{turn}":
            os._exit(9)
        return None if turn > WORKERS[self.worker] else f"place {turn}"

    def search(self, query: str) -> str:
        self._line("search", int(query.split()[-1]))
        time.sleep(SEARCH_S)
        return f"{query}: open 10-18"


def _progress(worker: int, step: str) -> None:
    """What a page would show live."""
    print(f"worker {worker}: {step}", file=sys.stderr, flush=True)


def _save(path: Path, content: bytes) -> None:
    """Whole or not at all: a crash while writing leaves the last one."""
    part = path.with_suffix(".part")
    part.write_bytes(content)
    part.replace(path)


def pydantic(work: Path, keep_turns: bool = False) -> dict[int, str]:
    os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] = os.environ["PYDANTIC_AI_NO_BANNER"] = "1"
    from pydantic_ai import Agent
    from pydantic_ai.messages import (
        ModelMessagesTypeAdapter,
        ModelResponse,
        TextPart,
        ToolCallPart,
    )
    from pydantic_ai.models.function import FunctionModel

    async def one(worker: int) -> str:
        saved, turns = work / f"worker-{worker}.txt", work / f"worker-{worker}.json"
        if saved.is_file():
            return saved.read_text("utf-8")
        paid = Paid(work, worker)

        async def respond(messages, _) -> ModelResponse:
            turn = 1 + sum(isinstance(m, ModelResponse) for m in messages)
            query = await asyncio.to_thread(paid.model, turn)
            if query is None:
                return ModelResponse(parts=[TextPart(f"worker {worker}: {turn - 1} places")])
            return ModelResponse(parts=[ToolCallPart("search", {"query": query})])

        agent = Agent(FunctionModel(respond))
        agent.tool_plain(paid.search)
        history = None
        if keep_turns and turns.is_file():
            history = ModelMessagesTypeAdapter.validate_json(turns.read_bytes())
        prompt = None if history else f"Research day {worker}"
        async with agent.iter(prompt, message_history=history) as run:
            async for node in run:
                _progress(worker, type(node).__name__)
                if keep_turns:
                    # A search's result is in the next request, not yet in the messages.
                    waiting = [node.request] if Agent.is_model_request_node(node) else []
                    messages = [*run.all_messages(), *waiting]
                    _save(turns, ModelMessagesTypeAdapter.dump_json(messages))
        _save(saved, run.result.output.encode())
        return run.result.output

    async def everyone() -> dict[int, str]:
        return dict(zip(WORKERS, await asyncio.gather(*map(one, WORKERS)), strict=True))

    return asyncio.run(everyone())


def langgraph(work: Path) -> dict[int, str]:
    os.environ["LANGSMITH_TRACING"] = os.environ["LANGCHAIN_TRACING_V2"] = "false"
    from langchain.agents import create_agent
    from langchain_core.language_models import BaseChatModel
    from langchain_core.messages import AIMessage
    from langchain_core.outputs import ChatGeneration, ChatResult
    from langgraph.checkpoint.sqlite import SqliteSaver

    class StandIn(BaseChatModel):
        worker: int

        @property
        def _llm_type(self) -> str:
            return "stand-in"

        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
            turn = 1 + sum(isinstance(m, AIMessage) for m in messages)
            query = Paid(work, self.worker).model(turn)
            if query is None:
                message = AIMessage(f"worker {self.worker}: {turn - 1} places")
            else:
                call = {"name": "search", "args": {"query": query}, "id": str(turn)}
                message = AIMessage("", tool_calls=[call])
            return ChatResult(generations=[ChatGeneration(message=message)])

    def one(worker: int, saver: SqliteSaver) -> str:
        def search(query: str) -> str:
            """Search for a place."""
            return Paid(work, worker).search(query)

        agent = create_agent(StandIn(worker=worker), [search], checkpointer=saver)
        thread = {"configurable": {"thread_id": f"worker-{worker}"}}
        begun = agent.get_state(thread).created_at
        start = None if begun else {"messages": [("human", f"Research day {worker}")]}
        for update in agent.stream(start, thread, stream_mode="updates", durability="sync"):
            _progress(worker, ", ".join(update))
        return agent.get_state(thread).values["messages"][-1].content

    with (
        SqliteSaver.from_conn_string(str(work / "research.sqlite")) as saver,
        ThreadPoolExecutor() as pool,
    ):
        return dict(zip(WORKERS, pool.map(lambda w: one(w, saver), WORKERS), strict=True))


ENGINES: dict[str, Callable[[Path], dict[int, str]]] = {
    "pydantic": pydantic,
    "pydantic-turns": lambda work: pydantic(work, keep_turns=True),
    "langgraph": langgraph,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--engine", choices=ENGINES, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    print(ENGINES[args.engine](args.work.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
