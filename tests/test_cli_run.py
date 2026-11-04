"""Tests for new-run, append-note, close-run and the run event log."""

from __future__ import annotations

import json
from pathlib import Path

from cli_helpers import _events, _issue_codes, _new_run, _run, _run_exiting, _sound_plan

from gpx_to_trip.result import EXIT_INPUT_ERROR, EXIT_OK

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


def test_new_run_names_the_run_after_the_track(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "new-run",
        "--track",
        str(multi_day_gpx),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_OK
    assert envelope["data"]["run_id"].endswith("-multi-day")


def test_new_run_without_a_track_needs_a_slug(capsys, tmp_path):
    code, envelope = _run(capsys, "new-run", "--runs-dir", str(tmp_path / "runs"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


# --- the run event log -------------------------------------------------------


def test_new_run_records_its_own_creation(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    events = _events(run_path)
    assert [event["command"] for event in events] == ["new-run"]


def test_a_call_is_recorded_with_its_arguments_and_cost(capsys, tmp_path, multi_day_gpx):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx), "--run", run_path)
    assert code == EXIT_OK

    event = _events(run_path)[-1]
    assert event["kind"] == "tool_call"
    assert event["command"] == "inspect-route"
    assert event["status"] == envelope["status"]
    assert event["exit_code"] == EXIT_OK
    assert event["duration_ms"] >= 0
    assert event["response_bytes"] > 0
    assert event["args"]["gpx"] == str(multi_day_gpx)
    assert "run" not in event["args"]


def test_a_failed_call_is_recorded_too(capsys, tmp_path):
    """The calls worth reviewing afterwards are the ones that did not work."""
    run_path = _new_run(capsys, tmp_path)
    code, _ = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"), "--run", run_path)
    assert code == EXIT_INPUT_ERROR

    event = _events(run_path)[-1]
    assert event["status"] == "error"
    assert event["issue_codes"]


def test_validation_is_recorded_with_the_checks_that_failed(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    run_path = _new_run(capsys, tmp_path / "runs")
    _run(capsys, "validate-plan", str(plan_path), "--run", run_path)

    event = _events(run_path)[-1]
    assert event["command"] == "validate-plan"
    assert isinstance(event["issue_codes"], list)


def test_a_call_without_a_run_is_simply_unrecorded(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    assert code == EXIT_OK
    assert "run_log_unwritable" not in _issue_codes(envelope)


def test_an_unwritable_log_warns_but_keeps_the_result(capsys, tmp_path, multi_day_gpx):
    """A mistyped --run must be visible, but must not discard a usable result."""
    code, envelope = _run(
        capsys, "inspect-route", str(multi_day_gpx), "--run", str(tmp_path / "absent-run")
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "run_log_unwritable" in _issue_codes(envelope)
    assert envelope["data"]["distance_km"] > 0


# --- append-note and close-run -----------------------------------------------


def test_a_note_is_written_and_recorded(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "append-note",
        "--run",
        run_path,
        "--phase",
        "stages",
        "--text",
        "Rejected a 110 km day 2: the climb pushes it past the limit.",
    )
    assert code == EXIT_OK
    notes = (Path(run_path) / "notes.md").read_text(encoding="utf-8")
    assert "Rejected a 110 km day 2" in notes
    assert envelope["data"]["phase"] == "stages"

    kinds = [event["kind"] for event in _events(run_path)]
    assert "note" in kinds


def test_every_procedure_step_that_produces_notes_has_a_phase(capsys, tmp_path):
    """A step whose phase is missing has nowhere to record what it found."""
    run_path = _new_run(capsys, tmp_path)
    for phase in ("request", "route", "discovery", "stages", "research", "schedule"):
        code, envelope = _run(
            capsys, "append-note", "--run", run_path, "--phase", phase, "--text", f"On {phase}."
        )
        assert code == EXIT_OK
        assert envelope["data"]["phase"] == phase


def test_a_lesson_note_says_it_is_not_yet_promoted(capsys, tmp_path):
    """A lesson that should change how planning works needs a person to promote it."""
    run_path = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "append-note",
        "--run",
        run_path,
        "--phase",
        "lesson",
        "--text",
        "Each day was sound but the trip as a whole had no rest after the climb.",
    )
    assert "lesson_not_yet_promoted" in _issue_codes(envelope)


def test_an_unknown_note_phase_is_rejected(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run_exiting(
        capsys, "append-note", "--run", run_path, "--phase", "whatever", "--text", "x"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_a_note_needs_a_real_run(capsys, tmp_path):
    code, envelope = _run(
        capsys, "append-note", "--run", str(tmp_path), "--phase", "route", "--text", "x"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_closing_a_run_marks_the_manifest(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "close-run", "--run", run_path, "--status", "complete")
    assert code == EXIT_OK
    assert envelope["data"]["status"] == "complete"

    manifest = json.loads((Path(run_path) / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "complete"
    assert manifest["closed_at"]
