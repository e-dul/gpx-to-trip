"""Tests for query building, chunking, and the HTTP behaviour.

The transport is injected, so the suite never reaches the network. One test is
marked ``network`` and is deselected by default; it is there to be run
deliberately against a real endpoint.
"""

from __future__ import annotations

import itertools
import json
import urllib.error
from pathlib import Path

import pytest

from gpx_to_trip.geo import Point
from gpx_to_trip.overpass import (
    DEFAULT_RETRY_AFTER_S,
    OverpassError,
    OverpassRateLimited,
    OverpassUnavailable,
    build_query,
    chunk_track,
    fetch,
)
from gpx_to_trip.places import CATEGORIES

FIXTURES = Path(__file__).parent / "fixtures" / "overpass"


def _line(count: int = 10) -> list[Point]:
    return [Point(49.4717 + i * 0.0018, 20.0192) for i in range(count)]


def _http_error(code: int, headers: dict | None = None) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url="https://example.invalid/api",
        code=code,
        msg="Too Many Requests",
        hdrs=headers or {},
        fp=None,
    )


# --- query building ----------------------------------------------------------


def test_query_searches_a_corridor_around_the_whole_line():
    """One request per stretch, not one per track point."""
    query = build_query(CATEGORIES["water"], _line(4))

    assert "[out:json][timeout:120];" in query
    assert "(around:400,49.471700,20.019200,49.473500,20.019200," in query
    assert query.count("around:") == 2  # one per tag filter in the category


def test_query_asks_for_ways_and_relations_by_their_centre():
    """A node-only query would miss most campsites and many guest houses."""
    query = build_query(CATEGORIES["overnight"], _line(3))

    assert query.startswith("[out:json]")
    assert "nwr[" in query
    assert "node[" not in query
    assert query.rstrip().endswith("out center tags;")


def test_a_value_free_filter_matches_any_value():
    query = build_query(CATEGORIES["attraction"], _line(2))
    assert '["historic"]' in query
    assert '["tourism"~"^(attraction|viewpoint|museum|artwork)$"]' in query


def test_query_needs_a_line():
    with pytest.raises(ValueError):
        build_query(CATEGORIES["water"], [])


# --- chunking ----------------------------------------------------------------


def test_chunks_cover_the_route_without_a_seam():
    """Consecutive chunks share a vertex, so no place falls between them."""
    line = [Point(49.0 + i * 0.01, 20.0) for i in range(60)]  # about 66 km
    chunks = chunk_track(line, chunk_km=20.0)

    assert len(chunks) > 1
    assert chunks[0].from_km == 0.0
    for earlier, later in itertools.pairwise(chunks):
        assert earlier.to_km == pytest.approx(later.from_km)
        assert earlier.line[-1] == later.line[0]
    assert chunks[-1].line[-1] == line[-1]


def test_a_short_route_is_one_chunk():
    chunks = chunk_track(_line(5), chunk_km=50.0)
    assert len(chunks) == 1
    assert chunks[0].line == _line(5)


def test_chunking_rejects_a_non_positive_length():
    with pytest.raises(ValueError):
        chunk_track(_line(), chunk_km=0.0)


# --- fetching ----------------------------------------------------------------


def test_fetch_returns_the_parsed_response_and_the_raw_body():
    """The raw body is kept as evidence, so a parsing bug stays visible."""
    body = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
    parsed, raw = fetch("https://example.invalid/api", "query", transport=lambda *_: body)

    assert raw == body
    assert [element["id"] for element in parsed["elements"]] == [1001, 1002]


def test_fetch_retries_once_after_a_rate_limit():
    body = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    attempts = []
    waited = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        if len(attempts) == 1:
            raise _http_error(429, {"Retry-After": "2"})
        return body

    parsed, _ = fetch(
        "https://example.invalid/api", "query", transport=transport, sleep=waited.append
    )

    assert len(attempts) == 2
    assert waited == [2.0]
    assert parsed["elements"] == []


def test_fetch_waits_a_default_when_the_server_names_no_delay():
    waited = []

    def transport(endpoint: str, query: str) -> str:
        if not waited:
            raise _http_error(429)
        return (FIXTURES / "empty.json").read_text(encoding="utf-8")

    fetch("https://example.invalid/api", "query", transport=transport, sleep=waited.append)
    assert waited == [DEFAULT_RETRY_AFTER_S]


def test_fetch_gives_up_after_a_second_rate_limit():
    """Waiting longer would hold a slot the server is asking us to release."""

    def transport(endpoint: str, query: str) -> str:
        raise _http_error(429)

    with pytest.raises(OverpassRateLimited):
        fetch("https://example.invalid/api", "query", transport=transport, sleep=lambda _: None)


def test_a_rejected_query_is_not_retried():
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        raise _http_error(400)

    with pytest.raises(OverpassError):
        fetch("https://example.invalid/api", "query", transport=transport)
    assert len(attempts) == 1


def test_an_unreachable_server_is_retried_then_reported():
    """A dropped connection is no more final than a 503, so it gets one retry."""
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        raise OSError("connection refused")

    with pytest.raises(OverpassUnavailable, match="could not be reached"):
        fetch("https://example.invalid/api", "query", transport=transport, sleep=lambda _: None)
    assert len(attempts) == 2


@pytest.mark.parametrize("status", [502, 503, 504])
def test_a_gateway_error_is_retried(status):
    """What a loaded public instance returns instead of an answer."""
    body = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        if len(attempts) == 1:
            raise _http_error(status)
        return body

    parsed, _ = fetch(
        "https://example.invalid/api", "query", transport=transport, sleep=lambda _: None
    )
    assert len(attempts) == 2
    assert parsed["elements"] == []


def test_a_gateway_error_twice_is_unavailable_not_rate_limited():
    """The caller acts differently on the two: try elsewhere, or back off."""

    def transport(endpoint: str, query: str) -> str:
        raise _http_error(502)

    with pytest.raises(OverpassUnavailable) as excinfo:
        fetch("https://example.invalid/api", "query", transport=transport, sleep=lambda _: None)
    assert not isinstance(excinfo.value, OverpassRateLimited)


def test_a_timeout_after_a_rate_limit_names_both_failures():
    """The message has to say what happened first, or it misleads the caller."""

    def staged(endpoint: str, query: str) -> str:
        if not staged.calls:
            staged.calls.append(1)
            raise _http_error(429)
        raise TimeoutError("read timed out")

    staged.calls = []
    with pytest.raises(OverpassUnavailable, match="HTTP 429"):
        fetch("https://example.invalid/api", "query", transport=staged, sleep=lambda _: None)


def test_a_non_json_response_is_an_overpass_error():
    with pytest.raises(OverpassError, match="not JSON"):
        fetch("https://example.invalid/api", "query", transport=lambda *_: "<html>error</html>")


def test_a_response_without_elements_is_an_error_not_an_empty_result():
    """Overpass reports a rejected query as a remark with no elements."""
    remark = json.dumps({"version": 0.6, "remark": "runtime error: Query timed out"})

    with pytest.raises(OverpassError, match="timed out"):
        fetch("https://example.invalid/api", "query", transport=lambda *_: remark)


@pytest.mark.network
def test_live_endpoint_answers_a_small_query():
    """Run deliberately: `uv run pytest -m network`. Hits a public server."""
    from gpx_to_trip.overpass import DEFAULT_ENDPOINT

    parsed, _ = fetch(DEFAULT_ENDPOINT, build_query(CATEGORIES["water"], _line(5)))
    assert "elements" in parsed
