"""Tests for query building, chunking, and the HTTP behaviour.

The transport is injected, so the suite never reaches the network. One test is
marked ``network`` and is deselected by default; it is there to be run
deliberately against a real endpoint.
"""

from __future__ import annotations

import itertools
import json
import subprocess
import sys
import urllib.error
from datetime import UTC, datetime
from math import asin, atan2, cos, degrees, radians, sin
from pathlib import Path

import pytest
from helpers.paths import FIXTURES as TEST_FIXTURES
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.network import BODY_HEAD_CHARS, DEFAULT_RETRY_AFTER_S, RETRY_DELAYS_S
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass import (
    Hold,
    OverpassBusy,
    OverpassError,
    OverpassIncomplete,
    OverpassRateLimited,
    OverpassUnavailable,
    broad_queries,
    build_query,
    category_share,
    chunk_segments,
    fetch,
    filter_count,
    group_queries,
    max_boxes_for,
    read_status,
    status_url,
)
from gpx_to_trip.types.network import FetchResult
from gpx_to_trip.utils.geo import (
    BoundingBox,
    Point,
    Segment,
    cumulative_distances_m,
    haversine_m,
    padded_box,
    track_segments,
)

FIXTURES = TEST_FIXTURES / "overpass"


def _free(url: str) -> str:
    """A status page read 2026-12-22 (ovp.dresel.systems), its caller's address zeroed."""
    return (FIXTURES / "status-free.txt").read_text(encoding="utf-8")


def _line(count: int = 10) -> list[Point]:
    return [Point(49.4717 + i * 0.0018, 20.0192) for i in range(count)]


def _boxes(count: int = 2) -> list[BoundingBox]:
    """``count`` rectangles over consecutive pairs of ``_line`` points, at 400 m."""
    line = _line(count + 1)
    return [padded_box(line[i : i + 2], 400.0) for i in range(count)]


def _http_error(code: int, headers: dict | None = None) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url="https://example.invalid/api",
        code=code,
        msg="Too Many Requests",
        hdrs=headers or {},
        fp=None,
    )


# --- query building ----------------------------------------------------------


def test_query_searches_one_rectangle_per_stretch_per_filter():
    """One statement per exact filter per rectangle, in ``(south,west,north,east)`` (D-11)."""
    boxes = _boxes(4)
    query = build_query(CATEGORIES["toilets"], boxes)

    assert "[out:json][timeout:120];" in query
    assert "around:" not in query
    assert query.count("nwr[") == 4 * filter_count(CATEGORIES["toilets"])
    assert 'nwr["amenity"="toilets"](49.468102,20.013663,49.477098,20.024737);' in query


def test_a_rectangles_edges_are_rounded_outward():
    """Rounding to six decimals never takes a point out of a rectangle."""
    box = BoundingBox(
        min_lat=50.1234567, min_lon=16.1234561, max_lat=50.2234561, max_lon=16.2234567
    )
    query = build_query(CATEGORIES["toilets"], [box])
    assert "(50.123456,16.123456,50.223457,16.223457);" in query


def test_every_value_is_matched_exactly_never_by_regex():
    """A regex selected the same objects at up to 17 times the cost (D-51)."""
    for name, category in CATEGORIES.items():
        query = build_query(category, _boxes(2))
        assert "~" not in query, name
        assert query.count("nwr[") == 2 * filter_count(category), name

    water = build_query(CATEGORIES["water"], _boxes(1))
    assert '["amenity"="drinking_water"]' in water
    assert '["amenity"="water_point"]' in water
    assert '["man_made"="water_tap"]' in water


def test_query_asks_for_ways_and_relations_by_their_centre():
    """A node-only query would miss most campsites and many guest houses."""
    query = build_query(CATEGORIES["overnight"], _boxes(3))

    assert query.startswith("[out:json]")
    assert "nwr[" in query
    assert "node[" not in query
    assert query.rstrip().endswith("out center tags;")


