"""D-100: recorded responses served in place of HTTP (gpx_to_trip.recorded)."""

from __future__ import annotations

import json
import urllib.error
from datetime import UTC, datetime
from pathlib import Path

import pytest

from gpx_to_trip import overpass
from gpx_to_trip.constants.network import DELAYS_ENVIRONMENT, ENVIRONMENT
from gpx_to_trip.recorded import (
    RecordingMissing,
    Replay,
    from_environment,
    recording,
    recording_name,
)

QUERY = '[out:json];nwr["amenity"="cafe"](around:100,50.0,16.0);out center;'
ANSWER = json.dumps({"elements": [{"type": "node", "id": 1, "lat": 50.0, "lon": 16.0}]})
EMPTY = json.dumps({"elements": []})
AT = "2026-11-13T18:49:58.000000+00:00"


def _keep(directory: Path, service: str, key: str, *attempts: dict) -> Path:
    path = directory / recording_name(service, key)
    path.write_text(json.dumps(recording(service, key, list(attempts), AT, "a test")))
    return path


def _answer(body: str = ANSWER, at: str = AT) -> dict:
    return {"status": 200, "body": body, "fetched_at": at}


def test_attempts_are_served_in_order_and_a_request_past_the_last_is_a_miss(tmp_path):
    _keep(
        tmp_path,
        "overpass",
        QUERY,
        {"status": 504, "retry_after": 2},
        {"error": "timed out"},
        _answer(),
    )
    replay = Replay(tmp_path)

    with pytest.raises(urllib.error.HTTPError) as first:
        replay.overpass("https://anywhere", QUERY)
    assert first.value.code == 504
    assert first.value.headers.get("Retry-After") == "2"
    with pytest.raises(urllib.error.URLError, match="timed out"):
        replay.overpass("https://anywhere", QUERY)
    assert replay.overpass("https://elsewhere", QUERY) == ANSWER
    assert replay.clock() == datetime(2026, 11, 13, 18, 49, 58, tzinfo=UTC)
    with pytest.raises(RecordingMissing, match="holds 3 attempt"):
        replay.overpass("https://anywhere", QUERY)


def test_a_key_with_no_recording_is_a_miss_and_nothing_the_callers_catch(tmp_path):
    with pytest.raises(RecordingMissing) as missing:
        Replay(tmp_path).overpass("https://anywhere", QUERY)

    assert "The request was not sent" in str(missing.value)
    # Each of these becomes a retry, a failed category or a failed fetch where it is caught.
    assert not isinstance(
        missing.value, OSError | overpass.OverpassError | LookupError | ValueError
    )


def test_a_recording_answers_its_own_key_only(tmp_path):
    path = _keep(tmp_path, "overpass", QUERY, _answer())
    edited = json.loads(path.read_text())
    edited["key"] = QUERY + " "
    path.write_text(json.dumps(edited))

    with pytest.raises(RecordingMissing):
        Replay(tmp_path).overpass("https://anywhere", QUERY)


def test_fetch_retries_a_recorded_504_and_confirms_a_recorded_empty(tmp_path):
    """Below the cache: the retry and the confirmation run against a replay as against a server."""
    _keep(tmp_path, "overpass", QUERY, {"status": 504}, _answer())
    _keep(tmp_path, "overpass", QUERY + "x", _answer(EMPTY), _answer(EMPTY))
    _keep(tmp_path, "status", overpass.status_url("https://anywhere"), _answer("Rate limit: 0"))
    replay = Replay(tmp_path)

    retried: list[dict[str, str]] = []
    result = overpass.fetch_cached(
        "https://anywhere",
        QUERY,
        transport=replay.overpass,
        sleep=replay.sleep,
        clock=replay.clock,
        attempts=retried,
    )
    confirmed: list[dict[str, str]] = []
    empty = overpass.fetch_cached(
        "https://anywhere",
        QUERY + "x",
        transport=replay.overpass,
        sleep=replay.sleep,
        clock=replay.clock,
        attempts=confirmed,
        status=replay.status,
    )

    assert retried == [{"outcome": "failed", "error": "HTTP 504"}, {"outcome": "ok"}]
    assert result.elements == 1 and not result.cached
    assert result.retrieved_at == datetime.fromisoformat(AT)
    assert confirmed == [
        {"outcome": "empty"},
        {"outcome": "empty"},
        {"outcome": "status", "reading": "free", "said": "Rate limit: 0"},
    ]
    assert empty.elements == 0


