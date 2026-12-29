"""A closed run as a recording: what was said, called and written, each with its time.

Read once, never written. `state.py` turns a recording and a moment into what
the page shows; nothing here knows about the page or the server.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.utils.geo import Point

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "measure"))
import turn_labels

transcript_stats = turn_labels.ts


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
    transcript: Path | None = None
    _read: dict[str, Any] = field(default_factory=dict)

    def read(self, path: str) -> Any:
        """A document's JSON, kept: every one shown here has a version of its own."""
        if path not in self._read:
            self._read[path] = json.loads((self.folder / path).read_text(encoding="utf-8"))
        return self._read[path]


def load(folder: Path, transcript: Path) -> Recording:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    ends = turn_ends(transcript)
    rows = _lines(folder / "dialogue.jsonl")
    return Recording(
        run_id=manifest["run_id"],
        folder=folder,
        created_at=_at(manifest["created_at"]),
        messages=[
            Message(_at(r["ts"]), r["role"], r["text"], r["role"] == "rider" or r["ts"] in ends)
            for r in rows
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
            for d in manifest["documents"]
        ],
        commands=[
            Command(_at(e["ts"]), e["command"])
            for e in _lines(folder / "events.jsonl")
            if e["kind"] == "tool_call" and e["status"] != "error"
        ],
        track=load_track(folder / manifest["inputs"]["track"]).points,
        transcript=transcript,
    )


def turn_ends(transcript: Path) -> set[str]:
    """The times of the planner's texts that ended its turn, as the harness recorded them.

    The last text before the rider's reply is not enough: the planner also
    stops while workers run («Day 2 is settled and research is running»), and
    goes on without the rider.
    """
    return {
        entry["timestamp"]
        for entry in _lines(transcript)
        if entry.get("type") == "assistant"
        and (entry.get("message") or {}).get("stop_reason") == "end_turn"
    }


def _lines(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _at(value: str) -> datetime:
    return datetime.fromisoformat(value)
