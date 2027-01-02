"""D-100: a run's discovery answers as recordings (scripts/testing/record_responses.py).

Read as a module, on a small run built by hand: its queries, its raw answers,
each query's logged attempts (D-21) and the pass's source register. A
recording made from it replays through ``overpass.fetch`` as the run took it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip import overpass
from gpx_to_trip.recorded import Replay, recording_name
from gpx_to_trip.response_cache import cache_key
from gpx_to_trip_tools import record_responses as record
from gpx_to_trip_tools.asking import Asker

ENDPOINT = "https://overpass.example/api/interpreter"
AT = "2026-11-13T18:49:58.000000Z"
CAFE = {
    "type": "node",
    "id": 1,
    "lat": 50.0,
    "lon": 16.0,
    "tags": {"amenity": "cafe", "name": "Kawa", "contact:email": "a@b.pl", "phone": "+48 1"},
}


def _run(tmp_path: Path, queries: dict[str, tuple[list[dict], dict | None]]) -> Path:
    """A run whose pass sent each query, logging its attempts, keeping its answer where given."""
    run = tmp_path / "run"
    (run / "places").mkdir(parents=True)
    rows, events, sources = [], [], []
    events.append(
        {"kind": "tool_call", "command": "find-places-along-route", "args": {"endpoint": ENDPOINT}}
    )
    for index, (name, (attempts, answer)) in enumerate(queries.items(), start=1):
        query = f'[out:json];nwr["amenity"="{name}"](around:100,50.0,16.0);out center;'
        discriminator = f"{name}-1"
        (run / f"places/query-{discriminator}-001.overpassql").write_text(query)
        rows.append(
            {
                "path": f"places/query-{discriminator}-001.overpassql",
                "kind": "query",
                "discriminator": discriminator,
                "number": 1,
            }
        )
        if answer is not None:
            (run / f"places/raw-{discriminator}-001.json").write_text(json.dumps(answer))
            rows.append(
                {
                    "path": f"places/raw-{discriminator}-001.json",
                    "kind": "raw",
                    "discriminator": discriminator,
                    "number": 1,
                }
            )
            sources.append({"id": f"osm-{discriminator}", "retrieved_at": AT})
        events.append(
            {
                "kind": "overpass_query",
                "digest": cache_key(ENDPOINT, query)[:12],
                "attempts": attempts,
                "ts": f"2026-11-13T18:5{index}:00+00:00",
            }
        )
    (run / "places/sources-001.json").write_text(json.dumps(sources))
    rows.append(
        {"path": "places/sources-001.json", "kind": "sources", "discriminator": None, "number": 1}
    )
    (run / "manifest.json").write_text(json.dumps({"documents": rows}))
    (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return run


def _attempts(made: list[dict], name: str) -> list[dict]:
    (found,) = [r for r in made if f'"{name}"' in r["key"]]
    return found["attempts"]


def test_each_logged_attempt_becomes_a_recorded_one(tmp_path):
    answer = {"elements": [CAFE]}
    empty = {"elements": []}
    run = _run(
        tmp_path,
        {
            "hit": ([], answer),
            "retried": ([{"outcome": "failed", "error": "HTTP 504"}, {"outcome": "ok"}], answer),
            "lost": (
                [
                    {"outcome": "failed", "error": "timed out"},
                    {"outcome": "empty"},
                    {"outcome": "empty"},
                ],
                empty,
            ),
            "confirmed": ([{"outcome": "empty"}, {"outcome": "ok"}], answer),
            "failed": (
                [
                    {"outcome": "failed", "error": "HTTP 504"},
                    {"outcome": "failed", "error": "HTTP 429"},
                ],
                None,
            ),
            "html": (
                [{"outcome": "failed", "error": "not JSON", "body_head": "<html>busy"}],
                None,
            ),
            "error page": (
                [{"outcome": "failed", "error": "not JSON", "server_error": "rate_limited <&>"}],
                None,
            ),
        },
    )

    made, scrubbed = record.recordings(run, "A test.")

    assert [a.get("status") for a in _attempts(made, "hit")] == [200]
    assert _attempts(made, "hit")[0]["fetched_at"] == AT
    assert [a.get("status") for a in _attempts(made, "retried")] == [504, 200]
    lost = _attempts(made, "lost")
    assert lost[0] == {"error": "timed out"} and [a["status"] for a in lost[1:]] == [200, 200]
    confirmed = _attempts(made, "confirmed")
    # A run keeps only the last body: the empty answer before it is authored from it.
    assert json.loads(confirmed[0]["body"])["elements"] == []
    assert len(json.loads(confirmed[1]["body"])["elements"]) == 1
    assert _attempts(made, "failed") == [{"status": 504}, {"status": 429}]
    # A body that was not JSON replays as its logged head, failing as it did (D-11).
    (html,) = _attempts(made, "html")
    assert html["status"] == 200 and html["body"] == "<html>busy"
    # An error page replays as a page holding its kept error, failing with it.
    (page,) = _attempts(made, "error page")
    assert overpass._server_error(page["body"]) == "rate_limited <&>"
    assert scrubbed == 6  # three answers holding the cafe, two contact tags each


def test_an_answer_keeps_its_place_and_loses_its_contacts(tmp_path):
    body, removed = record.scrub(json.dumps({"osm3s": {"copyright": "ODbL"}, "elements": [CAFE]}))

    document = json.loads(body)
    assert removed == 2
    assert document["elements"][0]["tags"] == {"amenity": "cafe", "name": "Kawa"}
    assert document["osm3s"] == {"copyright": "ODbL"}  # the attribution stays


def test_a_recording_replays_through_fetch_as_the_run_took_it(tmp_path):
    logged = [{"outcome": "failed", "error": "HTTP 504"}, {"outcome": "ok"}]
    run = _run(tmp_path, {"retried": (logged, {"elements": [CAFE]})})
    out = tmp_path / "recordings"

    assert record.main([str(run), "--out", str(out), "--note", "A test."]) == 0

    (written,) = out.glob("*.json")
    key = json.loads(written.read_text())["key"]
    assert written.name == recording_name("overpass", key)
    replay = Replay(out)
    attempts: list[dict] = []
    parsed, _ = overpass.fetch(
        ENDPOINT, key, transport=replay.overpass, sleep=replay.sleep, attempts=attempts
    )
    assert attempts == logged
    assert parsed["elements"][0]["tags"]["name"] == "Kawa"


def test_a_run_with_no_discovery_writes_nothing(tmp_path, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "manifest.json").write_text(json.dumps({"documents": []}))
    (run / "events.jsonl").write_text("")

    assert record.main([str(run), "--out", str(tmp_path / "out")]) == 1
    assert not (tmp_path / "out").exists()
    assert "no find-places-along-route call" in capsys.readouterr().err


@pytest.mark.parametrize("route", ["single-day", "single-day-alt", "multi-day", "multi-day-short"])
def test_the_committed_recordings_hold_no_contact_tag(route):
    """testing § 8: a fixture is scrubbed of personal data before it is kept."""
    for path in (REPO_ROOT / "tests/fixtures/recordings" / route).glob("*.json"):
        for attempt in json.loads(path.read_text())["attempts"]:
            for element in json.loads(attempt.get("body") or '{"elements": []}')["elements"]:
                assert not [k for k in element.get("tags", {}) if record.SCRUBBED.search(k)], path


def _probed(run: Path, places: list[dict]) -> Path:
    """The run opened on route 1's track, its pass holding ``places``."""
    manifest = json.loads((run / "manifest.json").read_text())
    manifest["inputs"] = {"track": "input/single-day.gpx"}
    manifest["documents"].append(
        {"path": "places/places-001.json", "kind": "places", "discriminator": None, "number": 1}
    )
    (run / "manifest.json").write_text(json.dumps(manifest))
    (run / "places/places-001.json").write_text(json.dumps({"places": places}))
    return run


