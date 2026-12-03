"""A recorded run as an L1 scenario (scripts/testing/extract_scenario.py, scripts/testing/replay_scenario.py).

The whole chain is tests/scenarios/; these are the parts it rests on: an
amendment rebuilt from two request versions, the prefetch's stand-ins, the
scrub, and the runner's authored expectations.
"""

from __future__ import annotations

import importlib.util
import json
import sys

from helpers.paths import REPO_ROOT


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, REPO_ROOT / "scripts" / "testing" / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


extract = _load("extract_scenario")
replay = _load("replay_scenario")


def test_an_amendment_holds_only_what_changed_between_two_versions():
    old = {
        "request": {"title": "T", "rider": {"avg_speed_kmh": 20.0}, "mandatory_stops": ["a"]},
        "stated": {"title": "t"},
        "quotes": {"mandatory_stops": {"a": ["a"]}},
        "source": "conversation",
    }
    new = {
        "request": {"title": "T", "rider": {"avg_speed_kmh": 19.0}, "mandatory_stops": ["a", "b"]},
        "stated": {"title": "t", "rider.avg_speed_kmh": "19 km/h"},
        "quotes": {"mandatory_stops": {"a": ["a"], "b": ["also b"]}},
        "replaces": [],
        "source": "conversation",
    }

    assert extract.amendment(old, new) == {
        "request": {"rider": {"avg_speed_kmh": 19.0}, "mandatory_stops": ["a", "b"]},
        "stated": {"rider.avg_speed_kmh": "19 km/h"},
        "quotes": {"mandatory_stops": {"b": ["also b"]}},
        "source": "conversation",
    }


def test_a_wikidata_fetch_stands_in_as_its_entity_then_the_summary_and_keeps_no_text():
    summary = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek_Grodno"
    fetch = {"ok": True, "url": summary, "title": "Zamek Grodno", "error": None}
    entity = "https://www.wikidata.org/wiki/Special:EntityData/Q1.json"

    (first, body), (second, page) = extract._stand_in(
        "wikipedia", f"wikidata:pl:{entity}", fetch, "2026-11-23T20:56:04Z"
    )

    assert first == entity and second == summary
    sitelinks = json.loads(body["body"])["entities"]["Q0"]["sitelinks"]
    assert sitelinks == {"plwiki": {"title": "Zamek Grodno"}}
    assert json.loads(page["body"])["extract"].startswith("An authored stand-in")


def test_a_failed_fetch_stands_in_as_it_failed():
    fetch = {
        "ok": False,
        "url": "https://a.example/",
        "error": "HTTPError: HTTP Error 404: Not Found",
    }

    ((_, attempt),) = extract._stand_in("website", "https://a.example/", fetch, "2026-11-23")

    assert attempt == {"status": 404, "reason": "Not Found"}


def test_contacts_are_scrubbed_from_every_input():
    found = extract.scrubbed({"notes": ["mail zwiedzanie@example.pl or tel. +48 603 331 578"]})

    assert found == {"notes": ["mail <email> or tel. <phone>"]}


def test_an_authored_expectation_names_what_the_step_did_not_return():
    step = {
        "must": {
            "codes": ["planned_day_changed"],
            "not_codes": ["spare_time"],
            "data": {"variants.0.spare_time.0.outcome": "suggest"},
        }
    }
    envelope = {"data": {"variants": [{"spare_time": [{"outcome": "ask"}]}]}}

    assert replay._broken(step, envelope, {"spare_time"}) == [
        "planned_day_changed missing",
        "spare_time returned",
        'data.variants.0.spare_time.0.outcome is "ask", not "suggest"',
    ]
    assert replay.issue_codes(
        {"issues": [{"code": "a"}], "data": {"days": [{"issues": [{"code": "b"}]}]}}
    ) == {"a", "b"}


