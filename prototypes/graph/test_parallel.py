"""What a crash costs when paid calls run at once: an engine against a check of ours."""

import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from parallel import ENGINES


@pytest.mark.parametrize("guard", [False, True])
@pytest.mark.parametrize("engine", ENGINES)
def test_calls_paid_again_after_a_crash(engine, guard, tmp_path):
    argv = [sys.executable, "parallel.py", "--engine", engine, "--work", str(tmp_path)]
    argv += ["--guard"] if guard else []
    for crash, code in (("day:2", 9), ("", 0)):
        env = {**os.environ, "PROTOTYPE_CRASH": crash}
        done = subprocess.run(
            argv, cwd=Path(__file__).parent, env=env, capture_output=True, check=False
        )
        assert done.returncode == code, done.stderr
    paid = Counter((tmp_path / "ledger.txt").read_text("utf-8").split())
    # Day 2 had saved its result and not yet reported it: only our check knows.
    spared = {"1", "2"} if guard else ({"1"} if engine != "loop" else set())
    assert paid == {day: 1 if day in spared else 2 for day in ("1", "2", "3")}
