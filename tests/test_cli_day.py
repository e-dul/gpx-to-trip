"""Tests for evaluate-day, assemble-day and propose-areas."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from cli_helpers import _day_schedule, _issue, _issue_codes, _new_run, _run, _run_exiting, _write

from gpx_to_trip.cli_run import _source_provenance
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.runs import open_run

# --- evaluate-day ------------------------------------------------------------


def test_evaluate_day_emits_a_schedule(capsys, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--ascent-m",
        "0",
        "--flat-speed-kmh",
        "20",
        "--ascent-penalty-h-per-1000m",
        "0",
        "--buffer-hours",
        "0.5",
        "--stop-minutes",
        "0",
        "--run",
        scratch_run,
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert envelope["data"]["riding_time_h"] == pytest.approx(3.0)
    assert envelope["data"]["finish_time"] == "12:30"
    pacing = envelope["data"]["assumptions"]["pacing"]
    assert pacing["speed"]["flat_speed_kmh"] == 20.0
    assert pacing["buffer_h"] == 0.5
    assert pacing["sources"]["flat_speed_kmh"] == "flag"
    assert pacing["sources"]["buffer_h"] == "flag"
    assert "12:30" in envelope["message"]


def test_evaluate_day_writes_its_own_schedule_and_returns_the_path(capsys, scratch_run):
    """Task 4: the document a day's arithmetic rests on is one the tool wrote.

    It used to exist only because the caller redirected stdout, which left the
    one artifact every later step reads as the only one nothing in the run had
    written -- and made a second evaluation a second redirect over the same
    path.
    """
    _, first = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--ascent-m",
        "0",
        "--run",
        scratch_run,
    )
    _, second = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--ascent-m",
        "0",
        "--stop-minutes",
        "90",
        "--run",
        scratch_run,
    )

    written = Path(first["data"]["artifact"])
    assert written.name == "schedule-day-1-001.json"
    assert json.loads(written.read_text(encoding="utf-8"))["stops"] == first["data"]["stops"]
    # The re-run is a second named document, not a second redirect over the
    # first one's path.
    assert second["data"]["evaluation"] == 2
    assert second["data"]["artifact"].endswith("plans/schedule-day-1-002.json")
    rows = [
        row
        for row in json.loads((Path(scratch_run) / "manifest.json").read_text(encoding="utf-8"))[
            "documents"
        ]
        if row["kind"] == "schedule"
    ]
    assert [row["parameters"]["stop_minutes"] for row in rows] == [None, 90.0]


def test_evaluate_day_needs_a_run_to_write_into(capsys):
    """It writes now, so the run is not optional for it (task 10)."""
    code, envelope = _run_exiting(
        capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_evaluate_day_does_not_duplicate_violations_in_data(capsys, scratch_run):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "120",
        "--max-distance-km",
        "90",
        "--run",
        scratch_run,
    )
    assert "violations" not in envelope["data"]
    assert envelope["issues"]


def test_evaluate_day_without_ascent_reports_it_as_unknown(capsys, scratch_run):
    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60", "--run", scratch_run
    )
    assert envelope["data"]["ascent_known"] is False
    assert envelope["data"]["ascent_m"] is None


def test_evaluate_day_exits_nonzero_on_a_hard_limit_breach(capsys, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "120",
        "--max-distance-km",
        "90",
        "--run",
        scratch_run,
    )
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    breach = _issue(envelope, "max_distance_exceeded")
    assert breach["severity"] == "error"
    assert breach["detail"] == {"limit": 90.0, "actual": 120.0}


def test_evaluate_day_warns_but_succeeds_on_a_preference_breach(capsys, scratch_run):
    """A preference is not a hard limit, so the command still succeeds."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "80",
        "--preferred-distance-km",
        "70",
        "--run",
        scratch_run,
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert _issue(envelope, "preferred_distance_exceeded")["severity"] == "warning"


