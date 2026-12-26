"""The rider page: the MD report converted to HTML, its text the MD's, nothing loaded from outside (D-16)."""

from __future__ import annotations

import re
from html.parser import HTMLParser

import pytest
from helpers.report_helpers import content, written_plan

from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.report.document import report_template
from gpx_to_trip.report.html import report_html

_IMAGES = {
    None: [
        ("Map of the trip", "report-v1/map.svg"),
        ("Height profile of the trip", "report-v1/profile.svg"),
    ]
}


class _Page(HTMLParser):
    """The page's visible text, its tags and their attributes."""

    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self._hidden = 0

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        self._hidden += tag in ("head", "style", "title")

    def handle_endtag(self, tag):
        self._hidden -= tag in ("head", "style", "title")

    def handle_data(self, data):
        if not self._hidden:
            self.text.append(data)


def _page(html: str) -> _Page:
    page = _Page()
    page.feed(html)
    return page


def _words(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text)


def _md_words(markdown: str) -> list[str]:
    """The MD's words as a reader sees them: an image's alt and a link's target are
    attributes, a numbered item's number the list's own."""
    shown = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", markdown)
    shown = re.sub(r"(?m)^(\s*)\d+[.)] ", r"\1", shown)
    return _words(re.sub(r"\]\([^)]*\)", "]", shown))


def _two_days():
    plan = written_plan()
    first = plan.days[0].model_copy(update={"end_km": 35.8, "distance_km": 35.8})
    second = plan.days[0].model_copy(
        update={"day": 2, "start_km": 35.8, "distance_km": 28.9, "date": None}
    )
    return plan.model_copy(update={"days": [first, second]})


_PROSE = ReportProse(
    plan_version=1,
    intro="A day to the lake.\nTwo lines, kept apart.",
    decisions=["The castle before lunch.", "The lake last."],
    judgement="1. It arrives.\n2. In daylight.",
    left_out=["The chapel: a steep climb."],
)

SHAPES = {
    "no plan": lambda: report_template(content(None)),
    "one day": lambda: report_template(content(written_plan()), _IMAGES),
    "with prose": lambda: report_template(content(written_plan(), prose=_PROSE), _IMAGES),
    "two days": lambda: report_template(content(_two_days()), _IMAGES),
}


@pytest.mark.parametrize("shape", SHAPES)
def test_the_page_holds_the_mds_words_in_its_order(shape):
    markdown = SHAPES[shape]()

    page = _page(report_html(markdown))

    assert _words("".join(page.text)) == _md_words(markdown)


@pytest.mark.parametrize("shape", SHAPES)
def test_the_mds_tables_are_tables_and_its_images_linked_as_it_links_them(shape):
    markdown = SHAPES[shape]()

    page = _page(report_html(markdown))

    rows = [line for line in markdown.splitlines() if line.startswith("|")]
    separators = [line for line in rows if re.fullmatch(r"\|(\s*:?-+:?\s*\|)+", line)]
    assert sum(tag == "tr" for tag, _ in page.tags) == len(rows) - len(separators)
    assert sum(tag == "table" for tag, _ in page.tags) == len(separators)
    linked = re.findall(r"!\[([^\]]*)\]\(([^)]*)\)", markdown)
    shown = [(a.get("alt"), a.get("src")) for tag, a in page.tags if tag == "img"]
    assert shown == linked


@pytest.mark.parametrize("shape", SHAPES)
def test_nothing_outside_the_page_and_its_folder_is_loaded(shape):
    page = _page(report_html(SHAPES[shape]()))

    tags = {tag for tag, _ in page.tags}
    assert not tags & {"script", "link", "iframe", "object", "embed"}
    assert all(a["src"].startswith("report-v1/") for tag, a in page.tags if "src" in a)
    # A link is a source's address the rider may follow, never a file of the run.
    assert all(
        re.match(r"https?://", a["href"]) for tag, a in page.tags if tag == "a" and "href" in a
    )


def test_a_name_holding_a_tag_reads_as_text_on_the_page_as_in_the_md():
    plan = written_plan()
    plan.days[0].stops[1].name = "Castle <script>alert(1)</script> & <b>Co</b>"
    markdown = report_template(content(plan))

    html = report_html(markdown)

    assert "<script" not in html and "<b>" not in html
    assert "Castle &lt;script&gt;alert(1)&lt;/script&gt; &amp; &lt;b&gt;Co&lt;/b&gt;" in html


def test_raw_html_in_the_md_is_not_passed_through():
    """The converter's own setting, whatever the MD's escaping holds."""
    html = report_html("# A trip\n\n<div onclick='x'>raw</div>\n\nText <img src=x> inline.\n")

    assert "<div" not in html and "<img" not in html and "&lt;div" in html


def test_the_page_is_titled_by_the_reports_first_heading_and_sized_for_a_phone():
    markdown = report_template(content(written_plan()))
    heading = next(line for line in markdown.splitlines() if line.startswith("# "))

    html = report_html(markdown)

    title = re.search(r"<title>(.*)</title>", html).group(1)
    assert _words(title) == _words(heading)
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in html
    assert '<meta charset="utf-8">' in html


def test_the_stylesheet_adjusts_widths_and_rules_the_tables():
    """Decision 3: margins, widths and overflow, and a table's rules as the MD draws them;
    no font or layout of its own."""
    style = re.search(r"<style>(.*)</style>", report_html("# T\n"), re.DOTALL).group(1)

    properties = set(re.findall(r"([a-z-]+)\s*:", style))

    assert properties <= {
        "box-sizing",
        "max-width",
        "margin",
        "padding",
        "height",
        "display",
        "overflow-x",
        "overflow-wrap",
        "border",
        "border-collapse",
    }
    assert re.search(r"th, td \{ border: 1px solid", style)


def test_a_reports_prose_lists_and_line_breaks_stay_lists_and_breaks():
    built = content(written_plan(), prose=_PROSE)

    page = _page(report_html(report_template(built)))

    tags = [tag for tag, _ in page.tags]
    assert "ul" in tags and "ol" in tags and "br" in tags
