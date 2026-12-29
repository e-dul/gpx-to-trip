"""The debug view: what the planner did after one rider message, from the session transcript.

The labels are `scripts/measure/turn_labels.py`'s and a turn's content is
`transcript_stats.py`'s; this only arranges them per message.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel
from recording import Recording, transcript_stats, turn_labels


class Turn(BaseModel):
    index: int
    label: str
    step: str
    output_tokens: int
    context_tokens: int
    model_s: float
    tool_s: float
    calls: list[str]


class MessageDebug(BaseModel):
    message: int
    rider: str
    flags: list[str]
    turns: list[Turn]
    labels: dict[str, int]
    output_tokens: int
    context_tokens: int
    model_s: float
    tool_s: float
    documents: list[str]


def analysis(recording: Recording) -> dict[str, Any]:
    if "debug" not in recording._read:
        recording._read["debug"] = turn_labels.analyse(recording.transcript, recording.run_id)
    return recording._read["debug"]


def message_debug(recording: Recording, message: int) -> MessageDebug:
    result = analysis(recording)
    rider = result["riders"][message]
    by_index = {t["index"]: t for t in result["turns"]}
    turns = [
        Turn(
            **{k: by_index[i][k] for k in Turn.model_fields if k != "calls"},
            calls=[c["summary"] for c in by_index[i]["calls"]],
        )
        for i in rider["turns"]
    ]
    said = [m.at for m in recording.messages if m.role == "rider"]
    after = said[message + 1] if message + 1 < len(said) else None
    labels: dict[str, int] = {}
    for turn in turns:
        labels[turn.label] = labels.get(turn.label, 0) + 1
    return MessageDebug(
        message=message,
        rider=rider["text"],
        flags=rider["flags"],
        turns=turns,
        labels=labels,
        output_tokens=sum(t.output_tokens for t in turns),
        context_tokens=sum(t.context_tokens for t in turns),
        model_s=sum(t.model_s for t in turns),
        tool_s=sum(t.tool_s for t in turns),
        documents=[
            d.path
            for d in recording.documents
            if said[message] <= d.at and (after is None or d.at < after)
        ],
    )


def turn_content(recording: Recording, turn: int) -> dict[str, Any] | None:
    """One turn whole: its text, and its calls with each result's first line."""
    found = transcript_stats.turn_view(recording.transcript, turn, recording.run_id)
    return next((t for t in found if t["turn"] == turn), None)