def test_a_value_free_filter_matches_any_value():
    query = build_query(CATEGORIES["attraction"], _boxes(2))
    assert 'nwr["historic"]["historic"!="building"](' in query
    assert '["tourism"="viewpoint"]' in query


def test_what_is_never_researched_is_left_out_by_the_query():
    """Unnamed water and unnamed historic buildings are not fetched (D-84).

    A narrowing is part of its filter's statement and adds none (D-51).
    """
    natural = build_query(CATEGORIES["natural"], _boxes(1))
    assert (
        'nwr["natural"="water"]["name"]["water"!="wastewater"]["water"!="basin"]'
        '["water"!="river"]["water"!="stream"]["water"!="canal"]('
    ) in natural
    assert 'nwr["natural"="peak"](' in natural
    attraction = build_query(CATEGORIES["attraction"], _boxes(1))
    assert 'nwr["historic"="building"]["name"](' in attraction
    assert filter_count(CATEGORIES["attraction"]) == 6
    assert attraction.count("nwr[") == 6


def test_query_needs_a_rectangle():
    with pytest.raises(ValueError):
        build_query(CATEGORIES["water"], [])


# --- rectangles --------------------------------------------------------------


def _wiggly_track(count: int = 400) -> list[Point]:
    """A track that bends, so a rectangle has corners the track does not reach."""
    return [
        Point(49.4717 + i * 0.00018, 20.0192 + (0.0012 if i % 2 else -0.0012)) for i in range(count)
    ]


def test_a_padded_box_holds_every_point_within_the_radius_of_the_track():
    """Every point at the radius from a track point, in every direction, is inside."""
    track = [Point(50.5, 16.6), Point(50.55, 16.7), Point(50.62, 16.65)]
    radius_m = 2500.0
    box = padded_box(track, radius_m)
    for point in track:
        for bearing in range(0, 360, 15):
            # A point radius_m away from ``point`` on ``bearing``, on the sphere.
            d = radius_m * (1 - 1e-9) / 6371008.8
            lat1, lon1, b = radians(point.lat), radians(point.lon), radians(bearing)
            lat2 = asin(sin(lat1) * cos(d) + cos(lat1) * sin(d) * cos(b))
            lon2 = lon1 + atan2(sin(b) * sin(d) * cos(lat1), cos(d) - sin(lat1) * sin(lat2))
            edge = Point(degrees(lat2), degrees(lon2))
            assert haversine_m(point, edge) <= radius_m
            assert box.min_lat <= edge.lat <= box.max_lat, bearing
            assert box.min_lon <= edge.lon <= box.max_lon, bearing


def test_segments_cover_the_route_without_a_seam():
    """Consecutive stretches share their boundary point, so no place falls between them."""
    track = _wiggly_track(2000)
    distances = cumulative_distances_m(track)
    segments = track_segments(track, distances, 600.0, segment_km=5.0)

    assert len(segments) > 1
    assert segments[0].from_km == 0.0
    for earlier, later in itertools.pairwise(segments):
        assert earlier.to_km == pytest.approx(later.from_km)
        assert earlier.to_km - earlier.from_km <= 5.0 + 1e-9
    assert segments[-1].to_km == pytest.approx(distances[-1] / 1000.0)


def test_every_track_point_lies_a_radius_inside_its_rectangle():
    track = _wiggly_track(2000)
    distances = cumulative_distances_m(track)
    radius_m = 600.0
    for segment in track_segments(track, distances, radius_m, segment_km=5.0):
        inside = [
            p
            for p, at_m in zip(track, distances, strict=True)
            if segment.from_km * 1000.0 <= at_m <= segment.to_km * 1000.0
        ]
        assert inside
        for point in inside:
            assert segment.box.min_lat < point.lat < segment.box.max_lat
            assert segment.box.min_lon < point.lon < segment.box.max_lon


def test_a_gap_longer_than_a_stretch_still_joins_its_two_points():
    track = [Point(50.0, 16.0), Point(50.2, 16.0), Point(50.21, 16.0)]  # 22 km, then 1 km
    segments = track_segments(track, cumulative_distances_m(track), 400.0, segment_km=10.0)
    assert [(round(s.from_km), round(s.to_km)) for s in segments] == [(0, 22), (22, 23)]


