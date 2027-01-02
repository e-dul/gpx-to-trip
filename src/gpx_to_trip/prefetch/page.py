"""What the prefetch reads of a response: a summary's extract, a page's text (D-80).

Pure: a body in, a title, a first line, an extract or the readable text out.
No network and no run. The markup is stripped and nothing is interpreted; the
claim a page makes stays the worker's (D-11, L-08).
"""

from __future__ import annotations

import json
import urllib.parse
from html.parser import HTMLParser

from gpx_to_trip.constants.network import MAX_BODY_BYTES, MAX_TEXT_CHARS

__all__ = [
    "homepage",
    "page_text",
    "read_response",
]

# What the brief carries of an extract.
_MAX_EXTRACT_CHARS = 600


class _Head(HTMLParser):
    """A page's title and meta description, which is all the prefetch reads of it.

    The title is the page's own: an icon drawn in the page has a ``<title>`` too.
    """

    def __init__(self) -> None:
        super().__init__()
        self.title: str | None = None
        self.description: str | None = None
        self._in_title = False
        self._drawings = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "svg":
            self._drawings += 1
        elif tag == "title":
            self._in_title = not self._drawings and self.title is None
        elif tag == "meta" and (values.get("name") or "").lower() == "description":
            self.description = (values.get("content") or "").strip() or None

    def handle_endtag(self, tag: str) -> None:
        if tag == "svg":
            self._drawings = max(0, self._drawings - 1)
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and data.strip():
            self.title = ((self.title or "") + " " + data.strip()).strip()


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


def page_text(html: str, base_url: str, limit: int | None = MAX_TEXT_CHARS) -> str:
    """The readable text of an HTML page, links kept, markup and scripts dropped.

    Only stripping: nothing is extracted or judged, so what the page says about
    hours or access is still the worker's to read. A line repeated straight
    after itself is kept once; a repeat elsewhere is kept, since "10-16" on two
    days of an hours list is two facts. The text is cut at ``limit`` characters,
    None keeping it whole.
    """
    parser = _Text(base_url)
    parser.feed(html[:MAX_BODY_BYTES])
    parser.close()
    parser._end_line()
    kept = [line for i, line in enumerate(parser.lines) if i == 0 or line != parser.lines[i - 1]]
    text = "\n".join(kept)
    if limit is not None and len(text) > limit:
        text = text[:limit].rsplit("\n", 1)[0] + "\n[cut: the page continues]"
    return text


# What a first line keeps of an extract: most whole (the recorded runs' median
# extract is 205 characters), a long one cut at a word.
_FIRST_LINE_CHARS = 300


def _first_line(text: str) -> str:
    """The whole extract, or its first ``_FIRST_LINE_CHARS`` characters cut at a word and «…».

    Not its first sentence: finding where a sentence ends needs the language.
    In Polish a period also follows an abbreviation, so cutting at the first
    period left «Kościół św.» of «Kościół św. Krzyża».
    """
    text = " ".join(text.split())
    if len(text) <= _FIRST_LINE_CHARS:
        return text
    return text[: _FIRST_LINE_CHARS + 1].rsplit(" ", 1)[0].rstrip(",;:–-") + "…"


def read_response(kind: str, body: str) -> tuple[str | None, str | None, str | None]:
    """The title, the first line and the extract a response carries."""
    if kind == "wikipedia":
        document = json.loads(body)
        extract = (document.get("extract") or "").strip() or None
        # The extract says what the place is -- "ruins of a baroque palace
        # and a Gothic tower" -- where Wikidata's description is often a
        # register label ("immovable monument in Lower Silesia").
        first = (extract and _first_line(extract)) or document.get("description")
        return document.get("title"), first or None, extract and extract[:_MAX_EXTRACT_CHARS]
    head = _Head()
    head.feed(body[:200_000])
    return head.title, head.description, head.description


def homepage(url: str) -> bool:
    """A site's front page: a web address with no path and no query (D-80).

    A chain's homepage carries its standard hours; a shop's own page, with a
    path, carries that shop's.
    """
    parsed = urllib.parse.urlparse(url)
    return not parsed.path.strip("/") and not parsed.query
