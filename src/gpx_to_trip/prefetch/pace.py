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
and its fetch fails. A website is never retried. The wait a refusal asks for
holds every request to Wikimedia, not the refused one alone: one that would
wait past the ceiling is not sent and fails as ``Held``.

Given ``shared``, a Wikimedia request takes its turn among every command beside
the runs (``shared_pace``), a search the planner waits for before one in the
background; where that cannot be used the command keeps its own pace, and
``alone`` says why. Any other server's requests are always the command's own.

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
from typing import Protocol

from gpx_to_trip.constants.network import RETRY_CEILING_S, WIKIMEDIA_IN_FLIGHT, WIKIMEDIA_PER_MINUTE

__all__ = ["Held", "Pace", "SharedTurns", "asked_wait", "lane", "retry_wait", "wikimedia"]

# Wikimedia's own ask where a refusal carries no Retry-After.
_RETRY_DEFAULT_S = 5.0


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


class Held(Exception):
    """A request not sent: its service asked for a longer wait than is waited."""


def asked_wait(retry_after: str | None) -> float:
    """The wait a refusal asks for, in seconds: its ``Retry-After``, else ``_RETRY_DEFAULT_S``.

    A form not read (an HTTP date) is the default too.
    """
    try:
        return max(float(retry_after), 0.0) if retry_after is not None else _RETRY_DEFAULT_S
    except ValueError:
        return _RETRY_DEFAULT_S


def retry_wait(retry_after: str | None) -> float | None:
    """The wait before a refused request's one retry; None where it is not retried.

    What the refusal asks (``asked_wait``), up to ``RETRY_CEILING_S``; more is
    no retry.
    """
    seconds = asked_wait(retry_after)
    return None if seconds > RETRY_CEILING_S else seconds


class SharedTurns(Protocol):
    """Who decides a request's turn among several commands: ``shared_pace``'s files.

    ``Pace`` is the one caller, so what decides can be replaced behind it. Each
    call raises ``OSError`` where the commands cannot be reached together.
    """

    def take(
        self, *, search: bool, planner_waits: bool, interval_s: float
    ) -> Callable[[], None]: ...

    def ahead(self) -> Callable[[], None]: ...

    def hold(self, seconds: float, *, search: bool) -> None: ...


class Pace:
    """When a request may start: the Wikimedia budget and each lane's spacing."""

    def __init__(
        self,
        *,
        sleep: Callable[[float], None],
        interval_s: float,
        concurrent: bool,
        monotonic: Callable[[], float] = time.monotonic,
        shared: SharedTurns | None = None,
        planner_waits: bool = True,
    ):
        self.sleep = sleep
        self.interval_s = interval_s
        self.concurrent = concurrent
        self._monotonic = monotonic
        self._shared = shared
        self._planner_waits = planner_waits
        # Why the command keeps its own pace, where it was to share one.
        self.alone: str | None = None
        self._lock = threading.Lock()
        self._in_flight = threading.BoundedSemaphore(WIKIMEDIA_IN_FLIGHT)
        self._starts: deque[float] = deque()
        self._last_end: dict[str, float] = {}
        # When Wikimedia may be asked again, by the latest refusal's wait.
        self._held_until: float | None = None

    def hold(self, url: str, seconds: float) -> None:
        """Hold every request to ``url``'s service for ``seconds``: Wikimedia's alone."""
        if wikimedia(url):
            self._together(lambda shared: shared.hold(seconds, search=False))
            with self._lock:
                until = self._monotonic() + seconds
                self._held_until = max(until, self._held_until or until)

    def _together[T](self, ask: Callable[[SharedTurns], T]) -> T | None:
        """``ask`` the shared pace; None where there is none, or from its first failure on."""
        shared = self._shared
        if shared is None:
            return None
        try:
            return ask(shared)
        except OSError as exc:
            self._shared, self.alone = None, str(exc) or type(exc).__name__
            return None

    @contextmanager
    def ahead(self) -> Iterator[None]:
        """Around the searches the planner waits for: none in the background goes between them."""
        end = self._together(lambda shared: shared.ahead()) if self._planner_waits else None
        try:
            yield
        finally:
            if end is not None:
                end()

    def _wait_held(self) -> None:
        """Wait out a hold, a later one set meanwhile included; ``Held`` past the ceiling."""
        waited: float | None = None
        while True:
            with self._lock:
                until = self._held_until
            if until is None or until == waited:
                return
            left = until - self._monotonic()
            if left <= 0:
                return
            if left > RETRY_CEILING_S:
                raise Held(f"not sent: the service asked for a wait, {left:.0f} s of it left")
            self.sleep(left)
            waited = until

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
        """Wait before a refused request's retry; the wait counts as the lane's interval.

        A hold this wait covers ends with it. A search's holds every command's
        searches, since the search service is busy for them all.
        """
        if geosearch:
            self._together(lambda shared: shared.hold(seconds, search=True))
        with self._lock:
            held = self._held_until
        covered = held is not None and held - self._monotonic() <= seconds
        self.sleep(seconds)
        name = lane(url, geosearch=geosearch)
        with self._lock:
            if covered and self._held_until == held:
                self._held_until = None
            self._last_end[name] = self._monotonic() - seconds

    @contextmanager
    def request(self, url: str, *, geosearch: bool = False) -> Iterator[None]:
        """Hold a request's turn: its lane's spacing, and Wikimedia's budget where it counts."""
        name = lane(url, geosearch=geosearch)
        counted = wikimedia(url)
        end = (
            self._together(
                lambda shared: shared.take(
                    search=geosearch,
                    planner_waits=self._planner_waits,
                    interval_s=self.interval_s,
                )
            )
            if counted
            else None
        )
        if end is not None:
            try:
                yield
            finally:
                end()
            return
        self._spaced(name)
        if counted:
            self._budgeted()
            if self.concurrent:
                self._in_flight.acquire()
        try:
            if counted:
                self._wait_held()
            yield
        finally:
            if counted and self.concurrent:
                self._in_flight.release()
            with self._lock:
                self._last_end[name] = self._monotonic()
