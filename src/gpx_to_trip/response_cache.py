"""A local cache for the open services' responses: Overpass's, and Wikipedia's geosearches (D-80c).

An entry ages by what it holds: an Overpass answer thirty days, seven where it
is empty (``ttl_for``); a geosearch's seven days whatever it found, the one age
its caller gives (``FileCache``'s ``ttl``).

Why this exists, measured rather than supposed: one category over a 65 km route
takes about 54 seconds, reproduced across two runs, and a planning run queries
several categories. Without a cache, developing against a route puts dozens of
corridor queries through a free public service for answers it has already
given. Reducing that load is the point as much as the speed is -- Overpass's
usage policy asks for it.

Two rules shape everything here.

**A hit is not a fresh retrieval.** Every entry stores when it was fetched, and
that time travels back to the caller so a report can never show cached evidence
as newly checked (R-05, D-12). An entry is used or it is not; its age is never
rewritten.

**A failure is never cached.** Storing a timeout would turn a transient outage
into a persistent "nothing is known here" for a month, which is the opposite of
what ``places_query_failed`` means.

The store decides on its own whether an entry is still usable, so an expired
entry is simply a miss. The caller never compares a timestamp against a policy,
and the policy lives in one place.

``FileCache`` and ``MemoryCache`` implement the ``ResponseCache`` seam
``types.network`` declares, which is how the network module stays free of the
filesystem (D-20). What matters when editing it or ``overpass``: that cache is
consulted *outside* ``fetch``, never inside it or around its transport, because
``fetch`` re-asks an empty answer with the byte-identical query before
believing it (D-20), and a cache any closer in would answer that confirmation
from the entry the first attempt just wrote --
``test_an_empty_answer_is_still_confirmed_when_the_cache_is_warm`` catches it.
``CACHE_FORMAT_VERSION`` covers the entry format; a changed query needs no
bump, because it changes the body the key is taken from. The key rests on the
query text being byte-identical for the same track and spacing, which
``test_query_text_is_stable_across_processes`` locks down: if it fails, the
cache silently stops hitting.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.network import CACHE_FORMAT_VERSION, TTL_EMPTY, TTL_WITH_ELEMENTS
from gpx_to_trip.types.network import CachedResponse

# Entries are spread over one level of subdirectories named by the digest's
# first two characters, so a long-lived cache never holds thousands of files in
# one directory.
_FANOUT = 2


def cache_key(endpoint: str, query: str) -> str:
    """The digest an entry is stored under.

    Keyed on the query body rather than on the request: the body already
    encodes the category's tags, its radius and the thinned corridor for that
    chunk, so geometry and tags are in the key by construction. A request
    digest would be neither unique per entry -- one request makes many queries
    -- nor stable across the fields that do not affect a query, so replanning
    the same track would miss everything, and replanning is the session where
    hits matter.
    """
    material = f"{CACHE_FORMAT_VERSION}\n{endpoint}\n{query}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def ttl_for(empty: bool) -> timedelta:
    """How long an answer stays usable, by whether it found anything."""
    return TTL_EMPTY if empty else TTL_WITH_ELEMENTS


class MemoryCache:
    """A cache that lives for the length of the process.

    What the test suite uses, so cache behaviour is tested without a temporary
    directory in every test.
    """

    def __init__(self) -> None:
        self.entries: dict[str, dict[str, Any]] = {}

    def get(self, endpoint: str, query: str, now: datetime | None = None) -> CachedResponse | None:
        entry = self.entries.get(cache_key(endpoint, query))
        if entry is None:
            return None
        fetched_at = datetime.fromisoformat(entry["meta"]["fetched_at"])
        if _expired(fetched_at, entry["meta"]["empty"], now):
            return None
        return CachedResponse(body=entry["response"], fetched_at=fetched_at)

    def put(
        self,
        endpoint: str,
        query: str,
        body: str,
        *,
        empty: bool,
        meta: Mapping[str, Any] | None = None,
        now: datetime | None = None,
    ) -> str:
        key = cache_key(endpoint, query)
        self.entries[key] = {
            "meta": _meta(key, endpoint, empty, meta, now),
            "response": body,
        }
        return key


class FileCache:
    """Entries as files under ``root``, one JSON document each.

    The response is stored raw and unparsed: a parsing bug and bad upstream
    data are indistinguishable once the body is gone, which is the same reason
    a run keeps its own copy of every response.

    A run's raw responses stay run artifacts regardless of this cache. The
    cache avoids re-asking; it is not where a run's evidence lives, so pruning
    or expiring it never makes a closed run unreadable.
    """

    def __init__(self, root: str | Path, ttl: timedelta | None = None) -> None:
        """``ttl`` is one age for every entry; None ages an entry by ``ttl_for``."""
        self.root = Path(root)
        self.ttl = ttl

    def path_for(self, key: str) -> Path:
        return self.root / key[:_FANOUT] / f"{key}.json"

    def get(self, endpoint: str, query: str, now: datetime | None = None) -> CachedResponse | None:
        path = self.path_for(cache_key(endpoint, query))
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            fetched_at = datetime.fromisoformat(entry["meta"]["fetched_at"])
            empty = entry["meta"]["empty"]
            body = entry["response"]
        except (OSError, ValueError, KeyError, TypeError):
            # An unreadable, truncated or foreign entry is a miss, never an
            # error: a damaged cache must not be able to fail a planning run.
            return None
        if _expired(fetched_at, empty, now, self.ttl):
            return None
        return CachedResponse(body=body, fetched_at=fetched_at)

    def put(
        self,
        endpoint: str,
        query: str,
        body: str,
        *,
        empty: bool,
        meta: Mapping[str, Any] | None = None,
        now: datetime | None = None,
    ) -> str:
        key = cache_key(endpoint, query)
        path = self.path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        document = json.dumps(
            {"meta": _meta(key, endpoint, empty, meta, now), "response": body},
            ensure_ascii=False,
        )
        _write_atomically(path, document)
        return key


def _meta(
    key: str,
    endpoint: str,
    empty: bool,
    meta: Mapping[str, Any] | None,
    now: datetime | None,
) -> dict[str, Any]:
    """The entry's own fields, with the caller's metadata alongside.

    The caller's fields -- the category and the chunk span -- are descriptive
    only. They are deliberately not part of the key, so two different requests
    over the same track share the entries their identical queries earn, and
    they are what a later pruning or inspection pass would read.
    """
    return {
        "cache_format_version": CACHE_FORMAT_VERSION,
        "digest": key,
        "endpoint": endpoint,
        "fetched_at": (now or datetime.now(UTC)).isoformat(),
        "empty": empty,
        **(dict(meta) if meta else {}),
    }


def _expired(
    fetched_at: datetime, empty: bool, now: datetime | None, ttl: timedelta | None = None
) -> bool:
    return (now or datetime.now(UTC)) - fetched_at >= (ttl or ttl_for(bool(empty)))


def _write_atomically(path: Path, text: str) -> None:
    """Write through a temporary file and rename it into place.

    So a reader -- a future parallel worker, or a second session over the same
    track -- can never read half an entry and treat it as the answer.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