def test_evaluate_day_reports_an_uncheckable_ascent_limit(capsys, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--max-ascent-m",
        "1000",
        "--run",
        scratch_run,
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "max_ascent_unverifiable" in _issue_codes(envelope)


def test_evaluate_day_rejects_a_bad_time(capsys, scratch_run):
    code, envelope = _run(
        capsys, "evaluate-day", "--start-time", "9am", "--distance-km", "10", "--run", scratch_run
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "expected HH:MM" in envelope["message"]


def test_evaluate_day_requires_a_start_time(capsys, scratch_run):
    """No default start time is assumed, and the refusal is still JSON."""
    code, envelope = _run_exiting(
        capsys, "evaluate-day", "--distance-km", "60", "--run", scratch_run
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--start-time" in envelope["message"]


def test_finish_past_midnight_is_flagged_in_the_message(capsys, scratch_run):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "22:00",
        "--distance-km",
        "120",
        "--run",
        scratch_run,
    )
    assert envelope["data"]["finish_date_offset_days"] == 1
    assert "+1 day" in envelope["message"]


# --- evaluate-day from a track -----------------------------------------------


def test_evaluate_day_derives_distance_and_ascent_from_the_track(
    capsys, single_day_gpx, scratch_run
):
    """The figures must match inspect-route's, so no caller has to copy them."""
    _, inspected = _run(capsys, "inspect-route", str(single_day_gpx))
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        scratch_run,
    )
    assert code == EXIT_OK
    assert envelope["data"]["distance_km"] == pytest.approx(inspected["data"]["distance_km"])
    assert envelope["data"]["ascent_m"] == pytest.approx(inspected["data"]["ascent_m"])
    assert envelope["data"]["ascent_known"] is True


def test_evaluate_day_measures_only_the_requested_span(capsys, multi_day_gpx, scratch_run):
    _, whole = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--run",
        scratch_run,
    )
    _, part = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--from-km",
        "0",
        "--to-km",
        "60",
        "--run",
        scratch_run,
    )
    assert part["data"]["distance_km"] == pytest.approx(60, rel=0.05)
    assert part["data"]["distance_km"] < whole["data"]["distance_km"]
    assert part["data"]["ascent_m"] < whole["data"]["ascent_m"]


def test_evaluate_day_records_where_the_figures_came_from(capsys, multi_day_gpx, scratch_run):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--to-km",
        "60",
        "--run",
        scratch_run,
    )
    span = envelope["data"]["span"]
    assert span["gpx"].endswith("multi-day.gpx")
    assert span["requested_from_km"] == 0.0
    assert span["requested_to_km"] == 60.0
    assert span["point_count"] > 0
    assert "snaps to the nearest recorded track points" in span["note"]


def test_evaluate_day_without_a_track_records_no_span(capsys, scratch_run):
    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60", "--run", scratch_run
    )
    assert "span" not in envelope["data"]


def test_evaluate_day_on_a_track_without_elevation_does_not_claim_zero_ascent(
    capsys, tmp_path, scratch_run
):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    code, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(gpx), "--run", scratch_run
    )
    assert code == EXIT_OK
    assert envelope["data"]["ascent_m"] is None
    assert envelope["data"]["ascent_known"] is False
    assert "no_elevation" in _issue_codes(envelope)
    assert envelope["status"] == "warning"


def test_evaluate_day_rejects_a_track_combined_with_copied_figures(
    capsys, single_day_gpx, scratch_run
):
    """Two sources of truth for the same number would be ambiguous."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--distance-km",
        "60",
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "--distance-km" in envelope["message"]


def test_evaluate_day_rejects_a_span_without_a_track(capsys, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--to-km",
        "40",
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR
    assert "requires --gpx" in envelope["message"]


def test_evaluate_day_requires_a_track_or_a_distance(capsys, scratch_run):
    code, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00", "--run", scratch_run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "--gpx" in envelope["message"]


def test_evaluate_day_rejects_a_span_past_the_track_length(capsys, single_day_gpx, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--to-km",
        "900",
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR
    assert "past the track length" in envelope["message"]


def test_the_tools_own_route_length_can_be_handed_back_to_it(capsys, single_day_gpx, scratch_run):
    """`inspect-route` reports 64.65071 km; three decimals of it overshoot by 29 cm.

    Two agents hit that refusal independently on first use, which makes it a
    trap rather than a mistake. Inside D-07's position tolerance the end of the
    track is what the caller named, and the response says the span was taken
    there.
    """
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--to-km",
        "64.651",
        "--run",
        scratch_run,
    )

    assert code == EXIT_OK
    span = envelope["data"]["span"]
    assert span["requested_to_km"] == pytest.approx(64.651)
    assert span["to_km_clamped_to_track"] is True
    assert span["track_length_km"] == pytest.approx(64.65071, abs=1e-4)
    issue = _issue(envelope, "to_km_at_the_end_of_the_track")
    assert issue["severity"] == "info"
    # A span that is genuinely past the track is still refused.
    code, _ = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--to-km",
        "64.9",
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR


def test_evaluate_day_rejects_an_inverted_span(capsys, single_day_gpx, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--from-km",
        "40",
        "--to-km",
        "10",
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR
    assert "must be greater than" in envelope["message"]


def test_evaluate_day_checks_a_derived_span_against_limits(capsys, multi_day_gpx, scratch_run):
    """A hard limit must bite on derived figures exactly as on supplied ones."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(multi_day_gpx),
        "--max-distance-km",
        "90",
        "--run",
        scratch_run,
    )
    assert code == EXIT_CHECKS_FAILED
    assert _issue(envelope, "max_distance_exceeded")["severity"] == "error"


# --- evaluate-day derived rest and meal stops --------------------------------


