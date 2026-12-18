"""What a rewritten document's old text holds that the new text lacks.

    uv run python scripts/repo/rewrite_coverage.py FILE [FILE ...] [--ref REF]
        [--dropped JSON]

For a document rewritten into a new structure, which must keep every detail
(docs/documentation.md § How a document stays current): each FILE as it stands
at REF (default `HEAD`) against the working tree's FILEs together, so a detail
moved from one of them to another is kept. What is compared, the details a
rewrite loses unseen:

- **quotes**: a `«…»` quote and a `"…"` one on one line;
- **code**: a `` `…` `` span;
- **numbers**: a date, a figure, a version, a section number;
- **ids**: an `R-`, `A-`, `D-` or `L-` id.

Whitespace is folded on both sides, so a rewrapped line is the same text. A
detail is kept where the new text holds it anywhere, so the check says nothing
lost, not that each detail stayed in its place. `--dropped` names a JSON
object from a detail, as printed, to why it was dropped: listed apart, and not
counted as lost.

Exit codes: 0 nothing lost but the dropped; 3 a detail lost; 1 not run, the
reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# An id as tests/repo/test_documentation.py cites one.
_ID = re.compile(r"(?<![A-Za-z0-9_-])([RADL]-\d{2,}[a-z]?)(?![A-Za-z0-9_])")
_GUILLEMETS = re.compile(r"«[^»]+»")
_QUOTED = re.compile(r'"[^"\n]{3,200}"')
_CODE = re.compile(r"`[^`\n]+`")
# A date first, whole; then a figure, a version or a section number, never the
# digits of an id (after a hyphen) or of a word.
_NUMBER = re.compile(r"\d{4}-\d{2}-\d{2}|(?<![\w.\-])\d+(?:[.,:]\d+)*(?![\w])")

KINDS = ("quotes", "code", "numbers", "ids")


def fold(text: str) -> str:
    """Whitespace folded to single spaces: a rewrapped line is the same text."""
    return re.sub(r"\s+", " ", text)


def details(text: str) -> dict[str, set[str]]:
    """Each kind's details in ``text``, folded."""
    folded = fold(text)
    return {
        "quotes": set(_GUILLEMETS.findall(folded)) | set(_QUOTED.findall(folded)),
        "code": set(_CODE.findall(folded)),
        "numbers": set(_NUMBER.findall(folded)),
        "ids": set(_ID.findall(folded)),
    }


def lost(old: str, new: str) -> dict[str, list[str]]:
    """Each kind's details of ``old`` that ``new`` does not hold."""
    folded = fold(new)
    held = details(new)
    missing: dict[str, list[str]] = {}
    for kind, found in details(old).items():
        if kind in ("numbers", "ids"):
            gone = found - held[kind]
        else:
            gone = {detail for detail in found if detail not in folded}
        missing[kind] = sorted(gone)
    return missing


def report(
    missing: Mapping[str, Iterable[str]], counted: Mapping[str, int], dropped: Mapping[str, str]
) -> tuple[list[str], int]:
    """The report's lines, and how many details are lost beyond the dropped."""
    lines: list[str] = []
    lost_count = 0
    for kind in KINDS:
        gone = list(missing.get(kind, ()))
        kept_apart = [d for d in gone if d in dropped]
        really = [d for d in gone if d not in dropped]
        lost_count += len(really)
        lines.append(
            f"{kind}: {counted.get(kind, 0)} in the old text, {len(really)} lost, "
            f"{len(kept_apart)} dropped"
        )
        lines += [f"  lost: {detail}" for detail in really]
        lines += [f"  dropped: {detail} -- {dropped[detail]}" for detail in kept_apart]
    return lines, lost_count


def _old_text(path: str, ref: str) -> str:
    shown = subprocess.run(
        ["git", "show", f"{ref}:{path}"], check=False, cwd=ROOT, capture_output=True, text=True
    )
    if shown.returncode != 0:
        raise SystemExit(f"{path} is not in {ref}: {shown.stderr.strip()}")
    return shown.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="paths from the repository root")
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--dropped", help="JSON object: detail, as printed, to its reason")
    args = parser.parse_args(argv)
    try:
        old = "\n".join(_old_text(path, args.ref) for path in args.files)
        new = "\n".join((ROOT / path).read_text(encoding="utf-8") for path in args.files)
        dropped = json.loads(Path(args.dropped).read_text(encoding="utf-8")) if args.dropped else {}
    except (SystemExit, OSError, json.JSONDecodeError) as exc:
        print(exc, file=sys.stderr)
        return 1
    counted = {kind: len(found) for kind, found in details(old).items()}
    lines, lost_count = report(lost(old, new), counted, dropped)
    print(f"{', '.join(args.files)} at {args.ref} against the working tree")
    print("\n".join(lines))
    return 3 if lost_count else 0


if __name__ == "__main__":
    sys.exit(main())
