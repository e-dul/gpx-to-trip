"""The move script, on a small package written into tmp_path."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "repo" / "move_definitions.py"
_spec = importlib.util.spec_from_file_location("move_definitions", _SCRIPT)
move = importlib.util.module_from_spec(_spec)
sys.modules["move_definitions"] = move
_spec.loader.exec_module(move)

CORE = '''\
"""A core module."""

from __future__ import annotations

from dataclasses import dataclass, field

from gpx_to_trip.utils.geo import Point

# Riding speed on the flat.
# A starting figure.
SPEED_KMH = 18.0

# Two figures of one rule.
RATE = 2.0
UNUSED_HERE = 3


@dataclass(frozen=True)
class Stop:
    """A record."""

    at: Point
    tags: list[str] = field(default_factory=list)


def hours(km: float) -> float:
    return km / SPEED_KMH
'''

READER = """\
from gpx_to_trip.core import SPEED_KMH, hours


def f():
    from gpx_to_trip.core import Stop

    return Stop, SPEED_KMH, hours
"""


def _package(root: Path) -> None:
    files = {
        "src/gpx_to_trip/__init__.py": "",
        "src/gpx_to_trip/core.py": CORE,
        "src/gpx_to_trip/utils/__init__.py": "",
        "src/gpx_to_trip/utils/geo.py": "class Point: ...\n",
        "src/gpx_to_trip/constants/__init__.py": "",
        "src/gpx_to_trip/types/__init__.py": "",
        "src/gpx_to_trip/reader.py": READER,
        "tests/test_core.py": (
            "from gpx_to_trip import core\n\n\ndef test(monkeypatch):\n"
            '    monkeypatch.setattr(core, "SPEED_KMH", 1.0)\n    assert core.UNUSED_HERE\n'
        ),
        "scripts/x.py": "",
    }
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")


def _run(root: Path, *args: str) -> int:
    return move.main([*args, "--root", str(root), "--no-ruff"])


def _read(root: Path, name: str) -> str:
    return (root / name).read_text(encoding="utf-8")


def test_a_constant_moves_with_its_comment_and_its_readers_follow(tmp_path, capsys):
    _package(tmp_path)
    assert _run(tmp_path, "core", "constants.core", "SPEED_KMH") == 0

    moved = _read(tmp_path, "src/gpx_to_trip/constants/core.py")
    assert "# Riding speed on the flat.\n# A starting figure.\nSPEED_KMH = 18.0\n" in moved
    assert moved.startswith('"""The core figures')

    core = _read(tmp_path, "src/gpx_to_trip/core.py")
    assert "SPEED_KMH = 18.0" not in core and "Riding speed" not in core
    assert "from gpx_to_trip.constants.core import SPEED_KMH" in core  # hours() reads it

    reader = _read(tmp_path, "src/gpx_to_trip/reader.py")
    assert "from gpx_to_trip.core import hours\n" in reader
    assert "from gpx_to_trip.constants.core import SPEED_KMH\n" in reader
    assert "    from gpx_to_trip.core import Stop\n" in reader  # not named, untouched

    out = capsys.readouterr().out
    assert 'tests/test_core.py:5: monkeypatch.setattr(core, "SPEED_KMH", 1.0)' in out


def test_a_record_takes_the_imports_it_reads(tmp_path):
    _package(tmp_path)
    assert _run(tmp_path, "core", "types/core.py", "Stop") == 0

    moved = _read(tmp_path, "src/gpx_to_trip/types/core.py")
    assert "from __future__ import annotations" in moved
    assert "from dataclasses import dataclass, field" not in moved  # one name per line
    assert "from dataclasses import dataclass\n" in moved
    assert "from dataclasses import field\n" in moved
    assert "from gpx_to_trip.utils.geo import Point\n" in moved
    assert "@dataclass(frozen=True)\nclass Stop:" in moved

    reader = _read(tmp_path, "src/gpx_to_trip/reader.py")
    assert "    from gpx_to_trip.types.core import Stop\n" in reader  # indentation kept