def test_a_single_point_is_one_rectangle():
    segments = track_segments([Point(50.0, 16.0)], [0.0], 400.0, segment_km=10.0)
    assert len(segments) == 1 and segments[0].from_km == segments[0].to_km == 0.0


def test_segments_refuse_what_is_not_a_track():
    with pytest.raises(ValueError, match="positive"):
        track_segments(_line(3), [0.0, 1.0, 2.0], 400.0, segment_km=0.0)
    with pytest.raises(ValueError, match="one distance per point"):
        track_segments(_line(3), [0.0], 400.0, segment_km=10.0)
    with pytest.raises(ValueError, match="at least one"):
        track_segments([], [], 400.0, segment_km=10.0)


# --- chunking ----------------------------------------------------------------


def test_chunks_take_the_segments_in_order_and_report_their_span():
    track = _wiggly_track(2000)
    segments = track_segments(track, cumulative_distances_m(track), 600.0, segment_km=2.0)
    chunks = chunk_segments(segments, max_boxes=5)

    assert len(chunks) > 1
    assert [box for chunk in chunks for box in chunk.boxes] == [s.box for s in segments]
    assert all(len(chunk.boxes) <= 5 for chunk in chunks)
    for earlier, later in itertools.pairwise(chunks):
        assert earlier.to_km == pytest.approx(later.from_km)
    assert chunks[-1].to_km == segments[-1].to_km
    assert [chunk.index for chunk in chunks] == list(range(1, len(chunks) + 1))


def test_a_chunk_holds_no_more_statements_than_the_budget_allows():
    """The budget is per request, so every chunk of every category obeys it.

    Counted off the query itself rather than recomputed from the same
    arithmetic the split used.
    """
    track = _wiggly_track(4000)
    distances = cumulative_distances_m(track)
    for name, category in CATEGORIES.items():
        segments = track_segments(track, distances, category.radius_m, segment_km=1.0)
        for request in group_queries(category, segments, query_budget=60):
            assert request.query.count("nwr[") <= 60, f"{name} chunk {request.chunk.index}"


def test_a_budget_too_small_for_one_rectangle_is_refused():
    """``rest`` carries the most tag filters, so a low budget starves it first."""
    filters = filter_count(CATEGORIES["rest"])
    assert max_boxes_for(CATEGORIES["rest"], query_budget=filters) == 1
    with pytest.raises(ValueError, match="cannot hold one rectangle"):
        max_boxes_for(CATEGORIES["rest"], query_budget=filters - 1)


def test_the_split_of_the_example_track_is_the_one_the_cache_was_built_for():
    """The cache is keyed on the query text, so a split change strands entries.

    D-11's rectangles stranded every entry once, deliberately. These are the
    rectangle counts of ``example/single-day.gpx``, so a later change that
    moves one -- and silently re-queries a free public service -- fails here
    first and says which category moved.
    """
    track = load_track("example/single-day.gpx").points
    distances = cumulative_distances_m(track)
    for name, category in CATEGORIES.items():
        segments = track_segments(track, distances, category.radius_m, segment_km=10.0)
        requests = group_queries(category, segments)
        assert [len(r.chunk.boxes) for r in requests] == [7], name


def test_a_tag_group_is_named_after_its_category():
    """A source id is ``osm-<group>-<chunk>`` and is read back to its category by
    the prefix ``osm-<category>-`` (``stops.discovered_places``)."""
    names = [group.name for category in CATEGORIES.values() for group in category.groups]
    assert len(names) == len(set(names))
    for name, category in CATEGORIES.items():
        assert category.groups[0].name == name
        for group in category.groups[1:]:
            assert group.name.startswith(f"{name}-"), group.name


# --- fetching ----------------------------------------------------------------


