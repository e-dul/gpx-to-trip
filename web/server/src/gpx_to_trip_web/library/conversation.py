"""What was said in a run, read from the session's transcript.

The reading is `scripts/runtime/export_dialogue.py`'s (D-97), loaded from the
repository by path: the web UI runs from a checkout, and the script is not a
package's.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parents[5] / "scripts" / "runtime"
sys.path.insert(0, str(SCRIPTS))
import export_dialogue

DIALOGUE = export_dialogue.DIALOGUE


def spoken(transcript: Path, run: Path, closed: datetime | None) -> list[dict[str, Any]]:
    """The conversation's rows; of a closed run, up to the rider's next message after the close.

    The planner's last words come after the close, so the run's own dialogue
    lacks them; what the rider writes after it is about something else.
    """
    rows = export_dialogue.dialogue(transcript, run)
    if closed is None:
        return rows
    for index, row in enumerate(rows):
        if row["role"] == "rider" and datetime.fromisoformat(row["ts"]) > closed:
            return rows[:index]
    return rows


def tells_turns(run: Path) -> bool:
    """Whether the run's dialogue says where the planner stopped, so it can stand alone."""
    path = run / DIALOGUE
    if not path.is_file():
        return False
    with path.open(encoding="utf-8") as lines:
        return any("ends_turn" in json.loads(line) for line in lines if line.strip())
