"""Tests for run directories."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from gpx_to_trip.runs import RunClosedError, close_run, create_run, open_run, slug_for_track


def test_create_run_makes_the_standard_layout(tmp_path):
    run = create_run("velo-dunajec", runs_dir=tmp_path)
    assert run.path.is_dir()
    assert run.input_dir.is_dir()
    assert run.exports_dir.is_dir()
    assert run.workers_dir.is_dir()
    assert run.manifest_path.is_file()


def test_a_new_run_has_plans_for_the_agents_day_judgements(tmp_path):
    # A recorded run: SKILL step 7 sends the judgement to plans/ before any
    # tool has written there, and the directory did not exist.
    run = create_run("velo-dunajec", runs_dir=tmp_path)
    assert (run.path / "plans").is_dir()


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


def test_a_document_is_replaced_whole_or_left_as_it_was(tmp_path, monkeypatch):
    """Whoever reads a run while it is planned never finds part of a document."""
    run = create_run("trip", runs_dir=tmp_path)
    target = run.write_json("a.json", {"n": 1})
    taking_the_name = os.replace
    held = []

    def replace(temporary, name):
        held.append((json.loads(target.read_text()), json.loads(Path(temporary).read_text())))
        taking_the_name(temporary, name)

    monkeypatch.setattr("gpx_to_trip.runs.os.replace", replace)
    run.write_json("a.json", {"n": 2})
    assert held == [({"n": 1}, {"n": 2})]

    def refuse(temporary, name):
        raise OSError("no room")

    monkeypatch.setattr("gpx_to_trip.runs.os.replace", refuse)
    with pytest.raises(OSError, match="no room"):
        run.write_json("a.json", {"n": 3})
    assert json.loads(target.read_text()) == {"n": 2}
    assert [p.name for p in run.path.iterdir() if p.name.endswith(".tmp")] == []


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


def test_a_runs_files_are_listed_when_it_is_closed_and_not_before(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    run.write_json("route-summary.json", {"distance_km": 1.0})
    run.write_document("places", {}, directory="places")
    assert json.loads(run.manifest_path.read_text(encoding="utf-8"))["artifacts"] == []

    manifest = close_run(run, status="complete")

    assert manifest["status"] == "complete"
    assert "places/places-001.json" in manifest["artifacts"]
    assert "route-summary.json" in manifest["artifacts"]
    assert "manifest.json" in manifest["artifacts"]


# --- a document is named by the run, not by the tool (D-43, D-44, D-45, D-47) ----


def test_a_document_is_numbered_per_call_and_a_second_call_destroys_nothing(tmp_path):
    """The naming policy: a number is another call, never a correction."""
    run = create_run("naming", runs_dir=tmp_path)

    first = run.write_document(
        "areas",
        {"windows": 2},
        directory="plans",
        discriminator="cafe",
        parameters={"core_factor": 2.0},
    )
    second = run.write_document(
        "areas",
        {"windows": 5},
        directory="plans",
        discriminator="cafe",
        parameters={"core_factor": 3.0},
    )

    assert first.relative == "plans/areas-cafe-001.json"
    assert second.relative == "plans/areas-cafe-002.json"
    assert json.loads(first.path.read_text(encoding="utf-8"))["windows"] == 2
    # A different discriminator is its own series, not the next number.
    other = run.write_document("areas", {"windows": 1}, directory="plans", discriminator="water")
    assert other.relative == "plans/areas-water-001.json"


def test_the_run_carries_a_row_per_document(tmp_path):
    """With the parameters out of the name, the row is what answers which call."""
    run = create_run("rows", runs_dir=tmp_path)
    bins = run.write_document("route-bins", {"bins": []}, directory="places")

    areas = run.write_document(
        "areas",
        {"windows": 2},
        directory="plans",
        discriminator="cafe",
        parameters={"core_factor": 2.0, "allowance_min": 60.0, "look_min": 10.0},
        derived_from=[bins.path],
        now=datetime(2026, 11, 10, 9, 0, tzinfo=UTC),
    )

    row = run.latest_document("areas", "cafe")
    assert row == areas.row
    assert row["path"] == "plans/areas-cafe-001.json"
    assert row["parameters"]["core_factor"] == 2.0
    assert row["derived_from"] == ["places/route-bins-001.json"]
    assert row["written_at"] == "2026-11-10T09:00:00+00:00"
    assert row["numbering"] == "call"
    # Both documents are listed, and the kinds are data in the rows.
    assert [entry["kind"] for entry in run.documents()] == ["route-bins", "areas"]


def test_a_write_appends_one_line_and_leaves_the_manifest_unchanged(tmp_path):
    """D-45: the manifest describes the run; the rows are a log beside it."""
    run = create_run("log", runs_dir=tmp_path)
    manifest = run.manifest_path.read_bytes()

    first = run.write_document("places", {"places": []}, directory="places")
    lines = (run.path / "documents.jsonl").read_text(encoding="utf-8").splitlines()
    second = run.write_document("places", {"places": [1]}, directory="places")
    after = (run.path / "documents.jsonl").read_text(encoding="utf-8").splitlines()

    assert run.manifest_path.read_bytes() == manifest
    assert "documents" not in json.loads(manifest)
    assert [json.loads(line) for line in after] == [first.row, second.row]
    assert after[: len(lines)] == lines


def _old_shape(run, rows: list[dict]) -> None:
    """``run``'s rows moved into its manifest, as a run before 0.96.0 holds them."""
    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    run.manifest_path.write_text(json.dumps({**manifest, "documents": rows}), encoding="utf-8")
    (run.path / "documents.jsonl").unlink(missing_ok=True)


