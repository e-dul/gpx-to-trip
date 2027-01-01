"""Recorded responses served in place of HTTP, for a test (D-100).

With ``GPX_TO_TRIP_RECORDINGS`` naming a directory, ``from_environment``
returns a ``Replay`` whose ``overpass``, ``status`` and ``prefetch`` stand in for
``overpass.http_transport``, ``overpass.http_status`` and
``prefetch.fetch.http_get``: the same signatures,
the same exceptions, and no connection. They sit where the HTTP call sits,
below the cache, so the retry, an empty answer's confirmation and parsing run
as they do against a server; ``sleep`` skips the waits between them, and
``clock`` is the fetch time of the attempt served last, which a caller takes
for ``retrieved_at`` (R-05).

A recording is one file per key -- Overpass's query text whatever the
endpoint, the status page's URL, the prefetch's URL -- named by ``recording_name``, so a replay opens
the file its request names and lists no directory:

    {"format": 1, "service": "overpass", "key": "<query text>",
     "recorded_at": "<when it was made>", "note": "<where it came from>",
     "attempts": [{"status": 504}, {"error": "timed out"},
                  {"status": 200, "body": "...", "fetched_at": "...",
                   "content_type": "application/json"}]}

Attempts are served in order, one per request, and a request past the last is
a miss, as a key with no recording is. With ``GPX_TO_TRIP_RECORDED_DELAYS`` reading
``on``, an Overpass attempt is served only after its ``took_s``, the seconds
the server took over it; one without is a miss too, since an answer at once
would pass for a fast server. A miss raises ``RecordingMissing``,
which is neither an ``OSError`` nor an ``OverpassError`` nor a ``LookupError``
on purpose: each of those becomes a retry, a failed category or a failed fetch
where it is caught, and a hole in the fixture is none of them. The command
line turns it into ``recording_missing``.

The one module beside ``runs``, ``gpx_io`` and ``overpass_cache`` that reads
files, and the one beside the two network modules importing ``urllib``: only
``urllib.error``, for the errors a server's answer raises.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from email.message import Message
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.network import DELAYS_ENVIRONMENT, ENVIRONMENT

_FORMAT = 1
_SERVICES = ("overpass", "status", "prefetch")


class RecordingMissing(Exception):
    """A request the recordings hold no answer for: a hole in the fixture (D-100)."""

    def __init__(self, service: str, key: str, served: int, directory: Path):
        self.service = service
        self.key = key
        self.served = served
        self.directory = directory
        name = recording_name(service, key)
        if served:
            what = f"{name} holds {served} attempt(s), and this was request {served + 1}"
        else:
            what = f"there is no {name}"
        shown = key if len(key) <= 120 else key[:117] + "..."
        super().__init__(
            f"No recorded {service} answer in {directory}: {what}. The request was not "
            f"sent. Key: {shown!r}"
        )


class RecordingUntimed(RecordingMissing):
    """A recorded answer with no time to hold it back for, asked for with delays on (D-100)."""

    def __init__(self, key: str, directory: Path):
        super().__init__("overpass", key, 0, directory)
        said = (
            f"{recording_name('overpass', key)} in {directory} holds no took_s, and the recorded "
            "delays are on. Record it again from a live run (record_responses.py --timed)."
        )
        self.args = (said,)


def recording_name(service: str, key: str) -> str:
    """The file a recording of ``key`` is kept in: the service and a digest of the key."""
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    return f"{service}-{digest}.json"


def recording(
    service: str, key: str, attempts: list[dict[str, Any]], recorded_at: str, note: str
) -> dict[str, Any]:
    """A recording as it is written, its attempts checked; a ValueError naming what is wrong."""
    if service not in _SERVICES:
        raise ValueError(f"service {service!r} is not one of {', '.join(_SERVICES)}")
    if not attempts:
        raise ValueError("a recording holds at least one attempt")
    for index, attempt in enumerate(attempts):
        status = attempt.get("status")
        if "error" in attempt:
            if status is not None or "body" in attempt:
                raise ValueError(f"attempt {index}: a lost connection has no status or body")
        elif not isinstance(status, int):
            raise ValueError(f"attempt {index}: neither a status nor an error")
        elif status < 400 and not isinstance(attempt.get("body"), str):
            raise ValueError(f"attempt {index}: an answer with status {status} has no body")
    return {
        "format": _FORMAT,
        "service": service,
        "key": key,
        "recorded_at": recorded_at,
        "note": note,
        "attempts": attempts,
    }


@dataclass
class Replay:
    """The recordings in ``directory``, served one attempt per request, for one call."""

    directory: Path
    # Holds an Overpass answer back for its ``took_s``; None serves it at once.
    hold: Callable[[float], None] | None = None
    _served: dict[str, int] = field(default_factory=dict)
    _fetched_at: datetime | None = None

    def _next(self, service: str, key: str) -> dict[str, Any]:
        name = recording_name(service, key)
        served = self._served.get(name, 0)
        path = self.directory / name
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise RecordingMissing(service, key, 0, self.directory) from None
        if document.get("key") != key:
            # A digest collision, or a file edited by hand: not this request's.
            raise RecordingMissing(service, key, 0, self.directory)
        attempts = document["attempts"]
        if served >= len(attempts):
            raise RecordingMissing(service, key, len(attempts), self.directory)
        self._served[name] = served + 1
        attempt = attempts[served]
        stamp = attempt.get("fetched_at") or document["recorded_at"]
        self._fetched_at = datetime.fromisoformat(stamp)
        return attempt

    @staticmethod
    def _raise(url: str, attempt: Mapping[str, Any]) -> None:
        """The exception the real call raises for this attempt, where it is not an answer."""
        if "error" in attempt:
            raise urllib.error.URLError(attempt["error"])
        status = attempt["status"]
        if status >= 400:
            headers = Message()
            if attempt.get("retry_after") is not None:
                headers["Retry-After"] = str(attempt["retry_after"])
            raise urllib.error.HTTPError(url, status, attempt.get("reason", ""), headers, None)

    def overpass(self, endpoint: str, query: str) -> str:
        """``overpass.http_transport``'s answer to ``query``, from its recording."""
        attempt = self._next("overpass", query)
        if self.hold is not None:
            if attempt.get("took_s") is None:
                raise RecordingUntimed(query, self.directory)
            self.hold(attempt["took_s"])
        self._raise(endpoint, attempt)
        return attempt["body"]

    def status(self, url: str) -> str:
        """``overpass.http_status``'s answer for ``url``, from its recording (D-20)."""
        attempt = self._next("status", url)
        self._raise(url, attempt)
        return attempt["body"]

    def prefetch(self, url: str, timeout_s: float) -> tuple[int, str, str]:
        """``prefetch.fetch.http_get``'s answer for ``url``: status, content type, body."""
        attempt = self._next("prefetch", url)
        self._raise(url, attempt)
        return attempt["status"], attempt.get("content_type", "text/html"), attempt["body"]

    def sleep(self, seconds: float) -> None:
        """No wait: a recording answers at once, whatever the server asked."""

    def clock(self) -> datetime:
        """When the attempt served last was fetched: what ``retrieved_at`` reports."""
        if self._fetched_at is None:
            raise RuntimeError("no recorded attempt has been served yet")
        return self._fetched_at


def from_environment(environ: Mapping[str, str] | None = None) -> Replay | None:
    """The replay ``GPX_TO_TRIP_RECORDINGS`` names, or None where it is unset."""
    environ = os.environ if environ is None else environ
    value = environ.get(ENVIRONMENT)
    if not value:
        return None
    delayed = environ.get(DELAYS_ENVIRONMENT, "").strip() == "on"
    return Replay(Path(value), time.sleep if delayed else None)
