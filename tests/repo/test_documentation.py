"""Every requirement, assumption, decision and lesson id a file cites still exists.

The ids are how one document cites another instead of restating it
(docs/documentation.md). A retired entry is deleted from its section and leaves
a row in docs/specification/index.md § 10, so a citation in an older slice file, a
test or a code comment resolves either to a live entry or to that row. This
test is what makes deleting an entry safe: without it, nothing is ever deleted
for fear of a dangling reference somewhere.
"""

from __future__ import annotations

import re

from helpers.paths import REPO_ROOT as ROOT

SPECIFICATION = ROOT / "docs" / "specification" / "index.md"
SPECIFICATION_FILES = sorted((ROOT / "docs" / "specification").glob("*.md"))
LESSONS = ROOT / "docs" / "trip-planning" / "lessons.md"

# An id is a letter, a hyphen, two or more digits and an optional sub-letter.
# The lookbehind keeps a review's own ids (three letters, a hyphen, digits) and
# slice-local task ids out; the lookahead keeps a longer token out.
CITATION = re.compile(r"(?<![A-Za-z0-9_-])([RADL]-\d{2,}[a-z]?)(?![A-Za-z0-9_])")

SEARCHED = ("src", "tests", "docs", ".claude")
SUFFIXES = {".md", ".py", ".toml", ".json"}


def _section(text: str, heading: str) -> str:
    """The body of the ``## `` section whose heading starts with ``heading``."""
    match = re.search(
        rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    assert match, f"no section {heading!r}"
    return match.group(1)


def _live_ids() -> set[str]:
    spec = SPECIFICATION.read_text(encoding="utf-8")
    ids = {
        identifier
        for path in SPECIFICATION_FILES
        for identifier in re.findall(
            r"^### ([RD]-\d+[a-z]?) —", path.read_text(encoding="utf-8"), re.MULTILINE
        )
    }
    ids |= set(re.findall(r"^\| (A-\d+[a-z]?) \|", _section(spec, "5."), re.MULTILINE))
    ids |= set(re.findall(r"^## (L-\d+) —", LESSONS.read_text(encoding="utf-8"), re.MULTILINE))
    return ids


def _retired() -> dict[str, str]:
    """Retired id to the cell naming what replaced it."""
    body = _section(SPECIFICATION.read_text(encoding="utf-8"), "10.")
    rows = re.findall(r"^\| ([RADL]-\d+[a-z]?) \| [^|]+ \| ([^|]+) \|$", body, re.MULTILINE)
    return {retired: replaced.strip() for retired, replaced in rows}


# Recorded answers of an outside service (D-100): what they hold is that
# service's data, where a road's `ref` reads as an id.
EXTERNAL_DATA = ROOT / "tests" / "fixtures" / "recordings"


def _citations() -> dict[str, set[str]]:
    files = [path for path in ROOT.glob("*.md")]
    for directory in SEARCHED:
        files += [
            path
            for path in (ROOT / directory).rglob("*")
            if path.is_file()
            and path.suffix in SUFFIXES
            and "__pycache__" not in path.parts
            and not (path.suffix == ".json" and path.is_relative_to(EXTERNAL_DATA))
        ]
    cited: dict[str, set[str]] = {}
    for path in files:
        for match in CITATION.finditer(path.read_text(encoding="utf-8", errors="replace")):
            cited.setdefault(match.group(1), set()).add(str(path.relative_to(ROOT)))
    return cited


def test_every_cited_id_is_live_or_retired():
    known = _live_ids() | set(_retired())
    dangling = {
        identifier: sorted(paths)
        for identifier, paths in _citations().items()
        if identifier not in known
    }
    assert not dangling, (
        "Cited ids with no entry and no row in docs/specification/index.md § 10: "
        f"{dangling}. Restore the entry, cite its replacement, or add a retired row."
    )


def test_a_retired_id_is_not_also_live():
    assert not set(_retired()) & _live_ids()


def test_a_retired_id_names_a_live_replacement_where_it_names_one():
    live = _live_ids()
    for retired, replaced in _retired().items():
        for identifier in CITATION.findall(replaced):
            assert identifier in live, f"{retired} is replaced by {identifier}, which is not live"


# The layer documents state the rule as it stands (docs/documentation.md
# § How a document stays current); git is the history. These patterns are a
# retired entry's status or a sentence about what was true before. They do not
# match the domain words: a source record's lowercase `superseded` status, a
# version that `supersedes` another, retrievals `spent`.
LAYERS = (
    "docs/vision.md",
    *(path.relative_to(ROOT).as_posix() for path in SPECIFICATION_FILES),
    *(
        path.relative_to(ROOT).as_posix()
        for path in sorted((ROOT / "docs" / "trip-planning" / "procedure").glob("*.md"))
    ),
    "docs/trip-planning/research-worker.md",
    "docs/development/index.md",
    "docs/development/architecture.md",
    "docs/development/adding-a-tool.md",
    *(
        path.relative_to(ROOT).as_posix()
        for path in sorted((ROOT / "docs" / "development" / "testing").glob("*.md"))
    ),
    "QuickStart.md",
    "docs/development/tools.md",
    ".claude/skills/plan-trip/SKILL.md",
    ".claude/agents/research-sights.md",
    ".claude/agents/research-services.md",
)
HISTORY = re.compile(
    r"\*\*Superseded"
    r"|\|\s*(?:Spent|Overtaken|Superseded|Withdrawn)\b"
    r"|~~"
    r"|\bused to\b|\bformerly\b|\bpreviously\b",
    re.IGNORECASE,
)


def test_a_layer_document_carries_no_retired_rule():
    found = [
        f"{name}:{number}: {line.strip()}"
        for name in LAYERS
        for number, line in enumerate(
            (ROOT / name).read_text(encoding="utf-8").splitlines(), start=1
        )
        if HISTORY.search(line)
    ]
    assert not found, (
        "A layer document describes what used to be true. Rewrite the entry as it "
        "stands, keep a rejected alternative in a line, and retire a dead id in "
        "docs/specification/index.md § 10:\n" + "\n".join(found)
    )


def test_the_index_is_read():
    """The parsers find what is there, so an empty set cannot pass the first test."""
    assert len(_live_ids()) > 50
    assert _retired()


# A plan file cited by path has to exist: a closed slice is deleted and leaves a
# line in docs/plan/history.md (docs/documentation.md § How a document stays
# current), so a path to it is a dangling citation, the same fault as a dead id.
PLAN_FILE = re.compile(r"docs/plan/([a-z0-9-]+\.md)")


def test_every_cited_plan_file_exists() -> None:
    files = [path for path in ROOT.glob("*.md")]
    for directory in SEARCHED:
        files += [
            path
            for path in (ROOT / directory).rglob("*")
            if path.is_file() and path.suffix in SUFFIXES and "__pycache__" not in path.parts
        ]
    missing: dict[str, list[str]] = {}
    for path in files:
        for name in PLAN_FILE.findall(path.read_text(encoding="utf-8")):
            if not (ROOT / "docs" / "plan" / name).exists():
                missing.setdefault(name, []).append(str(path.relative_to(ROOT)))
    assert not missing, (
        f"Plan files cited but not present: {missing}. Point at docs/plan/history.md instead."
    )