ROUTE_1 = json.loads((REPO_ROOT / "tests/fixtures/probes/single-day.json").read_text())["probes"]


def _place(probe: dict) -> dict:
    return {
        "name": probe["name"],
        "category": probe["category"],
        "at_km": probe["at_km"],
        "tags": probe.get("tag") or {},
    }


def test_a_run_missing_a_probe_writes_nothing(tmp_path, capsys):
    run = _probed(
        _run(tmp_path, {"hit": ([{"outcome": "ok"}], {"elements": []})}),
        [_place(p) for p in ROUTE_1[:-1]],
    )
    out = tmp_path / "out"

    assert record.main([str(run), "--out", str(out)]) == 1
    assert not out.exists()
    assert "Świdnica" in capsys.readouterr().err

    assert record.main([str(run), "--out", str(out), "--skip-probes"]) == 0
    assert list(out.glob("*.json"))


def test_a_run_holding_every_probe_is_recorded(tmp_path):
    run = _probed(
        _run(tmp_path, {"hit": ([{"outcome": "ok"}], {"elements": []})}),
        [_place(p) for p in ROUTE_1],
    )
    assert record.main([str(run), "--out", str(tmp_path / "out")]) == 0


# --- the prefetch's pages -------------------------------------------------------------


def _prefetched(tmp_path: Path) -> Path:
    run = tmp_path / "prefetched"
    (run / "workers").mkdir(parents=True)
    document = {
        "fetched": [
            {"url": "https://pl.example/summary/Zamek"},
            {
                "url": "https://pl.example/summary/Fort",
                "requested": "wikidata:pl:https://data.example/Q1.json",
            },
            {"url": "https://gone.example/"},
            {"url": "wikidata:pl:https://data.example/Q1.json", "ok": False},
        ],
        "geosearches": [{"url": "https://pl.example/api?gscoord=1"}, {"url": None}],
    }
    (run / "workers" / "prefetch-001.json").write_text(json.dumps(document))
    return run


def test_every_url_a_runs_prefetches_sent_is_found(tmp_path):
    assert record.requested_urls(_prefetched(tmp_path)) == {
        "https://pl.example/summary/Zamek",
        "https://pl.example/summary/Fort",
        "https://data.example/Q1.json",
        "https://gone.example/",
        "https://pl.example/api?gscoord=1",
    }


