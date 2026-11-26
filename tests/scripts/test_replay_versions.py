"""The two-version replay gate: a document that moved, or one only a side holds, is a difference.

The whole gate replays every scenario twice and is run by hand (testing § 6,
*Two versions*); here its comparison runs on one replay and an edited copy.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass, prefetch

_spec = importlib.util.spec_from_file_location(
    "replay_versions", REPO_ROOT / "scripts" / "testing" / "replay_versions.py"
)
replay_versions = importlib.util.module_from_spec(_spec)
sys.modules["replay_versions"] = replay_versions
_spec.loader.exec_module(replay_versions)


@pytest.fixture
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(overpass.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch, "MIN_INTERVAL_S", 0.0)


def test_a_moved_place_and_a_missing_document_are_differences(tmp_path, no_network):
    before = replay_versions.worker([FIXTURES / "scenarios" / "route-2"], tmp_path / "a")["route-2"]
    assert before["held"], before
    run = tmp_path / "a" / "route-2" / "runs"
    original = next(run.iterdir())
    copy = tmp_path / "b" / original.name
    shutil.copytree(original, copy)
    assert replay_versions.compare(original, copy) == {}

    places = copy / "places" / "places-001.json"
    data = json.loads(places.read_text(encoding="utf-8"))
    data["places"][0]["at_km"] += 0.03
    places.write_text(json.dumps(data), encoding="utf-8")
    gone = "validation/validation-001.json"
    (copy / gone).unlink()
    manifest = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
    manifest["documents"] = [r for r in manifest["documents"] if r["path"] != gone]
    (copy / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    found = replay_versions.compare(original, copy)
    assert any(line.startswith("/places[0]/at_km:") for line in found["places/places-001.json"])
    assert found[gone] == ["only before"]
