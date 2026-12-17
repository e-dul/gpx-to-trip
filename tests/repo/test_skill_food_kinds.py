"""The stop kinds SKILL.md says count as food are the ones the floor counts.

The skill tells the planner which of a day's shown stops are its breaks by
their `kind`, so a rider hears the stops behind a rest shortfall (D-14). The
split is the code's; a kind added to it and not to the skill would have the
planner call a food stop a break.
"""

from __future__ import annotations

import re

from helpers.paths import REPO_ROOT as ROOT

from gpx_to_trip.stops.plan import _FOOD_KINDS

SKILL = ROOT / ".claude" / "skills" / "plan-trip" / "SKILL.md"


def test_the_skill_names_the_food_kinds_the_floor_counts() -> None:
    text = " ".join(SKILL.read_text(encoding="utf-8").split())
    match = re.search(r"as D-14 splits them: (.*?) are food", text)

    assert match, "SKILL.md no longer says which stop kinds count as food"
    assert set(re.findall(r"`([a-z_]+)`", match.group(1))) == set(_FOOD_KINDS)
