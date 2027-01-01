"""The network records: what the two network modules ask and get back (D-80).

For OpenStreetMap: ``Chunk`` and ``GroupQuery`` are what one request asks,
``FetchResult`` and ``CachedResponse`` the answer, each dated by when it was
fetched (D-12); ``ResponseCache`` is what either module needs of a cache. For
the prefetch: ``Fetched`` and ``Carried`` are a page fetched now or served from
an earlier call, ``Refused`` one refused request, ``Earlier`` what the run
already holds, ``Prefetched`` what one call did.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from gpx_to_trip.constants.places import TagGroup
from gpx_to_trip.models.prefetch import Geosearch
from gpx_to_trip.utils.geo import BoundingBox


@dataclass(frozen=True)
class Refused:
    """One refused request: what the server said, and what was done about it."""

    status: int | None
    error_code: str | None
    retry_after: str | None
    waited_s: float | None
    over_ceiling: bool


@dataclass(frozen=True)
class CachedResponse:
    """A response a cache already held, with the time it was actually fetched."""

    body: str
    fetched_at: datetime


class ResponseCache(Protocol):
    """What a network module needs of a cache, and nothing more.

    Declared here so the network modules stay free of the filesystem: the
    implementation is ``response_cache``'s. A cache applies its own expiry, so
    ``get`` returning an entry means that entry is usable and no caller weighs
    its age.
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
    """The rectangles queried in a single request, and the route span they cover."""

    index: int
    from_km: float
    to_km: float
    boxes: list[BoundingBox]


@dataclass(frozen=True)
class GroupQuery:
    """One request of a category's pass: a tag group over one chunk."""

    group: TagGroup
    chunk: Chunk
    query: str
    # The categories a broad request answers together, this one among them;
    # empty for one asked for its own category alone.
    shared_by: tuple[str, ...] = ()


@dataclass(frozen=True)
class Fetched:
    """One fetch and what it returned. ``body`` is None where nothing came back.

    ``candidate_refs`` are every candidate the fetch served: two shops of one
    chain share a website, which is fetched once (``prefetch``).
    """

    candidate_refs: list[str]
    kind: str
    url: str
    ok: bool
    body: str | None
    content_type: str | None
    title: str | None
    first_line: str | None
    extract: str | None
    error: str | None
    elapsed_s: float
    retrieved_at: datetime
    # A website's readable text and links (``page_text``); None for a
    # Wikipedia summary, whose extract already is its text.
    text: str | None = None
    # ``tag``: the place's own reference. ``geosearch``: an article a
    # geosearch at its coordinate found and the name rule accepted (D-80).
    found_by: str = "tag"
    # The reference as planned, where the fetch read another URL: a
    # ``wikidata:`` entity resolved to its article. What a later call of the
    # run carries it by (rule 2).
    requested: str | None = None
    # Seconds from the call's start, so the record shows what ran beside what.
    started_s: float | None = None
    ended_s: float | None = None
    refusals: tuple[Refused, ...] = ()


@dataclass(frozen=True)
class Carried:
    """A page an earlier call of the run fetched, served again with no request (rule 2).

    ``key`` is how it was found and the reference as planned; the caller
    holds the earlier entry it names.
    """

    key: tuple[str, str]
    candidate_refs: list[str]


@dataclass(frozen=True)
class Earlier:
    """What the run's earlier calls already hold: their pages and their geosearches.

    A page by ``(found_by, reference as planned)``, answered pages only: a
    failed fetch is tried again (rule 2). A geosearch by its URL, which is its
    coordinate: its articles are judged again by the name rule, no request.
    """

    fetches: Collection[tuple[str, str]] = ()
    searches: Mapping[str, Geosearch] = field(default_factory=dict)


@dataclass
class Prefetched:
    """What one call fetched: the fetches, and the linkless sights' geosearches.

    The closest existing type is ``models.Prefetch``, the record the run
    writes; it holds saved paths and source ids, which only the run assigns.

    ``planned`` is every page in the order planned, fetched now or carried
    from an earlier call; a source is numbered by it, whatever order the
    fetches finished in. ``bodies`` holds each geosearch's last response, by
    its candidate, for the run to save beside its record (D-80).
    ``searches_made`` counts the geosearch requests sent, a carried one none.
    ``homepages`` are the chain homepages left to the store, with why.
    ``pace_alone`` is why the call could not share its pace with the other
    commands (D-80b), None where it did or had none to share.
    """

    planned: list[Fetched | Carried] = field(default_factory=list)
    geosearches: list[Geosearch] = field(default_factory=list)
    bodies: dict[str, str] = field(default_factory=dict)
    searches_made: int = 0
    homepages: list[tuple[str, str, str]] = field(default_factory=list)
    pace_alone: str | None = None

    @property
    def fetched(self) -> list[Fetched]:
        """The pages fetched in this call, in the order planned."""
        return [item for item in self.planned if isinstance(item, Fetched)]

    @property
    def carried(self) -> list[Carried]:
        return [item for item in self.planned if isinstance(item, Carried)]


@dataclass(frozen=True)
class SearchedEarly:
    """What an early search asked, counted: places at one coordinate share a search."""

    searches: int
    cached: int
    answered: int
    # Requests sent, a retry included; refused or lost ones leave a search failed.
    sent: int
    pace_alone: str | None

    @property
    def failed(self) -> int:
        return self.searches - self.cached - self.answered
