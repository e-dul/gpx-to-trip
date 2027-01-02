"""A run as a recording: what was said, called and written, each with its time.

A run in progress is a recording up to now, loaded again when its files grow.
Never written. `view` turns a recording and a moment into what the web UI
shows; nothing here knows about the web UI or the server.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.runs import Run, open_run, performed
from gpx_to_trip.utils.geo import Point
from gpx_to_trip_web.library.conversation import (
    DIALOGUE,
    agents,
    losses,
    spoken,
    spoken_before_a_run,
)

SEARCH = "find-places-along-route"


@dataclass(frozen=True)
class Message:
    """Something written in the conversation. ``ends_turn``: the planner stopped there."""

    at: datetime
    role: str
    text: str
    ends_turn: bool = True


@dataclass(frozen=True)
class Document:
    at: datetime
    kind: str
    path: str
    number: int = 1
    parameters: dict[str, Any] = field(default_factory=dict)
    derived_from: tuple[str, ...] = ()


@dataclass(frozen=True)
class Command:
    at: datetime
    name: str


@dataclass(frozen=True)
class Query:
    """One kind of place asked about, along the route up to ``to_km``: ok, empty or failed."""

    at: datetime
    category: str
    to_km: float
    status: str


@dataclass(frozen=True)
class Loss:
    """A background task that ended with no result, by its call's input."""

    at: datetime
    call: str


@dataclass(frozen=True)
class Agent:
    """An agent the planner started, by its call's input; a brief names one before it starts."""

    at: datetime
    call: str


@dataclass(frozen=True)
class RunThen(Run):
    """A run as it stood at ``until``: a `Run` gives its documents up to now."""

    until: datetime

    def documents(self, kind: str | None = None, discriminator: str | None = None) -> list[dict]:
        rows = super().documents(kind, discriminator)
        return [row for row in rows if _at(row["written_at"]) <= self.until]


@dataclass
class Recording:
    run_id: str
    folder: Path
    created_at: datetime
    messages: list[Message]
    documents: list[Document]
    commands: list[Command]  # those that did not fail
    track: list[Point]
    failed: list[Command] = field(default_factory=list)
    queries: list[Query] = field(default_factory=list)
    losses: list[Loss] = field(default_factory=list)
    agents: list[Agent] = field(default_factory=list)
    version: str = ""
    transcript: Path | None = None
    closed: bool = True
    _kept: dict[str, Any] = field(default_factory=dict)

    def keep(self, key: str, make: Callable[[], Any]) -> Any:
        """What ``make`` returns, made once: a recording does not change."""
        if key not in self._kept:
            self._kept[key] = make()
        return self._kept[key]

    def then(self, until: datetime) -> Run:
        """The run as the core's readers saw it at ``until``."""
        return RunThen(**vars(open_run(self.folder)), until=until)

    def read(self, path: str) -> Any:
        """A document's JSON."""
        return self.keep(
            f"read:{path}",
            lambda: json.loads((self.folder / path).read_text(encoding="utf-8")),
        )


def load(folder: Path, transcript: Path | None) -> Recording:
    run = open_run(folder)
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    events = run.events()
    closed_at = next((e["ts"] for e in events if e["kind"] == "run_closed"), None)
    rows = (
        _lines(folder / DIALOGUE)
        if transcript is None
        else spoken(transcript, folder, None if closed_at is None else _at(closed_at))
    )
    called = performed(events)
    return Recording(
        run_id=run.run_id,
        folder=folder,
        created_at=_at(manifest["created_at"]),
        messages=_messages(rows),
        documents=[
            Document(
                _at(d["written_at"]),
                d["kind"],
                d["path"],
                d.get("number") or 1,
                d.get("parameters") or {},
                tuple(d.get("derived_from") or ()),
            )
            for d in run.documents()
        ],
        commands=[Command(_at(e["ts"]), e["command"]) for e in called if e["status"] != "error"],
        failed=[Command(_at(e["ts"]), e["command"]) for e in called if e["status"] == "error"],
        queries=[
            # One request may ask for several kinds at once (D-24).
            Query(_at(e["ts"]), category, e["to_km"], e["status"])
            for e in events
            if e["kind"] == "overpass_query"
            for category in e.get("categories") or [e["category"]]
        ],
        losses=[Loss(_at(ts), call) for ts, call in (losses(transcript) if transcript else ())],
        agents=[Agent(_at(ts), call) for ts, call in (agents(transcript) if transcript else ())],
        track=load_track(folder / manifest["inputs"]["track"]).points,
        version=manifest.get("tool_version") or "",
        transcript=transcript,
        closed=manifest.get("status") != "in_progress",
    )


def before_a_run(transcript: Path) -> Recording | None:
    """A conversation whose planner has made no run yet; None where nothing is said."""
    messages = _messages(spoken_before_a_run(transcript)) if transcript.is_file() else []
    if not messages:
        return None
    return Recording("", transcript.parent, messages[0].at, messages, [], [], [], closed=False)


def _messages(rows: list[dict[str, Any]]) -> list[Message]:
    return [
        Message(_at(r["ts"]), r["role"], r["text"], r.get("ends_turn", r["role"] == "rider"))
        for r in rows
    ]


def _lines(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _at(value: str) -> datetime:
    return datetime.fromisoformat(value)
