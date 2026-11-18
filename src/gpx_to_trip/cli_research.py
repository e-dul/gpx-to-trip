"""The subcommands of the research funnel before a plan: rank the candidates, prefetch.

``rank-candidates`` is stages 1 and 2 (D-78):
pure computation over a discovery pass, so re-ranking costs no query.
``prefetch-references`` is stage 3: code fetching a ranked candidate's own
tagged references, bounded and monitored rather than counted against A-17
(D-80). The research plan, the workers' results and the merge stay in
``cli_plan``.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from .cli_support import add_command, add_run_option, call_parameters, newest_request
from .models import (
    DEFAULT_BUDGET_NAME,
    RESEARCH_BUDGETS,
    CandidateRanking,
    Prefetch,
    PrefetchedReference,
    RankedPlace,
    Source,
)
from .prefetch import DEFAULT_LIMIT, host, prefetch, references
from .ranking import rank_candidates, read_ranking
from .research import PREFETCH, RANKING
from .result import Issue, Result
from .runs import document_read, open_run
from .stops import discovered_places

__all__ = ["add_subcommands"]

# How many ranked entries per topic a response names; the document holds all.
RANKED_IN_RESPONSE = 15


def _add_rank_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "rank-candidates",
        "Cut and order a day's discovered candidates per research topic (stages 1 and 2).",
    )
    parser.add_argument("--day", type=int, default=1, help="The day ranked (default: 1).")
    parser.add_argument(
        "--from-km", type=float, default=None, help="Start of the day's span (default: 0)."
    )
    parser.add_argument(
        "--to-km",
        type=float,
        default=None,
        help="End of the day's span (default: the route's length).",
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
    """Rank the day's candidates per topic and save the ranking as a revision over places."""
    command = "rank-candidates"
    run = open_run(args.run)
    read = document_read(run, "places", args.places)
    if read.path is None:
        return Result.input_error(
            command,
            "places_unreadable",
            "This run holds no discovery pass. Run find-places-along-route first.",
        )
    try:
        discovered = discovered_places(read.path)
        length_km = json.loads(read.path.read_text(encoding="utf-8")).get("length_km")
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            command, "places_unreadable", f"Could not read the pass {read.path}: {exc}"
        )
    from_km = args.from_km if args.from_km is not None else 0.0
    to_km = args.to_km if args.to_km is not None else length_km
    if to_km is None or to_km <= from_km:
        return Result.input_error(
            command,
            "ranking_span_invalid",
            f"The day's span km {from_km}-{to_km} is empty or unknown; give --from-km and --to-km.",
        )

    budget = RESEARCH_BUDGETS[args.budget]
    request, request_path = newest_request(run)
    preferences = request.preferences if request is not None else None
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
        resupply_every=preferences.resupply_every if preferences else None,
        speed_kmh=request.rider.avg_speed_kmh if request is not None else None,
        searched=set(discovered.radius_m),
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
        derived_from=[places_relative, *([request_path] if request_path else [])],
    )

    issues: list[Issue] = []
    if request_path is None:
        issues.append(
            Issue(
                code="ranking_without_request",
                severity="info",
                message=(
                    "The run holds no request record, so no interest_categories ordered the "
                    "ranking; every category is ranked alike (D-53)."
                ),
                detail={},
            )
        )
    if ranking.resupply_speed_kmh is not None:
        issues.append(
            Issue(
                code="ranking_resupply_from_minutes",
                severity="info",
                message=(
                    f"The rider's rhythm of {ranking.resupply_every.minutes:g} min "  # type: ignore[union-attr]
                    f"was cut into {ranking.resupply_every_km:g} km stretches at "
                    f"{ranking.resupply_speed_kmh:g} km/h, a flat-ground speed; on climbs a "
                    "stretch takes longer than the rider asked."
                ),
                detail={
                    "minutes": ranking.resupply_every.minutes,  # type: ignore[union-attr]
                    "km": ranking.resupply_every_km,
                    "speed_kmh": ranking.resupply_speed_kmh,
                },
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
                # Funnel B: the stretches the rider's rhythm cut, and the long
                # gaps a single place covers.
                "stretch_km": topic.stretch_km,
                "dependencies": [d.model_dump() for d in topic.dependencies],
                "near_reach": {
                    "count": len(topic.near_reach),
                    "places": [
                        _named(topic.place(ref)) for ref in topic.near_reach[:RANKED_IN_RESPONSE]
                    ],
                },
                "outside_span": topic.outside_span,
                "cluster_threshold": topic.cluster_threshold,
                # The dense kilometres and the near-misses, so the factor can be
                # fitted from the response (slice 8a).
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
        "resupply_every": (
            ranking.resupply_every.model_dump(exclude_none=True) if ranking.resupply_every else None
        ),
        "resupply_every_km": ranking.resupply_every_km,
        "resupply_speed_kmh": ranking.resupply_speed_kmh,
        "long_gap_km": ranking.long_gap_km,
        "places_read": read.to_dict(),
        "reach_offset_m": ranking.reach_offset_m,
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
        "Fetch the ranked candidates' own Wikipedia and website references (stage 3).",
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
        ranking = read_ranking(read.path)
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
        # worker researching another (slice 8a, second run).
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
                        "Fetched by code from the place's own OpenStreetMap reference (stage 3). "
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


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_rank_candidates(subparsers)
    _add_prefetch(subparsers)
