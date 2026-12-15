"""Shared fixtures.

Tests run against the committed public-safe example tracks, so they stay
offline and repeatable.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.cli import main

EXAMPLE_DIR = REPO_ROOT / "example"

# The scenario replays' and dry runs' command times, summarised at the end.
pytest_plugins = ["helpers.command_times"]


@pytest.fixture(scope="session")
def example_dir() -> Path:
    return EXAMPLE_DIR


@pytest.fixture(scope="session")
def single_day_gpx() -> Path:
    return EXAMPLE_DIR / "single-day.gpx"


@pytest.fixture(scope="session")
def multi_day_gpx() -> Path:
    return EXAMPLE_DIR / "multi-day.gpx"


@pytest.fixture(scope="session")
def example_request_path() -> Path:
    return EXAMPLE_DIR / "request.json"


@pytest.fixture(scope="session")
def full_request_path() -> Path:
    """The request example that populates every field, used as a template."""
    return EXAMPLE_DIR / "request.full.json"


@pytest.fixture
def scratch_run(capsys, tmp_path):
    """A run for a call that must record into one, where the run is not the subject.

    ``evaluate-day`` writes its schedule into a run, so a test of its
    arithmetic still needs somewhere to write. The run is created through the
    CLI like any other, and the response it prints is consumed here so a test
    reading ``capsys`` afterwards sees only its own call.
    """
    code = main(["new-run", "--slug", "test", "--runs-dir", str(tmp_path)])
    assert code == 0
    envelope = json.loads(capsys.readouterr().out)
    return envelope["data"]["path"]
