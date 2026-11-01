"""Shared fixtures.

Tests run against the committed public-safe example tracks, so they stay
offline and repeatable.
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLE_DIR = REPO_ROOT / "example"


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