def test_a_run_holding_its_rows_in_the_manifest_reads_as_one_holding_them_in_the_log(tmp_path):
    """The one place the old shape is read: a closed run before 0.96.0 (D-45)."""
    run = create_run("new", runs_dir=tmp_path)
    run.write_document("places", {}, directory="places")
    run.write_document("areas", {"windows": 1}, directory="plans", discriminator="cafe")
    run.write_document("areas", {"windows": 2}, directory="plans", discriminator="cafe")
    rows = run.documents()
    old = create_run("old", runs_dir=tmp_path)
    for relative in ("places/places-001.json", "plans/areas-cafe-001.json"):
        old.write_json(relative, {})
    old.write_json("plans/areas-cafe-002.json", {})
    _old_shape(old, rows)

    assert old.documents() == rows
    assert old.documents("areas", "cafe") == run.documents("areas", "cafe")
    assert old.latest_document("areas", "cafe") == run.latest_document("areas", "cafe")
    # A copy of it written into again (a trial's state, open_copy.py) keeps every row.
    written = old.write_document("areas", {"windows": 3}, directory="plans", discriminator="cafe")
    assert old.documents() == [*rows, written.row]
    assert old.latest_document("areas", "cafe") == written.row


def test_a_revision_supersedes_and_a_number_does_not(tmp_path):
    """D-44: two punctuations, two meanings."""
    run = create_run("revisions", runs_dir=tmp_path)

    first = run.write_revision("report", text="draft", directory=".", suffix=".md")
    second = run.write_revision("report", text="corrected", directory=".", suffix=".md")

    assert (first.relative, second.relative) == ("report-v1.md", "report-v2.md")
    assert second.row["supersedes"] == "report-v1.md"
    assert "supersedes" not in first.row
    assert (
        run.write_document("schedule", {"day": 1}, directory="days").row.get("supersedes") is None
    )


def test_a_revision_equal_to_the_current_one_is_not_written(tmp_path):
    """D-44: a recorded run re-proposed one proposal three times, each a version."""
    run = create_run("unchanged", runs_dir=tmp_path)
    request = run.write_revision("request-record", {"r": 1}, directory="input")
    first = run.write_revision(
        "stages",
        {"version": 1, "created_at": "09:00", "days": [1]},
        directory="stages",
        derived_from=[request.relative],
    )

    again = run.write_revision(
        "stages",
        {"version": 2, "created_at": "09:05", "days": [1]},
        directory="stages",
        derived_from=[request.relative],
    )

    assert first.written and not again.written
    assert (again.relative, again.number) == ("stages/stages-v1.json", 1)
    assert again.stated == "Unchanged: stages/stages-v1.json is current, so nothing was written"
    assert not (run.path / "stages" / "stages-v2.json").exists()
    assert [row["path"] for row in run.documents("stages")] == ["stages/stages-v1.json"]


