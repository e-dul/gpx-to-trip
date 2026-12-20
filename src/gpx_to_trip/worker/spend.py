"""What a worker's research cost: retrievals per candidate, the floor each was owed, and the spend against the plan's cap (A-17, D-64)."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import Any

from gpx_to_trip.constants.research import CANDIDATE_FLOOR
from gpx_to_trip.models.research import WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan, ResearchTopic
from gpx_to_trip.research.merge import topic_for
from gpx_to_trip.types.result import Issue


def candidate_spend(
    result: WorkerResult,
    topic: ResearchTopic | None,
    carried: Collection[str] = (),
    planned: Sequence[str] | None = None,
) -> dict[str, Any]:
    """What each candidate cost, derived from the records that name it.

    A retrieval is a ``Source`` or a ``failed_research`` entry, and it counts
    for every candidate its ``candidate_refs`` names, so one serving two
    counts for both and the per-candidate figures may sum above the records.
    ``planned`` are the brief's candidates where the result answers one (a
    candidate whose claims were all settled is in the plan and not the
    brief), otherwise the topic's.
    ``carried`` are the ids of records copied in from the run's discovery
    register (D-41): no worker spent anything on them, so they count for no
    one. The candidates are the topic's, in its order, then any the result
    returned beyond them; a candidate at zero carries the reason its
    ``not_researched`` entry gives, or None where it gives none.

    Derived rather than reported beside the records, so the figure cannot
    disagree with them; ``retrievals_spent`` stays the worker's own count,
    since a retrieval that left no record is in neither.
    """
    if planned is None:
        planned = [c.place_ref for c in topic.candidates] if topic is not None else []
    planned = list(planned)
    refs = list(dict.fromkeys([*planned, *(c.ref() for c in result.candidates)]))
    own = [source for source in result.sources if source.id not in carried]
    # A candidate's own entry, not one of its claims never reached.
    reasons = {
        entry.candidate_ref: entry.reason for entry in result.not_researched if entry.claim is None
    }
    rows = []
    for ref in refs:
        sources = [source.id for source in own if ref in source.candidate_refs]
        failed = sum(1 for entry in result.failed_research if ref in entry.candidate_refs)
        rows.append(
            {
                "candidate_ref": ref,
                "planned": ref in planned,
                "retrievals": len(sources) + failed,
                "sources": sources,
                "failed": failed,
                "not_researched": reasons.get(ref),
            }
        )
    return {
        "per_candidate": rows,
        "unattributed": {
            "sources": [source.id for source in own if not source.candidate_refs],
            "failed": sum(1 for entry in result.failed_research if not entry.candidate_refs),
        },
    }


def floor_issues(
    result: WorkerResult,
    topic: ResearchTopic | None,
    planned: Sequence[str] | None = None,
) -> list[Issue]:
    """The floor, the cap and the breadth-first order, read off the result's records.

    Reported rather than refused, as ``worker_over_its_quota`` is: the
    retrievals are spent by the time a result exists. Three things are named:

    - **Below the floor**: a planned candidate at zero with no
      ``not_researched`` reason. With one, the zero is accounted for.
    - **Over the cap**: a candidate given more than the topic's
      ``candidate_cap``.
    - **A rider's candidate at zero**, whatever the reason: the brief put it
      first, and a stop the rider chose resting on discovery alone is what the
      planner has to know before §6.
    - **Not breadth first**: a candidate's second retrieval while a planned
      candidate other than a ``nothing_searchable`` one had none yet. Read from
      the counts only -- a second retrieval anywhere beside a starved
      candidate -- never from ``retrieved_at``, whose time the worker cannot
      know (D-77, D-96).

    A prefetched page is no retrieval: it took the claims it answered off the
    candidate's list, and a candidate still in the brief owes its one (D-80).
    """
    if topic is None:
        return []
    rows = candidate_spend(result, topic, planned=planned)["per_candidate"]
    for row in rows:
        row["reached"] = row["retrievals"]
    planned_rows = [row for row in rows if row["planned"]]
    owed = {
        row["candidate_ref"]
        for row in planned_rows
        if row["not_researched"] != "nothing_searchable"
    }

    below = [
        row["candidate_ref"]
        for row in planned_rows
        if row["reached"] < CANDIDATE_FLOOR and row["not_researched"] is None
    ]
    cap = topic.candidate_cap
    over = (
        [
            {"candidate_ref": row["candidate_ref"], "retrievals": row["retrievals"]}
            for row in rows
            if row["retrievals"] > cap
        ]
        if cap is not None
        else []
    )

    starved = sorted(
        row["candidate_ref"]
        for row in planned_rows
        if row["candidate_ref"] in owed and row["reached"] == 0
    )
    deepened = sorted(row["candidate_ref"] for row in rows if row["reached"] > CANDIDATE_FLOOR)
    # From the counts alone: a worker has no clock, so its `retrieved_at` times
    # are made up and order nothing (D-77, D-96).
    out_of_order: list[dict[str, Any]] = []
    if starved and deepened:
        out_of_order.append({"deepened": deepened, "left_at_zero": starved})

    riders = {c.place_ref for c in topic.candidates if c.selected_by == "rider"}
    rider_unresearched = [
        row["candidate_ref"]
        for row in planned_rows
        if row["candidate_ref"] in riders and row["reached"] == 0
    ]

    issues: list[Issue] = []
    if rider_unresearched:
        issues.append(
            Issue(
                code="worker_rider_candidate_unresearched",
                severity="warning",
                message=(
                    f"{len(rider_unresearched)} candidates the rider asked for got no "
                    f"retrieval: {', '.join(rider_unresearched[:10])}. The brief lists them "
                    "first; a stop resting on one rests on discovery alone, so the day "
                    "carries it as unresearched."
                ),
                detail={"candidates": rider_unresearched[:20]},
            )
        )
    if below:
        issues.append(
            Issue(
                code="worker_candidate_below_floor",
                severity="warning",
                message=(
                    f"{len(below)} candidates of the brief got no retrieval and no reason: "
                    f"{', '.join(below[:10])}. Every candidate gets one, or its "
                    "not_researched entry says the quota ran out or nothing was searchable."
                ),
                detail={"candidates": below[:20], "floor": CANDIDATE_FLOOR},
            )
        )
    if over:
        issues.append(
            Issue(
                code="worker_candidate_over_cap",
                severity="warning",
                message=(
                    f"{len(over)} candidates took more than the topic's cap of {cap}: "
                    + ", ".join(f"{o['candidate_ref']} {o['retrievals']}" for o in over[:10])
                    + ". The retrievals are spent; the cap is what keeps one place from "
                    "taking the quota."
                ),
                detail={"cap": cap, "candidates": over[:20]},
            )
        )
    if out_of_order:
        issues.append(
            Issue(
                code="worker_not_breadth_first",
                severity="warning",
                message=(
                    f"{', '.join(out_of_order[0]['deepened'])} had a second retrieval while "
                    f"{', '.join(out_of_order[0]['left_at_zero'])} "
                    "had none. Every candidate's one comes before any candidate's second."
                ),
                detail=out_of_order[0],
            )
        )
    return issues


def candidate_ref_issues(result: WorkerResult, topic: ResearchTopic | None) -> list[Issue]:
    """A ``candidate_refs`` entry naming no candidate of the topic or the result, refused.

    A dangling ref is a dangling citation the other way round: the spend it
    records lands on no candidate, and D-77's floor could not be
    checked against it.
    """
    known = {c.ref() for c in result.candidates}
    if topic is not None:
        known |= {c.place_ref for c in topic.candidates}
    named = [
        *(ref for source in result.sources for ref in source.candidate_refs),
        *(ref for entry in result.failed_research for ref in entry.candidate_refs),
        *(entry.candidate_ref for entry in result.not_researched),
    ]
    unknown = sorted({ref for ref in named if ref not in known})
    if not unknown:
        return []
    return [
        Issue(
            code="worker_candidate_ref_unknown",
            severity="error",
            message=(
                f"{len(unknown)} candidate refs name no candidate of the brief or the result: "
                f"{', '.join(unknown[:10])}. A ref is '<osm_type>/<osm_id>', or the name of a "
                "returned candidate with no OSM reference."
            ),
            detail={"refs": unknown[:20], "known": sorted(known)[:40]},
        )
    ]


def spend_issues(result: WorkerResult, topic: ResearchTopic | None) -> list[Issue]:
    """What a result's reported spend says against the quota its topic stated.

    Reported rather than refused. The retrievals are already spent by the time
    a result exists, so a quota overrun is a fact about the run and refusing to
    save it would lose the only record of what it cost. A-17 is enforced where
    it can be -- on the distribution, before anything is spent (D-36).

    The retrievals are the worker's own count. The time a result took is
    ``save-worker-result``'s figure, not the worker's, which has no clock, so
    nothing here asks for it.
    """
    issues: list[Issue] = []
    if result.retrievals_spent is None:
        return [
            *issues,
            Issue(
                code="worker_spend_unreported",
                severity="warning",
                message=(
                    f"{result.worker!r} did not report what it spent. Its quota is therefore "
                    "unaccounted for: an unreported spend is unknown, not zero, and "
                    "'neither worker borrowed from the other' cannot be a figure without it."
                ),
                detail={"worker": result.worker},
            ),
        ]
    if topic is None or topic.retrieval_quota is None:
        return issues
    if result.retrievals_spent > topic.retrieval_quota:
        return [
            *issues,
            Issue(
                code="worker_over_its_quota",
                severity="warning",
                message=(
                    f"{result.worker!r} spent {result.retrievals_spent} retrievals against "
                    f"the {topic.retrieval_quota} its topic {topic.name!r} was allocated. The "
                    "result is saved -- the spend already happened -- and the overrun is part "
                    "of what the run cost."
                ),
                detail={
                    "worker": result.worker,
                    "topic": topic.name,
                    "spent": result.retrievals_spent,
                    "quota": topic.retrieval_quota,
                },
            ),
        ]
    return issues


def spend_report(
    results: Sequence[WorkerResult],
    plans: Sequence[ResearchPlan],
    carried: Collection[str] = (),
) -> tuple[list[dict[str, Any]], list[Issue]]:
    """What each topic spent against its quota, and what that leaves of each day's cap.

    Two numbers rather than a sentence: "neither worker borrowed from the
    other" was prose while the spend lived in ``budget_note``, and it is a
    figure once each result reports its own.
    """
    rows: list[dict[str, Any]] = []
    for result in results:
        topic = topic_for(result, plans)
        rows.append(
            {
                "worker": result.worker,
                "topic": topic.name if topic else None,
                "quota": topic.retrieval_quota if topic else None,
                "spent": result.retrievals_spent,
                **candidate_spend(result, topic, carried),
            }
        )

    issues: list[Issue] = []
    unreported = [row["worker"] for row in rows if row["spent"] is None]
    if unreported:
        reported = [row["spent"] for row in rows if row["spent"] is not None]
        issues.append(
            Issue(
                code="research_spend_partly_unreported",
                severity="warning",
                message=(
                    f"{', '.join(sorted(unreported))} reported no spend, so what this run's "
                    "research cost is unknown rather than the sum of the rest."
                ),
                detail={"workers": sorted(unreported), "reported": reported},
            )
        )
    return rows, [*issues, *_cap_reached(results, rows, plans)]


def _cap_reached(
    results: Sequence[WorkerResult],
    rows: Sequence[dict[str, Any]],
    plans: Sequence[ResearchPlan],
) -> list[Issue]:
    """One warning per day whose spend reaches its cap (D-64, D-106).

    A day with a result reporting no spend has an unknown total, so no warning.
    """
    # A day's cap is its first plan's: every later one for the day was filled
    # with what the earlier ones left of it.
    caps: dict[int, int | None] = {}
    for plan in plans:
        caps.setdefault(plan.day, plan.retrieval_cap)
    days = {plan.version: plan.day for plan in plans}
    spent: dict[int, list[dict[str, Any]]] = {}
    for result, row in zip(results, rows, strict=True):
        version = result.research_plan_version
        if version in days:
            spent.setdefault(days[version], []).append(row)

    issues: list[Issue] = []
    for day, topics in sorted(spent.items()):
        cap = caps[day]
        if cap is None or any(row["spent"] is None for row in topics):
            continue
        total = sum(row["spent"] for row in topics)
        if total < cap:
            continue
        issues.append(
            Issue(
                code="research_cap_reached",
                severity="warning",
                message=(
                    f"Day {day}'s research spent {total} of its {cap} retrievals. Reaching "
                    "the cap ends that day's research rather than extending it (D-29), so "
                    "every lead left unsettled stays a lead and the plan has to say research "
                    "stopped because the cap was reached."
                ),
                detail={"day": day, "spent": total, "cap": cap, "topics": topics},
            )
        )
    return issues
