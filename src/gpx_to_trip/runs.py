"""Run directories.

Each planning run gets its own directory so that inputs, intermediate results,
and outputs stay inspectable after the conversation ends.

A run holds two chronological records besides its artifacts. ``events.jsonl``
is machine-written: every tool call, with its arguments, duration, and outcome,
so a later reader can see what the planning process actually did. ``notes.md``
is agent-written: why a candidate was rejected, what is still unresolved. The
two interleave by timestamp, and neither is the source of truth for anything
validated in code -- a fact that affects the plan belongs in a model.
"""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from . import __version__

DEFAULT_RUNS_DIR = "runs"

MANIFEST_NAME = "manifest.json"
EVENTS_NAME = "events.jsonl"
NOTES_NAME = "notes.md"

# A run is open until it is closed deliberately. With one trip planned at a
# time, this is what distinguishes work in progress from a previous attempt;
# the timestamp in the run id supplies the chronology.
RunStatus = Literal["in_progress", "complete", "abandoned"]

NOTES_HEADER = """# Planning notes

Append-only working notes for this run, newest last. They record why decisions
were made, what was rejected, and what is still unresolved.

These notes are not the source of truth. Anything that affects the plan must
also be recorded in the plan, the request, or a worker result, where the
deterministic checks can see it.
"""


@dataclass(frozen=True)
class Run:
    """A created run directory and its standard subdirectories."""

    run_id: str
    path: Path
    input_dir: Path
    exports_dir: Path
    workers_dir: Path

    @property
    def manifest_path(self) -> Path:
        return self.path / MANIFEST_NAME

    @property
    def events_path(self) -> Path:
        return self.path / EVENTS_NAME

    @property
    def notes_path(self) -> Path:
        return self.path / NOTES_NAME

    def write_json(self, relative_path: str, data: Any) -> Path:
        """Write ``data`` as JSON inside the run directory."""
        target = self.path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n",
            encoding="utf-8",
        )
        return target

    def write_text(self, relative_path: str, text: str) -> Path:
        """Write ``text`` inside the run directory."""
        target = self.path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def artifacts(self) -> list[str]:
        """Paths of every file in the run, relative to the run directory."""
        return sorted(
            str(path.relative_to(self.path)) for path in self.path.rglob("*") if path.is_file()
        )

    def update_manifest(self, **extra: Any) -> Path:
        """Rewrite the manifest with the current artifact listing."""
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest.update(extra)
        manifest["artifacts"] = self.artifacts()
        return self.write_json(MANIFEST_NAME, manifest)

    def append_event(self, kind: str, now: datetime | None = None, **fields: Any) -> dict[str, Any]:
        """Append one event to the run's log and return it as written.

        Every event has the same outer shape -- a sequence number, a timestamp,
        and a ``kind`` -- with the kind-specific fields alongside, so a reader
        parses one format whatever the event describes.

        The log is append-only and written line by line, so an interrupted run
        keeps everything recorded up to the point it stopped.
        """
        event = {
            "seq": self._next_seq(),
            "ts": (now or datetime.now(UTC)).isoformat(),
            "kind": kind,
            **fields,
        }
        with self.events_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
        return event

    def append_note(self, phase: str, text: str, now: datetime | None = None) -> dict[str, Any]:
        """Append a timestamped note to ``notes.md`` and log that it happened.

        The note itself goes in the markdown file, where it is readable; the
        event log gets the phase and the first line, so the machine-written
        timeline shows where the agent's reasoning belongs without duplicating
        the prose.
        """
        timestamp = (now or datetime.now(UTC)).isoformat()
        if not self.notes_path.exists():
            self.notes_path.write_text(NOTES_HEADER, encoding="utf-8")
        with self.notes_path.open("a", encoding="utf-8") as stream:
            stream.write(f"\n## {timestamp} — {phase}\n\n{text.strip()}\n")

        return self.append_event("note", now=now, phase=phase, summary=_first_line(text))

    def events(self) -> list[dict[str, Any]]:
        """Every recorded event, oldest first."""
        if not self.events_path.is_file():
            return []
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def _next_seq(self) -> int:
        """The sequence number for the next event.

        Counted from the file rather than held in memory, because each tool
        call is a separate process and there is no shared state between them.
        """
        if not self.events_path.is_file():
            return 1
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        return sum(1 for line in lines if line.strip()) + 1


