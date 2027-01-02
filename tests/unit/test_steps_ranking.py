"""The ranking's step called with values, no command line (D-78)."""

from __future__ import annotations

import pytest
from helpers.cli_helpers import _run_with_places, _selected, _staged_run

from gpx_to_trip.models.stages import OutlineDay, OutlineSplit
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.ranking import _likely_line, rank_days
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


def _line(count: int, *codes: str, hard: bool = True) -> OutlineSplit:
    day = OutlineDay(
        day=1, from_km=0.0, to_km=60.0, schedule={"violations": [{"code": c} for c in codes]}
    )
    return OutlineSplit(
        day_count=count,
        nights=[],
        night_sources=[],
        meets_hard_limits=hard,
        largest_delta_km=0.0,
        delta_sum_km=0.0,
        days=[day],
        other_areas=[],
    )


@pytest.mark.parametrize(
    ("lines", "likely"),
    [
        ([_line(2, "preferred_finish_exceeded"), _line(3)], 3),
        ([_line(2, "preferred_distance_exceeded"), _line(3), _line(4)], 3),
        ([_line(2, "stop_time_below_effort_floor"), _line(3)], 2),
        ([_line(2, hard=False), _line(3, "preferred_finish_exceeded")], 3),
        ([_line(2, hard=False), _line(3, hard=False)], 2),
    ],
    ids=["finish missed", "distance missed", "no preference", "hard limit first", "none meets"],
)
def test_the_likely_day_count_is_the_first_that_misses_nothing_asked_for(lines, likely):
    """Run 20270102T082147Z searched two-day day 1, which ended 73 min late; three were taken."""
    assert _likely_line(lines).day_count == likely
