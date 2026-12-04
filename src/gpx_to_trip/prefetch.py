"""The prefetch (D-80): a ranked candidate's own tagged references, fetched by code.

The second module that touches the network, beside ``overpass``, and for the
same reason: what it fetches is a reference OpenStreetMap holds -- a
``wikipedia`` or ``wikidata`` tag, a ``website`` -- or, for a linkless sight,
a Wikipedia geosearch that sends only its coordinate, so D-19 is not in play, and
a fetch made by code is recorded by the run where an agent's would only be
asserted (D-80). It asserts nothing about what a page says: the summary is
handed to the worker as a source the run holds, and the claim stays the
worker's (D-11, L-08).

Bounded the way discovery's queries are: one user agent, a timeout per fetch,
a pause between fetches, a limit on candidates per call. Not counted against
A-17's cap, which bounds the agents' retrievals; reported beside it instead.

The HTTP call is a parameter, so the suite runs offline.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from html.parser import HTMLParser

from . import __version__
from .models.ranking import (
    CandidateRanking,
    Geosearch,
    GeosearchArticle,
    GeosearchAttempt,
    PrefetchedReference,
    RankedPlace,
)
from .models.sources import Source
from .result import Issue, Refusal

__all__ = [
    "DEFAULT_LIMIT",
    "FETCH_TIMEOUT_S",
    "GEOSEARCH_RADIUS_M",
    "MIN_INTERVAL_S",
    "Fetched",
    "Prefetched",
    "Transport",
    "chosen",
    "fetch_entries",
    "fetch_source",
    "geosearch_entry",
    "geosearch_url",
    "host",
    "http_get",
    "in_rank_order",
    "name_match",
    "page_text",
    "prefetch",
    "prefetch_all",
    "prefetch_issues",
    "ranking_lang",
    "references",
    "retry_wait",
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
# What is read of a response, so a large page cannot fill the run.
MAX_BODY_BYTES = 1_000_000
# What the brief carries of an extract.
MAX_EXTRACT_CHARS = 600
# A linkless sight's geosearch (D-80): the radius and the articles asked for,
# as the 2026-12-04 sweep measured them.
GEOSEARCH_RADIUS_M = 300
# The sights' first ranks geosearched where a ranking names no quota: the
# default budget's sights quota.
DEFAULT_GEOSEARCH_REACH = 12
GEOSEARCH_RESULTS = 5
# Before the one retry of a refused geosearch, and the most a server's
# Retry-After is waited (``retry_wait``): the search service refuses when busy
# (cirrussearch-too-busy-error), and the sweep's calls 4 s apart were still
# refused one in five times.
GEOSEARCH_RETRY_S = 5.0

Transport = Callable[[str, float], tuple[int, str, str]]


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


def geosearch_url(lang: str, lat: float, lon: float) -> str:
    """The Wikipedia geosearch at a coordinate: only the coordinate is sent (D-19, D-80)."""
    query = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "geosearch",
            "gscoord": f"{lat}|{lon}",
            "gsradius": GEOSEARCH_RADIUS_M,
            "gslimit": GEOSEARCH_RESULTS,
            "format": "json",
        }
    )
    return f"https://{lang}.wikipedia.org/w/api.php?{query}"


def linkless(place: RankedPlace) -> bool:
    """A place with no ``wikipedia`` or ``wikidata`` tag: no reference to its article."""
    return not (place.tags.get("wikipedia") or place.tags.get("wikidata"))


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


# --- The name rule: which geosearched article is the place's (D-80) ---------------

# Words that say what kind of place it is, not which one: two palaces share
# "pałac" and nothing else. Polish, the language the routes so far are in, and
# the English a name or an article sometimes carries. Forms of one kind map to
# one key, and a palace and a castle are one kind: "Pałac Pieszyce" is the
# article *Zamek w Pieszycach*.
_KINDS = {
    **dict.fromkeys(
        ("pałac", "pałacu", "zamek", "zamku", "dwór", "dworu", "dworek", "dworku", "willa",
         "palace", "castle", "manor"),
        "residence",
    ),
    **dict.fromkeys(
        ("kościół", "kościoła", "kaplica", "kaplicy", "kapliczka", "cerkiew", "bazylika",
         "klasztor", "church", "chapel"),
        "church",
    ),
    **dict.fromkeys(("wieża", "wieży", "wieżą", "baszta", "tower"), "tower"),
    **dict.fromkeys(("fort", "fortu", "twierdza", "twierdzy", "schron"), "fort"),
    **dict.fromkeys(("ruiny", "ruina", "ruins"), "ruins"),
    **dict.fromkeys(("muzeum", "lapidarium", "museum"), "museum"),
    **dict.fromkeys(("punkt", "widokowy", "widokowa", "widokową", "platforma"), "viewpoint"),
    **dict.fromkeys(("przełęcz", "góra", "góry", "wzgórze", "szczyt"), "relief"),
    **dict.fromkeys(("park", "parku"), "park"),
    **dict.fromkeys(("cmentarz", "cmentarzysko"), "cemetery"),
    **{
        word: word
        for word in (
            "zespół", "zespołu", "brama", "jezioro", "staw", "pomnik", "grodzisko", "kopiec",
            "krzyż", "figura", "młyn", "most", "pawilon", "rotunda", "folwark",
        )
    },
}  # fmt: skip
# Words that qualify a name and identify nothing.
_QUALIFIERS = frozenset(
    {
        "stary", "stara", "stare", "nowy", "nowa", "nowe", "wielki", "wielka", "mały",
        "mała", "górny", "górna", "dolny", "dolna", "pw", "św", "im", "oraz",
        "the", "of", "and",
    }
)  # fmt: skip
# The words that start a name's place phrase: "Pałac w Suchej Wielkiej".
_PLACE_PREPOSITIONS = frozenset({"w", "we", "na", "nad", "pod", "przy", "koło", "in", "at"})
# A disambiguation that makes an article a settlement's: "Skarszyn (gmina)".
_SETTLEMENT = re.compile(
    r"\((gmina|gromada|wieś|osada|miasto|powiat|województwo|sołectwo|przysiółek|"
    r"część|dzielnica|village|town)\b",
    re.IGNORECASE,
)
# A stem is a common beginning this long at least, and the shorter word less
# its last three letters: "Pieszyce" is "Pieszycach", "Nowizna" "Nowiźnie".
_MIN_STEM = 4


def _words(text: str) -> tuple[list[str], list[str]]:
    """A name's words before its place phrase, and the place phrase's, lower case.

    A title's disambiguation in brackets is not its name and is dropped.
    """
    words = re.findall(r"[^\W\d_]+", re.sub(r"\([^)]*\)", " ", text).casefold())
    for index, word in enumerate(words):
        if word in _PLACE_PREPOSITIONS:
            return words[:index], words[index + 1 :]
    return words, []


def _which(words: list[str]) -> list[str]:
    """The words that say which place: no kind, no qualifier, three letters or more."""
    return [w for w in words if len(w) >= 3 and w not in _KINDS and w not in _QUALIFIERS]


def _same(a: str, b: str) -> bool:
    common = 0
    for x, y in zip(a, b, strict=False):
        if x != y:
            break
        common += 1
    return common >= max(_MIN_STEM, min(len(a), len(b)) - 3)


def _shares(words: list[str], others: list[str]) -> bool:
    return any(_same(w, o) for w in words for o in others)


def name_match(name: str, title: str) -> str | None:
    """Whether ``title`` is the article of a place named ``name``: None if it is, else why not.

    The rule of D-80: the title shares a word of the name, words of a kind
    ("pałac", "zamek") and qualifiers ("stara", "pw") not counting, words
    matched by stem. Where both say which place they are ("Kościół Pokoju" and
    "Kościół św. Antoniego"), those words must meet: a shared town is not
    enough. Where one says only where it is ("Pałac w Suchej Wielkiej",
    "Zamek w Pieszycach"), a shared word of either and a shared kind are.
    A parish's article and a settlement's -- disambiguated as a gmina or a
    village, or one word bare -- are never a sight's ("Grodzisko Szarzyna" is
    not the village *Szarzyna*). Returns ``no_shared_word``, ``parish`` or
    ``settlement``.
    """
    title_core, title_where = _words(title)
    if title_core[:1] == ["parafia"]:
        return "parish"
    if _SETTLEMENT.search(title) or (len(title_core) == 1 and not title_where and "(" not in title):
        return "settlement"
    core, where = _words(name)
    which, title_which = _which(core), _which(title_core)
    if which and title_which:
        return None if _shares(which, title_which) else "no_shared_word"
    kinds = {_KINDS[w] for w in core if w in _KINDS}
    title_kinds = {_KINDS[w] for w in title_core if w in _KINDS}
    if kinds & title_kinds and _shares(which + _which(where), title_which + _which(title_where)):
        return None
    return "no_shared_word"


class _Head(HTMLParser):
    """A page's title and meta description, which is all the prefetch reads of it."""

    def __init__(self) -> None:
        super().__init__()
        self.title: str | None = None
        self.description: str | None = None
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta" and (values.get("name") or "").lower() == "description":
            self.description = (values.get("content") or "").strip() or None

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and data.strip():
            self.title = ((self.title or "") + " " + data.strip()).strip()


