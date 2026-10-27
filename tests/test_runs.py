"""Tests for run directories."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from gpx_to_trip.runs import create_run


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


def test_update_manifest_lists_artifacts(tmp_path):
    run = create_run("test", runs_dir=tmp_path)
    run.write_json("route-summary.json", {"distance_km": 1.0})
    run.update_manifest(status="complete")

    manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "complete"
    assert "route-summary.json" in manifest["artifacts"]
    assert "manifest.json" in manifest["artifacts"]
