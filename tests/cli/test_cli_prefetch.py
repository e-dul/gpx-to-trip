"""prefetch-references: the fetch, its records, and the prefetch answered from recordings (D-80, D-100)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from helpers.cli_helpers import (
    GEOSEARCH,
    SUMMARY,
    _events,
    _issue_codes,
    _run,
    _run_with_places,
)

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