def test_fetch_returns_the_parsed_response_and_the_raw_body():
    """The raw body is kept as evidence, so a parsing bug stays visible."""
    body = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
    parsed, raw = fetch("https://example.invalid/api", "query", transport=lambda *_: body)

    assert raw == body
    assert [element["id"] for element in parsed["elements"]] == [1001, 1002]


def test_fetch_retries_once_after_a_rate_limit():
    body = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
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
    assert parsed["elements"]


def test_fetch_waits_a_default_when_the_server_names_no_delay():
    waited = []

    def transport(endpoint: str, query: str) -> str:
        if not waited:
            raise _http_error(429)
        return (FIXTURES / "water-1.json").read_text(encoding="utf-8")

    fetch("https://example.invalid/api", "query", transport=transport, sleep=waited.append)
    assert waited == [DEFAULT_RETRY_AFTER_S]


def test_an_empty_answer_is_asked_again_before_it_is_believed():
    """A server at capacity answers 200 with no elements and no remark.

    That arrives as a count of zero -- a false negative in the one direction
    this project must not be wrong in -- so it is re-queried.
    """
    empty = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    full = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
    attempts = []
    waited = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        return empty if len(attempts) == 1 else full

    parsed, raw = fetch(
        "https://example.invalid/api", "query", transport=transport, sleep=waited.append
    )

    assert len(attempts) == 2
    assert waited == [DEFAULT_RETRY_AFTER_S]
    assert [element["id"] for element in parsed["elements"]] == [1001, 1002]
    assert raw == full


def test_a_confirmed_empty_answer_stands():
    """A route that really has no water must still be able to report none."""
    empty = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        return empty

    parsed, _ = fetch(
        "https://example.invalid/api",
        "query",
        transport=transport,
        sleep=lambda _: None,
        status=_free,
    )

    assert len(attempts) == 2
    assert parsed["elements"] == []


@pytest.mark.parametrize(
    ("page", "reading", "said"),
    [
        (_http_error(502), "busy", "HTTP 502"),
        (_http_error(504), "busy", "HTTP 504"),
        (TimeoutError("timed out"), "busy", "timed out"),
        (urllib.error.URLError("connection reset"), "busy", "<urlopen error connection reset>"),
        ("status-free.txt", "free", "Rate limit: 4; 4 slots available now."),
        ("status-no-limit.txt", "free", "Rate limit: 0"),
        (_http_error(404), "unread", "HTTP 404"),
        ("<html><body>Welcome</body></html>", "unread", "<html><body>Welcome</body></html>"),
    ],
)
def test_a_second_empty_answer_is_read_against_the_servers_status(page, reading, said):
    """D-20: a status page failing as a gateway fails makes the empty answer a failure."""
    empty = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    asked: list[str] = []

    def status(url: str) -> str:
        asked.append(url)
        if isinstance(page, BaseException):
            raise page
        return (FIXTURES / page).read_text(encoding="utf-8") if page.endswith(".txt") else page

    attempts = []

    def call():
        return fetch(
            "https://example.invalid/api/interpreter",
            "query",
            transport=lambda endpoint, query: empty,
            sleep=lambda _: None,
            attempts=attempts,
            status=status,
        )

    if reading == "busy":
        with pytest.raises(OverpassBusy, match="not a zero"):
            call()
    else:
        assert call()[0]["elements"] == []
    assert asked == ["https://example.invalid/api/status"]
    assert attempts[-1] == {"outcome": "status", "reading": reading, "said": said}
    assert [attempt["outcome"] for attempt in attempts] == ["empty", "empty", "status"]


def test_an_answer_with_elements_or_a_first_empty_one_asks_no_status():
    """One request on the empty path, after the second answer, and none elsewhere."""
    empty = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    water = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
    answers = [water, empty, water]

    def status(url: str) -> str:
        raise AssertionError("the status page was asked")

    for _ in range(2):
        parsed, _ = fetch(
            "https://example.invalid/api/interpreter",
            "query",
            transport=lambda endpoint, query: answers.pop(0),
            sleep=lambda _: None,
            status=status,
        )
        assert parsed["elements"]


