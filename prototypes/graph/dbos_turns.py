"""The plain loop on DBOS, one short workflow per rider turn.

The position stays the run's own (`Steps.next_step`), so nothing waits inside
DBOS and a pause outlives any change of code. DBOS makes one turn durable: a
turn cut off is finished at the next launch, its answer kept.
"""

from __future__ import annotations

from typing import Any

import dbos_runner
import loop_runner
from dbos import DBOS, SetWorkflowID
from nodes import Steps

pending = loop_runner.pending


@DBOS.workflow()
def turn(answer: dict[str, Any] | None) -> dict[str, Any] | None:
    return loop_runner.advance(None, answer, dbos_runner._do)


def advance(steps: Steps, answer: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Finish a turn cut off, then take this one: the next pause, or the end (None)."""
    dbos_runner.launch(steps)
    version = DBOS.application_version
    waiting = None
    turns = DBOS.list_workflows(name="turn")
    for cut_off in turns:
        # Recovery puts a pending turn back in a queue first.
        if cut_off.status in ("PENDING", "ENQUEUED") and cut_off.app_version == version:
            waiting = DBOS.retrieve_workflow(cut_off.workflow_id).get_result()
    with SetWorkflowID(f"turn-{len(turns)}"):
        # The id is a key: a page that names its turn cannot take it twice.
        waiting = DBOS.start_workflow(turn, answer).get_result()
    return waiting
