"""Tests for the command line interface.

These exercise the contract an agent harness relies on: one JSON object on
stdout in the response envelope, and an exit code that distinguishes success,
a bad call, and checks that ran and failed.
"""

from __future__ import annotations

import json
from datetime import time

import pytest

from gpx_to_trip.cli import main
from gpx_to_trip.models import DailyLimits, DayPlan, OvernightArea, Plan, Source, TripRequest
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK

MINIMAL_GPX = (
    '<?xml version="1.0"?>'
    '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
    "<trk><name>Stub</name><trkseg>"
    '<trkpt lat="50.0" lon="16.0"><ele>100</ele></trkpt>'
    '<trkpt lat="50.1" lon="16.0"><ele>110</ele></trkpt>'
    "</trkseg></trk></gpx>"
)


def _run(capsys, *argv: str) -> tuple[int, dict]:
    """Call the CLI and return its exit code and the parsed envelope."""
    code = main(list(argv))
    return code, json.loads(capsys.readouterr().out)


def _run_exiting(capsys, *argv: str) -> tuple[int, dict]:
    """Call the CLI for a path that raises SystemExit, such as an argparse error."""
    with pytest.raises(SystemExit) as excinfo:
        main(list(argv))
    return excinfo.value.code, json.loads(capsys.readouterr().out)


def _issue_codes(envelope: dict) -> set[str]:
    return {issue["code"] for issue in envelope["issues"]}


def _issue(envelope: dict, code: str) -> dict:
    return next(issue for issue in envelope["issues"] if issue["code"] == code)


def _sound_plan() -> Plan:
    return Plan(
        title="Test",
        request=TripRequest(
            title="Test",
            track="example/multi-day.gpx",
            default_start_time=time(9, 0),
            limits=DailyLimits(max_distance_km=90.0),
        ),
        days=[
            DayPlan(
                day=1,
                start_time=time(9, 0),
                start_km=0,
                end_km=60,
                distance_km=60,
                ascent_m=300,
                overnight=OvernightArea(area="Nowy Sacz area", source_ids=["s1"]),
            )
        ],
        sources=[Source(id="s1", title="Regional tourism board")],
        assumptions=["Riding times are estimates."],
    )


# --- The envelope itself -----------------------------------------------------


def test_every_response_has_the_same_top_level_shape(capsys, single_day_gpx, tmp_path):
    """One shape whatever the command, so a caller reads the outcome one way."""
    calls = (
        ("inspect-route", str(single_day_gpx)),
        ("evaluate-day", "--start-time", "09:00", "--distance-km", "60"),
        ("export-days", str(single_day_gpx), "--boundaries-km", "10", "--out-dir", str(tmp_path)),
        ("new-run", "--slug", "x", "--runs-dir", str(tmp_path / "runs")),
    )
    for argv in calls:
        _, envelope = _run(capsys, *argv)
        assert set(envelope) == {"status", "command", "message", "data", "issues"}
        assert envelope["status"] in ("ok", "warning", "error")
        assert envelope["command"] == argv[0]
        assert envelope["message"]
        assert isinstance(envelope["issues"], list)


def test_error_responses_use_the_same_shape(capsys, tmp_path):
    _, envelope = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"))
    assert set(envelope) == {"status", "command", "message", "data", "issues"}
    assert envelope["status"] == "error"
    assert envelope["data"] is None


