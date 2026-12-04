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
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from ..models.plan import DayPlan
from ..models.ranking import (
    CandidateRanking,
    Geosearch,
    Prefetch,
    PrefetchedReference,
    RankedPlace,
)
from ..models.research import (
    DEFAULT_BUDGET_NAME,
    RESEARCH_BUDGETS,
    ResearchBudget,
)
from ..models.sources import Source
from ..places import Discovered
from ..prefetch import (
    DEFAULT_LIMIT,
    Prefetched,
    chosen,
    fetch_entries,
    fetch_source,
    geosearch_entry,
    prefetch_all,
    prefetch_issues,
    ranking_lang,
)
from ..ranking import query_checks, query_ranking, rank_candidates, ranked_day, ranking_issues
from ..recorded import from_environment
from ..research_constants import PREFETCH, RANKING
from ..result import Refusal, Result
from ..route import MAX_REPORTED_ITEMS
from ..runs import Document, DocumentRead, Run, document_read, open_run
from ..variants import proposal_pacing
from .support import (
    Selected,
    add_command,
    add_run_option,
    call_parameters,
    read_discovered,
    read_model,
    read_selected,
    revision_unchanged,
)

__all__ = ["add_subcommands"]

# How many ranked entries per topic a response names; the document holds all.
RANKED_IN_RESPONSE = 15


