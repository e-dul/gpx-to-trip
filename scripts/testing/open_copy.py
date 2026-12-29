"""A closed run copied and marked in progress, so a command can be run on the copy.

    uv run python scripts/testing/open_copy.py runs/RUN DIR

A run review asks a closed run what a `query-*` command answers, and every
command naming a closed run refuses it (`run_closed`, D-47). The copy is
`DIR/<run id>`, the run's files as they are but the manifest's status, set to
`in_progress`, and its `closed_at`, removed; the original is only read.
Experiments on a run belong on such a copy (testing § 6). The copy's path is
printed.

Exit codes: 0 copied; 1 not copied, the reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

EXIT_OK, EXIT_FAILED = 0, 1


def open_copy(run: Path, directory: Path) -> Path:
    """``run`` copied into ``directory`` under its own name, its manifest in progress."""
    manifest_path = run / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"not a run, no manifest.json: {run}")
    copy = directory / run.name
    if copy.exists():
        raise ValueError(f"already there: {copy}")
    shutil.copytree(run, copy)
    manifest = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
    manifest["status"] = "in_progress"
    manifest.pop("closed_at", None)
    (copy / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return copy


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, help="The run's folder.")
    parser.add_argument("directory", type=Path, help="Where the copy goes.")
    args = parser.parse_args(argv)
    try:
        copy = open_copy(args.run, args.directory)
    except (OSError, ValueError) as error:
        print(f"open_copy: {error}", file=sys.stderr)
        return EXIT_FAILED
    print(copy)
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
