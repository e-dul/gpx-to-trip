"""The agent's prose as plain text: markup taken out on ingest, its structure read once.

The agent writes the report's prose (``models.report.ReportProse``) and
tends to write Markdown: ``**bold**``, a ``## heading``, a ``[link](url)``.
The report shows the prose as plain text, escaped like every text it quotes
(``report.escaping``), so markup left in reaches the rider as literal
asterisks and hashes. ``plain`` takes the markup out when ``save-report``
reads the prose, before its caps are checked, and the stored prose is what
the report shows. Only markup goes, never a word: a heading's line stays as
text, a link keeps its text and its address.

What stays is a small fixed structure, the one ``prose_blocks`` reads for
every renderer: paragraphs apart by a blank line, a line break inside one,
and two kinds of list, ``- `` items and ``1.`` items. Headings are not kept:
the report's own sections are the hierarchy, and a capped section needs
none of its own.
"""

from __future__ import annotations

import re

from gpx_to_trip.types.report import ProseBlock

_HEADING = re.compile(r"^#{1,6}\s+(.*?)(?:\s+#+)?$")
_QUOTE = re.compile(r"^>\s?")
_RULE = re.compile(r"^(?:[-*_]\s*){3,}$")
_BULLET = re.compile(r"^[-*+]\s+")
_NUMBERED = re.compile(r"^(\d{1,3})[.)]\s+")

# Inline markup, each kept for its words: an image or link keeps its text
# and address, emphasis and code their text. Single ``*`` and ``_`` count as
# emphasis only around a word, so «snake_case» and «5 * 3» stay as written.
_INLINE = (
    (re.compile(r"!?\[([^\]\n]*)\]\(([^)\s]+)\)"), r"\1 (\2)"),
    (re.compile(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1"), r"\2"),
    (re.compile(r"~~(?=\S)(.+?)(?<=\S)~~"), r"\1"),
    (re.compile(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])"), r"\1"),
    (re.compile(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])"), r"\1"),
    (re.compile(r"`+([^`\n]+?)`+"), r"\1"),
)


def plain(text: str) -> str:
    """``text`` with its markup taken out: paragraphs, line breaks and list items kept.

    Line endings and spacing are made one: no tab, no trailing space, one
    blank line between paragraphs. A list item's marker is ``- `` or
    ``1. ``; a heading's or a quote's marker and a rule line are dropped.
    """
    lines = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = " ".join(raw.replace("\t", " ").split())
        if _RULE.fullmatch(line):
            line = ""
        line = _QUOTE.sub("", line)
        heading = _HEADING.match(line)
        if heading:
            line = heading.group(1)
        line = _BULLET.sub("- ", line)
        line = _NUMBERED.sub(r"\1. ", line)
        for pattern, kept in _INLINE:
            line = pattern.sub(kept, line)
        lines.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def plain_line(text: str) -> str:
    """One line of a list the model holds as lines: plain, on one line, no marker of its own."""
    return _BULLET.sub("", plain(" ".join(text.split())))


def prose_blocks(text: str) -> tuple[ProseBlock, ...]:
    """``text``'s paragraphs and lists, in order: each line of a paragraph kept apart.

    A paragraph holding list items is split where its kind changes, so a
    sentence before a list stays a paragraph of its own.
    """
    blocks: list[ProseBlock] = []
    for paragraph in re.split(r"\n\s*\n", plain(text)):
        kind, lines, start = "paragraph", [], 1
        for line in paragraph.split("\n"):
            if not line:
                continue
            number = _NUMBERED.match(line)
            if _BULLET.match(line):
                this, line = "bullets", _BULLET.sub("", line)
            elif number:
                this, line = "numbered", line[number.end() :]
            else:
                this = "paragraph"
            if this != kind and lines:
                blocks.append(ProseBlock(kind, tuple(lines), start))
                lines = []
            if not lines:
                start = int(number.group(1)) if number else 1
            kind = this
            lines.append(line)
        if lines:
            blocks.append(ProseBlock(kind, tuple(lines), start))
    return tuple(blocks)
