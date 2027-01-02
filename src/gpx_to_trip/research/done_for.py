"""What each researched stop's research was done for: the date and the research plan (D-109).

Worked out from the run's newest merge each time, never stored on the stop: a
stop's place is the merge's candidate of the same OSM reference (the
placement's ``place_ref``, the join ``assemble.cite_research`` makes, D-37),
and each finding about it says the dates its brief asked for (``on``) and the
research plan it answered. Not the stop's ``source_ids``: a discovery source
(one Overpass query) is cited by every place it found, so a finding citing it
would be joined to every stop. A finding's brief is current while no later
brief replaced it (``research.merge.replaced_by``, D-71): a later plan of its
day listing none of its places again, or for the other topic, replaces
nothing. A place near a night is
briefed once, in one day's plan, for both days' dates.

A stop with no finding for its day's date is still done for it where the
place's hours are read from a schedule for that date (``hours.claim_for``).

A worker that searched for a place and found nothing returns no finding,
only its unsuccessful searches naming the place (``failed_research``); the
merge keeps findings only. Those searches are research done for the place,
for the dates its brief asked, with nothing found: not research never done
(run 20261221T143734Z: a restaurant a worker searched five times). They count
where no worker has a finding on the place: the prefetch's, which only names
its article, is no worker's (run 20270102T082147Z).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date

from gpx_to_trip.constants.research import PREFETCH
from gpx_to_trip.hours import claim_for
from gpx_to_trip.models.base import place_ref
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.research import MergedCandidates, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.research.merge import replaced_by, standing_version
from gpx_to_trip.types.research import DoneFor


def research_done_for(
    plan: Plan,
    merged: MergedCandidates | None,
    research_plans: Sequence[ResearchPlan],
    results: Sequence[WorkerResult] = (),
    asked: Mapping[tuple[str, int, str | None], Sequence[date]] | None = None,
) -> list[DoneFor]:
    """One record per ``Plan.researched_stops``, in its order; none researched without a merge.

    ``results`` are the run's worker results, whose unsuccessful searches
    name the places they were for; ``asked`` the dates each brief asked, by
    worker, plan version and place (``research.merge.brief_dates``).
    """
    replaced = replaced_by(sorted(research_plans, key=lambda p: p.version))
    by_ref = {
        place_ref(c.osm_type, c.osm_id): c
        for c in (merged.candidates if merged is not None else [])
        if c.osm_type is not None and c.osm_id is not None
    }
    fruitless: dict[str, list[tuple[str, int]]] = {}
    for result in results:
        if result.research_plan_version is None:
            continue
        for entry in result.failed_research:
            for ref in entry.candidate_refs:
                fruitless.setdefault(ref, []).append((result.worker, result.research_plan_version))
    done = []
    for day, stop, _ in plan.researched_stops():
        ref = stop.placement.place_ref if stop.placement is not None else None
        candidate = by_ref.get(ref) if ref else None
        dates: set = set()
        plans: set[int] = set()
        briefed_again: dict[int, int] = {}
        unnamed = False
        from_schedule = False
        if candidate is not None:
            for finding in candidate.findings:
                dates.update(finding.on)
                if finding.research_plan_version is None:
                    unnamed = True
                else:
                    version = finding.research_plan_version
                    plans.add(version)
                    if (version, finding.worker) in replaced:
                        briefed_again[version] = standing_version(version, finding.worker, replaced)
            if day.date is not None and candidate.claim_on("hours", day.date) is None:
                from_schedule = claim_for(candidate, "hours", day.date) is not None
        findings = candidate.findings if candidate is not None else []
        worked = any(finding.worker != PREFETCH for finding in findings)
        searched = fruitless.get(ref, []) if ref and not worked else []
        for worker, version in searched:
            plans.add(version)
            dates.update((asked or {}).get((worker, version, ref)) or ())
            dates.update((asked or {}).get((worker, version, None)) or ())
            if (version, worker) in replaced:
                briefed_again[version] = standing_version(version, worker, replaced)
        on_the_date = day.date is not None and day.date in dates
        done.append(
            DoneFor(
                dates=sorted(dates),
                on_the_date=on_the_date,
                from_schedule=from_schedule and not on_the_date,
                plans=sorted(plans),
                briefed_again=dict(sorted(briefed_again.items())),
                unnamed_plan=unnamed,
                nothing_found=bool(searched) and not findings,
            )
        )
    return done


def done_counts(done: Sequence[DoneFor]) -> dict[str, int]:
    """How many stops are researched for their date and plan, for another, or not at all."""
    return {
        "this_date_and_plan": sum(d.current for d in done),
        "another_date_or_plan": sum(d.researched and not d.current for d in done),
        "none": sum(not d.researched for d in done),
    }
