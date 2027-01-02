"""The pass as a step writes it; the two commands that do are tested whole in tests/cli."""

from __future__ import annotations

import pytest
from helpers.cli_helpers import _found, _searched_run

from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.places import looked_up_places, newest_pass
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.utils.geo import Point, TrackIndex


def test_a_pass_that_looked_nothing_up_hands_nothing_on(capsys, tmp_path, single_day_gpx):
    run = _searched_run(
        capsys, tmp_path, single_day_gpx, [_found("Zamek", 5.0, osm_id=1)], {"attraction": 2500.0}
    )
    assert looked_up_places(open_run(run), TrackIndex([Point(50.0, 19.0)])) == ([], [])


def test_a_run_with_no_pass_has_none_to_look_beside(capsys, tmp_path):
    from helpers.cli_helpers import _run

    _run(capsys, "new-run", "--slug", "t", "--runs-dir", str(tmp_path / "runs"))
    (run,) = (tmp_path / "runs").iterdir()
    with pytest.raises(Refusal, match="no discovery pass"):
        newest_pass(open_run(run))
