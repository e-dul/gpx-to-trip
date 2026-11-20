"""A plan's day from a stage variant's day: the agent's judgement laid over it.

The figures and the stops are the variant's, computed by ``stages`` and placed
by ``stops`` (D-57, D-58), and nothing here recalculates them. What a day gains
on its way into the plan is what no tool decides -- the overnight area named
for the rider, the boundary's reason, assumptions and uncertainties -- and
which of a stop's working fields stay behind (D-59, D-61).

A variant's day is one computation, so there is nothing left to reconcile.

``SCHEDULE_ONLY_STOP_FIELDS`` names what a schedule's stop carries that a
``PlannedStop`` does not -- the rule's own working and the OSM join -- and the
response lists what was left out of which stop: a dropped field is the one
thing an assembly must not do quietly.
"""

from __future__ import annotations

from .models import DayJudgement, DayPlan

# Fields a schedule carries on a stop that are not part of a planned stop.
# ``after_h`` and ``criterion`` are the rule's own working -- where the stop fell
# in riding time, and what placed it -- and the criterion reaches the plan as
# the opening of the stop's note. ``osm_type``/``osm_id`` are how a decided stop
# names the place it was placed against (D-40, D-37); they are the join, not a
# citation, and a plan carrying them would assert a reference no check reads.
SCHEDULE_ONLY_STOP_FIELDS: frozenset[str] = frozenset(
    {"after_h", "criterion", "osm_type", "osm_id", "rule", "prefer"}
)


def judge_variant_day(day: DayPlan, judgement: DayJudgement | None) -> DayPlan:
    """A stage variant's day with the agent's judgement laid over it (D-59).

    The figures and the stops are the variant's and are not touched. What the
    judgement adds is what no tool decides: the date where it differs, an
    overnight area named for the rider in place of the variant's kilometre
    range, the boundary's reason, assumptions, and uncertainties. Uncertainties
    are joined rather than replaced, and a provisional day stays provisional:
    the variant marked it for an unresolved line the judgement cannot settle
    (D-15).
    """
    if judgement is None:
        return day
    # Validated again rather than copied: the joined lists keep the model's bounds.
    return DayPlan.model_validate(
        {
            **day.model_dump(),
            "date": judgement.date or day.date,
            "overnight": judgement.overnight or day.overnight,
            "boundary_reason": judgement.boundary_reason or day.boundary_reason,
            "assumptions": [*day.assumptions, *judgement.assumptions],
            "uncertainties": [
                *day.uncertainties,
                *(u for u in judgement.uncertainties if u not in day.uncertainties),
            ],
            "provisional": day.provisional or judgement.provisional,
        }
    )
