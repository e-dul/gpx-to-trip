"""What each researched stop's research was done for: the date and the research plan (D-109).

Worked out from the run's newest merge each time, never stored on the stop: a
stop's place is the merge's candidate of the same OSM reference (the
placement's ``place_ref``, the join ``assemble.cite_research`` makes, D-37),
and each finding about it says the dates its brief asked for (``on``) and the
research plan it answered. Not the stop's ``source_ids``: a discovery source
(one Overpass query) is cited by every place it found, so a finding citing it
would be joined to every stop. A day's research plan is current while no later
plan of the same day replaces it (``research_merge.newest_plans``): a place
near a night is briefed once, in one day's plan, for both days' dates.

A stop with no finding for its day's date is still done for it where the
place's hours are read from a schedule for that date (``hours.claim_for``).
"""

from __future__ import annotations

from collections.abc import Sequence

from gpx_to_trip.hours import claim_for
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.research_merge import newest_plans
from gpx_to_trip.types.research import DoneFor


def research_done_for(
    plan: Plan, merged: MergedCandidates | None, research_plans: Sequence[ResearchPlan]
) -> list[DoneFor]:
    """One record per ``Plan.researched_stops``, in its order; none researched without a merge."""
    plan_day = {p.version: p.day for p in research_plans}
    newest = {p.day: p.version for p in newest_plans(research_plans)}
    by_ref = {
        f"{c.osm_type}/{c.osm_id}": c
        for c in (merged.candidates if merged is not None else [])
        if c.osm_type is not None and c.osm_id is not None
    }
    done = []
    for day, stop, _ in plan.researched_stops():
        ref = stop.placement.place_ref if stop.placement is not None else None
        candidate = by_ref.get(ref) if ref else None
        dates: set = set()
        plans: set[int] = set()
        unnamed = False
        from_schedule = False
        if candidate is not None:
            for finding in candidate.findings:
                dates.update(finding.on)
                if finding.research_plan_version is None:
                    unnamed = True
                else:
                    plans.add(finding.research_plan_version)
            if day.date is not None and candidate.claim_on("hours", day.date) is None:
                from_schedule = claim_for(candidate, "hours", day.date) is not None
        on_the_date = day.date is not None and day.date in dates
        done.append(
            DoneFor(
                dates=sorted(dates),
                on_the_date=on_the_date,
                from_schedule=from_schedule and not on_the_date,
                plans=sorted(plans),
                replaced={
                    v: newest[plan_day[v]]
                    for v in sorted(plans)
                    if v in plan_day and newest[plan_day[v]] != v
                },
                unnamed_plan=unnamed,
            )
        )
    return done
