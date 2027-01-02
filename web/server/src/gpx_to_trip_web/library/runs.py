"""The runs that can be shown, each with the transcript of the session that planned it.

A run is addressed by its folder's name. Listed are the runs that name their
session, in progress or closed, and those closed with a dialogue: another holds
no conversation that could be found.
"""

from __future__ import annotations

import glob
import json
import mmap
import os
import re
import threading
from collections import OrderedDict
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from gpx_to_trip_web.library.conversation import DIALOGUE, tells_turns
from gpx_to_trip_web.library.recording import Recording, load
from gpx_to_trip_web.shown import Shown

KEPT_OPEN = 4  # recordings held in memory: enough to compare a few
GROWING = ("manifest.json", "events.jsonl", "documents.jsonl", DIALOGUE)
TITLE = re.compile(r"\d{8}T\d{6}Z-(.+)")


Stamp = tuple[tuple[int, int] | None, ...]


class NotFound(Exception):
    """No such run, or nothing to play it back from; the message says why."""


class RunEntry(Shown):
    """A line of the run list. ``problem``: why the run cannot be opened.

    ``session``: the planner's, where a launcher named it; a run in progress is
    followed and answered by it.
    """

    in_progress: bool
    session: str | None
    name: str
    title: str
    created_at: datetime
    version: str
    problem: str | None = None


class Library:
    """The runs in ``runs``, and those named from elsewhere."""

    def __init__(
        self, runs: Path | None, projects: Path | None, transcripts: dict[Path, Path] | None = None
    ) -> None:
        self._runs = runs
        self._projects = projects
        self._elsewhere: dict[str, Path] = {}
        self._transcripts: dict[str, Path] = {}
        self._open: OrderedDict[str, tuple[Stamp, Recording]] = OrderedDict()
        self._lock = threading.Lock()  # the routes run in threads
        for folder, transcript in (transcripts or {}).items():
            self._transcripts[self.add(folder)] = transcript

    def add(self, folder: Path) -> str:
        """The name a run's folder is addressed by, wherever the folder is."""
        folder = folder.resolve()
        if not (folder / "manifest.json").is_file():
            raise NotFound(f"no run in {folder}")
        self._elsewhere[folder.name] = folder
        return folder.name

    def entries(self) -> list[RunEntry]:
        """Every run whose conversation can be looked for, newest first."""
        folders = self._folders()
        problems = self._find_transcripts(folders.values())
        found = []
        for name, folder in folders.items():
            manifest = _manifest(folder)
            title = TITLE.search(name)
            found.append(
                RunEntry(
                    name=name,
                    title=title[1] if title else name,
                    created_at=manifest["created_at"],
                    version=manifest.get("tool_version") or "",
                    problem=problems.get(name),
                    in_progress=manifest.get("status") == "in_progress",
                    session=manifest.get("planner_session"),
                )
            )
        return sorted(found, key=lambda entry: entry.created_at, reverse=True)

    def open(self, name: str) -> Recording:
        """A run's recording, kept while its files stand and it is among the last few opened."""
        with self._lock:
            if name in self._open:
                held, recording = self._open[name]
                if held == stamp(recording.folder, recording.transcript):
                    self._open.move_to_end(name)
                    return recording
                del self._open[name]
            folder = self._folders().get(name)
            if folder is None:
                raise NotFound(f"no run {name} with a conversation to show")
            problem = self._find_transcripts([folder]).get(name)
            if problem is not None:
                raise NotFound(f"{name}: {problem}")
            transcript = self._transcripts.get(name)
            held = stamp(folder, transcript)  # before the reading: what grows since is read next
            try:
                recording = load(folder, transcript)
            except ValueError as problem:
                raise NotFound(f"{name}: {problem}") from problem
            self._open[name] = held, recording
            while len(self._open) > KEPT_OPEN:
                self._open.popitem(last=False)
            return recording

    def planned_by(self, session: str) -> Path | None:
        """The folder of the run that names this session, the newest where several do."""
        return max(
            (f for f in self._folders().values() if _manifest(f).get("planner_session") == session),
            key=lambda folder: _manifest(folder)["created_at"],
            default=None,
        )

    def _folders(self) -> dict[str, Path]:
        inside = self._runs.iterdir() if self._runs is not None and self._runs.is_dir() else ()
        folders = {folder.name: folder for folder in inside} | self._elsewhere
        return {
            name: folder
            for name, folder in folders.items()
            if (folder / "manifest.json").is_file()
            and ((folder / DIALOGUE).is_file() or _manifest(folder).get("planner_session"))
        }

    def _find_transcripts(self, folders: Iterable[Path]) -> dict[str, str]:
        """Find what is not found yet; the problem of each run that cannot be shown.

        The session is the one the run names, or the one holding the dialogue's
        first message, by its time. A run's name is not enough: a session that
        reviews a run names it. A run without its transcript is shown from its
        dialogue, where that says where the planner's turns ended.
        """
        problems: dict[str, str] = {}
        shown_alone: set[str] = set()
        wanted: dict[str, str] = {}
        for folder in folders:
            if folder.name in self._transcripts:
                continue
            named = _named(folder, self._projects)
            if named is not None:
                self._transcripts[folder.name] = named
                continue
            if not (folder / DIALOGUE).is_file():
                problems[folder.name] = "its transcript is not here"
                continue
            if tells_turns(folder):
                shown_alone.add(folder.name)
            with (folder / DIALOGUE).open(encoding="utf-8") as handle:
                line = handle.readline()
            if line.strip():
                wanted[folder.name] = json.loads(line)["ts"]
            else:
                problems[folder.name] = "its dialogue is empty"
        holding = _holding(wanted, self._projects)
        for name, paths in holding.items():
            if len(paths) == 1:
                self._transcripts[name] = paths[0]
            elif name not in shown_alone:
                problems[name] = (
                    "several transcripts hold it" if paths else "its transcript is not here"
                )
        return problems