def test_evaluate_day_derives_stops_when_none_are_stated(capsys, single_day_gpx, scratch_run):
    """A silence about stop time is filled from the rule, not left at zero."""
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        scratch_run,
    )
    data = envelope["data"]

    assert data["stop_time_h"] > 0
    kinds = [stop["kind"] for stop in data["stops"]]
    assert "rest" in kinds and "meal" in kinds
    assert all(stop["at_km"] is not None for stop in data["stops"])
    assert data["stop_time_h"] == pytest.approx(
        sum(stop["duration_min"] for stop in data["stops"]) / 60.0
    )


def test_derived_stops_exclude_the_final_hour(capsys, single_day_gpx, scratch_run):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        scratch_run,
    )
    budget = envelope["data"]["assumptions"]["stop_budget"]

    assert budget["excluded_tail_h"] == pytest.approx(1.0)
    assert budget["counted_time_h"] == pytest.approx(envelope["data"]["riding_time_h"] - 1.0)
    # The track climbs early and descends to the finish, so excluding the last
    # hour must leave less climbing than the day's total.
    assert budget["counted_ascent_m"] < envelope["data"]["ascent_m"]


def test_stated_stop_minutes_suppresses_derivation(capsys, single_day_gpx, scratch_run):
    """A caller who states a budget has decided; nothing is added to it."""
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-minutes",
        "0",
        "--run",
        scratch_run,
    )
    assert envelope["data"]["stop_time_h"] == 0.0
    assert envelope["data"]["stops"] == []
    assert "stated by the caller" in envelope["data"]["assumptions"]["stops"]


def test_derived_stops_report_unknown_climbing(capsys, tmp_path, scratch_run):
    """Unmeasured climbing leaves the surcharge unknown, never zero (D-04)."""
    gpx = tmp_path / "no-elevation.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(60))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )

    _, envelope = _run(
        capsys, "evaluate-day", "--start-time", "09:00", "--gpx", str(gpx), "--run", scratch_run
    )
    assert "rest_time_ascent_unverifiable" in _issue_codes(envelope)
    assert envelope["data"]["assumptions"]["stop_budget"]["counted_ascent_m"] is None


# --- evaluate-day stop additions (D-38) --------------------------------------


def _visit_document(tmp_path: Path, **overrides) -> str:
    stop = {
        "name": "Fort Ostrog",
        "kind": "other",
        "duration_min": 40.0,
        "at_km": 19.6,
        "notes": "A researched visit; 40 min established by the sights worker.",
        "source_ids": ["web-1"],
    }
    stop.update(overrides)
    return _write(tmp_path / "day-1-visit.json", {"stops": [stop]})


def test_a_stop_addition_sits_beside_the_derived_budget(
    capsys, single_day_gpx, tmp_path, scratch_run
):
    """The defect the slice-5 run measured: the derivation survives the visit."""
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-addition",
        _visit_document(tmp_path),
        "--run",
        scratch_run,
    )
    data = envelope["data"]
    derived = sum(stop["duration_min"] for stop in data["stops"])

    assert data["stop_budget_minutes"] == pytest.approx(derived)
    assert data["stop_addition_minutes"] == pytest.approx(40.0)
    assert data["stop_time_h"] == pytest.approx((derived + 40.0) / 60.0)
    assert data["assumptions"]["stop_budget"]["counted_time_h"] > 0
    assert data["assumptions"]["stop_additions"]["budget_from"] == "derived"
    assert data["stop_additions"][0]["name"] == "Fort Ostrog"
    assert data["stop_additions_from"] == [str(tmp_path / "day-1-visit.json")]


def test_a_stop_addition_without_a_note_is_refused(capsys, single_day_gpx, tmp_path, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-addition",
        _visit_document(tmp_path, notes=None),
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR
    assert "stop_addition_unreadable" in _issue_codes(envelope)
    assert "what placed it" in _issue(envelope, "stop_addition_unreadable")["message"]


def test_a_stop_addition_file_without_stops_is_refused(
    capsys, single_day_gpx, tmp_path, scratch_run
):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-addition",
        _write(tmp_path / "empty.json", {"stops": []}),
        "--run",
        scratch_run,
    )
    assert code == EXIT_INPUT_ERROR
    assert "stop_addition_unreadable" in _issue_codes(envelope)


def test_an_assembled_day_covers_the_schedule_that_carries_an_addition(
    capsys, single_day_gpx, tmp_path
):
    """The addition file feeds both steps, so no figure is retyped (D-02c)."""
    run = _new_run(capsys, tmp_path)
    visit = _visit_document(tmp_path)
    _, schedule = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-addition",
        visit,
        "--run",
        run,
    )
    code, envelope = _run(
        capsys,
        "assemble-day",
        _write(Path(run) / "plans" / "schedule.json", schedule),
        "--stops",
        _write(Path(run) / "plans" / "stops.json", {"stops": schedule["data"]["stops"]}),
        "--stops",
        visit,
        "--run",
        run,
    )
    assert code == EXIT_OK
    assert "stop_time_disagrees_with_schedule" not in _issue_codes(envelope)
    assert envelope["data"]["stop_minutes"] == pytest.approx(
        schedule["data"]["stop_time_h"] * 60.0, abs=0.5
    )


