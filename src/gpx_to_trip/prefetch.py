"""The prefetch (D-80): a ranked candidate's own tagged references, fetched by code.

The second module that touches the network, beside ``overpass``, and for the
same reason: what it fetches is a reference OpenStreetMap holds -- a
``wikipedia`` or ``wikidata`` tag, a ``website`` -- or, for a linkless sight,
a Wikipedia geosearch that sends only its coordinate, so D-19 is not in play, and
a fetch made by code is recorded by the run where an agent's would only be
asserted (D-80). It asserts nothing about what a page says: the summary is
handed to the worker as a source the run holds, and the claim stays the
worker's (D-11, L-08).

Split by what it does: ``prefetch_geosearch`` (the search and the name rule),
``prefetch_page`` (reading a response), ``prefetch_records`` (what a fetch
becomes in the run). This module holds the fetch itself and the choice of what
to fetch.

Bounded the way discovery's queries are: one user agent, a timeout per fetch,
a pause between fetches, a limit on candidates per call. Not counted against
A-17's cap, which bounds the agents' retrievals; reported beside it instead.

The HTTP call is a parameter, so the suite runs offline.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

from . import __version__
from .models.prefetch import Geosearch, GeosearchAttempt
from .models.ranking import CandidateRanking, RankedPlace
from .prefetch_geosearch import (
    Transport,
    geosearch_reach,
    geosearch_url,
    linkless,
    search,
    verdicts,
)
from .prefetch_page import MAX_BODY_BYTES, page_text, read_response
from .result import Refusal

__all__ = [
    "DEFAULT_LIMIT",
    "FETCH_TIMEOUT_S",
    "MIN_INTERVAL_S",
    "Fetched",
    "Prefetched",
    "chosen",
    "host",
    "http_get",
    "in_rank_order",
    "prefetch",
    "prefetch_all",
    "ranking_lang",
    "references",
    "summary_url",
]

# The same identification discovery's queries send, without importing the
# Overpass client: two network modules, neither reaching through the other.
USER_AGENT = f"gpx-to-trip/{__version__} (experimental cycling trip planner)"
# Per fetch. A summary answers in well under a second; a slow operator site is
# given up on rather than waited for, and the failure is recorded.
FETCH_TIMEOUT_S = 10.0
# Between two fetches of one call: a stranger's server, asked politely.
MIN_INTERVAL_S = 1.0
# Candidates per call, in rank order: a quota's worth and a little more.
DEFAULT_LIMIT = 20


def http_get(url: str, timeout_s: float = FETCH_TIMEOUT_S) -> tuple[int, str, str]:
    """GET ``url``: the HTTP status, the content type and the body as text."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        body = response.read(MAX_BODY_BYTES)
        charset = response.headers.get_content_charset() or "utf-8"
        return (
            response.status,
            response.headers.get_content_type(),
            body.decode(charset, errors="replace"),
        )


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


def host(url: str) -> str:
    """The site a URL is on, which is what a website source's publisher reads as."""
    return urllib.parse.urlparse(url).netloc


def summary_url(lang: str, title: str) -> str:
    quoted = urllib.parse.quote(title.replace(" ", "_"), safe="")
    return f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quoted}"


def references(place: RankedPlace, lang: str, *, geosearch: bool = False) -> list[tuple[str, str]]:
    """The fetches the prefetch makes for ``place``: ``(kind, url)``, Wikipedia first.

    A ``wikipedia`` tag is ``lang:Title``. A ``wikidata`` tag alone is resolved
    through its entity's sitelink in ``lang`` (``wikidata:`` marks that two-step
    fetch). With ``geosearch``, a named place with neither is looked up by its
    coordinate (``geosearch``, two steps: the search, then the summary of the
    article ``name_match`` accepts). A ``website`` is fetched as it is, when it
    is a web address.
    """
    found: list[tuple[str, str]] = []
    tag = place.tags.get("wikipedia")
    if tag and ":" in tag:
        code, _, title = tag.partition(":")
        found.append(("wikipedia", summary_url(code.strip(), title.strip())))
    elif place.tags.get("wikidata", "").startswith("Q"):
        qid = place.tags["wikidata"].split(";")[0].strip()
        found.append(
            (
                "wikipedia",
                f"wikidata:{lang}:https://www.wikidata.org/wiki/Special:EntityData/{qid}.json",
            )
        )
    elif geosearch and place.name and linkless(place):
        found.append(("geosearch", geosearch_url(lang, place.lat, place.lon)))
    website = place.tags.get("website", "").split(";")[0].strip()
    if website.startswith(("http://", "https://")):
        found.append(("website", website))
    return found


