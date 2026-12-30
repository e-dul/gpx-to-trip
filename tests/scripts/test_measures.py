"""The measures' scripts run the web UI's modules where the web UI is not installed."""

from __future__ import annotations

import subprocess
import sys

import pytest
from helpers.paths import REPO_ROOT


@pytest.mark.parametrize("name", ["transcript_stats", "turn_labels", "session_cost"])
def test_a_measure_runs_on_the_standard_library_alone(name):
    # -S: no site-packages, so neither the web UI nor anything it depends on.
    script = REPO_ROOT / "scripts" / "measure" / f"{name}.py"
    done = subprocess.run(
        [sys.executable, "-S", str(script), "--help"], check=False, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert "usage:" in done.stdout