def test_a_day_missing_an_addition_s_stop_names_it(capsys, tmp_path):
    """The remedy names the addition, which is a different fix from re-evaluating."""
    run = _new_run(capsys, tmp_path)
    schedule = _day_schedule(
        stop_time_h=1.0,
        stop_budget_minutes=30.0,
        stop_addition_minutes=30.0,
        stop_additions=[{"name": "Fort Ostrog", "minutes": 30.0, "placed_by": "Researched."}],
    )
    code, envelope = _run(
        capsys,
        "assemble-day",
        _write(Path(run) / "plans" / "schedule.json", schedule),
        "--run",
        run,
    )
    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "stop_time_disagrees_with_schedule")
    assert "Fort Ostrog" in issue["message"]
    assert issue["detail"]["schedule_stop_additions"] == ["Fort Ostrog"]


# --- a stop with no riding after it (D-39) -----------------------------------


# The end of example/single-day.gpx, which is where the slice-5 run's visit sat.
_TRACK_END_KM = 64.65071032188085


def test_an_after_ride_visit_is_outside_the_riding_day(
    capsys, single_day_gpx, tmp_path, scratch_run
):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-addition",
        _visit_document(tmp_path, at_km=_TRACK_END_KM),
        "--run",
        scratch_run,
    )
    data = envelope["data"]
    breaks = sum(stop["duration_min"] for stop in data["stops"])

    assert data["stop_time_h"] == pytest.approx(breaks / 60.0)
    assert data["off_ride_time_h"] == pytest.approx(40.0 / 60.0)
    assert data["total_time_h"] == pytest.approx(data["riding_day_h"] + 40.0 / 60.0)
    assert data["day_end_time"] != data["finish_time"]
    assert data["stop_additions"][0]["position"] == "after_ride"
    assert data["assumptions"]["off_ride"]["after_ride_minutes"] == pytest.approx(40.0)


def test_an_after_ride_visit_does_not_spend_the_day_limit(
    capsys, single_day_gpx, tmp_path, scratch_run
):
    """It competed for the 8 h limit against the stops inside the ride before."""
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--max-duration-h",
        "7",
        "--stop-addition",
        _visit_document(tmp_path, at_km=_TRACK_END_KM, duration_min=120.0),
        "--run",
        scratch_run,
    )
    assert code == EXIT_OK
    assert "max_duration_exceeded" not in _issue_codes(envelope)
    assert "off_ride_time_passes_the_day_limit" in _issue_codes(envelope)


def test_an_assembled_day_keeps_the_after_ride_activity_out_of_its_breaks(
    capsys, single_day_gpx, tmp_path
):
    run = _new_run(capsys, tmp_path)
    visit = _visit_document(tmp_path, at_km=_TRACK_END_KM)
    _, schedule = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--gpx",
        str(single_day_gpx),
        "--stop-addition",
        visit,
        "--run",
        run,
    )
    code, envelope = _run(
        capsys,
        "assemble-day",
        _write(Path(run) / "plans" / "schedule.json", schedule),
        "--stops",
        _write(Path(run) / "plans" / "stops.json", {"stops": schedule["data"]["stops"]}),
        "--stops",
        visit,
        "--run",
        run,
    )
    assert code == EXIT_OK
    assert "stop_time_disagrees_with_schedule" not in _issue_codes(envelope)
    assert "off_ride_time_disagrees_with_schedule" not in _issue_codes(envelope)
    assert envelope["data"]["off_ride_minutes"] == pytest.approx(40.0)


def test_an_after_ride_stop_the_schedule_budgeted_as_a_break_is_refused(capsys, tmp_path):
    """The state D-39 ends: the visit's minutes inside the day's stop budget."""
    run = _new_run(capsys, tmp_path)
    schedule = _day_schedule(
        stop_time_h=1.0,
        stops=[
            {"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "at_km": 20.0},
            {"kind": "other", "name": "Fort", "duration_min": 40.0, "at_km": 60.0},
        ],
    )
    code, envelope = _run(
        capsys,
        "assemble-day",
        _write(Path(run) / "plans" / "schedule.json", schedule),
        "--run",
        run,
    )
    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "off_ride_time_disagrees_with_schedule")
    assert issue["detail"]["stops"] == ["Fort"]
    assert "--stop-addition" in issue["message"]


# --- assemble-day ------------------------------------------------------------


