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
from pathlib import Path

import pytest
from helpers.paths import FIXTURES as TEST_FIXTURES
from helpers.paths import REPO_ROOT

from gpx_to_trip.geo import Point, cumulative_distances_m, decimate, decimate_indices
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass import (
    BODY_HEAD_CHARS,
    DEFAULT_QUERY_BUDGET,
    DEFAULT_RETRY_AFTER_S,
    RETRY_DELAYS_S,
    OverpassError,
    OverpassIncomplete,
    OverpassRateLimited,
    OverpassUnavailable,
    build_query,
    chunk_track,
    fetch,
    filter_count,
    max_vertices_for,
)
from gpx_to_trip.places import CATEGORIES
from gpx_to_trip.survey import vertex_spacing_for

FIXTURES = TEST_FIXTURES / "overpass"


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


def test_query_searches_a_circle_around_every_vertex():
    """One request per stretch, and inside it one circle per vertex.

    The linestring form of ``around`` is accepted and matches nothing against
    this server, so the corridor is built as a union of circles instead.
    """
    query = build_query(CATEGORIES["toilets"], _line(4))

    assert "[out:json][timeout:120];" in query
    assert "(around:1200,49.471700,20.019200);" in query
    assert "(around:1200,49.473500,20.019200);" in query
    # One statement per vertex per exact filter, not one per tag filter.
    assert query.count("around:") == 4 * filter_count(CATEGORIES["toilets"])


def test_every_value_is_matched_exactly_never_by_regex():
    """A regex selected the same objects at up to 17 times the cost (D-51)."""
    for name, category in CATEGORIES.items():
        query = build_query(category, _line(2))
        assert "~" not in query, name
        assert query.count("around:") == 2 * filter_count(category), name

    water = build_query(CATEGORIES["water"], _line(1))
    assert '["amenity"="drinking_water"]' in water
    assert '["amenity"="water_point"]' in water
    assert '["man_made"="water_tap"]' in water


def test_a_small_radius_is_queried_at_the_floor_and_a_given_radius_as_given():
    """The floor is the default; a caller stating the radius gets that radius (D-52)."""
    assert "(around:1200," in build_query(CATEGORIES["water"], _line(1))
    assert "(around:2500," in build_query(CATEGORIES["attraction"], _line(1))
    assert "(around:400," in build_query(CATEGORIES["water"], _line(1), radius_m=400.0)


def test_a_vertex_is_never_folded_into_a_linestring():
    """The regression this shape exists to prevent."""
    query = build_query(CATEGORIES["water"], _line(4))

    for statement in query.splitlines():
        if "around:" not in statement:
            continue
        coordinates = statement.split("around:")[1].rstrip(");").split(",")
        assert len(coordinates) == 3, statement  # radius, lat, lon -- one point


def test_query_asks_for_ways_and_relations_by_their_centre():
    """A node-only query would miss most campsites and many guest houses."""
    query = build_query(CATEGORIES["overnight"], _line(3))

    assert query.startswith("[out:json]")
    assert "nwr[" in query
    assert "node[" not in query
    assert query.rstrip().endswith("out center tags;")


def test_a_value_free_filter_matches_any_value():
    query = build_query(CATEGORIES["attraction"], _line(2))
    assert 'nwr["historic"](around:' in query
    assert '["tourism"="viewpoint"]' in query


def test_query_needs_a_line():
    with pytest.raises(ValueError):
        build_query(CATEGORIES["water"], [])


# --- chunking ----------------------------------------------------------------


def test_chunks_cover_the_route_without_a_seam():
    """Consecutive chunks share a vertex, so no place falls between them."""
    line = [Point(49.0 + i * 0.01, 20.0) for i in range(60)]  # about 66 km
    chunks = chunk_track(line, max_vertices=20)

    assert len(chunks) > 1
    assert chunks[0].from_km == 0.0
    for earlier, later in itertools.pairwise(chunks):
        assert earlier.to_km == pytest.approx(later.from_km)
        assert earlier.line[-1] == later.line[0]
    assert chunks[-1].line[-1] == line[-1]


def test_a_short_route_is_one_chunk():
    chunks = chunk_track(_line(5), max_vertices=152)
    assert len(chunks) == 1
    assert chunks[0].line == _line(5)


def _wiggly_track(count: int = 400) -> list[Point]:
    """A track that bends, so thinning it genuinely loses length.

    A straight line thins without shortening, which is why a synthetic
    straight track cannot show the fault this guards against: the loss comes
    from cutting corners.
    """
    return [
        Point(49.4717 + i * 0.00018, 20.0192 + (0.0012 if i % 2 else -0.0012)) for i in range(count)
    ]


def test_a_chunk_reports_where_it_is_on_the_route_not_how_long_its_geometry_was():
    """The span is route kilometres, the same measure as a place's ``at_km``.

    Thinning a track loses length -- the more so the wider the search radius --
    so the thinned line's own distances understate where a chunk sits, and by a
    different amount for every category.
    """
    track = _wiggly_track()
    route_m = cumulative_distances_m(track)
    kept = decimate_indices(track, min_spacing_m=900.0)
    line = [track[index] for index in kept]

    spans = chunk_track(line, max_vertices=3, positions_m=[route_m[i] for i in kept])
    thinned = chunk_track(line, max_vertices=3)

    # The last chunk ends where the route ends, whatever the spacing was.
    assert spans[-1].to_km == pytest.approx(route_m[-1] / 1000.0)
    assert thinned[-1].to_km < spans[-1].to_km
    assert [chunk.line for chunk in spans] == [chunk.line for chunk in thinned]


