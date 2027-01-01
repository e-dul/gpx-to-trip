"""Querying OpenStreetMap through the Overpass API.

One of the two network modules (the other is ``prefetch.fetch``), imported by
``cli.places`` alone. What it returns is parsed by ``survey``, which stays
testable without a connection.

A corridor is a union of padded rectangles, one per ``DEFAULT_SEGMENT_KM`` of
track (D-11): each stretch's bounding box widened by the category's radius,
which covers the radius on any track shape. The answer holds more than the
corridor and is filtered back to the radius by the caller. ``nwr`` with
``out center``, because campsites and guest houses are often ways or
relations. One query per tag group per chunk of rectangles: a combined query
would lose every category to one timeout. A ``Chunk``'s ``from_km``/``to_km``
are route kilometres, the span its rectangles cover. ``fetch_cached`` returns a
``FetchResult`` carrying ``retrieved_at`` and ``cached``; a caller takes the
retrieval time from it rather than a clock, since on a hit it is the entry's
own fetch time (D-20).

Data comes from OpenStreetMap contributors under the Open Database License. A
report built on it has to say so, and presence in OpenStreetMap is never
verification that a place exists, is open, or is reachable (D-11).

The HTTP call is a parameter rather than a hard-wired import, so the test suite
runs offline against recorded responses.

Server limits this works within: requests are rate-limited per IP and refused
with HTTP 429, and each request is capped by run time and memory, defaulting to
180 seconds. Queries therefore declare their own timeout, long routes are split
into chunks of a bounded statement count. A gateway status or a lost
connection is retried up to three times at doubling waits, a 429 once at the
server's ``Retry-After``, before the category is given up on (D-11). An empty
answer's confirmation is a request of its own, with the same retries (D-20),
and an empty answer confirmed is checked once against the server's
``/status``: a status page that fails as a gateway fails says the server is at
capacity, and the empty answer is a failure, not a zero.
A query the server rejected is not retried, since
retrying what it understood and declined only doubles the load, and
``OverpassRateLimited`` is kept apart from ``OverpassUnavailable`` because a
caller backs off on one and tries elsewhere on the other.
"""

from __future__ import annotations

import html
import json
import math
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any, Protocol

from gpx_to_trip.constants.network import (
    BODY_HEAD_CHARS,
    DEFAULT_QUERY_BUDGET,
    DEFAULT_QUERY_TIMEOUT_S,
    DEFAULT_RETRY_AFTER_S,
    RETRY_DELAYS_S,
    SERVER_ERROR_CHARS,
    STATUS_TIMEOUT_S,
)
from gpx_to_trip.constants.places import BROAD_KEYS, Category, TagGroup
from gpx_to_trip.types.network import CachedResponse, Chunk, FetchResult, GroupQuery
from gpx_to_trip.utils.geo import BoundingBox, Segment
from gpx_to_trip.utils.network import user_agent

# Local socket timeout, generous enough to let the server reach its own.
_DEFAULT_HTTP_TIMEOUT_S = 180.0


# Statuses worth a retry. 429 is the documented rate-limit response; the
# gateway statuses are what a loaded public instance returns instead of an
# answer, and in practice they clear on a later attempt as often as not.
_RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})


# Signature of the HTTP call: (endpoint, query) -> response body.
Transport = Callable[[str, str], str]

# Signature of the status page's GET: (status URL) -> response body.
StatusReader = Callable[[str], str]


class OverpassError(RuntimeError):
    """A query could not be completed.

    Raised rather than returned as an empty result, because "no places" and "no
    answer" must not be the same value anywhere in this codebase (D-04).
    """


class Hold:
    """The wait a server asked for, shared by every query of a pass (D-11).

    A query whose retry was refused too fails alone, and the next one would be
    sent at once: this keeps it back until the server's ``Retry-After`` is over.
    """

    def __init__(self, monotonic: Callable[[], float] = time.monotonic):
        self._monotonic = monotonic
        self._until: float | None = None

    def ask(self, seconds: float) -> None:
        self._until = self._monotonic() + seconds

    def wait(self, sleep: Callable[[float], None]) -> None:
        """Wait out what is left of it, once."""
        until, self._until = self._until, None
        if until is not None and (left := until - self._monotonic()) > 0:
            sleep(left)