def test_assemble_day_writes_the_day_into_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())

    code, envelope = _run(capsys, "assemble-day", schedule, "--run", run)

    assert code == EXIT_OK
    written = Path(envelope["data"]["path"])
    assert written.name == "day-1-v1.json"
    assert written.parent.name == "plans"
    day = json.loads(written.read_text(encoding="utf-8"))
    assert day["distance_km"] == 60.0
    assert [stop["name"] for stop in day["stops"]] == ["Rest stop", "Second rest"]
    assert day["schedule"]["finish_time"] == "14:00"


def test_assemble_day_warns_when_a_hand_written_input_is_not_in_the_run(capsys, tmp_path):
    """A judgement kept outside the run records a dead pointer, and is not refused.

    Whether that path is durable is not something the tool can tell: a
    judgement beside the code is fine, the same file in a temporary directory
    is not, and a rule that had to tell them apart would need a list of
    exceptions (D-28). So it is a warning and the choice stays the caller's.
    """
    run = _new_run(capsys, tmp_path)
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())
    judgement = _write(tmp_path / "judgement.json", {"provisional": False})

    code, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    # The day is still built and saved: this is a warning, not a refusal.
    assert code == EXIT_OK
    assert Path(envelope["data"]["path"]).is_file()
    issue = _issue(envelope, "input_not_in_the_run")
    assert issue["severity"] == "warning"
    assert {entry["role"] for entry in issue["detail"]["inputs"]} == {"judgement"}


def test_assemble_day_refuses_a_schedule_from_outside_the_run(capsys, tmp_path):
    """S4: a schedule from elsewhere is a provenance break, not a choice.

    The schedule is a document `evaluate-day` writes into a run, so one taken
    from another run would leave this run recording figures read from a
    document it cannot show — which is how a day came to be assembled from a
    schedule that was not its own.
    """
    run = _new_run(capsys, tmp_path)
    schedule = _write(tmp_path / "elsewhere" / "schedule.json", _day_schedule())

    code, envelope = _run(capsys, "assemble-day", schedule, "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert envelope["data"] is None
    issue = _issue(envelope, "input_outside_the_run")
    assert issue["severity"] == "error"
    assert [entry["role"] for entry in issue["detail"]["inputs"]] == ["schedule"]
    assert not list((Path(run) / "plans").glob("day-*-v*.json"))


def test_assemble_day_is_quiet_when_its_inputs_are_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plans = Path(run) / "plans"
    plans.mkdir(parents=True, exist_ok=True)
    schedule = _write(plans / "day-1-schedule.json", _day_schedule())
    judgement = _write(plans / "day-1-judgement.json", {"provisional": False})

    _, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    assert "input_not_in_the_run" not in _issue_codes(envelope)
    assert "input_outside_the_run" not in _issue_codes(envelope)


def test_assemble_day_versions_rather_than_overwriting(capsys, tmp_path):
    """A day that was adjusted and the day it replaced are both what happened."""
    run = _new_run(capsys, tmp_path)
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())

    _run(capsys, "assemble-day", schedule, "--run", run)
    _, second = _run(capsys, "assemble-day", schedule, "--run", run)

    assert second["data"]["version"] == 2
    assert (Path(run) / "plans" / "day-1-v1.json").is_file()
    assert (Path(run) / "plans" / "day-1-v2.json").is_file()


