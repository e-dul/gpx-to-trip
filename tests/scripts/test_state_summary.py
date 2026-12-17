"""The dependency table and the definition map, on a small package written into tmp_path."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "repo" / "state_summary.py"
_spec = importlib.util.spec_from_file_location("state_summary", _SCRIPT)
summary = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(summary)

WIDE = '''\
"""Imports two modules."""

import functools

from gpx_to_trip.base import VALUE
from gpx_to_trip.cli import app

LIMIT = 3


def low() -> int:
    return LIMIT


@functools.cache
def high(low_too: bool) -> int:
    def inner() -> int:
        return low() + VALUE

    return inner()


class Alone:
    hours: int = 0
'''


@pytest.fixture
def package(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    files = {
        "__init__.py": "from gpx_to_trip.base import VALUE\n",
        "base.py": "VALUE = 1\n",
        "wide.py": WIDE,
        "cli/__init__.py": "",
        "cli/app.py": "from gpx_to_trip.base import VALUE\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(summary, "PACKAGE", tmp_path)
    return tmp_path


def test_fan_in_and_fan_out_leave_init_modules_out(package: Path) -> None:
    rows = {name: (fan_in, fan_out) for name, _, fan_in, fan_out, _ in summary._module_rows()}

    assert rows == {"base": (2, 0), "cli.app": (1, 1), "wide": (0, 2)}


def test_the_table_is_sorted_by_fan_out(package: Path) -> None:
    lines = summary.modules_table().splitlines()

    assert [line.split()[0] for line in lines[1:-1]] == ["wide", "cli.app", "base"]


def test_a_definition_names_what_it_uses_of_its_own_module(package: Path) -> None:
    lines = [" ".join(line.split()) for line in summary.definition_map("wide").splitlines()[1:]]

    assert lines == [
        "8 1 LIMIT",
        "11 2 low <- LIMIT",
        "15 6 high <- low",
        "23 2 Alone",
    ]


def test_a_module_is_named_by_path_too(package: Path) -> None:
    assert summary.definition_map("cli/app.py") == summary.definition_map("cli.app")


def test_a_module_that_does_not_exist_is_refused(package: Path) -> None:
    with pytest.raises(SystemExit, match="no module nope"):
        summary.definition_map("nope")
