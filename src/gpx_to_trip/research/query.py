"""The query over merged research: what a place or a topic holds, read off the merged candidates."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from gpx_to_trip.models.base import place_ref
from gpx_to_trip.models.research import (
    ClaimFinding,
    MergedCandidate,
    MergedCandidates,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.research.merge import current_topics
from gpx_to_trip.types.research import ResearchQuery
from gpx_to_trip.utils.text import holds_any

__all__ = ["query_research"]


def _merged_ref(candidate: MergedCandidate) -> str:
    if candidate.osm_type is None:
        return candidate.name
    return place_ref(candidate.osm_type, candidate.osm_id)


def _claim_rows(claims: Mapping[str, ClaimFinding]) -> dict[str, dict[str, Any]]:
    """Each claim's status, value and sources, as the response shows them."""
    return {
        claim: {"status": found.status, "value": found.value, "source_ids": found.source_ids}
        for claim, found in claims.items()
    }


def query_research(
    merged: MergedCandidates,
    results: Sequence[WorkerResult],
    spend_rows: Sequence[Mapping[str, Any]],
    *,
    names: Sequence[str] = (),
    refs: Sequence[str] = (),
    status: str | None = None,
    planned_names: Mapping[str, str | None] | None = None,
    limit: int = 20,
    on_day: Callable[[float | None], bool] | None = None,
) -> ResearchQuery:
    """The merged candidates a query names, each with its claims, spend and failures.

    ``spend_rows`` are :func:`spend_report`'s, so a candidate's retrievals are
    the same figure ``merge-research`` derives; it is None where no worker's
    topic or result names the candidate, since nothing then says what was
    spent. With no filter, every candidate in the merge's order. ``names``
    keeps a candidate whose name holds the folded words of any. ``status``
    keeps a candidate holding at least one claim at it. ``unreached`` are the
    planned candidates no finding names, with what was spent on them and why
    a worker left them, named by ``planned_names`` (the research plans' names,
    by ref).
    ``on_day`` keeps a candidate whose kilometre is the day's, as the ranking
    reads a place's day (D-109).
    """
    named = holds_any(names)
    spent: dict[str, int] = {}
    for row in spend_rows:
        for entry in row.get("per_candidate") or []:
            ref = entry["candidate_ref"]
            spent[ref] = spent.get(ref, 0) + entry["retrievals"]
    failed: dict[str, list[dict[str, str]]] = {}
    left: dict[str, list[dict[str, str]]] = {}
    for result in results:
        for entry in result.failed_research:
            for ref in entry.candidate_refs:
                failed.setdefault(ref, []).append({"worker": result.worker, "what": entry.what})
        for entry in result.not_researched:
            left.setdefault(entry.candidate_ref, []).append(
                {"worker": result.worker, "reason": entry.reason}
                | ({"claim": entry.claim} if entry.claim else {})
            )

    def keep(candidate: MergedCandidate) -> bool:
        if refs and _merged_ref(candidate) not in refs:
            return False
        if not named(candidate.name):
            return False
        if on_day is not None and not on_day(candidate.at_km):
            return False
        return status is None or any(f.status == status for _, _, f in candidate.merged_claims())

    matched = [c for c in merged.candidates if keep(c)]
    rows = []
    for candidate in matched[:limit]:
        ref = _merged_ref(candidate)
        rows.append(
            {
                "ref": ref,
                "name": candidate.name,
                "at_km": candidate.at_km,
                "categories": candidate.categories,
                "workers": sorted({f.worker for f in candidate.findings}),
                "claims": _claim_rows(candidate.claims),
                # A dated claim per date its findings were asked for (D-109).
                "claims_on": {
                    date.isoformat(): _claim_rows(claims)
                    for date, claims in sorted(candidate.claims_on.items())
                },
                "source_ids": candidate.source_ids,
                "retrievals": spent.get(ref),
                "failed_research": failed.get(ref, []),
                "not_researched": left.get(ref, []),
            }
        )
    merged_refs = {_merged_ref(c) for c in merged.candidates}
    filtered = bool(refs) or any(names) or status is not None or on_day is not None
    unreached = [
        {
            "ref": ref,
            "name": (planned_names or {}).get(ref),
            "retrievals": spent.get(ref),
            "failed_research": failed.get(ref, []),
            "not_researched": left.get(ref, []),
        }
        for ref in dict.fromkeys([*spent, *left, *failed])
        if ref not in merged_refs and (not filtered or ref in refs)
    ]
    return ResearchQuery(len(matched), rows, unreached[:limit])


def picked_refs(plans: Sequence[ResearchPlan]) -> tuple[str, ...]:
    """The OSM references of the places the rider picked for research (D-67).

    Read off each worker's newest brief of each day (D-71), the candidates
    marked ``selected_by: rider``, each once in that order.
    """
    refs: dict[str, None] = {}
    for _, topic in current_topics(plans):
        for candidate in topic.candidates:
            if candidate.selected_by == "rider":
                refs.setdefault(candidate.place_ref, None)
    return tuple(refs)


def visit_minutes(merged: MergedCandidates, picks: Sequence[str]) -> dict[str, float | None]:
    """Each of ``picks`` with the visit minutes research settled, or None.

    Only a ``visit_minutes`` claim a worker confirmed counts; where it is a
    lead, contradicted or unasked the minutes are unknown, never a default
    (R-02).
    """
    minutes: dict[str, float | None] = dict.fromkeys(picks)
    for candidate in merged.candidates:
        ref = place_ref(candidate.osm_type, candidate.osm_id)
        claim = candidate.claims.get("visit_minutes")
        if ref in minutes and claim is not None and claim.status == "confirmed":
            value = claim.value
            minutes[ref] = float(value) if isinstance(value, int | float) else None
    return minutes