# What a page's readable text keeps: enough for a café's hours page, not a
# shop chain's whole catalogue.
MAX_TEXT_CHARS = 20_000
# Elements whose content is never something a person reads on the page.
_SKIPPED = frozenset(
    {"script", "style", "noscript", "svg", "template", "head", "iframe", "canvas", "form"}
)
# Elements that end a line of text.
_BLOCKS = frozenset(
    {
        "p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
        "section", "article", "header", "footer", "nav", "main", "aside", "table",
        "ul", "ol", "dl", "dt", "dd", "address", "blockquote", "pre", "hr",
    }
)  # fmt: skip


class _Text(HTMLParser):
    """A page's visible text and its links, with the markup dropped.

    The worker reads the page as a person would, links kept as ``[text](url)``
    so it can follow one; what it says is still the worker's to read (D-11).
    """

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.lines: list[str] = []
        self._line: list[str] = []
        self._skip = 0
        self._href: str | None = None
        self._anchor: list[str] = []

    def _end_line(self) -> None:
        text = " ".join(" ".join(self._line).split())
        if text:
            self.lines.append(text)
        self._line = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIPPED:
            self._skip += 1
        elif self._skip:
            return
        elif tag == "a":
            href = (dict(attrs).get("href") or "").strip()
            if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                self._href = urllib.parse.urljoin(self.base_url, href)
                self._anchor = []
        elif tag in ("td", "th"):
            # A table row stays one line, its cells kept apart: an hours table
            # reads "Sobota | 10-16", never two lines a reader has to pair.
            if self._line:
                self._line.append("|")
        elif tag in _BLOCKS:
            self._end_line()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED:
            self._skip = max(0, self._skip - 1)
        elif self._skip:
            return
        elif tag == "a" and self._href is not None:
            anchor = " ".join(" ".join(self._anchor).split())
            self._line.append(f"[{anchor}]({self._href})" if anchor else f"<{self._href}>")
            self._href = None
        elif tag in _BLOCKS:
            self._end_line()

    def handle_data(self, data: str) -> None:
        if self._skip or not data.strip():
            return
        (self._anchor if self._href is not None else self._line).append(data.strip())


