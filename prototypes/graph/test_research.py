"""Research workers cut off halfway: which calls are paid again, on each engine."""

import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from research import ENGINES, WORKERS

CALLS = sum(2 * searches + 1 for searches in WORKERS.values())


def run(engine: str, work: Path, crash: str = "") -> str:
    argv = [sys.executable, "research.py", "--engine", engine, "--work", str(work)]
    env = {**os.environ, "PROTOTYPE_CRASH": crash}
    done = subprocess.run(
        argv, cwd=Path(__file__).parent, env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == (9 if crash else 0), done.stderr
    return done.stdout


def paid(work: Path) -> Counter[str]:
    return Counter((work / "ledger.txt").read_text("utf-8").splitlines())


# Worker 3 early, in the middle, and writing its result.
@pytest.mark.parametrize("crash", ["3:2", "3:6", "3:9"])
@pytest.mark.parametrize("engine", ENGINES)
def test_a_worker_cut_off_goes_on(engine, crash, tmp_path):
    run(engine, tmp_path / "cut", crash)
    before = paid(tmp_path / "cut")
    result = run(engine, tmp_path / "cut")
    assert result == run(engine, tmp_path / "whole")
    assert sum(paid(tmp_path / "whole").values()) == CALLS
    after = paid(tmp_path / "cut")
    again = [call for call, times in after.items() if times > 1]
    unfinished = {call[0] for call in before} - {
        str(worker) for worker in WORKERS if before[f"{worker} model {WORKERS[worker] + 1}"]
    }
    if engine == "pydantic":
        # Everything a worker had done is done again.
        assert {call for call in before if call[0] in unfinished} <= set(again)
    else:
        # At most the one call each worker was in.
        assert max(Counter(call[0] for call in again).values()) == 1
