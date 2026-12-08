"""Tests for save-research-plan."""

from __future__ import annotations

from helpers.cli_helpers import (
    _events,
    _found,
    _run,
    _searched_run,
    _selected,
    _write,
)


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


def test_the_research_plan_call_is_recorded_in_the_event_log(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _save_research_plan(capsys, tmp_path, run, _research_plan())

    commands = [event.get("command") for event in _events(run)]
    assert "save-research-plan" in commands