def page_text(html: str, base_url: str) -> str:
    """The readable text of an HTML page, links kept, markup and scripts dropped.

    Only stripping: nothing is extracted or judged, so what the page says about
    hours or access is still the worker's to read. A line repeated straight
    after itself is kept once; a repeat elsewhere is kept, since "10-16" on two
    days of an hours list is two facts. The text is cut at ``MAX_TEXT_CHARS``.
    """
    parser = _Text(base_url)
    parser.feed(html[:MAX_BODY_BYTES])
    parser.close()
    parser._end_line()
    kept = [line for i, line in enumerate(parser.lines) if i == 0 or line != parser.lines[i - 1]]
    text = "\n".join(kept)
    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS].rsplit("\n", 1)[0] + "\n[cut: the page continues]"
    return text


def _first_sentence(text: str) -> str:
    match = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return (match.group(1) if match else text.strip())[:300]


def _read(kind: str, body: str) -> tuple[str | None, str | None, str | None]:
    """The title, the first line and the extract a response carries."""
    if kind == "wikipedia":
        document = json.loads(body)
        extract = (document.get("extract") or "").strip() or None
        # The extract's first sentence says what the place is -- "ruins of a
        # baroque palace and a Gothic tower" -- where Wikidata's description
        # is often a register label ("immovable monument in Lower Silesia").
        first = (extract and _first_sentence(extract)) or document.get("description")
        return document.get("title"), first or None, extract and extract[:MAX_EXTRACT_CHARS]
    head = _Head()
    head.feed(body[:200_000])
    return head.title, head.description, head.description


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
        title, first, extract = _read(kind, body)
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
                    searched[url] = _search(url, get, pause, timeout_s, now)
                attempts, hits, body = searched[url]
                record = _verdicts(place, url, lang, attempts, hits)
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


