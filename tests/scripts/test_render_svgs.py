"""The SVG render script: which of a run's SVGs it picks, and what it refuses."""

from __future__ import annotations

import importlib.util
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "testing" / "render_svgs.py"
_spec = importlib.util.spec_from_file_location("render_svgs", _SCRIPT)
render = importlib.util.module_from_spec(_spec)
sys.modules["render_svgs"] = render
_spec.loader.exec_module(render)

NAMES = [
    "map-v1.svg",
    "map-v2.svg",
    "map-v10.svg",
    "map-day-1-v2.svg",
    "map-day-1-v3.svg",
    "profile-day-1-v3.svg",
    "logo.svg",
]


def test_each_familys_newest_version_by_number_not_by_text():
    assert render.chosen(NAMES) == ["map-day-1-v3.svg", "map-v10.svg", "profile-day-1-v3.svg"]


def test_every_version_on_request_and_a_name_without_one_left_out():
    assert render.chosen(NAMES, every=True) == sorted(set(NAMES) - {"logo.svg"})


def test_a_run_with_no_svg_is_refused_and_nothing_written(tmp_path, capsys):
    out = tmp_path / "out"

    assert render.main([str(tmp_path), "--out", str(out)]) == render.EXIT_FAILED
    assert "no map or profile SVG" in capsys.readouterr().err
    assert not out.exists()
