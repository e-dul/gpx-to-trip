"""Tests for the response envelope and the parser itself.

Every subcommand prints one JSON object on stdout in the shape
:class:`gpx_to_trip.result.Result` defines, with an exit code that
distinguishes success, a bad call, and checks that ran and failed. These are
the parts of that contract that belong to no single subcommand; the rest are
in the ``test_cli_*`` module for the command group they exercise.
"""

from __future__ import annotations

import pytest
from cli_helpers import _issue_codes, _run, _run_exiting

from gpx_to_trip.cli import main
from gpx_to_trip.result import EXIT_INPUT_ERROR, EXIT_OK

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
    assert _issue_codes(envelope) == {"no_point_times", "profile_detail_not_persisted"}


# --- parser-level behaviour --------------------------------------------------


def test_unknown_subcommand_is_reported_as_json(capsys):
    code, envelope = _run_exiting(capsys, "not-a-command")
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_usage_errors_name_the_command_the_way_a_result_does(capsys):
    """A caller reading `command` sees one vocabulary whatever the outcome."""
    _, failed = _run_exiting(capsys, "evaluate-day", "--distance-km", "60")
    _, succeeded = _run(capsys, "evaluate-day", "--start-time", "09:00", "--distance-km", "60")
    assert failed["command"] == "evaluate-day"
    assert succeeded["command"] == "evaluate-day"


def test_a_call_naming_no_subcommand_reports_the_program(capsys):
    """There is no subcommand to name, so the program name is the honest answer."""
    _, envelope = _run_exiting(capsys, "not-a-command")
    assert envelope["command"] == "gpx-to-trip"


def test_no_subcommand_is_reported_as_json(capsys):
    code, envelope = _run_exiting(capsys)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_version_flag_exits_cleanly():
    """--version and --help are argparse's own output, not tool responses."""
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