def _search(
    url: str,
    transport: Transport,
    pause: Callable[[float], None],
    timeout_s: float,
    clock: Callable[[], datetime],
) -> tuple[list[GeosearchAttempt], list[dict] | None, str | None]:
    """A geosearch request, retried once if refused: its attempts, hits and last body.

    The hits are None where every attempt was refused.
    """
    attempts: list[GeosearchAttempt] = []
    body: str | None = None
    wait = GEOSEARCH_RETRY_S
    for attempt in range(2):
        if attempt:
            pause(wait)
        started = time.perf_counter()
        status: int | None = None
        code: str | None = None
        error: str | None = None
        hits: list[dict] | None = None
        try:
            status, _, body = transport(url, timeout_s)
            if status >= 400:
                raise LookupError(f"HTTP {status}")
            document = json.loads(body)
            if "error" in document:
                code = str(document["error"].get("code") or "error")
                raise LookupError(str(document["error"].get("info") or code))
            hits = list(document["query"]["geosearch"])
        except urllib.error.HTTPError as exc:
            status, error = exc.code, f"HTTPError: {exc}"
            wait = retry_wait(exc.headers.get("Retry-After") if exc.headers else None)
        except (urllib.error.URLError, OSError, ValueError, LookupError, KeyError) as exc:
            error = f"{type(exc).__name__}: {exc}"
        attempts.append(
            GeosearchAttempt(
                at=clock(),
                status=status,
                error_code=code,
                error=error,
                elapsed_s=round(time.perf_counter() - started, 3),
            )
        )
        if hits is not None:
            return attempts, hits, body
    return attempts, None, body


def retry_wait(retry_after: str | None) -> float:
    """The pause before a geosearch's retry: the server's ``Retry-After``, at most 5 s.

    Honoured only to wait less: a longer ask, an HTTP date or none waits
    ``GEOSEARCH_RETRY_S``, so a refusal never holds research back longer
    (D-80).
    """
    try:
        seconds = float(retry_after) if retry_after is not None else GEOSEARCH_RETRY_S
    except ValueError:
        return GEOSEARCH_RETRY_S
    return min(max(seconds, 0.0), GEOSEARCH_RETRY_S)


def _verdicts(
    place: RankedPlace,
    url: str,
    lang: str,
    attempts: list[GeosearchAttempt],
    hits: list[dict] | None,
) -> Geosearch:
    """The name rule over a geosearch's articles, nearest first, and the outcome."""
    articles: list[GeosearchArticle] = []
    accepted: str | None = None
    for hit in sorted(hits or [], key=lambda h: float(h.get("dist", 0))):
        title = str(hit.get("title", ""))
        reason = "nearer_accepted" if accepted else name_match(place.name or "", title)
        articles.append(
            GeosearchArticle(
                title=title,
                dist_m=round(float(hit.get("dist", 0)), 1),
                accepted=reason is None,
                reason=reason,  # type: ignore[arg-type]
            )
        )
        if reason is None:
            accepted = title
    if hits is None:
        outcome = "failed"
    elif accepted:
        outcome = "accepted"
    else:
        outcome = "no_match" if hits else "empty"
    return Geosearch(
        candidate_ref=place.ref,
        name=place.name or place.ref,
        lat=place.lat,
        lon=place.lon,
        radius_m=GEOSEARCH_RADIUS_M,
        lang=lang,
        url=url,
        attempts=attempts,
        articles=articles,
        outcome=outcome,  # type: ignore[arg-type]
        title=accepted,
    )


