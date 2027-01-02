"""The broad answers the recordings hold are the ones their exact answers make (D-100)."""

from __future__ import annotations

import importlib.util
import json

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.places import FIRST_GROUP
from gpx_to_trip.recorded import recording_name

SPEC = importlib.util.spec_from_file_location(
    "broad_recordings", REPO_ROOT / "scripts/testing/broad_recordings.py"
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


@pytest.mark.parametrize("track", ["single-day", "multi-day-short"])
def test_the_committed_broad_answers_are_up_to_date(track):
    folder = REPO_ROOT / "tests/fixtures/recordings" / track
    names = tuple(name for name in FIRST_GROUP if name != "overnight")
    made = module.broad_recordings(REPO_ROOT / f"example/{track}.gpx", folder, names)

    assert made
    for item in made:
        held = json.loads((folder / recording_name("overpass", item["key"])).read_text("utf-8"))
        assert held == item


def test_nothing_is_written_where_an_exact_answer_is_missing(tmp_path, capsys):
    track = str(REPO_ROOT / "example/single-day.gpx")
    assert module.main([track, str(tmp_path)]) == 1
    assert not list(tmp_path.iterdir())
    assert "overnight" in capsys.readouterr().err
