"""The step that ranks a selected day's candidates per research topic (the cut and the order, D-78)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from gpx_to_trip.constants.research import RANKING, RESEARCH_BUDGET
from gpx_to_trip.day.stops import day_areas
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace, TopicRanking
from gpx_to_trip.models.stages import OutlineSplit, StageProposal
from gpx_to_trip.ranking.cut import rank_candidates
from gpx_to_trip.ranking.order import cluster_places, dense_area
from gpx_to_trip.ranking.selection import ranked_day, ranking_issues
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run
from gpx_to_trip.steps.reading import (
    Selected,
    first_group_alone,
    newest_request,
    ranking_series,
    read_discovered,
    read_model,
    read_selected,
    revision_unchanged,
)
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead

# How many ranked entries per topic a response names; the document holds all.
_RANKED_IN_RESPONSE = 15

_RANKED_NOTE = (
    "Code ranks and the planner selects: a research plan carries the candidates it "
    "takes from this ranking, and a candidate out of order, cut or absorbed into a "
    "cluster states why in its note. The cut places stay in the ranking document."
)


def rank_days(run: Run, days: Sequence[int], *, places: str | None = None) -> Result:
    """Rank each day's candidates per topic and save each ranking as a revision over places.

    A day is the selected variant's: its span is what is ranked, and its
    rider's stops and the stretches between its stops are what trigger the
    services (D-88).
    A run with no selection is refused -- research spends on the days the rider
    rides, which exist once one is chosen (procedure §5). Several days are
    ranked in the order given, each written as its own day's series (D-44), so the
    call equals one call per day; a day the selection lacks refuses the call
    before any is written. The response lists each day under ``days``, one
    shape for one day or several.
    """
    try:
        selected = read_selected(run)
    except Refusal as refusal:
        if refusal.code != "selection_missing":
            raise
        raise Refusal(
            "ranking_without_selection",
            "This run holds no selection. Run propose-stages and select-variant first: "
            "the ranking takes the selected day's span, and its stops and backups "
            "trigger the services (D-88).",
        ) from refusal
    day_plans = [ranked_day(selected.variant, day) for day in days]
    read, discovered = _read_places(run, places)

    rows: list[dict[str, Any]] = []
    messages: list[str] = []
    issues: list[Issue] = []
    for day_plan in day_plans:
        ranked = _rank_and_write(run, selected, day_plan, read, discovered)
        topics = _topic_rows(ranked.ranking)
        messages.append(_ranked_message(ranked, topics))
        rows.append(_ranked_data(ranked, topics))
        issues += [*ranking_issues(day_plan, ranked.ranking), *revision_unchanged(ranked.document)]
    data = {"places_read": read.to_dict(), "days": rows, "note": _RANKED_NOTE}
    return Result.from_issues("rank-candidates", " ".join(messages), data, issues)


def _read_places(run: Run, given: str | None) -> tuple[DocumentRead, Discovered]:
    """The discovery pass the day's candidates are ranked from."""
    read = document_read(run, "places", given)
    if read.path is None:
        raise Refusal(
            "places_unreadable",
            "This run holds no discovery pass. Run find-places-along-route first.",
        )
    try:
        return read, read_discovered(run, read.path)
    except (OSError, ValueError, KeyError) as exc:
        raise Refusal("places_unreadable", f"Could not read the pass {read.path}: {exc}") from exc


@dataclass(frozen=True)
class _Ranked:
    """The ranking as written, with what it was made from."""

    ranking: CandidateRanking
    document: Document
    from_km: float
    to_km: float
    priority: list[str]
    selection_path: str


