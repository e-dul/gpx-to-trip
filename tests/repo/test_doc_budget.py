"""Size budgets for documents and modules: a warning per item over, never a failure.

Documents grow by appending corrections — measured from git history on
2026-11-11, docs/specification.md had 2438 lines added against 225 deleted —
and a rule held in prose does not stop that. A failing budget would grow
an exception list that nobody reads, so an item over its budget is reported as
a pytest warning instead, and a threshold is adjusted here once the warnings
have been read over a few sessions — each adjustment a one-line diff (owner,
2026-11-14).

A module over budget asks for a responsibility review, not an automatic split.

The distribution of the sizes is a warning category of its own, filtered out by
default: it is read at a consolidation, with

    uv run pytest tests/repo/test_doc_budget.py -W default::helpers.reported.BudgetDistribution -rw
"""

from __future__ import annotations

import ast
import math
import re
import statistics
import subprocess
import warnings
from pathlib import Path

from helpers.paths import REPO_ROOT as ROOT
from helpers.reported import BudgetDistribution, BudgetWarning

# The lines any one file a glob matches may hold, by directory: a file written
# tomorrow has a limit without an entry of its own, and no figure goes stale
# when a file is cut. A small file growing inside its directory's limit does
# not warn; the distribution below is where that growth shows. The first
# pattern a file matches sets its limit, so a file's own entry goes before its
# directory's.
FILE_LINES = {
    # The planner reads it whole every run; its own limit, not the glob raised
    # for every file under .claude/ (owner, 2026-12-21).
    ".claude/skills/plan-trip/SKILL.md": 1500,
    "docs/specification/*.md": 1000,
    "docs/trip-planning/**/*.md": 350,
    "docs/development/**/*.md": 500,
    "docs/plan/**/*.md": 2000,
    ".claude/**/*.md": 900,
    "*.md": 400,
    "docs/*.md": 400,
    "src/gpx_to_trip/**/*.py": 750,
    "web/server/src/**/*.py": 750,
}

# One `### R-`/`### D-` entry in a docs/specification/ file. An entry keeps its
# decision, reason, rejected alternatives and detail; over this is a warning to
# remove what another layer already states, not a cut (owner, 2026-11-14).
DECISION_LINES = 85
PLAN_ACTIVE_LINES = 125  # PLAN.md § Orientation, read by every session
HANDLER_LINES = 125  # one top-level function in a src/gpx_to_trip/cli/ module
SLICE_CITATIONS = 1  # other slice files one slice file cites: its predecessor


