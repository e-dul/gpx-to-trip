"""The rewrite coverage check: what an old text holds that its rewrite lacks."""

from __future__ import annotations

import importlib.util
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "repo" / "rewrite_coverage.py"
_spec = importlib.util.spec_from_file_location("rewrite_coverage", _SCRIPT)
coverage = importlib.util.module_from_spec(_spec)
sys.modules["rewrite_coverage"] = coverage
_spec.loader.exec_module(coverage)

OLD = """### D-09 — Missing elevation

**Flat** (owner, 2026-11-22): «held at the last
known level». A gap of 3 km cost 71 min; `partial_elevation` warns.
Built (0.63.1), per R-07.
"""


def test_a_rewrite_keeping_every_detail_loses_nothing():
    new = """### D-09 — Missing elevation

**Rule.** «held at the last known level» (owner, 2026-11-22); `partial_elevation`
warns. **Why.** A gap of 3 km cost 71 min (R-07). Built (0.63.1).
"""
    assert coverage.lost(OLD, new) == {kind: [] for kind in coverage.KINDS}


def test_each_kind_of_detail_lost_is_named():
    new = "### D-09 — Missing elevation\n\n**Rule.** Flat; A gap of 3 km.\n"

    missing = coverage.lost(OLD, new)

    assert missing["quotes"] == ["«held at the last known level»"]
    assert missing["code"] == ["`partial_elevation`"]
    assert missing["numbers"] == ["0.63.1", "2026-11-22", "71"]
    assert missing["ids"] == ["R-07"]


def test_an_ids_digits_and_a_words_are_no_numbers():
    found = coverage.details("D-09 and A-05a, route-2, v3, 4 km")["numbers"]
    assert found == {"4"}


def test_a_dropped_detail_is_listed_apart_and_not_counted():
    missing = {"numbers": ["0.63.1", "71"]}

    lines, lost_count = coverage.report(missing, {"numbers": 5}, {"0.63.1": "build history"})

    assert lost_count == 1
    assert "  lost: 71" in lines
    assert "  dropped: 0.63.1 -- build history" in lines