def test_a_field_named_as_a_staying_name_is_not_a_read_of_it(tmp_path):
    _package(tmp_path)
    core = tmp_path / "src/gpx_to_trip/core.py"
    record = "\n\n@dataclass(frozen=True)\nclass Leg:\n    hours: float = 0.0\n"
    core.write_text(core.read_text(encoding="utf-8") + record, encoding="utf-8")
    assert _run(tmp_path, "core", "types.core", "Leg") == 0
    assert "class Leg:\n    hours: float = 0.0\n" in _read(
        tmp_path, "src/gpx_to_trip/types/core.py"
    )
    assert "def hours(" in _read(tmp_path, "src/gpx_to_trip/core.py")


def test_a_definition_reading_a_staying_name_is_refused_and_nothing_written(tmp_path, capsys):
    _package(tmp_path)
    before = {p: p.read_text() for p in tmp_path.rglob("*.py")}
    assert _run(tmp_path, "core", "place_rules", "hours", "--docstring", "Rules.") == 1
    assert "SPEED_KMH" in capsys.readouterr().err
    assert {p: p.read_text() for p in tmp_path.rglob("*.py")} == before


def test_moved_together_the_same_definitions_pass(tmp_path):
    _package(tmp_path)
    args = ("core", "place_rules", "hours", "SPEED_KMH", "--docstring", "Rules.")
    assert _run(tmp_path, *args) == 0
    rules = _read(tmp_path, "src/gpx_to_trip/place_rules.py")
    assert rules.index("SPEED_KMH = 18.0") < rules.index("def hours")  # source order kept


def test_a_name_not_defined_or_a_new_module_without_a_docstring_is_refused(tmp_path):
    _package(tmp_path)
    assert _run(tmp_path, "core", "constants.core", "NOPE") == 1
    assert _run(tmp_path, "core", "place_rules", "UNUSED_HERE") == 1


def test_an_import_holding_a_comment_is_refused(tmp_path):
    _package(tmp_path)
    (tmp_path / "scripts/x.py").write_text(
        "from gpx_to_trip.core import (  # why\n    SPEED_KMH,\n)\n", encoding="utf-8"
    )
    assert _run(tmp_path, "core", "constants.core", "SPEED_KMH") == 1


def test_dry_run_writes_nothing(tmp_path, capsys):
    _package(tmp_path)
    before = {p: p.read_text() for p in tmp_path.rglob("*.py")}
    assert _run(tmp_path, "core", "constants.core", "SPEED_KMH", "--dry-run") == 0
    assert "Planned, nothing written" in capsys.readouterr().out
    assert {p: p.read_text() for p in tmp_path.rglob("*.py")} == before


def test_a_definition_inside_a_group_is_flagged_and_blocks_get_one_blank_line(tmp_path, capsys):
    _package(tmp_path)
    assert _run(tmp_path, "core", "constants.core", "SPEED_KMH", "UNUSED_HERE") == 0
    out = capsys.readouterr().out
    assert "UNUSED_HERE, from a group" in out and "SPEED_KMH, from a group" not in out
    moved = _read(tmp_path, "src/gpx_to_trip/constants/core.py")
    assert "SPEED_KMH = 18.0\n\nUNUSED_HERE = 3\n" in moved
    core = _read(tmp_path, "src/gpx_to_trip/core.py")
    assert "# Two figures of one rule.\nRATE = 2.0\n" in core


def test_an_existing_destination_is_refused_without_into(tmp_path, capsys):
    _package(tmp_path)
    before = {p: p.read_text() for p in tmp_path.rglob("*.py")}
    assert _run(tmp_path, "core", "utils.geo", "UNUSED_HERE") == 1
    assert "pass --into" in capsys.readouterr().err
    assert {p: p.read_text() for p in tmp_path.rglob("*.py")} == before

    assert _run(tmp_path, "core", "utils.geo", "UNUSED_HERE", "--into") == 0
    joined = _read(tmp_path, "src/gpx_to_trip/utils/geo.py")
    assert "class Point: ..." in joined and "UNUSED_HERE = 3" in joined


def test_into_a_destination_that_does_not_exist_is_refused(tmp_path, capsys):
    _package(tmp_path)
    assert _run(tmp_path, "core", "constants.core", "UNUSED_HERE", "--into") == 1
    assert "does not exist" in capsys.readouterr().err
    assert not (tmp_path / "src/gpx_to_trip/constants/core.py").exists()


