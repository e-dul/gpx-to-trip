"""How a development script asks an open service: the package's connection and pace, and a stop.

A planning run asks for a few dozen pages and a failed one is its own; a script may
ask for hundreds, so a refusal says more here. ``Asker`` sends through the
package's two network modules, at one ``prefetch.pace`` for all its requests
(D-80b), and counts what reads as a refusal: a 429, a 5xx, a lost connection, the
search service's busy error, Overpass's error page. The second one raises
``Stopped``, and so does a wait longer than the package waits. A website is a
server of its own and never counts.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from gpx_to_trip import overpass
from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT, FETCH_TIMEOUT_S, MIN_INTERVAL_S
from gpx_to_trip.overpass import Hold
from gpx_to_trip.prefetch import fetch, geosearch
from gpx_to_trip.prefetch.pace import Pace, retry_wait, wikimedia
from gpx_to_trip.utils.network import contact

__all__ = ["Asker", "Stopped", "Unanswered", "contact_note"]

# The refusal that ends a script's requests.
STOP_AT = 2


class Unanswered(Exception):
    """A request the service refused or dropped: no answer, so nothing to keep."""


class Stopped(Unanswered):
    """No more is asked in this call."""


def contact_note() -> str:
    """What to say beside a count of requests where no contact is set; empty where one is."""
    if contact():
        return ""
    return f". {CONTACT_ENVIRONMENT} is not set: Wikimedia allows such a client 10 a minute"


def _search_busy(body: str) -> bool:
    """Wikipedia's API answering 200 with an error that asks to come back later."""
    try:
        error = json.loads(body).get("error") or {}
        return "too-busy" in error["code"] or error["code"] == "ratelimited"
    except (ValueError, KeyError, AttributeError, TypeError):
        return False


class Asker:
    """One script call's requests, all at one pace, ended by the second refusal."""

    def __init__(
        self,
        get: Callable[[str, float], tuple[int, str, str]] | None = None,
        post: Callable[[str, str], str] | None = None,
        status: Callable[[str], str] | None = None,
        *,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
    ):
        self._get = get or fetch.http_get
        self._post = post or overpass.http_transport
        self._status = status or overpass.http_status
        self._sleep = sleep
        self.pace = Pace(
            sleep=sleep, interval_s=MIN_INTERVAL_S, concurrent=False, monotonic=monotonic
        )
        self._hold = Hold(monotonic)
        self.refusals = 0
        # Why the last request got no answer; None where it got one.
        self.unanswered: str | None = None
        self._last: tuple[int, str, str] | OSError | None = None

    def _refused(self, why: str, retry_after: str | None = None) -> None:
        self.refusals += 1
        self.unanswered = why
        if self.refusals >= STOP_AT:
            raise Stopped(f"refused {self.refusals} times, the last {why}")
        if retry_wait(retry_after) is None:
            raise Stopped(f"{why}, asking for a wait of {retry_after} s")

    def _failed(self, error: OSError) -> None:
        """Count a failed request where it says the service is refusing us."""
        if not isinstance(error, urllib.error.HTTPError):
            self._refused(f"no connection ({error})")
        elif error.code == 429 or error.code >= 500:
            self._refused(f"HTTP {error.code}", (error.headers or {}).get("Retry-After"))

    def transport(self, url: str, timeout_s: float) -> tuple[int, str, str]:
        """``prefetch.fetch``'s HTTP call, its refusals counted; its caller holds the pace."""
        self.unanswered = None
        try:
            self._last = answer = self._get(url, timeout_s)
        except OSError as error:
            self._last = error
            if wikimedia(url):
                self._failed(error)
            raise
        if wikimedia(url) and _search_busy(answer[2]):
            self._refused("the search service is busy")
        return answer

    def page(self, url: str) -> tuple[int, str, str]:
        """``url``'s status, content type and body, asked as the prefetch asks it.

        A failure that is an answer, a 404 or a website's own, is raised as the
        HTTP call raised it; a refusal is ``Unanswered``.
        """
        search = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("list")
        try:
            if wikimedia(url) and search == ["geosearch"]:
                geosearch.search(
                    url, self.transport, self.pace, FETCH_TIMEOUT_S, lambda: datetime.now(UTC)
                )
            else:
                fetch.paced_get(url, self.transport, FETCH_TIMEOUT_S, self.pace, [])
        except OSError:
            pass  # Kept in ``_last``, and raised below where it is an answer.
        if self.unanswered is not None:
            raise Unanswered(self.unanswered)
        if isinstance(self._last, OSError):
            raise self._last
        assert self._last is not None
        return self._last

    def overpass(self, endpoint: str, query: str) -> dict[str, Any]:
        """Overpass's answer to ``query``, asked as discovery asks it (D-11)."""

        def post(endpoint: str, query: str) -> str:
            try:
                body = self._post(endpoint, query)
            except OSError as error:
                self._failed(error)
                raise
            if not body.lstrip().startswith("{"):
                self._refused("an error page")
            return body

        parsed, _ = overpass.fetch(
            endpoint,
            query,
            transport=post,
            sleep=self._sleep,
            status=self._status,
            hold=self._hold,
        )
        return parsed