def _lines(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def repository_files() -> set[str]:
    """The paths git would track, so a generated or ignored file has no size."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return set(listed.split("\0")) - {""}


def file_sizes(root: Path, pattern: str, files: set[str] | None = None) -> dict[str, int]:
    """The lines of each file ``pattern`` matches under ``root``, of ``files`` where given."""
    sizes = {}
    for path in sorted(root.glob(pattern)):
        name = path.relative_to(root).as_posix()
        if path.is_file() and (files is None or name in files):
            sizes[name] = _lines(path)
    return sizes


def sizes_by_pattern(
    root: Path, limits: dict[str, int], files: set[str] | None = None
) -> dict[str, dict[str, int]]:
    """Each pattern's files with their lines, a file under the first pattern it matches."""
    claimed: set[str] = set()
    grouped: dict[str, dict[str, int]] = {}
    for pattern in limits:
        sizes = {
            name: size
            for name, size in file_sizes(root, pattern, files).items()
            if name not in claimed
        }
        claimed |= sizes.keys()
        grouped[pattern] = sizes
    return grouped


def file_overruns(root: Path, limits: dict[str, int], files: set[str] | None = None) -> list[str]:
    """Each file longer than the limit of the first glob it matches."""
    return [
        f"{name}: {size} lines, budget {limits[pattern]}"
        for pattern, sizes in sizes_by_pattern(root, limits, files).items()
        for name, size in sizes.items()
        if size > limits[pattern]
    ]


def decision_lengths(text: str) -> list[tuple[str, int]]:
    """Each `### R-n`/`### D-n` entry of ``text`` with its length in lines.

    An entry runs from its heading to the next heading of level 3 or above.
    """
    found: list[tuple[str, int]] = []
    lines = text.splitlines()
    current: str | None = None
    start = 0
    for index, line in enumerate([*lines, "## end"]):
        if line.startswith(("### ", "## ")):
            if current is not None:
                found.append((current, index - start))
            match = re.match(r"^### ([RD]-\d+[a-z]?) ", line)
            current = match.group(1) if match else None
            start = index
    return found


def decision_overruns(text: str, budget: int = DECISION_LINES) -> list[tuple[str, int]]:
    """Each decision entry longer than ``budget`` lines, with its length."""
    return [(entry, size) for entry, size in decision_lengths(text) if size > budget]


def section_lines(text: str, heading: str) -> int:
    """Lines of the ``## `` section whose heading starts with ``heading``; 0 if absent."""
    match = re.search(
        rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    return len(match.group(0).splitlines()) if match else 0


def function_lengths(source: str) -> list[tuple[str, int]]:
    """Each top-level function in ``source`` with its length in lines."""
    return [
        (node.name, (node.end_lineno or node.lineno) - node.lineno + 1)
        for node in ast.parse(source).body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    ]


def function_overruns(source: str, budget: int = HANDLER_LINES) -> list[tuple[str, int]]:
    """Each top-level function in ``source`` longer than ``budget`` lines."""
    return [(name, size) for name, size in function_lengths(source) if size > budget]


def slice_citations(text: str, own: str) -> set[str]:
    """The other `docs/plan/slice-*.md` files ``text`` cites by path.

    The registers every slice may cite — engineering.md, the future/ files and
    history.md — are not slices, so they are not counted.
    """
    return set(re.findall(r"docs/plan/(slice-[a-z0-9-]+)\.md", text)) - {own}


def _decision_files() -> list[Path]:
    return sorted((ROOT / "docs" / "specification").glob("*.md"))


def _cli_files() -> list[Path]:
    return sorted((ROOT / "src" / "gpx_to_trip" / "cli").rglob("*.py"))


def overruns() -> list[str]:
    """Every item over its budget, as one message each."""
    messages = file_overruns(ROOT, FILE_LINES, repository_files())
    for path in _decision_files():
        name = path.relative_to(ROOT).as_posix()
        for entry, size in decision_overruns(path.read_text(encoding="utf-8")):
            messages.append(f"{name} {entry}: {size} lines, budget {DECISION_LINES}")
    for path in sorted((ROOT / "docs" / "plan").glob("slice-*.md")):
        cited = slice_citations(path.read_text(encoding="utf-8"), path.stem)
        if len(cited) > SLICE_CITATIONS:
            messages.append(
                f"{path.relative_to(ROOT)} cites {len(cited)} other slices "
                f"({', '.join(sorted(cited))}), budget {SLICE_CITATIONS}: its predecessor"
            )
    plan = (ROOT / "PLAN.md").read_text(encoding="utf-8")
    active = section_lines(plan, "Orientation")
    if active > PLAN_ACTIVE_LINES:
        messages.append(f"PLAN.md § Orientation: {active} lines, budget {PLAN_ACTIVE_LINES}")
    for path in _cli_files():
        for name, length in function_overruns(path.read_text(encoding="utf-8")):
            messages.append(
                f"{path.relative_to(ROOT)} {name}: {length} lines, budget {HANDLER_LINES}"
            )
    return messages


def distribution_line(kind: str, sizes: dict[str, int], limit: int) -> str:
    """How the items of one kind are spread against their limit, in one line."""
    if not sizes:
        return f"{kind}: none"
    ordered = sorted(sizes.values())
    largest = max(sizes, key=lambda name: sizes[name])
    p90 = ordered[math.ceil(0.9 * len(ordered)) - 1]  # nearest rank
    over = sum(size > limit for size in ordered)
    return (
        f"{kind}: {len(ordered)}, {sum(ordered)} lines, median {statistics.median(ordered):g}, "
        f"p90 {p90}, largest {largest} {sizes[largest]}, {over} over {limit}"
    )


def distribution() -> list[str]:
    """One line per kind that has a size limit."""
    lines = [
        distribution_line(pattern, sizes, FILE_LINES[pattern])
        for pattern, sizes in sizes_by_pattern(ROOT, FILE_LINES, repository_files()).items()
    ]
    entries = {
        entry: size
        for path in _decision_files()
        for entry, size in decision_lengths(path.read_text(encoding="utf-8"))
    }
    handlers = {
        f"{path.relative_to(ROOT)} {name}": size
        for path in _cli_files()
        for name, size in function_lengths(path.read_text(encoding="utf-8"))
    }
    lines.append(distribution_line("specification entries", entries, DECISION_LINES))
    lines.append(distribution_line("cli/ handlers", handlers, HANDLER_LINES))
    return lines


def test_the_size_distribution_is_reported() -> None:
    for line in distribution():
        warnings.warn(line, BudgetDistribution, stacklevel=1)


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


def test_a_file_over_its_globs_limit_is_found(tmp_path) -> None:
    (tmp_path / "docs" / "deep").mkdir(parents=True)
    (tmp_path / "docs" / "deep" / "long.md").write_text("line\n" * 5, encoding="utf-8")
    (tmp_path / "docs" / "short.md").write_text("line\n" * 3, encoding="utf-8")
    (tmp_path / "docs" / "ignored.md").write_text("line\n" * 9, encoding="utf-8")
    tracked = {"docs/deep/long.md", "docs/short.md"}

    assert file_overruns(tmp_path, {"docs/**/*.md": 3}, tracked) == [
        "docs/deep/long.md: 5 lines, budget 3"
    ]
    assert file_overruns(tmp_path, {"docs/**/*.md": 5}, tracked) == []
    assert file_overruns(tmp_path, {"docs/*.md": 2}, tracked) == [
        "docs/short.md: 3 lines, budget 2"
    ]


def test_a_files_own_entry_sets_its_limit_before_its_directorys(tmp_path) -> None:
    (tmp_path / "docs" / "deep").mkdir(parents=True)
    (tmp_path / "docs" / "deep" / "long.md").write_text("line\n" * 5, encoding="utf-8")
    (tmp_path / "docs" / "deep" / "other.md").write_text("line\n" * 4, encoding="utf-8")
    tracked = {"docs/deep/long.md", "docs/deep/other.md"}
    limits = {"docs/deep/long.md": 6, "docs/**/*.md": 3}

    assert file_overruns(tmp_path, limits, tracked) == ["docs/deep/other.md: 4 lines, budget 3"]


def test_the_distribution_of_entry_sizes() -> None:
    text = "\n".join(
        [
            "### " + "D-" + "1 — one",
            "text",
            "### " + "D-" + "2 — two",
            *["text"] * 3,
            "### " + "D-" + "3 — three",
            *["text"] * 9,
            "## after the entries",
            "not counted",
        ]
    )
    sizes = dict(decision_lengths(text))

    assert sorted(sizes.values()) == [2, 4, 10]
    assert distribution_line("entries", sizes, 5) == (
        "entries: 3, 16 lines, median 4, p90 10, largest " + "D-" + "3 10, 1 over 5"
    )


def test_a_slice_citing_other_slices_is_found() -> None:
    plan = "docs/" + "plan/"  # split so the citation test does not read it as a path
    text = f"see {plan}slice-1.md, {plan}slice-2.md and {plan}engineering.md"

    assert slice_citations(text, "slice-3") == {"slice-1", "slice-2"}
