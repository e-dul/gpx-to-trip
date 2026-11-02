"""Querying OpenStreetMap through the Overpass API.

The only module in the package that touches the network, imported only by
``cli``. Everything it returns is parsed by ``places``, which stays testable
without a connection.

Data comes from OpenStreetMap contributors under the Open Database License. A
report built on it has to say so, and presence in OpenStreetMap is never
verification that a place exists, is open, or is reachable (D-11).

The HTTP call is a parameter rather than a hard-wired import, so the test suite
runs offline against recorded responses.

Server limits this works within: requests are rate-limited per IP and refused
with HTTP 429, and each request is capped by run time and memory, defaulting to
180 seconds. Queries therefore declare their own timeout, long routes are split
into chunks, and a 429 is retried once before the category is given up on.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from . import __version__
from .geo import Point, cumulative_distances_m
from .places import Category

DEFAULT_ENDPOINT = "https://overpass-api.de/api/interpreter"

# Declared inside each query. Well under the server's 180 s default, so a query
# that is too broad fails as a query rather than occupying a slot for minutes.
DEFAULT_QUERY_TIMEOUT_S = 120

# Local socket timeout, generous enough to let the server reach its own.
DEFAULT_HTTP_TIMEOUT_S = 180.0

# Route length per request. A corridor query over a whole long route can exceed
# the server's time budget, and one failure then costs the entire route.
DEFAULT_CHUNK_KM = 50.0

# How long to wait before the single retry when no Retry-After is given.
DEFAULT_RETRY_AFTER_S = 5.0

# Statuses worth one retry. 429 is the documented rate-limit response; the
# gateway statuses are what a loaded public instance returns instead of an
# answer, and in practice they clear on a second attempt as often as not.
RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})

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


@dataclass(frozen=True)
class Chunk:
    """One stretch of route queried in a single request."""

    index: int
    from_km: float
    to_km: float
    line: list[Point]


def chunk_track(
    points: Sequence[Point],
    chunk_km: float = DEFAULT_CHUNK_KM,
) -> list[Chunk]:
    """Split already-thinned ``points`` into stretches of at most ``chunk_km``.

    Consecutive chunks share their boundary vertex, so the corridor has no seam
    at which a place could fall outside every chunk. The overlap is why results
    are deduplicated.
    """
    if chunk_km <= 0:
        raise ValueError("chunk_km must be positive")
    if len(points) < 2:
        return [Chunk(index=1, from_km=0.0, to_km=0.0, line=list(points))]

    distances = cumulative_distances_m(points)
    chunk_m = chunk_km * 1000.0

    chunks: list[Chunk] = []
    start = 0
    while start < len(points) - 1:
        limit = distances[start] + chunk_m
        end = start
        while end < len(points) - 1 and distances[end + 1] <= limit:
            end += 1
        if end == start:  # a single hop longer than one chunk
            end = start + 1
        chunks.append(
            Chunk(
                index=len(chunks) + 1,
                from_km=distances[start] / 1000.0,
                to_km=distances[end] / 1000.0,
                line=list(points[start : end + 1]),
            )
        )
        start = end

    return chunks


def build_query(
    category: Category,
    line: Sequence[Point],
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> str:
    """An Overpass QL query for ``category`` within its radius of ``line``.

    One ``around`` per vertex, unioned, rather than one ``around`` carrying the
    whole line. The linestring form is documented and accepted, and against
    this server it matched nothing: 27 correct vertices at a 2500 m radius
    returned no elements while a single one of those same vertices returned 36.
    A union of circles is the form that answers, and the geometry is sound
    because the vertices are thinned against the radius rather than to a fixed
    spacing -- see ``places.VERTEX_SPACING_FRACTION``, which keeps the corridor
    at roughly 93% of the radius at its narrowest, midway between two vertices.

    ``nwr`` and ``out center`` rather than ``node`` and ``out``: campsites and
    many guest houses are mapped as ways or relations, and a node-only query
    would miss most of them. ``center`` gives each one a single coordinate to
    position against the route.
    """
    if not line:
        raise ValueError("Cannot build a query for an empty line")

    statements = "\n".join(
        f"  nwr{_tag_filter(key, values)}"
        f"(around:{category.radius_m:.0f},{point.lat:.6f},{point.lon:.6f});"
        for key, values in category.tags
        for point in line
    )
    return f"[out:json][timeout:{timeout_s}];\n(\n{statements}\n);\nout center tags;"


def _tag_filter(key: str, values: Sequence[str] | None) -> str:
    """One tag filter in Overpass QL.

    A category with no value list accepts any value for the key, which is how
    ``historic=*`` covers the many kinds of historic site without listing them.
    """
    if values is None:
        return f'["{key}"]'
    return f'["{key}"~"^({"|".join(values)})$"]'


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
) -> tuple[dict[str, Any], str]:
    """Run ``query`` and return the parsed response and its raw body.

    The raw body is returned alongside the parsed form so the caller can keep it
    as evidence: a parsing bug and bad upstream data are indistinguishable
    otherwise.

    A rate-limited or unavailable request is retried once, honouring
    ``Retry-After`` when the server supplies it, and then given up on. Waiting
    longer would make one polite tool hold a slot the server is asking it to
    release. A timeout is also retried once: a public instance under load drops
    a connection as readily as it refuses one, and a lost connection is no more
    final than a 503.

    An empty answer is asked for a second time before it is believed. A server
    at capacity returns HTTP 200 with an empty element list and no remark,
    which is indistinguishable from a genuinely empty corridor and arrives at
    the caller as a count of zero rather than as a failure -- a false negative
    in the one direction this project must not be wrong in. A true zero
    survives being asked twice; a dropped result usually does not. If the
    second answer is also empty the empty answer stands, so a route that really
    has no water still reports none.

    Anything else -- a rejected query, a bad endpoint -- fails immediately.
    Retrying a request the server understood and declined only doubles the load.
    """
    try:
        body = transport(endpoint, query)
    except urllib.error.HTTPError as exc:
        if exc.code not in RETRYABLE_STATUSES:
            raise OverpassError(f"Overpass returned HTTP {exc.code}: {exc.reason}") from exc
        body = _retry(endpoint, query, transport, sleep, _retry_delay(exc), exc.code)
    except OSError as exc:
        body = _retry(endpoint, query, transport, sleep, DEFAULT_RETRY_AFTER_S, None, exc)

    parsed = _parse(body)
    if parsed["elements"]:
        return parsed, body

    return _confirm_empty(endpoint, query, transport, sleep, parsed, body)


def _parse(body: str) -> dict[str, Any]:
    """The response as JSON, or an error naming what came back instead."""
    try:
        parsed = json.loads(body)
    except ValueError as exc:
        raise OverpassError(f"Overpass returned a response that is not JSON: {exc}") from exc

    if "elements" not in parsed:
        remark = parsed.get("remark", "no elements and no remark")
        raise OverpassError(f"Overpass returned no elements: {remark}")

    return parsed


def _confirm_empty(
    endpoint: str,
    query: str,
    transport: Transport,
    sleep: Callable[[float], None] | None,
    parsed: dict[str, Any],
    body: str,
) -> tuple[dict[str, Any], str]:
    """Ask once more, and prefer whichever answer found something.

    A failure on the second attempt is not allowed to turn an answer we already
    have into an error: the first empty result stands, and the caller reports a
    zero it was unable to confirm rather than losing the category entirely.
    """
    (sleep or _sleep)(DEFAULT_RETRY_AFTER_S)
    try:
        second_body = transport(endpoint, query)
        second = _parse(second_body)
    except (OverpassError, urllib.error.HTTPError, OSError):
        return parsed, body

    if second["elements"]:
        return second, second_body
    return second, second_body


def _retry(
    endpoint: str,
    query: str,
    transport: Transport,
    sleep: Callable[[float], None] | None,
    delay: float,
    status: int | None,
    cause: Exception | None = None,
) -> str:
    """The single second attempt, or the error that ends the attempt.

    The message distinguishes the three ways this ends, because a caller acts
    differently on each: back off and come back later, try another endpoint, or
    check the connection.
    """
    (sleep or _sleep)(delay)
    try:
        return transport(endpoint, query)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise OverpassRateLimited(
                f"Overpass is rate limiting this address (HTTP {exc.code}) and refused "
                f"the retry after {delay:.0f} s."
            ) from exc
        raise OverpassUnavailable(
            f"Overpass did not answer (HTTP {exc.code}: {exc.reason}), including on the "
            f"retry after {delay:.0f} s."
        ) from exc
    except OSError as exc:
        first = f"HTTP {status}" if status is not None else str(cause or "no response")
        raise OverpassUnavailable(
            f"Overpass could not be reached: {exc}. The first attempt failed with {first}."
        ) from exc


def _retry_delay(error: urllib.error.HTTPError) -> float:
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