def test_assemble_day_fails_when_the_stops_and_the_schedule_disagree(capsys, tmp_path):
    """The one fault hand-assembly let through every later check."""
    run = _new_run(capsys, tmp_path)
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())
    stops = _write(
        Path(run) / "plans" / "stops.json",
        {"stops": [{"kind": "rest", "name": "Rest stop", "duration_min": 20.0, "at_km": 20.0}]},
    )

    code, envelope = _run(capsys, "assemble-day", schedule, "--stops", stops, "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "stop_time_disagrees_with_schedule" in _issue_codes(envelope)


def test_assemble_day_carries_the_judgement_from_its_own_file(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())
    judgement = _write(
        tmp_path / "judgement.json",
        {
            "date": "2026-05-01",
            "uncertainties": ["No water was established after km 20."],
            "provisional": True,
        },
    )

    _, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    day = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert day["date"] == "2026-05-01"
    assert day["provisional"] is True
    assert day["uncertainties"] == ["No water was established after km 20."]


def test_assemble_day_rejects_an_unknown_judgement_field(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())
    judgement = _write(tmp_path / "judgement.json", {"provisonal": True})

    code, envelope = _run(capsys, "assemble-day", schedule, "--judgement", judgement, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}


def test_assemble_day_refuses_a_day_with_no_span(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    payload = _day_schedule()
    del payload["data"]["span"]
    schedule = _write(Path(run) / "plans" / "schedule.json", payload)

    code, envelope = _run(capsys, "assemble-day", schedule, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


# --- propose-areas -----------------------------------------------------------


def _binned_run(capsys, tmp_path, counts: list[int | None], category: str = "attraction") -> str:
    """A run holding a route-bins artifact and the source that produced it.

    A ``None`` in ``counts`` omits the category from that bin, which is how a
    failed query reaches the artifact: unknown, not zero.
    """
    run = _new_run(capsys, tmp_path)
    opened = open_run(run)
    # Through the run's helper, like a real pass: a numbered document with a
    # manifest row, which is what propose-areas resolves against (7d-1).
    bins = opened.write_document(
        "route-bins",
        {
            "bin_km": 1.0,
            "length_km": float(len(counts)),
            "categories": {category: {"radius_m": 2500.0, "status": "ok"}},
            "bins": [
                {
                    "from_km": float(index),
                    "to_km": float(index + 1),
                    "counts": {} if count is None else {category: count},
                }
                for index, count in enumerate(counts)
            ],
        },
        directory="places",
        parameters={"route_bin_km": 1.0},
    )
    opened.write_document(
        "sources",
        [{"id": f"osm-{category}-1"}],
        directory="places",
        derived_from=[bins.relative],
    )
    return run


def test_an_area_carries_its_measured_density_and_its_source(capsys, tmp_path):
    """The figures a rider weighs an hour against, in fields rather than prose."""
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_OK
    area = envelope["data"]["areas"][0]
    assert (area["span"]["from_km"], area["span"]["to_km"]) == (60.0, 62.0)
    assert area["span"]["count"] == 193
    assert area["span"]["per_km"] == pytest.approx(96.5)
    # Per square kilometre of the corridor searched: the span by twice the radius.
    assert area["span"]["per_km2"] == pytest.approx(19.3)
    assert area["span"]["source_ids"] == ["osm-attraction-1"]
    assert area["allowance_min"] == pytest.approx(60.0)
    assert "an estimate" in area["notes"].lower()


def test_an_area_bounded_by_an_uncounted_kilometre_says_so(capsys, tmp_path):
    """F6: a window stops where the search failed, and the area states it.

    The kilometre next to the cluster carries no count for the category, so the
    span ends there for want of a figure rather than because the route thinned
    out. Without ``unknown_km`` the published count reads as a complete
    measurement over a stretch that may run further.
    """
    run = _binned_run(capsys, tmp_path, [1] * 60 + [178, None, 15])

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_OK
    area = envelope["data"]["areas"][0]
    assert (area["span"]["from_km"], area["span"]["to_km"]) == (60.0, 61.0)
    assert area["span"]["count"] == 178
    assert area["span"]["unknown_km"] == [[61.0, 62.0]]
    assert "never counted" in area["notes"]
    assert "uncounted kilometre" in envelope["message"]
    # The uncounted kilometre is not in the window, and the per-bin table says
    # which one it was.
    scored = envelope["data"]["scored_bins"]
    assert (scored[61]["count"], scored[61]["role"], scored[61]["window"]) == (
        None,
        "unknown",
        None,
    )


def test_an_area_whose_density_is_measured_carries_no_unknown_edge(capsys, tmp_path):
    """The negative of the above: every boundary counted, so nothing to state."""
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["areas"][0]["span"]["unknown_km"] == []
    assert "never counted" not in envelope["data"]["areas"][0]["notes"]


def test_the_occupancy_bound_comes_from_the_allowance(capsys, tmp_path):
    """Six candidates fill an hour at ten minutes a look; three do not.

    The bound is derived from the allowance rather than being a constant, which
    is what keeps a route with no cluster from promoting its own noise.
    """
    run = _binned_run(capsys, tmp_path, [1, 1, 1, 1, 5, 1, 1, 1])

    _, hour = _run(capsys, "propose-areas", "--run", run)
    _, half = _run(capsys, "propose-areas", "--run", run, "--allowance-min", "30")

    assert hour["data"]["rule"]["min_candidates"] == 6
    assert hour["data"]["areas"] == []
    assert half["data"]["rule"]["min_candidates"] == 3
    assert [area["span"]["count"] for area in half["data"]["areas"]] == [5]


def test_a_route_with_no_dense_stretch_says_so_rather_than_failing(capsys, tmp_path):
    run = _binned_run(capsys, tmp_path, [1, 2, 1, 2, 1, 2])

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["areas"] == []
    assert "not a gap" in envelope["message"]


def test_a_category_never_searched_is_unknown_rather_than_empty(capsys, tmp_path):
    """Absence of a count is not a count of zero (D-04)."""
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    code, envelope = _run(capsys, "propose-areas", "--run", run, "--category", "rest")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"category_not_searched"}
    assert _issue(envelope, "category_not_searched")["detail"]["searched"] == ["attraction"]


def test_proposing_areas_without_a_bins_artifact_is_refused(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(capsys, "propose-areas", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"route_bins_missing"}


def test_the_areas_are_written_into_the_run(capsys, tmp_path):
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    _, envelope = _run(capsys, "propose-areas", "--run", run)

    artifact = Path(run) / "plans" / "areas-attraction-001.json"
    assert artifact.exists()
    assert envelope["data"]["artifact"] == str(artifact)
    written = json.loads(artifact.read_text(encoding="utf-8"))
    assert written["areas"] == envelope["data"]["areas"]
    assert written["rule"]["core_factor"] == pytest.approx(2.0)


def test_a_second_proposal_does_not_destroy_the_first(capsys, tmp_path):
    """P5: the three figures that distinguish the call are in the document and the row.

    A second call at a different core factor used to overwrite
    `plans/areas-<category>.json`, so the run held the answer to one question
    and the record of two.
    """
    run = _binned_run(capsys, tmp_path, [1] * 60 + [15, 178])

    _run(capsys, "propose-areas", "--run", run)
    _, envelope = _run(
        capsys,
        "propose-areas",
        "--run",
        run,
        "--core-factor",
        "3.0",
        "--allowance-min",
        "90",
        "--look-min",
        "15",
    )

    assert envelope["data"]["proposal"] == 2
    assert envelope["data"]["artifact"].endswith("plans/areas-attraction-002.json")
    first = json.loads(
        (Path(run) / "plans" / "areas-attraction-001.json").read_text(encoding="utf-8")
    )
    assert first["rule"]["core_factor"] == pytest.approx(2.0)
    assert first["parameters"]["allowance_min"] == pytest.approx(60.0)
    rows = [
        row
        for row in json.loads((Path(run) / "manifest.json").read_text(encoding="utf-8"))[
            "documents"
        ]
        if row["kind"] == "areas"
    ]
    assert [row["parameters"]["core_factor"] for row in rows] == [2.0, 3.0]
    assert [row["parameters"]["allowance_min"] for row in rows] == [60.0, 90.0]
    assert [row["parameters"]["look_min"] for row in rows] == [10.0, 15.0]
    # And the proposal says which bins document it rests on.
    assert rows[1]["derived_from"] == ["places/route-bins-001.json"]
    assert envelope["data"]["parameters"]["category"] == "attraction"


def test_a_run_records_the_commit_it_was_planned_from(capsys, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "gpx_to_trip.cli_run._source_provenance",
        lambda: ("3db6a38f0000000000000000000000000000000f", False),
    )
    _, envelope = _run(capsys, "new-run", "--slug", "test", "--runs-dir", str(tmp_path))
    manifest = json.loads(Path(envelope["data"]["manifest"]).read_text(encoding="utf-8"))
    assert manifest["source_commit"] == "3db6a38f0000000000000000000000000000000f"
    assert manifest["source_dirty"] is False


def test_provenance_is_unknown_when_git_cannot_be_asked(monkeypatch):
    """No git, no repository, no provenance -- and no failed call either."""

    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr("gpx_to_trip.cli_run.subprocess.run", no_git)
    assert _source_provenance() == (None, None)


def test_provenance_is_unknown_outside_this_packages_repository(monkeypatch):
    """A caller standing in an unrelated repository must not lend it its commit."""
    monkeypatch.setattr("gpx_to_trip.cli_run._git_output", lambda package_dir, *a: "/elsewhere\n")
    assert _source_provenance() == (None, None)


def test_the_arrival_a_stop_carries_reaches_the_plan(capsys, tmp_path):
    """P3: the report reads a figure the plan holds, instead of estimating one."""
    run = _new_run(capsys, tmp_path)
    stops = _write(
        Path(run) / "plans" / "stops.json",
        {
            "stops": [
                {
                    "kind": "rest",
                    "name": "Rest stop",
                    "duration_min": 20.0,
                    "at_km": 20.0,
                    "arrival": "10:00",
                    "notes": "Matched against the day's own figures.",
                },
                {
                    "kind": "rest",
                    "name": "Second rest",
                    "duration_min": 10.0,
                    "at_km": 40.0,
                    "arrival": "12:20",
                    "notes": "Matched against the day's own figures.",
                },
            ]
        },
    )
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())

    code, envelope = _run(capsys, "assemble-day", schedule, "--stops", stops, "--run", run)

    assert code == EXIT_OK
    day = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert [stop["arrival"] for stop in day["stops"]] == ["10:00", "12:20"]


def test_a_stop_whose_arrival_is_not_a_time_is_refused(capsys, tmp_path):
    """An arrival is a clock time or it is absent; prose would read as a figure."""
    run = _new_run(capsys, tmp_path)
    stops = _write(
        Path(run) / "plans" / "stops.json",
        {
            "stops": [
                {
                    "kind": "rest",
                    "name": "Rest stop",
                    "duration_min": 20.0,
                    "at_km": 20.0,
                    "arrival": "about ten",
                    "notes": "Matched.",
                }
            ]
        },
    )
    schedule = _write(Path(run) / "plans" / "schedule.json", _day_schedule())

    code, envelope = _run(capsys, "assemble-day", schedule, "--stops", stops, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}


def test_a_stated_average_moves_the_days_figures_and_says_which_model(
    capsys, single_day_gpx, scratch_run
):
    """P4: the rider's figure has somewhere to go, and the day records it.

    The stops move with it, which is the consequence pass 1 measured and the
    owner accepted: a stop's position is a riding-time mark, so a different
    riding time puts the marks somewhere else. What the day must not do is
    produce the rider's hours and claim the project's model.
    """
    _, default = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        scratch_run,
    )
    _, stated = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--avg-speed-kmh",
        "20",
        "--run",
        scratch_run,
    )

    default_speed = default["data"]["assumptions"]["pacing"]["speed"]
    stated_speed = stated["data"]["assumptions"]["pacing"]["speed"]
    assert default_speed["model"] == "flat-speed-with-ascent-penalty"
    assert stated_speed["model"] == "stated-average-speed"
    assert stated_speed["avg_speed_kmh"] == 20.0
    assert "flat_speed_kmh" not in stated_speed
    # 64.65 km at 20 km/h, with no penalty for the day's 838 m of climbing.
    assert stated["data"]["riding_time_h"] == pytest.approx(64.65 / 20.0, abs=0.01)
    assert stated["data"]["riding_time_h"] < default["data"]["riding_time_h"]
    assert stated["data"]["stops"][0]["at_km"] != default["data"]["stops"][0]["at_km"]


