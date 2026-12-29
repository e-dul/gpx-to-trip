"""The deciders that call a language model, one per library. Neither is imported by `mapper`.

`agent_sdk` and `pydantic_ai` reach Claude through the installed Claude Code login, with no
tools and no project settings. LangChain has no such way of its own: its Claude
class is set up with an API key, so here it takes any other model it knows, or a
test's. Calling a live model needs the owner's go.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import time
from collections import Counter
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
    os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] = "1"  # it asks the network daily otherwise
    os.environ["PYDANTIC_AI_NO_BANNER"] = "1"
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


OLLAMA = "http://127.0.0.1:11434"


def _refuse_cloud(model: str) -> None:
    if model.endswith("cloud"):
        raise ValueError(f"{model} runs on Ollama's servers, not here")


def ollama(cwd: Path, model: str) -> Decider:
    """A model on this computer, through Pydantic AI: no Claude Code, no key, nothing sent out."""
    os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] = "1"
    from pydantic_ai.models.ollama import OllamaModel
    from pydantic_ai.models.openai import OpenAIChatModelSettings
    from pydantic_ai.providers.ollama import OllamaProvider

    _refuse_cloud(model)
    provider = OllamaProvider(base_url=f"{OLLAMA}/v1")
    # No thinking first: on a processor every token is waited for.
    settings = OpenAIChatModelSettings(
        temperature=0, max_tokens=600, timeout=600, openai_reasoning_effort="none"
    )
    return pydantic_ai(cwd, OllamaModel(model, provider=provider, settings=settings))


def langchain(cwd: Path, model: Any) -> Decider:
    """LangChain: `model` a "provider:name" it has a package for, or any chat model object."""
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    from langchain.chat_models import init_chat_model

    if isinstance(model, str):
        name, model = model, init_chat_model(model)
    else:
        name = getattr(model, "model", model._llm_type)
    structured = model.with_structured_output(Mapped, include_raw=True)

    def decide(question: NightsQuestion) -> Decision:
        began = time.monotonic()
        messages = [("system", SYSTEM), ("human", prompt(question))]
        usage: Counter[str] = Counter()
        why = ""
        # An answer out of shape comes back as an error, not as a second question:
        # asking again once, as Pydantic AI does by itself, is ours.
        for _ in range(2):
            again = [("human", f"That was no valid answer: {why}. Answer again.")] if why else []
            answer = structured.invoke([*messages, *again])
            spent = answer["raw"].usage_metadata or {}
            usage.update({k: v for k, v in spent.items() if isinstance(v, int)})
            if answer["parsed"] is not None:
                break
            why = str(answer["parsing_error"] or "nothing in the asked shape")[:200]
        figures = {"wall_s": round(time.monotonic() - began, 1), "usage": dict(usage)}
        if answer["parsed"] is None:
            return Decision(None, name, f"no valid answer: {why}", **figures)
        return Decision(answer["parsed"], name, **figures)

    return decide


def langchain_ollama(cwd: Path, model: str) -> Decider:
    """The same model on this computer, through LangChain, with the settings `ollama` has."""
    from langchain_ollama import ChatOllama

    _refuse_cloud(model)
    chat = ChatOllama(
        model=model,
        base_url=OLLAMA,
        temperature=0,
        num_predict=600,
        num_ctx=8192,
        reasoning=False,
        client_kwargs={"timeout": 600},
    )
    return langchain(cwd, chat)


DECIDERS = {
    "agent-sdk": agent_sdk,
    "pydantic-ai": pydantic_ai,
    "ollama": ollama,
    "langchain": langchain,
    "langchain-ollama": langchain_ollama,
}
