"""The specification's index names the one file that holds each decision.

A decision is cited by its bare id from code, tests and documents
(docs/development/index.md § Conventions), so moving an entry between topic files
breaks no citation as long as the index says where it now is. These checks
keep docs/specification/index.md § 9 and the topic files in step; that every
cited id exists at all is tests/repo/test_documentation.py's.
"""

from __future__ import annotations

import re
from collections import Counter

from helpers.paths import REPO_ROOT as ROOT

DIRECTORY = ROOT / "docs" / "specification"
INDEX = DIRECTORY / "index.md"
ENTRY = re.compile(r"^### (D-\d+[a-z]?) — (.+)$", re.MULTILINE)


def _topic_entries() -> list[tuple[str, str, str]]:
    """``(id, title, file)`` for every decision heading in a topic file."""
    return [
        (identifier, title.strip(), path.name)
        for path in sorted(DIRECTORY.glob("*.md"))
        if path != INDEX
        for identifier, title in ENTRY.findall(path.read_text(encoding="utf-8"))
    ]


def _index_rows() -> dict[str, tuple[str, str]]:
    text = INDEX.read_text(encoding="utf-8")
    rows = re.findall(
        r"^\| (D-\d+[a-z]?) \| (.+?) \| \[([a-z-]+\.md)\]\([a-z-]+\.md\) \|$", text, re.MULTILINE
    )
    return {identifier: (title.strip(), name) for identifier, title, name in rows}


def test_each_decision_is_held_by_exactly_one_topic_file():
    counts = Counter(identifier for identifier, _, _ in _topic_entries())
    assert not [i for i, n in counts.items() if n > 1]


def test_the_index_holds_no_decision_itself():
    assert not ENTRY.findall(INDEX.read_text(encoding="utf-8"))


def test_the_index_lists_every_decision_where_it_is_and_nothing_else():
    held = {identifier: (title, name) for identifier, title, name in _topic_entries()}
    assert _index_rows() == held


def test_the_index_is_read():
    """The parsers find what is there, so an empty set cannot pass."""
    assert len(_topic_entries()) > 90
