"""The deciders that call a language model, one per library. Neither is imported by `mapper`.

Both run on the installed Claude Code login, with no tools and no project
settings. Calling one needs the owner's go.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import time
from pathlib import Path
from typing import Any

from mapper import SYSTEM, Decider, Decision, Mapped, NightsQuestion, prompt
from nodes import repository_script

MODEL = "claude-haiku-5-5"


def agent_sdk(cwd: Path, model: str = MODEL) -> Decider:
    """The Claude Agent SDK, called as the smoke run's rider is."""

    def decide(question: NightsQuestion) -> Decision:
        ask = repository_script("rider_model").ask
        call = asyncio.run(ask(SYSTEM, prompt(question), cwd, model, Mapped.model_json_schema()))
        figures = {k: call[k] for k in ("wall_s", "cost_usd", "usage")}
        try:
            mapped = Mapped.model_validate(json.loads(call["text"]))
        except ValueError as error:
            return Decision(None, model, f"no valid answer: {str(error)[:200]}", **figures)
        return Decision(mapped, model, **figures)

    return decide


def pydantic_ai(cwd: Path, model: Any = MODEL) -> Decider:
    """Pydantic AI: `model` a Claude model's name, or any model object it has (Ollama, a test's)."""
    from pydantic_ai import Agent, NativeOutput
    from pydantic_ai.exceptions import UnexpectedModelBehavior
    from pydantic_ai.models.claude_agent import ClaudeAgentModel
    from pydantic_ai.providers.claude_agent import ClaudeAgentProvider

    if isinstance(model, str):
        cwd.mkdir(parents=True, exist_ok=True)
        provider = ClaudeAgentProvider(cli_path=shutil.which("claude"), cwd=cwd)
        model = ClaudeAgentModel(model, provider=provider)
    agent = Agent(model, instructions=SYSTEM, output_type=NativeOutput(Mapped))

    def decide(question: NightsQuestion) -> Decision:
        began = time.monotonic()
        try:
            result = agent.run_sync(prompt(question))
        except UnexpectedModelBehavior as error:
            waited = round(time.monotonic() - began, 1)
            why = f"no valid answer: {str(error)[:200]}"
            return Decision(None, model.model_name, why, wall_s=waited)
        usage = result.usage
        return Decision(
            result.output,
            model.model_name,
            wall_s=round(time.monotonic() - began, 1),
            usage={k: v for k, v in vars(usage).items() if v},
        )

    return decide


DECIDERS = {"agent-sdk": agent_sdk, "pydantic-ai": pydantic_ai}
