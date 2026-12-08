"""Size budgets for documents and modules: a warning per item over, never a failure.

Documents grow by appending corrections — measured from git history on
2026-11-11, docs/specification.md had 2438 lines added against 225 deleted —
and a rule held in prose does not stop that. A failing budget would grow
an exception list that nobody reads, so an item over its budget is reported as
a pytest warning instead, and a threshold is adjusted here once the warnings
have been read over a few sessions — each adjustment a one-line diff (owner,
2026-11-14).

A module over budget asks for a responsibility review, not an automatic split.
"""

from __future__ import annotations

import ast
import re
import warnings
from pathlib import Path

from helpers.paths import REPO_ROOT as ROOT

# One `### R-`/`### D-` entry in a docs/specification/ file. An entry keeps its
# decision, reason, rejected alternatives and detail; over this is a warning to
# remove what another layer already states, not a cut (owner, 2026-11-14).
DECISION_LINES = 70
SLICE_LINES = 1000  # one docs/plan/slice-*.md file
PLAN_ACTIVE_LINES = 120  # PLAN.md § Orientation and § Next action together
MODULE_LINES = 600  # one src/gpx_to_trip/*.py module
HANDLER_LINES = 120  # one top-level function in a src/gpx_to_trip/cli/ module
SLICE_CITATIONS = 1  # other slice files one slice file cites: its predecessor

# The documents that grow, each held at its size when the first consolidation
# started (2026-11-14) and re-measured when a cut starts, so that deleting old
# plan files cannot make a cut look done. Lines are counted one way only:
#   git ls-files -co --exclude-standard '*.md' \
#     | grep -E '^(docs/|\.claude/|[^/]+\.md$)' | xargs wc -l
# and the same over src/gpx_to_trip/*.py for code (2026-11-14: 20,715 lines of
# Markdown, 18,254 of code). A document over its figure grew after the cut; the
# figure is lowered as a cut lands, never raised to silence a warning without a
# reason in the diff.
KEY_DOCUMENT_LINES = {
    # The specification by topic, each file at its size when it was split
    # (2026-11-20, 3,739 lines before).
    "docs/specification/index.md": 436,  # D-92/D-93 from QuickStart (2026-11-20)
    "docs/specification/places.md": 446,
    "docs/specification/request.md": 360,
    "docs/specification/research.md": 774,
    "docs/specification/route.md": 102,
    "docs/specification/runs.md": 194,
    "docs/specification/stages.md": 416,  # D-92/D-93 from QuickStart (2026-11-20)
    "docs/specification/stops.md": 749,
    "docs/specification/tools.md": 212,  # D-92/D-93 from QuickStart; D-92's --example (11-21)
    "docs/specification/validation.md": 260,
    # The procedure by topic, each file at its size when it was split
    # (2026-11-21, 1,198 lines before).
    "docs/trip-planning/procedure/index.md": 226,
    "docs/trip-planning/procedure/places.md": 87,
    "docs/trip-planning/procedure/request.md": 63,  # §10 moved out (2026-11-23)
    "docs/trip-planning/procedure/corrections.md": 37,
    "docs/trip-planning/procedure/research.md": 178,
    "docs/trip-planning/procedure/route.md": 44,
    "docs/trip-planning/procedure/stages.md": 133,
    "docs/trip-planning/procedure/stops.md": 309,
    "docs/trip-planning/procedure/validation.md": 161,
    ".claude/skills/plan-trip/SKILL.md": 717,
    "docs/plan/engineering.md": 1839,
    "docs/development/index.md": 110,
    "docs/development/architecture.md": 153,
    # The testing approach by section, each file at its size when it was split
    # (2026-11-24, 369 lines before).
    "docs/development/testing/index.md": 79,
    "docs/development/testing/assertions.md": 53,
    "docs/development/testing/trial-state.md": 40,
    "docs/development/testing/replay.md": 62,
    "docs/development/testing/research.md": 40,
    "docs/development/testing/fixtures.md": 37,
    "docs/development/testing/assumptions.md": 26,
    "docs/development/testing/layout.md": 76,
    "docs/development/tools.md": 1061,  # generated help included; schema --example (11-21)
    "PLAN.md": 812,
}
# Lines a key document may grow past its measured figure before it warns, the
# same for each (owner, 2026-11-23: a rule moved whole into its decision, as
# A-12's floor into D-14, outgrew its file's figure). The figures stay as
# measured, so a cut is still read against them.
KEY_DOCUMENT_ALLOWANCE = 150


class BudgetWarning(UserWarning):
    """An item over its size budget."""


