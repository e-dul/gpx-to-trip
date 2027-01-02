"""The scripts that are the command for a module of `gpx_to_trip_tools`, run from their paths."""

from __future__ import annotations

import subprocess
import sys

import pytest
from helpers.paths import REPO_ROOT

SCRIPTS = REPO_ROOT / "scripts"
COMMANDS = sorted(
    path
    for path in SCRIPTS.rglob("*.py")
    if "The command for `gpx_to_trip_tools." in path.read_text("utf-8")
)
# The two that take no `--help`, with what each is given.
ARGUMENTS = {"planner_session": ["tools"], "restart_summary": [str(REPO_ROOT / "no-such-run")]}


@pytest.mark.parametrize("script", COMMANDS, ids=[path.stem for path in COMMANDS])
def test_a_command_runs_the_module_of_its_name(script):
    assert f"from gpx_to_trip_tools.{script.stem} import main" in script.read_text("utf-8")
    done = subprocess.run(
        [sys.executable, str(script), *ARGUMENTS.get(script.stem, ["--help"])],
        check=False,
        capture_output=True,
        text=True,
    )
    if script.stem == "restart_summary":
        assert done.returncode == 1 and "no-such-run" in done.stderr
    else:
        assert done.returncode == 0, done.stderr
        assert done.stdout.startswith("usage: ") or script.stem == "planner_session"


def test_the_commands_are_found():
    assert {"export_dialogue", "planner_session", "transcript_stats"} <= {p.stem for p in COMMANDS}
