"""How large and how tied each named specification entry is.

    uv run python scripts/repo/decision_counts.py ID [ID ...] [--dir DIR]

For the trial rule on amending the specification (`.claude/skills/dev/design.md`
§ Design): the same counts taken before a slice amends its entries and again at
its close. An entry is a `### <id> — ` heading in any file of DIR (default
docs/specification/), up to the next heading of level 2 or 3. Per entry:

- **lines**: the entry's lines, its heading included, trailing blanks not;
- **out**: the distinct ids (`R-`, `A-`, `D-`, `L-`) it cites, its own left out;
- **in**: the distinct entries that cite it;
- **dates**: the distinct dates it holds, a decision's or a measurement's;
- **owner**: its `(owner, <date>)` marks, the decisions the owner dated.

The counting is crude on purpose: amendments are not marked alike, so dates
stand in for them. An id with no entry is printed `absent` (an entry a slice
is yet to write).

Exit codes: 0 printed; 1 not run, the reason on stderr.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPECIFICATION = ROOT / "docs" / "specification"

# An id as tests/repo/test_specification_structure.py reads one.
_ID = re.compile(r"(?<![A-Za-z0-9_-])([RADL]-\d{2,}[a-z]?)(?![A-Za-z0-9_])")
_ENTRY = re.compile(r"^### ([RADL]-\d{2,}[a-z]?) — .*$", re.MULTILINE)
_HEADING = re.compile(r"^#{2,3} ", re.MULTILINE)
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_OWNER = re.compile(r"\(owner, \d{4}-\d{2}-\d{2}\)")


@dataclass(frozen=True)
class Counts:
    file: str
    lines: int
    out: int
    into: int
    dates: int
    owner: int


def entries(texts: Mapping[str, str]) -> dict[str, tuple[str, str]]:
    """Entry id to its file's name and its text, heading included."""
    found: dict[str, tuple[str, str]] = {}
    for name, text in texts.items():
        for heading in _ENTRY.finditer(text):
            following = _HEADING.search(text, heading.end())
            end = following.start() if following else len(text)
            found[heading.group(1)] = (name, text[heading.start() : end].rstrip())
    return found


def counts(texts: Mapping[str, str], ids: Iterable[str]) -> dict[str, Counts | None]:
    """Each id's counts, or None where no entry has it."""
    found = entries(texts)
    cited = {entry: set(_ID.findall(body)) - {entry} for entry, (_, body) in found.items()}
    result: dict[str, Counts | None] = {}
    for entry in ids:
        if entry not in found:
            result[entry] = None
            continue
        name, body = found[entry]
        result[entry] = Counts(
            file=name,
            lines=body.count("\n") + 1,
            out=len(cited[entry]),
            into=sum(entry in others for others in cited.values()),
            dates=len(set(_DATE.findall(body))),
            owner=len(_OWNER.findall(body)),
        )
    return result


def table(result: Mapping[str, Counts | None]) -> str:
    rows = [("entry", "file", "lines", "out", "in", "dates", "owner")]
    for entry, item in result.items():
        if item is None:
            rows.append((entry, "absent", "", "", "", "", ""))
        else:
            rows.append(
                (entry, item.file)
                + tuple(str(n) for n in (item.lines, item.out, item.into, item.dates, item.owner))
            )
    present = [item for item in result.values() if item is not None]
    if len(present) > 1:
        sums = [
            sum(getattr(item, f) for item in present)
            for f in ("lines", "out", "into", "dates", "owner")
        ]
        rows.append(("total", f"{len(present)} entries", *(str(n) for n in sums)))
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    return "\n".join(
        "  ".join(
            cell.ljust(w) if i < 2 else cell.rjust(w)
            for i, (cell, w) in enumerate(zip(row, widths, strict=True))
        ).rstrip()
        for row in rows
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ids", nargs="+", metavar="ID")
    parser.add_argument("--dir", type=Path, default=SPECIFICATION)
    args = parser.parse_args(argv)
    files = sorted(args.dir.glob("*.md"))
    if not files:
        print(f"no specification files in {args.dir}", file=sys.stderr)
        return 1
    texts = {path.name: path.read_text(encoding="utf-8") for path in files}
    print(table(counts(texts, args.ids)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
