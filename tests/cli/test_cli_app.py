"""Tests for the response envelope and the parser itself.

Every subcommand prints one JSON object on stdout in the shape
:class:`gpx_to_trip.types.result.Result` defines, with an exit code that
distinguishes success, a bad call, and checks that ran and failed. These are
the parts of that contract that belong to no single subcommand; the rest are
in the ``test_cli_*`` module for the command group they exercise.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest
from helpers.cli_helpers import _events, _issue_codes, _new_run, _run, _run_exiting

from gpx_to_trip.cli import main
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK

# --- The envelope itself -----------------------------------------------------


def test_every_response_has_the_same_top_level_shape(capsys, single_day_gpx, tmp_path, scratch_run):
    """One shape whatever the command, so a caller reads the outcome one way."""
    calls = (
        ("inspect-route", str(single_day_gpx)),
        ("propose-stages", "--run", scratch_run),
        (
            "export-days",
            str(single_day_gpx),
            "--boundaries-km",
            "10",
            "--run",
            scratch_run,
        ),
        ("new-run", "--slug", "x", "--runs-dir", str(tmp_path / "runs")),
    )
    for argv in calls:
        _, envelope = _run(capsys, *argv)
        assert set(envelope) == {"status", "command", "run_id", "message", "data", "issues"}
        assert envelope["status"] in ("ok", "warning", "error")
        assert envelope["command"] == argv[0]
        assert envelope["message"]
        assert isinstance(envelope["issues"], list)


def test_error_responses_use_the_same_shape(capsys, tmp_path):
    _, envelope = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"))
    assert set(envelope) == {"status", "command", "run_id", "message", "data", "issues"}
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


def test_usage_errors_name_the_command_the_way_a_result_does(capsys, scratch_run):
    """A caller reading `command` sees one vocabulary whatever the outcome."""
    _, failed = _run_exiting(capsys, "propose-stages", "--bins")
    _, answered = _run(capsys, "propose-stages", "--run", scratch_run)
    assert failed["command"] == "propose-stages"
    assert answered["command"] == "propose-stages"


def test_an_unrecognized_flag_names_the_subcommand(capsys, single_day_gpx):
    """Argparse rejects it at the top level, after the subcommand is known (D-02)."""
    code, envelope = _run_exiting(capsys, "inspect-route", str(single_day_gpx), "--bogus", "1")
    assert code == 1
    assert envelope["command"] == "inspect-route"
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--bogus" in envelope["message"]


def test_a_response_names_the_run_the_call_was_recorded_in(capsys, tmp_path, single_day_gpx):
    """D-46: the run id is the identity; --run stays a path.

    Done-when's *every consumer names the artifact it read* is otherwise
    checkable only by a reader who already knows which run the path is in.
    """
    run = _new_run(capsys, tmp_path)
    run_id = Path(run).name

    _, created = _run(capsys, "new-run", "--slug", "second", "--runs-dir", str(tmp_path))
    _, recorded = _run(capsys, "inspect-route", str(single_day_gpx), "--run", run)
    _, unrecorded = _run(capsys, "inspect-route", str(single_day_gpx))

    # Read from the manifest, not from the path the caller typed.
    assert recorded["run_id"] == run_id
    assert recorded["run_id"] != run
    # new-run names the run it just made.
    assert created["run_id"] == Path(created["data"]["path"]).name
    # A call that named no run says so, rather than leaving the key out.
    assert unrecorded["run_id"] is None


def test_a_failed_call_still_names_its_run(capsys, tmp_path):
    """The failures are the responses most worth placing in a run."""
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert envelope["data"] is None
    assert envelope["run_id"] == Path(run).name


def test_a_run_that_is_not_a_run_names_none(capsys, tmp_path, single_day_gpx):
    """A guessed id would be worse than none: the call already reports the fault."""
    _, envelope = _run(capsys, "inspect-route", str(single_day_gpx), "--run", str(tmp_path))

    assert envelope["run_id"] is None
    assert "run_log_unwritable" in _issue_codes(envelope)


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


# --- the projection over a response ------------------------------------------


def test_field_narrows_data_and_keeps_the_envelope(capsys, single_day_gpx, scratch_run):
    """The five keys stay; only `data` is narrowed (D-02e)."""
    _, envelope = _run(
        capsys,
        "inspect-route",
        str(single_day_gpx),
        "--field",
        "distance_km",
        "--field",
        "ascent_m",
        "--run",
        scratch_run,
    )
    assert set(envelope) == {"status", "command", "run_id", "message", "data", "issues"}
    assert set(envelope["data"]) == {"distance_km", "ascent_m"}
    assert envelope["status"] == "ok"
    assert envelope["message"]


def test_field_is_available_on_every_subcommand(capsys, single_day_gpx, tmp_path):
    """It is a property of the envelope, so no command declares or forgets it."""
    _, listed = _run(capsys, "inspect-route", str(single_day_gpx), "--field", "distance_km")
    assert set(listed["data"]) == {"distance_km"}
    _, run = _run(
        capsys,
        "new-run",
        "--slug",
        "x",
        "--runs-dir",
        str(tmp_path / "runs"),
        "--field",
        "path",
    )
    assert set(run["data"]) == {"path"}


def test_field_reads_a_nested_path_and_a_list_index(capsys, single_day_gpx, scratch_run):
    _, envelope = _run(
        capsys,
        "inspect-route",
        str(single_day_gpx),
        "--field",
        "segment_point_counts.0",
        "--field",
        "start.lat",
        "--run",
        scratch_run,
    )
    assert isinstance(envelope["data"]["segment_point_counts.0"], int)
    assert isinstance(envelope["data"]["start.lat"], float)


def test_an_unresolved_field_is_an_error_and_not_a_silent_null(capsys, single_day_gpx, scratch_run):
    """A mistyped path must not read as a figure the response does not carry."""
    for path in (
        "distance_kilometres",
        "segment_point_counts.99",
        "segment_point_counts.x",
        "name.first",
    ):
        code, envelope = _run(
            capsys, "inspect-route", str(single_day_gpx), "--field", path, "--run", scratch_run
        )
        assert code == EXIT_INPUT_ERROR, path
        assert envelope["status"] == "error", path
        assert "field_unknown" in _issue_codes(envelope), path
        assert envelope["data"] is None, path


def test_the_event_records_what_the_caller_got(capsys, single_day_gpx, scratch_run):
    """A recorded run logged 56 --field calls ok, the refused ones among them (D-02e)."""
    plain_code, plain = _run(capsys, "inspect-route", str(single_day_gpx), "--run", scratch_run)
    code, _ = _run(
        capsys, "inspect-route", str(single_day_gpx), "--field", "kilometres", "--run", scratch_run
    )
    assert code == EXIT_INPUT_ERROR

    events = [
        json.loads(line)
        for line in (Path(scratch_run) / "events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    clean, refused = [e for e in events if e.get("command") == "inspect-route"]
    assert (clean["status"], clean["exit_code"]) == (plain["status"], plain_code)
    assert (refused["status"], refused["exit_code"]) == ("error", EXIT_INPUT_ERROR)
    assert "field_unknown" in refused["issue_codes"]
    # The path refused, which the codes alone do not say; none on a clean call.
    assert refused["refused_path"] == "kilometres"
    assert "refused_path" not in clean
    # The call's own message and size, not the refusal's.
    assert refused["message"] == clean["message"]
    assert refused["response_bytes"] == clean["response_bytes"]


def test_an_unresolved_field_keeps_what_the_call_did(capsys, single_day_gpx, tmp_path):
    """A call that wrote says so: one run re-ran each write it read as failed."""
    plain = _run(capsys, "inspect-route", str(single_day_gpx))[1]
    _, envelope = _run(capsys, "inspect-route", str(single_day_gpx), "--field", "kilometres")

    assert plain["message"] in envelope["message"]
    assert _issue_codes(envelope) == _issue_codes(plain) | {"field_unknown"}

    runs = tmp_path / "runs"
    _, made = _run(capsys, "new-run", "--slug", "x", "--runs-dir", str(runs), "--field", "run_path")
    assert made["status"] == "error"
    assert "The call itself ran (ok)" in made["message"]
    assert len(list(runs.iterdir())) == 1


def test_a_field_naming_the_envelope_says_where_it_is(capsys, single_day_gpx):
    """`--field message` asked for what every response already prints."""
    _, envelope = _run(capsys, "inspect-route", str(single_day_gpx), "--field", "message")
    (unknown,) = [i for i in envelope["issues"] if i["code"] == "field_unknown"]
    assert "'message' is in every response's envelope" in unknown["message"]
    assert unknown["detail"] == {"path": "message"}

    _, deeper = _run(capsys, "inspect-route", str(single_day_gpx), "--field", "start.message")
    (unknown,) = [i for i in deeper["issues"] if i["code"] == "field_unknown"]
    assert "envelope" not in unknown["message"]


def test_a_field_on_a_refused_call_keeps_the_refusal(capsys, tmp_path):
    """`query-ranking --field ...` on a closed run read "check the field path"."""
    plain = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"))
    code, envelope = _run(
        capsys, "inspect-route", str(tmp_path / "absent.gpx"), "--field", "distance_km"
    )

    assert (code, envelope) == plain
    assert "field_unknown" not in _issue_codes(envelope)


def test_the_projection_does_not_change_what_the_run_records(capsys, tmp_path, single_day_gpx):
    """A view is read-only: the run holds the call, not one reader's choice."""
    run = _new_run(capsys, tmp_path)
    call = ("inspect-route", str(single_day_gpx), "--run", run)
    _run(capsys, *call)
    _run(capsys, *call, "--field", "distance_km")

    full, projected = _events(run)[-2:]
    assert projected["command"] == full["command"] == "inspect-route"
    assert projected["status"] == full["status"]
    assert projected["issue_codes"] == full["issue_codes"]
    assert projected["response_bytes"] == full["response_bytes"]


def test_a_refusal_a_handler_raises_becomes_the_input_error_it_carries():
    """A handler may raise ``Refusal`` rather than return the ``Result``; the dispatcher builds it."""
    from gpx_to_trip.cli.app import _dispatch
    from gpx_to_trip.types.result import Refusal

    def handler(args):
        raise Refusal("places_unreadable", "Could not read the pass.", {"path": "places/x.json"})

    result = _dispatch(argparse.Namespace(command="rank-candidates", handler=handler))

    assert result.command == "rank-candidates"
    assert result.exit_code == EXIT_INPUT_ERROR
    (issue,) = result.issues
    assert (issue.code, issue.message) == ("places_unreadable", "Could not read the pass.")
    assert issue.detail == {"path": "places/x.json"}
