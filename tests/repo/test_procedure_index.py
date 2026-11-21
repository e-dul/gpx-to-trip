"""The procedure's index names the one topic file that holds each step.

A step is cited as `procedure §n` from the skill, the specification and the
agent files, so a step can move between topic files without breaking a
citation as long as docs/trip-planning/procedure/index.md § Procedure says
where it is. These checks keep that table and the topic files in step, and
keep every other file citing a step by number or by the index, never by a
topic file's path, as the specification's decisions are cited by id.
"""

from __future__ import annotations

import re
from collections import Counter

from helpers.paths import REPO_ROOT as ROOT

DIRECTORY = ROOT / "docs" / "trip-planning" / "procedure"
INDEX = DIRECTORY / "index.md"
STEP = re.compile(r"^#{2,3} (\d+(?:\.\d+)?)\.? (.+)$", re.MULTILINE)


def _topic_steps() -> list[tuple[str, str, str]]:
    """``(number, title, file)`` for every step heading in a topic file."""
    return [
        (number, title.strip(), path.name)
        for path in sorted(DIRECTORY.glob("*.md"))
        if path != INDEX
        for number, title in STEP.findall(path.read_text(encoding="utf-8"))
    ]


def _index_rows() -> dict[str, tuple[str, str]]:
    rows = re.findall(
        r"^\| §(\d+(?:\.\d+)?) (.+?) \| \[([a-z-]+\.md)\]\([a-z-]+\.md\) \|$",
        INDEX.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    return {number: (title.strip(), name) for number, title, name in rows}


def test_each_step_is_held_by_exactly_one_topic_file():
    counts = Counter(number for number, _, _ in _topic_steps())
    assert not [n for n, c in counts.items() if c > 1]


def test_the_index_holds_no_step_itself():
    assert not STEP.findall(INDEX.read_text(encoding="utf-8"))


def test_the_index_lists_every_step_where_it_is_and_nothing_else():
    held = {number: (title, name) for number, title, name in _topic_steps()}
    assert _index_rows() == held


def test_the_index_is_read():
    """The parsers find what is there, so an empty set cannot pass."""
    assert len(_topic_steps()) >= 12


SKILL = ROOT / ".claude" / "skills" / "plan-trip" / "SKILL.md"
SKILL_STEP = re.compile(r"^### .+ — §(\d+(?:\.\d+)?)$", re.MULTILINE)
TOPIC_PATH = re.compile(r"trip-planning/procedure/(?!index\.md)[a-z-]+\.md")
# Documents and the package; a test may name a file, as the size budgets do.
SEARCHED = ("src", "docs", ".claude")
SUFFIXES = {".md", ".py"}


def test_each_step_the_skill_cites_is_in_the_step_table():
    cited = SKILL_STEP.findall(SKILL.read_text(encoding="utf-8"))
    assert len(cited) >= 12
    assert set(cited) - set(_index_rows()) == set()


def test_no_document_cites_a_topic_file_by_path():
    """A step is cited as `procedure §n` or by the index, so moving it breaks nothing."""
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
        for match in TOPIC_PATH.findall(path.read_text(encoding="utf-8", errors="replace"))
    ]
    assert not found, "Cite the step as procedure §n or point at index.md:\n" + "\n".join(found)
