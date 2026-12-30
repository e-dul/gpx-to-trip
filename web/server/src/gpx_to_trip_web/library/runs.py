"""The runs that can be played back, each with the transcript of the session that planned it.

A run is addressed by its folder's name. Runs closed without a dialogue are
not listed: there is no conversation to play.
"""

from __future__ import annotations

import json
import mmap
import os
import re
import threading
from collections import OrderedDict
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from gpx_to_trip_web.library.recording import Recording, load
from gpx_to_trip_web.shown import Shown

DIALOGUE = "dialogue.jsonl"
KEPT_OPEN = 4  # recordings held in memory: enough to compare a few
TITLE = re.compile(r"\d{8}T\d{6}Z-(.+)")


class NotFound(Exception):
    """No such run, or nothing to play it back from; the message says why."""


class RunEntry(Shown):
    """A line of the run list. ``problem``: why the run cannot be opened."""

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
        self._open: OrderedDict[str, Recording] = OrderedDict()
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
        """Every run with a dialogue, newest first."""
        folders = self._folders()
        problems = self._find_transcripts(folders.values())
        found = []
        for name, folder in folders.items():
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            title = TITLE.search(name)
            found.append(
                RunEntry(
                    name=name,
                    title=title[1] if title else name,
                    created_at=manifest["created_at"],
                    version=manifest.get("tool_version") or "",
                    problem=problems.get(name),
                )
            )
        return sorted(found, key=lambda entry: entry.created_at, reverse=True)

    def open(self, name: str) -> Recording:
        """A run's recording, kept while it is among the last few opened."""
        with self._lock:
            if name in self._open:
                self._open.move_to_end(name)
                return self._open[name]
            folder = self._folders().get(name)
            if folder is None:
                raise NotFound(f"no run {name} that was closed with its dialogue")
            problem = self._find_transcripts([folder]).get(name)
            if problem is not None:
                raise NotFound(f"{name}: {problem}")
            self._open[name] = load(folder, self._transcripts[name])
            while len(self._open) > KEPT_OPEN:
                self._open.popitem(last=False)
            return self._open[name]

    def _folders(self) -> dict[str, Path]:
        inside = self._runs.iterdir() if self._runs is not None and self._runs.is_dir() else ()
        folders = {folder.name: folder for folder in inside} | self._elsewhere
        return {
            name: folder
            for name, folder in folders.items()
            if (folder / "manifest.json").is_file() and (folder / DIALOGUE).is_file()
        }

    def _find_transcripts(self, folders: Iterable[Path]) -> dict[str, str]:
        """Find what is not found yet; the problem of each run left without a transcript.

        The session is the one holding the dialogue's first message, by its
        time. A run's name is not enough: a session that reviews a run names it.
        """
        problems: dict[str, str] = {}
        wanted: dict[str, str] = {}
        for folder in folders:
            if folder.name in self._transcripts:
                continue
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
            else:
                problems[name] = (
                    "several transcripts hold it" if paths else "its transcript is not here"
                )
        return problems


def projects_folder() -> Path:
    home = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(home) if home else Path.home() / ".claude") / "projects"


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
