"""Set the package's version.

    uv run python scripts/repo/bump_version.py X.Y.Z | major | minor | patch

`pyproject.toml` holds the version and `gpx_to_trip.__version__` reads it
from the installed package's metadata, so one file holds it. The script
takes the version itself, or the part to raise by one (the parts after it
back to 0), writes it into `pyproject.toml`'s `[project]` table and runs
`uv sync`, so the editable install, and through it every run's
`tool_version`, reports it.

Exit codes: 0 set and synced; 1 not set or not synced, the reason on stderr.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PYPROJECT = REPO / "pyproject.toml"
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
PROJECT_VERSION = re.compile(r'^(version\s*=\s*)"([^"]*)"', re.MULTILINE)
PARTS = ("major", "minor", "patch")


def _project_table(text: str) -> tuple[int, int]:
    """Where ``[project]`` starts and ends in ``pyproject.toml``'s text; a ValueError without it."""
    start = text.find("[project]")
    if start < 0:
        raise ValueError("pyproject.toml has no [project] table")
    end = text.find("\n[", start + 1)
    return start, len(text) if end < 0 else end


def current_version(text: str) -> str:
    """``[project]``'s version in ``pyproject.toml``'s text; a ValueError without one."""
    start, end = _project_table(text)
    match = PROJECT_VERSION.search(text[start:end])
    if match is None:
        raise ValueError("pyproject.toml's [project] table has no version")
    return match.group(2)


def next_version(current: str, wanted: str) -> str:
    """``wanted`` where it is X.Y.Z, else ``current`` with that part raised; a ValueError."""
    if VERSION.match(wanted):
        return wanted
    if wanted not in PARTS or not VERSION.match(current):
        raise ValueError(f"not X.Y.Z or one of {', '.join(PARTS)}: {wanted} (current {current})")
    numbers = [int(n) for n in current.split(".")]
    at = PARTS.index(wanted)
    numbers = [*numbers[:at], numbers[at] + 1, *[0] * (len(PARTS) - at - 1)]
    return ".".join(str(n) for n in numbers)


def set_version(text: str, version: str) -> str:
    """``pyproject.toml``'s text with ``[project]``'s version replaced; a ValueError without one."""
    start, end = _project_table(text)
    table, count = PROJECT_VERSION.subn(rf'\g<1>"{version}"', text[start:end], count=1)
    if not count:
        raise ValueError("pyproject.toml's [project] table has no version")
    return text[:start] + table + text[end:]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("version", help="X.Y.Z, or major, minor or patch to raise by one.")
    args = parser.parse_args(argv)
    try:
        text = PYPROJECT.read_text(encoding="utf-8")
        version = next_version(current_version(text), args.version)
        PYPROJECT.write_text(set_version(text, version), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"bump_version: {exc}", file=sys.stderr)
        return 1
    if subprocess.run(["uv", "sync"], cwd=REPO, check=False).returncode != 0:
        print(f"bump_version: uv sync failed; {version} is set in pyproject.toml", file=sys.stderr)
        return 1
    print(f"Set {version} in pyproject.toml and synced.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