class OverpassRateLimited(OverpassError):
    """The server refused the request under its per-IP rate limit."""


class OverpassUnavailable(OverpassError):
    """The server did not answer, twice: overloaded, or unreachable from here."""


class OverpassBusy(OverpassUnavailable):
    """An empty answer, confirmed, from a server whose ``/status`` says it is at capacity (D-20).

    A public instance at capacity answers HTTP 200 with no elements and no
    remark, twice as readily as once, and its status page then fails as a
    gateway fails (HTTP 502 «currently at capacity», 2026-12-22). The empty
    answer is not a zero, so it is the query's failure: not returned, not
    cached, the category unknown (R-05).
    """


class OverpassIncomplete(OverpassError):
    """The server answered, and said in a ``remark`` that it did not finish (D-50).

    Overpass reports a query it gave up on as HTTP 200 with a ``remark`` beside
    the element list -- ``runtime error: Query timed out`` with ``elements: []``
    is the measured case. Accepted as an answer, that is a zero meaning "the
    server stopped", recorded and cached as "nothing here". A remark *with*
    elements is a list cut short at an unknown point, which is the same false
    negative made partial and harder to see.

    Both are refused. ``partial_elements`` is how many elements came back
    anyway and were discarded: never observed so far, and kept so the run log
    can say whether it ever happens -- the evidence a softer rule would need.
    """

    def __init__(self, remark: str, partial_elements: int) -> None:
        self.remark = remark
        self.partial_elements = partial_elements
        if partial_elements:
            message = (
                f"Overpass did not finish the query and its partial answer of "
                f"{partial_elements} elements was rejected: {remark}"
            )
        else:
            message = f"Overpass did not finish the query: {remark}"
        super().__init__(message)


class ResponseCache(Protocol):
    """What ``fetch_cached`` needs of a cache, and nothing more.

    Declared here, beside ``Transport``, so this module stays free of the
    filesystem: the seam is network code's, the implementation is
    ``overpass_cache``'s. A cache applies its own expiry, so ``get`` returning
    an entry means that entry is usable and this module never weighs its age.
    """

    def get(
        self, endpoint: str, query: str, now: datetime | None = None
    ) -> CachedResponse | None: ...

    def put(
        self,
        endpoint: str,
        query: str,
        body: str,
        *,
        empty: bool,
        meta: Mapping[str, Any] | None = None,
        now: datetime | None = None,
    ) -> str: ...


def max_boxes_for(category: Category | TagGroup, query_budget: int = DEFAULT_QUERY_BUDGET) -> int:
    """How many rectangles of a tag group fit in one request (D-24).

    ``build_query`` emits one statement per exact filter per rectangle. The
    budget is per request and global, because the limit it stands for is the
    server's rather than the category's.
    """
    filters = filter_count(category)
    if query_budget < filters:
        raise ValueError(
            f"A query budget of {query_budget} cannot hold one rectangle of {filters} tag filters"
        )
    return query_budget // filters


def chunk_segments(segments: Sequence[Segment], max_boxes: int) -> list[Chunk]:
    """Consecutive ``segments`` grouped into requests of at most ``max_boxes`` rectangles.

    Filled in order rather than equalised in size: both take the same number
    of requests, so equalising would change every query's text, and with it
    every cache key, for no saving (D-24).
    """
    if max_boxes < 1:
        raise ValueError("max_boxes must be at least 1")
    return [
        Chunk(
            index=number,
            from_km=part[0].from_km,
            to_km=part[-1].to_km,
            boxes=[segment.box for segment in part],
        )
        for number, start in enumerate(range(0, len(segments), max_boxes), start=1)
        for part in [segments[start : start + max_boxes]]
    ]


def filter_count(category: Category | TagGroup) -> int:
    """Exact-match filters per rectangle: one per value, one for a key-only filter."""
    return sum(len(values) if values else 1 for _, values in category.tags)


