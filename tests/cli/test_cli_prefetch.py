"""prefetch-references: the fetch, its records, and the prefetch answered from recordings (D-80, D-100)."""

from __future__ import annotations

import json
import shutil
import threading
import time
from pathlib import Path

from helpers.cli_helpers import (
    GEOSEARCH,
    SUMMARY,
    _events,
    _found,
    _issue_codes,
    _run,
    _run_exiting,
    _run_with_places,
    _staged_run,
)

from gpx_to_trip.cli import prefetching
from gpx_to_trip.prefetch.fetch import prefetch_all
from gpx_to_trip.prefetch.geosearch import geosearch_url
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK


def test_prefetch_saves_each_response_and_a_source_and_reports_its_cost(
    capsys, tmp_path, offline_fetch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    # Zamek's summary, and one geosearch the linkless Pałac and Krzyż share:
    # they stand at one coordinate. Neither name is in the article's title.
    assert (data["made"], data["failed"], data["lang"]) == (2, 0, "pl")
    assert data["fetched"][0]["first_line"] == "Zamek is a ruined castle."
    assert [(g["name"], g["outcome"]) for g in data["geosearches"]] == [
        ("Krzyż", "no_match"),
        ("Pałac", "no_match"),
    ]
    document = json.loads(Path(data["path"]).read_text("utf-8"))
    assert document["sources"][0]["tier"] == "crowd_sourced"
    assert document["sources"][0]["candidate_refs"] == ["node/11"]
    assert (Path(run) / document["fetched"][0]["raw"]).exists()
    search = document["geosearches"][0]
    assert search["attempts"][0]["status"] == 200 and (Path(run) / search["raw"]).exists()
    assert search["articles"] == [
        {
            "title": "Zamek w Żmigrodzie",
            "dist_m": 32.0,
            "accepted": False,
            "reason": "no_shared_word",
        }
    ]
    # Concurrent against the network: the search and the summary in either order.
    assert len(offline_fetch) == 2
    assert "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek" in offline_fetch
    assert any("list=geosearch" in url for url in offline_fetch)


def test_another_run_beside_it_takes_a_geosearchs_answer_from_the_cache(
    capsys, tmp_path, offline_fetch
):
    """D-80c: the answer is kept beside the runs; each run holds a copy and when it was given."""
    first = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", first)
    second = f"{first}-beside"
    shutil.copytree(first, second)
    _, sent = _run(capsys, "prefetch-references", "--run", first)
    offline_fetch.clear()

    code, envelope = _run(capsys, "prefetch-references", "--run", second)

    assert code == EXIT_OK
    # The summary alone: a page is fetched in every run.
    assert offline_fetch == [SUMMARY_URL]
    assert (envelope["data"]["made"], envelope["data"]["failed"]) == (1, 0)
    assert "2 answered from the cache" in envelope["message"]
    before, after = (
        json.loads(Path(e["data"]["path"]).read_text("utf-8")) for e in (sent, envelope)
    )
    assert "cached_at" not in before["geosearches"][0]
    search = after["geosearches"][0]
    assert search["cached_at"] and search["attempts"] == []
    assert search["articles"] == before["geosearches"][0]["articles"]
    assert (Path(second) / search["raw"]).read_text("utf-8") == GEOSEARCH


def test_a_pace_that_cannot_be_shared_is_warned_of_once_and_fetches_all_the_same(
    capsys, tmp_path, offline_fetch
):
    """D-80b: each command then keeps its own pace, and nothing is missing."""
    run = _run_with_places(capsys, tmp_path)
    cache = Path(run).parent / ".cache"
    cache.mkdir(exist_ok=True)
    (cache / "wikimedia").write_text("a file where the folder would be", encoding="utf-8")
    _run(capsys, "rank-candidates", "--run", run)

    code, first = _run(capsys, "prefetch-references", "--run", run)
    assert (code, first["data"]["made"], first["data"]["failed"]) == (EXIT_OK, 2, 0)
    assert "pace_not_shared" in _issue_codes(first)

    (Path(first["data"]["path"])).unlink()
    _, second = _run(capsys, "prefetch-references", "--run", run)
    assert second["data"]["made"] > 0
    assert "pace_not_shared" not in _issue_codes(second)


# --- D-80c: the picks first, the alternatives' searches beside them -------------------


def _ranked_with_an_alternative(capsys, tmp_path) -> str:
    """A run whose ranking holds the linkless Pałac as the castle's alternative, no pick.

    The fixture is too small to hold a span past its picks: the stored ranking is edited.
    """
    run = _run_with_places(capsys, tmp_path)
    _, ranked = _run(capsys, "rank-candidates", "--run", run)
    path = Path(ranked["data"]["days"][0]["path"])
    document = json.loads(path.read_text(encoding="utf-8"))
    sights = next(t for t in document["topics"] if t["worker"] == "research-sights")
    places = {p["ref"]: p for p in sights["places"]}
    places["node/11"]["rank"], places["node/13"]["rank"], places["node/12"]["rank"] = 1, 2, 3
    sights["quota"] = 2
    places["node/11"]["alternative"] = "node/12"
    path.write_text(json.dumps(document), encoding="utf-8")
    return run


def _article_searches(capsys, run: str) -> dict[str, str | None]:
    _, envelope = _run(capsys, "query-ranking", "--topic", "research-sights", "--run", run)
    entries = envelope["data"]["days"][0]["topics"][0]["places"]
    beside = [e["alternative"] for e in entries if e.get("alternative")]
    return {e["ref"]: e["article_search"] for e in [*entries[:2], *beside]}


def test_the_picks_part_leaves_the_alternatives_search_to_its_own(
    capsys, tmp_path, offline_fetch, monkeypatch
):
    run = _ranked_with_an_alternative(capsys, tmp_path)
    waits = []
    monkeypatch.setattr(
        prefetching,
        "prefetch_all",
        lambda *args, **options: (
            waits.append(options["planner_waits"]) or prefetch_all(*args, **options)
        ),
    )

    code, first = _run(capsys, "prefetch-references", "--part", "picks", "--run", run)

    assert code == EXIT_OK
    assert first["data"]["alternatives_left"] == 1
    assert [g["candidate_ref"] for g in first["data"]["geosearches"]] == ["node/13"]
    # The alternative is not yet searched for; the castle has its own link.
    assert _article_searches(capsys, run) == {"node/11": None, "node/13": "none", "node/12": None}

    code, second = _run(capsys, "prefetch-references", "--part", "alternatives", "--run", run)

    assert code == EXIT_OK
    assert [g["candidate_ref"] for g in second["data"]["geosearches"]] == ["node/12"]
    assert second["data"]["fetched"] == []
    assert _article_searches(capsys, run)["node/12"] == "none"
    # Its searches give way to one the planner waits for.
    assert waits == [True, False]
    rows = open_run(run).documents("prefetch")
    assert [r["parameters"]["part"] for r in rows] == ["picks", "alternatives"]


def test_the_two_parts_fetch_what_one_call_does(capsys, tmp_path, offline_fetch):
    whole = _ranked_with_an_alternative(capsys, tmp_path)
    parts = f"{whole}-parts"
    shutil.copytree(whole, parts)

    _, one = _run(capsys, "prefetch-references", "--run", whole)
    halves = [
        _run(capsys, "prefetch-references", "--part", part, "--run", parts)[1]
        for part in ("picks", "alternatives")
    ]

    assert "part" not in one["data"] and "alternatives_left" not in one["data"]
    for key in ("fetched", "geosearches"):
        refs = [e["candidate_ref"] for half in halves for e in half["data"][key]]
        assert refs == [e["candidate_ref"] for e in one["data"][key]]


def test_a_day_with_no_alternative_to_search_for_writes_no_record(capsys, tmp_path, offline_fetch):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)

    code, envelope = _run(capsys, "prefetch-references", "--part", "alternatives", "--run", run)

    assert code == EXIT_OK and envelope["status"] == "ok"
    assert envelope["data"]["made"] == 0 and offline_fetch == []
    assert open_run(run).latest_document("prefetch") is None


