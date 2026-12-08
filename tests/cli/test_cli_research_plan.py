"""Tests for save-research-plan."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    _events,
    _found,
    _run,
    _searched_run,
    _selected,
    _write,
)

from gpx_to_trip.models.research import (
    DEFAULT_RETRIEVAL_CAP,
    TEST_RETRIEVAL_CAP,
    TEST_WORKER_QUOTAS,
)
from gpx_to_trip.types.result import EXIT_OK


def _discovery_run(capsys, tmp_path, rank: bool = True) -> str:
    """A run whose discovery pass found one attraction and one shop, ranked for day 1.

    Ranked because a research plan selects from a ranking (D-78);
    ``rank=False`` is the run that has none.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found("Zamek", 12.0, category="attraction", osm_id=11),
            _found("Sklep", 30.0, category="food", osm_id=22),
            _found(None, 31.0, category="water", osm_id=33, tags={"amenity": "drinking_water"}),
        ],
        {"attraction": 2500.0, "food": 300.0, "water": 300.0},
    )
    if rank:
        _selected(capsys, tmp_path, run)
        _run(capsys, "rank-candidates", "--run", run)
    return run


def _research_plan(**overrides) -> dict:
    document = {
        "day": 1,
        "from_km": 0.0,
        "to_km": 64.7,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "retrieval_quota": 12,
                "claims": ["identity", "access"],
                "candidates": [{"osm_type": "node", "osm_id": 11, "note": "the one detour"}],
            },
            {
                "name": "services",
                "worker": "research-services",
                "depth": "shallow",
                "retrieval_quota": 5,
                "claims": ["hours"],
                "candidates": [{"osm_type": "node", "osm_id": 22}],
            },
        ],
    }
    document.update(overrides)
    return document


def _save_research_plan(capsys, tmp_path, run: str, document: dict):
    path = _write(tmp_path / "research-plan.json", document)
    return _run(capsys, "save-research-plan", path, "--run", run)


def test_the_test_budget_lowers_the_cap_and_every_quota_from_one_flag(capsys, tmp_path):
    """One flag is the whole knob: a development run reaches the end of the step."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    for topic in document["topics"]:
        del topic["retrieval_quota"]
    path = _write(tmp_path / "research-plan.json", document)

    code, envelope = _run(capsys, "save-research-plan", path, "--run", run, "--budget", "test")

    assert code == EXIT_OK
    data = envelope["data"]
    assert data["budget"] == "test"
    # The figures are the budget's, read from it rather than restated: what
    # this test pins is that one flag replaces every one of them.
    assert data["cap"] == TEST_RETRIEVAL_CAP
    assert data["cap"] < DEFAULT_RETRIEVAL_CAP
    assert data["allocated"] == sum(TEST_WORKER_QUOTAS.values())
    assert data["cap_reason"].startswith("The test budget")
    saved = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert [topic["retrieval_quota"] for topic in saved["topics"]] == [
        TEST_WORKER_QUOTAS["research-sights"],
        TEST_WORKER_QUOTAS["research-services"],
    ]
    assert "test" in envelope["message"]


def test_the_research_plan_call_is_recorded_in_the_event_log(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _save_research_plan(capsys, tmp_path, run, _research_plan())

    commands = [event.get("command") for event in _events(run)]
    assert "save-research-plan" in commands