def test_import_back_lets_the_destination_read_what_the_source_keeps(tmp_path):
    _package(tmp_path)
    args = ("core", "place_rules", "hours", "--docstring", "Rules.", "--import-back")
    assert _run(tmp_path, *args) == 0
    rules = _read(tmp_path, "src/gpx_to_trip/place_rules.py")
    assert "from gpx_to_trip.core import SPEED_KMH\n" in rules
    assert "place_rules" not in _read(tmp_path, "src/gpx_to_trip/core.py")


def test_import_back_is_refused_where_it_would_make_a_cycle(tmp_path, capsys):
    _package(tmp_path)
    core = tmp_path / "src/gpx_to_trip/core.py"
    reader = "\n\ndef day() -> float:\n    return hours(100.0)\n"
    core.write_text(core.read_text(encoding="utf-8") + reader, encoding="utf-8")
    before = {p: p.read_text() for p in tmp_path.rglob("*.py")}
    args = ("core", "place_rules", "hours", "--docstring", "Rules.", "--import-back")
    assert _run(tmp_path, *args) == 1
    assert "a cycle" in capsys.readouterr().err
    assert {p: p.read_text() for p in tmp_path.rglob("*.py")} == before


def _family(root: Path) -> None:
    files = {
        "src/gpx_to_trip/__init__.py": "",
        "src/gpx_to_trip/stops.py": "def place():\n    return 1\n",
        "src/gpx_to_trip/stop_match.py": "def best():\n    return 2\n",
        "src/gpx_to_trip/user.py": (
            "from gpx_to_trip import stop_match\n"
            "from gpx_to_trip.stops import place\n\n\n"
            "def go():\n    return place(), stop_match.best()\n"
        ),
        "src/gpx_to_trip/clash.py": (
            "from gpx_to_trip import stop_match\n\n\n"
            "def go(match):\n    return stop_match.best(), match\n"
        ),
        "tests/unit/test_stop_match.py": (
            'def test(monkeypatch):\n    monkeypatch.setattr("gpx_to_trip.stop_match.best", None)\n'
        ),
        "scripts/x.py": "",
        "docs/design.md": "Matching is `stop_match`'s, in stop_match.py.\nStops are placed.\n",
    }
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")


def test_modules_move_into_a_package_named_as_one_of_them(tmp_path, capsys):
    _family(tmp_path)
    assert _run(tmp_path, "--module", "stops=stops.placement", "stop_match=stops.match") == 0

    package = "src/gpx_to_trip/stops"
    assert _read(tmp_path, f"{package}/__init__.py") == ""
    assert "def place" in _read(tmp_path, f"{package}/placement.py")
    assert "def best" in _read(tmp_path, f"{package}/match.py")
    assert not (tmp_path / "src/gpx_to_trip/stops.py").exists()

    user = _read(tmp_path, "src/gpx_to_trip/user.py")
    assert "from gpx_to_trip.stops import match\n" in user
    assert "from gpx_to_trip.stops.placement import place\n" in user
    assert "return place(), match.best()" in user
    clash = _read(tmp_path, "src/gpx_to_trip/clash.py")
    assert "from gpx_to_trip.stops import match as stop_match\n" in clash
    assert "return stop_match.best(), match" in clash
    assert '"gpx_to_trip.stops.match.best"' in _read(tmp_path, "tests/unit/test_stops_match.py")

    out = capsys.readouterr().out
    assert "stops.match as stop_match" in out
    assert "docs/design.md:1:" in out and "docs/design.md:2:" not in out


def test_a_module_move_onto_a_module_that_exists_writes_nothing(tmp_path):
    _family(tmp_path)
    assert _run(tmp_path, "--module", "stop_match=user") == 1
    assert (tmp_path / "src/gpx_to_trip/stop_match.py").is_file()


def test_a_dry_run_of_a_module_move_writes_nothing(tmp_path):
    _family(tmp_path)
    before = _read(tmp_path, "src/gpx_to_trip/user.py")
    assert _run(tmp_path, "--module", "stop_match=stops_new.match", "--dry-run") == 0
    assert _read(tmp_path, "src/gpx_to_trip/user.py") == before
    assert not (tmp_path / "src/gpx_to_trip/stops_new").exists()