def _rank_and_write(
    run: Run,
    selected: Selected,
    day_plan: DayPlan,
    read: DocumentRead,
    discovered: Discovered,
) -> _Ranked:
    from_km, to_km = day_plan.start_km, day_plan.end_km
    # The request the selection was proposed from, so the priority is the one
    # the day's stops were weighed with.
    request = selected.request
    request_path = selected.proposal.request_record
    selection_path = str((selected.selection_read.row or {}).get("path"))
    preferences = request.preferences
    priority = list(preferences.interest_categories) if preferences else []
    places_relative = str(read.row["path"]) if read.row else str(read.path)
    ranking = rank_candidates(
        discovered.places,
        discovered.source_ids,
        day=day_plan.day,
        from_km=from_km,
        to_km=to_km,
        # The research budget's quotas set each topic's spans, one per retrieval.
        quotas=dict(RESEARCH_BUDGET.worker_quotas),
        places_path=places_relative,
        priority=priority,
        selected=day_plan,
        selection=selection_path,
        variant_id=selected.variant.variant_id,
        declined=preferences.declined_places if preferences else (),
        areas=(
            *day_areas(
                selected.proposal.areas,
                from_km,
                to_km,
                last := day_plan.day == len(selected.variant.days),
            ),
            last,
        ),
    )
    # One series per day: a day's newest is its own, and a revision supersedes
    # only its own day's (D-44).
    series = ranking_series(day_plan.day)
    version = run.next_number(
        RANKING, directory="places", discriminator=series, numbering="version"
    )
    ranking = ranking.model_copy(
        update={"version": version, "run_id": run.run_id, "created_at": datetime.now(UTC)}
    )
    document = run.write_revision(
        RANKING,
        ranking.model_dump(mode="json"),
        directory="places",
        discriminator=series,
        parameters={"day": day_plan.day, "from_km": from_km, "to_km": to_km},
        derived_from=[places_relative, request_path, selection_path],
    )
    if not document.written:
        # The run already holds this ranking: its version, not this call's (D-44).
        ranking = CandidateRanking.model_validate_json(document.path.read_text(encoding="utf-8"))
    return _Ranked(ranking, document, from_km, to_km, priority, selection_path)


def _topic_rows(ranking: CandidateRanking) -> list[dict[str, Any]]:
    """Each topic's funnel as the response shows it."""
    topics = []
    for topic in ranking.topics:
        ranked = topic.ranked()
        topics.append(
            {
                "worker": topic.worker,
                "funnel": topic.funnel,
                "quota": topic.quota,
                "spans": topic.spans,
                "counts": {"ranked": len(ranked)},
                "cut": topic.cut_counts,
                # Funnel B: the selected day's stretches whose backups hold one
                # option or none (D-88).
                "thin_stretches": [
                    {"from_km": t.from_km, "to_km": t.to_km, "found": t.found}
                    for t in topic.thin_stretches
                ],
                "outside_span": topic.outside_span,
                "clusters": [
                    {
                        "id": c.id,
                        "from_km": c.from_km,
                        "to_km": c.to_km,
                        "members": len(c.members),
                        "representative": _named(topic.place(c.representative))
                        if c.representative
                        else None,
                    }
                    for c in topic.clusters
                ],
                "places": [
                    {
                        **_named(p),
                        "rank": p.rank,
                        "categories": p.categories,
                        "cluster": p.cluster,
                        # Always present, null where unset, so a `*` over the
                        # entries reads it (D-94).
                        "trigger": p.trigger,
                        **_beside(topic, p),
                    }
                    for p in ranked[:_RANKED_IN_RESPONSE]
                ],
            }
        )
    return topics


def _ranked_message(ranked: _Ranked, topics: list[dict[str, Any]]) -> str:
    ranking = ranked.ranking
    return (
        f"Ranked day {ranking.day}, km {ranked.from_km:g}-{ranked.to_km:g}: "
        + "; ".join(
            f"{t['worker']} {t['counts']['ranked']} ranked, {sum(t['cut'].values())} cut, "
            f"{len(t['clusters'])} clusters"
            for t in topics
        )
        + f"; {len(ranking.pass_by)} pass-by."
        + ("" if ranked.document.written else f" {ranked.document.stated}.")
    )


def _ranked_data(ranked: _Ranked, topics: list[dict[str, Any]]) -> dict[str, Any]:
    """One day's ranking as the response lists it under ``days``."""
    ranking = ranked.ranking
    return {
        "path": str(ranked.document.path),
        "version": ranking.version,
        "day": ranking.day,
        "from_km": ranked.from_km,
        "to_km": ranked.to_km,
        "priority": ranked.priority,
        "selection": ranked.selection_path,
        "variant_id": ranking.variant_id,
        "topics": topics,
        **pass_by(ranking),
    }