def test_a_status_page_keeps_its_limit_and_never_the_callers_address():
    page = (FIXTURES / "status-free.txt").read_text(encoding="utf-8")

    reading, said = read_status(page.replace("Connected as: 0", "Connected as: 1394143882"))

    assert reading == "free"
    assert "1394143882" not in said
    assert status_url("https://overpass-api.de/api/interpreter") == (
        "https://overpass-api.de/api/status"
    )


@pytest.mark.parametrize(
    ("answers", "error", "outcomes"),
    [
        (["empty", 504, 504, 504, 504], OverpassUnavailable, ["empty"] + ["failed"] * 4),
        (["empty", 429, 429], OverpassRateLimited, ["empty", "failed", "failed"]),
        (
            ["empty", TimeoutError, TimeoutError, TimeoutError, TimeoutError],
            OverpassUnavailable,
            ["empty"] + ["failed"] * 4,
        ),
        (["empty", 400], OverpassError, ["empty", "failed"]),
        (["empty", "remark"], OverpassIncomplete, ["empty", "failed"]),
        (["empty", "not json"], OverpassError, ["empty", "failed"]),
    ],
)
def test_an_unconfirmed_empty_answer_fails_and_is_never_a_zero(answers, error, outcomes):
    """D-20: the confirmation is a request like any other, with the same retries."""
    left = list(answers)

    def transport(endpoint: str, query: str) -> str:
        answer = left.pop(0)
        if isinstance(answer, int):
            raise _http_error(answer)
        if answer is TimeoutError:
            raise TimeoutError("timed out")
        if answer == "empty":
            return (FIXTURES / "empty.json").read_text(encoding="utf-8")
        if answer == "remark":
            return json.dumps({"elements": [], "remark": "runtime error: Query timed out"})
        return answer

    attempts = []
    with pytest.raises(error):
        fetch(
            "https://example.invalid/api",
            "query",
            transport=transport,
            sleep=lambda _: None,
            attempts=attempts,
        )

    assert not left
    assert [attempt["outcome"] for attempt in attempts] == outcomes
    assert all(attempt["error"] for attempt in attempts[1:])


def test_the_confirmation_has_its_own_retry_after_a_retried_first_answer():
    """Two questions, each with its own retries, each request recorded."""
    empty = (FIXTURES / "empty.json").read_text(encoding="utf-8")
    left = [504, empty, 503, empty]

    def transport(endpoint: str, query: str) -> str:
        answer = left.pop(0)
        if isinstance(answer, int):
            raise _http_error(answer)
        return answer

    attempts = []
    parsed, _ = fetch(
        "https://example.invalid/api",
        "query",
        transport=transport,
        sleep=lambda _: None,
        attempts=attempts,
        status=_free,
    )

    assert parsed["elements"] == []
    assert attempts == [
        {"outcome": "failed", "error": "HTTP 504"},
        {"outcome": "empty"},
        {"outcome": "failed", "error": "HTTP 503"},
        {"outcome": "empty"},
        {"outcome": "status", "reading": "free", "said": "Rate limit: 4; 4 slots available now."},
    ]


def test_an_answer_with_elements_is_not_queried_twice():
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        return (FIXTURES / "water-1.json").read_text(encoding="utf-8")

    fetch("https://example.invalid/api", "query", transport=transport, sleep=lambda _: None)
    assert len(attempts) == 1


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
    """A dropped connection is no more final than a 503, so it gets the same retries."""
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        raise OSError("connection refused")

    with pytest.raises(OverpassUnavailable, match="could not be reached"):
        fetch("https://example.invalid/api", "query", transport=transport, sleep=lambda _: None)
    assert len(attempts) == 1 + len(RETRY_DELAYS_S)


@pytest.mark.parametrize("status", [502, 503, 504])
def test_a_gateway_error_is_retried(status):
    """What a loaded public instance returns instead of an answer."""
    body = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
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
    assert parsed["elements"]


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


