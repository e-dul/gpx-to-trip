"""The scripts' way to an open service: one pace, and a stop at the second refusal."""

from __future__ import annotations

import email.message
import json
import urllib.error

import pytest

from gpx_to_trip_tools.asking import Asker, Stopped, Unanswered

WIKI = "https://pl.wikipedia.org/api/rest_v1/page/summary/"
SEARCH = "https://pl.wikipedia.org/w/api.php?action=query&list=geosearch&gscoord=1%7C2"
SITE = "https://zamek.example/"
OVERPASS = "https://overpass.example/api/interpreter"
BUSY = json.dumps({"error": {"code": "cirrussearch-too-busy-error", "info": "too busy"}})
FOUND = json.dumps({"query": {"geosearch": []}})


def _http(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    return urllib.error.HTTPError("https://x", code, "no", headers, None)


def _asker(answers: list) -> tuple[Asker, list[str], list[float]]:
    """An asker given ``answers`` in turn, with what it asked and how long it waited."""
    asked, waits, now = [], [], [0.0]

    def answer(key: str):
        asked.append(key)
        given = answers.pop(0)
        if isinstance(given, Exception):
            raise given
        return given

    def sleep(seconds: float) -> None:
        waits.append(seconds)
        now[0] += seconds

    asker = Asker(
        lambda url, timeout: answer(url),
        lambda endpoint, query: answer(query),
        lambda url: answer("status"),
        sleep=sleep,
        monotonic=lambda: now[0],
    )
    return asker, asked, waits


OK = (200, "application/json", "{}")


def test_one_refusal_is_waited_out_and_the_second_ends_every_request():
    asker, asked, waits = _asker([_http(429, "7"), OK, _http(429, "7"), OK])
    assert asker.page(WIKI + "A") == OK
    assert waits == [7.0]
    with pytest.raises(Stopped, match="refused 2 times"):
        asker.page(WIKI + "B")
    assert asked == [WIKI + "A", WIKI + "A", WIKI + "B"]


def test_a_wait_longer_than_the_package_waits_ends_it_at_once():
    asker, asked, waits = _asker([_http(429, "60")])
    with pytest.raises(Stopped, match="60 s"):
        asker.page(WIKI + "A")
    assert len(asked) == 1 and waits == []


def test_a_busy_search_is_a_refusal_and_never_an_answer():
    asker, asked, _ = _asker([(200, "application/json", BUSY), (200, "application/json", FOUND)])
    assert asker.page(SEARCH)[2] == FOUND
    assert asker.refusals == 1 and len(asked) == 2

    asker, asked, _ = _asker([(200, "application/json", BUSY)] * 2)
    with pytest.raises(Stopped):
        asker.page(SEARCH)


@pytest.mark.parametrize("failure", [urllib.error.URLError("reset"), _http(502)])
def test_a_lost_connection_or_a_gateway_error_is_unanswered(failure):
    asker, _, _ = _asker([failure, OK])
    with pytest.raises(Unanswered):
        asker.page(WIKI + "A")
    assert asker.page(WIKI + "B") == OK


def test_a_missing_article_and_a_failing_website_are_answers():
    asker, asked, _ = _asker([_http(404), _http(503), urllib.error.URLError("gone"), OK])
    for url in (WIKI + "A", SITE, SITE):
        with pytest.raises(OSError):
            asker.page(url)
    assert asker.page(SITE) == OK
    assert asker.refusals == 0 and len(asked) == 4


def test_overpass_stops_at_its_second_refusal_too():
    answer = json.dumps({"elements": [{"type": "node", "id": 1}]})
    asker, asked, _ = _asker(["<html>busy", _http(429), answer])
    with pytest.raises(Exception, match="JSON"):
        asker.overpass(OVERPASS, "one")
    with pytest.raises(Stopped):
        asker.overpass(OVERPASS, "two")
    assert asked == ["one", "two"]
