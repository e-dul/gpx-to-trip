"""The track files a trip can be started on: the rider's own and the examples (D-121)."""

from __future__ import annotations

import os
import re
from pathlib import Path
from uuid import uuid4

from gpx_to_trip.gpx_io import GpxError, load_track
from gpx_to_trip_web.shown import Shown

OWN = Path("private") / "tracks"  # git ignores it
EXAMPLES = Path("example")


class Track(Shown):
    """``path``: from the folder the planner works in, as the planner is told it."""

    path: str
    name: str
    example: bool


class Tracks:
    def __init__(self, root: Path) -> None:
        self._root = root

    def entries(self) -> list[Track]:
        """The rider's own, newest first, then the examples by name."""
        own = sorted(self._in(OWN), key=lambda path: path.stat().st_mtime, reverse=True)
        return [self._track(path) for path in [*own, *sorted(self._in(EXAMPLES))]]

    def keep(self, name: str, content: bytes) -> Track:
        """Keep a file as one of the rider's; `GpxError` where it holds no track.

        A file kept already is not kept twice, and another of the same name is
        not replaced.
        """
        folder = self._root / OWN
        folder.mkdir(parents=True, exist_ok=True)
        temporary = folder / f".{uuid4()}.tmp"
        try:
            temporary.write_bytes(content)
            try:
                load_track(temporary)
            except GpxError as problem:
                raise GpxError(str(problem).replace(str(temporary), name)) from problem
            stem = _plain(name)
            target, number = folder / f"{stem}.gpx", 1
            while target.exists() and target.read_bytes() != content:
                number += 1
                target = folder / f"{stem}-{number}.gpx"
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        return self._track(target)

    def _in(self, folder: Path) -> list[Path]:
        inside = self._root / folder
        if not inside.is_dir():
            return []
        return [p for p in inside.iterdir() if p.suffix.lower() == ".gpx" and p.is_file()]

    def _track(self, path: Path) -> Track:
        inside = path.relative_to(self._root)
        return Track(path=inside.as_posix(), name=path.stem, example=inside.parent == EXAMPLES)


def _plain(name: str) -> str:
    """A file's name with nothing that a path or a command line reads as its own."""
    stem = re.sub(r"\.gpx$", "", re.split(r"[/\\]", name)[-1], flags=re.IGNORECASE)
    return re.sub(r"[^\w-]+", "-", stem).strip("-") or "track"
