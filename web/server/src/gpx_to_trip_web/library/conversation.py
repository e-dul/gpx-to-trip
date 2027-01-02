"""What was said in a run, read from the session's transcript.

The reading is the dialogue export's, `gpx_to_trip_tools.export_dialogue` (D-97).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from gpx_to_trip_tools import export_dialogue

DIALOGUE = export_dialogue.DIALOGUE
NOTIFIED = re.compile(r"<tool-use-id>(\w+)</tool-use-id>.*<status>(\w+)</status>", re.DOTALL)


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


def spoken_before_a_run(transcript: Path) -> list[dict[str, Any]]:
    """The whole session's rows: until the planner has made the run, no run bounds them."""
    return list(export_dialogue.rows_of([r for _, r in export_dialogue.main_chain(transcript)]))


@dataclass(frozen=True)
class Standing:
    """Where a session stands.

    ``turns``: the planner's messages that ended a turn, so the number of the
    newest one. ``ended``: the planner came to the end of its last turn; false
    where it was cut short, or is working.
    """

    turns: int = 0
    ended: bool = True


def standing(transcript: Path) -> Standing:
    """Read over the whole session, so a message's number is the same with a run and before it."""
    if not transcript.is_file():
        return Standing()
    records = [record for _, record in export_dialogue.main_chain(transcript)]
    turns = sum(row.get("ends_turn", False) for row in export_dialogue.rows_of(records))
    last = next((r for r in reversed(records) if r["type"] != "attachment"), None)
    ended = last is None or (last.get("message") or {}).get("stop_reason") == "end_turn"
    return Standing(turns, ended)


def losses(transcript: Path) -> list[tuple[str, str]]:
    """Each background task that ended with no result: when, and its call's input as JSON.

    The harness notes a task's end as it queues the planner's notification, a
    stop's and a restart's losses too; the call itself stands earlier.
    """
    lost: dict[str, str] = {}
    with transcript.open(encoding="utf-8") as lines:
        for line in lines:
            if '"queue-operation"' not in line or "<task-notification>" not in line:
                continue
            if not line.endswith("\n"):
                break  # the session is writing it
            record = json.loads(line)
            noted = NOTIFIED.search(str(record.get("content")))
            if noted and noted[2] != "completed":
                lost.setdefault(noted[1], record["timestamp"])
    if not lost:
        return []
    calls = {
        block["id"]: json.dumps(block["input"], ensure_ascii=False)
        for _, record in export_dialogue.main_chain(transcript)
        if record["type"] == "assistant"
        for block in record["message"]["content"]
        if block.get("type") == "tool_use" and block["id"] in lost
    }
    return [(lost[call], given) for call, given in calls.items()]


def agents(transcript: Path) -> list[tuple[str, str]]:
    """Each agent the planner started: when, and its call's input as JSON."""
    return [
        (record["timestamp"], json.dumps(block["input"], ensure_ascii=False))
        for _, record in export_dialogue.main_chain(transcript)
        if record["type"] == "assistant"
        for block in record["message"]["content"]
        if block.get("type") == "tool_use" and block["name"] == "Agent"
    ]


def tells_turns(run: Path) -> bool:
    """Whether the run's dialogue says where the planner stopped, so it can stand alone."""
    path = run / DIALOGUE
    if not path.is_file():
        return False
    with path.open(encoding="utf-8") as lines:
        return any("ends_turn" in json.loads(line) for line in lines if line.strip())
