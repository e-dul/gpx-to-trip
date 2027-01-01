"""The prefetch's geosearch for a linkless sight: the search and its retry (D-80)."""

from __future__ import annotations

import json
import urllib.error
from datetime import UTC, datetime, timedelta

import pytest
from helpers.prefetch_helpers import SUMMARY, _ranked

from gpx_to_trip.constants.network import TTL_GEOSEARCH
from gpx_to_trip.models.ranking import RankedPlace
from gpx_to_trip.prefetch.fetch import (
    prefetch_all,
    references,
    summary_url,
)
from gpx_to_trip.prefetch.geosearch import geosearch_url
from gpx_to_trip.prefetch.pace import retry_wait
from gpx_to_trip.prefetch.records import geosearch_entry
from gpx_to_trip.response_cache import FileCache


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


NOON = datetime(2027, 6, 1, 12, tzinfo=UTC)


def _asked(tmp_path, answers, name="Pałac Pieszyce", at=NOON, concurrent=None):
    """One call over the cache in ``tmp_path``: what it did, and the searches it sent."""
    sent = []

    def transport(url, timeout):
        if "list=geosearch" not in url:
            return 200, "application/json", SUMMARY
        sent.append(url)
        return 200, "application/json", answers[min(len(sent), len(answers)) - 1]

    done = prefetch_all(
        [_sight(name)],
        lang="pl",
        transport=transport,
        sleep=lambda s: None,
        clock=lambda: at,
        geosearch={"node/2"},
        concurrent=concurrent,
        cache=FileCache(tmp_path / "wikipedia", ttl=TTL_GEOSEARCH),
    )
    return done, sent


@pytest.mark.parametrize("answer", [_hits(("Zamek w Pieszycach", 2.0)), _hits()])
@pytest.mark.parametrize("concurrent", [False, True])
def test_a_geosearchs_answer_is_kept_seven_days_whatever_it_found(tmp_path, answer, concurrent):
    first, sent = _asked(tmp_path, [answer], concurrent=concurrent)
    assert (len(sent), first.searches_made) == (1, 1)
    assert first.geosearches[0].cached_at is None

    within = NOON + TTL_GEOSEARCH - timedelta(seconds=1)
    again, sent = _asked(tmp_path, [answer], at=within, concurrent=concurrent)
    (search,) = again.geosearches
    assert (sent, again.searches_made, search.attempts) == ([], 0, [])
    # It says when Wikipedia answered, and the run keeps its own copy.
    assert search.cached_at == NOON
    assert again.bodies == {"node/2": answer}
    assert (search.outcome, search.title) == (
        first.geosearches[0].outcome,
        first.geosearches[0].title,
    )

    _, sent = _asked(tmp_path, [answer], at=NOON + TTL_GEOSEARCH, concurrent=concurrent)
    assert len(sent) == 1


def test_a_failed_geosearch_is_not_kept(tmp_path):
    busy = json.dumps({"error": {"code": "cirrussearch-too-busy-error", "info": "busy"}})
    failed, _ = _asked(tmp_path, [busy])
    assert failed.geosearches[0].outcome == "failed"

    after, sent = _asked(tmp_path, [_hits(("Zamek w Pieszycach", 2.0))])
    assert (len(sent), after.geosearches[0].outcome) == (1, "accepted")


def test_the_name_rule_judges_a_kept_answer_afresh(tmp_path):
    """The answer is kept, not the match: another name at the coordinate has its own verdict."""
    answer = _hits(("Zamek w Pieszycach", 2.0))
    _asked(tmp_path, [answer])

    done, sent = _asked(tmp_path, [answer], name="Lapidarium")
    assert (sent, done.geosearches[0].outcome) == ([], "no_match")


@pytest.mark.parametrize("body", ["{}", "not json", json.dumps({"query": None})])
def test_a_kept_answer_that_cannot_be_read_is_searched_for_again(tmp_path, body):
    cache = FileCache(tmp_path / "wikipedia", ttl=TTL_GEOSEARCH)
    cache.put("wikipedia-geosearch", geosearch_url("pl", 51.4, 16.9), body, empty=False, now=NOON)

    done, sent = _asked(tmp_path, [_hits(("Zamek w Pieszycach", 2.0))])
    assert (len(sent), done.geosearches[0].outcome) == (1, "accepted")


def test_a_cache_that_cannot_be_written_fails_no_search(tmp_path):
    (tmp_path / "wikipedia").write_text("a file where the folder would be", encoding="utf-8")

    done, _ = _asked(tmp_path, [_hits(("Zamek w Pieszycach", 2.0))])
    assert done.geosearches[0].outcome == "accepted"


def test_a_search_reads_as_failed_only_while_no_call_has_an_answer():
    from gpx_to_trip.models.prefetch import Geosearch, Prefetch
    from gpx_to_trip.prefetch.records import article_searches

    def call(**outcomes: str) -> Prefetch:
        return Prefetch(
            ranking="places/candidate-ranking-v1.json",
            made=0,
            failed=0,
            elapsed_s=0,
            geosearches=[
                Geosearch(candidate_ref=ref, name=ref, lat=0, lon=0, radius_m=300, lang="pl",
                          url="https://example", outcome=outcome)
                for ref, outcome in outcomes.items()
            ],
        )  # fmt: skip

    newest = call(a="failed", b="failed", c="empty")
    older = call(a="accepted", b="failed", c="failed", d="no_match")

    assert article_searches([newest, older]) == {
        "a": "found",
        "b": "failed",
        "c": "none",
        "d": "none",
    }
