"""The procedure on DBOS as one long workflow: `do` is a step, `ask` an event and a message.

The wait holds a thread of the process for as long as the rider thinks: parking
the workflow instead (`recv(suspend=True)`) needs DBOS's paid Enterprise licence.
"""

from __future__ import annotations

import os
import time
from typing import Any

from dbos import DBOS, DBOSClient, DBOSConfig, SetWorkflowID
from nodes import Steps
from procedure import choose_nights

WORKFLOW = "run"
# DBOS takes the version from a hash of the code unless told one: a run paused
# under another version is not recovered.
VERSION = "PROTOTYPE_VERSION"
YEAR_S = 365 * 24 * 3600.0
ENDED = ("SUCCESS", "ERROR", "CANCELLED", "MAX_RECOVERY_ATTEMPTS_EXCEEDED")

# A step's arguments are stored, and a run's steps are not storable: held here.
_steps: Steps | None = None


@DBOS.step()
def _do(name: str, *args: Any) -> Any:
    return getattr(_steps, name)(*args)


@DBOS.workflow()
def nights() -> str:
    asked = 0

    def ask(question: dict[str, Any]) -> dict[str, Any]:
        nonlocal asked
        number, asked = asked, asked + 1
        DBOS.set_event("waiting", {"number": number, "question": question})
        return DBOS.recv(f"answer-{number}", timeout_seconds=YEAR_S)

    choose_nights(_do, ask)
    return "done"


def _answered() -> int:
    """How many answers the workflow has taken."""
    done = DBOS.list_workflow_steps(WORKFLOW)
    return sum(1 for step in done if step["function_name"] == "DBOS.recv")


def _next_pause(after: int = -1) -> dict[str, Any] | None:
    """The question the workflow waits on, past number ``after``, or None once it has ended.

    A workflow of another version is never recovered: its status stays PENDING and
    its last question stays readable, so only a limit tells.
    """
    limit_s = float(os.environ.get("PROTOTYPE_LIMIT_S", "30"))
    until = time.monotonic() + limit_s
    while time.monotonic() < until:
        status = DBOS.get_workflow_status(WORKFLOW)
        if status.status in ENDED:
            if status.status != "SUCCESS":
                raise RuntimeError(f"{status.status}: {status.error}")
            return None
        waiting = DBOS.get_event(WORKFLOW, "waiting", timeout_seconds=0)
        if waiting and waiting["number"] > after and waiting["number"] >= _answered():
            return waiting
        time.sleep(0.02)
    raise TimeoutError(f"the workflow is {status.status} and did not move for {limit_s:g} s")


def launch(steps: Steps) -> None:
    """DBOS over this run's database, once per process and run, as a server would hold it."""
    global _steps
    if _steps is not None and _steps.work == steps.work:
        _steps = steps
        return
    if _steps is not None:
        DBOS.destroy()
    _steps = steps
    config: DBOSConfig = {
        "name": "nights",
        "system_database_url": f"sqlite:///{steps.work / 'dbos.sqlite'}",
        "application_version": os.environ.get(VERSION, "1"),
        "log_level": "ERROR",
        "run_admin_server": False,
    }
    DBOS(config=config)
    # A workflow left unfinished by an earlier process starts again here.
    DBOS.launch()


def advance(steps: Steps, answer: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Run to the next pause, or the end (None). Without an answer: start, or go on after a crash."""
    launch(steps)
    if DBOS.get_workflow_status(WORKFLOW) is None:
        with SetWorkflowID(WORKFLOW):
            DBOS.start_workflow(nights)
    waiting = _next_pause()
    if answer is not None:
        if waiting is None:
            raise ValueError("no question is waiting for an answer")
        number = waiting["number"]
        DBOS.send(WORKFLOW, answer, topic=f"answer-{number}")
        waiting = _next_pause(after=number)
    return waiting["question"] if waiting else None


def pending(steps: Steps) -> dict[str, Any] | None:
    """The question waiting, read by a process that runs nothing."""
    client = DBOSClient(system_database_url=f"sqlite:///{steps.work / 'dbos.sqlite'}")
    try:
        if client.retrieve_workflow(WORKFLOW).get_status().status in ENDED:
            return None
        return client.get_event(WORKFLOW, "waiting", timeout_seconds=0)["question"]
    finally:
        client.destroy()
