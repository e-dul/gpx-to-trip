"""The prefetch's pace (D-80): one Wikimedia budget, a lane per other server, the retry.

Wikimedia's rate limits apply across its sites and are enforced per client,
per minute; its guidance asks for at most three requests in flight and for a
refusal's ``Retry-After`` to be honoured, five seconds where there is none
(mediawiki.org, *Wikimedia APIs/Rate limits*). So every request to a
Wikipedia or to Wikidata draws on one budget (``WIKIMEDIA_IN_FLIGHT``,
``WIKIMEDIA_PER_MINUTE``); a summary or an entity goes without a fixed pause,
a geosearch one at a time and ``interval_s`` apart, since the search service
refuses when busy. Any other server is asked one request at a time,
``interval_s`` apart, beside Wikimedia's (D-80).

A refused Wikimedia request waits what the server asks up to
``RETRY_CEILING_S`` and is tried once more; one asking more is not retried
and its fetch fails. A website is never retried.

Sequential where the caller passes the HTTP call (a test, a replay), so the
requests are made in the order planned and a recording's fetch time is the
request's own; concurrent, in threads, against the network.
"""

from __future__ import annotations

import threading
import time
import urllib.parse
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass

__all__ = [
    "REFUSED_STATUSES",
    "RETRY_CEILING_S",
    "RETRY_DEFAULT_S",
    "WIKIMEDIA_IN_FLIGHT",
    "WIKIMEDIA_PER_MINUTE",
    "Pace",
    "Refused",
    "lane",
    "retry_wait",
    "wikimedia",
]

WIKIMEDIA_IN_FLIGHT = 3
WIKIMEDIA_PER_MINUTE = 200
# The longest Retry-After waited before the one retry (owner, 2026-12-05:
# "server asking for 10s is still ok, but 30 is not worth it").
RETRY_CEILING_S = 15.0
# Wikimedia's own ask where a refusal carries no Retry-After.
RETRY_DEFAULT_S = 5.0
# A server's refusal, as distinct from a page that is not there.
REFUSED_STATUSES = frozenset({429, 503})


def wikimedia(url: str) -> bool:
    """A request Wikimedia counts: any Wikipedia, or Wikidata."""
    netloc = urllib.parse.urlparse(url).netloc
    return netloc.endswith(".wikipedia.org") or netloc == "www.wikidata.org"


def lane(url: str, *, geosearch: bool = False) -> str:
    """The queue a request waits in: the geosearch's, Wikimedia's, or its server's."""
    if geosearch:
        return "geosearch"
    if wikimedia(url):
        return "wikimedia"
    return urllib.parse.urlparse(url).netloc


def retry_wait(retry_after: str | None) -> float | None:
    """The wait before a refused request's one retry; None where it is not retried.

    The server's ``Retry-After`` in seconds, up to ``RETRY_CEILING_S``; more
    is no retry. None given, or a form not read (an HTTP date), is
    ``RETRY_DEFAULT_S``.
    """
    if retry_after is None:
        return RETRY_DEFAULT_S
    try:
        seconds = float(retry_after)
    except ValueError:
        return RETRY_DEFAULT_S
    if seconds > RETRY_CEILING_S:
        return None
    return max(seconds, 0.0)


@dataclass(frozen=True)
class Refused:
    """One refused request: what the server said, and what was done about it."""

    status: int | None
    error_code: str | None
    retry_after: str | None
    waited_s: float | None
    over_ceiling: bool


class Pace:
    """When a request may start: the Wikimedia budget and each lane's spacing."""

    def __init__(
        self,
        *,
        sleep: Callable[[float], None],
        interval_s: float,
        concurrent: bool,
        monotonic: Callable[[], float] = time.monotonic,
    ):
        self.sleep = sleep
        self.interval_s = interval_s
        self.concurrent = concurrent
        self._monotonic = monotonic
        self._lock = threading.Lock()
        self._in_flight = threading.BoundedSemaphore(WIKIMEDIA_IN_FLIGHT)
        self._starts: deque[float] = deque()
        self._last_end: dict[str, float] = {}

    def _spaced(self, name: str) -> None:
        """Wait out the lane's interval since its last request ended."""
        if name == "wikimedia" or self.interval_s <= 0:
            return
        with self._lock:
            last = self._last_end.get(name)
        if last is not None:
            gap = self.interval_s - (self._monotonic() - last)
            if gap > 0:
                self.sleep(gap)

    def _budgeted(self) -> None:
        """Wait while a minute already holds ``WIKIMEDIA_PER_MINUTE`` starts."""
        with self._lock:
            now = self._monotonic()
            while self._starts and now - self._starts[0] >= 60.0:
                self._starts.popleft()
            wait = (
                60.0 - (now - self._starts[0]) if len(self._starts) >= WIKIMEDIA_PER_MINUTE else 0
            )
            self._starts.append(now + max(wait, 0.0))
        if wait > 0:
            self.sleep(wait)

    def backoff(self, url: str, seconds: float, *, geosearch: bool = False) -> None:
        """Wait before a refused request's retry; the wait counts as the lane's interval."""
        self.sleep(seconds)
        name = lane(url, geosearch=geosearch)
        with self._lock:
            self._last_end[name] = self._monotonic() - seconds

    @contextmanager
    def request(self, url: str, *, geosearch: bool = False) -> Iterator[None]:
        """Hold a request's turn: its lane's spacing, and Wikimedia's budget where it counts."""
        name = lane(url, geosearch=geosearch)
        counted = wikimedia(url)
        self._spaced(name)
        if counted:
            self._budgeted()
            if self.concurrent:
                self._in_flight.acquire()
        try:
            yield
        finally:
            if counted and self.concurrent:
                self._in_flight.release()
            with self._lock:
                self._last_end[name] = self._monotonic()
