"""The planner's side of the ranking: reading it, and applying a plan's choice (D-78).

``ranking.cut`` builds the ranking; this reads it back. ``query_ranking`` pages the
order for the planner, ``apply_ranking`` carries a research plan's departures
from it, and ``ranking_issues`` checks the day a ranking is for.

No file or network input or output: the caller reads the documents.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from gpx_to_trip.day.stops import day_areas, day_part_on
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace, TopicRanking
from gpx_to_trip.models.research_plan import ResearchPlan, ResearchTopic
from gpx_to_trip.models.stages import StageArea, StageVariant
from gpx_to_trip.ranking.order import cluster_places, dense_area
from gpx_to_trip.research.plan_review import declined_issues, review_research_plan
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.research import RankingQuery, ResearchPlanReview
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.utils.text import holds_any

__all__ = [
    "apply_ranking",
    "check_research_plan",
    "day_membership",
    "query_checks",
    "query_ranking",
    "ranked_day",
    "ranking_issues",
]


def _standing(place: RankedPlace) -> str:
    if place.rank is not None:
        return "ranked"
    if place.cut is not None:
        return "cut"
    if place.cluster is not None:
        return "absorbed"
    return "unranked"


def _ranking_row(topic: TopicRanking, place: RankedPlace) -> dict[str, Any]:
    cluster = next((c for c in topic.clusters if c.id == place.cluster), None)
    held = cluster if cluster is not None and cluster.representative == place.ref else None
    representative = (
        topic.place(cluster.representative)
        if cluster is not None and cluster.representative not in (None, place.ref)
        else None
    )
    shown, more = cluster_places(held, topic) if held is not None else (None, None)
    return {
        "ref": place.ref,
        "name": place.name,
        "at_km": place.at_km,
        "offset_m": place.offset_m,
        "categories": place.categories,
        "standing": _standing(place),
        "rank": place.rank,
        "cut": place.cut,
        "cluster": place.cluster,
        "represented_by": (
            {"ref": representative.ref, "name": representative.name}
            if representative is not None
            else None
        ),
        "trigger": place.trigger,
        # Beside a sight pick (D-78): its alternative, and the places of the
        # cluster it stands for, with how many more. Null where it has none.
        "alternative": _brief(topic.place(place.alternative)) if place.alternative else None,
        "cluster_places": [_brief(p) for p in shown] if shown is not None else None,
        "cluster_more": more,
        # The cluster as an area to spend time in (D-83).
        "cluster_area": dense_area(held, topic.places).model_dump() if held is not None else None,
    }


def _brief(place: RankedPlace | None) -> dict[str, Any] | None:
    if place is None:
        return None
    return {"ref": place.ref, "name": place.name, "at_km": place.at_km}


def query_ranking(
    ranking: CandidateRanking,
    *,
    topic: str | None = None,
    from_rank: int = 1,
    names: Sequence[str] = (),
    refs: Sequence[str] = (),
    limit: int = 20,
) -> RankingQuery:
    """One page of a stored ranking per topic, or the entries a name or ref finds.

    With neither ``name`` nor ``refs``, a topic's ranked entries in rank order
    from ``from_rank``, ``limit`` of them, and ``next_rank`` for the page after
    (None at the end). With either, every entry of the topic they match,
    whatever its standing, so an entry the order does not hold says why: cut,
    or absorbed into a cluster another member stands for. An entry matches
    any of ``names`` by its folded words, as ``query-places``' does, or any
    of ``refs``.
    """
    lookup = any(names) or bool(refs)
    named = holds_any(names)
    out = []
    for entry in ranking.topics:
        if topic is not None and entry.worker != topic:
            continue
        if not lookup:
            matched = [p for p in entry.ranked() if (p.rank or 0) >= from_rank]
        else:
            matched = [p for p in entry.places if p.ref in refs or (any(names) and named(p.name))]
            matched.sort(key=lambda p: (p.rank is None, p.rank or 0, p.at_km))
        listed = matched[:limit]
        rest = matched[limit:]
        out.append(
            {
                "worker": entry.worker,
                "counts": {
                    "ranked": len(entry.ranked()),
                    "matched": len(matched),
                    "listed": len(listed),
                },
                "next_rank": (rest[0].rank if not lookup and rest else None),
                "places": [_ranking_row(entry, p) for p in listed],
            }
        )
    return RankingQuery(out)


def apply_ranking(
    plan: ResearchPlan, ranking: CandidateRanking | None, ranking_path: str | None
) -> tuple[ResearchPlan, list[Issue]]:
    """Name the ranking the plan selected from, rank its candidates, report departures.

    ``ranking`` is the newest of the plan's day. A plan for a day with none is
    refused: the cut and the order are the deep pass's precondition (D-77). A
    planner's candidate carried from outside the topic's ranked
    order -- cut, absorbed into a cluster, or never held -- or ahead of one it
    skipped is a departure, and a departure states why in its note; one that
    does not is reported. A rider's candidate is the rider's reason.
    """
    if ranking is None:
        return plan, [
            Issue(
                code="research_plan_without_ranking",
                severity="error",
                message=(
                    f"This run holds no ranking of day {plan.day}. Run rank-candidates for it "
                    "first: the plan selects from what it ranked, and states where it departs "
                    "from it."
                ),
                detail={"day": plan.day},
            )
        ]
    departures: list[dict[str, Any]] = []
    unsearchable: list[dict[str, Any]] = []
    topics: list[ResearchTopic] = []
    for topic in plan.topics:
        ranked = ranking.topic(topic.worker)
        order = {p.ref: p for p in ranked.ranked()} if ranked else {}
        planner = [c for c in topic.candidates if c.selected_by == "planner"]
        # The rider's lifted entries head the order and are the rider's reason:
        # the planner's candidates are counted past them, never among them.
        lifted = sum(1 for p in order.values() if p.trigger == "rider")
        within = lifted + sum(
            1 for c in planner if c.place_ref in order and order[c.place_ref].trigger != "rider"
        )
        # A cluster the rider picked from is taken, though not by the sight it is ranked by.
        listed = {c.place_ref for c in topic.candidates}
        asked = {
            held.cluster
            for c in topic.candidates
            if c.selected_by == "rider" and ranked and (held := ranked.place(c.place_ref))
        } - {None}
        within += sum(1 for p in order.values() if p.cluster in asked and p.ref not in listed)
        candidates = []
        for candidate in topic.candidates:
            entry = order.get(candidate.place_ref)
            held = ranked.place(candidate.place_ref) if ranked else None
            update = {
                "rank": entry.rank if entry else None,
                "cluster": held.cluster if held else None,
            }
            candidates.append(candidate.model_copy(update=update))
            if held and held.cut == "unnamed":
                unsearchable.append(
                    {
                        "topic": topic.name,
                        "candidate_ref": candidate.place_ref,
                        "selected_by": candidate.selected_by,
                    }
                )
            if candidate.selected_by != "planner" or (entry and entry.trigger == "rider"):
                continue
            if entry is None:
                why = (
                    f"cut: {held.cut}"
                    if held and held.cut
                    else f"member of {held.cluster}"
                    if held and held.cluster
                    else "not in the topic's ranking"
                )
            elif (entry.rank or 0) > within:
                why = f"rank {entry.rank}, past the {within} the plan takes"
            else:
                continue
            departures.append(
                {
                    "topic": topic.name,
                    "candidate_ref": candidate.place_ref,
                    "departure": why,
                    "note": candidate.note,
                }
            )
        topics.append(topic.model_copy(update={"candidates": candidates}))

    plan = plan.model_copy(
        update={"topics": topics, "ranking": ranking_path, "ranking_version": ranking.version}
    )
    unexplained = [d for d in departures if not d["note"]]
    issues: list[Issue] = []
    if unexplained:
        issues.append(
            Issue(
                code="research_departure_unexplained",
                severity="warning",
                message=(
                    f"{len(unexplained)} candidates depart from the ranking without a note: "
                    + ", ".join(
                        f"{d['candidate_ref']} ({d['departure']})" for d in unexplained[:10]
                    )
                    + ". Code ranks and the planner selects; a departure says why."
                ),
                detail={"departures": unexplained[:20], "total": len(unexplained)},
            )
        )
    elif departures:
        issues.append(
            Issue(
                code="research_departures",
                severity="info",
                message=(
                    f"{len(departures)} candidates depart from the ranking, each with its "
                    "note: " + ", ".join(d["candidate_ref"] for d in departures[:10]) + "."
                ),
                detail={"departures": departures[:20], "total": len(departures)},
            )
        )
    if unsearchable:
        refs = ", ".join(u["candidate_ref"] for u in unsearchable[:10])
        issues.append(
            Issue(
                code="research_candidate_unsearchable",
                severity="warning",
                message=(
                    f"{len(unsearchable)} candidates the ranking cut as unnamed are in the "
                    f"plan: {refs}. An unnamed place has nothing to search, so a worker "
                    "spends nothing on it and reports it nothing_searchable. A rider who "
                    "wants the stop gets it through resolve-stops and placement; the "
                    "ranking's pass_by list offers such places unresearched."
                ),
                detail={"candidates": unsearchable[:20], "total": len(unsearchable)},
            )
        )
    return plan, issues


def ranked_day(variant: StageVariant, day: int) -> DayPlan:
    """The selected variant's day a ranking is for, or the refusal naming the days it has."""
    found = next((d for d in variant.days if d.day == day), None)
    if found is None:
        raise Refusal(
            "ranking_day_not_selected",
            f"The selected variant {variant.variant_id} has "
            f"{len(variant.days)} day(s) and no day {day}.",
        )
    return found


