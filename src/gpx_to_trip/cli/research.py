"""The subcommands of the research funnel before a plan: rank the candidates, prefetch.

``rank-candidates`` is the cut and the order (D-78):
pure computation over a discovery pass, so re-ranking costs no query.
``prefetch-references`` is the prefetch (D-80): code fetching a ranked candidate's own
tagged references, bounded and monitored rather than counted against A-17
(D-80). The research plan, the workers' results and the merge stay in
``cli.plan``.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import (
    Selected,
    asked_days,
    day_ranking,
    ranking_series,
    read_discovered,
    read_model,
    read_selected,
    revision_unchanged,
)
from gpx_to_trip.constants.research import PREFETCH, RANKING, RESEARCH_BUDGET
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.day.stops import day_areas
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace, TopicRanking
from gpx_to_trip.prefetch.records import first_lines
from gpx_to_trip.ranking.cut import rank_candidates
from gpx_to_trip.ranking.order import name_only
from gpx_to_trip.ranking.selection import query_checks, query_ranking, ranked_day, ranking_issues
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.utils.text import join_numbers
from gpx_to_trip.variants import proposal_pacing

__all__ = ["add_subcommands"]

# How many ranked entries per topic a response names; the document holds all.
RANKED_IN_RESPONSE = 15


def _add_rank_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "rank-candidates",
        "Cut and order a day's discovered candidates per research topic (the cut and the "
        "order, D-78), for one day or several.",
        reads="the selection, the newest pass, the request",
        writes="places/ranking-day-<N>-v<V>.json",
        decisions="D-78, D-88",
    )
    parser.add_argument(
        "--day",
        type=int,
        action="append",
        default=None,
        help=(
            "The selected variant's day ranked (repeatable, each day its own ranking; "
            "default: 1). Its span, its meal and its backups are read from the run's "
            "selection (D-88)."
        ),
    )
    parser.add_argument(
        "--places", default=None, help="A discovery pass in the run (default: the run's newest)."
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_rank_candidates)


def _handle_rank_candidates(args: argparse.Namespace) -> Result:
    """Rank each day's candidates per topic and save each ranking as a revision over places.

    A day is the selected variant's: its span is what is ranked, and its meal
    and the stretches between its stops are what trigger the services (D-88).
    A run with no selection is refused -- research spends on the days the rider
    rides, which exist once one is chosen (procedure §5). Several days are
    ranked in day order, each written as its own day's series (D-44), so the
    call equals one call per day; a day the selection lacks refuses the call
    before any is written. The response lists each day under ``days``, one
    shape for one day or several.
    """
    run = open_run(args.run)
    try:
        selected = read_selected(run)
    except Refusal as refusal:
        if refusal.code != "selection_missing":
            raise
        raise Refusal(
            "ranking_without_selection",
            "This run holds no selection. Run propose-stages and select-variant first: "
            "the ranking takes the selected day's span, and its meal and backups trigger "
            "the services (D-88).",
        ) from refusal
    day_plans = [ranked_day(selected.variant, day) for day in asked_days(args.day)]
    read, discovered = _read_places(run, args.places)

    days: list[dict[str, Any]] = []
    messages: list[str] = []
    issues: list[Issue] = []
    for day_plan in day_plans:
        ranked = _rank_and_write(run, selected, day_plan, read, discovered)
        topics = _topic_rows(ranked.ranking)
        messages.append(_ranked_message(ranked, topics))
        days.append(_ranked_data(ranked, topics))
        issues += [*ranking_issues(day_plan, ranked.ranking), *revision_unchanged(ranked.document)]
    data = {"places_read": read.to_dict(), "days": days, "note": _RANKED_NOTE}
    return Result.from_issues("rank-candidates", " ".join(messages), data, issues)


_RANKED_NOTE = (
    "Code ranks and the planner selects: a research plan carries the candidates it "
    "takes from this ranking, and a candidate out of order, cut or absorbed into a "
    "cluster states why in its note. The cut places stay in the ranking document."
)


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
        # The merge window at the pace the proposal was made at (A-18, D-85).
        meal_window_km=proposal_pacing(selected.proposal, request).merge_window_km,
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
                "cluster_threshold": topic.cluster_threshold,
                # The dense kilometres and the near-misses, so the factor can be
                # fitted from the response (D-78).
                "cluster_bins": [b.model_dump() for b in topic.cluster_bins],
                "clusters": [
                    {
                        "id": c.id,
                        "count": c.count,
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
                    for p in ranked[:RANKED_IN_RESPONSE]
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
        "cluster_factor": ranking.cluster_factor,
        "topics": topics,
        **_pass_by(ranking),
    }


def _pass_by(ranking: CandidateRanking) -> dict[str, Any]:
    """The places a day may offer as a pass-by, unresearched, and how many it left out (D-27)."""
    to_see = ranking.topic("research-sights")
    return {
        "pass_by": [_named(to_see.place(ref)) for ref in ranking.pass_by] if to_see else [],
        "pass_by_omitted": ranking.pass_by_omitted,
    }


def _beside(topic: TopicRanking, place: RankedPlace) -> dict[str, Any]:
    """What §4.1 shows beside a sight pick (D-78): its alternative, and its cluster's tiers.

    ``summary_tier`` is tier 2, the members given a summary; ``name_only`` the
    count of tier 3, the rest. Null where the entry has none: a rider's stop
    has no alternative, and only a cluster's representative has tiers.
    """
    cluster = next((c for c in topic.clusters if c.representative == place.ref), None)
    return {
        "alternative": _named(topic.place(place.alternative)) or None
        if place.alternative
        else None,
        "summary_tier": [_named(topic.place(r)) for r in cluster.summary_tier]
        if cluster is not None
        else None,
        "name_only": name_only(cluster, topic) if cluster is not None else None,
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


QUERY_RANKING = "query-ranking"


def _add_query_ranking(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_RANKING,
        "List a stored ranking's entries per topic: its order past the response's top, "
        "where a named place stands, and the day's pass-by list.",
        reads="each day's newest ranking (--day)",
        writes="nothing",
        decisions="D-02c, D-78, D-94",
    )
    parser.add_argument(
        "--day",
        type=int,
        action="append",
        default=None,
        help=(
            "The selected variant's day whose newest ranking is read (repeatable, each day "
            "listed under days; default: 1)."
        ),
    )
    parser.add_argument(
        "--topic",
        default=None,
        help="One topic, by its worker (research-sights, research-services; default: every topic).",
    )
    parser.add_argument(
        "--from-rank",
        type=int,
        default=1,
        help=(
            f"The first rank listed, {MAX_REPORTED_ITEMS} entries from it in rank order "
            "(default: 1). Each topic's next_rank is the page after."
        ),
    )
    parser.add_argument(
        "--name",
        action="append",
        default=None,
        help=(
            "Words a place's name contains, folded for case and diacritics (repeatable: a "
            "place matching any): every entry matched, ranked, cut or absorbed into a cluster."
        ),
    )
    parser.add_argument(
        "--ref",
        action="append",
        default=None,
        help="A place by its OSM reference, as node/123 (repeatable), whatever its standing.",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_ranking)


def _handle_query_ranking(args: argparse.Namespace) -> Result:
    """A page of each stored ranking asked, or where named places stand in it (D-02c, D-78, D-94).

    The ranking document holds every entry; ``rank-candidates`` returns each
    topic's top. This reads the rest without a script: the order past the top,
    and for a place the order does not hold, whether it was cut or absorbed
    into a cluster and which member stands for it; and the day's pass-by list.
    Each day asked is its own newest ranking, listed under ``days``, one shape
    for one day or several. Nothing is written.
    """
    run = open_run(args.run)
    reads = {day: day_ranking(run, day) for day in asked_days(args.day)}
    missing = [day for day, read in reads.items() if read.path is None]
    if missing:
        return Result.input_error(
            QUERY_RANKING,
            "ranking_missing",
            f"This run holds no ranking of day {join_numbers(missing)}. Run rank-candidates "
            + " ".join(f"--day {day}" for day in missing)
            + " first.",
        )
    names = list(args.name or [])
    refs = list(args.ref or [])
    lookup = any(names) or bool(refs)
    lines = _prefetched_lines(run)
    days: list[dict[str, Any]] = []
    messages: list[str] = []
    for read in reads.values():
        assert read.path is not None
        ranking = read_model(
            read.path, CandidateRanking, "ranking_unreadable", f"the ranking {read.path}"
        )
        query_checks(ranking, args.topic, args.from_rank)
        found = query_ranking(
            ranking,
            topic=args.topic,
            from_rank=args.from_rank,
            names=names,
            refs=refs,
            limit=MAX_REPORTED_ITEMS,
        )
        topics = found.to_dict()
        if lines is not None:
            _with_first_lines(lines, topics)
        days.append(
            {"day": ranking.day, "ranking_read": read.to_dict(), **topics, **_pass_by(ranking)}
        )
        messages.append(
            f"Day {ranking.day}: "
            + "; ".join(
                f"{t['worker']}: {t['counts']['matched']} match, {t['counts']['listed']} listed"
                if lookup
                else f"{t['worker']}: ranks {args.from_rank}+ of {t['counts']['ranked']}, "
                f"{t['counts']['listed']} listed"
                + (f", next from {t['next_rank']}" if t["next_rank"] else "")
                for t in found.topics
            )
            + "."
        )
    data = {
        "filters": {
            "topic": args.topic,
            "from_rank": None if lookup else args.from_rank,
            "names": names,
            "refs": refs,
        },
        "prefetch": "not_run" if lines is None else "used",
        "days": days,
    }
    return Result.from_issues(QUERY_RANKING, " ".join(messages), data, [])


def _prefetched_lines(run: Run) -> dict[str, str] | None:
    """Each place's prefetched ``first_line``, from the run's prefetches, newest first.

    §4.1's question names each candidate with its first line, and a run joined
    the two by script from the prefetch's response. A line is the place's own
    page's, whichever call fetched it: a page is fetched once per run and
    carried after (D-80). The line is a Wikipedia sentence or a website's
    title, crowd_sourced or unknown, never an answer (D-29). None where the
    run holds no prefetch.
    """
    rows = sorted(run.documents(PREFETCH), key=lambda row: -(row.get("number") or 0))
    calls = []
    for row in rows:
        try:
            calls.append(
                Prefetch.model_validate_json((run.path / str(row["path"])).read_text("utf-8"))
            )
        except (OSError, ValueError):
            continue
    if not calls:
        return None
    return first_lines(calls)


def _with_first_lines(lines: dict[str, str], found: dict[str, Any]) -> None:
    """Each entry's ``first_line``, None where nothing was fetched for it."""
    for topic in found.get("topics", []):
        for entry in topic.get("places", []):
            entry["first_line"] = lines.get(entry["ref"])
            # Beside a pick, its alternative and its cluster's tier 2 (D-78).
            for nested in [entry.get("alternative"), *(entry.get("summary_tier") or ())]:
                if nested:
                    nested["first_line"] = lines.get(nested["ref"])


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_rank_candidates(subparsers)
    _add_query_ranking(subparsers)
