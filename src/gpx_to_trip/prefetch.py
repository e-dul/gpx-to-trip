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
a pause between fetches; what a call fetches for is what research reads of
each topic (``picks``). Not counted against
A-17's cap, which bounds the agents' retrievals; reported beside it instead.

The HTTP call is a parameter, so the suite runs offline.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

from gpx_to_trip import USER_AGENT
from gpx_to_trip.models.prefetch import Geosearch, GeosearchAttempt
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace, TopicRanking
from gpx_to_trip.prefetch_geosearch import (
    Transport,
    geosearch_reach,
    geosearch_url,
    linkless,
    search,
    verdicts,
)
from gpx_to_trip.prefetch_pace import (
    REFUSED_STATUSES,
    WIKIMEDIA_IN_FLIGHT,
    Pace,
    Refused,
    lane,
    retry_wait,
    wikimedia,
)
from gpx_to_trip.prefetch_page import MAX_BODY_BYTES, page_text, read_response

__all__ = [
    "FETCH_TIMEOUT_S",
    "MIN_INTERVAL_S",
    "RESEARCHED_TRIGGERS",
    "Fetched",
    "Prefetched",
    "beside",
    "chosen",
    "host",
    "http_get",
    "picks",
    "prefetch",
    "prefetch_all",
    "ranking_lang",
    "references",
    "summary_url",
]

# Per fetch. A summary answers in well under a second; a slow operator site is
# given up on rather than waited for, and the failure is recorded.
FETCH_TIMEOUT_S = 10.0
# Between two fetches of one call: a stranger's server, asked politely.
MIN_INTERVAL_S = 1.0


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
    # The reference as planned, where the fetch read another URL: a
    # ``wikidata:`` entity resolved to its article. What a later call of the
    # run carries it by (rule 2).
    requested: str | None = None
    # Seconds from the call's start, so the record shows what ran beside what.
    started_s: float | None = None
    ended_s: float | None = None
    refusals: tuple[Refused, ...] = ()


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


class _Refusal(Exception):
    """A refused request not retried, or refused again: the fetch fails with it."""

    def __init__(self, message: str):
        super().__init__(message)


def _get(
    url: str, transport: Transport, timeout_s: float, pace: Pace, refusals: list[Refused]
) -> tuple[int, str, str]:
    """One request in its turn; a Wikimedia refusal waited out and tried once more (D-80).

    A refusal is a 429 or a 503, raised or returned. Its ``Retry-After`` up to
    the ceiling is waited, five seconds without one; a server asking more is
    not retried. A website is never retried.
    """
    retried = wikimedia(url)
    for attempt in range(2):
        retry_after: str | None = None
        with pace.request(url):
            try:
                status, content_type, body = transport(url, timeout_s)
            except urllib.error.HTTPError as exc:
                if exc.code not in REFUSED_STATUSES:
                    raise
                status, content_type, body = exc.code, "", ""
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
        if status not in REFUSED_STATUSES or not retried:
            return status, content_type, body
        wait = None if attempt else retry_wait(retry_after)
        refusals.append(Refused(status, None, retry_after, wait, not attempt and wait is None))
        if wait is None:
            break
        pace.backoff(url, wait)
    raise _Refusal(f"HTTP {status}, refused" + (" again" if len(refusals) > 1 else ""))


