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
