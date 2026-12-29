"""scripts/testing/dry_run.py's parts: the file, the patch, the request's provenance, the judged figures.

The chain itself is tests/scenarios/test_dry_run.py's.
"""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.request.review import review_request

_spec = importlib.util.spec_from_file_location(
    "dry_run", REPO_ROOT / "scripts" / "testing" / "dry_run.py"
)
dry_run = importlib.util.module_from_spec(_spec)
sys.modules["dry_run"] = dry_run
_spec.loader.exec_module(dry_run)


def test_a_patch_merges_key_by_key_and_a_null_removes_the_key():
    base = {"limits": {"preferred_distance_km": 70, "max_distance_km": 90}, "days": 3}
    patch = {"limits": {"max_distance_km": None, "max_finish_time": "15:00"}, "days": 4}
    assert dry_run.patched(base, patch) == {
        "limits": {"preferred_distance_km": 70, "max_finish_time": "15:00"},
        "days": 4,
    }
    assert dry_run.patched(base, None) == base


def test_every_field_of_the_example_request_is_accounted_for():
    request = json.loads((REPO_ROOT / "example" / "request.json").read_text("utf-8"))
    request.pop("notes")
    record = RequestRecord.model_validate(dry_run.request_record(request))
    review = review_request(record, track_found=True)
    assert not review.refused, [i.code for i in review.issues if i.severity == "error"]
    assert record.request.for_day(1).start_time.hour == 11
    assert "day_terms" in record.stated


def test_a_dry_run_file_names_one_source_of_discovery(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps(
            {
                "format": 1,
                "id": "bad",
                "track": "example/single-day.gpx",
                "request": "example/request.single-day.json",
                "discovery": {"synthetic": 7, "live": True},
                "cases": [{"id": "a"}, {"id": "a", "research": "sometimes"}],
            }
        ),
        "utf-8",
    )
    with pytest.raises(ValueError) as raised:
        dry_run.load(path)
    message = str(raised.value)
    assert "discovery names one of" in message
    assert "every case has an id of its own" in message
    assert "research is one of" in message


def test_a_judged_figure_agrees_by_value_by_tolerance_or_by_contents():
    cases = {
        "base": {
            "figures": {
                "ascent": {"value": {"0": 342.5, "3": 241.3}},
                "budget": {"value": {"chunks": {"food": 2}}},
                "windows": {"value": {"starts_km": [0, 4, 24]}},
            }
        }
    }
    spec = {
        "judged": [
            {"case": "base", "figure": "ascent", "value": {"0": 342, "3": 241}, "within": 1},
            {"case": "base", "figure": "ascent", "value": {"0": 340, "3": 241}, "within": 1},
            {"case": "base", "figure": "budget", "path": "chunks.food", "value": 2},
            {"case": "base", "figure": "budget", "path": "chunks.rest", "value": 3},
            {"case": "base", "figure": "windows", "path": "starts_km", "contains": [0, 24]},
            {"case": "base", "figure": "windows", "path": "starts_km", "contains": [30]},
        ]
    }
    assert [j["agrees"] for j in dry_run.judged(spec, cases)] == [
        True,
        False,
        True,
        False,
        True,
        False,
    ]
