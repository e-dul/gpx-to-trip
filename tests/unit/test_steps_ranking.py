"""The ranking's step called with values, no command line (D-78)."""

from __future__ import annotations

import pytest
from helpers.cli_helpers import _run_with_places, _selected, _staged_run

from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.ranking import rank_days
from gpx_to_trip.types.result import EXIT_OK, Refusal


def test_a_day_is_ranked_and_written_as_its_own_series(capsys, tmp_path):
    path = _run_with_places(capsys, tmp_path)
    _selected(capsys, tmp_path, path)
    run = open_run(path)

    result = rank_days(run, [1])

    assert result.exit_code == EXIT_OK, result.to_dict()
    (day,) = result.data["days"]
    row = run.latest_document("ranking", "day-1")
    assert (day["day"], day["path"]) == (1, str(run.path / row["path"]))
    assert row["parameters"]["day"] == 1


def test_a_run_with_no_selection_is_refused(capsys, tmp_path, single_day_gpx):
    run = open_run(_staged_run(capsys, tmp_path, single_day_gpx, 120, {59: 3}))

    with pytest.raises(Refusal) as refused:
        rank_days(run, [1])

    assert refused.value.code == "ranking_without_selection"
