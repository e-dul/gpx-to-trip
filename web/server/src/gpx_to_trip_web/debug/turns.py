"""The debug view: what the planner did after one rider message, from the session transcript.

The labels are `turn_labels`', a turn's content is `transcript_stats`' and its
cost `session_cost`'s; this only arranges them per message.
"""

from __future__ import annotations

from typing import Any

from gpx_to_trip_web.debug import session_cost, transcript_stats, turn_labels
from gpx_to_trip_web.library.recording import Recording
from gpx_to_trip_web.shown import Shown


class Turn(Shown):
    index: int
    label: str
    step: str
    output_tokens: int
    context_tokens: int
    model_s: float
    tool_s: float
    calls: list[str]


class MessageDebug(Shown):
    """``cost_usd``: the planner's own turns at API prices, an estimate, its workers' not
    in it; None where a turn's model has no price.
    """

    message: int
    rider: str
    flags: list[str]
    turns: list[Turn]
    labels: dict[str, int]
    output_tokens: int
    context_tokens: int
    model_s: float
    tool_s: float
    cost_usd: float | None
    documents: list[str]


class Call(Shown):
    tool: str
    call: str
    result: str | None
    error: bool = False


class TurnContent(Shown):
    turn: int
    text: list[str]
    calls: list[Call]


def analysis(recording: Recording) -> dict[str, Any]:
    """The labelled turns of the run; reading the transcript takes a second or two."""
    return recording.keep(
        "debug", lambda: turn_labels.analyse(recording.transcript, recording.run_id)
    )


def message_debug(recording: Recording, message: int) -> MessageDebug | None:
    """The turns after a rider message; None where the run holds no such message."""
    result = analysis(recording)
    if not 0 <= message < len(result["riders"]):
        return None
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
    costs = recording.keep("costs", lambda: session_cost.turn_costs(recording.transcript))
    spent = [costs.get(by_index[i]["message_id"]) for i in rider["turns"]]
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
        cost_usd=None if None in spent else sum(spent),
        documents=[
            d.path
            for d in recording.documents
            if said[message] <= d.at and (after is None or d.at < after)
        ],
    )


def turn_content(recording: Recording, turn: int) -> TurnContent | None:
    """One turn whole: its text, and its calls with each result's first line."""
    found = transcript_stats.turn_view(recording.transcript, turn, recording.run_id)
    return next((TurnContent.model_validate(t) for t in found if t["turn"] == turn), None)
