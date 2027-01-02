"""Tests for the requests to Overpass: retries, confirmations, the cache and the errors.

The transport is injected, so the suite never reaches the network. One test is
marked ``network`` and is deselected by default; it is there to be run
deliberately against a real endpoint.
"""

from __future__ import annotations

import json
import urllib.error
from datetime import UTC, datetime

import pytest
from helpers.paths import FIXTURES as TEST_FIXTURES

from gpx_to_trip.constants.network import BODY_HEAD_CHARS, DEFAULT_RETRY_AFTER_S, RETRY_DELAYS_S
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.overpass import (
    Hold,
    OverpassBusy,
    OverpassError,
    OverpassIncomplete,
    OverpassRateLimited,
    OverpassUnavailable,
    fetch,
    read_status,
    status_url,
)
from gpx_to_trip.overpass_query import (
    build_query,
)
from gpx_to_trip.utils.geo import (
    BoundingBox,
    Point,
    padded_box,
)

FIXTURES = TEST_FIXTURES / "overpass"


def _free(url: str) -> str:
    """A status page read 2026-12-22 (ovp.dresel.systems), its caller's address zeroed."""
    return (FIXTURES / "status-free.txt").read_text(encoding="utf-8")


def _boxes(count: int = 2) -> list[BoundingBox]:
    """``count`` rectangles over consecutive points of a short line, at 400 m."""
    line = [Point(49.4717 + i * 0.0018, 20.0192) for i in range(count + 1)]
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


# --- rectangles --------------------------------------------------------------


# --- chunking ----------------------------------------------------------------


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
