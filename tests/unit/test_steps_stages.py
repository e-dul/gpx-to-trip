"""The stages' steps called with values, no command line (§4)."""

from __future__ import annotations

import pytest
from helpers.cli_helpers import _staged_run

from gpx_to_trip.models.stages import AskedSplits, StageSelection
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.stages import propose_stages, select_variant
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK

LIMITS = {"max_distance_km": 80.0}


def test_a_proposal_is_written_and_a_variant_of_it_selected(capsys, tmp_path, single_day_gpx):
    run = open_run(
        _staged_run(capsys, tmp_path, single_day_gpx, 120, {59: 3}, pins={1: 60.0}, limits=LIMITS)
    )

    proposed = propose_stages(run, buffer_minutes=20.0)

    assert proposed.exit_code == EXIT_OK, proposed.to_dict()
    assert run.latest_document("stages")["parameters"] == {
        "request": None,
        "bins": None,
        "places": None,
        "candidates": None,
        "splits": None,
        "buffer_minutes": 20.0,
    }

    variant = proposed.data["variants"][0]["variant_id"]
    chosen = StageSelection(variant_id=variant, reason="the only split")
    selected = select_variant(run, chosen, draft="selection.json")

    assert selected.exit_code == EXIT_OK, selected.to_dict()
    row = run.latest_document("selection")
    assert row["parameters"] == {"selection": "selection.json"}
    assert row["derived_from"] == ["stages/stages-v1.json"]
    assert selected.data["day_view"]


def test_the_splits_weighed_are_given_as_a_model_and_recorded_by_path(
    capsys, tmp_path, single_day_gpx
):
    run = open_run(_staged_run(capsys, tmp_path, single_day_gpx, 120, {39: 3, 79: 3}))
    asked = AskedSplits.model_validate(
        {"splits": [{"day_count": 2, "nights": [{"night": 1, "area_id": "area-km79"}]}]}
    )

    result = propose_stages(run, asked=asked, splits="splits.json")

    assert [line["night_sources"] for line in result.data["asked_splits"]] == [["asked"]]
    assert run.latest_document("stages")["parameters"]["splits"] == "splits.json"


def test_a_selection_with_no_proposal_is_refused(capsys, tmp_path, single_day_gpx):
    run = open_run(_staged_run(capsys, tmp_path, single_day_gpx, 120, {59: 3}))
    chosen = StageSelection(variant_id="v1", reason="x")

    result = select_variant(run, chosen, draft="selection.json")

    assert (result.exit_code, result.issues[0].code) == (EXIT_INPUT_ERROR, "stages_missing")


@pytest.mark.parametrize("role", ["request", "bins", "places", "candidates"])
def test_a_document_from_outside_the_run_is_refused(capsys, tmp_path, single_day_gpx, role):
    run = open_run(_staged_run(capsys, tmp_path, single_day_gpx, 120, {59: 3}))

    result = propose_stages(run, **{role: str(tmp_path / "elsewhere.json")})

    assert [issue.code for issue in result.issues] == ["input_outside_the_run"]
    assert run.latest_document("stages") is None
