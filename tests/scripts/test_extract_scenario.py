"""A recorded run as an L1 scenario (scripts/testing/extract_scenario.py, scripts/testing/replay_scenario.py).

The whole chain is tests/scenarios/; these are the parts it rests on: an
amendment rebuilt from two request versions, the prefetch's stand-ins, the
scrub, and the runner's authored expectations.
"""

from __future__ import annotations

import json

from gpx_to_trip_tools import extract_scenario as extract
from gpx_to_trip_tools import replay_scenario as replay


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


def test_an_amendment_keeps_an_account_in_the_same_words_where_its_value_changed():
    def version(minutes):
        return {
            "request": {"limits": {"buffer_minutes": minutes}, "days": 1},
            "assumed": {"limits.buffer_minutes": "My own figure.", "days": "One."},
        }

    assert extract.amendment(version(15), version(10))["assumed"] == {
        "limits.buffer_minutes": "My own figure."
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


def test_a_report_prose_is_rebuilt_from_the_version_save_report_stored(tmp_path):
    prose = {"plan_version": 2, "intro": "Three days.", "decisions": [], "left_out": []}
    call = {"seq": 7, "ts": "2026-12-23T09:02:58+00:00", "duration_ms": 50}
    row = {
        "kind": "report-prose",
        "number": 1,
        "path": "report/report-prose-v1.json",
        "written_at": "2026-12-23T09:02:58+00:00",
    }
    run = _run(tmp_path, [row], [{**call, "command": "save-report"}], {row["path"]: prose})

    assert extract._file_arguments(None, "save-report") == {"prose"}
    assert extract._rebuilt(run, {**call, "command": "save-report"}, "prose", 0) == prose


def test_a_busy_search_stands_in_with_the_services_own_message():
    """The record holds «LookupError: <info>»; the replay's search raises it again."""
    busy = "Search is currently too busy. Please try again later."
    record = {
        "attempts": [
            {
                "at": "2026-12-23T08:59:04Z",
                "status": 200,
                "error_code": "cirrussearch-too-busy-error",
                "error": f"LookupError: {busy}",
            }
        ]
    }

    (attempt,) = extract._geosearch_stand_in(record)

    assert json.loads(attempt["body"])["error"]["info"] == busy


def test_a_geosearch_the_cache_answered_stands_in_as_one_answer():
    """A replay runs with the cache off (D-100), so it asks what the run did not."""
    record = {
        "attempts": [],
        "cached_at": "2026-12-23T09:00:00Z",
        "articles": [{"title": "Zamek", "dist_m": 2.0}],
    }

    (answer,) = extract._geosearch_stand_in(record)

    assert (answer["status"], answer["fetched_at"]) == (200, "2026-12-23T09:00:00Z")
    assert json.loads(answer["body"])["query"]["geosearch"] == [{"title": "Zamek", "dist": 2.0}]


def test_a_url_two_calls_asked_serves_each_call_its_own_answers(tmp_path):
    """Run 20261223T082700Z-multi-day-alt: one geosearch refused twice as busy in prefetch
    12, refused then answered in prefetch 13. One recording serves its attempts afresh to
    each call, so the earlier call's are its step's faults."""
    url = "https://pl.wikipedia.org/w/api.php?action=query&list=geosearch&gscoord=1%7C2"

    def attempt(at, code=None):
        return {"at": at, "status": 200, "error_code": code, "error": code and "LookupError: x"}

    busy = "cirrussearch-too-busy-error"
    documents = {
        "workers/prefetch-001.json": [attempt("09:00:01", busy), attempt("09:00:06", busy)],
        "workers/prefetch-002.json": [attempt("09:01:01", busy), attempt("09:01:06")],
    }
    rows, calls, files = [], [], {}
    for number, (path, attempts) in enumerate(documents.items(), start=1):
        at = f"2026-12-23T09:0{number}:10+00:00"
        rows.append({"kind": "prefetch", "number": number, "path": path, "written_at": at})
        calls.append(
            {"seq": 10 * number, "ts": at, "duration_ms": 10, "command": "prefetch-references"}
        )
        files[path] = {
            "limit": None,
            "created_at": at,
            "sources": [],
            "fetched": [],
            "geosearches": [
                {"candidate_ref": "node/1", "url": url, "attempts": attempts, "articles": []}
            ],
        }
    run = _run(tmp_path, rows, calls, files)
    extraction = extract.Extraction(run, tmp_path / "out")

    assert extraction.stand_ins() == 1
    name = extract.recording_name("prefetch", url)
    served = json.loads((tmp_path / "out" / "recordings" / name).read_text("utf-8"))
    assert [json.loads(a["body"]).get("error") is None for a in served["attempts"]] == [
        False,
        True,
    ]
    earlier = extraction.faults[10][name]
    assert [json.loads(a["body"]).get("error") is None for a in earlier] == [False, False]
    assert 20 not in extraction.faults


def test_a_track_named_from_another_checkout_is_the_one_new_run_named(tmp_path):
    """Run 20261223T170138Z-multi-day-short, a smoke run in a trial worktree: one
    `find-places-along-route` named the track by its absolute path there, which no
    replay from the repository finds."""
    calls = [
        {
            "seq": 1,
            "ts": "2026-12-23T17:01:40+00:00",
            "command": "new-run",
            "status": "ok",
            "args": {"track": "example/multi-day-short.gpx"},
        },
        {
            "seq": 11,
            "ts": "2026-12-23T17:02:40+00:00",
            "command": "find-places-along-route",
            "status": "warning",
            "args": {"gpx": "/home/someone/trial/run-1/example/multi-day-short.gpx"},
        },
    ]
    run = _run(tmp_path, [], calls, {})
    extraction = extract.Extraction(run, tmp_path / "out")

    argv = extraction.step(2, calls[1])["argv"]

    assert "example/multi-day-short.gpx" in argv
    assert not any("/home/someone" in item for item in argv)


def test_a_call_refused_for_its_field_alone_replays_as_not_refused(tmp_path):
    """Run 20261223T170138Z-multi-day-short: `propose-stages` (seq 22) and `validate-plan`
    (seq 84) wrote their documents, then refused an unknown `--field`. The script drops
    `--field`, so the replay returned a warning where the run recorded an error."""
    wrote = {
        "seq": 22,
        "ts": "2026-12-23T17:02:58.296+00:00",
        "duration_ms": 900,
        "command": "propose-stages",
        "status": "error",
        "issue_codes": ["stop_candidates_stale", "field_unknown"],
        "args": {},
    }
    refused = {**wrote, "seq": 23, "ts": "2026-12-23T17:04:00+00:00"}
    row = {
        "kind": "stages",
        "number": 2,
        "path": "stages/stages-v2.json",
        "written_at": "2026-12-23T17:02:58.291+00:00",
    }
    run = _run(tmp_path, [row], [wrote, refused], {})
    extraction = extract.Extraction(run, tmp_path / "out")

    assert extraction.step(1, wrote)["projection_refused"] is True
    assert "projection_refused" not in extraction.step(2, refused)
    marked = {"recorded": "error", "projection_refused": True}
    assert replay._as_recorded({**marked, "status": "warning"})
    assert not replay._as_recorded({**marked, "status": "error"})
    assert not replay._as_recorded({"recorded": "error", "status": "warning"})
