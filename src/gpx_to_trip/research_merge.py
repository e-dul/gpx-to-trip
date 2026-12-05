"""The workers' results merged onto the run's places: one candidate a place, its claims settled, what the merge could not settle reported, and what the run has researched and left unanswered."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import places
from .models.base import MAX_LINE_CHARS
from .models.prefetch import Prefetch
from .models.research import (
    CLAIMS,
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    ResearchPlan,
    ResearchTopic,
    WorkerResult,
)
from .models.sources import Source
from .research_plan_review import label_for, place_reference
from .result import Issue
from .text import fold
from .weights import CANDIDATE_WEIGHTS

__all__ = [
    "Merge",
    "PrefetchAnswer",
    "Researched",
    "claim_counts",
    "claim_issues",
    "merge_claims",
    "merge_counts",
    "merge_worker_results",
    "newest_plans",
    "prefetch_answers",
    "researched",
    "topic_for",
    "unanswered_topics",
    "unknown_references",
]


@dataclass(frozen=True)
class Researched:
    """Which places a run's research settled something about, and which it did not.

    The weight component is keyed on the OSM reference alone, for the reason
    the merge is (D-37). ``without_a_source`` is kept because it is the
    interesting negative: a finding that cites nothing established nothing a
    reader can check (D-17, D-29), so it earns no weight, and a run where that
    is most of the findings should be able to see it rather than wonder why
    research changed no ordering.
    """

    references: frozenset[tuple[str, int]]
    names: dict[tuple[str, int], str]
    without_a_source: list[str]
    # Per reference, every source id its findings cite, so a stop that takes
    # the place cites what research established about it (D-64).
    source_ids: dict[tuple[str, int], list[str]] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.references)

    @classmethod
    def empty(cls) -> Researched:
        """What a run that has not researched anything weighs with."""
        return cls(references=frozenset(), names={}, without_a_source=[])

    def to_dict(self, path: Path | None = None) -> dict[str, Any]:
        """What the response says about the research a weight read."""
        return {
            "merged_candidates": None if path is None else str(path),
            "counted": sorted(f"{osm_type}/{osm_id}" for osm_type, osm_id in self.references),
            "names": [self.names[key] for key in sorted(self.names)],
            "findings_without_a_source": self.without_a_source,
            "weight": CANDIDATE_WEIGHTS["researched"],
            "basis": (
                "A candidate a worker settled something about, citing a source, carries one "
                "more weight component. It orders the candidates inside the reach budget "
                "and buys no reach (D-87). It says research happened, never that research "
                "was favourable: what a finding means is the coordinator's judgement."
            ),
        }


def newest_plans(plans: Sequence[ResearchPlan]) -> list[ResearchPlan]:
    """The newest research plan of each day, in day order.

    Not every plan: one superseded unanswered by a later plan of its day is
    not owed an answer, since the later one redistributed its research.
    """
    newest: dict[int, ResearchPlan] = {}
    for plan in plans:
        held = newest.get(plan.day)
        if held is None or (plan.version or 0) >= (held.version or 0):
            newest[plan.day] = plan
    return [newest[day] for day in sorted(newest)]


def unanswered_topics(
    results: Sequence[WorkerResult], plans: Sequence[ResearchPlan]
) -> list[Issue]:
    """The topics of each day's newest plan no saved result answers (D-71).

    A result answers a topic when it carries the topic's worker and the plan's
    version, which ``save-worker-result`` stamps. A result from an earlier plan
    by the same worker does not answer it, however its places overlap: that is
    how a refused pass-2 result went unnoticed in a recorded run, the merge
    joining pass 1's result in its place. Research across plans is still merged
    whole (D-64); only the newest plan of each day has to be answered in full.

    Unanswered is no saved result, never a fact not found: a result whose
    every claim is ``not_found``, an empty one and a topic not delegated (D-70)
    each answer it, so what is unavailable never fails and the run can always
    mend a refusal. No claim's status is read here.
    """
    answered = {(result.worker, result.research_plan_version) for result in results}
    return [
        Issue(
            code="research_topic_unanswered",
            severity="error",
            message=(
                f"The {topic.name} topic of research plan {plan.version} (day {plan.day}) has "
                f"no saved result from {topic.worker}. Save its result with "
                "save-worker-result; a refused result is repaired and saved again, a worker "
                "that found nothing saves an empty result naming why."
            ),
            detail={
                "topic": topic.name,
                "worker": topic.worker,
                "research_plan": plan.version,
                "day": plan.day,
            },
        )
        for plan in newest_plans(plans)
        for topic in plan.topics
        if (topic.worker, plan.version) not in answered
    ]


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
    result: WorkerResult, by_reference: Mapping[tuple[str, int], Sequence[places.Place]]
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


@dataclass(frozen=True)
class Merge:
    """Every worker's findings joined on the places the run discovered."""

    candidates: list[MergedCandidate]
    issues: list[Issue]

    @property
    def refused(self) -> bool:
        return any(issue.severity == "error" for issue in self.issues)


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