def _lines(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def decision_overruns(text: str, budget: int = DECISION_LINES) -> list[tuple[str, int]]:
    """Each `### R-n`/`### D-n` entry longer than ``budget`` lines, with its length.

    An entry runs from its heading to the next heading of level 3 or above.
    """
    found: list[tuple[str, int]] = []
    lines = text.splitlines()
    current: str | None = None
    start = 0
    for index, line in enumerate([*lines, "## end"]):
        if line.startswith(("### ", "## ")):
            if current is not None and index - start > budget:
                found.append((current, index - start))
            match = re.match(r"^### ([RD]-\d+[a-z]?) ", line)
            current = match.group(1) if match else None
            start = index
    return found


def section_lines(text: str, heading: str) -> int:
    """Lines of the ``## `` section whose heading starts with ``heading``; 0 if absent."""
    match = re.search(
        rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    return len(match.group(0).splitlines()) if match else 0


def function_overruns(source: str, budget: int = HANDLER_LINES) -> list[tuple[str, int]]:
    """Each top-level function in ``source`` longer than ``budget`` lines."""
    found = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > budget:
                found.append((node.name, length))
    return found


def key_document_overruns(root: Path, budgets: dict[str, int]) -> list[str]:
    """Each key document longer than its figure."""
    messages = []
    for path, budget in budgets.items():
        size = _lines(root / path)
        if size > budget:
            messages.append(f"{path}: {size} lines, budget {budget}")
    return messages


def slice_citations(text: str, own: str) -> set[str]:
    """The other `docs/plan/slice-*.md` files ``text`` cites by path.

    The registers every slice may cite — engineering.md, the future/ files and
    history.md — are not slices, so they are not counted.
    """
    return set(re.findall(r"docs/plan/(slice-[a-z0-9-]+)\.md", text)) - {own}


def overruns() -> list[str]:
    """Every item over its budget, as one message each."""
    messages = key_document_overruns(
        ROOT, {path: lines + KEY_DOCUMENT_ALLOWANCE for path, lines in KEY_DOCUMENT_LINES.items()}
    )
    for path in sorted((ROOT / "docs" / "specification").glob("*.md")):
        name = path.relative_to(ROOT).as_posix()
        for entry, size in decision_overruns(path.read_text(encoding="utf-8")):
            messages.append(f"{name} {entry}: {size} lines, budget {DECISION_LINES}")
    for path in sorted((ROOT / "docs" / "plan").glob("slice-*.md")):
        size = _lines(path)
        if size > SLICE_LINES:
            messages.append(f"{path.relative_to(ROOT)}: {size} lines, budget {SLICE_LINES}")
    for path in sorted((ROOT / "docs" / "plan").glob("slice-*.md")):
        cited = slice_citations(path.read_text(encoding="utf-8"), path.stem)
        if len(cited) > SLICE_CITATIONS:
            messages.append(
                f"{path.relative_to(ROOT)} cites {len(cited)} other slices "
                f"({', '.join(sorted(cited))}), budget {SLICE_CITATIONS}: its predecessor"
            )
    plan = (ROOT / "PLAN.md").read_text(encoding="utf-8")
    active = section_lines(plan, "Orientation") + section_lines(plan, "Next action")
    if active > PLAN_ACTIVE_LINES:
        messages.append(
            f"PLAN.md § Orientation and § Next action: {active} lines, budget {PLAN_ACTIVE_LINES}"
        )
    package = ROOT / "src" / "gpx_to_trip"
    for path in sorted(package.rglob("*.py")):
        size = _lines(path)
        if size > MODULE_LINES:
            messages.append(f"{path.relative_to(ROOT)}: {size} lines, budget {MODULE_LINES}")
        if path.relative_to(package).parts[0] == "cli":
            for name, length in function_overruns(path.read_text(encoding="utf-8")):
                messages.append(
                    f"{path.relative_to(ROOT)} {name}: {length} lines, budget {HANDLER_LINES}"
                )
    return messages


def test_items_over_budget_are_reported_as_warnings() -> None:
    for message in overruns():
        warnings.warn(message, BudgetWarning, stacklevel=1)


def test_an_entry_over_budget_is_found() -> None:
    long_entry = "\n".join(
        [
            "### " + "D-" + "99 — long",
            *["text"] * DECISION_LINES,
            "### " + "D-" + "100 — short",
            "text",
        ]
    )

    assert decision_overruns(long_entry) == [("D-" + "99", DECISION_LINES + 1)]


def test_a_function_over_budget_is_found() -> None:
    body = "\n".join(f"    x{n} = {n}" for n in range(HANDLER_LINES))

    assert function_overruns(f"def handler():\n{body}\n") == [("handler", HANDLER_LINES + 1)]
    assert function_overruns("def handler():\n" + "    x = 1\n" * (HANDLER_LINES - 1)) == []


def test_a_key_document_over_its_figure_is_found(tmp_path) -> None:
    (tmp_path / "doc.md").write_text("line\n" * 5, encoding="utf-8")

    assert key_document_overruns(tmp_path, {"doc.md": 3}) == ["doc.md: 5 lines, budget 3"]
    assert key_document_overruns(tmp_path, {"doc.md": 5}) == []


def test_a_slice_citing_other_slices_is_found() -> None:
    plan = "docs/" + "plan/"  # split so the citation test does not read it as a path
    text = f"see {plan}slice-1.md, {plan}slice-2.md and {plan}engineering.md"

    assert slice_citations(text, "slice-3") == {"slice-1", "slice-2"}