def build_query(
    category: Category | TagGroup,
    boxes: Sequence[BoundingBox],
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> str:
    """An Overpass QL query for ``category`` inside ``boxes`` (D-11).

    One exact-match statement per value per rectangle, never a value regex
    (D-51): the two select the same objects, and the regex was the dominant
    cost measured. A rectangle's edges are rounded outward to the sixth
    decimal, so the rounding never takes a point out of it.

    ``nwr`` and ``out center`` rather than ``node`` and ``out``: campsites and
    many guest houses are mapped as ways or relations, and a node-only query
    would miss most of them. ``center`` gives each one a single coordinate to
    position against the route.
    """
    if not boxes:
        raise ValueError("Cannot build a query for no rectangle")
    statements = "\n".join(
        f"  nwr{tag_filter}({_bounds(box)});"
        for tag_filter in _tag_filters(category)
        for box in boxes
    )
    return f"[out:json][timeout:{timeout_s}];\n(\n{statements}\n);\nout center tags;"


def _bounds(box: BoundingBox) -> str:
    """``south,west,north,east`` at six decimals, each rounded away from the box's inside."""

    def down(value: float) -> str:
        return f"{math.floor(value * 1e6) / 1e6:.6f}"

    def up(value: float) -> str:
        return f"{math.ceil(value * 1e6) / 1e6:.6f}"

    return f"{down(box.min_lat)},{down(box.min_lon)},{up(box.max_lat)},{up(box.max_lon)}"


def _tag_filters(category: Category | TagGroup) -> list[str]:
    """The category's filters in Overpass QL, one exact match per value.

    A key with no value list accepts any value, which is how ``historic=*``
    covers the many kinds of historic site without listing them; it is a
    key lookup, not a regex, so it stays one filter. A filter's narrowing --
    a key it must carry, a value it must not -- is appended to its own
    statement and adds none (D-84).
    """
    groups = category.groups if isinstance(category, Category) else (category,)
    return [
        (f'["{key}"]' if value is None else f'["{key}"="{value}"]')
        + "".join(f'["{required}"]' for required in narrowing.required)
        + "".join(f'["{other}"!="{excluded}"]' for other, excluded in narrowing.excluded)
        for group in groups
        for key, values in group.tags
        for value in (values or [None])
        for narrowing in [group.narrowing_for(key, value)]
    ]


def group_queries(
    category: Category,
    segments: Sequence[Segment],
    query_budget: int = DEFAULT_QUERY_BUDGET,
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> list[GroupQuery]:
    """Every request one category's pass sends, group by group (D-24).

    ``segments`` are the category's rectangles, padded by its radius. Each
    group is chunked from its own filter count, so a group's chunk boundaries
    and query text depend on that group alone: a group added to a category
    adds its own requests and changes no other's (D-24).
    """
    return [
        GroupQuery(group, chunk, build_query(group, chunk.boxes, timeout_s))
        for group in category.groups
        for chunk in chunk_segments(segments, max_boxes_for(group, query_budget))
    ]


def broad_queries(
    categories: Mapping[str, Category],
    segments: Mapping[str, Sequence[Segment]],
    query_budget: int = DEFAULT_QUERY_BUDGET,
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> dict[str, list[GroupQuery]]:
    """One request per chunk for all of ``categories``, as each category's own list (D-24).

    A key of ``BROAD_KEYS`` they ask two or more values of is asked with any
    value, over the widest radius among its askers; every other filter as the
    exact form asks it. So the answer holds objects no category asked for, and
    ``category_share`` takes each one's. Every category's list carries the same
    query texts, to be sent once, with the category's own rectangles. A chunk
    holds as much route as the exact filters would allow, so the two forms are
    cut at comparable lengths.
    """
    asked: dict[str, int] = {}
    widest: dict[str, str] = {}
    for name, category in categories.items():
        for key, values in category.tags:
            asked[key] = asked.get(key, 0) + (len(values) if values else 1)
            if key not in widest or category.radius_m > categories[widest[key]].radius_m:
                widest[key] = name
    broad = [key for key in asked if key in BROAD_KEYS and asked[key] > 1]
    filters = sum(filter_count(category) for category in categories.values())
    if query_budget < filters:
        raise ValueError(
            f"A query budget of {query_budget} cannot hold one rectangle of {filters} tag filters"
        )
    chunks = {name: chunk_segments(segments[name], query_budget // filters) for name in categories}
    found: dict[str, list[GroupQuery]] = {name: [] for name in categories}
    for number in range(len(next(iter(chunks.values()), []))):
        lines = [
            f'  nwr["{key}"]({_bounds(box)});'
            for key in broad
            for box in chunks[widest[key]][number].boxes
        ]
        for name, category in categories.items():
            lines += [
                f"  nwr{tag_filter}({_bounds(box)});"
                for group in category.groups
                for key, values in group.tags
                if key not in broad
                for tag_filter in _tag_filters(
                    TagGroup(group.name, [(key, values)], group.narrowing)
                )
                for box in chunks[name][number].boxes
            ]
        statements = "\n".join(lines)
        query = f"[out:json][timeout:{timeout_s}];\n(\n{statements}\n);\nout center tags;"
        for name, category in categories.items():
            found[name].append(
                GroupQuery(category.groups[0], chunks[name][number], query, tuple(categories))
            )
    return found


def _asks_for(group: TagGroup, tags: Mapping[str, str]) -> bool:
    """Whether the group's exact query would select an object with ``tags``."""
    for key, values in group.tags:
        value = tags.get(key)
        if value is None or (values is not None and value not in values):
            continue
        narrowing = group.narrowing_for(key, None if values is None else value)
        if all(required in tags for required in narrowing.required) and not any(
            tags.get(other) == excluded for other, excluded in narrowing.excluded
        ):
            return True
    return False


def category_share(
    answer: FetchResult, category: Category, boxes: Sequence[BoundingBox]
) -> FetchResult:
    """What of a broad answer ``category``'s exact query over ``boxes`` would have returned.

    A node outside the rectangles is dropped, as the server would. A way or
    relation there may still reach into one, which its centre does not say, so
    it is kept: the radius decides, as for every place.
    """

    def inside(element: Mapping[str, Any]) -> bool:
        return element.get("type") != "node" or any(
            box.min_lat <= element["lat"] <= box.max_lat
            and box.min_lon <= element["lon"] <= box.max_lon
            for box in boxes
        )

    kept = [
        element
        for element in answer.parsed["elements"]
        if any(_asks_for(group, element.get("tags") or {}) for group in category.groups)
        and inside(element)
    ]
    return replace(answer, parsed={**answer.parsed, "elements": kept})


def http_transport(
    endpoint: str,
    query: str,
    timeout_s: float = _DEFAULT_HTTP_TIMEOUT_S,
) -> str:
    """POST ``query`` to ``endpoint`` and return the response body.

    The real network call. Replaced in tests by a function returning recorded
    responses.
    """
    request = urllib.request.Request(
        endpoint,
        data=query.encode("utf-8"),
        headers={"User-Agent": user_agent(), "Content-Type": "text/plain; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        return response.read().decode("utf-8")


def status_url(endpoint: str) -> str:
    """The instance's status page: the interpreter URL's last part replaced by ``status``."""
    return endpoint.rsplit("/", 1)[0] + "/status"


def http_status(url: str, timeout_s: float = STATUS_TIMEOUT_S) -> str:
    """GET the status page at ``url`` and return its body: the real call, replaced in tests."""
    request = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        return response.read().decode("utf-8", errors="replace")


def read_status(body: str) -> tuple[str, str]:
    """A status page answered with 200, read: ``free`` or ``unread``, and what it said.

    Overpass's page names a ``Rate limit`` line; the slots it lists are this
    address's own, held for a while after each of its queries, so they say
    nothing of the server's load and an answered page is a server answering.
    What is kept is that line and the slots line, never ``Connected as``,
    which is the caller's address. A page without the line is not a status
    page: ``unread``, its head kept.
    """
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    limit = [line for line in lines if line.lower().startswith("rate limit")]
    if not limit:
        return "unread", (lines[0] if lines else "an empty page")[:BODY_HEAD_CHARS]
    slots = [line for line in lines if "available now" in line.lower()]
    return "free", "; ".join(limit[:1] + slots[:1])


def fetch(
    endpoint: str,
    query: str,
    transport: Transport = http_transport,
    sleep: Callable[[float], None] | None = None,
    attempts: list[dict[str, str]] | None = None,
    status: StatusReader = http_status,
    hold: Hold | None = None,
) -> tuple[dict[str, Any], str]:
    """Run ``query`` and return the parsed response and its raw body.

    The raw body is returned alongside the parsed form so the caller can keep it
    as evidence: a parsing bug and bad upstream data are indistinguishable
    otherwise.

    A gateway status (502, 503, 504) or a lost connection is retried up to
    three times, waiting ``RETRY_DELAYS_S`` before each (D-11): a public
    instance under load drops a connection as readily as it refuses one, and
    its queue takes longer to clear than one short wait. A 429 is retried once,
    honouring ``Retry-After`` when the server supplies it; a second 429 ends
    the request, since waiting longer would make one polite tool hold a slot
    the server is asking it to release. ``hold`` keeps the next query of the
    same pass back for the wait that second 429 asked for.

    An empty answer is asked for a second time before it is believed. A server
    at capacity returns HTTP 200 with an empty element list and no remark,
    which is indistinguishable from a genuinely empty corridor and arrives at
    the caller as a count of zero rather than as a failure -- a false negative
    in the one direction this project must not be wrong in. A true zero
    survives being asked twice; a dropped result usually does not. If the
    second answer is also empty the empty answer stands, so a route that really
    has no water still reports none. The second question is a request like the
    first (D-20): retried the same way, and its failure is the query's.

    Two empty answers can still be a server at capacity, so the second is
    checked once against the server's ``/status`` through ``status``: a 5xx, a
    timeout or a lost connection there is ``OverpassBusy``; an answered page
    lets the empty answer stand, and so does a page that is not a status page
    or a 4xx (an instance without one), as it stood before the check.

    ``attempts``, where a caller passes a list, gains one ``outcome`` per
    request sent -- ``ok``, ``empty``, ``status`` with its ``reading`` (``free``,
    ``busy``, ``unread``) and what the page ``said``, or ``failed`` with its ``error``, and
    a body that is not JSON with the server's error text as ``server_error``
    where it is Overpass's error page, else its first ``BODY_HEAD_CHARS`` as
    ``body_head`` -- whether this returns or raises (D-21).

    An answer carrying a ``remark`` is ``OverpassIncomplete`` and is not
    retried: the measured timeouts repeated identically on every attempt, so a
    second try only holds a slot for another two minutes. That also keeps it
    out of ``_confirm_empty``, whose second question is for an empty list with
    no remark, and out of the cache, since nothing is written for a failure.

    Anything else -- a rejected query, a bad endpoint -- fails immediately.
    Retrying a request the server understood and declined only doubles the load.
    """
    log = [] if attempts is None else attempts
    if hold is not None:
        hold.wait(sleep or _sleep)
    try:
        parsed, body = _request(endpoint, query, transport, sleep, log)
        if parsed["elements"]:
            return parsed, body
        parsed, body = _confirm_empty(endpoint, query, transport, sleep, log)
    except OverpassRateLimited as exc:
        if hold is not None:
            hold.ask(_retry_delay(exc.__cause__))
        raise
    if not parsed["elements"]:
        _check_status(endpoint, status, log)
    return parsed, body


def _check_status(endpoint: str, status: StatusReader, attempts: list[dict[str, str]]) -> None:
    """The server's ``/status`` read once after a second empty answer (D-20).

    One request, not retried: it asks whether the server is answering now, and
    a retry would ask a different question. ``OverpassBusy`` where it is not.
    """
    url = status_url(endpoint)
    try:
        reading, said = read_status(status(url))
    except urllib.error.HTTPError as exc:
        reading = "busy" if exc.code >= 500 else "unread"
        said = f"HTTP {exc.code}"
    except OSError as exc:
        reading, said = "busy", str(exc) or type(exc).__name__
    attempts.append({"outcome": "status", "reading": reading, "said": said})
    if reading == "busy":
        raise OverpassBusy(
            f"Overpass answered empty twice, and its status page {url} answered {said}: "
            "the server is at capacity, so the empty answer is not a zero."
        )


def _request(
    endpoint: str,
    query: str,
    transport: Transport,
    sleep: Callable[[float], None] | None,
    attempts: list[dict[str, str]],
) -> tuple[dict[str, Any], str]:
    """One question to the server, with its retries (D-11).

    One schedule for every retryable failure: retry ``n`` waits
    ``RETRY_DELAYS_S[n]``, or the server's ``Retry-After`` for a 429. Two
    things end it early: a status that is not retryable, and a 429 after an
    earlier 429.
    """
    first: Exception | None = None
    rate_limited = False
    waited = 0.0
    for retry in range(len(RETRY_DELAYS_S) + 1):
        try:
            return _attempt(endpoint, query, transport, attempts)
        except urllib.error.HTTPError as exc:
            if exc.code not in _RETRYABLE_STATUSES:
                raise OverpassError(f"Overpass returned HTTP {exc.code}: {exc.reason}") from exc
            failure: Exception = exc
        except OSError as exc:
            failure = exc
        if first is None:
            first = failure
        is_429 = isinstance(failure, urllib.error.HTTPError) and failure.code == 429
        if is_429 and rate_limited:
            raise OverpassRateLimited(
                f"Overpass is rate limiting this address (HTTP 429) and refused "
                f"the retry after {waited:.0f} s."
            ) from failure
        rate_limited = rate_limited or is_429
        if retry == len(RETRY_DELAYS_S):
            raise _gave_up(failure, first, retry, waited) from failure
        delay = _retry_delay(failure) if is_429 else RETRY_DELAYS_S[retry]
        (sleep or _sleep)(delay)
        waited += delay
    raise AssertionError("unreachable: the last pass returns or raises")


def _gave_up(failure: Exception, first: Exception, retries: int, waited: float) -> OverpassError:
    """The error that ends a request whose retries all failed.

    The message distinguishes the ways this ends, because a caller acts
    differently on each: back off and come back later, try another endpoint,
    or check the connection.
    """
    tried = f"including on {retries} retries over {waited:.0f} s"
    if isinstance(failure, urllib.error.HTTPError):
        return OverpassUnavailable(
            f"Overpass did not answer (HTTP {failure.code}: {failure.reason}), {tried}."
        )
    began = f"HTTP {first.code}" if isinstance(first, urllib.error.HTTPError) else str(first)
    return OverpassUnavailable(
        f"Overpass could not be reached: {failure}, {tried}. "
        f"The first attempt failed with {began or 'no response'}."
    )


def _attempt(
    endpoint: str, query: str, transport: Transport, attempts: list[dict[str, str]]
) -> tuple[dict[str, Any], str]:
    """One request sent, its outcome recorded whatever it was."""
    try:
        body = transport(endpoint, query)
    except OSError as exc:
        error = f"HTTP {exc.code}" if isinstance(exc, urllib.error.HTTPError) else str(exc)
        attempts.append({"outcome": "failed", "error": error or type(exc).__name__})
        raise
    try:
        parsed = _parse(body)
    except OverpassError as exc:
        failed = {"outcome": "failed", "error": str(exc)}
        if not isinstance(exc, OverpassIncomplete):
            said = _server_error(body)
            if said:
                failed["server_error"] = said
            else:
                failed["body_head"] = body[:BODY_HEAD_CHARS]
        attempts.append(failed)
        raise
    attempts.append({"outcome": "ok" if parsed["elements"] else "empty"})
    return parsed, body


def fetch_cached(
    endpoint: str,
    query: str,
    cache: ResponseCache | None = None,
    transport: Transport = http_transport,
    sleep: Callable[[float], None] | None = None,
    refresh: bool = False,
    meta: Mapping[str, Any] | None = None,
    attempts: list[dict[str, str]] | None = None,
    clock: Callable[[], datetime] | None = None,
    status: StatusReader = http_status,
    hold: Hold | None = None,
) -> FetchResult:
    """``fetch``, served from ``cache`` when it already holds this query.

    A wrapper rather than a branch inside ``fetch``, for one reason worth
    stating because it is easy to undo: ``fetch`` asks an empty answer a second
    time before believing it (D-20), and that second request carries the
    byte-identical query. A cache consulted inside ``fetch``, or around its
    ``transport``, would answer the confirmation from the entry the first
    attempt just wrote -- and the false-negative guard would silently stop
    existing while every test still passed. Here the cache is strictly outside
    the retry and the confirmation, so the structure, not someone's memory,
    keeps them live.

    ``refresh`` forces a miss and rewrites the entry. A failed query raises and
    nothing is written, so an outage never becomes a cached "nothing here".
    ``attempts``, ``status`` and ``hold`` are ``fetch``'s; a hit sends nothing and adds none.
    ``clock`` says when the answer arrived, now by default; a replayed answer
    takes its recording's fetch time (D-100).
    """
    if cache is not None and not refresh:
        hit = _from_cache(cache, endpoint, query)
        if hit is not None:
            return hit

    parsed, body = fetch(
        endpoint,
        query,
        transport=transport,
        sleep=sleep,
        attempts=attempts,
        status=status,
        hold=hold,
    )
    retrieved_at = clock() if clock is not None else datetime.now(UTC)
    if cache is not None:
        cache.put(
            endpoint,
            query,
            body,
            empty=not parsed["elements"],
            meta=meta,
            now=retrieved_at,
        )
    return FetchResult(parsed=parsed, body=body, retrieved_at=retrieved_at, cached=False)


def _from_cache(cache: ResponseCache, endpoint: str, query: str) -> FetchResult | None:
    """A usable entry as a result, or ``None`` for anything else.

    A cache that cannot be read, or that holds a body which no longer parses,
    is a miss. A damaged cache must not be able to fail a planning run, and the
    network answer is always available to replace it.
    """
    entry = cache.get(endpoint, query)
    if entry is None:
        return None
    try:
        parsed = _parse(entry.body)
    except OverpassError:
        return None
    return FetchResult(
        parsed=parsed,
        body=entry.body,
        retrieved_at=entry.fetched_at,
        cached=True,
    )


def _parse(body: str) -> dict[str, Any]:
    """The response as JSON, or an error naming what came back instead."""
    try:
        parsed = json.loads(body)
    except ValueError as exc:
        said = _server_error(body)
        if said:
            raise OverpassError(f"Overpass returned an error page, not JSON: {said}") from exc
        raise OverpassError(f"Overpass returned a response that is not JSON: {exc}") from exc

    remark = parsed.get("remark")
    if "elements" not in parsed:
        if remark:
            raise OverpassIncomplete(str(remark), 0)
        raise OverpassError("Overpass returned no elements: no elements and no remark")
    if remark:
        # Refused with or without elements: a remark says the answer is not the
        # whole answer, and nothing downstream can tell how much is missing.
        raise OverpassIncomplete(str(remark), len(parsed["elements"]))

    return parsed


# Overpass's error page: ``<p><strong ...>Error</strong>: the message </p>``.
_ERROR_PARAGRAPH = re.compile(
    r"<strong[^>]*>\s*Error\s*</strong>\s*:?(.*?)</p>", re.IGNORECASE | re.DOTALL
)
_TAG = re.compile(r"<[^>]+>")


def _server_error(body: str) -> str | None:
    """The error text of Overpass's error page, or None for any other body.

    The page opens with a preamble on the data's licence, so its first
    characters never held the error (D-11).
    """
    found = [
        " ".join(html.unescape(_TAG.sub("", text)).split())
        for text in _ERROR_PARAGRAPH.findall(body)
    ]
    said = " | ".join(text for text in found if text)
    return said[:SERVER_ERROR_CHARS] or None


def _confirm_empty(
    endpoint: str,
    query: str,
    transport: Transport,
    sleep: Callable[[float], None] | None,
    attempts: list[dict[str, str]],
) -> tuple[dict[str, Any], str]:
    """Ask once more, and take that answer: an empty one is then a confirmed zero.

    A request like any other (D-20): the same retries, and a failure after
    them is the query's failure. An empty answer nobody could confirm is not a zero, so it
    is neither returned nor cached.
    """
    (sleep or _sleep)(DEFAULT_RETRY_AFTER_S)
    return _request(endpoint, query, transport, sleep, attempts)


def _retry_delay(error: BaseException | None) -> float:
    """How long to wait before the retry, from the server's own header."""
    header = getattr(error, "headers", None)
    value = header.get("Retry-After") if header is not None else None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return DEFAULT_RETRY_AFTER_S


def _sleep(seconds: float) -> None:
    time.sleep(seconds)
