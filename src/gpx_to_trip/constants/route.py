"""Figures about the route: its gaps and stretches, the day counts tried, what a summary reports."""

from __future__ import annotations

from typing import Literal

# How many day counts are tried, from the hard minimum. A first figure: enough
# to show the trade the next day buys, few enough to compare side by side.
MAX_DAY_COUNTS = 4


# How close to the ride's own end a stop may sit and still break up riding.
# The boundary is whether any riding follows, not a distance; this is the
# metre-level slack that makes the question answerable from a plan's own
# figures, since day boundaries snap to recorded track points (D-07).
OFF_RIDE_TOLERANCE_KM = 0.1


# Consecutive track points further apart than this suggest a recording gap or a
# straight-line jump rather than a surveyed route.
DEFAULT_GAP_THRESHOLD_M = 500.0

# A response carries at most this many items of any one repeated detail. The
# reader is a model with a context budget, and a count plus a sample answers
# "is this track usable?" as well as the full list does (D-02b). Truncation is
# always declared, so a short list is never mistaken for the whole of one.
MAX_REPORTED_ITEMS = 20

# How many profile bins the response itself carries. The full profile is a run
# artifact; this is the shape of it a model can read in one go (D-02d). It is a
# target bin count rather than a cap: an elevation profile is ordered data, so
# truncating it would delete the end of the route rather than shorten a list.
SUMMARY_PROFILE_BINS = 12


# The empty run of kilometres that breaks a service stretch. A village a
# kilometre or two from the next is one stretch to a rider; five kilometres
# with nothing is where "no shop" starts to matter. A starting figure.
STRETCH_BREAK_KM = 5.0


StageStrategy = Literal["preferred", "balanced", "long-first", "short-first"]


STRATEGIES: tuple[StageStrategy, ...] = ("preferred", "balanced", "long-first", "short-first")
