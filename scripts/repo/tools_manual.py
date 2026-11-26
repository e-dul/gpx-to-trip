"""Regenerate the help blocks in docs/development/tools.md from the CLI.

Each command's section in the manual carries a hand-written row -- what it
reads, what it writes, the decisions it implements -- and, between
``<!-- help:NAME -->`` and ``<!-- /help -->``, the command's ``--help`` text.
This script rewrites only those blocks, so the generated part cannot drift from
argparse; ``--check`` exits 1 where a block is stale, and
``tests/repo/test_tools_manual.py`` runs the same comparison.

    uv run python scripts/repo/tools_manual.py            # rewrite the blocks
    uv run python scripts/repo/tools_manual.py --check    # report, write nothing
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "docs" / "development" / "tools.md"
WIDTH = "100"  # argparse wraps to the terminal; fixed so the output is stable
BLOCK = re.compile(r"(<!-- help:([a-z-]+) -->\n).*?(<!-- /help -->)", re.DOTALL)


def command_help() -> dict[str, str]:
    """Each subcommand's ``--help`` text, in registration order."""
    from gpx_to_trip.cli.app import _build_parser

    parser = _build_parser()
    (subparsers,) = (a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    previous = os.environ.get("COLUMNS")
    os.environ["COLUMNS"] = WIDTH
    try:
        return {name: sub.format_help().rstrip() for name, sub in subparsers.choices.items()}
    finally:
        if previous is None:
            del os.environ["COLUMNS"]
        else:
            os.environ["COLUMNS"] = previous


def regenerate(text: str, helps: dict[str, str]) -> str:
    """``text`` with every help block replaced by the command's current help."""

    def block(match: re.Match[str]) -> str:
        name = match.group(2)
        body = helps.get(name, f"(no such command: {name})")
        return f"{match.group(1)}```text\n{body}\n```\n{match.group(3)}"

    return BLOCK.sub(block, text)


def main(argv: list[str]) -> int:
    check = "--check" in argv
    text = MANUAL.read_text(encoding="utf-8")
    new = regenerate(text, command_help())
    if new == text:
        return 0
    if check:
        print(
            f"{MANUAL.relative_to(ROOT)} is stale: run scripts/repo/tools_manual.py",
            file=sys.stderr,
        )
        return 1
    MANUAL.write_text(new, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