def create_run(
    slug: str,
    runs_dir: str | Path = DEFAULT_RUNS_DIR,
    request_path: str | Path | None = None,
    track_path: str | Path | None = None,
    now: datetime | None = None,
    source_commit: str | None = None,
    source_dirty: bool | None = None,
) -> Run:
    """Create a timestamped run directory and copy the inputs into it.

    Inputs are copied rather than referenced so that a run stays reproducible
    even if the original files are later edited or moved.

    ``source_commit`` and ``source_dirty`` say which code produced the run.
    They are passed in rather than looked up here: resolving them means asking
    git, and this module stays filesystem-only. Unset means unknown, and the
    manifest records them as ``null`` -- a run from a deployed package has no
    commit to name, and ``tool_version`` is what identifies the code there.
    """
    timestamp = (now or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{timestamp}-{_slugify(slug)}"

    path = Path(runs_dir) / run_id
    if path.exists():
        raise FileExistsError(f"Run directory already exists: {path}")

    input_dir = path / "input"
    exports_dir = path / "exports"
    workers_dir = path / "workers"
    for directory in (input_dir, exports_dir, workers_dir):
        directory.mkdir(parents=True)

    run = Run(
        run_id=run_id,
        path=path,
        input_dir=input_dir,
        exports_dir=exports_dir,
        workers_dir=workers_dir,
    )

    inputs: dict[str, str] = {}
    for key, source in (("request", request_path), ("track", track_path)):
        if source is None:
            continue
        source = Path(source)
        if not source.is_file():
            raise FileNotFoundError(f"Input file not found: {source}")
        destination = input_dir / source.name
        shutil.copy2(source, destination)
        inputs[key] = str(destination.relative_to(path))

    run.write_json(
        MANIFEST_NAME,
        {
            "run_id": run_id,
            "created_at": (now or datetime.now(UTC)).isoformat(),
            "tool_version": __version__,
            "source_commit": source_commit,
            "source_dirty": source_dirty,
            "status": "in_progress",
            "inputs": inputs,
            "artifacts": [],
        },
    )
    run.update_manifest()
    return run


def open_run(path: str | Path) -> Run:
    """Open an existing run directory.

    Only a directory carrying a manifest counts as a run: pointing a tool at
    some other directory should fail here rather than quietly scatter event
    logs and notes across the filesystem.
    """
    path = Path(path)
    manifest_path = path / MANIFEST_NAME
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Not a run directory, no {MANIFEST_NAME} in: {path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return Run(
        run_id=manifest.get("run_id", path.name),
        path=path,
        input_dir=path / "input",
        exports_dir=path / "exports",
        workers_dir=path / "workers",
    )


def close_run(run: Run, status: RunStatus, now: datetime | None = None) -> dict[str, Any]:
    """Record that the run is finished, and how.

    Closing is deliberate rather than inferred: a run that stopped halfway and
    a run that completed both leave artifacts behind, and only the caller knows
    which happened.
    """
    closed_at = (now or datetime.now(UTC)).isoformat()
    # The event first, so the refreshed artifact listing includes the log line
    # that records the closing.
    run.append_event("run_closed", now=now, status=status)
    run.update_manifest(status=status, closed_at=closed_at)
    return json.loads(run.manifest_path.read_text(encoding="utf-8"))


def slug_for_track(track_path: str | Path) -> str:
    """A run slug derived from the track filename.

    The track is what a run is about, so its name is a better default than one
    the caller has to invent and keep consistent.
    """
    return _slugify(Path(track_path).stem)


def _slugify(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "run"


def _first_line(text: str) -> str:
    """The first line of ``text``, shortened for an event summary."""
    line = text.strip().splitlines()[0] if text.strip() else ""
    return line if len(line) <= 160 else line[:157] + "..."
