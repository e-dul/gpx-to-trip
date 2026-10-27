"""Run directories.

Each planning run gets its own directory so that inputs, intermediate results,
and outputs stay inspectable after the conversation ends.
"""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import __version__

DEFAULT_RUNS_DIR = "runs"

MANIFEST_NAME = "manifest.json"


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


def create_run(
    slug: str,
    runs_dir: str | Path = DEFAULT_RUNS_DIR,
    request_path: str | Path | None = None,
    track_path: str | Path | None = None,
    now: datetime | None = None,
) -> Run:
    """Create a timestamped run directory and copy the inputs into it.

    Inputs are copied rather than referenced so that a run stays reproducible
    even if the original files are later edited or moved.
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
            "inputs": inputs,
            "artifacts": [],
        },
    )
    run.update_manifest()
    return run


def _slugify(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "run"
