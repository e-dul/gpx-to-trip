"""The conversation at a moment: messages, the work folded between them, and the workers."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import Field

from gpx_to_trip_web.library.recording import SEARCH, Command, Document, Message, Recording
from gpx_to_trip_web.shown import Shown

CLOSED = "close-run"
# What a command means to the rider; a command not named here is not shown.
STEPS = {
    "new-run": "Loaded your track",
    SEARCH: "Searched for places along the route",
    "inspect-route": "Read the route",
    "save-request": "Saved your request",
    "resolve-stops": "Placed your stops on the route",
    "propose-stages": "Worked out the days",
    "select-variant": "Updated the days and nights",
    "rank-candidates": "Ranked places to stop",
    "prefetch-references": "Read about the places",
    "fit-stops": "Fitted stops into the day",
    "save-research-plan": "Prepared research",
    "merge-research": "Added research results",
    "save-plan": "Saved the plan",
    "validate-plan": "Checked the plan",
    "export-days": "Wrote the GPX files",
    "save-report": "Wrote the report",
    CLOSED: "Closed the run",
}
# The commands long enough to be waited for, while they run.
RUNNING = {
    SEARCH: "Searching for places along the route",
    "prefetch-references": "Reading about the places",
}
TOPICS = {"research-sights": "Sights", "research-services": "Food and shops"}


class Moment(Shown):
    """A point the playback stops at."""

    index: int
    at: datetime
    offset_s: float
    kind: Literal["rider", "planner", "work"]
    label: str


class ChatItem(Shown):
    """A message, or the work between two messages folded into one line."""

    kind: Literal["rider", "planner", "work"]
    at: datetime
    text: str = ""
    steps: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    seconds: float = 0.0
    running: bool = False
    message: int | None = None  # the rider message this belongs to, for the debug view


class Worker(Shown):
    """``started``: when it was called. ``finished``: when its result came, or it was lost."""

    topic: str
    day: int | None
    started: datetime
    finished: datetime | None
    seconds: float


def running(call: str) -> str | None:
    """What a shell call does, while it runs, in the rider's words; None where it is not named."""
    named = next((words for name, words in RUNNING.items() if name in call), None)
    days = list(dict.fromkeys(re.findall(r"--day[ =](\d+)", call)))
    return f"{named}, day {', '.join(days)}" if named and days else named


def moments(recording: Recording) -> list[Moment]:
    """Every message, and every command that means something to the rider, in time order.

    The steps of one call have one time, and are one moment, named by the last.
    """
    found: list[tuple[datetime, str, str]] = [
        (m.at, m.role, _head(m.text)) for m in recording.messages if m.ends_turn
    ]
    last = None
    for command in recording.commands:
        step = STEPS.get(command.name)
        if step is not None and step != last:
            if found and found[-1][:2] == (command.at, "work"):
                found.pop()
            found.append((command.at, "work", step))
        last = step or last
    found += [
        (d.at, "work", f"{_topic(d)}: research done")
        for d in recording.documents
        if d.kind == "worker-result" and _brief(recording, d) is not None
    ]
    found.sort(key=lambda row: row[0])
    start = found[0][0] if found else recording.created_at
    return [
        Moment(index=i, at=at, offset_s=(at - start).total_seconds(), kind=kind, label=label)
        for i, (at, kind, label) in enumerate(found)
    ]


def chat(recording: Recording, at: datetime) -> list[ChatItem]:
    """The conversation up to ``at``: what ends a turn is a message, the rest is folded.

    Work between two messages is one item, running where no message closed it.
    """
    items: list[ChatItem] = []
    said = [m for m in recording.messages if m.at <= at]
    done = [c for c in recording.commands if c.at <= at]
    rows: list[tuple[datetime, Message | Command]] = [(m.at, m) for m in said]
    rows += [(c.at, c) for c in done]
    rows.sort(key=lambda row: row[0])
    work: ChatItem | None = None
    rider = -1
    previous = rows[0][0] if rows else at
    for when, row in rows:
        if isinstance(row, Message) and row.ends_turn:
            if work is not None:
                work.seconds = (when - work.at).total_seconds()
                work = None
            rider += row.role == "rider"
            items.append(ChatItem(kind=row.role, at=when, text=row.text, message=max(rider, 0)))
            previous = when
            continue
        if work is None:
            work = ChatItem(kind="work", at=previous, message=max(rider, 0))
            items.append(work)
        if isinstance(row, Message):
            work.notes.append(row.text)
        else:
            step = STEPS.get(row.name)
            if step is not None and step not in work.steps[-1:]:
                work.steps.append(step)
    if work is not None:
        work.running = not any(c.name == CLOSED for c in done)
        work.seconds = (at - work.at).total_seconds()
    return [i for i in items if i.kind != "work" or i.steps or i.notes or i.running]


def workers(recording: Recording, at: datetime) -> list[Worker]:
    """The research workers: out from the call that names their brief to their result or loss.

    A brief alone starts nobody: the planner may write another in its place.
    A run without its transcript tells no call, so none is out in it.
    """
    briefs = [d for d in recording.documents if d.kind == "brief"]
    out = []
    for agent in recording.agents:
        brief = next((b for b in briefs if b.path in agent.call), None)
        if brief is None or agent.at > at:
            continue
        ends = [
            d.at
            for d in recording.documents
            if d.kind == "worker-result" and _job(d) == _job(brief)
        ]
        ends += [loss.at for loss in recording.losses if brief.path in loss.call]
        end = min((end for end in ends if agent.at <= end <= at), default=None)
        out.append(
            Worker(
                topic=TOPICS.get(brief.parameters["worker"], brief.parameters["worker"]),
                day=_day_of(recording, brief),
                started=agent.at,
                finished=end,
                seconds=((end or at) - agent.at).total_seconds(),
            )
        )
    return out


def _job(document: Document) -> tuple[str, int]:
    return document.parameters["worker"], document.parameters["research_plan"]


def _brief(recording: Recording, result: Document) -> Document | None:
    """The brief a result answers; none where the planner filed the result itself."""
    return next(
        (d for d in recording.documents if d.kind == "brief" and _job(d) == _job(result)), None
    )


def _day_of(recording: Recording, document: Document) -> int | None:
    number = document.parameters["research_plan"]
    plan = next(
        (d for d in recording.documents if d.kind == "research-plan" and d.number == number), None
    )
    return recording.read(plan.path).get("day") if plan is not None else None


def _topic(document: Document) -> str:
    return TOPICS.get(document.parameters["worker"], document.parameters["worker"])


def _head(text: str) -> str:
    line = text.strip().splitlines()[0]
    return line if len(line) <= 90 else line[:89] + "…"
