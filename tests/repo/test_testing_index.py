"""The testing approach's index names the one file that holds each section.

A section is cited as `testing § n` from the plan, AGENTS.md and the tests, so
a section can move between files without breaking a citation as long as
docs/development/testing/index.md says where it is. These checks keep that
table and the section files in step, and keep every other file citing a
section by number or by the index, never by a section file's path, as the
procedure's steps are cited.
"""

from __future__ import annotations

import re
from collections import Counter

from helpers.paths import REPO_ROOT as ROOT

DIRECTORY = ROOT / "docs" / "development" / "testing"
INDEX = DIRECTORY / "index.md"
SECTION = re.compile(r"^## (\d+)\. (.+)$", re.MULTILINE)
ROW = re.compile(
    r"^\| §(\d+) \| (.+?) \| (?:here|\[([a-z-]+\.md)\]\([a-z-]+\.md\)) \|$", re.MULTILINE
)


def _sections() -> list[tuple[str, str, str]]:
    """``(number, title, file)`` for every numbered section in the directory."""
    return [
        (number, title.strip(), path.name)
        for path in sorted(DIRECTORY.glob("*.md"))
        for number, title in SECTION.findall(path.read_text(encoding="utf-8"))
    ]


def _index_rows() -> dict[str, tuple[str, str]]:
    return {
        number: (title.strip(), name or INDEX.name)
        for number, title, name in ROW.findall(INDEX.read_text(encoding="utf-8"))
    }


def test_each_section_is_held_by_exactly_one_file():
    counts = Counter(number for number, _, _ in _sections())
    assert not [n for n, c in counts.items() if c > 1]


def test_the_index_lists_every_section_where_it_is_and_nothing_else():
    held = {number: (title, name) for number, title, name in _sections()}
    assert _index_rows() == held


def test_the_index_is_read():
    """The parsers find what is there, so an empty set cannot pass."""
    assert len(_sections()) >= 10


SECTION_PATH = re.compile(r"development/testing/(?!index\.md)[a-z-]+\.md")
SEARCHED = ("src", "docs", ".claude", "tests", "tools", "scripts")
SUFFIXES = {".md", ".py"}
# The size budgets name each file, which is what a budget is for.
EXEMPT = {"tests/repo/test_doc_budget.py", "tests/repo/test_testing_index.py"}


def test_no_document_cites_a_section_file_by_path():
    """A section is cited as `testing § n` or by the index, so moving it breaks nothing."""
    files = list(ROOT.glob("*.md"))
    for directory in SEARCHED:
        files += [
            path
            for path in (ROOT / directory).rglob("*")
            if path.is_file() and path.suffix in SUFFIXES and "__pycache__" not in path.parts
        ]
    found = [
        f"{path.relative_to(ROOT)}: {match}"
        for path in files
        if path.relative_to(ROOT).as_posix() not in EXEMPT
        for match in SECTION_PATH.findall(path.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not found, "Cite the section as testing § n or point at index.md:\n" + "\n".join(found)
