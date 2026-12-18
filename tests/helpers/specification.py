"""The specification's ids as its index and topic files hold them, for the repository tests.

Live: an ``R-`` or ``D-`` entry's heading in a topic file or the index, an
``A-`` row of the index's § 5, an ``L-`` lesson's heading. Retired: a row of
the index's § 10, with the cell naming what replaced it.
"""

from __future__ import annotations

import re

from helpers.paths import REPO_ROOT as ROOT

SPECIFICATION = ROOT / "docs" / "specification" / "index.md"
SPECIFICATION_FILES = sorted((ROOT / "docs" / "specification").glob("*.md"))
LESSONS = ROOT / "docs" / "trip-planning" / "lessons.md"


def section(text: str, heading: str) -> str:
    """The body of the ``## `` section whose heading starts with ``heading``."""
    match = re.search(
        rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    assert match, f"no section {heading!r}"
    return match.group(1)


def live_ids() -> set[str]:
    spec = SPECIFICATION.read_text(encoding="utf-8")
    ids = {
        identifier
        for path in SPECIFICATION_FILES
        for identifier in re.findall(
            r"^### ([RD]-\d+[a-z]?) —", path.read_text(encoding="utf-8"), re.MULTILINE
        )
    }
    ids |= set(re.findall(r"^\| (A-\d+[a-z]?) \|", section(spec, "5."), re.MULTILINE))
    ids |= set(re.findall(r"^## (L-\d+) —", LESSONS.read_text(encoding="utf-8"), re.MULTILINE))
    return ids


def retired() -> dict[str, str]:
    """Retired id to the cell naming what replaced it."""
    body = section(SPECIFICATION.read_text(encoding="utf-8"), "10.")
    rows = re.findall(r"^\| ([RADL]-\d+[a-z]?) \| [^|]+ \| ([^|]+) \|$", body, re.MULTILINE)
    return {identifier: replaced.strip() for identifier, replaced in rows}
