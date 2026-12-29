"""Figures of a run and its documents: where it goes, what completes it, what tools fill."""

from __future__ import annotations

DEFAULT_RUNS_DIR = "runs"

# The calls a run cannot be `complete` without, each because the run would
# otherwise be missing something a reader of it needs: the route it was planned
# from, the places it was planned against, the arithmetic of a day, the stops
# resolved against what was found, a plan, the checks over that plan, the
# report the plan is delivered as, and the GPX the rider rides.
#
# Deliberately not every call the procedure walks. Research is bounded and a
# day may legitimately turn on nothing that needs it; `adjust-variant` changes
# nothing where the selected variant needs no change; a run opened with a track
# alone has no request to save. A run that stopped short of any of the above is `abandoned`,
# which is always available and is the honest word for it.
REQUIRED_FOR_COMPLETE: tuple[str, ...] = (
    "inspect-route",
    "find-places-along-route",
    # Even with no stop line to resolve: *nothing to resolve* is then a
    # recorded answer rather than a skipped step (D-55).
    "resolve-stops",
    # Every run, single-day included: a route of one day still has its days'
    # load checked and its variants proposed (D-57).
    "propose-stages",
    # The variant planning continues with is the agent's recorded choice
    # (D-59); a plan built from none has no proposal behind it.
    "select-variant",
    "save-plan",
    "validate-plan",
    "save-report",
    "export-days",
)


# Fields a schedule carries on a stop that are not part of a planned stop.
# ``after_h`` and ``criterion`` are the rule's own working -- where the stop fell
# in riding time, and what placed it -- and the criterion reaches the plan as
# the opening of the stop's note. ``osm_type``/``osm_id`` are how a decided stop
# names the place it was placed against (D-40, D-37); they are the join, not a
# citation, and a plan carrying them would assert a reference no check reads.
SCHEDULE_ONLY_STOP_FIELDS: frozenset[str] = frozenset(
    {"after_h", "criterion", "osm_type", "osm_id", "rule", "prefer"}
)


# The mandatory_stops lines the stop-readings example reads.
EXAMPLE_STOP_LINES = (
    "lunch at Example Castle, an hour",
    "after 30 km a 15-minute break",
    "a snack in Example Village",
    "when the route finishes, 30 min to walk around Example Town",
)

# The fields of a plan ``save-plan`` fills from the run, left out of the draft
# the agent writes: the days and pacing from the selection, the request from
# the record the plan answers, the sources from the run's registers.
PLAN_TOOL_FIELDS = {"version", "created_at", "request", "days", "sources"}


# Where save-local-facts writes a proposal by default: beside `runs/`, in the
# directory a command starts from, never in the package: a proposal is no data
# any run reads (D-101).
DEFAULT_PROPOSALS_DIR = "local-facts-proposals"


# A day's fields whose every entry quotes the rider itself, so the field is
# accounted for by its own entries rather than by a key in 'stated' (D-68).
SELF_QUOTING_FIELDS: tuple[str, ...] = ("spare_time_taken",)


# What the rider handed over rather than decided, so it needs no provenance of
# its own: the trip's name and the track the whole plan is about.
HANDED_OVER_FIELDS: tuple[str, ...] = ("title", "track")
