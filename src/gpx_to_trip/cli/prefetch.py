"""The prefetch-references command: fetch the ranked candidates' own references (D-80)."""

from __future__ import annotations

import argparse
import time
from datetime import UTC, datetime
from typing import Any

from ..models.prefetch import Geosearch, Prefetch, PrefetchedReference
from ..models.ranking import CandidateRanking
from ..models.sources import Source
from ..prefetch import DEFAULT_LIMIT, Prefetched, chosen, prefetch_all, ranking_lang
from ..prefetch_records import fetch_entries, fetch_source, geosearch_entry, prefetch_issues
from ..recorded import from_environment
from ..research_constants import PREFETCH, RANKING
from ..result import Result
from ..runs import Document, DocumentRead, Run, document_read, open_run
from .support import (
    add_command,
    add_run_option,
    call_parameters,
    read_model,
)

__all__ = ["add_subcommands"]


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


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_prefetch(subparsers)
