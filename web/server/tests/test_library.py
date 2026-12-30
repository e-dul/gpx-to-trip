"""The runs listed, and the session found for each."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from gpx_to_trip_web.library.runs import KEPT_OPEN, Library, NotFound


@pytest.fixture
def runs(replayed_files, tmp_path) -> Path:
    """The replayed run, an older one with no transcript, one with no dialogue, a stray folder."""
    run, _ = replayed_files
    folder = tmp_path / "runs"
    shutil.copytree(run, folder / run.name)
    older = shutil.copytree(run, folder / "20200101T000000Z-older")
    _change_manifest(older, created_at="2020-01-01T00:00:00+00:00")
    (older / "dialogue.jsonl").write_text(
        '{"ts": "2020-01-01T00:00:00.000Z", "role": "rider", "text": "Hello"}\n', encoding="utf-8"
    )
    silent = shutil.copytree(run, folder / "20990101T000000Z-no-dialogue")
    (silent / "dialogue.jsonl").unlink()
    (folder / "stray").mkdir()
    return folder


def _change_manifest(run: Path, **values) -> None:
    path = run / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) | values
    path.write_text(json.dumps(manifest), encoding="utf-8")


def test_the_list_holds_the_runs_with_a_dialogue(replayed_files, runs):
    run, transcript = replayed_files
    newest, older = Library(runs, transcript.parent.parent).entries()
    assert (newest.name, newest.title, newest.problem) == (run.name, "multi-day-short", None)
    assert (older.title, older.problem) == ("older", "its transcript is not here")


def test_a_run_opens_by_its_name_and_no_other_folder_does(replayed_files, runs):
    run, transcript = replayed_files
    library = Library(runs, transcript.parent.parent)
    assert library.open(run.name).folder == runs / run.name
    assert library.open(run.name) is library.open(run.name)
    for refused in ("20200101T000000Z-older", "20990101T000000Z-no-dialogue", "stray", "../runs"):
        with pytest.raises(NotFound):
            library.open(refused)


def test_a_run_closed_since_is_listed(replayed_files, tmp_path):
    run, transcript = replayed_files
    library = Library(tmp_path / "later", transcript.parent.parent)
    assert library.entries() == []
    shutil.copytree(run, tmp_path / "later" / run.name)
    assert [entry.name for entry in library.entries()] == [run.name]


def test_a_run_kept_elsewhere_is_listed_with_its_transcript(replayed_files, tmp_path):
    run, transcript = replayed_files
    library = Library(tmp_path, tmp_path, {run: transcript})
    assert [(e.name, e.problem) for e in library.entries()] == [(run.name, None)]
    assert library.open(run.name).messages
    with pytest.raises(NotFound, match="no run in"):
        library.add(tmp_path)


def test_a_session_that_only_names_the_run_is_not_its_transcript(replayed_files, runs, tmp_path):
    run, transcript = replayed_files
    projects = tmp_path / "projects"
    (projects / "a").mkdir(parents=True)
    review = projects / "a" / "review.jsonl"
    review.write_text(f'{{"text":"a review that names {run.name}"}}\n', encoding="utf-8")
    assert Library(runs, projects).entries()[0].problem == "its transcript is not here"
    for copy in ("one", "two"):
        shutil.copy(transcript, projects / "a" / f"{copy}.jsonl")
    assert Library(runs, projects).entries()[0].problem == "several transcripts hold it"


def test_only_the_last_few_runs_are_kept_in_memory(replayed_files, tmp_path):
    run, transcript = replayed_files
    for number in range(KEPT_OPEN + 1):
        shutil.copytree(run, tmp_path / f"run-{number}")
    library = Library(tmp_path, transcript.parent.parent)
    first = library.open("run-0")
    for number in range(1, KEPT_OPEN + 1):
        library.open(f"run-{number}")
    assert library.open("run-0") is not first
