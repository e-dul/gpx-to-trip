"""The prefetch's geosearch for a linkless sight: the search and its retry (D-80)."""

from __future__ import annotations

import json
import urllib.error

import pytest
from helpers.prefetch_helpers import SUMMARY, _ranked

from gpx_to_trip.models.ranking import RankedPlace
from gpx_to_trip.prefetch.fetch import (
    prefetch_all,
    references,
    summary_url,
)
from gpx_to_trip.prefetch.geosearch import geosearch_url
from gpx_to_trip.prefetch.pace import retry_wait
from gpx_to_trip.prefetch.records import geosearch_entry


def _hits(*titles: tuple[str, float]) -> str:
    return json.dumps({"query": {"geosearch": [{"title": t, "dist": d} for t, d in titles]}})


def _sight(name: str, ref: str = "node/2") -> RankedPlace:
    return _ranked().model_copy(update={"ref": ref, "osm_id": int(ref[5:]), "name": name})


def test_a_linkless_sight_takes_the_nearest_article_sharing_a_word_of_its_name():
    calls = []

    def transport(url, timeout):
        calls.append(url)
        if "list=geosearch" in url:
            return (
                200,
                "application/json",
                _hits(("Kościół św. Jakuba w Pieszycach", 1.0), ("Zamek w Pieszycach", 2.0)),
            )
        return 200, "application/json", SUMMARY

    done = prefetch_all(
        [_sight("Pałac Pieszyce")],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
        geosearch={"node/2"},
    )

    (search,) = done.geosearches
    assert (search.outcome, search.title) == ("accepted", "Zamek w Pieszycach")
    assert [(a.accepted, a.reason) for a in search.articles] == [
        (False, "no_shared_word"),
        (True, None),
    ]
    # Only the coordinate is sent, then the accepted article's summary.
    assert calls == [geosearch_url("pl", 51.4, 16.9), summary_url("pl", "Zamek w Pieszycach")]
    (fetch,) = done.fetched
    assert (fetch.ok, fetch.found_by, fetch.candidate_refs) == (True, "geosearch", ["node/2"])
    from gpx_to_trip.prefetch.records import fetch_source

    source = fetch_source(fetch, "prefetch-1-1", {"node/2": "Pałac Pieszyce"})
    assert source.tier == "crowd_sourced" and "geosearch" in source.limitations


def test_a_place_not_named_in_the_geosearch_set_or_tagged_is_not_geosearched():
    assert references(_sight("Pałac Pieszyce"), "pl") == []
    tagged = _ranked(wikipedia="pl:Zamek").model_copy(update={"name": "Zamek"})
    assert [k for k, _ in references(tagged, "pl", geosearch=True)] == ["wikipedia"]


@pytest.mark.parametrize(
    ("answer", "outcome"),
    [(_hits(("Przełęcz Srebrna", 28.0)), "no_match"), (_hits(), "empty")],
)
def test_a_geosearch_with_no_accepted_article_fetches_nothing_and_is_not_a_failure(answer, outcome):
    done = prefetch_all(
        [_sight("Wiszący wiadukt")],
        lang="pl",
        transport=lambda url, timeout: (200, "application/json", answer),
        sleep=lambda s: None,
        geosearch={"node/2"},
    )

    (search,) = done.geosearches
    assert search.outcome == outcome and done.fetched == []
    assert geosearch_entry(search) is None


def test_a_refused_geosearch_is_retried_once_then_a_failed_fetch():
    busy = json.dumps({"error": {"code": "cirrussearch-too-busy-error", "info": "busy"}})
    pauses = []

    def transport(url, timeout):
        if len(pauses) == 0:
            return 200, "application/json", busy
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", None, None)  # type: ignore[arg-type]

    done = prefetch_all(
        [_sight("Przełęcz Wilcza")],
        lang="pl",
        transport=transport,
        sleep=pauses.append,
        geosearch={"node/2"},
    )

    (search,) = done.geosearches
    assert search.outcome == "failed" and pauses == [5.0]
    assert [(a.status, a.error_code) for a in search.attempts] == [
        (200, "cirrussearch-too-busy-error"),
        (429, None),
    ]
    entry = geosearch_entry(search)
    assert entry is not None and not entry.ok and entry.found_by == "geosearch"
    assert entry.error is not None and "429" in entry.error


@pytest.mark.parametrize(
    ("header", "wait"),
    [
        ("2", 2.0),
        ("0", 0.0),
        ("15", 15.0),
        ("16", None),
        ("120", None),
        (None, 5.0),
        ("Wed, 21 Oct 2026 07:28:00 GMT", 5.0),
    ],
)
def test_a_servers_retry_after_is_honoured_up_to_fifteen_seconds_and_more_is_no_retry(header, wait):
    # Owner, 2026-12-05: "server asking for 10s is still ok, but 30 is not worth it".
    assert retry_wait(header) == wait


def test_a_geosearch_asked_to_wait_past_the_ceiling_is_not_retried_and_fails():
    from email.message import Message

    headers = Message()
    headers["Retry-After"] = "30"
    pauses = []
    calls = []

    def transport(url, timeout):
        calls.append(url)
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", headers, None)

    done = prefetch_all(
        [_sight("Przełęcz Wilcza")],
        lang="pl",
        transport=transport,
        sleep=pauses.append,
        geosearch={"node/2"},
    )

    (search,) = done.geosearches
    assert len(calls) == 1 and pauses == [] and search.outcome == "failed"
    (attempt,) = search.attempts
    assert attempt.retry_after == "30" and attempt.over_ceiling and attempt.waited_s is None


def test_a_429s_retry_after_sets_the_pause_before_the_retry():
    from email.message import Message

    headers = Message()
    headers["Retry-After"] = "2"
    pauses = []

    def transport(url, timeout):
        if not pauses:
            raise urllib.error.HTTPError(url, 429, "Too Many Requests", headers, None)
        return 200, "application/json", json.dumps({"query": {"geosearch": []}})

    done = prefetch_all(
        [_sight("Przełęcz Wilcza")],
        lang="pl",
        transport=transport,
        sleep=pauses.append,
        geosearch={"node/2"},
    )

    assert pauses == [2.0] and done.geosearches[0].outcome == "empty"
    refused = done.geosearches[0].attempts[0]
    assert refused.retry_after == "2" and refused.waited_s == 2.0
