"""The workers' results merged onto the run's places: one candidate a place, its claims settled, what the merge could not settle reported, and what the run has researched and left unanswered."""

from __future__ import annotations

import datetime as dt
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.research import DATED_CLAIMS
from gpx_to_trip.models.base import MAX_LINE_CHARS
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.research import (
    Candidate,
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    OpenPlan,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchPlan, ResearchTopic
from gpx_to_trip.research_plan_review import label_for, place_reference
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.research import Merge, PrefetchAnswer, Researched
from gpx_to_trip.types.result import Issue
from gpx_to_trip.utils.text import extend_distinct, fold

__all__ = [
    "claim_counts",
    "claim_issues",
    "current_topics",
    "merge_claims",
    "merge_counts",
    "merge_worker_results",
    "open_plans",
    "prefetch_answers",
    "researched",
    "results_not_merged",
    "topic_for",
    "unanswered_topics",
    "unknown_references",
]


def current_topics(plans: Sequence[ResearchPlan]) -> list[tuple[ResearchPlan, ResearchTopic]]:
    """Each topic still owed an answer: the newest brief of each worker on each day (D-71).

    A plan's topic is superseded only by a later plan of the same day that
    briefs the same worker again, since only that brief withdraws it (D-64:
    a result for the replaced brief is refused). A plan for the other topic
    supersedes nothing: the skill writes one topic per plan, so reading the
    newest plan of the day would drop the topic the earlier plan held. In day
    order, then by plan version.
    """
    newest: dict[tuple[int, str], tuple[ResearchPlan, ResearchTopic]] = {}
    for plan in plans:
        for topic in plan.topics:
            held = newest.get((plan.day, topic.worker))
            if held is None or (plan.version or 0) >= (held[0].version or 0):
                newest[(plan.day, topic.worker)] = (plan, topic)
    return sorted(newest.values(), key=lambda pair: (pair[0].day, pair[0].version or 0))


def unanswered_topics(
    results: Sequence[WorkerResult], plans: Sequence[ResearchPlan]
) -> list[Issue]:
    """The topics still owed an answer that no saved result answers (D-71).

    A result answers a topic when it carries the topic's worker and the plan's
    version, which ``save-worker-result`` stamps. A result from an earlier plan
    by the same worker does not answer it, however its places overlap: that is
    how a refused pass-2 result went unnoticed in a recorded run, the merge
    joining pass 1's result in its place. Research across plans is still merged
    whole (D-64); only each worker's newest brief of each day has to be answered.

    Unanswered is no saved result, or one recording that no research happened
    (``WorkerResult.answers_topic``), never a fact not found: a result whose
    every claim is ``not_found``, an empty one that spent retrievals and a topic
    not delegated (D-70) each answer it, so what is unavailable never fails.
    No claim's status is read here.
    """
    answered = {(r.worker, r.research_plan_version) for r in results if r.answers_topic()}
    return [
        Issue(
            code="research_topic_unanswered",
            severity="error",
            message=(
                f"The {topic.name} topic of research plan {plan.version} (day {plan.day}) has "
                f"no saved result from {topic.worker} that researched it. Run the worker and "
                "save its result with save-worker-result; a refused result is repaired and "
                "saved again, a worker that searched and found nothing saves an empty result "
                "naming why, with its retrievals_spent."
            ),
            detail={
                "topic": topic.name,
                "worker": topic.worker,
                "research_plan": plan.version,
                "day": plan.day,
            },
        )
        for plan, topic in current_topics(plans)
        if (topic.worker, plan.version) not in answered
    ]


def open_plans(results: Sequence[WorkerResult], plans: Sequence[ResearchPlan]) -> list[OpenPlan]:
    """Each plan with a topic still owed and unanswered, as the store names it.

    The same rule as ``unanswered_topics`` (D-71), grouped by plan: the merge
    joins what is answered and names what is not, so one day's research is
    never held for another day's (D-109).
    """
    topics: dict[int, list[str]] = {}
    days: dict[int, int] = {}
    for issue in unanswered_topics(results, plans):
        version = issue.detail["research_plan"]
        topics.setdefault(version, []).append(issue.detail["topic"])
        days[version] = issue.detail["day"]
    return [
        OpenPlan(research_plan=version, day=days[version], topics=names)
        for version, names in sorted(topics.items())
    ]


def results_not_merged(results: Collection[str], merged: MergedCandidates | None) -> list[str]:
    """The saved results, by file name, the newest merge does not join (D-71).

    Merging again always mends it, so any day's counts: a chained command
    otherwise reads research its newest results never entered.
    """
    joined = {Path(name).name for name in (merged.results if merged else [])}
    return sorted(name for name in results if Path(name).name not in joined)


def researched(merged: MergedCandidates) -> Researched:
    """The references whose findings cite a source, from a merged-candidates file.

    A candidate counts when a worker answered a claim about it citing at
    least one source id; the ids are those claims' (``settled``), never one
    cited beside them, which settled nothing about the place (D-64). Not every candidate in the file: one with no OSM
    reference cannot be joined to a discovered place, and one whose findings
    cite nothing is a claim with no record behind it.

    What a finding *says* is deliberately not read here. "Established something
    about this place" is as far as deterministic code can go -- a worker's note
    that a fort is an unschedulable ruin and one that it opens at nine are both
    findings, and telling them apart is judgement, which is the coordinator's
    (D-28). So this weight says research happened, never that it was
    favourable, and the plan carries the finding beside the stop that took it.
    """
    references: set[tuple[str, int]] = set()
    names: dict[tuple[str, int], str] = {}
    cited: dict[tuple[str, int], list[str]] = {}
    without_a_source: list[str] = []
    for candidate in merged.candidates:
        if candidate.osm_type is None or candidate.osm_id is None:
            continue
        key = (candidate.osm_type, candidate.osm_id)
        if any(finding.settled() for finding in candidate.findings):
            references.add(key)
            names[key] = candidate.name
            cited[key] = sorted({i for finding in candidate.findings for i in finding.settled()})
        elif candidate.findings:
            without_a_source.append(candidate.name)
    return Researched(
        references=frozenset(references),
        names=names,
        without_a_source=sorted(without_a_source),
        source_ids=cited,
    )


def unknown_references(
    result: WorkerResult, by_reference: Mapping[tuple[str, int], Sequence[Place]]
) -> list[str]:
    """References in ``result`` that nothing in the run holds."""
    return sorted(
        {
            f"{candidate.osm_type}/{candidate.osm_id}"
            for candidate in result.candidates
            if candidate.osm_type is not None
            and candidate.osm_id is not None
            and (candidate.osm_type, candidate.osm_id) not in by_reference
        }
    )


def topic_for(result: WorkerResult, plans: Sequence[ResearchPlan]) -> ResearchTopic | None:
    """The topic a result answered, among every research plan of the run (D-64).

    A result ``save-worker-result`` stamped names its plan (D-71), and the join
    is then exact: the worker's topic in that plan. A recorded run
    showed why the stamp is needed -- a place shortlisted in pass 1 and asked
    for again in pass 2 sits in both topics, the candidate join below was
    ambiguous, and pass 2's findings merged with no claims.

    An unstamped result joins by the worker and, where one worker owns topics
    in several plans, the candidates: the topic whose candidate list holds
    every place the result returned. Newest first, so a run with one plan joins
    exactly as before. Ambiguous is None, never a guess.
    """
    if result.research_plan_version is not None:
        stamped = [
            t
            for plan in plans
            if plan.version == result.research_plan_version
            for t in plan.topics
            if t.worker == result.worker
        ]
        return stamped[0] if len(stamped) == 1 else None
    owned = [t for plan in reversed(plans) for t in plan.topics if t.worker == result.worker]
    if len(owned) <= 1:
        return owned[0] if owned else None
    returned = {
        (c.osm_type, c.osm_id) for c in result.candidates if c.osm_type and c.osm_id is not None
    }
    holding = [t for t in owned if returned <= {(c.osm_type, c.osm_id) for c in t.candidates}]
    return holding[0] if returned and len(holding) == 1 else None


def prefetch_answers(prefetches: Sequence[tuple[Prefetch, int | None]]) -> list[PrefetchAnswer]:
    """The claims the research plans' prefetches settled, once per candidate and claim.

    ``identity``, from a Wikipedia summary reached by the place's own tag
    (D-80): the article's title is the value. The newest plan's first.
    """
    seen: set[tuple[str, str]] = set()
    answers: list[PrefetchAnswer] = []
    for prefetch, version in sorted(prefetches, key=lambda p: -(p[1] or 0)):
        for entry in prefetch.fetched:
            if not (entry.ok and entry.answered and entry.source_id):
                continue
            key = (entry.candidate_ref, entry.answered)
            osm_type, _, osm_id = entry.candidate_ref.partition("/")
            if key in seen or not osm_id.isdigit():
                continue
            seen.add(key)
            answers.append(
                PrefetchAnswer(
                    osm_type,
                    int(osm_id),
                    entry.answered,
                    entry.source_id,
                    f"Wikipedia: {entry.title or entry.url}"[:MAX_LINE_CHARS],
                    version,
                    entry.title.strip() if entry.title and entry.title.strip() else None,
                )
            )
    return answers


def merge_worker_results(
    results: Sequence[WorkerResult],
    plans: Sequence[ResearchPlan],
    discovered: Sequence[Place],
    prefetched: Sequence[PrefetchAnswer] = (),
    dates: Mapping[tuple[str, int, str | None], Sequence[dt.date]] | None = None,
) -> Merge:
    """One candidate per OSM reference, with each worker's findings kept apart.

    The merge is where two results become one list, so it is also where a
    worker's spelling stops: a merged candidate's name, categories and position
    come from the places artifact. What each worker was asked is attributed
    from the research plan's topics, joined to the result by the worker's own
    name -- the same join ``save-worker-result`` uses for the result's path.

    A candidate no worker could identify is kept rather than dropped. It is the
    deliberate path for something discovery never positioned, and dropping it
    would lose a finding the run paid for.

    ``prefetched`` are the claims the plans' prefetches settled (``identity``
    from the place's own tag, rule 4): a finding of the prefetch's where no
    worker answered the claim, so a candidate the prefetch alone settled has a
    merged entry with no worker result. A worker's answer stands over it: two
    wordings of one identity are no contradiction. The article's title names
    the candidate either way (``name_from: prefetch``), discovery's name kept
    in ``osm_name``: the title is code's, the worker's answer is about the place.

    ``dates`` are the dates each brief asked, by its worker, plan version and
    candidate ref, None for the brief's own: a finding carries its candidate's,
    else its brief's (``on``), and its dated claims are merged with the other
    findings for the same date only (D-109).
    """
    by_reference = place_reference(discovered)

    merged: dict[tuple[str, int], MergedCandidate] = {}
    unidentified: list[MergedCandidate] = []
    issues: list[Issue] = []
    missing: list[str] = []
    workers_without_topic: list[str] = []

    for result in results:
        topic = topic_for(result, plans)
        if plans and topic is None:
            workers_without_topic.append(result.worker)
        for candidate in result.candidates:
            finding = CandidateFinding(
                worker=result.worker,
                task=result.task,
                topic=topic.name if topic else None,
                research_plan_version=result.research_plan_version,
                asked=list(topic.claims) if topic else [],
                claims=dict(candidate.claims),
                name_as_returned=(
                    candidate.name_as_returned
                    if candidate.name_as_returned is not None
                    else candidate.name
                ),
                kind=candidate.kind,
                source_ids=list(candidate.source_ids),
                notes=candidate.notes,
                uncertainty=candidate.uncertainty,
                on=sorted(_asked_on(dates or {}, result, candidate)),
                schedule_applies_to=_schedule_periods(result, candidate),
            )
            if candidate.osm_type is None or candidate.osm_id is None:
                unidentified.append(
                    MergedCandidate(
                        name=candidate.name,
                        name_from="worker",
                        source_ids=finding.cited(),
                        findings=[finding],
                        **merged_by_date([finding]),
                    )
                )
                continue

            key = (candidate.osm_type, candidate.osm_id)
            found = by_reference.get(key)
            if not found:
                missing.append(f"{result.worker}: {candidate.osm_type}/{candidate.osm_id}")
                continue

            existing = merged.get(key)
            if existing is None:
                merged[key] = _merged_from(candidate.osm_type, candidate.osm_id, found, finding)
            else:
                findings = _newest_first([*existing.findings, finding])
                merged[key] = existing.model_copy(
                    update={
                        "source_ids": extend_distinct(existing.source_ids, finding.cited()),
                        "findings": findings,
                        **merged_by_date(findings),
                    }
                )

    for answer in prefetched:
        key = (answer.osm_type, answer.osm_id)
        found = by_reference.get(key)
        existing = merged.get(key)
        if not found or (existing is not None and answer.claim in existing.claims):
            continue
        finding = _prefetch_finding(answer, found, plans)
        if existing is None:
            merged[key] = _merged_from(answer.osm_type, answer.osm_id, found, finding)
        else:
            findings = [*existing.findings, finding]
            merged[key] = existing.model_copy(
                update={
                    "source_ids": extend_distinct(existing.source_ids, finding.cited()),
                    "findings": findings,
                    **merged_by_date(findings),
                }
            )

    for answer in prefetched:
        key = (answer.osm_type, answer.osm_id)
        existing = merged.get(key)
        if (
            existing is None
            or answer.claim != "identity"
            or answer.title is None
            or existing.name_from == "prefetch"
        ):
            continue
        merged[key] = existing.model_copy(
            update={"name": answer.title, "name_from": "prefetch", "osm_name": existing.name}
        )

    if missing:
        issues.append(
            Issue(
                code="merged_candidate_not_discovered",
                severity="error",
                message=(
                    f"{len(missing)} candidates carry an OSM reference this run never "
                    f"discovered: {', '.join(missing[:10])}. save-worker-result refuses such "
                    "a candidate, so a result holding one was written some other way and the "
                    "merge cannot say what place it means."
                ),
                detail={"candidates": missing[:20], "total": len(missing)},
            )
        )

    ordered = sorted(
        merged.values(), key=lambda candidate: (candidate.at_km or 0.0, candidate.osm_id or 0)
    )
    candidates = [*ordered, *unidentified]

    issues.extend(_merge_issues(candidates, plans, workers_without_topic, unidentified))
    return Merge(candidates=candidates, issues=issues)


def _asked_on(
    dates: Mapping[tuple[str, int, str | None], Sequence[dt.date]],
    result: WorkerResult,
    candidate: Candidate,
) -> Sequence[dt.date]:
    """The dates the brief asked this candidate's dated claims for: its own, else the brief's."""
    version = result.research_plan_version or 0
    own = dates.get((result.worker, version, candidate.ref()))
    return own if own is not None else dates.get((result.worker, version, None), ())


def _schedule_periods(result: WorkerResult, candidate: Candidate) -> list[str]:
    """The stated periods of the sources the candidate's hours schedule cites (D-29, D-109)."""
    hours = candidate.claims.get("hours")
    if hours is None or hours.schedule is None:
        return []
    periods = {s.id: s.applies_to for s in result.sources}
    return [p for i in hours.source_ids if (p := periods.get(i))]


def _prefetch_finding(
    answer: PrefetchAnswer, found: Sequence[Place], plans: Sequence[ResearchPlan]
) -> CandidateFinding:
    """The prefetch's answer as a finding: code's, citing the page it fetched (D-80)."""
    topic = next(
        (
            t
            for plan in reversed(plans)
            if answer.research_plan_version in (None, plan.version)
            for t in plan.topics
            if any((c.osm_type, c.osm_id) == (answer.osm_type, answer.osm_id) for c in t.candidates)
        ),
        None,
    )
    return CandidateFinding(
        worker="prefetch",
        task="prefetch-references",
        topic=topic.name if topic else None,
        research_plan_version=answer.research_plan_version,
        asked=[answer.claim],  # type: ignore[list-item]
        claims={
            answer.claim: ClaimFinding(  # type: ignore[dict-item]
                status="confirmed", source_ids=[answer.source_id], value=answer.value
            )
        },
        name_as_returned=label_for(found),
        source_ids=[answer.source_id],
        notes=(
            "OpenStreetMap links this object to the article, and the article exists: the "
            "place's own tag and a fetch by code, no reading of the page (D-80)."
        ),
    )


def _merged_from(
    osm_type: str, osm_id: int, found: Sequence[Place], finding: CandidateFinding
) -> MergedCandidate:
    """A merged candidate named and positioned by discovery, not by the worker."""
    first = min(found, key=lambda place: place.category)
    return MergedCandidate(
        osm_type=osm_type,
        osm_id=osm_id,
        name=label_for(found),
        name_from="discovery",
        categories=sorted({place.category for place in found}),
        at_km=first.at_km,
        offset_m=first.offset_m,
        source_ids=finding.cited(),
        findings=[finding],
        **merged_by_date([finding]),
    )


def merged_by_date(findings: Sequence[CandidateFinding]) -> dict[str, Any]:
    """The findings' claims merged: the undated ones together, a dated one per date (D-109).

    Findings for different dates are never compared: "open on Saturday" and
    "closed on Sunday" are both true. A finding answers a dated claim for each
    date its brief asked (``on``); one whose brief named no date answers it for
    none, and the claim stays in that finding alone, unknown on every date.
    """
    dates = sorted({date for finding in findings for date in finding.on})
    return {
        "claims": merge_claims(findings, exclude=DATED_CLAIMS),
        "claims_on": {
            date: merged
            for date in dates
            if (
                merged := merge_claims(
                    [finding for finding in findings if date in finding.on], only=DATED_CLAIMS
                )
            )
        },
    }


def _newest_first(findings: Sequence[CandidateFinding]) -> list[CandidateFinding]:
    """The findings with the newest research plan's first, otherwise in the order read.

    Two findings on one claim about one place differ between passes, since two
    topics may not buy one claim (``_claim_issues``), so the newer pass is what
    a reader meets first. A finding with no plan version sorts last.
    """
    return sorted(findings, key=lambda f: -(f.research_plan_version or 0))


# Statuses that say something about the place. ``not_found`` says only that a
# worker found nothing, which is not nothing there, so it gives way to them.
_ASSERTING = ("lead", "confirmed", "contradicted", "not_applicable")


def merge_claims(
    findings: Sequence[CandidateFinding],
    only: Collection[str] | None = None,
    exclude: Collection[str] = (),
) -> dict[str, ClaimFinding]:
    """Each claim the findings answer, merged without picking between them.

    Per claim: ``not_found`` gives way to any status that asserts something.
    Among those, findings agreeing on the value are one claim, at
    ``confirmed`` where one of them confirmed it and ``lead`` otherwise -- a
    lead a later pass confirmed is the staged path, not a disagreement. Any
    other difference, in status or in value, is ``contradicted`` with no
    value: each finding keeps its own, and choosing one would make the plan's
    figure a guess its findings contradict (D-76).
    Every source any finding cites for the claim is carried. ``only`` and
    ``exclude`` narrow the claims merged.
    """
    answered: dict[str, list[ClaimFinding]] = {}
    for finding in findings:
        for claim, found in finding.claims.items():
            if claim in exclude or (only is not None and claim not in only):
                continue
            answered.setdefault(claim, []).append(found)

    merged: dict[str, ClaimFinding] = {}
    for claim, found in answered.items():
        sources: list[str] = []
        for entry in found:
            sources = extend_distinct(sources, entry.source_ids)
        asserting = [entry for entry in found if entry.status in _ASSERTING]
        if not asserting:
            merged[claim] = ClaimFinding(status="not_found", source_ids=sources)
            continue
        statuses = {entry.status for entry in asserting}
        values = {_comparable(entry.value) for entry in asserting}
        if len(values) == 1 and (statuses <= {"lead", "confirmed"} or len(statuses) == 1):
            status = "confirmed" if "confirmed" in statuses else statuses.pop()
            merged[claim] = ClaimFinding(
                status=status, source_ids=sources, value=asserting[0].value
            )
        else:
            merged[claim] = ClaimFinding(status="contradicted", source_ids=sources)
    return merged


def _comparable(value: Any) -> Any:
    """A claim's value in the form two findings are compared in.

    Case, diacritics and spacing are not a disagreement (``utils.text.fold``), and
    the order a worker listed the forms of visit in is not either.
    """
    if isinstance(value, str):
        return fold(value)
    if isinstance(value, list):
        return frozenset(fold(item) for item in value)
    return value


def claim_counts(candidates: Sequence[MergedCandidate]) -> dict[str, dict[str, int]]:
    """Per claim, how many merged candidates stand at each status, ``unasked`` left out.

    What the merge says about its claims in figures, so a lead is reported as
    a lead and not folded into "researched": a reader sees at once how much of
    what was asked came back confirmed. A dated claim counts once per date it
    was merged for.
    """
    counts: dict[str, Counter[str]] = {}
    for candidate in candidates:
        for claim, _, found in candidate.merged_claims():
            counts.setdefault(claim, Counter())[found.status] += 1
    return {claim: dict(sorted(counts[claim].items())) for claim in sorted(counts)}


def _merge_issues(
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
    each one as never reached (``worker_intake``).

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


def merge_counts(candidates: Sequence[MergedCandidate]) -> dict[str, int]:
    """A merge in figures: candidates, findings, those two topics researched, unpositioned."""
    return {
        "candidates": len(candidates),
        "findings": sum(len(c.findings) for c in candidates),
        "researched_by_two_topics": sum(1 for c in candidates if len(c.findings) > 1),
        "unpositioned": sum(1 for c in candidates if c.osm_type is None),
    }
