"""Text from the agent and from sources, escaped so Markdown shows it as written.

A report's own text is code's; what it quotes is not: a place's name from
the map, a source's title, a claim's value, the plan's assumptions, the
rider's lines, the agent's prose. Each would be read as markup where it
holds a ``*``, a ``|``, a ``<tag>`` or a ``#`` at a line's start, so the
renderer escapes every such text and words nothing (§9: the output is never
edited or parsed).

The agent's prose is plain text: paragraphs apart by a blank line, a line
opening with ``- `` an item of a list. Nothing else in it is markup.
"""

from __future__ import annotations

import re

# CommonMark lets a backslash escape any ASCII punctuation; these are the
# ones that open markup inside a line (GFM's ``~`` and ``|`` included), and
# an ``&`` only where it starts an entity («Bistro&Food» stays as it is).
_INLINE = re.compile(r"([\\`*_\[\]<>|#~]|&(?=#?\w+;))")

# What opens a block at a line's start once the inline characters are
# escaped: a list item or a setext underline, and a numbered item, whose
# point is escaped (a backslash before a digit is a literal backslash).
_LINE_START = re.compile(r"^(\s*)([-+=])")
_NUMBERED = re.compile(r"^(\s*\d+)([.)])")

_ITEM = re.compile(r"^\s*[-*]\s+")


def inline(text: str) -> str:
    """``text`` on one line, every character that would open markup escaped.

    One line and the pipe escaped, it is also a table cell that ends no row.
    """
    return _INLINE.sub(r"\\\1", " ".join(text.split()))


def prose(text: str) -> list[str]:
    """The agent's ``text`` as Markdown lines: its paragraphs and list items, escaped.

    A paragraph's lines are kept as written, each escaped where it would
    open a block; a list item keeps its marker and loses everything else
    markup would read. Paragraphs are apart by one blank line.
    """
    lines: list[str] = []
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        if lines:
            lines.append("")
        for line in paragraph.splitlines():
            if not line.strip():
                continue
            item = _ITEM.match(line)
            if item:
                lines.append("- " + inline(line[item.end() :]))
            else:
                escaped = _LINE_START.sub(r"\1\\\2", inline(line))
                lines.append(_NUMBERED.sub(r"\1\\\2", escaped))
    return lines