def test_a_gateway_fault_is_retried_at_doubling_waits_then_unavailable():
    """D-11: a full queue takes longer to clear than one short wait."""
    waited = []
    sent = []

    def transport(endpoint: str, query: str) -> str:
        sent.append(query)
        raise _http_error(504)

    with pytest.raises(OverpassUnavailable, match="3 retries over 35 s"):
        fetch("https://example.invalid/api", "query", transport=transport, sleep=waited.append)
    assert waited == [5.0, 10.0, 20.0] == list(RETRY_DELAYS_S)
    assert len(sent) == 4


def test_a_gateway_fault_clearing_on_the_last_retry_is_an_answer():
    body = (FIXTURES / "water-1.json").read_text(encoding="utf-8")
    left = [502, 504, 503, body]

    def transport(endpoint: str, query: str) -> str:
        answer = left.pop(0)
        if isinstance(answer, int):
            raise _http_error(answer)
        return answer

    parsed, _ = fetch(
        "https://example.invalid/api", "query", transport=transport, sleep=lambda _: None
    )
    assert parsed["elements"] and not left


def test_a_rate_limit_after_a_gateway_fault_takes_the_servers_wait_once():
    """A 429 waits its Retry-After within the same schedule; a second 429 ends it."""
    waited = []
    left = [504, 429, 429]

    def transport(endpoint: str, query: str) -> str:
        code = left.pop(0)
        raise _http_error(code, {"Retry-After": "7"} if code == 429 else None)

    with pytest.raises(OverpassRateLimited):
        fetch("https://example.invalid/api", "query", transport=transport, sleep=waited.append)
    assert waited == [RETRY_DELAYS_S[0], 7.0]
    assert not left


def test_a_body_that_is_not_json_is_logged_by_its_head_and_not_retried():
    """Seen twice in runs and never read: the head is what says what it was."""
    page = "<html><body>" + "too busy " * 50 + "</body></html>"
    attempts = []
    sent = []

    def transport(endpoint: str, query: str) -> str:
        sent.append(query)
        return page

    with pytest.raises(OverpassError, match="not JSON"):
        fetch("https://example.invalid/api", "query", transport=transport, attempts=attempts)
    assert len(sent) == 1
    assert attempts[0]["outcome"] == "failed"
    assert attempts[0]["body_head"] == page[:BODY_HEAD_CHARS]


def test_an_error_page_keeps_the_servers_error_in_place_of_the_head():
    """Smoke run 1 (2026-12-11): nine pages whose head held the licence preamble."""
    page = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0'
        ' Strict//EN">\n<html><head><title>OSM3S Response</title></head>\n<body>\n'
        "<p>The data included in this document is from www.openstreetmap.org. "
        + "x"
        * 200
        + '</p>\n<p><strong style="color:#FF0000">Error</strong>: runtime error: open64: 0'
        " Success /osm3s_osm_base Dispatcher_Client::request_read_and_idx::rate_limited."
        " Please check /api/status for the quota of your IP address. </p>\n</body></html>"
    )
    attempts = []

    with pytest.raises(OverpassError, match="error page, not JSON: runtime error.*rate_limited"):
        fetch("https://example.invalid/api", "query", transport=lambda *_: page, attempts=attempts)
    assert attempts[0]["server_error"].endswith("quota of your IP address.")
    assert attempts[0]["server_error"].startswith("runtime error: open64")
    assert "body_head" not in attempts[0]


def test_a_remark_is_logged_without_a_body_head():
    """A remark is JSON the event already carries (D-50); a head would repeat it."""
    body = json.dumps({"elements": [], "remark": "runtime error: Query timed out"})
    attempts = []
    with pytest.raises(OverpassIncomplete):
        fetch("https://example.invalid/api", "query", transport=lambda *_: body, attempts=attempts)
    assert "body_head" not in attempts[0]


