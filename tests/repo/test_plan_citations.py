"""Code, tests and runtime documents cite the specification, never the plan.

A slice file is deleted when its slice closes (docs/documentation.md § How a
document stays current), so "slice 8b decision 8" or a path under `docs/plan/`
dies with it, and a schema description carrying one reaches the runtime agent
through `schema --model`. A plan file named without its path is the same
citation. A decision above the code is a `D-` entry and is
cited by its id; a code-level detail is stated in the docstring
(docs/development/index.md § Conventions). The same holds for a plan's internal
numbering: a slice's task, decision or finding number, a review pass, and the
research funnel's steps, which are named, not numbered (D-78).
"""

from __future__ import annotations

import re

from helpers.paths import REPO_ROOT as ROOT

# Every tree the runtime agent reads, and the tests.
SEARCHED = ("src", "tests", ".claude", "docs/trip-planning", "web/server")
SUFFIXES = {".md", ".py", ".json", ".sh", ".toml"}

# Third parties' answers recorded for the replays (D-100): OpenStreetMap's
# data, never written here, holds strings such as «219b-4234» that read as a
# slice task.
RECORDED = "tests/fixtures/recordings/"

# The checks that read docs/plan/ by path, and this file's own patterns.
EXEMPT = {
    "tests/repo/test_doc_budget.py",
    "tests/repo/test_documentation.py",
    "tests/repo/test_plan_citations.py",
    # Development instructions, as CLAUDE.md and AGENTS.md: the runtime agent
    # never loads them, and they name PLAN.md as the reading list does.
    ".claude/skills/dev/SKILL.md",
    ".claude/skills/dev/design.md",
    # The run review writes its findings for the plan's triage.
    ".claude/skills/review-run/SKILL.md",
}

PATTERNS = {
    "a slice": re.compile(r"\b[Ss]lice[- ]?\d"),
    "a plan file": re.compile(r"docs/plan/|\b(?:PLAN|engineering|future|history)\.md\b"),
    "a funnel stage number": re.compile(r"\b[Ss]tages? \d"),
    "a task number": re.compile(r"\btasks? \d"),
    "a decision number": re.compile(r"\bdecisions? \d"),
    "a review finding": re.compile(r"\bP\d+-\d+\b|\b[Pp]ass \d[a-z]-\d"),
    # "7d-6": a slice and its task. Not ``e``, which would read 1e-9 as one.
    "a slice task": re.compile(r"\b\d+[a-df-z]-\d+\b"),
}


def plan_citations(text: str) -> list[tuple[int, str, str]]:
    """Each ``(line, kind, text)`` in ``text`` that cites the plan."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in PATTERNS.items():
            if pattern.search(line):
                found.append((number, kind, line.strip()))
    return found


def _files():
    for tree in SEARCHED:
        for path in sorted((ROOT / tree).rglob("*")):
            if path.suffix not in SUFFIXES or "__pycache__" in path.parts:
                continue
            relative = path.relative_to(ROOT).as_posix()
            if relative not in EXEMPT and not relative.startswith(RECORDED):
                yield relative, path


def test_no_code_test_or_runtime_document_cites_the_plan():
    offenders = [
        f"{relative}:{line} ({kind}): {text}"
        for relative, path in _files()
        for line, kind, text in plan_citations(path.read_text(encoding="utf-8"))
    ]
    assert not offenders, "Cite a D-, R-, A- or L- id instead:\n" + "\n".join(offenders)


def test_a_trip_stage_is_not_a_funnel_stage():
    # A trip's stage is a domain word; only a numbered one is the plan's.
    assert not plan_citations("propose-stages proposes stage variants; a stage day")
    assert plan_citations("what stage 1 cut") == [(1, "a funnel stage number", "what stage 1 cut")]


def test_a_plan_file_is_found_by_its_bare_name():
    for name in ("PLAN.md", "engineering.md", "future.md", "history.md"):
        line = f"without reading the register ({name})."
        assert plan_citations(line) == [(1, "a plan file", line)]
    assert not plan_citations("plans/plan-v1.json, research.md, planning.md")


def test_each_kind_of_plan_citation_is_found():
    lines = [
        "(slice 8b decision 8)",
        "docs/plan/engineering.md § *Daylight*",
        "the deep pass (task 7)",
        "pass 8b-1 P1-13",
        "the run id (7d-6)",
    ]
    kinds = {kind for line in lines for _, kind, _ in plan_citations(line)}
    assert kinds == {
        "a slice",
        "a plan file",
        "a decision number",
        "a task number",
        "a review finding",
        "a slice task",
    }
