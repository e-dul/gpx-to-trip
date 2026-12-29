"""What a merge could not settle or must say: the findings over the merged candidates, and each claim's own."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from gpx_to_trip.constants.research import DATED_CLAIMS
from gpx_to_trip.models.research import MergedCandidate, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan, ResearchTopic
from gpx_to_trip.types.result import Issue


def merge_issues(
    candidates: Sequence[MergedCandidate],
    plans: Sequence[ResearchPlan],
    workers_without_topic: Sequence[str],
    unidentified: Sequence[MergedCandidate],
) -> list[Issue]:
    """What a reader of the merged list has to know about how it was built."""
    issues: list[Issue] = []

    if not plans:
        issues.append(
            Issue(
                code="merged_without_research_plan",
                severity="warning",
                message=(
                    "No research plan was read, so no finding says which claim it answers. "
                    "The findings are still attributable to their worker, which is less "
                    "than the run recorded."
                ),
                detail={},
            )
        )
    elif workers_without_topic:
        issues.append(
            Issue(
                code="merged_worker_without_topic",
                severity="warning",
                message=(
                    f"{', '.join(sorted(set(workers_without_topic)))} owns no topic the "
                    "run's research plans can join it to, so its findings carry no claims. "
                    "Either no plan was written for it, the worker was briefed outside one, "
                    "or it owns topics in several plans and returned no place that tells "
                    "them apart."
                ),
                detail={"workers": sorted(set(workers_without_topic))},
            )
        )

    if unidentified:
        issues.append(
            Issue(
                code="merged_candidate_unpositioned",
                severity="warning",
                message=(
                    f"{len(unidentified)} candidates carry no OSM reference, so each is named "
                    "by the worker that returned it and has no position along the route. "
                    "They are a finding, not a stop a day can be built on."
                ),
                detail={
                    "candidates": [candidate.name for candidate in unidentified][:20],
                    "total": len(unidentified),
                },
            )
        )

    undated = [
        {"candidate": candidate.name, "worker": finding.worker, "claims": sorted(held)}
        for candidate in candidates
        for finding in candidate.findings
        if not finding.on and (held := DATED_CLAIMS & finding.claims.keys())
    ]
    if undated:
        issues.append(
            Issue(
                code="merged_claim_undated",
                severity="warning",
                message=(
                    f"{len(undated)} findings answer a claim that holds on a date with no "
                    f"date, the first {undated[0]['worker']}'s on {undated[0]['candidate']}: "
                    "the brief they answered named none. Their answers stay on the finding "
                    "and are unknown on every date (D-109)."
                ),
                detail={"findings": undated[:20], "total": len(undated)},
            )
        )

    contradicted = [
        {
            "candidate": candidate.name,
            "osm_id": candidate.osm_id,
            "claim": claim,
            **({"date": date.isoformat()} if date else {}),
        }
        for candidate in candidates
        for claim, date, found in candidate.merged_claims()
        if found.status == "contradicted"
    ]
    if contradicted:
        issues.append(
            Issue(
                code="merged_claim_contradicted",
                severity="warning",
                message=(
                    f"{len(contradicted)} claims are contradicted, the first being "
                    f"{contradicted[0]['claim']} on {contradicted[0]['candidate']}: the "
                    "findings disagree, or a worker found the claim does not hold. The merge "
                    "picks neither; each finding keeps its own, newest plan first."
                ),
                detail={"claims": contradicted[:20], "total": len(contradicted)},
            )
        )

    shared = [
        {
            "osm_type": candidate.osm_type,
            "osm_id": candidate.osm_id,
            "name": candidate.name,
            "topics": [finding.topic for finding in candidate.findings],
            "claims": [claim for finding in candidate.findings for claim in finding.asked],
        }
        for candidate in candidates
        if len(candidate.findings) > 1
    ]
    if shared:
        issues.append(
            Issue(
                code="merged_candidate_researched_twice",
                severity="info",
                message=(
                    f"{len(shared)} places were researched by more than one topic and are one "
                    "candidate here, citing every source. The claims each topic answered are "
                    "on its own finding; the research plan is what kept them from overlapping."
                ),
                detail={"candidates": shared[:20], "total": len(shared)},
            )
        )
    return issues


def claim_issues(
    result: WorkerResult,
    topic: ResearchTopic | None,
    asked_per_candidate: Mapping[str, Sequence[str]] | None = None,
    settled_by_prefetch: Mapping[str, set[str]] | None = None,
) -> list[Issue]:
    """What a result's claims say against what its brief or topic asked.

    Reported rather than refused, as the spend is: the research is done by the
    time a result exists. Two things are named. A claim not asked was bought
    outside the plan: saved, and two findings on one claim merge to
    ``contradicted`` where they disagree. A claim asked that a returned
    candidate leaves out, and no ``not_researched`` entry accounts for, reads
    as ``unasked`` downstream; against a brief the intake has already filled
    each one as never reached (``worker.intake``).

    With ``asked_per_candidate`` -- the brief's claims per candidate ref -- a
    candidate is checked against its own list (D-79), and a claim the plan's
    prefetch settled (``settled_by_prefetch``, ``identity`` from the place's
    own tag) is reported apart: the worker read it from the page the brief
    handed over, and its finding stands over the prefetch's in the merge. A
    candidate the brief does not hold is checked against the topic. The bar
    is the intake's: a ``confirmed`` it does not support is saved a ``lead``.
    """
    asked = set(topic.claims) if topic is not None else None
    unreached = {(e.candidate_ref, e.claim) for e in result.not_researched if e.claim}
    not_asked: list[str] = []
    already_settled: list[str] = []
    unreported: list[str] = []
    for candidate in result.candidates:
        label = candidate.ref()
        own = (
            set(asked_per_candidate[candidate.ref()])
            if asked_per_candidate is not None and candidate.ref() in asked_per_candidate
            else asked
        )
        if own is None:
            continue
        prefetched = (settled_by_prefetch or {}).get(candidate.ref(), set())
        not_asked.extend(
            f"{label}: {c}" for c in candidate.claims if c not in own and c not in prefetched
        )
        already_settled.extend(
            f"{label}: {c}" for c in candidate.claims if c not in own and c in prefetched
        )
        unreported.extend(
            f"{label}: {c}"
            for c in sorted(own)
            if c not in candidate.claims and (label, c) not in unreached
        )

    issues: list[Issue] = []
    if not_asked:
        issues.append(
            Issue(
                code="worker_claim_not_asked",
                severity="warning",
                message=(
                    f"{len(not_asked)} claims were answered that the "
                    + ("brief" if asked_per_candidate is not None else "topic")
                    + f" {topic.name if topic else ''!r} did not ask for: "
                    f"{', '.join(not_asked[:10])}. Saved and merged; the retrievals spent "
                    "on them were bought outside the plan."
                ),
                detail={"claims": not_asked[:20], "total": len(not_asked)},
            )
        )
    if already_settled:
        issues.append(
            Issue(
                code="worker_claim_settled",
                severity="warning",
                message=(
                    f"{len(already_settled)} claims were answered that the plan's prefetch "
                    f"had already settled: {', '.join(already_settled[:10])}. Saved, and the "
                    "worker's finding stands over the prefetch's in the merge; the brief did "
                    "not ask them."
                ),
                detail={"claims": already_settled[:20], "total": len(already_settled)},
            )
        )
    if unreported:
        issues.append(
            Issue(
                code="worker_claim_unreported",
                severity="warning",
                message=(
                    f"{len(unreported)} claims the topic asked for carry no status on a "
                    f"candidate the worker returned: {', '.join(unreported[:10])}. Looked "
                    "for and found nothing is not_found; left out, the claim reads as unasked."
                ),
                detail={"claims": unreported[:20], "total": len(unreported)},
            )
        )
    return issues