def test_a_response_without_elements_is_an_error_not_an_empty_result():
    """Overpass reports a rejected query as a remark with no elements."""
    remark = json.dumps({"version": 0.6, "remark": "runtime error: Query timed out"})

    with pytest.raises(OverpassError, match="timed out"):
        fetch("https://example.invalid/api", "query", transport=lambda *_: remark)


def test_a_remark_beside_an_empty_list_is_refused_not_a_zero():
    """The measured case: `natural` timing out answers 200, `elements: []` and a remark.

    Accepted, that is "no lake within 2.5 km", cached. Refused, the category is
    reported as failed (D-50).
    """
    body = json.dumps({"version": 0.6, "elements": [], "remark": "runtime error: Query timed out"})
    attempts = []

    def transport(endpoint: str, query: str) -> str:
        attempts.append(query)
        return body

    with pytest.raises(OverpassIncomplete, match="timed out") as caught:
        fetch("https://example.invalid/api", "query", transport=transport, sleep=lambda _: None)

    assert caught.value.partial_elements == 0
    assert len(attempts) == 1, "a remark is not an empty answer to confirm"


def test_a_partial_answer_is_rejected_and_says_how_much_was_discarded():
    """A remark with elements is a list cut short at an unknown point."""
    full = json.loads((FIXTURES / "water-1.json").read_text(encoding="utf-8"))
    full["remark"] = "runtime error: Query run out of memory"
    body = json.dumps(full)

    with pytest.raises(OverpassIncomplete, match="2 elements was rejected") as caught:
        fetch("https://example.invalid/api", "query", transport=lambda *_: body)

    assert caught.value.partial_elements == 2
    assert caught.value.remark == "runtime error: Query run out of memory"


def test_a_cached_body_with_a_remark_is_a_miss_not_a_zero():
    """An entry written before the refusal existed must not be served as an answer."""
    from datetime import UTC, datetime

    from gpx_to_trip.overpass import fetch_cached
    from gpx_to_trip.types.network import CachedResponse

    poisoned = json.dumps({"elements": [], "remark": "runtime error: Query timed out"})
    full = (FIXTURES / "water-1.json").read_text(encoding="utf-8")

    class Stale:
        def get(self, endpoint, query, now=None):
            return CachedResponse(body=poisoned, fetched_at=datetime.now(UTC))

        def put(self, *args, **kwargs):
            return "key"

    result = fetch_cached(
        "https://example.invalid/api", "query", cache=Stale(), transport=lambda *_: full
    )

    assert result.cached is False
    assert result.elements == 2


@pytest.mark.network
def test_live_endpoint_answers_a_small_query():
    """Run deliberately: `uv run pytest -m network`. Hits a public server."""
    from gpx_to_trip.constants.network import DEFAULT_ENDPOINT

    parsed, _ = fetch(DEFAULT_ENDPOINT, build_query(CATEGORIES["water"], _boxes(2)))
    assert "elements" in parsed


# --- query determinism ------------------------------------------------------
#
# The Overpass cache keys on the query body, so the same track at the same
# spacing has to produce byte-identical text or the cache never hits and
# nothing says so. These tests exist to make that a tested property rather
# than an assumption about float formatting.


def _query_digest_script(gpx: Path) -> str:
    return (
        "from gpx_to_trip.utils.geo import cumulative_distances_m, track_segments\n"
        "from gpx_to_trip.gpx_io import load_track\n"
        "from gpx_to_trip.overpass import group_queries\n"
        "from gpx_to_trip.constants.places import CATEGORIES\n"
        "import hashlib\n"
        f"points = load_track({str(gpx)!r}).points\n"
        "category = CATEGORIES['water']\n"
        "segments = track_segments(points, cumulative_distances_m(points), category.radius_m, 10.0)\n"
        "bodies = [r.query for r in group_queries(category, segments)]\n"
        "print(hashlib.sha256('\\n'.join(bodies).encode()).hexdigest())\n"
    )