def _add_rank_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "rank-candidates",
        "Cut and order a day's discovered candidates per research topic (the cut and the order, D-78).",
    )
    parser.add_argument(
        "--day",
        type=int,
        default=1,
        help=(
            "The selected variant's day ranked (default: 1). Its span, its meal and its "
            "backups are read from the run's selection (D-88)."
        ),
    )
    parser.add_argument(
        "--places", default=None, help="A discovery pass in the run (default: the run's newest)."
    )
    parser.add_argument(
        "--budget",
        choices=sorted(RESEARCH_BUDGETS),
        default=DEFAULT_BUDGET_NAME,
        help=(
            "The research budget whose quotas set each topic's spans, one per retrieval "
            "(default: %(default)s). Rank on the budget the plan will be saved on."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_rank_candidates)


def _handle_rank_candidates(args: argparse.Namespace) -> Result:
    """Rank the day's candidates per topic and save the ranking as a revision over places.

    The day is the selected variant's: its span is what is ranked, and its meal
    and the stretches between its stops are what trigger the services (D-88).
    A run with no selection is refused -- research spends on the days the rider
    rides, which exist once one is chosen (procedure §5).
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
    day_plan = ranked_day(selected.variant, args.day)
    read, discovered = _read_places(run, args.places)
    budget = RESEARCH_BUDGETS[args.budget]

    ranked = _rank_and_write(run, args, selected, day_plan, read, discovered, budget)
    topics = _topic_rows(ranked.ranking)
    return Result.from_issues(
        "rank-candidates",
        _ranked_message(ranked, topics),
        _ranked_data(ranked, topics, budget, read),
        [*ranking_issues(day_plan, ranked.ranking), *revision_unchanged(ranked.document)],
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
    args: argparse.Namespace,
    selected: Selected,
    day_plan: DayPlan,
    read: DocumentRead,
    discovered: Discovered,
    budget: ResearchBudget,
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
        day=args.day,
        from_km=from_km,
        to_km=to_km,
        quotas=dict(budget.worker_quotas),
        budget=budget.name,
        places_path=places_relative,
        priority=priority,
        selected=day_plan,
        selection=selection_path,
        variant_id=selected.variant.variant_id,
        # The merge window at the pace the proposal was made at (A-18, D-85).
        meal_window_km=proposal_pacing(selected.proposal, request).merge_window_km,
        declined=preferences.declined_places if preferences else (),
    )
    version = run.next_number(RANKING, directory="places", numbering="version")
    ranking = ranking.model_copy(
        update={"version": version, "run_id": run.run_id, "created_at": datetime.now(UTC)}
    )
    document = run.write_revision(
        RANKING,
        ranking.model_dump(mode="json"),
        directory="places",
        parameters={**call_parameters(args, "day", "budget"), "from_km": from_km, "to_km": to_km},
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
                "ranked": len(ranked),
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
                "top": [
                    {
                        **_named(p),
                        "rank": p.rank,
                        "categories": p.categories,
                        "cluster": p.cluster,
                        # Always present, null where unset, so a `*` over the
                        # entries reads it (D-94).
                        "trigger": p.trigger,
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
            f"{t['worker']} {t['ranked']} ranked, {sum(t['cut'].values())} cut, "
            f"{len(t['clusters'])} clusters"
            for t in topics
        )
        + f"; {len(ranking.pass_by)} pass-by."
        + ("" if ranked.document.written else f" {ranked.document.stated}.")
    )


def _ranked_data(
    ranked: _Ranked, topics: list[dict[str, Any]], budget: ResearchBudget, read: DocumentRead
) -> dict[str, Any]:
    ranking = ranked.ranking
    to_see = ranking.topic("research-sights")
    return {
        "path": str(ranked.document.path),
        "version": ranking.version,
        "day": ranking.day,
        "from_km": ranked.from_km,
        "to_km": ranked.to_km,
        "budget": budget.name,
        "priority": ranked.priority,
        "selection": ranked.selection_path,
        "variant_id": ranking.variant_id,
        "places_read": read.to_dict(),
        "cluster_factor": ranking.cluster_factor,
        "topics": topics,
        "pass_by": [_named(to_see.place(ref)) for ref in ranking.pass_by] if to_see else [],
        "pass_by_omitted": ranking.pass_by_omitted,
        "note": (
            "Code ranks and the planner selects: a research plan carries the candidates it "
            "takes from this ranking, and a candidate out of order, cut or absorbed into a "
            "cluster states why in its note. The cut places stay in the ranking document."
        ),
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


def _add_prefetch(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "prefetch-references",
        "Fetch the ranked candidates' own Wikipedia and website references (the prefetch, D-80).",
    )
    parser.add_argument(
        "--ranking", default=None, help="A ranking in the run (default: the run's newest)."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_LIMIT,
        help="The most ranked candidates fetched for, in rank order (default: %(default)s).",
    )
    parser.add_argument(
        "--lang",
        default=None,
        help=(
            "The Wikipedia a wikidata-only candidate is read in (default: the language most "
            "of the ranking's wikipedia tags use, else en)."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_prefetch)


def _handle_prefetch(args: argparse.Namespace) -> Result:
    """Fetch, save each raw response and a Source per fetch, and report what it took."""
    command = "prefetch-references"
    run = open_run(args.run)
    read = document_read(run, RANKING, args.ranking)
    if read.path is None:
        return Result.input_error(
            command, "ranking_missing", "This run holds no ranking. Run rank-candidates first."
        )
    ranking = read_model(
        read.path, CandidateRanking, "ranking_unreadable", f"the ranking {read.path}"
    )
    lang = args.lang or ranking_lang(ranking)
    picked, geosearch, skipped = chosen(ranking, lang, args.limit)

    done, elapsed = _fetch(picked, lang, geosearch)
    fetched = done.fetched
    number = run.next_number(PREFETCH, directory="workers")
    names = {p.ref: p.name for p in picked}
    entries, sources = _store_fetches(run, fetched, number, names)
    geosearches = _store_geosearches(run, done, number)
    failed_searches = [e for e in map(geosearch_entry, geosearches) if e is not None]
    entries += failed_searches
    document = Prefetch(
        version=number,
        run_id=run.run_id,
        created_at=datetime.now(UTC),
        ranking=str(read.row["path"]) if read.row else str(read.path),
        ranking_version=ranking.version,
        limit=args.limit,
        fetched=entries,
        sources=sources,
        geosearches=geosearches,
        # A search two places at one coordinate shared is one request.
        made=len(fetched) + len({g.url for g in geosearches}),
        failed=sum(1 for fetch in fetched if not fetch.ok) + len({e.url for e in failed_searches}),
        elapsed_s=elapsed,
        skipped=skipped,
    )
    written = run.write_document(
        PREFETCH,
        document.model_dump(mode="json"),
        directory="workers",
        parameters={**call_parameters(args, "limit"), "lang": lang},
        derived_from=[
            document.ranking,
            *dict.fromkeys(path for e in entries for path in (e.raw, e.text) if path),
            *(g.raw for g in geosearches if g.raw),
        ],
    )
    return Result.from_issues(
        command,
        f"Prefetched {document.made} references for {len(picked)} ranked candidates in "
        f"{elapsed:.1f} s, {document.failed} failed"
        + (
            f"; {len(geosearches)} geosearched, "
            f"{sum(g.outcome == 'accepted' for g in geosearches)} found an article."
            if geosearches
            else "."
        ),
        _prefetch_data(document, written, read, lang, len(picked), names, elapsed),
        prefetch_issues(document.made, document.failed, entries),
    )


def _fetch(picked: list, lang: str, geosearch: set[str]) -> tuple[Prefetched, float]:
    """The picked candidates' references fetched, and how long that took."""
    started = time.perf_counter()
    # A replay answers in place of the HTTP call (D-100).
    replay = from_environment()
    done = (
        prefetch_all(
            picked,
            lang=lang,
            transport=replay.prefetch,
            sleep=replay.sleep,
            clock=replay.clock,
            geosearch=geosearch,
        )
        if replay is not None
        else prefetch_all(picked, lang=lang, geosearch=geosearch)
    )
    return done, round(time.perf_counter() - started, 3)


def _store_geosearches(run: Run, done: Prefetched, number: int) -> list[Geosearch]:
    """Each geosearch's record, its last response saved beside the fetches' (D-80)."""
    stored = []
    for index, record in enumerate(done.geosearches, start=1):
        body = done.bodies.get(record.candidate_ref)
        raw = None
        if body is not None:
            raw = run.write_document(
                "prefetch-raw",
                text=body,
                directory="workers/prefetch",
                discriminator=f"geosearch-{number}-{index}",
                suffix=".json",
                parameters={"url": record.url, "candidate_refs": [record.candidate_ref]},
            ).relative
        stored.append(record.model_copy(update={"raw": raw}))
    return stored


def _store_fetches(
    run: Run, fetched: list, number: int, names: dict[str, str]
) -> tuple[list[PrefetchedReference], list[Source]]:
    """Save each fetch's raw response and text, and a Source per fetch that returned one."""
    entries: list[PrefetchedReference] = []
    sources: list[Source] = []
    for index, fetch in enumerate(fetched, start=1):
        raw = None
        text = None
        source_id = None
        # Named for the fetch, which is what the source id names, not for the
        # first candidate it served: one chain's page serves every store of
        # it, and a file named after one store read as a wrong mapping to a
        # worker researching another.
        series = f"{fetch.kind}-{number}-{index}"
        if fetch.ok and fetch.body is not None:
            raw = run.write_document(
                "prefetch-raw",
                text=fetch.body,
                directory="workers/prefetch",
                discriminator=series,
                suffix=".json" if fetch.kind == "wikipedia" else ".html",
                parameters={"url": fetch.url, "candidate_refs": fetch.candidate_refs},
            ).relative
            if fetch.text:
                # The same page as the raw, stripped to what a person reads on
                # it, so the worker reads it here instead of fetching it again.
                text = run.write_document(
                    "prefetch-text",
                    text=fetch.text,
                    directory="workers/prefetch",
                    discriminator=series,
                    suffix=".md",
                    parameters={"url": fetch.url, "candidate_refs": fetch.candidate_refs},
                    derived_from=[raw],
                ).relative
            source_id = f"prefetch-{number}-{index}"
            sources.append(fetch_source(fetch, source_id, names))
        entries.extend(fetch_entries(fetch, source_id, raw, text))
    return entries, sources


def _prefetch_data(
    document: Prefetch,
    written: Document,
    read: DocumentRead,
    lang: str,
    candidates: int,
    names: dict[str, str],
    elapsed: float,
) -> dict[str, Any]:
    return {
        "path": str(written.path),
        "ranking_read": read.to_dict(),
        "lang": lang,
        # The monitoring: code's fetches beside the workers' retrievals, not
        # counted against A-17 (D-80).
        "made": document.made,
        "failed": document.failed,
        "elapsed_s": elapsed,
        "candidates": candidates,
        "skipped": len(document.skipped),
        # The linkless sights' geosearches (D-80): an accepted article's summary
        # is in ``fetched``; the record keeps every attempt and verdict.
        "geosearches": [
            {
                "candidate_ref": g.candidate_ref,
                "name": g.name,
                "outcome": g.outcome,
                "title": g.title,
                "attempts": len(g.attempts),
            }
            for g in document.geosearches
        ],
        "fetched": [
            {
                "candidate_ref": e.candidate_ref,
                "name": names.get(e.candidate_ref),
                "kind": e.kind,
                "ok": e.ok,
                "source_id": e.source_id,
                # Labelled: a Wikipedia line is crowd_sourced, never an answer.
                "first_line": e.first_line,
                "error": e.error,
            }
            for e in document.fetched
        ],
        "note": (
            "A fetch is not a finding: the summaries reach the workers as sources the run "
            "holds, and the claim stays theirs. Wikipedia is crowd_sourced (D-29)."
        ),
    }


QUERY_RANKING = "query-ranking"


def _add_query_ranking(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_RANKING,
        "List a stored ranking's entries per topic: its order past the response's top, or "
        "where a named place stands.",
    )
    parser.add_argument(
        "--ranking", default=None, help="A ranking in the run (default: the run's newest)."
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
        default=None,
        help=(
            "Words a place's name contains, folded for case and diacritics: every entry it "
            "matches, ranked, cut or absorbed into a cluster."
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
    """A page of the stored ranking, or where named places stand in it (D-02c, D-78, D-94).

    The ranking document holds every entry; ``rank-candidates`` returns each
    topic's top. This reads the rest without a script: the order past the top,
    and for a place the order does not hold, whether it was cut or absorbed
    into a cluster and which member stands for it. Nothing is written.
    """
    run = open_run(args.run)
    read = document_read(run, RANKING, args.ranking)
    if read.path is None:
        return Result.input_error(
            QUERY_RANKING,
            "ranking_missing",
            "This run holds no ranking. Run rank-candidates first.",
        )
    ranking = read_model(
        read.path, CandidateRanking, "ranking_unreadable", f"the ranking {read.path}"
    )
    query_checks(ranking, args.topic, args.from_rank)
    found = query_ranking(
        ranking,
        topic=args.topic,
        from_rank=args.from_rank,
        name=args.name,
        refs=list(args.ref or []),
        limit=MAX_REPORTED_ITEMS,
    )
    topics = found.to_dict()
    prefetch_state = _with_first_lines(run, read, topics)
    lookup = args.name is not None or bool(args.ref)
    message = (
        "; ".join(
            f"{t['worker']}: {t['matched']} match, {t['listed']} listed"
            if lookup
            else f"{t['worker']}: ranks {args.from_rank}+ of {t['ranked']}, {t['listed']} listed"
            + (f", next from {t['next_rank']}" if t["next_rank"] else "")
            for t in found.topics
        )
        + "."
    )
    data = {
        "ranking_read": read.to_dict(),
        "day": ranking.day,
        "filters": {
            "topic": args.topic,
            "from_rank": None if lookup else args.from_rank,
            "name": args.name,
            "refs": list(args.ref or []),
        },
        "prefetch": prefetch_state,
        **topics,
    }
    return Result.from_issues(QUERY_RANKING, message, data, [])


def _with_first_lines(run: Run, read: DocumentRead, found: dict[str, Any]) -> str:
    """Each entry's prefetched ``first_line``, from the run's newest prefetch of this ranking.

    §4.1's question names each candidate with its first line, and a run joined
    the two by script from the prefetch's response. A prefetch of another
    ranking is left out, as the briefs leave it out (D-79): its lines would
    describe another candidate set. The line is a Wikipedia sentence or a
    website's title, crowd_sourced or unknown, never an answer (D-29); None
    where nothing was fetched for the entry. Returns the prefetch's state.
    """
    row = run.latest_document(PREFETCH)
    if row is None:
        return "not_run"
    try:
        prefetch = Prefetch.model_validate_json((run.path / str(row["path"])).read_text("utf-8"))
    except (OSError, ValueError):
        return "not_run"
    ranking = str(read.row["path"]) if read.row else str(read.path)
    if prefetch.ranking != ranking:
        return "other_ranking"
    # The fetches are in the prefetch's order, Wikipedia before a website.
    lines: dict[str, str] = {}
    for entry in prefetch.fetched:
        if entry.ok and entry.first_line and entry.candidate_ref not in lines:
            lines[entry.candidate_ref] = entry.first_line
    for topic in found.get("topics", []):
        for entry in topic.get("entries", []):
            entry["first_line"] = lines.get(entry["ref"])
    return "used"


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_rank_candidates(subparsers)
    _add_query_ranking(subparsers)
    _add_prefetch(subparsers)