def test_a_stated_average_of_zero_is_a_usage_error(capsys, single_day_gpx, scratch_run):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--avg-speed-kmh",
        "0",
        "--run",
        scratch_run,
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


# --- evaluate-day reads the trip's pacing from the run's request (D-54) ------


def _save_request_with_average(capsys, tmp_path, run: str, avg_speed_kmh: float) -> str:
    record = {
        "request": {
            "title": "Bardo to Swidnica",
            "track": "example/single-day.gpx",
            "default_start_time": "08:00",
            "rider": {"avg_speed_kmh": avg_speed_kmh},
        },
        "stated": {
            "default_start_time": "eight in the morning",
            "rider": f"I ride about {avg_speed_kmh:g}",
        },
        "source": "conversation with the rider",
    }
    path = _write(tmp_path / "record.json", record)
    code, envelope = _run(capsys, "save-request", path, "--run", run)
    assert code == EXIT_OK
    return envelope["data"]["path"]


def test_evaluate_day_paces_the_day_at_the_requests_stated_average(
    capsys, tmp_path, single_day_gpx
):
    """No flag retyped: the rider's own figure reaches the day, and the day says so."""
    run = _new_run(capsys, tmp_path)
    saved = _save_request_with_average(capsys, tmp_path, run, 20.0)

    code, envelope = _run(
        capsys, "evaluate-day", "--start-time", "08:00", "--gpx", str(single_day_gpx), "--run", run
    )

    assert code == EXIT_OK
    pacing = envelope["data"]["assumptions"]["pacing"]
    assert pacing["speed"]["model"] == "stated-average-speed"
    assert pacing["speed"]["avg_speed_kmh"] == 20.0
    assert pacing["sources"]["avg_speed_kmh"] == "request"
    assert envelope["data"]["riding_time_h"] == pytest.approx(64.65 / 20.0, abs=0.01)
    assert envelope["data"]["request_record"]["chosen"] == "newest"
    # The version it was paced from is in the schedule's row, so a day built
    # before a correction can be seen to be (slice 7e, § Order).
    row = open_run(run).latest_document("schedule", "day-1")
    assert row["derived_from"] == [str(Path(saved).relative_to(run))]