def test_two_spacings_over_one_route_report_the_same_finish():
    """The regression: `attraction` reported a 48 km route and `water` 58 km."""
    track = _wiggly_track()
    route_m = cumulative_distances_m(track)

    finishes = set()
    for spacing in (300.0, 1875.0):
        kept = decimate_indices(track, min_spacing_m=spacing)
        chunks = chunk_track(
            [track[index] for index in kept],
            max_vertices=152,
            positions_m=[route_m[i] for i in kept],
        )
        finishes.add(round(chunks[-1].to_km, 6))

    assert len(finishes) == 1
    assert finishes.pop() == pytest.approx(route_m[-1] / 1000.0)


def test_positions_must_match_the_points_they_describe():
    with pytest.raises(ValueError, match="one distance per point"):
        chunk_track(_line(10), max_vertices=20, positions_m=[0.0, 1.0])


def test_chunking_rejects_a_chunk_too_short_to_be_a_corridor():
    with pytest.raises(ValueError, match="at least 2"):
        chunk_track(_line(), max_vertices=1)


def test_a_chunk_holds_no_more_statements_than_the_budget_allows():
    """The budget is per request, so every chunk of every category obeys it.

    ``build_query`` emits one ``around`` per tag filter per vertex, so the
    statement count is counted off the query itself rather than recomputed from
    the same arithmetic the split used.
    """
    track = _wiggly_track(2000)
    budget = DEFAULT_QUERY_BUDGET

    for name, category in CATEGORIES.items():
        kept = decimate_indices(track, min_spacing_m=vertex_spacing_for(category.radius_m))
        chunks = chunk_track(
            [track[index] for index in kept],
            max_vertices=max_vertices_for(category, budget),
        )
        for chunk in chunks:
            statements = build_query(category, chunk.line).count("(around:")
            assert statements <= budget, f"{name} chunk {chunk.index}"


def test_a_budget_too_small_for_a_corridor_is_refused():
    """Not a one-vertex chunk: a single circle is not a corridor.

    ``rest`` carries the most tag filters, so it is the category a low budget
    starves first.
    """
    with pytest.raises(ValueError, match="not a corridor"):
        max_vertices_for(CATEGORIES["rest"], query_budget=len(CATEGORIES["rest"].tags))


def test_the_split_of_the_example_track_is_the_one_the_cache_was_built_for():
    """The cache is keyed on the query text, so a split change strands entries.

    D-51 and D-52 stranded every entry once, deliberately. These are the splits
    of ``example/single-day.gpx`` under them, so a later change that moves one
    -- and silently re-queries a free public service -- fails here first and
    says which category moved. Vertex counts rather than digests, so the test
    says what changed when it fails.
    """
    track = load_track("example/single-day.gpx").points
    route_m = cumulative_distances_m(track)
    expected = {
        "attraction": [27],
        "supplies": [44],
        "water": [66],
        "rest": [70, 20],  # amenity=bench no longer queried (D-73)
        "toilets": [89],
        "natural": [27],
        "settlement": [44],  # D-83
    }

    for name, counts in expected.items():
        category = CATEGORIES[name]
        kept = decimate_indices(track, min_spacing_m=vertex_spacing_for(category.radius_m))
        chunks = chunk_track(
            [track[index] for index in kept],
            max_vertices=max_vertices_for(category, DEFAULT_QUERY_BUDGET),
            positions_m=[route_m[index] for index in kept],
        )
        assert [len(chunk.line) for chunk in chunks] == counts, name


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
        "https://example.invalid/api", "query", transport=transport, sleep=lambda _: None
    )

    assert len(attempts) == 2
    assert parsed["elements"] == []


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
    )

    assert parsed["elements"] == []
    assert attempts == [
        {"outcome": "failed", "error": "HTTP 504"},
        {"outcome": "empty"},
        {"outcome": "failed", "error": "HTTP 503"},
        {"outcome": "empty"},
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

    from gpx_to_trip.overpass import CachedResponse, fetch_cached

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
    from gpx_to_trip.overpass import DEFAULT_ENDPOINT

    parsed, _ = fetch(DEFAULT_ENDPOINT, build_query(CATEGORIES["water"], _line(5)))
    assert "elements" in parsed


# --- query determinism ------------------------------------------------------
#
# The Overpass cache keys on the query body, so the same track at the same
# spacing has to produce byte-identical text or the cache never hits and
# nothing says so. These tests exist to make that a tested property rather
# than an assumption about float formatting.


def _query_digest_script(gpx: Path) -> str:
    return (
        "from gpx_to_trip.geo import decimate\n"
        "from gpx_to_trip.gpx_io import load_track\n"
        "from gpx_to_trip.overpass import build_query, chunk_track, max_vertices_for\n"
        "from gpx_to_trip.places import CATEGORIES\n"
        "from gpx_to_trip.survey import vertex_spacing_for\n"
        "import hashlib\n"
        f"track = load_track({str(gpx)!r})\n"
        "category = CATEGORIES['water']\n"
        "line = decimate(track.points, vertex_spacing_for(category.radius_m))\n"
        "bodies = [build_query(category, chunk.line) for chunk in chunk_track(line, max_vertices_for(category))]\n"
        "print(hashlib.sha256('\\n'.join(bodies).encode()).hexdigest())\n"
    )


def test_the_same_track_builds_the_same_query_text(single_day_gpx):
    """Thinning, chunking, and formatting are all deterministic."""
    category = CATEGORIES["water"]
    spacing = vertex_spacing_for(category.radius_m)

    def build() -> list[str]:
        line = decimate(load_track(single_day_gpx).points, spacing)
        return [
            build_query(category, chunk.line)
            for chunk in chunk_track(line, max_vertices_for(category))
        ]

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