def test_a_revision_is_written_when_its_content_or_its_inputs_moved(tmp_path):
    """Equal content over a newer request is written: the row names what it answers."""
    run = create_run("moved", runs_dir=tmp_path)
    v1 = run.write_revision("request-record", {"r": 1}, directory="input")
    run.write_revision("ranking", {"top": ["a"]}, directory="places", derived_from=[v1.relative])
    v2 = run.write_revision("request-record", {"r": 2}, directory="input")

    over_new_inputs = run.write_revision(
        "ranking", {"top": ["a"]}, directory="places", derived_from=[v2.relative]
    )
    changed = run.write_revision(
        "ranking", {"top": ["b"]}, directory="places", derived_from=[v2.relative]
    )
    text = run.write_revision("report", text="draft", directory=".", suffix=".md")
    same_text = run.write_revision("report", text="draft", directory=".", suffix=".md")

    assert over_new_inputs.written and over_new_inputs.number == 2
    assert over_new_inputs.row["derived_from"] == ["input/request-record-v2.json"]
    assert changed.written and changed.number == 3
    assert text.written and not same_text.written


def test_a_chained_revision_compares_its_inputs_less_the_version_it_revises(tmp_path):
    """Stop candidates name their predecessor, so that input is never equal."""
    run = create_run("chained", runs_dir=tmp_path)
    request = run.write_revision("request-record", {"r": 1}, directory="input")
    first = run.write_revision(
        "stop-candidates", {"c": []}, directory="stops", derived_from=[request.relative]
    )
    second = run.write_revision(
        "stop-candidates",
        {"c": [1]},
        directory="stops",
        derived_from=[request.relative, first.relative],
    )

    again = run.write_revision(
        "stop-candidates",
        {"c": [1]},
        directory="stops",
        derived_from=[request.relative, second.relative],
    )

    assert not again.written and again.number == 2


def test_derived_from_outside_the_run_is_refused(tmp_path):
    """A run names its own documents only (D-06d)."""
    run = create_run("provenance", runs_dir=tmp_path)
    outside = tmp_path / "elsewhere.json"
    outside.write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError, match="not inside this run"):
        run.write_document("areas", {"a": 1}, directory="plans", derived_from=[outside])


def test_a_closed_run_refuses_a_write(tmp_path):
    """D-47: refused at the write, not found by an audit afterwards."""
    run = create_run("immutable", runs_dir=tmp_path)
    run.write_document("schedule", {"day": 1}, directory="days")
    close_run(run, "complete")

    with pytest.raises(RunClosedError, match="complete"):
        run.write_document("schedule", {"day": 2}, directory="days")
    with pytest.raises(RunClosedError):
        run.write_text("notes/extra.md", "after the fact")
    with pytest.raises(RunClosedError):
        run.write_json("days/schedule-002.json", {"day": 2})
    # And the first document is still as it was written.
    assert json.loads((run.path / "days" / "schedule-001.json").read_text(encoding="utf-8")) == {
        "day": 1
    }


def test_a_document_written_without_a_row_still_cannot_be_overwritten(tmp_path):
    """The number is counted off the files, the way plan versions are."""
    run = create_run("counting", runs_dir=tmp_path)
    run.write_json("plans/areas-cafe-001.json", {"windows": 1})

    assert run.write_document(
        "areas", {"windows": 2}, directory="plans", discriminator="cafe"
    ).relative == ("plans/areas-cafe-002.json")


def test_a_document_is_read_by_its_run_path_and_an_unreadable_one_is_none(tmp_path):
    run = create_run("velo-dunajec", runs_dir=tmp_path)
    run.write_json("route/profile-x.json", {"length_km": 1.5})
    (run.path / "route" / "broken.json").write_text("{", encoding="utf-8")

    assert run.read_json("route/profile-x.json") == {"length_km": 1.5}
    assert run.read_json("route/broken.json") is None
    assert run.read_json("route/missing.json") is None
