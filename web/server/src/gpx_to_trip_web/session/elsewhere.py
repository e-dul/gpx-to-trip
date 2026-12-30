"""Whether another process holds a session, by the harness's own list (D-120).

Claude Code writes `sessions/<pid>.json` beside its transcripts for each live
session and removes it at the end (seen on 2.1.357; undocumented). A file that
cannot be read, or whose process is gone, holds nothing: should the format
change, a session reads as free.
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def held_elsewhere(session: str, projects: Path) -> bool:
    """Whether a live process holds it. Ask only about a session this server does not hold."""
    for path in (projects.parent / "sessions").glob("*.json"):
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            if entry["sessionId"] == session and _runs(int(entry["pid"]), entry.get("procStart")):
                return True
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return False


def _runs(pid: int, started: str | None) -> bool:
    """Whether the process lives, and is the one that wrote the file: a pid is used again."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass  # another user's, so alive
    try:
        fields = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").rpartition(")")[2].split()
    except OSError:
        return True  # no /proc on this system: alive is all that is known
    return started is None or fields[19] == str(started)