def ranking_issues(day: DayPlan, ranking: CandidateRanking) -> list[Issue]:
    """A day with no backups to trigger services from, or stretches whose backups hold none.

    Without backups only the rider's stops trigger a service (D-88); a stretch
    whose backups found nothing has nothing to research, and the report lists it.
    """
    if day.backups is None:
        return [
            Issue(
                code="ranking_without_backups",
                severity="warning",
                message=(
                    f"Day {day.day} of the selection carries no backups: it was proposed "
                    "without a discovery pass. Only the rider's stops trigger a "
                    "service; propose-stages and select-variant again for the rest (D-88)."
                ),
                detail={"day": day.day},
            )
        ]
    services = ranking.topic("research-services")
    empty = [s for s in services.thin_stretches if s.found == 0] if services else []
    if not empty:
        return []
    return [
        Issue(
            code="stretch_without_backups",
            severity="info",
            message=(
                f"{len(empty)} stretch(es) between day {day.day}'s stops hold no "
                "food or supplies discovered: "
                + ", ".join(f"km {s.from_km:g}-{s.to_km:g}" for s in empty[:10])
                + ". Nothing to research there; the report lists them."
            ),
            detail={"stretches": [s.model_dump() for s in empty[:20]]},
        )
    ]


def query_checks(ranking: CandidateRanking, topic: str | None, from_rank: int) -> None:
    """Refuse a topic the ranking does not hold, or a first rank below one."""
    workers = [t.worker for t in ranking.topics]
    if topic is not None and topic not in workers:
        raise Refusal(
            "unknown_topic",
            f"The ranking holds no topic {topic!r}; its topics are {', '.join(workers)}.",
        )
    if from_rank < 1:
        raise Refusal("from_rank_invalid", "--from-rank is at least 1.")