def _one(
    ref: str,
    kind: str,
    url: str,
    transport: Transport,
    timeout_s: float,
    clock: Callable[[], datetime],
) -> Fetched:
    started = time.perf_counter()
    retrieved = datetime.now(UTC)
    try:
        if url.startswith("wikidata:"):
            _, lang, entity_url = url.split(":", 2)
            status, _, body = transport(entity_url, timeout_s)
            entity = next(iter(json.loads(body)["entities"].values()))
            link = entity.get("sitelinks", {}).get(f"{lang}wiki")
            if not link:
                raise LookupError(f"the Wikidata entity has no {lang} Wikipedia article")
            url = summary_url(lang, link["title"])
        status, content_type, body = transport(url, timeout_s)
        retrieved = clock()
        if status >= 400:
            raise LookupError(f"HTTP {status}")
        title, first, extract = read_response(kind, body)
        text = page_text(body, url) if kind == "website" else None
    except (urllib.error.URLError, OSError, ValueError, LookupError, KeyError) as exc:
        # A failure's time is the clock's too, so a replayed one is the recording's.
        retrieved = clock()
        return Fetched(
            [ref],
            kind,
            url,
            False,
            None,
            None,
            None,
            None,
            None,
            f"{type(exc).__name__}: {exc}",
            round(time.perf_counter() - started, 3),
            retrieved,
        )
    return Fetched(
        [ref],
        kind,
        url,
        True,
        body,
        content_type,
        title,
        first,
        extract,
        None,
        round(time.perf_counter() - started, 3),
        retrieved,
        text,
    )


@dataclass
class Prefetched:
    """What one call fetched: the fetches, and the linkless sights' geosearches.

    The closest existing type is ``models.Prefetch``, the record the run
    writes; it holds saved paths and source ids, which only the run assigns.

    ``bodies`` holds each geosearch's last response, by its candidate, for the
    run to save beside its record (D-80).
    """

    fetched: list[Fetched] = field(default_factory=list)
    geosearches: list[Geosearch] = field(default_factory=list)
    bodies: dict[str, str] = field(default_factory=dict)


def prefetch(
    places: Sequence[RankedPlace],
    *,
    lang: str,
    transport: Transport | None = None,
    sleep: Callable[[float], None] | None = None,
    timeout_s: float = FETCH_TIMEOUT_S,
    clock: Callable[[], datetime] | None = None,
    geosearch: Collection[str] = (),
) -> list[Fetched]:
    """The fetches of ``prefetch_all``, its geosearches' records left out."""
    return prefetch_all(
        places,
        lang=lang,
        transport=transport,
        sleep=sleep,
        timeout_s=timeout_s,
        clock=clock,
        geosearch=geosearch,
    ).fetched


