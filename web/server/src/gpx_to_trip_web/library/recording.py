"""A run as a recording: what was said, called and written, each with its time.

Read once, never written. `view` turns a recording and a moment into what the
web UI shows; nothing here knows about the web UI or the server.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.runs import open_run
from gpx_to_trip.utils.geo import Point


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
    """A command that did not fail."""

    at: datetime
    name: str


@dataclass
class Recording:
    run_id: str
    folder: Path
    created_at: datetime
    messages: list[Message]
    documents: list[Document]
    commands: list[Command]
    track: list[Point]
    version: str = ""
    transcript: Path | None = None
    _kept: dict[str, Any] = field(default_factory=dict)

    def keep(self, key: str, make: Callable[[], Any]) -> Any:
        """What ``make`` returns, made once: a recording does not change."""
        if key not in self._kept:
            self._kept[key] = make()
        return self._kept[key]

    def read(self, path: str) -> Any:
        """A document's JSON."""
        return self.keep(
            f"read:{path}",
            lambda: json.loads((self.folder / path).read_text(encoding="utf-8")),
        )


def load(folder: Path, transcript: Path) -> Recording:
    run = open_run(folder)
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    ends, summaries = _marks(transcript)
    return Recording(
        run_id=run.run_id,
        folder=folder,
        created_at=_at(manifest["created_at"]),
        messages=[
            Message(_at(r["ts"]), r["role"], r["text"], r["role"] == "rider" or r["ts"] in ends)
            for r in _lines(folder / "dialogue.jsonl")
            if r["ts"] not in summaries
        ],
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
        commands=[
            Command(_at(e["ts"]), e["command"])
            for e in _lines(folder / "events.jsonl")
            if e["kind"] == "tool_call" and e["status"] != "error"
        ],
        track=load_track(folder / manifest["inputs"]["track"]).points,
        version=manifest.get("tool_version") or "",
        transcript=transcript,
    )


def _marks(transcript: Path) -> tuple[set[str], set[str]]:
    """The times the planner ended its turn, and those of the harness's own summaries.

    The last text before the rider's reply is not where a turn ends: the planner
    also stops while workers run («Day 2 is settled and research is running»),
    and goes on without the rider (D-116). A summary of a compacted context
    stands in some runs' dialogue as a rider's message.
    """
    ends, summaries = set(), set()
    for entry in _lines(transcript):
        if entry.get("isCompactSummary"):
            summaries.add(entry["timestamp"])
        elif (
            entry.get("type") == "assistant"
            and (entry.get("message") or {}).get("stop_reason") == "end_turn"
        ):
            ends.add(entry["timestamp"])
    return ends, summaries


def _lines(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _at(value: str) -> datetime:
    return datetime.fromisoformat(value)
