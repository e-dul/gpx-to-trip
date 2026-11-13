"""Tests for propose-stages (slice 7e task 8, increment 3)."""

from __future__ import annotations

import json
from pathlib import Path

from cli_helpers import _found, _issue, _issue_codes, _new_run, _run, _searched_run

from gpx_to_trip.models import RequestRecord, StageProposal, TripRequest
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.runs import open_run


def _bins(length_km: int, overnight: dict[int, int]) -> list[dict]:
    return [
        {
            "from_km": float(km),
            "to_km": float(km + 1),
            "ascent_m": 5.0,
            "counts": {"overnight": overnight.get(km, 0)},
        }
        for km in range(length_km)
    ]


def _staged_run(capsys, tmp_path, single_day_gpx, length_km: int, overnight=None, **request):
    """A run with a pass, the route-bins table built from it, and a request record."""
    overnight = overnight or {}
    places = [
        _found(f"Hotel {km}", km + 0.5, offset_m=150.0, category="overnight", osm_id=km + 1)
        for km in overnight
    ]
    run = _searched_run(capsys, tmp_path, single_day_gpx, places, {"overnight": 4000.0})
    opened = open_run(run)
    pass_row = opened.latest_document("places")
    opened.write_document(
        "route-bins",
        {"bin_km": 1.0, "bins": _bins(length_km, overnight)},
        directory="places",
        derived_from=[pass_row["path"]],
    )
    trip = TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time="09:00",
        rider={"avg_speed_kmh": 20.0},
        **request,
    )
    opened.write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )
    return run


def test_propose_stages_writes_the_first_version_and_names_what_it_read(
    capsys, tmp_path, single_day_gpx
):
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 120, {59: 3}, limits={"max_distance_km": 80.0}
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert Path(data["path"]).relative_to(run).as_posix() == "stages/stages-v1.json"
    assert data["minimum_days"] == {"max_distance_km": 2}
    summary = data["variants"][0]
    assert summary["boundaries_km"] == [60.0] and summary["meets_hard_limits"] is True
    assert data["pacing"]["speed"]["model"] == "stated-average-speed"

    proposal = StageProposal.model_validate_json(Path(data["path"]).read_text("utf-8"))
    assert proposal.view and proposal.areas[0].candidates == 3
    # Every day's breaks are placed (D-58): nothing but hotels was found, so
    # each stays a position with its search, and one variant is area-based.
    assert sum(v.area_based for v in proposal.variants) == 1
    assert sum(s["area_based"] for s in data["variants"]) == 1
    day = proposal.variants[0].days[0]
    assert day.stops and all(stop.search is not None for stop in day.stops)
    assert day.schedule["placement"]["targets"]["meal"] == ["food", "supplies"]
    row = open_run(run).latest_document("stages")
    assert row["derived_from"] == [
        "input/request-record-v1.json",
        "places/places-001.json",
        "places/route-bins-001.json",
    ]
    _, again = _run(capsys, "propose-stages", "--run", run)
    assert Path(again["data"]["path"]).name == "stages-v2.json"


def test_no_variant_meeting_the_hard_limits_exits_3_with_every_variant(
    capsys, tmp_path, single_day_gpx
):
    """The near miss: 82 km against 80, one day. Evidence, not a refusal."""
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 82, days=1, limits={"max_distance_km": 80.0}
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "no_variant_meets_hard_limits" in _issue_codes(envelope)
    assert envelope["data"]["variants"][0]["meets_hard_limits"] is False
    assert Path(envelope["data"]["path"]).is_file()
    closest = _issue(envelope, "no_variant_meets_hard_limits")["detail"]["closest"]
    assert (closest["limit_name"], closest["actual"]) == ("max_distance_km", 82.0)


def test_propose_stages_needs_a_request_and_a_route_table(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "propose-stages", "--run", run)
    assert (code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {"request_missing"})

    open_run(run).write_revision(
        "request-record",
        RequestRecord(
            request=TripRequest(title="T", track="t.gpx", default_start_time="09:00"),
            source="test",
        ).model_dump(mode="json"),
        directory="input",
    )
    code, envelope = _run(capsys, "propose-stages", "--run", run)
    assert (code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {"route_bins_missing"})


def test_the_pass_read_is_the_one_the_route_table_was_built_from(capsys, tmp_path, single_day_gpx):
    """A later pass of another category must not stand in for the table's own."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 100, {49: 2})
    open_run(run).write_document(
        "places",
        {"length_km": 100.0, "categories": {"water": {"radius_m": 400.0}}, "places": []},
        directory="places",
    )

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    assert envelope["data"]["places_read"]["number"] == 1
    proposal = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert any(row["overnight_offset_m"] == 150.0 for row in proposal["view"])


def test_missing_candidates_for_mandatory_stops_is_said(capsys, tmp_path, single_day_gpx):
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, mandatory_stops=["Zamek Grodno"])

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    assert "stop_candidates_missing" in _issue_codes(envelope)
