"""The prefetch (D-80): a ranked candidate's own tagged references, fetched by code.

The second module that touches the network, beside ``overpass``, and for the
same reason: what it fetches is a reference OpenStreetMap holds -- a
``wikipedia`` or ``wikidata`` tag, a ``website`` -- or, for a linkless sight,
a Wikipedia geosearch that sends only its coordinate, so D-19 is not in play, and
a fetch made by code is recorded by the run where an agent's would only be
asserted (D-80). It asserts nothing about what a page says: the summary is
handed to the worker as a source the run holds, and the claim stays the
worker's (D-11, L-08).

Split by what it does: ``prefetch.geosearch`` (the search and the name rule),
``prefetch.page`` (reading a response), ``prefetch.records`` (what a fetch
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
from collections.abc import Callable, Collection, Sequence
from contextlib import nullcontext, suppress
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from gpx_to_trip.constants.network import (
    FETCH_TIMEOUT_S,
    MAX_BODY_BYTES,
    MIN_INTERVAL_S,
    REFUSED_STATUSES,
    WIKIMEDIA_IN_FLIGHT,
)
from gpx_to_trip.local_facts import store_chain
from gpx_to_trip.models.prefetch import Geosearch, GeosearchAttempt
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace, TopicRanking
from gpx_to_trip.prefetch.geosearch import (
    Transport,
    geosearch_reach,
    geosearch_url,
    hits_in,
    linkless,
    search,
    verdicts,
)
from gpx_to_trip.prefetch.pace import (
    Held,
    Pace,
    SharedTurns,
    asked_wait,
    lane,
    retry_wait,
    wikimedia,
)
from gpx_to_trip.prefetch.page import homepage, page_text, read_response
from gpx_to_trip.ranking.order import cluster_places
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.network import (
    Carried,
    Earlier,
    Fetched,
    Prefetched,
    Refused,
    ResponseCache,
    SearchedEarly,
)
from gpx_to_trip.utils.network import user_agent

__all__ = [
    "alternatives_searched",
    "beside",
    "chosen",
    "host",
    "http_get",
    "paced_get",
    "picks",
    "prefetch",
    "prefetch_all",
    "ranking_lang",
    "references",
    "search_early",
    "summary_url",
]

# A slow operator site is given up on sooner than Wikimedia, and the failure is recorded.
_WEBSITE_TIMEOUT_S = 5.0


def http_get(url: str, timeout_s: float = FETCH_TIMEOUT_S) -> tuple[int, str, str]:
    """GET ``url``: the HTTP status, the content type and the body as text."""
    request = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(request, timeout=timeout_s) as response:
        body = response.read(MAX_BODY_BYTES)
        charset = response.headers.get_content_charset() or "utf-8"
        return (
            response.status,
            response.headers.get_content_type(),
            body.decode(charset, errors="replace"),
        )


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


class FetchRefused(Exception):
    """A refused request not retried, or refused again: the fetch fails with it."""

    def __init__(self, message: str):
        super().__init__(message)


def paced_get(
    url: str,
    transport: Transport,
    timeout_s: float,
    pace: Pace,
    refusals: list[Refused],
    *,
    geosearch: bool = False,
) -> tuple[int, str, str]:
    """One request in its turn; a Wikimedia refusal waited out and tried once more (D-80).

    A refusal is a 429 or a 503, raised or returned. Its ``Retry-After`` up to
    the ceiling is waited, five seconds without one; a server asking more is
    not retried. A website is never retried.
    """
    retried = wikimedia(url)
    if not retried:
        timeout_s = min(timeout_s, _WEBSITE_TIMEOUT_S)
    for attempt in range(2):
        retry_after: str | None = None
        with pace.request(url, geosearch=geosearch):
            try:
                status, content_type, body = transport(url, timeout_s)
            except urllib.error.HTTPError as exc:
                if exc.code not in REFUSED_STATUSES:
                    raise
                status, content_type, body = exc.code, "", ""
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
        if status not in REFUSED_STATUSES or not retried:
            return status, content_type, body
        pace.hold(url, asked_wait(retry_after))
        wait = None if attempt else retry_wait(retry_after)
        refusals.append(Refused(status, None, retry_after, wait, not attempt and wait is None))
        if wait is None:
            break
        pace.backoff(url, wait, geosearch=geosearch)
    raise FetchRefused(f"HTTP {status}, refused" + (" again" if len(refusals) > 1 else ""))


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
            status, _, body = paced_get(entity_url, transport, timeout_s, pace, refusals)
            if status >= 400:
                raise LookupError(f"HTTP {status}")
            entity = next(iter(json.loads(body)["entities"].values()))
            link = entity.get("sitelinks", {}).get(f"{lang}wiki")
            if not link:
                raise LookupError(f"the Wikidata entity has no {lang} Wikipedia article")
            url = summary_url(lang, link["title"])
        status, content_type, body = paced_get(url, transport, timeout_s, pace, refusals)
        retrieved = clock()
        if status >= 400:
            raise LookupError(f"HTTP {status}")
        title, first, extract = read_response(kind, body)
        text = page_text(body, url) if kind == "website" else None
    except (
        urllib.error.URLError,
        OSError,
        ValueError,
        LookupError,
        KeyError,
        FetchRefused,
        Held,
    ) as exc:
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
            f"{type(exc).__name__}: {exc}"
            if not isinstance(exc, FetchRefused | Held)
            else str(exc),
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


# What a geosearch's answer is kept under in the cache, beside its URL (D-80c).
_GEOSEARCH_CACHE = "wikipedia-geosearch"


@dataclass
class _Search:
    """A geosearch at its place in the planned order: to send, or carried from the run."""

    url: str
    carried: Geosearch | None = None
    # When the cache's answer was fetched, where it gave it.
    cached_at: datetime | None = None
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
    cache: ResponseCache | None = None,
) -> None:
    """Send the searches and fetch the pages: in order, or each lane in its own threads.

    Concurrent, the geosearches are one lane, Wikimedia's pages three workers
    sharing its budget, and every other server a lane of its own; each lane
    keeps the order planned.
    """

    def one_search(found: _Search) -> None:
        if cache is None:
            found.result = search(found.url, get, pace, timeout_s, clock)
            return

        def kept() -> tuple[list[dict], str] | None:
            entry = cache.get(_GEOSEARCH_CACHE, found.url, clock())
            hits = hits_in(entry.body) if entry is not None else None
            if entry is None or hits is None:
                return None
            found.cached_at = entry.fetched_at
            return hits, entry.body

        def keep(hits: list[dict], body: str) -> None:
            # An answer, never a failure; a cache that cannot be written fails nothing.
            with suppress(OSError):
                cache.put(_GEOSEARCH_CACHE, found.url, body, empty=not hits, now=clock())

        # Before its turn too, so an answer in hand waits for no one.
        answer = kept()
        found.result = (
            ([], *answer)
            if answer is not None
            else search(found.url, get, pace, timeout_s, clock, kept, keep)
        )

    def one_job(job: _Job) -> None:
        fetched = _one(job.refs[0], job.kind, job.url, get, timeout_s, clock, pace, origin)
        job.result = replace(fetched, candidate_refs=list(job.refs), found_by=job.found_by)

    if not pace.concurrent:
        with pace.ahead() if searches else nullcontext():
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

        def worker(queue=queue, lock=lock, searching=name == "geosearch") -> None:
            with pace.ahead() if searching else nullcontext():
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
    pace: Pace | None = None,
    cache: ResponseCache | None = None,
    shared: SharedTurns | None = None,
    planner_waits: bool = True,
) -> Prefetched:
    """Fetch every reference of ``places`` not already in the run, paced (D-80).

    A URL is fetched once per call: a second candidate naming it is added to
    the first fetch's ``candidate_refs``. What ``earlier`` names, an earlier
    call's answered page or geosearch, is carried, not fetched (rule 2). The
    places whose refs ``geosearch`` names are looked up by coordinate where
    they have no article tag, and the summary of the article ``name_match``
    accepts is fetched as theirs. ``homepage`` says why a website is left
    unfetched (a chain's homepage the store covers, rule 7), None to fetch it.

    The pace is ``prefetch.pace``'s: concurrent against the network, in the
    order planned where a ``transport`` is given (a test, a replay), unless
    ``concurrent`` says otherwise; ``monotonic`` is the pace's clock. A caller
    making several calls gives them one ``pace`` in place of those, so they
    share its budget. ``clock`` says when an answer arrived, now by default; a
    replayed one takes its recording's fetch time (D-100). ``cache`` holds
    geosearches' raw answers across runs: one it gives is judged by the name
    rule as a fresh one is, and sends nothing (D-80c). ``shared`` is the pace
    kept with the other commands, where there is one; without
    ``planner_waits`` the searches are a background's and give way there (D-80b).
    """
    get = transport or http_get
    now = clock or _now
    before = earlier or Earlier()
    pace = pace or Pace(
        sleep=sleep or time.sleep,
        interval_s=MIN_INTERVAL_S,
        concurrent=transport is None if concurrent is None else concurrent,
        monotonic=monotonic,
        shared=shared,
        planner_waits=planner_waits,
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
    pages = [j for j in jobs.values() if not j.carried]
    _run(sent, pages, get, pace, timeout_s, now, origin, cache)
    done.searches_made = sum(
        1 for found in sent if found.cached_at is None or (found.result and found.result[0])
    )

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
        if found.cached_at is not None:
            record = record.model_copy(update={"cached_at": found.cached_at})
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
    done.pace_alone = pace.alone
    return done


def search_early(
    places: Sequence[RankedPlace],
    *,
    lang: str,
    cache: ResponseCache,
    shared: SharedTurns | None = None,
    transport: Transport | None = None,
    sleep: Callable[[float], None] | None = None,
) -> SearchedEarly:
    """Geosearch the linkless ``places`` into ``cache``, in order, and fetch nothing else (D-80c).

    What a later prefetch finds there it need not ask. No one waits for it, so
    its searches give way to any other command's; one that fails is left for
    the prefetch to ask again.
    """
    pace = Pace(
        sleep=sleep or time.sleep,
        interval_s=MIN_INTERVAL_S,
        concurrent=False,
        shared=shared,
        planner_waits=False,
    )
    urls = dict.fromkeys(
        url
        for place in places
        for kind, url in references(place, lang, geosearch=True)
        if kind == "geosearch"
    )
    searches = [_Search(url) for url in urls]
    _run(
        searches,
        [],
        transport or http_get,
        pace,
        FETCH_TIMEOUT_S,
        _now,
        time.perf_counter(),
        cache,
    )
    results = [found.result or ([], None, None) for found in searches]
    cached = sum(found.cached_at is not None for found in searches)
    return SearchedEarly(
        searches=len(searches),
        cached=cached,
        answered=sum(hits is not None for _, hits, _ in results) - cached,
        sent=sum(len(attempts) for attempts, _, _ in results),
        pace_alone=pace.alone,
    )


def _now() -> datetime:
    return datetime.now(UTC)


# --- What a call fetches ---------------------------------------------------------

# The services entries research takes (D-88): the rest, ``spread``, it does not.
_RESEARCHED_TRIGGERS = ("rider", "sole_backup")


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
    entries (``_RESEARCHED_TRIGGERS``), not the spread.
    """
    if topic.funnel == "places_to_see":
        return topic.ranked()[: geosearch_reach(topic.quota)]
    return [p for p in topic.ranked() if p.trigger in _RESEARCHED_TRIGGERS]


def beside(topic: TopicRanking) -> list[RankedPlace]:
    """What §4.1 shows beside the sights' picks (D-78): each one's alternative, then the clusters' places.

    Each pick's alternative in the picks' order, then what the rider is shown
    of each picked cluster (``cluster_places``), one whose representative is a
    pick. None for the services.
    """
    if topic.funnel != "places_to_see":
        return []
    chosen_picks = picks(topic)
    refs = [p.alternative for p in chosen_picks if p.alternative]
    picked = {p.ref for p in chosen_picks}
    for cluster in topic.clusters:
        if cluster.representative in picked:
            refs += [p.ref for p in cluster_places(cluster, topic)[0] if p.ref not in picked]
    held = (topic.place(ref) for ref in dict.fromkeys(refs))
    return [p for p in held if p is not None]


def chosen(ranking: CandidateRanking, lang: str) -> tuple[list[RankedPlace], set[str], list[str]]:
    """What a call fetches for: the places, the refs geosearched, every other ranked ref.

    Per topic, what is read (``picks``): no limit and no merged order, so a
    services spread no worker researches fills no fetch (D-80). Then, after
    every topic's picks so the picks' ids hold, what §4.1 shows beside the
    sights' picks (``beside``): the alternatives and the picked clusters'
    places. A place with no reference to fetch is not a place fetched for, unless
    it is a named sight pick or alternative with no article tag, which is
    geosearched; never a service: for a shop or a tap the articles near it are
    villages and parishes. A cluster's place is fetched for its summary alone,
    where it is tagged: no geosearch, and not its website.
    """
    seen: set[str] = set()
    picked: list[RankedPlace] = []
    geosearch: set[str] = set()

    def take(place: RankedPlace, sights: bool) -> None:
        if place.ref in seen:
            return
        seen.add(place.ref)
        absorbed = place.cluster is not None and place.rank is None
        if absorbed:
            # Its summary and first line, not its website (D-78a).
            place = place.model_copy(
                update={"tags": {k: v for k, v in place.tags.items() if k != "website"}}
            )
        if sights and not absorbed and place.name and linkless(place):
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


def store_homepage(local_facts: LocalFacts | None) -> Callable[[RankedPlace, str], str | None]:
    """Why a shop's website is left unfetched: its brand's homepage, the store holding it.

    A homepage is a website with no path. Left only where the store holds facts
    for the place's ``brand`` in the country of its stretch (D-101); with no
    country, no store file or no facts for the brand it is fetched, so a chain
    new to the store keeps a source. A shop's own page is always fetched: it
    carries that shop's hours (rule 7).
    """

    def why(place: RankedPlace, url: str) -> str | None:
        if local_facts is None:
            return None
        if not homepage(url):
            return None
        country = local_facts.country_at(place.at_km)
        # Any fact of the chain, whatever its date: the homepage is the
        # chain's, and the store holds it.
        if store_chain(place, country) is None:  # type: ignore[arg-type]
            return None
        return (
            f"the homepage of {place.tags.get('brand')}, whose facts the store holds for {country}"
        )

    return why


def alternatives_searched(ranking: CandidateRanking, geosearch: Collection[str]) -> set[str]:
    """Of the refs a call geosearches, those of the picks' alternatives (D-80c).

    The planner goes on without them: what §4.1 needs first is the picks.
    """
    return set(geosearch) - {p.ref for topic in ranking.topics for p in picks(topic)}