def _one(
    ref: str,
    kind: str,
    url: str,
    transport: Transport,
    timeout_s: float,
    clock: Callable[[], datetime],
    pace: Pace,
    origin: float,
) -> Fetched:
    started = time.perf_counter()
    retrieved = datetime.now(UTC)
    requested = url
    refusals: list[Refused] = []
    try:
        if url.startswith("wikidata:"):
            _, lang, entity_url = url.split(":", 2)
            status, _, body = _get(entity_url, transport, timeout_s, pace, refusals)
            if status >= 400:
                raise LookupError(f"HTTP {status}")
            entity = next(iter(json.loads(body)["entities"].values()))
            link = entity.get("sitelinks", {}).get(f"{lang}wiki")
            if not link:
                raise LookupError(f"the Wikidata entity has no {lang} Wikipedia article")
            url = summary_url(lang, link["title"])
        status, content_type, body = _get(url, transport, timeout_s, pace, refusals)
        retrieved = clock()
        if status >= 400:
            raise LookupError(f"HTTP {status}")
        title, first, extract = read_response(kind, body)
        text = page_text(body, url) if kind == "website" else None
    except (urllib.error.URLError, OSError, ValueError, LookupError, KeyError, _Refusal) as exc:
        # A failure's time is the clock's too, so a replayed one is the recording's.
        retrieved = clock()
        ended = time.perf_counter()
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
            f"{type(exc).__name__}: {exc}" if not isinstance(exc, _Refusal) else str(exc),
            round(ended - started, 3),
            retrieved,
            requested=requested if requested != url else None,
            started_s=round(started - origin, 3),
            ended_s=round(ended - origin, 3),
            refusals=tuple(refusals),
        )
    ended = time.perf_counter()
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
        round(ended - started, 3),
        retrieved,
        text,
        requested=requested if requested != url else None,
        started_s=round(started - origin, 3),
        ended_s=round(ended - origin, 3),
        refusals=tuple(refusals),
    )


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
    """

    planned: list[Fetched | Carried] = field(default_factory=list)
    geosearches: list[Geosearch] = field(default_factory=list)
    bodies: dict[str, str] = field(default_factory=dict)
    searches_made: int = 0
    homepages: list[tuple[str, str, str]] = field(default_factory=list)

    @property
    def fetched(self) -> list[Fetched]:
        """The pages fetched in this call, in the order planned."""
        return [item for item in self.planned if isinstance(item, Fetched)]

    @property
    def carried(self) -> list[Carried]:
        return [item for item in self.planned if isinstance(item, Carried)]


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


@dataclass
class _Job:
    """A page at its place in the planned order: to fetch, or carried from the run."""

    position: tuple[int, int]
    kind: str
    url: str
    found_by: str
    refs: list[str]
    carried: bool = False
    result: Fetched | None = None


@dataclass
class _Search:
    """A geosearch at its place in the planned order: to send, or carried from the run."""

    url: str
    carried: Geosearch | None = None
    result: tuple[list[GeosearchAttempt], list[dict] | None, str | None] | None = None


def _plan(
    jobs: dict[tuple[str, str], _Job],
    before: Earlier,
    position: tuple[int, int],
    kind: str,
    url: str,
    found_by: str,
    ref: str,
) -> None:
    """Add ``ref`` to the page ``(found_by, url)``, planned here if it is the first to name it."""
    key = (found_by, url)
    if key in jobs:
        if ref not in jobs[key].refs:
            jobs[key].refs.append(ref)
        return
    jobs[key] = _Job(position, kind, url, found_by, [ref], carried=key in before.fetches)


def _run(
    searches: Sequence[_Search],
    jobs: Sequence[_Job],
    get: Transport,
    pace: Pace,
    timeout_s: float,
    clock: Callable[[], datetime],
    origin: float,
) -> None:
    """Send the searches and fetch the pages: in order, or each lane in its own threads.

    Concurrent, the geosearches are one lane, Wikimedia's pages three workers
    sharing its budget, and every other server a lane of its own; each lane
    keeps the order planned.
    """

    def one_search(found: _Search) -> None:
        found.result = search(found.url, get, pace, timeout_s, clock)

    def one_job(job: _Job) -> None:
        fetched = _one(job.refs[0], job.kind, job.url, get, timeout_s, clock, pace, origin)
        job.result = replace(fetched, candidate_refs=list(job.refs), found_by=job.found_by)

    if not pace.concurrent:
        for found in searches:
            one_search(found)
        for job in jobs:
            one_job(job)
        return
    lanes: dict[str, list[Callable[[], None]]] = {}
    if searches:
        lanes["geosearch"] = [lambda found=found: one_search(found) for found in searches]
    for job in jobs:
        name = lane(job.url.split(":", 2)[2] if job.url.startswith("wikidata:") else job.url)
        lanes.setdefault(name, []).append(lambda job=job: one_job(job))
    threads = []
    for name, tasks in lanes.items():
        queue = iter(tasks)
        lock = threading.Lock()

        def worker(queue=queue, lock=lock) -> None:
            while True:
                with lock:
                    task = next(queue, None)
                if task is None:
                    return
                task()

        for _ in range(WIKIMEDIA_IN_FLIGHT if name == "wikimedia" else 1):
            threads.append(threading.Thread(target=worker, daemon=True))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


def prefetch_all(
    places: Sequence[RankedPlace],
    *,
    lang: str,
    transport: Transport | None = None,
    sleep: Callable[[float], None] | None = None,
    timeout_s: float = FETCH_TIMEOUT_S,
    clock: Callable[[], datetime] | None = None,
    geosearch: Collection[str] = (),
    earlier: Earlier | None = None,
    homepage: Callable[[RankedPlace, str], str | None] | None = None,
    concurrent: bool | None = None,
    monotonic: Callable[[], float] = time.monotonic,
) -> Prefetched:
    """Fetch every reference of ``places`` not already in the run, paced (D-80).

    A URL is fetched once per call: a second candidate naming it is added to
    the first fetch's ``candidate_refs``. What ``earlier`` names, an earlier
    call's answered page or geosearch, is carried, not fetched (rule 2). The
    places whose refs ``geosearch`` names are looked up by coordinate where
    they have no article tag, and the summary of the article ``name_match``
    accepts is fetched as theirs. ``homepage`` says why a website is left
    unfetched (a chain's homepage the store covers, rule 7), None to fetch it.

    The pace is ``prefetch_pace``'s: concurrent against the network, in the
    order planned where a ``transport`` is given (a test, a replay), unless
    ``concurrent`` says otherwise; ``monotonic`` is the pace's clock. ``clock``
    says when an answer arrived, now by default; a replayed one takes its
    recording's fetch time (D-100).
    """
    get = transport or http_get
    now = clock or _now
    before = earlier or Earlier()
    pace = Pace(
        sleep=sleep or time.sleep,
        interval_s=MIN_INTERVAL_S,
        concurrent=transport is None if concurrent is None else concurrent,
        monotonic=monotonic,
    )
    origin = time.perf_counter()
    done = Prefetched()

    # Plan: every page and geosearch in the order the places name them.
    jobs: dict[tuple[str, str], _Job] = {}
    searches: dict[str, _Search] = {}
    judged: list[tuple[int, RankedPlace, _Search]] = []
    position = 0
    for place in places:
        for kind, url in references(place, lang, geosearch=place.ref in geosearch):
            position += 1
            if kind == "website" and homepage is not None:
                why = homepage(place, url)
                if why is not None:
                    done.homepages.append((place.ref, url, why))
                    continue
            if kind == "geosearch":
                # Two places at one coordinate share one search; each gets its
                # own verdict, since the rule reads its name.
                if url not in searches:
                    searches[url] = _Search(url, before.searches.get(url))
                judged.append((position, place, searches[url]))
                continue
            _plan(jobs, before, (position, 0), kind, url, "tag", place.ref)

    sent = [found for found in searches.values() if found.carried is None]
    _run(sent, [j for j in jobs.values() if not j.carried], get, pace, timeout_s, now, origin)
    done.searches_made = len(sent)

    # The geosearches judged in the order planned; an accepted article's
    # summary is a page of its own, at the search's place in the order.
    summaries: dict[tuple[str, str], _Job] = {}
    for at, place, found in judged:
        if found.carried is not None:
            hits: list[dict] | None = [
                {"title": a.title, "dist": a.dist_m} for a in found.carried.articles
            ]
            attempts: list[GeosearchAttempt] = []
            body = None
        else:
            attempts, hits, body = found.result or ([], None, None)
        record = verdicts(place, found.url, lang, attempts, hits)
        done.geosearches.append(record)
        if body is not None:
            done.bodies[place.ref] = body
        if record.title is not None:
            # A page found by geosearch is never joined to the same page a tag
            # named: the source says how each candidate reached it.
            url = summary_url(lang, record.title)
            _plan(summaries, before, (at, 1), "wikipedia", url, "geosearch", place.ref)
    _run([], [j for j in summaries.values() if not j.carried], get, pace, timeout_s, now, origin)

    for job in sorted((*jobs.values(), *summaries.values()), key=lambda j: j.position):
        if job.carried:
            done.planned.append(Carried((job.found_by, job.url), list(job.refs)))
        elif job.result is not None:
            done.planned.append(job.result)
    return done


def _now() -> datetime:
    return datetime.now(UTC)


# --- What a call fetches ---------------------------------------------------------

# The services entries research takes (D-88): the rest, ``spread``, it does not.
RESEARCHED_TRIGGERS = ("rider", "meal", "sole_backup")


def ranking_lang(ranking: CandidateRanking) -> str:
    """The language most of the ranking's ``wikipedia`` tags use, else ``en``."""
    tags = Counter(
        p.tags["wikipedia"].partition(":")[0]
        for topic in ranking.topics
        for p in topic.places
        if ":" in p.tags.get("wikipedia", "")
    )
    return tags.most_common(1)[0][0] if tags else "en"


def picks(topic: TopicRanking) -> list[RankedPlace]:
    """What research takes of a topic, in rank order (D-80).

    The sights: the first ranks, as many as the quota -- the rider's stops,
    then the order's first round across the spans. The services: the trigger
    entries (``RESEARCHED_TRIGGERS``), not the spread.
    """
    if topic.funnel == "places_to_see":
        return topic.ranked()[: geosearch_reach(topic.quota)]
    return [p for p in topic.ranked() if p.trigger in RESEARCHED_TRIGGERS]


def beside(topic: TopicRanking) -> list[RankedPlace]:
    """What §4.1 shows beside the sights' picks (D-78): each one's alternative, then tier 2.

    Each pick's alternative in the picks' order, then each picked cluster's
    tier 2 (a cluster whose representative is a pick). None for the services.
    """
    if topic.funnel != "places_to_see":
        return []
    chosen_picks = picks(topic)
    refs = [p.alternative for p in chosen_picks if p.alternative]
    picked = {p.ref for p in chosen_picks}
    refs += [r for c in topic.clusters if c.representative in picked for r in c.summary_tier]
    held = (topic.place(ref) for ref in dict.fromkeys(refs))
    return [p for p in held if p is not None]


def chosen(ranking: CandidateRanking, lang: str) -> tuple[list[RankedPlace], set[str], list[str]]:
    """What a call fetches for: the places, the refs geosearched, every other ranked ref.

    Per topic, what is read (``picks``): no limit and no merged order, so a
    services spread no worker researches fills no fetch (D-80). Then, after
    every topic's picks so the picks' ids hold, what §4.1 shows beside the
    sights' picks (``beside``): the alternatives and the picked clusters' tier
    2. A place with no reference to fetch is not a place fetched for, unless
    it is a named sight pick or alternative with no article tag, which is
    geosearched; never a service: for a shop or a tap the articles near it are
    villages and parishes. Tier 2 holds tagged members only, and its website
    is not fetched.
    """
    seen: set[str] = set()
    picked: list[RankedPlace] = []
    geosearch: set[str] = set()

    def take(place: RankedPlace, sights: bool) -> None:
        if place.ref in seen:
            return
        seen.add(place.ref)
        if place.cluster is not None and place.rank is None:
            # Tier 2: its summary and first line, not its website (D-78).
            place = place.model_copy(
                update={"tags": {k: v for k, v in place.tags.items() if k != "website"}}
            )
        if sights and place.name and linkless(place):
            geosearch.add(place.ref)
        if references(place, lang) or place.ref in geosearch:
            picked.append(place)

    for topic in ranking.topics:
        for place in picks(topic):
            take(place, topic.funnel == "places_to_see")
    for topic in ranking.topics:
        for place in beside(topic):
            take(place, True)
    taken = {p.ref for p in picked}
    skipped = list(
        dict.fromkeys(
            p.ref for topic in ranking.topics for p in topic.ranked() if p.ref not in taken
        )
    )
    return picked, geosearch, skipped
