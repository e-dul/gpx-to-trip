"""The model node: a rider's free text, to the nights it chooses, or to `escalate`.

The model decides three things only: which listed areas the message chooses,
what else the message says, and whether it chooses at all. Everything it
returns is checked by code (`check`), and code writes the request amendment
and the pins' readings from it (`drafts`). An answer that fails a check is an
escalation, never a guess.

Who decides is behind `Decider`: a typed question in, an answer out, no prompt
in sight, so a classifier or a click could stand where a language model does.
The two that call a model are `deciders.py`.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from gpx_to_trip.models.stops import candidate_id

SYSTEM = """\
You read one message from a cyclist planning a multi-day ride and say which \
overnight areas it chooses. You are one step in a program: your answer is data, \
never a reply to the cyclist.

You are given the planner's last message, the overnight areas along the route \
in route order, and the cyclist's message.

Return:
- `nights`: the `area_id` of each night the cyclist has chosen, night 1 first. \
Accepting the planner's recommendation chooses the areas it recommends; naming \
an option by its letter or number chooses that option's areas. A night the \
planner's message says is already settled counts as chosen. Use only listed ids. \
Two areas can share a name: use the kilometre, and note that "near X" is not X.
- `leftover`: everything else the message says: every other wish, answer, \
time, stop, limit or question, each as an exact copy of the cyclist's words, \
one item per wish. Leave out only the words that choose the nights and the \
number of days. Nothing may be lost: when unsure, include it.
- `escalate`: null when every night is chosen. Otherwise one short sentence \
saying why not, with `nights` empty. Escalate when the cyclist asks a question \
about the nights instead of choosing, is undecided ("maybe", "not sure"), \
settles only some of the nights, or names a place that is not a listed area. \
Never choose for them.
"""


class Mapped(BaseModel):
    """What the model returns. Not a `StageSelection`: that names a variant, and none exists yet."""

    model_config = ConfigDict(extra="forbid")

    nights: list[str] = Field(description="The area_id of each chosen night, in order.")
    leftover: list[str] = Field(description="The rest of the message, in the cyclist's words.")
    escalate: str | None = Field(description="Why no choice was made; null when one was.")


def _label(area: dict[str, Any]) -> str:
    name = area["name"] or "unnamed"
    return name if area["named_by"] == "inside" else f"near {name}"


def prompt(question: NightsQuestion) -> str:
    """The question as text, for a decider that is a language model."""
    listed = "\n".join(
        f"{a['area_id']} | {_label(a)} | km {a['from_km']:g}-{a['to_km']:g}" for a in question.areas
    )
    days = " or ".join(str(n) for n in question.day_counts)
    return (
        f"<planner_message>\n{question.before}\n</planner_message>\n\n"
        f"<areas>\narea_id | name | route km\n{listed}\n</areas>\n\n"
        f"<days>{days} days: one night fewer than days</days>\n\n"
        f"<cyclist_message>\n{question.message}\n</cyclist_message>"
    )


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def check(
    mapped: Mapped, message: str, areas: list[dict[str, Any]], day_counts: list[int]
) -> str | None:
    """Why this answer cannot be used, or None. The model's own escalation is one reason."""
    if mapped.escalate:
        return mapped.escalate
    order = [a["area_id"] for a in areas]
    unknown = [n for n in mapped.nights if n not in order]
    if unknown:
        return f"not a listed area: {', '.join(unknown)}"
    if len(mapped.nights) + 1 not in day_counts:
        return f"{len(mapped.nights)} night(s) chosen for {day_counts} day(s)"
    places = [order.index(n) for n in mapped.nights]
    if places != sorted(set(places)):
        return "the nights are not in route order"
    # A pin resolves by name, to the first area named by a place inside it (D-103).
    for night in mapped.nights:
        area = areas[order.index(night)]
        first = next(
            (a for a in areas if a["named_by"] == "inside" and a["name"] == area["name"]), None
        )
        if first is None or first["area_id"] != night:
            return f"{_label(area)} (km {area['from_km']:g}) cannot be pinned by its name"
    invented = [item for item in mapped.leftover if _flat(item) not in _flat(message)]
    if invented:
        return f"leftover not in the rider's words: {invented}"
    return None


def drafts(
    mapped: Mapped,
    message: str,
    areas: list[dict[str, Any]],
    request: dict[str, Any],
    readings: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """The request amendment locking the nights, and the readings with the pins added."""
    names = {a["area_id"]: a["name"] for a in areas}
    said = _flat(message)
    pins = [
        (day, names[night], f"Day {day} ends in {names[night]}")
        for day, night in enumerate(mapped.nights, start=1)
    ]
    lines = [line for _, _, line in pins]
    amendment: dict[str, Any] = {
        "request": {"locked_decisions": [*(request.get("locked_decisions") or []), *lines]},
        "quotes": {"locked_decisions": {line: [said] for line in lines}},
    }
    days = len(mapped.nights) + 1
    if request.get("days") != days:
        amendment["request"]["days"] = days
        amendment["stated"] = {"days": said}
    pinned = [
        {"candidate_id": candidate_id("locked_decisions", line), "settlement": name, "day": day}
        for day, name, line in pins
    ]
    return amendment, {**readings, "readings": [*readings["readings"], *pinned]}


@dataclass(frozen=True)
class NightsQuestion:
    """What the nights are chosen from: the rider's message, and what it answers."""

    before: str
    message: str
    areas: list[dict[str, Any]]
    day_counts: list[int]


@dataclass(frozen=True)
class Decision:
    """What a decider answered, who it was, and why the answer cannot be used, if it cannot."""

    mapped: Mapped | None
    by: str
    refused: str | None = None
    # A calibrated probability where the decider has one; a language model has none.
    confidence: float | None = None
    wall_s: float = 0.0
    cost_usd: float | None = None
    usage: Any = None


Decider = Callable[[NightsQuestion], Decision]


def decide(decider: Decider, question: NightsQuestion) -> Decision:
    """The decider's answer, checked the same way whoever gave it."""
    decision = decider(question)
    if decision.mapped is None:
        return replace(decision, refused=decision.refused or "no answer")
    refused = check(decision.mapped, question.message, question.areas, question.day_counts)
    return replace(decision, refused=refused)
