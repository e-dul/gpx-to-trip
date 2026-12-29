"""Each rider turn in a process of its own, and a crash at every node, against the replay."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from nodes import CRASH, RECORDED, Steps
from spike import RUNNERS, compare

HERE = Path(__file__).parent
NODES = ("save_request", "resolve", "propose", "select")


def call(command: str, runner: str, scenario: str, work: Path, crash: str = "") -> int:
    argv = [sys.executable, "spike.py", *command.split(), "--runner", runner]
    argv += ["--scenario", scenario, "--work", str(work)]
    env = {**os.environ, CRASH: crash}
    done = subprocess.run(argv, cwd=HERE, env=env, capture_output=True, text=True, check=False)
    assert done.returncode in (0, 9), done.stderr
    return done.returncode


@pytest.mark.parametrize("scenario", RECORDED)
@pytest.mark.parametrize("runner", RUNNERS)
def test_a_process_per_turn_writes_the_replays_documents(runner, scenario, tmp_path):
    call("start", runner, scenario, tmp_path)
    for index in range(len(RECORDED[scenario].answers)):
        call(f"answer {index}", runner, scenario, tmp_path)
    assert compare(Steps(scenario, tmp_path)) == {}


@pytest.mark.parametrize("when", ["before", "after"])
@pytest.mark.parametrize("node", NODES)
@pytest.mark.parametrize("runner", RUNNERS)
def test_a_crash_leaves_the_same_documents(runner, node, when, tmp_path):
    scenario = "multi-day-alt"
    call("start", runner, scenario, tmp_path)
    assert call("answer 0", runner, scenario, tmp_path, crash=f"{when}:{node}") == 9
    call("resume", runner, scenario, tmp_path)
    waiting = Steps(scenario, tmp_path).next_step() == "ask"
    if waiting:
        # The answer was lost, and its question is still open. The loop never holds
        # an answer apart from the run; the Functional API writes it in the
        # background, and a crash may come first.
        assert (node, when) == ("save_request", "before")
        assert runner in ("loop", "functional")
        call("answer 0", runner, scenario, tmp_path)
    else:
        assert (runner, node, when) != ("loop", "save_request", "before")
    found = compare(Steps(scenario, tmp_path))
    # A command the crash cut off from its runner may be called twice.
    found.pop("events.jsonl", None)
    assert found == {}
