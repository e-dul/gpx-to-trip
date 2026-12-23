"""Text from the agent and from sources, escaped so Markdown shows it as written.

A report's own text is code's; what it quotes is not: a place's name from
the map, a source's title, a claim's value, the plan's assumptions, the
rider's lines, the agent's prose. Each would be read as markup where it
holds a ``*``, a ``|``, a ``<tag>`` or a ``#`` at a line's start, so the
renderer escapes every such text and words nothing. The report is never
edited after it is written; the rider page converts it as written, so the
escaping holds there too (D-16).

The agent's prose arrives as plain text, its markup taken out on ingest
(``report.prose.plain``); its paragraphs and lists are laid out here from
``report.prose.prose_blocks``.
"""

from __future__ import annotations

import re

from gpx_to_trip.report.prose import prose_blocks

# CommonMark lets a backslash escape any ASCII punctuation; these are the
# ones that open markup inside a line (GFM's ``~`` and ``|`` included), and
# an ``&`` only where it starts an entity («Bistro&Food» stays as it is).
_INLINE = re.compile(r"([\\`*_\[\]<>|#~]|&(?=#?\w+;))")

# What opens a block at a line's start once the inline characters are
# escaped: a list item or a setext underline, and a numbered item, whose
# point is escaped (a backslash before a digit is a literal backslash).
_LINE_START = re.compile(r"^(\s*)([-+=])")
_NUMBERED = re.compile(r"^(\s*\d+)([.)])")


def inline(text: str) -> str:
    """``text`` on one line, every character that would open markup escaped.

    One line and the pipe escaped, it is also a table cell that ends no row.
    """
    return _INLINE.sub(r"\\\1", " ".join(text.split()))


def prose(text: str) -> list[str]:
    """The agent's ``text`` as Markdown lines: its paragraphs and lists, escaped.

    The structure is ``report.prose.prose_blocks``'. A paragraph's lines are
    kept apart by a hard break (a trailing backslash), each escaped where it
    would open a block; a list's items are escaped whole. Blocks are apart
    by one blank line.
    """
    lines: list[str] = []
    for block in prose_blocks(text):
        if lines:
            lines.append("")
        if block.kind == "bullets":
            lines += [f"- {inline(item)}" for item in block.lines]
        elif block.kind == "numbered":
            lines += [f"{block.start + n}. {inline(item)}" for n, item in enumerate(block.lines)]
        else:
            escaped = [
                _NUMBERED.sub(r"\1\\\2", _LINE_START.sub(r"\1\\\2", inline(line)))
                for line in block.lines
            ]
            lines += [line + "\\" for line in escaped[:-1]] + escaped[-1:]
    return lines
