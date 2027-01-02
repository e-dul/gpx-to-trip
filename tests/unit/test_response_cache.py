"""Tests for the Overpass response cache.

Two properties matter more than the rest and are tested first: a hit and a miss
produce the same answer, and a hit carries the age of what it served rather
than the moment it was served.
"""

from __future__ import annotations

import json
import urllib.error
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from gpx_to_trip import response_cache
from gpx_to_trip.constants.network import CACHE_FORMAT_VERSION, TTL_EMPTY, TTL_WITH_ELEMENTS
from gpx_to_trip.constants.places import CATEGORIES, TagGroup
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass import OverpassBusy, OverpassError, fetch_cached
from gpx_to_trip.overpass_query import group_queries
from gpx_to_trip.response_cache import FileCache, MemoryCache, cache_key
from gpx_to_trip.utils.geo import cumulative_distances_m, track_segments

ENDPOINT = "https://example.invalid/api"
QUERY = "[out:json][timeout:120];\n(\n  nwr[amenity](around:400,50.000000,16.000000);\n);\nout;"
FOUND = json.dumps({"elements": [{"type": "node", "id": 1, "lat": 50.0, "lon": 16.0}]})
EMPTY = json.dumps({"elements": []})


def _counting_transport(*bodies: str):
    """A transport returning ``bodies`` in order, recording every call."""
    calls: list[str] = []

    def transport(endpoint: str, query: str) -> str:
        calls.append(query)
        return bodies[min(len(calls) - 1, len(bodies) - 1)]

    return transport, calls


def _no_sleep(_: float) -> None:
    pass


# --- the key -----------------------------------------------------------------


def test_the_same_query_to_the_same_endpoint_is_the_same_entry():
    assert cache_key(ENDPOINT, QUERY) == cache_key(ENDPOINT, QUERY)


@pytest.mark.parametrize(
    ("endpoint", "query"),
    [
        ("https://other.invalid/api", QUERY),
        (ENDPOINT, QUERY + "\n"),
        (ENDPOINT, QUERY.replace("400", "4000")),
    ],
)
def test_a_different_endpoint_or_query_is_a_different_entry(endpoint, query):
    """The radius, the tags and the corridor are all in the query body.

    So a changed category, radius or geometry misses rather than answering a
    question that was never asked.
    """
    assert cache_key(endpoint, query) != cache_key(ENDPOINT, QUERY)


def test_the_format_version_is_part_of_the_key(monkeypatch):
    """So a changed entry format cannot read an old entry as if it were new.

    Query changes need no version bump: they alter the body the key is taken
    from and therefore miss on their own.
    """
    before = cache_key(ENDPOINT, QUERY)
    monkeypatch.setattr(response_cache, "CACHE_FORMAT_VERSION", CACHE_FORMAT_VERSION + 1)

    assert cache_key(ENDPOINT, QUERY) != before


# --- the store ---------------------------------------------------------------


@pytest.fixture(params=["memory", "file"])
def store(request, tmp_path):
    if request.param == "memory":
        return MemoryCache()
    return FileCache(tmp_path / ".cache" / "overpass")


def test_an_entry_comes_back_with_the_time_it_was_fetched(store):
    fetched_at = datetime(2026, 10, 1, 9, 30, tzinfo=UTC)
    store.put(ENDPOINT, QUERY, FOUND, empty=False, now=fetched_at)

    entry = store.get(ENDPOINT, QUERY, now=fetched_at + timedelta(days=1))

    assert entry is not None
    assert entry.body == FOUND
    assert entry.fetched_at == fetched_at


def test_a_query_never_asked_is_a_miss(store):
    assert store.get(ENDPOINT, QUERY) is None


@pytest.mark.parametrize(
    ("empty", "ttl"),
    [(False, TTL_WITH_ELEMENTS), (True, TTL_EMPTY)],
    ids=["found-something", "found-nothing"],
)
def test_an_entry_past_its_age_is_a_miss(store, empty, ttl):
    """Expiry is the store's own decision, so the caller never weighs an age.

    An empty answer is kept for a shorter time than a full one: "nothing found"
    is the answer most likely to be wrong and the cheapest to ask again.
    """
    fetched_at = datetime(2026, 10, 1, tzinfo=UTC)
    store.put(ENDPOINT, QUERY, EMPTY if empty else FOUND, empty=empty, now=fetched_at)

    assert store.get(ENDPOINT, QUERY, now=fetched_at + ttl - timedelta(hours=1)) is not None
    assert store.get(ENDPOINT, QUERY, now=fetched_at + ttl) is None


