"""Every decision entry has one structure, and what each rests on forms no loop.

An entry is `**Rule.**` (the decision as it stands, in the present tense),
`**Why.**` (its reasons and evidence), `**Rejected.**` where an alternative
was turned down, `**Rests on.**` (the ids the rule needs to hold, or `None.`)
and `**Detail.**` where its application needs cases, figures or vocabularies,
in that order (docs/documentation.md § How a document stays current: a rule
is restated, never appended to). A mention of an id elsewhere in the text is
not a dependency; `Rests on` is, so only it is read as a graph.

Checked on every topic file; the index holds the requirements, statements that
keep their own form.
"""

from __future__ import annotations

import re

import pytest
from helpers.specification import SPECIFICATION_FILES, live_ids, retired

FILES = [path for path in SPECIFICATION_FILES if path.name != "index.md"]

ENTRY = re.compile(r"^### (D-\d+[a-z]?) — .+$", re.MULTILINE)
LABEL = re.compile(r"^\*\*(Rule|Why|Rejected|Rests on|Detail)\.\*\*", re.MULTILINE)
ORDER = ("Rule", "Why", "Rejected", "Rests on", "Detail")
REQUIRED = ("Rule", "Why", "Rests on")
ID = re.compile(r"(?<![A-Za-z0-9_-])([RADL]-\d{2,}[a-z]?)(?![A-Za-z0-9_])")
# The rule as it stands: a few sentences, no history. Calibrated on the
# pilot's files: the longest rule there is 11 lines. "Built" alone is prose (a
# row built from a description); the build record's own forms are matched.
RULE_LINES = 12
_RECORD = r"\bBuilt \(|\bbuilt as\b|\bslice \d"
HISTORY_IN_RULE = re.compile(rf"\b\d+\.\d+\.\d+\b|\bamended\b|{_RECORD}", re.IGNORECASE)
# The build record anywhere in an entry: git holds it.
BUILD_RECORD = re.compile(_RECORD, re.IGNORECASE)


def _entries() -> dict[str, tuple[str, str]]:
    """Entry id to its file's name and its body, the heading left out."""
    found: dict[str, tuple[str, str]] = {}
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        headings = list(ENTRY.finditer(text))
        for heading, following in zip(headings, [*headings[1:], None], strict=True):
            end = following.start() if following else len(text)
            found[heading.group(1)] = (path.name, text[heading.end() : end].strip())
    return found


def _parts(body: str) -> dict[str, str]:
    """Each label's text, from the label to the next."""
    labels = list(LABEL.finditer(body))
    ends = [label.start() for label in labels[1:]] + [len(body)] if labels else []
    return {
        label.group(1): body[label.end() : end].strip()
        for label, end in zip(labels, ends, strict=True)
    }


def _rests_on() -> dict[str, list[str]]:
    return {
        entry: ID.findall(_parts(body).get("Rests on", ""))
        for entry, (_, body) in _entries().items()
    }


ENTRIES = _entries()


def test_the_topic_files_are_read():
    assert len(FILES) == 13
    assert len(ENTRIES) > 100


@pytest.mark.parametrize("entry", sorted(ENTRIES))
def test_an_entry_has_its_labels_once_each_in_order(entry):
    _, body = ENTRIES[entry]
    labels = [label.group(1) for label in LABEL.finditer(body)]
    assert body.startswith("**Rule.**"), f"{entry} starts with something other than its rule"
    assert labels == [name for name in ORDER if name in labels], f"{entry}: {labels}"
    assert not [name for name in REQUIRED if name not in labels], f"{entry}: {labels}"


@pytest.mark.parametrize("entry", sorted(ENTRIES))
def test_a_rule_is_short_and_carries_no_history(entry):
    rule = _parts(ENTRIES[entry][1])["Rule"]
    assert len(rule.splitlines()) <= RULE_LINES, f"{entry}'s rule is over {RULE_LINES} lines"
    assert not HISTORY_IN_RULE.findall(rule), f"{entry}'s rule: {HISTORY_IN_RULE.findall(rule)}"


@pytest.mark.parametrize("entry", sorted(ENTRIES))
def test_an_entry_carries_no_build_record(entry):
    assert not BUILD_RECORD.findall(ENTRIES[entry][1])


@pytest.mark.parametrize("entry", sorted(ENTRIES))
def test_rests_on_names_ids_alone_each_live(entry):
    text = _parts(ENTRIES[entry][1])["Rests on"]
    named = ID.findall(text)
    assert re.fullmatch(r"None\.|(?:[RADL]-\d{2,}[a-z]?(?:, |\.$))+", text), f"{entry}: {text!r}"
    gone = retired()
    assert not [i for i in named if i in gone], f"{entry} rests on a retired id"
    assert not [i for i in named if i not in live_ids()], f"{entry} rests on an unknown id"


def loops(graph: dict[str, list[str]]) -> list[list[str]]:
    """Every loop through the graph's entries, each as the path that closes it."""
    found: list[list[str]] = []

    def visit(entry: str, path: list[str]) -> None:
        for following in graph.get(entry, []):
            if following in path:
                found.append([*path[path.index(following) :], following])
            elif following in graph:
                visit(following, [*path, following])

    for entry in sorted(graph):
        visit(entry, [entry])
    return found


def test_what_an_entry_rests_on_forms_no_loop():
    """A loop, a mutual pair included, is two rules each holding only if the other does."""
    assert not loops(_rests_on())


def test_a_loop_is_found():
    """A mutual pair and a longer loop are found, so a passing loop test is not an empty one."""
    assert loops({"D-01": ["D-02"], "D-02": ["D-01"]})
    assert loops({"D-01": ["D-02"], "D-02": ["D-03", "R-01"], "D-03": ["D-01"]})
    assert not loops({"D-01": ["D-02", "R-01"], "D-02": ["R-01"]})