def _now() -> datetime:
    return datetime.now(UTC)


# --- What a call fetches, and what it records ----------------------------------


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


def geosearch_reach(quota: int | None) -> int:
    """How many of the sights' first ranks are geosearched: the topic's quota."""
    return quota if quota is not None else DEFAULT_GEOSEARCH_REACH


def fetch_source(fetch: Fetched, source_id: str, names: Mapping[str, str | None]) -> Source:
    """The source record of one fetch that answered (R-05), dated by the fetch (D-12).

    A Wikipedia page is crowd-sourced; an operator's own site is ``unknown``
    until a worker weighs it (D-29). It says what the page says, nothing about
    hours or access on the ride date.
    """
    served = ", ".join(names.get(ref) or ref for ref in fetch.candidate_refs)
    return Source(
        id=source_id,
        title=fetch.title or fetch.url,
        publisher="Wikipedia" if fetch.kind == "wikipedia" else host(fetch.url),
        url=fetch.url,
        retrieved_at=fetch.retrieved_at,
        claim=f"identity of {served}",
        tier="crowd_sourced" if fetch.kind == "wikipedia" else "unknown",
        limitations=(
            "Fetched by code from the place's own OpenStreetMap reference (the prefetch, D-80). "
            "It says what the page says; nothing about hours or access on the ride "
            "date."
            if fetch.found_by == "tag"
            else "Found by code (the prefetch, D-80): a Wikipedia geosearch at the place's "
            "coordinate, the nearest article whose title shares a word of its name. "
            "OpenStreetMap names no article for it, so the page may be a neighbour's or "
            "a larger whole's. It says what the page says; nothing about hours or access "
            "on the ride date."
        ),
        candidate_refs=list(fetch.candidate_refs),
    )


def fetch_entries(
    fetch: Fetched, source_id: str | None, raw: str | None, text: str | None
) -> list[PrefetchedReference]:
    """One entry per candidate a fetch served, sharing its one source and one raw.

    So a brief finds each candidate's summary; ``raw`` and ``text`` are where
    the run wrote the response and its readable text, None where it holds none.
    """
    return [
        PrefetchedReference(
            candidate_ref=ref,
            kind=fetch.kind,  # type: ignore[arg-type]
            url=fetch.url,
            ok=fetch.ok,
            source_id=source_id,
            raw=raw,
            text=text,
            title=fetch.title,
            first_line=fetch.first_line,
            extract=fetch.extract,
            error=fetch.error,
            elapsed_s=fetch.elapsed_s,
            found_by=fetch.found_by,  # type: ignore[arg-type]
        )
        for ref in fetch.candidate_refs
    ]


def geosearch_entry(record: Geosearch) -> PrefetchedReference | None:
    """A geosearch refused after its retry, as a failed fetch; None for any other.

    So ``prefetch_failed`` names it as any failed fetch: the candidate stays
    without a page, unknown, not "no article" (D-80). A search that found no
    article it accepts is in the record only.
    """
    if record.outcome != "failed":
        return None
    last = record.attempts[-1] if record.attempts else None
    return PrefetchedReference(
        candidate_ref=record.candidate_ref,
        kind="wikipedia",
        url=record.url,
        ok=False,
        error=(last.error_code or last.error) if last else None,
        elapsed_s=round(sum(a.elapsed_s for a in record.attempts), 3),
        found_by="geosearch",
    )


def prefetch_issues(made: int, failed: int, entries: Sequence[PrefetchedReference]) -> list[Issue]:
    """The ``failed`` of ``made`` fetches: their references stay the brief's starting points."""
    if not failed:
        return []
    return [
        Issue(
            code="prefetch_failed",
            severity="warning",
            message=(
                f"{failed} of {made} fetches failed. Their candidates' "
                "references are still the brief's starting points, for the worker to "
                "open within its quota."
            ),
            detail={
                "failures": [
                    {"candidate_ref": e.candidate_ref, "url": e.url, "error": e.error}
                    for e in entries
                    if not e.ok
                ][:20]
            },
        )
    ]