def test_metadata_is_stored_without_entering_the_key(store):
    """Two requests over the same track share the entries their queries earn.

    The category and the chunk span are recorded for reading and for a later
    pruning pass, not for matching.
    """
    first = store.put(ENDPOINT, QUERY, FOUND, empty=False, meta={"category": "water", "chunk": 1})
    second = store.put(ENDPOINT, QUERY, FOUND, empty=False, meta={"gpx": "other.gpx"})

    assert first == second


def test_a_damaged_entry_is_a_miss_rather_than_a_failure(tmp_path):
    """A half-written or foreign file must not be able to fail a planning run."""
    cache = FileCache(tmp_path / "overpass")
    cache.put(ENDPOINT, QUERY, FOUND, empty=False)
    cache.path_for(cache_key(ENDPOINT, QUERY)).write_text("{not json", encoding="utf-8")

    assert cache.get(ENDPOINT, QUERY) is None


def test_an_entry_is_one_file_and_leaves_no_temporary_behind(tmp_path):
    """Written through a temporary file and renamed, so no reader sees half of one."""
    root = tmp_path / "overpass"
    cache = FileCache(root)
    key = cache.put(ENDPOINT, QUERY, FOUND, empty=False)

    files = sorted(path.name for path in root.rglob("*") if path.is_file())
    assert files == [f"{key}.json"]
    assert cache.path_for(key).parent.name == key[:2]

    document = json.loads(cache.path_for(key).read_text(encoding="utf-8"))
    assert document["response"] == FOUND
    assert document["meta"]["cache_format_version"] == CACHE_FORMAT_VERSION
    assert document["meta"]["empty"] is False


# --- fetch_cached ------------------------------------------------------------


def test_a_miss_queries_the_endpoint_and_keeps_the_answer():
    cache = MemoryCache()
    transport, calls = _counting_transport(FOUND)

    answer = fetch_cached(ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep)

    assert len(calls) == 1
    assert answer.cached is False
    assert answer.elements == 1
    assert (datetime.now(UTC) - answer.retrieved_at) < timedelta(seconds=30)
    assert cache.get(ENDPOINT, QUERY) is not None


def test_a_hit_sends_nothing_and_carries_the_entrys_own_age():
    """R-05 and D-12: cached evidence can never be reported as newly checked."""
    cache = MemoryCache()
    fetched_at = datetime.now(UTC) - timedelta(days=3)
    cache.put(ENDPOINT, QUERY, FOUND, empty=False, now=fetched_at)
    transport, calls = _counting_transport(FOUND)

    answer = fetch_cached(ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep)

    assert calls == []
    assert answer.cached is True
    assert answer.retrieved_at == fetched_at


def test_a_hit_and_a_miss_produce_the_same_answer():
    """The invariant. The retrieval time and the cache flag are the only differences."""
    cache = MemoryCache()
    transport, _ = _counting_transport(FOUND)

    miss = fetch_cached(ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep)
    hit = fetch_cached(ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep)

    assert hit.cached and not miss.cached
    assert hit.parsed == miss.parsed
    assert hit.body == miss.body


def test_an_empty_answer_is_still_confirmed_when_the_cache_is_warm():
    """The regression the wrapper exists to prevent (D-20).

    ``fetch`` asks an empty answer a second time before believing it, with the
    byte-identical query. A cache placed inside ``fetch``, or around its
    transport, would answer that confirmation from the entry the first attempt
    had just written -- and the false-negative guard would quietly stop
    existing. Two transport calls is what says it is still there.
    """
    cache = MemoryCache()
    transport, calls = _counting_transport(EMPTY)

    def ask():
        return fetch_cached(
            ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep, status=_free
        )

    first = ask()

    assert len(calls) == 2
    assert first.elements == 0

    second = ask()

    assert len(calls) == 2
    assert second.cached is True


def _free(url: str) -> str:
    return "Rate limit: 0\n"


def test_an_empty_answer_from_a_server_at_capacity_is_never_cached():
    """D-20: the status page's 502 makes the empty answer a failure, and a failure is not kept."""
    cache = MemoryCache()
    transport, calls = _counting_transport(EMPTY)

    def busy(url: str) -> str:
        raise urllib.error.HTTPError(url, 502, "Bad Gateway", {}, None)

    with pytest.raises(OverpassBusy):
        fetch_cached(
            ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep, status=busy
        )

    assert len(calls) == 2
    assert cache.get(ENDPOINT, QUERY) is None


