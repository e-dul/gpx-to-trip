"""The prefetch (D-80): a ranked candidate's own tagged references, fetched by code.

The second module that touches the network, beside ``overpass``, and for the
same reason: what it fetches is a reference OpenStreetMap holds -- a
``wikipedia`` or ``wikidata`` tag, a ``website`` -- so D-19 is not in play, and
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
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser

from . import __version__
from .models.ranking import CandidateRanking, PrefetchedReference, RankedPlace
from .models.sources import Source
from .result import Issue, Refusal

__all__ = [
    "DEFAULT_LIMIT",
    "FETCH_TIMEOUT_S",
    "MIN_INTERVAL_S",
    "Fetched",
    "Transport",
    "chosen",
    "fetch_entries",
    "fetch_source",
    "host",
    "http_get",
    "in_rank_order",
    "page_text",
    "prefetch",
    "prefetch_issues",
    "ranking_lang",
    "references",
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


def host(url: str) -> str:
    """The site a URL is on, which is what a website source's publisher reads as."""
    return urllib.parse.urlparse(url).netloc


def _summary_url(lang: str, title: str) -> str:
    quoted = urllib.parse.quote(title.replace(" ", "_"), safe="")
    return f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{quoted}"


def references(place: RankedPlace, lang: str) -> list[tuple[str, str]]:
    """The fetches the prefetch makes for ``place``: ``(kind, url)``, Wikipedia first.

    A ``wikipedia`` tag is ``lang:Title``. A ``wikidata`` tag alone is resolved
    through its entity's sitelink in ``lang`` (``wikidata:`` marks that two-step
    fetch). A ``website`` is fetched as it is, when it is a web address.
    """
    found: list[tuple[str, str]] = []
    tag = place.tags.get("wikipedia")
    if tag and ":" in tag:
        code, _, title = tag.partition(":")
        found.append(("wikipedia", _summary_url(code.strip(), title.strip())))
    elif place.tags.get("wikidata", "").startswith("Q"):
        qid = place.tags["wikidata"].split(";")[0].strip()
        found.append(
            (
                "wikipedia",
                f"wikidata:{lang}:https://www.wikidata.org/wiki/Special:EntityData/{qid}.json",
            )
        )
    website = place.tags.get("website", "").split(";")[0].strip()
    if website.startswith(("http://", "https://")):
        found.append(("website", website))
    return found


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
            url = _summary_url(lang, link["title"])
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


def prefetch(
    places: Sequence[RankedPlace],
    *,
    lang: str,
    transport: Transport | None = None,
    sleep: Callable[[float], None] | None = None,
    timeout_s: float = FETCH_TIMEOUT_S,
    clock: Callable[[], datetime] | None = None,
) -> list[Fetched]:
    """Fetch every reference of ``places``, in their order, one pause between each.

    A URL is fetched once per call: a second candidate naming it is added to
    the first fetch's ``candidate_refs``. ``clock`` says when an answer
    arrived, now by default; a replayed one takes its recording's fetch time
    (D-100).
    """
    get = transport or http_get
    pause = sleep or time.sleep
    fetched: list[Fetched] = []
    by_url: dict[str, Fetched] = {}
    for place in places:
        for kind, url in references(place, lang):
            if url in by_url:
                if place.ref not in by_url[url].candidate_refs:
                    by_url[url].candidate_refs.append(place.ref)
                continue
            if fetched:
                pause(MIN_INTERVAL_S)
            one = _one(place.ref, kind, url, get, timeout_s, clock or _now)
            by_url[url] = one
            fetched.append(one)
    return fetched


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


def chosen(ranking: CandidateRanking, lang: str, limit: int) -> tuple[list[RankedPlace], list[str]]:
    """The first ``limit`` ranked places with a reference to fetch, and every other's ref."""
    if limit < 1:
        raise Refusal("prefetch_limit_invalid", "--limit is at least 1.")
    ordered = in_rank_order(ranking)
    picked = [p for p in ordered if references(p, lang)][:limit]
    return picked, [p.ref for p in ordered if p not in picked]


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
        )
        for ref in fetch.candidate_refs
    ]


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
