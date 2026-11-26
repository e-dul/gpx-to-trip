"""Querying OpenStreetMap through the Overpass API.

One of the two network modules (the other is ``prefetch``), imported by
``cli.places`` alone. What it returns is parsed by ``survey``, which stays
testable without a connection.

One request covers a corridor as a union of one ``around`` per thinned vertex:
the linestring form of ``around`` is valid Overpass and matches nothing against
the server (D-11), so do not simplify it back. Vertex spacing comes from each
category's radius (``survey.vertex_spacing_for``). ``nwr`` with ``out center``,
because campsites and guest houses are often ways or relations. One query per
category per chunk: a combined query would lose every category to one timeout.
A ``Chunk``'s ``from_km``/``to_km`` are route kilometres, from ``positions_m``
via ``geo.decimate_indices``, while where to split is decided on the thinned
line, which is what the server's work scales with. ``fetch_cached`` returns a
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
answer's confirmation is a request of its own, with the same retries (D-20).
A query the server rejected is not retried, since
retrying what it understood and declined only doubles the load, and
``OverpassRateLimited`` is kept apart from ``OverpassUnavailable`` because a
caller backs off on one and tries elsewhere on the other.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from . import __version__
from .geo import Point, cumulative_distances_m
from .places import Category, TagGroup
from .survey import query_radius_for

# Measured 2026-11-10 against `overpass-api.de`, over two runs of three
# interleaved rounds on `example/single-day.gpx`: this instance answered the
# same objects -- equal digests of the sorted `(osm_type, osm_id)` set on
# `water`, `attraction`, `food` and `overnight` -- in a fifth to a half of the
# time, 38 s against 92 s on the budget-sized `water` chunk. It is not the
# sturdier of the two (5 of 15 attempts refused, against 6 of 15), and its
# `timestamp_osm_base` was two days behind and unchanging, which is the field
# to re-read before anything depends on this instance being current.
DEFAULT_ENDPOINT = "https://ovp.dresel.systems/api/interpreter"

# Declared inside each query. Well under the server's 180 s default, so a query
# that is too broad fails as a query rather than occupying a slot for minutes.
DEFAULT_QUERY_TIMEOUT_S = 120

# Local socket timeout, generous enough to let the server reach its own.
DEFAULT_HTTP_TIMEOUT_S = 180.0

# Overpass statements per request. A corridor query over a whole long route can
# exceed the server's time budget, and one failure then costs the entire route,
# so a route is split until each request fits under this budget.
#
# The server's work is bound by the number of statements it runs, which is one
# ``around`` per exact tag filter per vertex -- so the budget is stated in the
# unit the limit is actually in, and the route length per request is derived
# from it rather than configured. A route kilometre is the wrong unit for the
# same limit: vertex spacing is derived from each category's radius, so one
# width spanned 18 statements for ``overnight`` and 560 for ``rest`` at 50 km.
#
# Counted in exact-match statements (D-51), which cost 0.05-0.075 s each on the
# default endpoint whatever the radius; the regex statements this budget was
# first set in cost 0.1 s to 1 s, which is what made the old figure a poor
# predictor. 420 is the largest exact request measured: ``rest`` over 60
# vertices at seven filters, 28 s in the bench and up to 104 s in live runs,
# where the declared timeout is near what a full request takes (D-24).
DEFAULT_QUERY_BUDGET = 420

# The pause before an empty answer is asked again (D-20), and the first retry's
# wait.
DEFAULT_RETRY_AFTER_S = 5.0

# The waits before each retry, doubling (D-11). A 502 or 504 is the public
# instance's queue being full, and a retry five seconds later meets the same
# queue; the server's status page asks for doubling. 35 s of waiting is far
# below the cost of a category given up on and queried again from scratch. A
# 429 takes the server's ``Retry-After`` in place of the step's wait.
RETRY_DELAYS_S: tuple[float, ...] = (DEFAULT_RETRY_AFTER_S, 10.0, 20.0)

# Statuses worth a retry. 429 is the documented rate-limit response; the
# gateway statuses are what a loaded public instance returns instead of an
# answer, and in practice they clear on a later attempt as often as not.
RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})

# How much of a body that is not JSON its attempt keeps. Such a body has been
# seen twice and never read (an HTML page from the server, presumably); the
# head is what says what it was.
BODY_HEAD_CHARS = 200

USER_AGENT = f"gpx-to-trip/{__version__} (experimental cycling trip planner)"

# Signature of the HTTP call: (endpoint, query) -> response body.
Transport = Callable[[str, str], str]


class OverpassError(RuntimeError):
    """A query could not be completed.

    Raised rather than returned as an empty result, because "no places" and "no
    answer" must not be the same value anywhere in this codebase (D-04).
    """


class OverpassRateLimited(OverpassError):
    """The server refused the request under its per-IP rate limit."""


class OverpassUnavailable(OverpassError):
    """The server did not answer, twice: overloaded, or unreachable from here."""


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


@dataclass(frozen=True)
class CachedResponse:
    """A response a cache already held, with the time it was actually fetched."""

    body: str
    fetched_at: datetime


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


@dataclass(frozen=True)
class FetchResult:
    """One answer, and whether it came from the network or from a cache.

    ``retrieved_at`` is the entry's own fetch time on a hit and the moment the
    response arrived on a miss -- never the moment of the hit. It is what a
    ``Source`` record carries, so a month-old answer cannot be reported as
    newly checked (R-05, D-12). The caller takes this field rather than reading
    a clock, which is the whole reason this type exists.
    """

    parsed: dict[str, Any]
    body: str
    retrieved_at: datetime
    cached: bool

    @property
    def elements(self) -> int:
        return len(self.parsed["elements"])


@dataclass(frozen=True)
class Chunk:
    """One stretch of route queried in a single request.

    ``from_km`` and ``to_km`` are kilometres along the *route*, the same
    measure as a place's ``at_km``, so a chunk's span can be read beside the
    places it contains. They are not the length of the geometry sent: a thinned
    line is shorter than the route it follows, and how much shorter depends on
    the category's spacing.
    """

    index: int
    from_km: float
    to_km: float
    line: list[Point]


def max_vertices_for(
    category: Category | TagGroup, query_budget: int = DEFAULT_QUERY_BUDGET
) -> int:
    """How many vertices of a tag group's corridor fit in one request.

    ``build_query`` emits one ``around`` per exact filter per vertex, so a
    category with ten values reaches the budget on a tenth of the vertices a
    single-value one does. The budget is per request and global, because the
    limit it stands for is the server's rather than the category's.
    """
    filters = filter_count(category)
    if query_budget < filters * 2:
        raise ValueError(
            f"A query budget of {query_budget} cannot hold two vertices of "
            f"{filters} tag filters; a chunk of one vertex is not a corridor"
        )
    return query_budget // filters


def chunk_track(
    points: Sequence[Point],
    max_vertices: int,
    positions_m: Sequence[float] | None = None,
) -> list[Chunk]:
    """Split already-thinned ``points`` into stretches of at most ``max_vertices``.

    Consecutive chunks share their boundary vertex, so the corridor has no seam
    at which a place could fall outside every chunk. The overlap is why results
    are deduplicated, and it is why a chunk advances by ``max_vertices - 1``.

    Splitting on the vertex count rather than on a route or thinned length is
    what makes the request bound exact instead of proportional: the server's
    work follows the statements it runs, and ``max_vertices_for`` converts the
    statement budget into this figure. The chunks are filled in order rather
    than equalised in size -- equalising gives the same number of requests,
    since both take ``ceil((n - 1) / (max_vertices - 1))``, so it would change
    every query's text for no saving.

    ``positions_m`` gives each vertex's distance along the original track --
    from ``geo.decimate_indices`` -- and is what the reported span is taken
    from. Without it the span falls back to the thinned line's own distances,
    which understates where a chunk actually is.
    """
    if max_vertices < 2:
        raise ValueError("max_vertices must be at least 2")
    if positions_m is not None and len(positions_m) != len(points):
        raise ValueError("positions_m must give one distance per point")
    if len(points) < 2:
        at_km = (positions_m[0] / 1000.0) if positions_m else 0.0
        return [Chunk(index=1, from_km=at_km, to_km=at_km, line=list(points))]

    reported = positions_m if positions_m is not None else cumulative_distances_m(points)

    chunks: list[Chunk] = []
    start = 0
    while start < len(points) - 1:
        end = min(start + max_vertices - 1, len(points) - 1)
        chunks.append(
            Chunk(
                index=len(chunks) + 1,
                from_km=reported[start] / 1000.0,
                to_km=reported[end] / 1000.0,
                line=list(points[start : end + 1]),
            )
        )
        start = end

    return chunks


def filter_count(category: Category | TagGroup) -> int:
    """Exact-match filters per vertex: one per value, one for a key-only filter."""
    return sum(len(values) if values else 1 for _, values in category.tags)


def build_query(
    category: Category | TagGroup,
    line: Sequence[Point],
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
    radius_m: float | None = None,
) -> str:
    """An Overpass QL query for ``category`` within ``radius_m`` of ``line``.

    ``radius_m`` defaults to ``survey.query_radius_for`` of the category's
    radius, which is wider than it for a category under the query floor
    (D-52); the caller filters the answer back to the category's own radius.

    One exact-match statement per value, never a value regex (D-51). The two
    select the same objects, and the regex was the dominant cost measured:
    ``natural`` took 52 s as a regex and 3 s as exact matches over the same ten
    vertices.

    One ``around`` per vertex, unioned, rather than one ``around`` carrying the
    whole line. The linestring form is documented and accepted, and against
    this server it matched nothing: 27 correct vertices at a 2500 m radius
    returned no elements while a single one of those same vertices returned 36.
    A union of circles is the form that answers. The vertices are thinned
    against the radius rather than to a fixed spacing -- see
    ``survey.vertex_spacing_for``, which guarantees the category's radius under
    the query floor and holds roughly 93% of it on a straight track elsewhere.

    ``nwr`` and ``out center`` rather than ``node`` and ``out``: campsites and
    many guest houses are mapped as ways or relations, and a node-only query
    would miss most of them. ``center`` gives each one a single coordinate to
    position against the route.
    """
    if not line:
        raise ValueError("Cannot build a query for an empty line")

    if radius_m is None:
        if not isinstance(category, Category):
            raise ValueError("A tag group's query needs its category's radius_m")
        radius_m = query_radius_for(category.radius_m)
    statements = "\n".join(
        f"  nwr{tag_filter}(around:{radius_m:.0f},{point.lat:.6f},{point.lon:.6f});"
        for tag_filter in _tag_filters(category)
        for point in line
    )
    return f"[out:json][timeout:{timeout_s}];\n(\n{statements}\n);\nout center tags;"


def _tag_filters(category: Category | TagGroup) -> list[str]:
    """The category's filters in Overpass QL, one exact match per value.

    A key with no value list accepts any value, which is how ``historic=*``
    covers the many kinds of historic site without listing them; it is a
    key lookup, not a regex, so it stays one filter.
    """
    return [
        f'["{key}"]' if values is None else f'["{key}"="{value}"]'
        for key, values in category.tags
        for value in (values or [None])
    ]


@dataclass(frozen=True)
class GroupQuery:
    """One request of a category's pass: a tag group over one chunk."""

    group: TagGroup
    chunk: Chunk
    query: str