def test_two_prefetches_ending_together_take_two_numbers(
    capsys, tmp_path, offline_fetch, monkeypatch
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    store = prefetching._store_fetches

    def slowly(*args):
        # Between the number taken and the record written, where the other would take it too.
        time.sleep(0.2)
        return store(*args)

    monkeypatch.setattr(prefetching, "_store_fetches", slowly)
    ranking = str(open_run(run).latest_document("ranking")["path"])
    written = []

    def call() -> None:
        done = prefetching.write_prefetch(
            open_run(run),
            [],
            geosearch=set(),
            lang="pl",
            ranking=ranking,
            ranking_version=1,
            skipped=[],
            parameters={},
        )
        written.append((done.relative, done.document.version))

    threads = [threading.Thread(target=call) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(written) == [
        ("workers/prefetch-001.json", 1),
        ("workers/prefetch-002.json", 2),
    ]


# --- D-80c: the early search, before a day is chosen ----------------------------------


def _sight(name: str, km: float, osm_id: int, lat: float) -> dict:
    """A linkless named sight, each at a coordinate of its own, so each is a search of its own."""
    found = _found(name, km, category="attraction", osm_id=osm_id, tags={"historic": "castle"})
    return {**found, "lat": lat}


SIGHTS = (_sight("Zamek", 12.0, 9011, 50.1), _sight("Wieża", 61.5, 9012, 50.2))


def _early(capsys, run: str, *extra: str) -> tuple[int, dict]:
    return _run(capsys, "prefetch-references", "--early", *extra, "--run", run)


def test_the_early_search_of_a_longer_trip_is_day_1_of_the_outline(
    capsys, tmp_path, single_day_gpx, offline_fetch
):
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        extra=SIGHTS,
        limits={"max_distance_km": 80.0},
    )
    code, soon = _early(capsys, run)
    assert code == EXIT_INPUT_ERROR and _issue_codes(soon) == {"early_search_too_soon"}
    assert offline_fetch == []
    _run(capsys, "propose-stages", "--run", run)
    held = open_run(run).documents()

    code, envelope = _early(capsys, run)

    assert code == EXIT_OK, envelope
    # Day 1 ends at km 60: the sight at km 61.5 is day 2's.
    assert (envelope["data"]["from_km"], envelope["data"]["to_km"]) == (0.0, 60.0)
    assert envelope["data"]["early"] == {"searches": 1, "cached": 0, "answered": 1, "failed": 0}
    (sent,) = offline_fetch
    assert "gscoord=50.1" in sent
    # Kept beside the runs, never in the run.
    assert open_run(run).documents() == held
    _, again = _early(capsys, run)
    assert again["data"]["early"]["cached"] == 1 and len(offline_fetch) == 1


def test_the_early_search_of_a_single_day_is_the_whole_route_and_needs_no_outline(
    capsys, tmp_path, single_day_gpx, offline_fetch
):
    run = _staged_run(capsys, tmp_path, single_day_gpx, 65, extra=SIGHTS, days=1)

    code, envelope = _early(capsys, run)

    assert code == EXIT_OK, envelope
    assert (envelope["data"]["from_km"], envelope["data"]["to_km"]) == (0.0, 64.65)
    assert envelope["data"]["early"]["answered"] == len(offline_fetch) == 2


def test_the_early_search_waits_for_the_second_part_of_the_map_search(
    capsys, tmp_path, single_day_gpx, offline_fetch
):
    run = _staged_run(capsys, tmp_path, single_day_gpx, 65, extra=SIGHTS, days=1)
    opened = open_run(run)
    path = opened.latest_document("places")["path"]
    opened.write_document(
        "places", opened.read_json(path), directory="places", parameters={"first_group": True}
    )

    code, envelope = _early(capsys, run)

    assert code == EXIT_INPUT_ERROR and _issue_codes(envelope) == {"early_search_too_soon"}
    assert "natural places" in envelope["message"] and offline_fetch == []


def test_the_early_search_takes_no_other_day_and_no_part(capsys, tmp_path, offline_fetch):
    run = _run_with_places(capsys, tmp_path)
    code, envelope = _early(capsys, run, "--day", "2")
    assert code == EXIT_INPUT_ERROR and _issue_codes(envelope) == {"invalid_arguments"}
    code, envelope = _run_exiting(
        capsys, "prefetch-references", "--early", "--part", "picks", "--run", run
    )
    assert code == EXIT_INPUT_ERROR and _issue_codes(envelope) == {"invalid_arguments"}
    assert offline_fetch == []


def test_a_replay_searches_for_nothing_early(capsys, tmp_path, monkeypatch, no_network):
    """D-100: it has no cache to fill, and a recording would be missing."""
    run = _run_with_places(capsys, tmp_path)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(tmp_path / "empty"))
    code, envelope = _early(capsys, run)
    assert code == EXIT_OK, envelope
    assert envelope["data"]["early"]["searches"] == 0


