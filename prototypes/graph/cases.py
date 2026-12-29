"""The recorded messages the model node is tried on, and what the planner made of each.

A message is named by its run and number; its words, and the planner's message
before it, are read from `runs/turn-cases/` (untracked: they are the owner's).
The areas are the scenario's own proposal's, the same track and places.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from mapper import Mapped, _flat

REPO = Path(__file__).resolve().parents[2]
TURN_CASES = REPO / "runs/turn-cases"


@dataclass(frozen=True)
class Case:
    id: str
    run: str
    message: int
    scenario: str
    # The areas chosen; empty: the message chooses none, and the node must escalate.
    nights: tuple[str, ...] = ()
    # Words that must survive in the leftover: losing one is the silent failure.
    kept: tuple[str, ...] = ()

    def recorded(self) -> dict[str, Any]:
        lines = (TURN_CASES / f"{self.run}.jsonl").read_text("utf-8").splitlines()
        [found] = [r for r in map(json.loads, lines) if r["message"] == self.message]
        return {"kind": "message", "before": found["planner_before"], "message": found["rider"]}


ALT, DUNAJEC = "multi-day-alt", "multi-day"
RUN_10, RUN_11 = "20261215T133834Z-multi-day", "20261221T143734Z-multi-day-alt"
RUN_11A, RUN_13 = "20261223T082700Z-multi-day-alt", "20261228T195705Z-multi-day"
CASES = [
    Case("recommended", RUN_11A, 2, ALT, ("area-km63", "area-km126")),
    Case("option-a", RUN_13, 3, DUNAJEC, ("area-km62", "area-km132"), ("extras",)),
    Case(
        "nights-and-wishes",
        RUN_10,
        5,
        DUNAJEC,
        ("area-km60", "area-km132"),
        ("1h stop", "30min meal", "18:00", "shortlist", "Falsztyn", "castle"),
    ),
    Case("question-back", RUN_10, 4, DUNAJEC),
    # Harder: one night was settled a message earlier, and the name is misspelt.
    Case("second-night", RUN_11, 3, ALT, ("area-km65", "area-km126"), ("castles",)),
    # One night settled, the other «maybe», near a hill that is no area.
    Case("half-settled", RUN_11, 2, ALT),
    Case("variant-question", RUN_10, 3, DUNAJEC),
]


def judge(case: Case, mapped: Mapped | None, refused: str | None) -> tuple[str, str]:
    """The outcome, worst first: `wrong` (confident and not the rider's), `lost`, `cautious`, `right`."""
    if refused:
        return ("cautious", refused) if case.nights else ("right", refused)
    if tuple(mapped.nights) != case.nights:
        return "wrong", f"{mapped.nights}, not {list(case.nights)}"
    held = _flat(" | ".join(mapped.leftover))
    lost = [word for word in case.kept if word not in held]
    return ("lost", f"not in the leftover: {lost}") if lost else ("right", "")