def test_a_fault_is_built_from_the_recordings_own_answer():
    answer = {"status": 200, "body": json.dumps({"elements": [{"id": 1}]}), "fetched_at": "t"}
    recorded = {"key": "q", "attempts": [answer]}

    empty, remark, broken, lost = replay._faulted(
        recorded, ["empty", "remark", "broken", {"error": "timed out"}]
    )

    assert json.loads(empty["body"]) == {"elements": []}
    assert json.loads(remark["body"])["remark"].startswith("runtime error")
    assert broken["body"].startswith("<html>")
    assert lost == {"error": "timed out"}
    assert replay._faulted(recorded, ["answer"]) == [answer]


def _run(tmp_path, rows, calls, files):
    """A recorded run of just ``rows``, ``calls`` and ``files``."""
    (tmp_path / "manifest.json").write_text(json.dumps({"documents": rows}), "utf-8")
    (tmp_path / "events.jsonl").write_text(
        "".join(json.dumps({"kind": "tool_call", **c}) + "\n" for c in calls), "utf-8"
    )
    for relative, document in files.items():
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_text(json.dumps(document), "utf-8")
    return extract.Recorded(tmp_path)


def test_a_call_that_wrote_nothing_is_rebuilt_from_the_version_it_left_current(tmp_path):
    """D-44: an unchanged revision writes no row, and its input made the current one."""
    candidates = {
        "candidates": [
            {"candidate_id": "c1", "reading": {"field": "f", "line": "l", "name": "Rabat"}}
        ]
    }
    first = {
        "seq": 1,
        "ts": "2026-12-03T09:00:01+00:00",
        "duration_ms": 10,
        "command": "resolve-stops",
    }
    again = {
        "seq": 2,
        "ts": "2026-12-03T09:05:00+00:00",
        "duration_ms": 10,
        "command": "resolve-stops",
        "issue_codes": ["revision_unchanged"],
    }
    row = {
        "kind": "stop-candidates",
        "number": 1,
        "path": "stops/stop-candidates-v1.json",
        "written_at": "2026-12-03T09:00:01+00:00",
    }
    run = _run(tmp_path, [row], [first, again], {row["path"]: candidates})

    assert run.wrote(again, "stop-candidates") == row
    assert extract._rebuilt(run, again, "readings", 0) == {
        "readings": [{"candidate_id": "c1", "name": "Rabat"}]
    }
    assert run.wrote({**again, "issue_codes": []}, "stop-candidates") is None


def test_a_research_plan_is_rebuilt_as_the_caller_drafted_it(tmp_path):
    """What save-research-plan fills (caps, quotas, ranks, positions) is left to it."""
    saved = {
        "version": 1,
        "day": 1,
        "from_km": 0.0,
        "to_km": 96.2,
        "retrieval_cap": 40,
        "ranking": "places/ranking-v2.json",
        "notes": None,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "standard",
                "claims": ["identity"],
                "retrieval_quota": 12,
                "candidate_cap": 4,
                "candidates": [
                    {"osm_type": "way", "osm_id": 1, "note": "n", "rank": 3, "at_km": 1.6}
                ],
            }
        ],
    }
    call = {
        "seq": 1,
        "ts": "2026-12-03T09:00:01+00:00",
        "duration_ms": 10,
        "command": "save-research-plan",
    }
    row = {
        "kind": "research-plan",
        "number": 1,
        "path": "workers/research-plan-001.json",
        "written_at": "2026-12-03T09:00:01+00:00",
    }
    run = _run(tmp_path, [row], [call], {row["path"]: saved})

    assert extract._rebuilt(run, call, "plan", 0) == {
        "day": 1,
        "from_km": 0.0,
        "to_km": 96.2,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "standard",
                "claims": ["identity"],
                "candidates": [{"osm_type": "way", "osm_id": 1, "note": "n"}],
            }
        ],
    }


def test_a_fit_draft_is_a_file_the_step_carries():
    assert extract._file_arguments(None, "fit-stops") == {"draft"}