def group_queries(
    category: Category,
    points: Sequence[Point],
    positions_m: Sequence[float],
    radius_m: float,
    query_budget: int = DEFAULT_QUERY_BUDGET,
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> list[GroupQuery]:
    """Every request one category's pass sends, group by group (D-24).

    ``points`` is the track already thinned for the category, and
    ``positions_m`` each vertex's distance along the original track. Each
    group is chunked from its own filter count, so a group's chunk boundaries
    and query text depend on that group alone: a group added to a category
    adds its own requests and changes no other's (D-24).
    """
    return [
        GroupQuery(group, chunk, build_query(group, chunk.line, timeout_s, radius_m=radius_m))
        for group in category.groups
        for chunk in chunk_track(
            points, max_vertices_for(group, query_budget), positions_m=positions_m
        )
    ]


def http_transport(
    endpoint: str,
    query: str,
    timeout_s: float = DEFAULT_HTTP_TIMEOUT_S,
) -> str:
    """POST ``query`` to ``endpoint`` and return the response body.

    The real network call. Replaced in tests by a function returning recorded
    responses.
    """
    request = urllib.request.Request(
        endpoint,
        data=query.encode("utf-8"),
        headers={"User-Agent": USER_AGENT, "Content-Type": "text/plain; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        return response.read().decode("utf-8")


def fetch(
    endpoint: str,
    query: str,
    transport: Transport = http_transport,
    sleep: Callable[[float], None] | None = None,
    attempts: list[dict[str, str]] | None = None,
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
    the server is asking it to release.

    An empty answer is asked for a second time before it is believed. A server
    at capacity returns HTTP 200 with an empty element list and no remark,
    which is indistinguishable from a genuinely empty corridor and arrives at
    the caller as a count of zero rather than as a failure -- a false negative
    in the one direction this project must not be wrong in. A true zero
    survives being asked twice; a dropped result usually does not. If the
    second answer is also empty the empty answer stands, so a route that really
    has no water still reports none. The second question is a request like the
    first (D-20): retried the same way, and its failure is the query's.

    ``attempts``, where a caller passes a list, gains one ``outcome`` per
    request sent -- ``ok``, ``empty``, or ``failed`` with its ``error``, and
    a body that is not JSON with its first ``BODY_HEAD_CHARS`` as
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
    parsed, body = _request(endpoint, query, transport, sleep, log)
    if parsed["elements"]:
        return parsed, body

    return _confirm_empty(endpoint, query, transport, sleep, log)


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
            if exc.code not in RETRYABLE_STATUSES:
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
    ``attempts`` is ``fetch``'s; a hit sends nothing and adds none.
    ``clock`` says when the answer arrived, now by default; a replayed answer
    takes its recording's fetch time (D-100).
    """
    if cache is not None and not refresh:
        hit = _from_cache(cache, endpoint, query)
        if hit is not None:
            return hit

    parsed, body = fetch(endpoint, query, transport=transport, sleep=sleep, attempts=attempts)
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


def _retry_delay(error: Exception) -> float:
    """How long to wait before the retry, from the server's own header."""
    header = getattr(error, "headers", None)
    value = header.get("Retry-After") if header is not None else None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return DEFAULT_RETRY_AFTER_S


def _sleep(seconds: float) -> None:
    import time

    time.sleep(seconds)
