"""The open-copy script: a closed run's copy answers a query, the original unchanged."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from helpers.cli_helpers import MINIMAL_GPX, _found, _run, _searched_run
from helpers.paths import REPO_ROOT

from gpx_to_trip.runs import close_run, open_run

_SCRIPT = REPO_ROOT / "scripts" / "testing" / "open_copy.py"
_spec = importlib.util.spec_from_file_location("open_copy", _SCRIPT)
open_copy = importlib.util.module_from_spec(_spec)
sys.modules["open_copy"] = open_copy
_spec.loader.exec_module(open_copy)


def test_a_query_refused_on_the_closed_run_answers_on_its_copy(capsys, tmp_path):
    gpx = tmp_path / "track.gpx"
    gpx.write_text(MINIMAL_GPX, encoding="utf-8")
    run = Path(_searched_run(capsys, tmp_path / "a", gpx, [_found("Bar", 2.0)], {"food": 100.0}))
    close_run(open_run(run), "complete")
    manifest = (run / "manifest.json").read_bytes()
    code, refused = _run(capsys, "query-places", "--run", str(run))
    assert code != 0 and refused["issues"][0]["code"] == "run_closed"

    assert open_copy.main([str(run), str(tmp_path / "b")]) == open_copy.EXIT_OK
    copy = Path(capsys.readouterr().out.strip())
    assert copy == tmp_path / "b" / run.name

    code, answered = _run(capsys, "query-places", "--run", str(copy))
    assert code == 0, answered
    assert [p["name"] for p in answered["data"]["places"]] == ["Bar"]
    assert (run / "manifest.json").read_bytes() == manifest


def test_a_folder_without_a_manifest_is_refused(capsys, tmp_path):
    assert open_copy.main([str(tmp_path), str(tmp_path / "b")]) == open_copy.EXIT_FAILED
    assert "no manifest.json" in capsys.readouterr().err