def test_issue_severities_use_one_vocabulary(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    for issue in envelope["issues"]:
        assert issue["severity"] in ("info", "warning", "error")
        assert issue["code"]
        assert issue["message"]


def test_message_reports_the_issue_counts(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    warnings = sum(1 for i in envelope["issues"] if i["severity"] == "warning")
    assert f"{warnings} warning" in envelope["message"]


def test_informational_issues_do_not_raise_the_status(capsys, tmp_path):
    """An info note is reported without implying something is wrong."""
    gpx = tmp_path / "clean.gpx"
    points = "".join(
        f'<trkpt lat="{50 + i / 1000:.4f}" lon="16.0"><ele>{100 + i}</ele></trkpt>'
        for i in range(50)
    )
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>Clean</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    code, envelope = _run(capsys, "inspect-route", str(gpx))
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert _issue_codes(envelope) == {"no_point_times"}


# --- inspect-route -----------------------------------------------------------


def test_inspect_route_emits_a_summary(capsys, single_day_gpx):
    code, envelope = _run(capsys, "inspect-route", str(single_day_gpx))
    assert code == EXIT_OK
    assert envelope["data"]["name"] == "Bardo-Swidnica"
    assert envelope["data"]["point_count"] == 2189
    assert envelope["data"]["distance_km"] > 0
    assert "Bardo-Swidnica" in envelope["message"]


def test_inspect_route_does_not_duplicate_findings_in_data(capsys, multi_day_gpx):
    _, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    assert "findings" not in envelope["data"]
    assert envelope["issues"]


def test_inspect_route_honours_the_ascent_threshold_flag(capsys, single_day_gpx):
    _, noisy = _run(capsys, "inspect-route", str(single_day_gpx), "--ascent-threshold-m", "0")
    _, filtered = _run(capsys, "inspect-route", str(single_day_gpx), "--ascent-threshold-m", "10")
    assert filtered["data"]["ascent_m"] < noisy["data"]["ascent_m"]
    assert filtered["data"]["ascent_threshold_m"] == 10.0


def test_inspect_route_exits_nonzero_on_an_error_finding(capsys, tmp_path):
    """An unusable summary must fail, not be returned as though it were fine."""
    gpx = tmp_path / "stub.gpx"
    gpx.write_text(MINIMAL_GPX, encoding="utf-8")

    code, envelope = _run(capsys, "inspect-route", str(gpx))
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    assert _issue(envelope, "too_few_points")["severity"] == "error"


def test_inspect_route_missing_file_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_gpx"}


def test_inspect_route_unparseable_file_is_an_input_error(capsys, tmp_path):
    bad = tmp_path / "bad.gpx"
    bad.write_text("not xml at all", encoding="utf-8")
    code, envelope = _run(capsys, "inspect-route", str(bad))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_gpx"}


def test_missing_elevation_is_reported_without_claiming_zero_ascent(capsys, tmp_path):
    gpx = tmp_path / "flat.gpx"
    points = "".join(f'<trkpt lat="{50 + i / 100:.4f}" lon="16.0"></trkpt>' for i in range(20))
    gpx.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        f"<trk><name>No elevation</name><trkseg>{points}</trkseg></trk></gpx>",
        encoding="utf-8",
    )
    _, envelope = _run(capsys, "inspect-route", str(gpx))
    assert "no_elevation" in _issue_codes(envelope)
    assert "ascent unknown" in envelope["message"]


# --- evaluate-day ------------------------------------------------------------


def test_evaluate_day_emits_a_schedule(capsys):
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
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert envelope["data"]["riding_time_h"] == pytest.approx(3.0)
    assert envelope["data"]["finish_time"] == "12:30"
    assert envelope["data"]["assumptions"]["flat_speed_kmh"] == 20.0
    assert "12:30" in envelope["message"]


def test_evaluate_day_does_not_duplicate_violations_in_data(capsys):
    _, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "120",
        "--max-distance-km",
        "90",
    )
    assert "violations" not in envelope["data"]
    assert envelope["issues"]


def test_evaluate_day_without_ascent_reports_it_as_unknown(capsys):
    _, envelope = _run(capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60")
    assert envelope["data"]["ascent_known"] is False
    assert envelope["data"]["ascent_m"] is None


def test_evaluate_day_exits_nonzero_on_a_hard_limit_breach(capsys):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "120",
        "--max-distance-km",
        "90",
    )
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    breach = _issue(envelope, "max_distance_exceeded")
    assert breach["severity"] == "error"
    assert breach["detail"] == {"limit": 90.0, "actual": 120.0}


def test_evaluate_day_warns_but_succeeds_on_a_preference_breach(capsys):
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
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert _issue(envelope, "preferred_distance_exceeded")["severity"] == "warning"


def test_evaluate_day_reports_an_uncheckable_ascent_limit(capsys):
    code, envelope = _run(
        capsys,
        "evaluate-day",
        "--start-time",
        "09:00",
        "--distance-km",
        "60",
        "--max-ascent-m",
        "1000",
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "max_ascent_unverifiable" in _issue_codes(envelope)


def test_evaluate_day_rejects_a_bad_time(capsys):
    code, envelope = _run(capsys, "evaluate-day", "--start-time", "9am", "--distance-km", "10")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}
    assert "expected HH:MM" in envelope["message"]


def test_evaluate_day_requires_a_start_time(capsys):
    """No default start time is assumed, and the refusal is still JSON."""
    code, envelope = _run_exiting(capsys, "evaluate-day", "--distance-km", "60")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--start-time" in envelope["message"]


def test_finish_past_midnight_is_flagged_in_the_message(capsys):
    _, envelope = _run(capsys, "evaluate-day", "--start-time", "22:00", "--distance-km", "120")
    assert envelope["data"]["finish_date_offset_days"] == 1
    assert "+1 day" in envelope["message"]


# --- export-days -------------------------------------------------------------


