"""Figures and vocabularies of the stops: picks, backups, marks, area options and rule targets."""

from __future__ import annotations

# The sights' first ranks research takes where a ranking names no quota: the
# default budget's sights quota.
DEFAULT_PICKS = 12


# How many backups a stretch between two stops lists, food and supplies
# together, by detour (A-20, D-88). A-18's three options for the
# same reason: a choice, not a search result. A starting figure, fitted on the
# closing run; ``StretchBackups.found`` keeps the count past it.
BACKUPS_PER_STRETCH = 3

BACKUP_CATEGORIES: tuple[str, ...] = ("food", "supplies")

# How many food places a ride's meal lists for the rider to pick from (D-88):
# named first, nearest the meal's kilometre. A starting figure: on 2026-12-21
# the rider picked Stodoła from nine, the 7th of the window's 11 named by
# distance, so the backups' three would have hidden it. The reading's
# ``found`` keeps the count past it.
MEAL_OPTIONS = 10

# How far from a rider's rest stop at a natural place a rest place is still at
# the stop (D-65): a picnic site beside a saddle, not one down the road. The
# Przełęcz Wilcza case held its picnic site at 20 m and its shelter at 31 m.
REST_AT_STOP_M = 100.0


# Two time marks are the same mark within this tolerance, in hours.
MARK_TOLERANCE_H = 1e-9

# A day's breaks or food short of the effort model's figure by this many
# minutes or fewer is not said (D-14a): a rider told 40 against 41 and 30
# against 33 heard a comparison "for your information" that asked nothing.
FLOOR_TOLD_PAST_MIN = 5.0

# The purposes a rule mark serves, and the origins of a stated length (D-90).
RULE_PURPOSES = ("rest", "meal", "resupply")
STATED_ORIGINS = ("rider", "source")


# How many of an area's candidates it names as options, best weight first. The
# count over the stretch is the figure; the options are what a rider or §6
# chooses between, and a list of forty is a search result, not a choice.
AREA_OPTIONS = 3


# Which categories may answer which kind of stop. Planning guidance rather than
# arithmetic, so ``stops.match.match_stops`` takes the mapping as a parameter and
# this is the default. Water is deliberately absent: a four-hundred-metre tap
# presented as a break is worse than the day-level service gap the discovery
# pass already measures.
DEFAULT_STOP_TARGETS: dict[str, tuple[str, ...]] = {
    "rest": ("rest", "food", "supplies", "attraction"),
    "meal": ("food", "supplies"),
}


# The two request fields whose lines §3.1 resolves into stops (D-55).
MANDATORY_STOPS = "mandatory_stops"
LOCKED_DECISIONS = "locked_decisions"
STOP_LINE_FIELDS: tuple[str, ...] = (MANDATORY_STOPS, LOCKED_DECISIONS)