def check_research_plan(
    submitted: ResearchPlan,
    discovered: list[Place],
    *,
    allocated_before: int,
    ranking: CandidateRanking | None,
    ranking_path: str | None,
    declined_places: Sequence[str],
    request_path: str | None,
) -> tuple[ResearchPlanReview, ResearchPlan, list[Issue], bool]:
    """A submitted research plan against its budget, its ranking and the declined places.

    Returns the review, the plan with its departures from the ranking applied,
    the findings of all three, and whether they refuse the plan. The cut and the
    order are the deep pass's precondition (D-78), and a place the rider
    declined refuses the plan (D-62).
    """
    review = review_research_plan(submitted, discovered, allocated_before=allocated_before)
    ranked_plan, ranking_issues_found = apply_ranking(review.plan, ranking, ranking_path)
    declined = declined_issues(review.plan, declined_places, request_path)
    refused = review.refused or any(
        issue.severity == "error" for issue in [*ranking_issues_found, *declined]
    )
    return review, ranked_plan, [*review.issues, *ranking_issues_found, *declined], refused


def day_membership(
    variant: StageVariant, areas: Sequence[StageArea], day: int
) -> Callable[[float | None], bool]:
    """Whether a kilometre is ``day``'s, as the ranking reads a place's day (D-109)."""
    found = ranked_day(variant, day)
    last = day == len(variant.days)
    start_area, end_area = day_areas(areas, found.start_km, found.end_km, last)
    return lambda at_km: day_part_on(
        at_km, found.start_km, found.end_km, last, end_area, start_area
    )[0]
