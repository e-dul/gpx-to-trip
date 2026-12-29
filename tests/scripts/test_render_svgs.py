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

FOLDERS = ["report-v2", "report-v10", "report-v9", "report-prose-v3.json", "other"]


def test_the_newest_reports_drawings_by_number_not_by_text():
    assert render.chosen(FOLDERS) == ["report-v10"]


def test_every_reports_drawings_on_request_and_other_names_left_out():
    assert render.chosen(FOLDERS, every=True) == ["report-v2", "report-v9", "report-v10"]


def test_a_run_with_no_svg_is_refused_and_nothing_written(tmp_path, capsys):
    out = tmp_path / "out"

    assert render.main([str(tmp_path), "--out", str(out)]) == render.EXIT_FAILED
    assert "no map or profile SVG" in capsys.readouterr().err
    assert not out.exists()