def pass_by(ranking: CandidateRanking) -> dict[str, Any]:
    """The places a day may offer as a pass-by, unresearched, and how many it left out (D-27)."""
    to_see = ranking.topic("research-sights")
    return {
        "pass_by": [_named(to_see.place(ref)) for ref in ranking.pass_by] if to_see else [],
        "pass_by_omitted": ranking.pass_by_omitted,
    }


def _beside(topic: TopicRanking, place: RankedPlace) -> dict[str, Any]:
    """What §4.1 shows beside a sight pick (D-78): its alternative, or the places of its cluster.

    Null where the entry has none: a rider's stop has no alternative, and only
    the place that stands for a cluster has ``cluster_places``,
    ``cluster_more``, the count past them (D-78a), and ``cluster_area``, the
    cluster as an area to spend time in (D-83).
    """
    cluster = next((c for c in topic.clusters if c.representative == place.ref), None)
    shown, more = cluster_places(cluster, topic) if cluster is not None else (None, None)
    return {
        "alternative": _named(topic.place(place.alternative)) or None
        if place.alternative
        else None,
        "cluster_places": [_named(p) for p in shown] if shown is not None else None,
        "cluster_more": more,
        "cluster_area": dense_area(cluster, topic.places).model_dump() if cluster else None,
    }


def _named(place: RankedPlace | None) -> dict[str, Any]:
    if place is None:
        return {}
    return {
        "ref": place.ref,
        "name": place.name,
        "at_km": place.at_km,
        "offset_m": place.offset_m,
    }


def likely_first_day(run: Run) -> CandidateRanking:
    """The ranking day 1 is likely to have, before a selection; nothing is written (D-80c).

    The whole route on a single day; on a longer trip day 1 of the newest
    outline's likely line (``_likely_line``). It is what the early search asks
    Wikipedia about, so it lacks what only a selection gives: the rider's stops ahead of the spread. Refused
    until the whole map search has answered and, over several days, an outline
    is saved.
    """
    read, discovered = _read_places(run, None)
    if first_group_alone(read):
        raise _too_soon("the map search's second part, with the natural places, is still to come")
    request, _ = newest_request(run)
    if request is None:
        raise _too_soon("no request is saved")
    stages = document_read(run, "stages")
    proposal = (
        read_model(stages.path, StageProposal, "stages_unreadable", f"the stages {stages.path}")
        if stages.path is not None
        else None
    )
    assert read.path is not None
    from_km, last = 0.0, True
    to_km = float(json.loads(read.path.read_text(encoding="utf-8"))["length_km"])
    areas: Sequence[Any] = ()
    if request.days != 1 and (proposal is None or proposal.day_counts != [1]):
        if proposal is None or not proposal.outline:
            raise _too_soon("the trip may take several days and no outline is saved")
        first = _likely_line(proposal.outline).days[0]
        from_km, to_km, last, areas = first.from_km, first.to_km, False, proposal.areas
    preferences = request.preferences
    return rank_candidates(
        discovered.places,
        discovered.source_ids,
        day=1,
        from_km=from_km,
        to_km=to_km,
        quotas=dict(RESEARCH_BUDGET.worker_quotas),
        places_path=str(read.row["path"]) if read.row else str(read.path),
        priority=list(preferences.interest_categories) if preferences else [],
        declined=preferences.declined_places if preferences else (),
        areas=(*day_areas(areas, from_km, to_km, last), last),
    )


def _likely_line(lines: Sequence[OutlineSplit]) -> OutlineSplit:
    """The day count a rider is likely to take: the first that misses nothing they asked for.

    Else the first that meets the hard limits, else the first (D-80c).
    """
    within = [line for line in lines if line.meets_hard_limits]
    liked = [
        line
        for line in within
        if not any(
            v["code"].startswith("preferred_")
            for day in line.days
            for v in day.schedule["violations"]
        )
    ]
    return (liked or within or lines)[0]


def _too_soon(why: str) -> Refusal:
    return Refusal("early_search_too_soon", f"Nothing was searched for early: {why}.")
