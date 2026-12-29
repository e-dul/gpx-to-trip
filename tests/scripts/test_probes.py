"""The live probes' check, offline: a pass holding each probe, and each way one misses."""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest
from helpers.paths import REPO_ROOT

_spec = importlib.util.spec_from_file_location(
    "probes", REPO_ROOT / "scripts" / "testing" / "probes.py"
)
probes = importlib.util.module_from_spec(_spec)
sys.modules["probes"] = probes
_spec.loader.exec_module(probes)

ROUTE_1 = REPO_ROOT / "runs" / "20261123T204155Z-single-day"
FILE = probes.load(REPO_ROOT / "tests" / "fixtures" / "probes" / "single-day.json")


def _pass(change: dict | None = None) -> dict:
    places = [
        {
            "name": p["name"],
            "category": p["category"],
            "at_km": p["at_km"],
            "tags": p.get("tag", {}),
        }
        for p in FILE["probes"]
    ]
    for name, edit in (change or {}).items():
        place = next(p for p in places if p["name"] == name)
        place.update(edit)
    return {"places": places}


def test_every_probe_is_held_by_a_pass_that_has_them():
    assert all(row["held"] for row in probes.check(_pass(), FILE))


@pytest.mark.parametrize(
    ("edit", "reason"),
    [
        ({"at_km": 12.0}, "found at km 12, not in reach"),
        ({"name": "Wilcza"}, "not in the pass"),
        ({"category": "rest"}, "not in the pass"),
        ({"tags": {"natural": "peak"}}, "not in the pass"),
    ],
)
def test_a_probe_misses_moved_renamed_or_of_another_kind(edit, reason):
    rows = {r["name"]: r for r in probes.check(_pass({"Przełęcz Wilcza": edit}), FILE)}
    assert rows["Przełęcz Wilcza"] == {**rows["Przełęcz Wilcza"], "held": False, "reason": reason}
    assert sum(not r["held"] for r in rows.values()) == 1


def test_a_name_is_matched_whole_and_case_folded():
    rows = probes.check(_pass({"Świdnica": {"name": "ŚWIDNICA"}}), FILE)
    assert all(r["held"] for r in rows)


def test_a_track_without_a_probe_file_has_none():
    assert probes.probe_file("example/no-such-track.gpx") is None
    assert probes.probe_file("input/single-day.gpx").name == "single-day.json"


@pytest.mark.parametrize("bad", [{"probes": []}, {"probes": [{"name": "x"}], "tolerance_km": 1}])
def test_a_malformed_probe_file_is_refused(tmp_path, bad):
    path = tmp_path / "p.json"
    path.write_text(json.dumps(bad))
    with pytest.raises(ValueError):
        probes.load(path)


@pytest.mark.skipif(not ROUTE_1.is_dir(), reason="route 1's recorded run is not in this checkout")
def test_route_1s_recorded_pass_holds_its_probes():
    assert all(r["held"] for r in probes.check_run(ROUTE_1))