# --- D-100: the prefetch answered from recordings -----------------------------------

SUMMARY_URL = "https://pl.wikipedia.org/api/rest_v1/page/summary/Zamek"


def test_a_prefetch_with_no_recording_is_recording_missing_and_sends_nothing(
    capsys, tmp_path, monkeypatch, no_network
):
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(tmp_path / "empty"))

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"recording_missing"}  # not a failed fetch
    assert open_run(run).latest_document("prefetch") is None


def test_a_recorded_summary_is_served_with_the_time_it_was_fetched(
    capsys, tmp_path, monkeypatch, no_network
):
    """An authored stand-in: no third party's page is kept as a fixture."""
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    attempt = {
        "status": 200,
        "content_type": "application/json",
        "body": SUMMARY,
        "fetched_at": "2026-11-20T10:00:00+00:00",
    }
    (recordings / recording_name("prefetch", SUMMARY_URL)).write_text(
        json.dumps(recording("prefetch", SUMMARY_URL, [attempt], attempt["fetched_at"], "a test"))
    )
    # The linkless sights' one geosearch: refused once, then answered.
    search = geosearch_url("pl", 0.0, 0.0)
    refused = {
        "status": 200,
        "content_type": "application/json",
        "body": json.dumps({"error": {"code": "cirrussearch-too-busy-error", "info": "busy"}}),
        "fetched_at": "2026-11-20T10:00:01+00:00",
    }
    answered = {**refused, "body": GEOSEARCH, "fetched_at": "2026-11-20T10:00:06+00:00"}
    (recordings / recording_name("prefetch", search)).write_text(
        json.dumps(recording("prefetch", search, [refused, answered], "2026-11-20", "a test"))
    )
    run = _run_with_places(capsys, tmp_path)
    _run(capsys, "rank-candidates", "--run", run)
    monkeypatch.setenv("GPX_TO_TRIP_RECORDINGS", str(recordings))

    code, envelope = _run(capsys, "prefetch-references", "--run", run)

    assert code == EXIT_OK, envelope
    assert envelope["data"]["fetched"][0]["first_line"] == "Zamek is a ruined castle."
    document = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert document["sources"][0]["retrieved_at"].startswith("2026-11-20T10:00:00")
    attempts = document["geosearches"][0]["attempts"]
    assert [a["error_code"] for a in attempts] == ["cirrussearch-too-busy-error", None]
    assert attempts[1]["at"].startswith("2026-11-20T10:00:06")
    call = [e for e in _events(run) if e.get("command") == "prefetch-references"][-1]
    assert call["replayed"] == str(recordings)


def test_a_session_with_the_prefetch_off_fetches_nothing(capsys, tmp_path, monkeypatch):
    run = _run_with_places(capsys, tmp_path)
    monkeypatch.setenv("GPX_TO_TRIP_PREFETCH", "off")
    code, envelope = _run(capsys, "prefetch-references", "--run", run)
    assert code == 0, envelope
    assert envelope["status"] == "ok"
    assert envelope["data"]["prefetch"] == "off"
    assert not list(Path(run).glob("workers/prefetch*"))