@dataclass(frozen=True)
class PrefetchAnswer:
    """A claim the prefetch settled for one candidate: its source and what it read (rule 4)."""

    osm_type: str
    osm_id: int
    claim: str
    source_id: str
    value: str
    research_plan_version: int | None = None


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
                )
            )
    return answers


def merge_worker_results(
    results: Sequence[WorkerResult],
    plans: Sequence[ResearchPlan],
    discovered: Sequence[places.Place],
    prefetched: Sequence[PrefetchAnswer] = (),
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
    wordings of one identity are no contradiction.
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
                name_as_returned=candidate.name,
                kind=candidate.kind,
                source_ids=list(candidate.source_ids),
                notes=candidate.notes,
                uncertainty=candidate.uncertainty,
            )
            if candidate.osm_type is None or candidate.osm_id is None:
                unidentified.append(
                    MergedCandidate(
                        name=candidate.name,
                        name_from="worker",
                        source_ids=finding.cited(),
                        claims=merge_claims([finding]),
                        findings=[finding],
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
                        "source_ids": _union(existing.source_ids, finding.cited()),
                        "claims": merge_claims(findings),
                        "findings": findings,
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
                    "source_ids": _union(existing.source_ids, finding.cited()),
                    "claims": merge_claims(findings),
                    "findings": findings,
                }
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


def _prefetch_finding(
    answer: PrefetchAnswer, found: Sequence[places.Place], plans: Sequence[ResearchPlan]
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
    osm_type: str, osm_id: int, found: Sequence[places.Place], finding: CandidateFinding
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
        claims=merge_claims([finding]),
        findings=[finding],
    )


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


def merge_claims(findings: Sequence[CandidateFinding]) -> dict[str, ClaimFinding]:
    """Each claim the findings answer, merged without picking between them.

    Per claim: ``not_found`` gives way to any status that asserts something.
    Among those, findings agreeing on the value are one claim, at
    ``confirmed`` where one of them confirmed it and ``lead`` otherwise -- a
    lead a later pass confirmed is the staged path, not a disagreement. Any
    other difference, in status or in value, is ``contradicted`` with no
    value: each finding keeps its own, and choosing one would make the plan's
    figure a guess its findings contradict (D-76).
    Every source any finding cites for the claim is carried.
    """
    answered: dict[str, list[ClaimFinding]] = {}
    for finding in findings:
        for claim, found in finding.claims.items():
            answered.setdefault(claim, []).append(found)

    merged: dict[str, ClaimFinding] = {}
    for claim, found in answered.items():
        sources: list[str] = []
        for entry in found:
            sources = _union(sources, entry.source_ids)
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

    Case, diacritics and spacing are not a disagreement (``text.fold``), and
    the order a worker listed the forms of visit in is not either.
    """
    if isinstance(value, str):
        return fold(value)
    if isinstance(value, list):
        return frozenset(fold(item) for item in value)
    return value


def _union(first: Sequence[str], second: Sequence[str]) -> list[str]:
    """Both lists, in order, without repeating an id."""
    seen: list[str] = list(first)
    seen.extend(entry for entry in second if entry not in seen)
    return seen


def claim_counts(candidates: Sequence[MergedCandidate]) -> dict[str, dict[str, int]]:
    """Per claim, how many merged candidates stand at each status, ``unasked`` left out.

    What the merge says about its claims in figures, so a lead is reported as
    a lead and not folded into "researched": a reader sees at once how much of
    what was asked came back confirmed.
    """
    counts: dict[str, Counter[str]] = {}
    for candidate in candidates:
        for claim, found in candidate.claims.items():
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

    contradicted = [
        {"candidate": candidate.name, "osm_id": candidate.osm_id, "claim": claim}
        for candidate in candidates
        for claim, found in candidate.claims.items()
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
    sources: Mapping[str, Source],
    asked_per_candidate: Mapping[str, Sequence[str]] | None = None,
    settled_by_prefetch: Mapping[str, set[str]] | None = None,
) -> list[Issue]:
    """What a result's claims say against what its topic asked and the bar each has.

    Reported rather than refused, as the spend is: the research is done by the
    time a result exists. Three things are named. A claim the topic did not ask
    for was bought outside the plan (part 2 refuses it against the brief). A
    claim it asked for that a returned candidate leaves out is unanswered,
    which reads as ``unasked`` downstream. A ``confirmed`` claim citing no
    source of a tier its bar admits (``CLAIMS``, D-29) is a lead whatever the
    worker called it; the result is saved as written and the merge carries the
    worker's status, so this is where the reader learns it.

    With ``asked_per_candidate`` -- the brief's claims per candidate ref -- a
    claim the brief did not ask for is refused rather than reported: the
    brief is what the worker was given (D-79). Except a claim the plan's
    prefetch settled (``settled_by_prefetch``, ``identity`` from the place's
    own tag): the worker read it from the page the brief handed over, so
    nothing was spent outside the plan, and it is reported, its finding
    standing over the prefetch's in the merge.
    A candidate the brief does not hold is checked against the topic.
    """
    asked = set(topic.claims) if topic is not None else None
    not_asked: list[str] = []
    already_settled: list[str] = []
    unreported: list[str] = []
    below_bar: list[dict[str, Any]] = []
    for candidate in result.candidates:
        label = (
            f"{candidate.osm_type}/{candidate.osm_id}"
            if candidate.osm_type is not None
            else candidate.name
        )
        own = (
            set(asked_per_candidate[candidate.ref()])
            if asked_per_candidate is not None and candidate.ref() in asked_per_candidate
            else asked
        )
        if own is not None:
            prefetched = (settled_by_prefetch or {}).get(candidate.ref(), set())
            not_asked.extend(
                f"{label}: {c}" for c in candidate.claims if c not in own and c not in prefetched
            )
            already_settled.extend(
                f"{label}: {c}" for c in candidate.claims if c not in own and c in prefetched
            )
            unreported.extend(f"{label}: {c}" for c in sorted(own) if c not in candidate.claims)
        for claim, found in candidate.claims.items():
            if found.status != "confirmed":
                continue
            tiers = {
                sources[i].tier
                for i in found.source_ids
                if i in sources and sources[i].status == "used"
            }
            if not tiers & CLAIMS[claim].confirmed_by:
                below_bar.append(
                    {
                        "candidate": label,
                        "claim": claim,
                        "tiers": sorted(tiers),
                        "bar": sorted(CLAIMS[claim].confirmed_by),
                    }
                )

    issues: list[Issue] = []
    if not_asked:
        issues.append(
            Issue(
                code="worker_claim_not_asked",
                severity="error" if asked_per_candidate is not None else "warning",
                message=(
                    f"{len(not_asked)} claims were answered that the "
                    + ("brief" if asked_per_candidate is not None else "topic")
                    + f" {topic.name if topic else ''!r} did not ask for: "
                    f"{', '.join(not_asked[:10])}. Retrievals spent on them were spent "
                    "outside the plan."
                    + (
                        " Remove them and save again; a claim already settled is not asked."
                        if asked_per_candidate is not None
                        else ""
                    )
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
    if below_bar:
        issues.append(
            Issue(
                code="worker_claim_below_bar",
                severity="warning",
                message=(
                    f"{len(below_bar)} claims are confirmed on sources below their bar, the "
                    f"first being {below_bar[0]['claim']} on {below_bar[0]['candidate']}. "
                    "A claim confirmed by no source its bar admits is a lead (D-29, D-40)."
                ),
                detail={"claims": below_bar[:20], "total": len(below_bar)},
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