def projects_folder() -> Path:
    home = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(home) if home else Path.home() / ".claude") / "projects"


def in_progress(folder: Path) -> bool:
    return _manifest(folder).get("status") == "in_progress"


def _manifest(folder: Path) -> dict[str, Any]:
    return json.loads((folder / "manifest.json").read_text(encoding="utf-8"))


def _named(folder: Path, projects: Path | None) -> Path | None:
    """The transcript of the session the run names.

    None where that transcript never names the run back: a session cleared
    since its launch goes on under another id.
    """
    manifest = _manifest(folder)
    session = manifest.get("planner_session")
    if not session or projects is None:
        return None
    found = next(projects.glob(f"*/{glob.escape(session)}.jsonl"), None)
    run_id = str(manifest.get("run_id") or folder.name).encode()
    return found if found is not None and run_id in found.read_bytes() else None


def stamp(folder: Path | None, transcript: Path | None) -> Stamp:
    """What tells a run that has grown: each file's size and time, None where there is none."""
    files = [folder / name for name in GROWING] if folder else []
    files += [transcript] if transcript else []
    stats = [path.stat() if path.is_file() else None for path in files]
    return tuple(None if s is None else (s.st_size, s.st_mtime_ns) for s in stats)


def _holding(wanted: dict[str, str], projects: Path | None) -> dict[str, list[Path]]:
    """The transcripts holding each time; a file last written before it cannot."""
    found: dict[str, list[Path]] = {name: [] for name in wanted}
    if not wanted or projects is None:
        return found
    sought = {
        name: (datetime.fromisoformat(ts).timestamp(), f'"timestamp":"{ts}"'.encode())
        for name, ts in wanted.items()
    }
    for path in projects.glob("*/*.jsonl"):
        stat = path.stat()
        names = [name for name, (at, _) in sought.items() if at <= stat.st_mtime]
        if not names or not stat.st_size:
            continue
        with (
            path.open("rb") as handle,
            mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as content,
        ):
            for name in names:
                if content.find(sought[name][1]) >= 0:
                    found[name].append(path)
    return found
