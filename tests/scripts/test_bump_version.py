"""The version script's parts: the version found, the next one worked out, and written."""

from __future__ import annotations

import importlib.util
import sys
import tomllib

import pytest
from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "repo" / "bump_version.py"
_spec = importlib.util.spec_from_file_location("bump_version", _SCRIPT)
bump = importlib.util.module_from_spec(_spec)
sys.modules["bump_version"] = bump
_spec.loader.exec_module(bump)

PYPROJECT = """[project]
name = "x"
version = "0.1.0"

[tool.other]
version = "9.9.9"
"""


def test_only_the_project_version_is_set():
    written = tomllib.loads(bump.set_version(PYPROJECT, "0.2.0"))
    assert written["project"]["version"] == "0.2.0"
    assert written["tool"]["other"]["version"] == "9.9.9"


def test_the_version_is_given_or_a_part_raised():
    assert bump.current_version(PYPROJECT) == "0.1.0"
    assert bump.next_version("0.34.2", "1.0.0") == "1.0.0"
    assert bump.next_version("0.34.2", "patch") == "0.34.3"
    assert bump.next_version("0.34.2", "minor") == "0.35.0"
    assert bump.next_version("0.34.2", "major") == "1.0.0"
    with pytest.raises(ValueError):
        bump.next_version("0.34.2", "0.35")


def test_a_project_without_a_version_is_refused():
    with pytest.raises(ValueError):
        bump.set_version('[project]\nname = "x"\n\n[tool.x]\nversion = "1.0.0"\n', "0.2.0")
