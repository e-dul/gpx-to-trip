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
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from ..models import (
    DEFAULT_BUDGET_NAME,
    RESEARCH_BUDGETS,
    CandidateRanking,
    Prefetch,
    PrefetchedReference,
    RankedPlace,
    Source,
)
from ..pacing import TripPacing, trip_pacing
from ..prefetch import DEFAULT_LIMIT, host, prefetch, references
from ..ranking import query_ranking, rank_candidates
from ..research import PREFETCH, RANKING
from ..result import Issue, Result
from ..route import MAX_REPORTED_ITEMS
from ..runs import document_read, open_run
from ..stages import detour_speed_kmh
from ..stops import AREA_STRETCH_H
from .support import (
    add_command,
    add_run_option,
    call_parameters,
    read_discovered,
    read_selected,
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
    command = "rank-candidates"
    run = open_run(args.run)
    selected = read_selected(run, command)
    if isinstance(selected, Result):
        if selected.issues and selected.issues[0].code == "selection_missing":
            return Result.input_error(
                command,
                "ranking_without_selection",
                "This run holds no selection. Run propose-stages and select-variant first: "
                "the ranking takes the selected day's span, and its meal and backups trigger "
                "the services (D-88).",
            )
        return selected
    day_plan = next((d for d in selected.variant.days if d.day == args.day), None)
    if day_plan is None:
        return Result.input_error(
            command,
            "ranking_day_not_selected",
            f"The selected variant {selected.variant.variant_id} has "
            f"{len(selected.variant.days)} day(s) and no day {args.day}.",
        )
    read = document_read(run, "places", args.places)
    if read.path is None:
        return Result.input_error(
            command,
            "places_unreadable",
            "This run holds no discovery pass. Run find-places-along-route first.",
        )
    try:
        discovered = read_discovered(run, read.path)
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            command, "places_unreadable", f"Could not read the pass {read.path}: {exc}"
        )
    from_km, to_km = day_plan.start_km, day_plan.end_km

    budget = RESEARCH_BUDGETS[args.budget]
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
        meal_window_km=AREA_STRETCH_H
        * detour_speed_kmh(
            TripPacing.from_assumptions(selected.proposal.pacing) or trip_pacing(request)
        ),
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

    issues: list[Issue] = []
    services = ranking.topic("research-services")
    if day_plan.backups is None:
        issues.append(
            Issue(
                code="ranking_without_backups",
                severity="warning",
                message=(
                    f"Day {day_plan.day} of the selection carries no backups: it was proposed "
                    "before 0.14.0 or without a discovery pass. Only its meal triggers a "
                    "service; propose-stages and select-variant again for the rest (D-88)."
                ),
                detail={"day": day_plan.day},
            )
        )
    elif services is not None:
        empty = [s for s in services.thin_stretches if s.found == 0]
        if empty:
            issues.append(
                Issue(
                    code="stretch_without_backups",
                    severity="info",
                    message=(
                        f"{len(empty)} stretch(es) between day {day_plan.day}'s stops hold no "
                        "food or supplies discovered: "
                        + ", ".join(f"km {s.from_km:g}-{s.to_km:g}" for s in empty[:10])
                        + ". Nothing to research there; the report lists them."
                    ),
                    detail={"stretches": [s.model_dump() for s in empty[:20]]},
                )
            )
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
                "minor_kinds_cut": topic.minor_kinds_cut,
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
                        **({"trigger": p.trigger} if p.trigger else {}),
                    }
                    for p in ranked[:RANKED_IN_RESPONSE]
                ],
            }
        )
    to_see = ranking.topic("research-sights")
    data = {
        "path": str(document.path),
        "version": version,
        "day": ranking.day,
        "from_km": from_km,
        "to_km": to_km,
        "budget": budget.name,
        "priority": priority,
        "selection": selection_path,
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
    message = (
        f"Ranked day {ranking.day}, km {from_km:g}-{to_km:g}: "
        + "; ".join(
            f"{t['worker']} {t['ranked']} ranked, {sum(t['cut'].values())} cut, "
            f"{len(t['clusters'])} clusters"
            for t in topics
        )
        + f"; {len(ranking.pass_by)} pass-by."
    )
    return Result.from_issues(command, message, data, issues)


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


def _in_rank_order(ranking: CandidateRanking) -> list[RankedPlace]:
    """Every topic's ranked entries interleaved by rank, each place once."""
    seen: set[str] = set()
    ordered = []
    for _, _, place in sorted(
        (p.rank or 0, index, p)
        for index, topic in enumerate(ranking.topics)
        for p in topic.ranked()
    ):
        if place.ref not in seen:
            seen.add(place.ref)
            ordered.append(place)
    return ordered


def _lang(ranking: CandidateRanking) -> str:
    tags = Counter(
        p.tags["wikipedia"].partition(":")[0]
        for topic in ranking.topics
        for p in topic.places
        if ":" in p.tags.get("wikipedia", "")
    )
    return tags.most_common(1)[0][0] if tags else "en"


def _handle_prefetch(args: argparse.Namespace) -> Result:
    """Fetch, save each raw response and a Source per fetch, and report what it took."""
    command = "prefetch-references"
    run = open_run(args.run)
    read = document_read(run, RANKING, args.ranking)
    if read.path is None:
        return Result.input_error(
            command, "ranking_missing", "This run holds no ranking. Run rank-candidates first."
        )
    try:
        ranking = CandidateRanking.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            command, "ranking_unreadable", f"Could not read the ranking {read.path}: {exc}"
        )
    if args.limit < 1:
        return Result.input_error(command, "prefetch_limit_invalid", "--limit is at least 1.")
    lang = args.lang or _lang(ranking)

    ordered = _in_rank_order(ranking)
    with_references = [p for p in ordered if references(p, lang)]
    chosen = with_references[: args.limit]
    skipped = [p.ref for p in ordered if p not in chosen]

    started = time.perf_counter()
    fetched = prefetch(chosen, lang=lang)
    elapsed = round(time.perf_counter() - started, 3)

    number = run.next_number(PREFETCH, directory="workers")
    names = {p.ref: p.name for p in chosen}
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
            served = ", ".join(names.get(ref) or ref for ref in fetch.candidate_refs)
            sources.append(
                Source(
                    id=source_id,
                    title=fetch.title or fetch.url,
                    publisher="Wikipedia" if fetch.kind == "wikipedia" else host(fetch.url),
                    url=fetch.url,
                    retrieved_at=fetch.retrieved_at,
                    claim=f"identity of {served}",
                    tier="crowd_sourced" if fetch.kind == "wikipedia" else "unknown",
                    limitations=(
                        "Fetched by code from the place's own OpenStreetMap reference (the prefetch, D-80). "
                        "It says what the page says; nothing about hours or access on the ride "
                        "date."
                    ),
                    candidate_refs=list(fetch.candidate_refs),
                )
            )
        # One entry per candidate the fetch served, so a brief finds each
        # candidate's summary; they share the one source and the one raw.
        entries.extend(
            PrefetchedReference(
                candidate_ref=ref,
                kind=fetch.kind,  # type: ignore[arg-type]
                url=fetch.url,
                ok=fetch.ok,
                source_id=source_id,
                raw=raw,
                text=text,
                title=fetch.title,
                first_line=fetch.first_line,
                extract=fetch.extract,
                error=fetch.error,
                elapsed_s=fetch.elapsed_s,
            )
            for ref in fetch.candidate_refs
        )

    ranking_relative = str(read.row["path"]) if read.row else str(read.path)
    document = Prefetch(
        version=number,
        run_id=run.run_id,
        created_at=datetime.now(UTC),
        ranking=ranking_relative,
        ranking_version=ranking.version,
        limit=args.limit,
        fetched=entries,
        sources=sources,
        made=len(fetched),
        failed=sum(1 for fetch in fetched if not fetch.ok),
        elapsed_s=elapsed,
        skipped=skipped,
    )
    written = run.write_document(
        PREFETCH,
        document.model_dump(mode="json"),
        directory="workers",
        parameters={**call_parameters(args, "limit"), "lang": lang},
        derived_from=[
            ranking_relative,
            *dict.fromkeys(path for e in entries for path in (e.raw, e.text) if path),
        ],
    )

    issues: list[Issue] = []
    if document.failed:
        issues.append(
            Issue(
                code="prefetch_failed",
                severity="warning",
                message=(
                    f"{document.failed} of {document.made} fetches failed. Their candidates' "
                    "references are still the brief's starting points, for the worker to "
                    "open within its quota."
                ),
                detail={
                    "failures": [
                        {"candidate_ref": e.candidate_ref, "url": e.url, "error": e.error}
                        for e in entries
                        if not e.ok
                    ][:20]
                },
            )
        )
    data = {
        "path": str(written.path),
        "ranking_read": read.to_dict(),
        "lang": lang,
        # The monitoring: code's fetches beside the workers' retrievals, not
        # counted against A-17 (D-80).
        "made": document.made,
        "failed": document.failed,
        "elapsed_s": elapsed,
        "candidates": len(chosen),
        "skipped": len(skipped),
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
            for e in entries
        ],
        "note": (
            "A fetch is not a finding: the summaries reach the workers as sources the run "
            "holds, and the claim stays theirs. Wikipedia is crowd_sourced (D-29)."
        ),
    }
    message = (
        f"Prefetched {document.made} references for {len(chosen)} ranked candidates in "
        f"{elapsed:.1f} s, {document.failed} failed."
    )
    return Result.from_issues(command, message, data, issues)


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
    try:
        ranking = CandidateRanking.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            QUERY_RANKING, "ranking_unreadable", f"Could not read the ranking {read.path}: {exc}"
        )
    workers = [t.worker for t in ranking.topics]
    if args.topic is not None and args.topic not in workers:
        return Result.input_error(
            QUERY_RANKING,
            "unknown_topic",
            f"The ranking holds no topic {args.topic!r}; its topics are {', '.join(workers)}.",
        )
    if args.from_rank < 1:
        return Result.input_error(QUERY_RANKING, "from_rank_invalid", "--from-rank is at least 1.")
    found = query_ranking(
        ranking,
        topic=args.topic,
        from_rank=args.from_rank,
        name=args.name,
        refs=list(args.ref or []),
        limit=MAX_REPORTED_ITEMS,
    )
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
        **found.to_dict(),
    }
    return Result.from_issues(QUERY_RANKING, message, data, [])


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_rank_candidates(subparsers)
    _add_query_ranking(subparsers)
    _add_prefetch(subparsers)
