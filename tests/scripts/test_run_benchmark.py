"""The run benchmark: a replay's record against the tracked one.

No transcript is read here: a session's figures come from a private transcript
and are measured by hand (testing § 4, *The run benchmark*).
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass, prefetch
from gpx_to_trip.result import Result

_spec = importlib.util.spec_from_file_location(
    "run_benchmark", REPO_ROOT / "scripts" / "run_benchmark.py"
)
run_benchmark = importlib.util.module_from_spec(_spec)
sys.modules["run_benchmark"] = run_benchmark
_spec.loader.exec_module(run_benchmark)

ROUTE_1 = FIXTURES / "scenarios" / "route-1"
PADDING = 4096


@pytest.fixture
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(overpass.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch, "MIN_INTERVAL_S", 0.0)


def test_a_larger_response_shows_as_a_difference(monkeypatch, no_network):
    to_dict = Result.to_dict

    def padded(self):
        out = to_dict(self)
        if self.command == "inspect-route":
            out["padding"] = "x" * PADDING
        return out

    monkeypatch.setattr(Result, "to_dict", padded)
    previous = json.loads((ROUTE_1 / run_benchmark.BENCHMARK).read_text(encoding="utf-8"))
    record, held = run_benchmark.measure(ROUTE_1, replays=1)
    found = run_benchmark.compare(previous, record)

    assert held
    was = previous["replay"]["commands"]["inspect-route"]["response_bytes"]
    now = record["replay"]["commands"]["inspect-route"]["response_bytes"]
    assert now - was >= PADDING
    assert any(
        line.startswith("/commands/inspect-route/response_bytes:") for line in found["replay"]
    )
    assert any(line.startswith("/response_bytes:") for line in found["replay"])
    assert found["session"] is None


def test_the_tracked_records_hold_a_replay_and_a_session():
    for scenario in ("route-1", "route-2"):
        record = json.loads(
            (FIXTURES / "scenarios" / scenario / run_benchmark.BENCHMARK).read_text("utf-8")
        )
        assert record["format"] == run_benchmark.FORMAT
        assert record["replay"]["commands"] and record["graders"]
        agents = record["session"]["agents"]
        assert {"coordinator", "research-sights", "research-services"} <= set(agents)
        first = agents["coordinator"]["first_call"]
        assert sum(s["tokens"] for s in first["sources"].values()) == first["context_tokens"]


def test_a_byte_figure_within_the_band_is_not_reported():
    old = {"replay": {"bytes": 1000, "commands": {"a": {"response_bytes": 10, "calls": 1}}}}
    near = {"replay": {"bytes": 1064, "commands": {"a": {"response_bytes": 11, "calls": 1}}}}
    far = {"replay": {"bytes": 1065, "commands": {"a": {"response_bytes": 10, "calls": 2}}}}
    assert run_benchmark.compare(old, near)["replay"] == []
    assert run_benchmark.compare(old, far)["replay"] == [
        "/bytes: 1000 -> 1065",
        "/commands/a/calls: 1 -> 2",
    ]


def test_a_section_not_measured_keeps_the_previous_one():
    previous = {"format": 1, "replay": {"bytes": 1}, "session": {"run": "r", "agents": {}}}
    record = {"format": 1, "replay": {"bytes": 2}, "graders": {}}
    assert run_benchmark.kept(previous, record)["session"] == previous["session"]
    assert run_benchmark.compare(previous, record)["session"] is None
    assert run_benchmark.compare(None, record) == {
        "replay": None,
        "graders": None,
        "session": None,
        "recorded": None,
    }


def _paths(value, path=""):
    """Each leaf's path, as a difference prints it; ``[]`` for a list's items."""
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from _paths(item, f"{path}/{key}")
    elif isinstance(value, list) and value and isinstance(value[0], dict):
        for item in value:
            yield from _paths(item, f"{path}[]")
    else:
        yield path


def test_every_field_of_the_tracked_records_is_defined():
    text = (REPO_ROOT / "docs" / "development" / "testing" / "assertions.md").read_text("utf-8")
    rows = re.findall(r"^\| `(/[^`]+)` \|", text, re.MULTILINE)
    defined = [
        re.compile(
            "^"
            + re.sub(r"<[a-z]+>", "[^/]+", re.escape(row).replace(r"\<", "<").replace(r"\>", ">"))
            + "$"
        )
        for row in rows
    ]
    undefined = {
        path
        for scenario in ("route-1", "route-2")
        for path in _paths(
            json.loads(
                (FIXTURES / "scenarios" / scenario / run_benchmark.BENCHMARK).read_text("utf-8")
            )
        )
        if not any(pattern.match(path) for pattern in defined)
    }
    assert not undefined, sorted(undefined)


def _event(ts, kind="tool_call", **fields):
    return json.dumps({"ts": f"2026-11-20T10:{ts}+00:00", "kind": kind, **fields})


def test_the_recorded_run_gives_each_commands_time_and_each_workers(tmp_path):
    run = tmp_path / "20261120T100000Z-x"
    run.mkdir()
    events = [
        _event("00:00", command="prefetch-references", duration_ms=27000.0),
        _event("00:30", command="prefetch-references", duration_ms=3000.0),
        _event("01:00", command="save-worker-result", duration_ms=15.0),
        _event("05:00", kind="run_closed"),
        # After the close: not the run's.
        _event("06:00", command="prefetch-references", duration_ms=99000.0),
    ]
    (run / "events.jsonl").write_text("\n".join(events) + "\n", encoding="utf-8")
    at = "2026-11-20T10:{}+00:00".format
    documents = [
        {
            "path": "workers/brief-research-sights-v1.json",
            "kind": "brief",
            "parameters": {"worker": "research-sights"},
            "written_at": at("00:40"),
        },
        {
            "path": "workers/brief-research-services-v1.json",
            "kind": "brief",
            "parameters": {"worker": "research-services"},
            "written_at": at("00:40"),
        },
        {
            "path": "workers/worker-result-research-sights-001.json",
            "kind": "worker-result",
            "derived_from": ["workers/brief-research-sights-v1.json"],
            "written_at": at("03:10"),
        },
        {
            "path": "workers/worker-result-research-services-001.json",
            "kind": "worker-result",
            "derived_from": ["workers/brief-research-services-v1.json"],
            "written_at": at("07:00"),
        },
    ]
    (run / "manifest.json").write_text(
        json.dumps({"tool_version": "0.31.0", "documents": documents}), encoding="utf-8"
    )
    record = run_benchmark.recorded_figures(run)
    assert record["commands"]["prefetch-references"] == {
        "calls": 2,
        "duration_ms": 30000.0,
        "longest_ms": 27000.0,
    }
    assert record["duration_ms"] == 30015.0
    assert record["workers"]["research-sights"] == {"seconds": 150.0}
    # Its result came after the close: unknown, not zero.
    assert record["workers"]["research-services"] == {"seconds": None}