def test_a_recorded_status_page_at_capacity_fails_the_empty_answer(tmp_path):
    """D-20 against a replay: the status page is a request like the others, from its recording."""
    endpoint = "https://anywhere/api/interpreter"
    _keep(tmp_path, "overpass", QUERY, _answer(EMPTY), _answer(EMPTY))
    _keep(tmp_path, "status", "https://anywhere/api/status", {"status": 502})
    replay = Replay(tmp_path)

    with pytest.raises(overpass.OverpassBusy, match="HTTP 502"):
        overpass.fetch(
            endpoint, QUERY, transport=replay.overpass, sleep=replay.sleep, status=replay.status
        )


def test_an_empty_answer_recorded_once_is_a_miss_at_its_confirmation(tmp_path):
    """A recording too short for the confirmation is a hole, not a confirmed zero."""
    _keep(tmp_path, "overpass", QUERY, _answer(EMPTY))
    replay = Replay(tmp_path)

    with pytest.raises(RecordingMissing, match="request 2"):
        overpass.fetch("https://anywhere", QUERY, transport=replay.overpass, sleep=replay.sleep)


def test_the_prefetch_takes_a_recorded_page_and_a_recorded_refusal(tmp_path):
    url = "https://zamek.example/"
    _keep(
        tmp_path, "prefetch", url, {**_answer("<title>Zamek</title>"), "content_type": "text/html"}
    )
    _keep(tmp_path, "prefetch", url + "gone", {"status": 404})
    replay = Replay(tmp_path)

    assert replay.prefetch(url, 10.0) == (200, "text/html", "<title>Zamek</title>")
    with pytest.raises(urllib.error.HTTPError):
        replay.prefetch(url + "gone", 10.0)


@pytest.mark.parametrize(
    ("attempts", "problem"),
    [
        ([], "at least one attempt"),
        ([{"status": 200}], "has no body"),
        ([{"body": "x"}], "neither a status nor an error"),
        ([{"error": "lost", "status": 504}], "no status or body"),
    ],
)
def test_a_malformed_recording_is_refused(attempts, problem):
    with pytest.raises(ValueError, match=problem):
        recording("overpass", QUERY, attempts, AT, "a test")
    with pytest.raises(ValueError, match="service"):
        recording("wikipedia", QUERY, [_answer()], AT, "a test")


def test_the_environment_names_the_recordings_or_nothing(tmp_path):
    assert from_environment({}) is None
    assert from_environment({ENVIRONMENT: ""}) is None
    assert from_environment({ENVIRONMENT: str(tmp_path)}).directory == tmp_path


def test_an_answer_is_held_back_for_as_long_as_the_server_took_only_when_asked(tmp_path):
    _keep(
        tmp_path, "overpass", QUERY, {"status": 504, "took_s": 3.0}, {**_answer(), "took_s": 41.5}
    )
    _keep(tmp_path, "prefetch", "https://a.example", _answer())
    held: list[float] = []
    replay = Replay(tmp_path, held.append)

    with pytest.raises(urllib.error.HTTPError):
        replay.overpass("https://anywhere", QUERY)
    assert replay.overpass("https://anywhere", QUERY) == ANSWER
    replay.prefetch("https://a.example", 5.0)
    assert held == [3.0, 41.5]

    here = {ENVIRONMENT: str(tmp_path)}
    assert from_environment(here).hold is None
    assert from_environment({**here, DELAYS_ENVIRONMENT: "on"}).hold is not None


def test_an_answer_with_no_time_is_a_miss_where_delays_are_asked_for(tmp_path):
    _keep(tmp_path, "overpass", QUERY, _answer())

    with pytest.raises(RecordingMissing, match="holds no took_s"):
        Replay(tmp_path, lambda seconds: None).overpass("https://anywhere", QUERY)