def test_pages_are_recorded_as_answered_and_not_fetched_twice(tmp_path):
    import urllib.error

    asked: list[str] = []

    def get(url: str, timeout_s: float) -> tuple[int, str, str]:
        asked.append(url)
        if "gone" in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        return 200, "application/json", url

    run, out = _prefetched(tmp_path), tmp_path / "pages"
    asker = Asker(get, sleep=lambda s: None)
    assert record.pages([run], out, "", asker) == (5, 1, 0, 0)

    replay = Replay(out)
    assert replay.prefetch("https://data.example/Q1.json", 1.0)[2] == "https://data.example/Q1.json"
    with pytest.raises(urllib.error.HTTPError):
        replay.prefetch("https://gone.example/", 1.0)

    asked.clear()
    assert record.pages([run], out, "", asker) == (0, 0, 5, 0)
    assert asked == []


def test_a_refusal_is_no_recording_and_the_second_leaves_the_rest(tmp_path, capsys):
    """A 429 written as a page's answer would be what every replay reads (D-80b)."""
    import urllib.error

    run, out = tmp_path / "refused", tmp_path / "pages"
    (run / "workers").mkdir(parents=True)
    urls = [f"https://pl.wikipedia.org/api/rest_v1/page/summary/{n}" for n in "ABCD"]
    document = {"fetched": [{"url": url} for url in urls]}
    (run / "workers" / "prefetch-001.json").write_text(json.dumps(document))
    asked: list[str] = []

    def get(url: str, timeout_s: float) -> tuple[int, str, str]:
        asked.append(url)
        if len(asked) > 1:
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", None, None)
        return 200, "application/json", "{}"

    made = record.pages([run], out, "", Asker(get, sleep=lambda s: None))
    assert made == (1, 0, 0, 3)
    assert asked == [urls[0], urls[1], urls[1]]
    assert len(list(out.iterdir())) == 1
    said = capsys.readouterr().err
    assert "to ask: 4 Wikipedia and Wikidata, 0 websites" in said and "stopped" in said


def test_pages_are_refused_inside_the_repository(capsys):
    out = REPO_ROOT / "tests" / "fixtures" / "no-such-pages"
    assert record.main(["a-run", "--pages", "--out", str(out)]) == 1
    assert "outside the repository" in capsys.readouterr().err
    assert not out.exists()


def test_a_runs_status_checks_become_one_recording_of_its_status_page(tmp_path):
    """D-20: each check, in the log's order, replays as it read; the query's own attempts keep none."""
    empty = {"elements": []}
    run = _run(
        tmp_path,
        {
            "free": (
                [
                    {"outcome": "empty"},
                    {"outcome": "empty"},
                    {"outcome": "status", "reading": "free", "said": "Rate limit: 4; 4 slots"},
                ],
                empty,
            ),
            "busy": (
                [
                    {"outcome": "empty"},
                    {"outcome": "empty"},
                    {"outcome": "status", "reading": "busy", "said": "HTTP 502"},
                ],
                None,
            ),
            "lost": (
                [
                    {"outcome": "empty"},
                    {"outcome": "empty"},
                    {"outcome": "status", "reading": "busy", "said": "timed out"},
                ],
                None,
            ),
        },
    )

    made, _ = record.recordings(run, "A test.")

    (status,) = [r for r in made if r["service"] == "status"]
    assert status["key"] == "https://overpass.example/api/status"
    assert status["attempts"][1:] == [{"status": 502}, {"error": "timed out"}]
    assert status["attempts"][0]["body"] == "Rate limit: 4\n4 slots"
    assert [a["status"] for a in _attempts(made, "free")] == [200, 200]
    replay = Replay(tmp_path / "out")
    replay.directory.mkdir()
    for made_one in made:
        (replay.directory / recording_name(made_one["service"], made_one["key"])).write_text(
            json.dumps(made_one)
        )
    assert overpass.read_status(replay.status(status["key"]))[0] == "free"
    with pytest.raises(overpass.urllib.error.HTTPError):
        replay.status(status["key"])


def test_a_timed_recording_keeps_how_long_the_query_took(tmp_path):
    answer = {"elements": [CAFE]}
    tried = [{"outcome": "failed", "error": "HTTP 504"}, {"outcome": "ok"}]
    run = _run(tmp_path, {"cafe": (tried, answer)})
    events = [json.loads(line) for line in (run / "events.jsonl").read_text().splitlines()]
    events[-1]["duration_ms"] = 41_530.0
    (run / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    (made,), _ = record.recordings(run, "", timed=True)
    assert [a["took_s"] for a in made["attempts"]] == [0.0, 41.5]
    (plain,), _ = record.recordings(run, "")
    assert all("took_s" not in a for a in plain["attempts"])


def test_a_cached_answer_cannot_be_timed(tmp_path):
    run = _run(tmp_path, {"cafe": ([], {"elements": [CAFE]})})
    with pytest.raises(ValueError, match="from the cache"):
        record.recordings(run, "", timed=True)
