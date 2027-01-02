"""The reader over recorded runs: what reads, what does not, and a day ranked again."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from helpers.paths import FIXTURES

from gpx_to_trip_tools import recorded_runs, replay_scenario


@pytest.fixture(scope="module")
def replayed(tmp_path_factory):
    work = tmp_path_factory.mktemp("route-2")
    return replay_scenario.replay(FIXTURES / "scenarios" / "route-2", work).run


def _older(replayed: Path, folder: Path) -> Path:
    """A copy whose selections hold a field today's model does not know."""
    run = folder / "older"
    shutil.copytree(replayed, run)
    for path in run.glob("stages/selection-v*.json"):
        held = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps({**held, "retired": 1}), encoding="utf-8")
    return run


def test_what_does_not_read_is_counted_with_its_reason(replayed, tmp_path, capsys):
    older = _older(replayed, tmp_path)
    found = recorded_runs.counts([replayed, older])
    n = len(list(recorded_runs.recorded("selection", [replayed])))
    assert n and found["selection"] == {
        "read": n,
        "not_read": n,
        "reasons": {"retired: Extra inputs are not permitted": n},
    }
    assert found["plan"]["read"] and not found["plan"]["not_read"]
    assert recorded_runs.main([str(replayed), str(older)]) == 0
    said = capsys.readouterr().out
    assert said.startswith("2 runs") and f"{n} × retired: Extra inputs" in said


def test_a_document_whose_file_is_gone_is_counted(replayed, tmp_path):
    run = tmp_path / "run"
    shutil.copytree(replayed, run)
    next(run.glob("plans/plan-v1.json")).unlink()
    assert recorded_runs.counts([run])["plan"]["reasons"] == {"its file is gone": 1}


def test_a_ranking_of_todays_code_comes_back_as_it_was_recorded(replayed, tmp_path, capsys):
    (found,) = recorded_runs.newest_rankings([replayed])
    stamped = {"version", "run_id", "created_at"}
    again = recorded_runs.ranked_again(found)
    assert again.model_dump(exclude=stamped) == found.value.model_dump(exclude=stamped)
    (row,) = recorded_runs.rankings([replayed])
    assert row["recorded"]["sights"] and row["today"] == row["recorded"]

    (refused,) = recorded_runs.rankings([_older(replayed, tmp_path)])
    assert refused["recorded"] == row["recorded"] and refused["today"] is None
    assert refused["today_problem"] == "selection: retired: Extra inputs are not permitted"

    assert recorded_runs.main([str(replayed), "--rankings"]) == 0
    assert "1 ranked again by today's code, 1 of them as recorded" in capsys.readouterr().out


def test_a_folder_that_is_no_run_is_refused(tmp_path, capsys):
    assert recorded_runs.main([str(tmp_path)]) == 1
    assert "no run in" in capsys.readouterr().err