def test_a_flag_that_replaces_the_stated_average_is_used_and_warned_about(
    capsys, tmp_path, single_day_gpx
):
    run = _new_run(capsys, tmp_path)
    _save_request_with_average(capsys, tmp_path, run, 20.0)

    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--avg-speed-kmh",
        "16",
        "--run",
        run,
    )

    pacing = envelope["data"]["assumptions"]["pacing"]
    assert pacing["speed"]["avg_speed_kmh"] == 16.0
    assert pacing["sources"]["avg_speed_kmh"] == "flag"
    issue = _issue(envelope, "pacing_flag_overrides_request")
    assert issue["severity"] == "warning"
    assert issue["detail"] == {"parameter": "avg_speed_kmh", "stated": 20.0, "used": 16.0}


def test_a_run_without_a_request_is_paced_at_the_default_and_derives_from_nothing(
    capsys, single_day_gpx, scratch_run
):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "08:00",
        "--gpx",
        str(single_day_gpx),
        "--run",
        scratch_run,
    )

    pacing = envelope["data"]["assumptions"]["pacing"]
    assert set(pacing["sources"].values()) == {"default"}
    assert envelope["data"]["request_record"]["chosen"] == "none"
    assert open_run(scratch_run).latest_document("schedule", "day-1")["derived_from"] == []
