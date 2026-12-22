"""The decision counts: an entry's size, its references out and in, its dates."""

from __future__ import annotations

import importlib.util
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "repo" / "decision_counts.py"
_spec = importlib.util.spec_from_file_location("decision_counts", _SCRIPT)
decision_counts = importlib.util.module_from_spec(_spec)
sys.modules["decision_counts"] = decision_counts
_spec.loader.exec_module(decision_counts)

TEXTS = {
    "stops.md": """## Stops

### D-86 — A stop's detour is time

**Rule.** Its detour counts (owner, 2026-12-01); D-31 goes, per A-18.

**Why.** Measured 2026-11-22. D-31 again.

### D-87 — A weight orders

**Rule.** Then by the smaller detour (D-86).

## Next section

Text citing D-86 outside any entry.
""",
    "request.md": """### D-02e — A short view

**Rule.** Reads D-86 and D-87 (owner, 2026-11-20) (owner, 2026-12-02).
""",
}


def test_each_count_of_an_entry():
    result = decision_counts.counts(TEXTS, ["D-86"])

    assert result["D-86"] == decision_counts.Counts(
        file="stops.md", lines=5, out=2, into=2, dates=2, owner=1
    )


def test_an_entry_ends_at_the_next_section_and_its_own_id_is_not_cited():
    result = decision_counts.counts(TEXTS, ["D-87", "D-02e"])

    assert result["D-87"].lines == 3
    assert result["D-87"].out == 1
    assert result["D-87"].into == 1
    assert result["D-02e"].owner == 2


def test_an_id_with_no_entry_is_absent_and_printed_so():
    result = decision_counts.counts(TEXTS, ["D-86", "climbs"])

    assert result["climbs"] is None
    printed = decision_counts.table(result)
    assert "climbs  absent" in printed
    assert "total" not in printed
