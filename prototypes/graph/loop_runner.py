"""The control: the same steps in a plain loop, the position read from the run itself.

Nothing is stored beside the run. Which step is next follows from which newest
document was derived from which.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nodes import Steps

Do = Callable[..., Any]


def advance(
    steps: Steps, answer: dict[str, Any] | None = None, do: Do | None = None
) -> dict[str, Any] | None:
    """Run to the next pause, or the end (None). `do` runs a step; by default, a plain call."""
    if do is None:

        def do(name: str, *args: Any) -> Any:
            return getattr(steps, name)(*args)

    if answer is not None:
        if do("next_step") != "ask":
            raise ValueError("no question is waiting for an answer")
        if answer["kind"] == "message":
            answer = do("map_message", answer)
        if answer["kind"] == "escalate":
            return {**do("question"), "escalated": answer["why"]}
        do("record_answer", answer)
        if answer["kind"] == "split":
            do("propose", answer["draft"])
        else:
            do("save_request", answer["draft"])
    while (step := do("next_step")) not in ("ask", "done"):
        do(step)
    return do("question") if step == "ask" else None


def pending(steps: Steps) -> dict[str, Any] | None:
    """The question waiting, read by a process that runs nothing."""
    return steps.question() if steps.next_step() == "ask" else None
