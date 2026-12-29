"""Figures about the route: its gaps and stretches, the day counts tried, what a summary reports."""

from __future__ import annotations

# How many day counts are offered, from the smallest a split meets the hard
# limits with (D-57). A first figure: enough to show the trade the next day
# buys, few enough to compare side by side.
MAX_DAY_COUNTS = 4


# How close to the ride's own end a stop may sit and still break up riding.
# The boundary is whether any riding follows, not a distance; this is the
# metre-level slack that makes the question answerable from a plan's own
# figures, since day boundaries snap to recorded track points (D-07).
OFF_RIDE_TOLERANCE_KM = 0.1


# The shortest stretch with no height in the track a report names: a single
# missing point, a few tens of metres, changes no figure a rider reads.
MIN_FLAT_STRETCH_KM = 0.1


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


# A route's climbs (D-110). First figures, read against the recorded routes'
# profiles (2026-12-22); each is here to be tuned against a GPX viewer.
#
# How far a top must stand above its surroundings to end a climb. At 10 m the
# recorded routes' small bumps each made a climb (single-day.gpx: 12 at 10 m,
# 6 at 20 m), and the main climbs were the same at both.
CLIMB_MIN_PROMINENCE_M = 20.0
# Level road: a point where the next CLIMB_LEVEL_WINDOW_KM gains under
# CLIMB_LEVEL_GAIN_M (1%). A climb's start moves past level road.
CLIMB_LEVEL_WINDOW_KM = 1.0
CLIMB_LEVEL_GAIN_M = 10.0
# A climb is cut in two at level road inside it spanning this far: 1 km cut a
# stepped climb into five (multi-day-alt.gpx km 35-45), 2 km into its two steps.
CLIMB_SPLIT_LEVEL_KM = 2.0
# The stretch a climb's steepest grade is measured over.
CLIMB_STEEPEST_WINDOW_M = 500.0
# How many climbs a listing holds by default.
CLIMB_TOP = 10
# How a listing is ordered: ``score`` (gain times the steepest grade), first.
CLIMB_ORDERS = ("score", "route", "gain", "grade")
