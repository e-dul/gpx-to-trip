"""Tests for run directories."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from gpx_to_trip.runs import close_run, create_run, open_run, slug_for_track


def test_create_run_makes_the_standard_layout(tmp_path):
    run = create_run("velo-dunajec", runs_dir=tmp_path)
    assert run.path.is_dir()
    assert run.input_dir.is_dir()
    assert run.exports_dir.is_dir()
    assert run.workers_dir.is_dir()
    assert run.manifest_path.is_file()


def test_run_id_combines_timestamp_and_slug(tmp_path):
    run = create_run(
        "Velo Dunajec!", runs_dir=tmp_path, now=datetime(2026, 10, 27, 8, 30, tzinfo=UTC)
    )
    assert run.run_id == "20261027T083000Z-velo-dunajec"


def test_slug_falls_back_when_it_has_no_usable_characters(tmp_path):
    run = create_run("!!!", runs_dir=tmp_path)
    assert run.run_id.endswith("-run")


def test_inputs_are_copied_not_referenced(tmp_path, example_request_path, multi_day_gpx):
    """A run must stay reproducible if the original inputs are later changed."""
    run = create_run(
        "test",
        runs_dir=tmp_path,
        request_path=example_request_path,
        track_path=multi_day_gpx,
    )
    copied_request = run.input_dir / example_request_path.name
    copied_track = run.input_dir / multi_day_gpx.name
    assert copied_request.is_file()
    assert copied_track.is_file()
    assert copied_request.read_text(encoding="utf-8") == example_request_path.read_text(
        encoding="utf-8"
    )


def test_manifest_records_inputs_and_version(tmp_path, example_request_path):
    run = create_run("test", runs_dir=tmp_path, request_path=example_request_path)
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    assert manifest["run_id"] == run.run_id
    assert manifest["inputs"]["request"] == "input/request.json"
    assert "tool_version" in manifest
    assert "created_at" in manifest


def test_manifest_records_the_code_that_produced_the_run(tmp_path):
    run = create_run("test", runs_dir=tmp_path, source_commit="3db6a38", source_dirty=True)
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    assert manifest["source_commit"] == "3db6a38"
    assert manifest["source_dirty"] is True


def test_an_unknown_source_commit_is_null_not_absent(tmp_path):
    """A run from a deployed package has no commit, and says so (D-04)."""
    run = create_run("test", runs_dir=tmp_path)
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    assert manifest["source_commit"] is None
    assert manifest["source_dirty"] is None
    assert manifest["tool_version"]


def test_missing_input_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        create_run("test", runs_dir=tmp_path, track_path=tmp_path / "absent.gpx")


def test_existing_run_directory_is_not_overwritten(tmp_path):
    now = datetime(2026, 10, 27, 8, 30, tzinfo=UTC)
    create_run("test", runs_dir=tmp_path, now=now)
    with pytest.raises(FileExistsError):
        create_run("test", runs_dir=tmp_path, now=now)


def test_write_json_and_text_land_in_the_run(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    json_path = run.write_json("route-summary.json", {"distance_km": 181.2})
    text_path = run.write_text("notes.md", "# Notes\n")
    assert json.loads(json_path.read_text(encoding="utf-8"))["distance_km"] == 181.2
    assert text_path.read_text(encoding="utf-8") == "# Notes\n"


def test_write_json_creates_nested_directories(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    path = run.write_json("workers/attractions/result.json", {"candidates": []})
    assert path.is_file()


def test_a_new_run_is_in_progress(tmp_path):
    """With one trip planned at a time, the status is what marks current work."""
    run = create_run("test", runs_dir=tmp_path)
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "in_progress"
    assert "closed_at" not in manifest


def test_slug_comes_from_the_track_filename():
    assert slug_for_track("example/Velo Dunajec.gpx") == "velo-dunajec"


def test_events_are_appended_in_order(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    run.append_event("tool_call", command="inspect-route", duration_ms=12.0)
    run.append_event("tool_call", command="evaluate-day", duration_ms=8.0)

    events = run.events()
    assert [event["seq"] for event in events] == [1, 2]
    assert [event["command"] for event in events] == ["inspect-route", "evaluate-day"]
    assert all(event["kind"] == "tool_call" for event in events)
    assert all(event["ts"] for event in events)


def test_sequence_numbers_continue_across_processes(tmp_path):
    """Each tool call is a separate process, so the sequence comes from the file."""
    run = create_run("test", runs_dir=tmp_path)
    run.append_event("tool_call", command="inspect-route")
    reopened = open_run(run.path)
    event = reopened.append_event("tool_call", command="validate-plan")
    assert event["seq"] == 2


def test_a_note_lands_in_notes_and_in_the_event_log(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    run.append_note("stages", "Rejected a 110 km day 2: the climb pushes it past the limit.")

    notes = run.notes_path.read_text(encoding="utf-8")
    assert "Rejected a 110 km day 2" in notes
    assert "## " in notes
    assert "stages" in notes

    event = run.events()[-1]
    assert event["kind"] == "note"
    assert event["phase"] == "stages"
    assert "Rejected a 110 km day 2" in event["summary"]


def test_notes_say_they_are_not_the_source_of_truth(tmp_path):
    """Notes must not become state the deterministic checks cannot see."""
    run = create_run("test", runs_dir=tmp_path)
    run.append_note("research", "Checked two tourism boards.")
    assert "not the source of truth" in run.notes_path.read_text(encoding="utf-8")


def test_notes_are_appended_not_rewritten(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    run.append_note("stages", "First thought.")
    run.append_note("stages", "Changed my mind.")
    notes = run.notes_path.read_text(encoding="utf-8")
    assert "First thought." in notes
    assert notes.index("First thought.") < notes.index("Changed my mind.")


def test_closing_a_run_records_the_outcome(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    manifest = close_run(run, "abandoned")
    assert manifest["status"] == "abandoned"
    assert manifest["closed_at"]
    event = run.events()[-1]
    assert event["kind"] == "run_closed"
    assert event["status"] == "abandoned"


def test_opening_something_that_is_not_a_run_fails(tmp_path):
    (tmp_path / "not-a-run").mkdir()
    with pytest.raises(FileNotFoundError):
        open_run(tmp_path / "not-a-run")


def test_update_manifest_lists_artifacts(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    run.write_json("route-summary.json", {"distance_km": 1.0})
    run.update_manifest(status="complete")

    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "complete"
    assert "route-summary.json" in manifest["artifacts"]
    assert "manifest.json" in manifest["artifacts"]