def prefetch_all(
    places: Sequence[RankedPlace],
    *,
    lang: str,
    transport: Transport | None = None,
    sleep: Callable[[float], None] | None = None,
    timeout_s: float = FETCH_TIMEOUT_S,
    clock: Callable[[], datetime] | None = None,
    geosearch: Collection[str] = (),
) -> Prefetched:
    """Fetch every reference of ``places``, in their order, one pause between each.

    A URL is fetched once per call: a second candidate naming it is added to
    the first fetch's ``candidate_refs``. The places whose refs ``geosearch``
    names are looked up by coordinate where they have no article tag, and
    the summary of the article ``name_match`` accepts is fetched as theirs
    (D-80). ``clock`` says when an answer arrived, now by default; a replayed
    one takes its recording's fetch time (D-100).
    """
    get = transport or http_get
    pause = sleep or time.sleep
    now = clock or _now
    done = Prefetched()
    by_url: dict[tuple[str, str], Fetched] = {}
    searched: dict[str, tuple[list[GeosearchAttempt], list[dict] | None, str | None]] = {}
    calls = 0
    for place in places:
        for kind, url in references(place, lang, geosearch=place.ref in geosearch):
            found_by = "tag"
            if kind == "geosearch":
                # Two places at one coordinate share one search; each gets its
                # own verdict, since the rule reads its name.
                if url not in searched:
                    if calls:
                        pause(MIN_INTERVAL_S)
                    calls += 1
                    searched[url] = search(url, get, pause, timeout_s, now)
                attempts, hits, body = searched[url]
                record = verdicts(place, url, lang, attempts, hits)
                done.geosearches.append(record)
                if body is not None:
                    done.bodies[place.ref] = body
                if record.title is None:
                    continue
                kind, url, found_by = "wikipedia", summary_url(lang, record.title), "geosearch"
            # A page found by geosearch is never joined to the same page a tag
            # named: the source says how each candidate reached it.
            key = (found_by, url)
            if key in by_url:
                if place.ref not in by_url[key].candidate_refs:
                    by_url[key].candidate_refs.append(place.ref)
                continue
            if calls:
                pause(MIN_INTERVAL_S)
            calls += 1
            one = _one(place.ref, kind, url, get, timeout_s, now)
            if found_by != "tag":
                one = replace(one, found_by=found_by)
            by_url[key] = one
            done.fetched.append(one)
    return done


def _now() -> datetime:
    return datetime.now(UTC)


# --- What a call fetches ---------------------------------------------------------


def in_rank_order(ranking: CandidateRanking) -> list[RankedPlace]:
    """Every topic's ranked entries interleaved by rank, each place once."""
    seen: set[str] = set()
    ordered = []
    for _, _, place in sorted(
        (p.rank or 0, index, p)
        for index, topic in enumerate(ranking.topics)
        for p in topic.ranked()
    ):
        if place.ref not in seen:
            seen.add(place.ref)
            ordered.append(place)
    return ordered


def ranking_lang(ranking: CandidateRanking) -> str:
    """The language most of the ranking's ``wikipedia`` tags use, else ``en``."""
    tags = Counter(
        p.tags["wikipedia"].partition(":")[0]
        for topic in ranking.topics
        for p in topic.places
        if ":" in p.tags.get("wikipedia", "")
    )
    return tags.most_common(1)[0][0] if tags else "en"


def chosen(
    ranking: CandidateRanking, lang: str, limit: int
) -> tuple[list[RankedPlace], set[str], list[str]]:
    """What a call fetches for: the places, the refs geosearched, every other ref.

    The limit picks the first ``limit`` ranked places with a reference to
    fetch. Apart from it, the named sights with no article tag among the
    sights topic's first ranks, as many as its quota, are geosearched (D-80):
    the top a planner picks the sights' research from. Never a service: for a
    shop or a tap the articles near it are villages and parishes.
    """
    if limit < 1:
        raise Refusal("prefetch_limit_invalid", "--limit is at least 1.")
    ordered = in_rank_order(ranking)
    tagged = [p for p in ordered if references(p, lang)][:limit]
    geosearch = {
        p.ref
        for topic in ranking.topics
        if topic.funnel == "places_to_see"
        for p in topic.ranked()[: geosearch_reach(topic.quota)]
        if p.name and linkless(p)
    }
    picked = [p for p in ordered if p in tagged or p.ref in geosearch]
    return picked, geosearch, [p.ref for p in ordered if p not in picked]