def test_export_days_writes_one_file_per_day(capsys, tmp_path, multi_day_gpx):
    out_dir = tmp_path / "exports"
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "60,120",
        "--out-dir",
        str(out_dir),
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert len(envelope["data"]["days"]) == 3
    assert sorted(p.name for p in out_dir.glob("*.gpx")) == [
        "day-1.gpx",
        "day-2.gpx",
        "day-3.gpx",
    ]
    assert "3 day files" in envelope["message"]


def test_exported_days_sum_to_the_track_length(capsys, tmp_path, multi_day_gpx):
    _, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "60,120",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    data = envelope["data"]
    total = sum(day["exported_distance_km"] for day in data["days"])
    assert total == pytest.approx(data["track_length_km"], rel=0.001)


def test_export_days_rejects_a_boundary_past_the_track(capsys, tmp_path, single_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(single_day_gpx),
        "--boundaries-km",
        "5000",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    assert code == EXIT_INPUT_ERROR
    assert "past the track length" in envelope["message"]


def test_export_days_rejects_unsorted_boundaries(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "120,60",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    assert code == EXIT_INPUT_ERROR
    assert "strictly increasing" in envelope["message"]


def test_export_days_rejects_nonnumeric_boundaries(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "sixty",
        "--out-dir",
        str(tmp_path / "exports"),
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


def test_export_days_reports_an_unwritable_target_as_json(capsys, tmp_path, single_day_gpx):
    """An I/O failure must not escape as a traceback and print no JSON."""
    read_only = tmp_path / "ro"
    read_only.mkdir()
    read_only.chmod(0o500)
    try:
        code, envelope = _run(
            capsys,
            "export-days",
            str(single_day_gpx),
            "--boundaries-km",
            "10",
            "--out-dir",
            str(read_only / "sub"),
        )
        assert code == EXIT_INPUT_ERROR
        assert _issue_codes(envelope) == {"io_error"}
    finally:
        read_only.chmod(0o700)


# --- validate-plan -----------------------------------------------------------


def test_validate_plan_passes_a_sound_plan(capsys, tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_OK
    assert envelope["status"] in ("ok", "warning")
    assert "checks passed" in envelope["message"]


def test_validate_plan_reports_every_check_in_data(capsys, tmp_path):
    """The full report stays available; only what needs attention is an issue."""
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))
    codes = {check["code"] for check in envelope["data"]["checks"]}
    assert "explicit_start_times" in codes
    assert len(envelope["data"]["checks"]) > len(envelope["issues"])


def test_validate_plan_data_does_not_carry_a_second_status(capsys, tmp_path):
    """Two status fields in two vocabularies would be free to disagree."""
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))
    assert "status" not in envelope["data"]


def test_validate_plan_exits_nonzero_when_checks_fail(capsys, tmp_path):
    plan = Plan(
        title="Test",
        request=TripRequest(title="Test", track="t.gpx", default_start_time=time(9, 0)),
        days=[DayPlan(day=1, start_km=0, end_km=60, distance_km=60)],
    )
    path = tmp_path / "plan.json"
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    assert _issue(envelope, "explicit_start_times")["severity"] == "error"


def test_validate_plan_reports_a_malformed_plan_as_an_input_error(capsys, tmp_path):
    """A plan that will not parse is a bad call, not a failed check."""
    path = tmp_path / "plan.json"
    path.write_text('{"title": "incomplete"}', encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    assert "request" in envelope["message"]


def test_validate_plan_missing_file_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(capsys, "validate-plan", str(tmp_path / "absent.json"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


# --- new-run -----------------------------------------------------------------


def test_new_run_creates_a_directory(capsys, tmp_path, example_request_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "new-run",
        "--slug",
        "velo-dunajec",
        "--request",
        str(example_request_path),
        "--track",
        str(multi_day_gpx),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_OK
    assert envelope["data"]["run_id"].endswith("-velo-dunajec")
    assert (tmp_path / "runs" / envelope["data"]["run_id"] / "manifest.json").is_file()
    assert "Created run" in envelope["message"]


def test_new_run_missing_input_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(
        capsys,
        "new-run",
        "--slug",
        "x",
        "--track",
        str(tmp_path / "absent.gpx"),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


# --- parser-level behaviour --------------------------------------------------


def test_unknown_subcommand_is_reported_as_json(capsys):
    code, envelope = _run_exiting(capsys, "not-a-command")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_no_subcommand_is_reported_as_json(capsys):
    code, envelope = _run_exiting(capsys)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_version_flag_exits_cleanly():
    """--version and --help are argparse's own output, not tool responses."""
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
