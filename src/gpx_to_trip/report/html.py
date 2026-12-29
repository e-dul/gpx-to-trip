"""The rider page: the MD report converted to HTML, as written, with a stylesheet of widths and rules.

The report is code's whole and escaped where it quotes (``report.escaping``),
so converting it says what the MD says, word for word (D-16). CommonMark,
which the escaping is written for, with GFM tables; raw HTML is not passed
through, so a name holding a tag reads as text, as in the MD. The page adds
a charset, a viewport for phones, the report's first heading as its title and
a stylesheet that adjusts widths: a side margin and a text width, images
scaled to the width, a wide table scrolled inside the screen; and a table's
rules, which the MD draws with its pipes and the browser would not (owner,
2026-12-23). No script, no
external font or stylesheet; its maps are linked as the MD links them, so the
page is read beside its ``report-v<N>/`` folder.
"""

from __future__ import annotations

from html import escape

from markdown_it import MarkdownIt

_STYLE = """\
body { box-sizing: border-box; max-width: 48rem; margin: 0 auto; padding: 0 1rem; }
img { max-width: 100%; height: auto; }
table { display: block; max-width: 100%; overflow-x: auto; border-collapse: collapse; }
th, td { border: 1px solid #999999; padding: 0.2rem 0.4rem; }
pre { max-width: 100%; overflow-x: auto; }
code, a { overflow-wrap: anywhere; }
"""


def report_html(markdown: str) -> str:
    """The report's MD as a standalone HTML page."""
    parser = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = parser.parse(markdown)
    title = next(
        (
            "".join(child.content for child in tokens[i + 1].children or ())
            for i, token in enumerate(tokens)
            if token.type == "heading_open"
        ),
        "Trip report",
    )
    body = parser.renderer.render(tokens, parser.options, {})
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n<style>\n{_STYLE}</style>\n</head>\n"
        f"<body>\n{body}</body>\n</html>\n"
    )