def test_the_same_track_builds_the_same_query_text(single_day_gpx):
    """Segmenting, chunking, and formatting are all deterministic."""
    category = CATEGORIES["water"]

    def build() -> list[str]:
        points = load_track(single_day_gpx).points
        segments = track_segments(
            points, cumulative_distances_m(points), category.radius_m, segment_km=10.0
        )
        return [request.query for request in group_queries(category, segments)]

    assert build() == build()


def test_query_text_is_stable_across_processes(single_day_gpx):
    """A cache shared between runs is worthless if the digest moves per process.

    Run in a subprocess rather than compared in-process: this is the check that
    nothing env-dependent -- hash ordering, locale-sensitive float formatting --
    reaches the text the key is taken from.
    """
    digests = {
        subprocess.run(
            [sys.executable, "-I", "-c", _query_digest_script(single_day_gpx)],
            capture_output=True,
            text=True,
            check=True,
            cwd=REPO_ROOT,
        ).stdout.strip()
        for _ in range(2)
    }

    assert len(digests) == 1


def test_a_second_429_holds_the_next_query_of_the_pass_for_the_servers_ask():
    now = [0.0]
    waited = []
    left = [429, 429, "answer", "answer"]

    def sleep(seconds: float) -> None:
        waited.append(seconds)
        now[0] += seconds

    def transport(endpoint: str, query: str) -> str:
        if left.pop(0) == 429:
            raise _http_error(429, {"Retry-After": "7"})
        return (FIXTURES / "water-1.json").read_text(encoding="utf-8")

    hold = Hold(monotonic=lambda: now[0])
    url = "https://example.invalid/api"
    with pytest.raises(OverpassRateLimited):
        fetch(url, "one", transport=transport, sleep=sleep, hold=hold)
    assert waited == [7.0]

    fetch(url, "two", transport=transport, sleep=sleep, hold=hold)
    fetch(url, "three", transport=transport, sleep=sleep, hold=hold)
    # Held once, and over for the query after it.
    assert waited == [7.0, 7.0]


def _share(tags: dict, category: str, kind: str = "node", lat: float = 50.0) -> bool:
    """Whether a category's share of a broad answer holds an object with ``tags``."""
    where = {"lat": lat, "lon": 20.0} if kind == "node" else {"center": {"lat": lat, "lon": 20.0}}
    parsed = {"elements": [{"type": kind, "id": 1, **where, "tags": tags}]}
    answer = FetchResult(parsed, "", datetime.now(UTC), False)
    box = BoundingBox(49.9, 19.9, 50.1, 20.1)
    return category_share(answer, CATEGORIES[category], [box]).elements == 1


@pytest.mark.parametrize(
    ("tags", "category", "held"),
    [
        ({"amenity": "cafe"}, "food", True),
        ({"amenity": "bench"}, "food", False),
        ({"amenity": "cafe"}, "supplies", False),
        ({"historic": "castle"}, "attraction", True),
        # The exact query asks these narrowed, so the share is narrowed too.
        ({"historic": "building"}, "attraction", False),
        ({"historic": "building", "name": "Ratusz"}, "attraction", True),
        ({"natural": "water", "name": "Staw", "water": "basin"}, "natural", False),
        ({"natural": "water", "name": "Staw"}, "natural", True),
    ],
)
def test_a_category_takes_from_a_broad_answer_what_its_exact_query_selects(tags, category, held):
    assert _share(tags, category) is held


def test_a_node_outside_the_categorys_rectangles_is_dropped_and_an_outline_kept():
    assert not _share({"amenity": "cafe"}, "food", lat=50.2)
    assert _share({"amenity": "cafe"}, "food", kind="way", lat=50.2)


def test_a_broad_query_never_asks_any_natural_or_any_highway():
    names = ("natural", "rest")
    box = Segment(0.0, 10.0, BoundingBox(49.9, 19.9, 50.1, 20.1))
    queries = broad_queries({n: CATEGORIES[n] for n in names}, {n: [box] for n in names})

    (query,) = {request.query for requests in queries.values() for request in requests}
    assert 'nwr["leisure"](' in query
    assert 'nwr["natural"](' not in query and 'nwr["highway"](' not in query