def test_a_failed_query_is_never_cached():
    """A transient outage must not become a month of "nothing is known here"."""
    cache = MemoryCache()

    def failing(endpoint: str, query: str) -> str:
        raise OSError("connection reset")

    with pytest.raises(OverpassError):
        fetch_cached(ENDPOINT, QUERY, cache=cache, transport=failing, sleep=_no_sleep)

    assert cache.entries == {}
    assert cache.get(ENDPOINT, QUERY) is None


def test_refresh_ignores_the_entry_and_replaces_it():
    cache = MemoryCache()
    cache.put(ENDPOINT, QUERY, EMPTY, empty=True, now=datetime.now(UTC) - timedelta(days=1))
    transport, calls = _counting_transport(FOUND)

    answer = fetch_cached(
        ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep, refresh=True
    )

    assert len(calls) == 1
    assert answer.cached is False
    assert answer.elements == 1
    entry = cache.get(ENDPOINT, QUERY)
    assert entry is not None and entry.body == FOUND


def test_without_a_cache_every_call_goes_to_the_endpoint():
    transport, calls = _counting_transport(FOUND)

    for _ in range(2):
        fetch_cached(ENDPOINT, QUERY, cache=None, transport=transport, sleep=_no_sleep)

    assert len(calls) == 2


def test_a_cached_body_that_no_longer_parses_is_a_miss():
    """The network answer is always available to replace a damaged entry."""
    cache = MemoryCache()
    cache.put(ENDPOINT, QUERY, "<html>maintenance</html>", empty=False)
    transport, calls = _counting_transport(FOUND)

    answer = fetch_cached(ENDPOINT, QUERY, cache=cache, transport=transport, sleep=_no_sleep)

    assert len(calls) == 1
    assert answer.cached is False


# --- against the real service ------------------------------------------------


@pytest.mark.network
def test_a_live_query_is_asked_once_and_then_served_locally(tmp_path):
    """Run deliberately: `uv run pytest -m network`.

    Deliberately the smallest query that proves the path: one vertex, one tag,
    a tight radius. Validating a cache needs the same query twice, and the
    whole point of the cache is that the second one costs the service nothing
    -- so this test sends exactly one request.
    """
    from gpx_to_trip.constants.network import DEFAULT_ENDPOINT
    from gpx_to_trip.constants.places import CATEGORIES
    from gpx_to_trip.overpass_query import build_query
    from gpx_to_trip.utils.geo import Point, padded_box

    cache = FileCache(tmp_path / "overpass")
    query = build_query(CATEGORIES["water"], [padded_box([Point(50.8456, 16.4887)], 400.0)])

    miss = fetch_cached(DEFAULT_ENDPOINT, query, cache=cache)
    hit = fetch_cached(DEFAULT_ENDPOINT, query, cache=cache)

    assert miss.cached is False
    assert hit.cached is True
    assert hit.parsed == miss.parsed
    assert hit.body == miss.body
    assert hit.retrieved_at == miss.retrieved_at


def test_a_tag_group_added_to_a_category_misses_only_its_own_chunks():
    """D-24: the query unit is a tag group, chunked from its own
    filter count, so one more group re-queries that group and nothing else."""
    track = load_track("example/single-day.gpx").points
    route_m = cumulative_distances_m(track)
    supplies = CATEGORIES["supplies"]
    segments = track_segments(track, route_m, supplies.radius_m, segment_km=10.0)
    fuel = TagGroup("supplies-fuel", [("amenity", ["fuel"])])
    widened = replace(supplies, groups=(*supplies.groups, fuel))

    cache = MemoryCache()
    transport, calls = _counting_transport(FOUND)

    def run(category):
        for request in group_queries(category, segments):
            fetch_cached(ENDPOINT, request.query, cache=cache, transport=transport, sleep=_no_sleep)

    run(supplies)
    first = len(calls)
    run(widened)

    fuel_queries = [r.query for r in group_queries(widened, segments) if r.group is fuel]
    assert first == len(group_queries(supplies, segments))
    assert calls[first:] == fuel_queries
    assert len(fuel_queries) >= 1
