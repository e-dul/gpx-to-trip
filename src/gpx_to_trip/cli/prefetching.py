"""The prefetch as the run records it, shared by the two commands that go online (D-80).

``prefetch-references`` fetches what research reads of a ranking; ``save-research-plan``
tops up its candidates' pages before writing the briefs. Both read the run's
earlier prefetches, carry what they hold, fetch the rest and record the call
here, so a page is fetched once per run and numbered as planned. A command
group imports no other group: this module is the one place both reach the
network from, and no other group imports it.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.support import contact_issues, pace_issues, shared_pace_of
from gpx_to_trip.constants.network import PREFETCH_ENVIRONMENT, TTL_GEOSEARCH
from gpx_to_trip.constants.research import PREFETCH
from gpx_to_trip.models.prefetch import Geosearch, Prefetch, PrefetchedReference
from gpx_to_trip.models.ranking import RankedPlace
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.sources import Source
from gpx_to_trip.prefetch.fetch import prefetch_all, search_early, store_homepage
from gpx_to_trip.prefetch.records import (
    fetch_entries,
    fetch_source,
    held_by,
    prefetch_issues,
    prefetch_record,
)
from gpx_to_trip.recorded import from_environment
from gpx_to_trip.response_cache import FileCache
from gpx_to_trip.runs import Run
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.network import Carried, Earlier, Prefetched
from gpx_to_trip.types.result import Issue

__all__ = [
    "WrittenPrefetch",
    "earlier_in_run",
    "local_facts_of",
    "search_ahead",
    "switched_off",
    "write_prefetch",
]


@dataclass(frozen=True)
class WrittenPrefetch:
    """A prefetch call as the run holds it: the record, where, and what to report."""

    document: Prefetch
    path: Path
    relative: str
    names: dict[str, str | None]
    lang: str
    issues: list[Issue]

    def message(self, candidates: int) -> str:
        d = self.document
        searches = d.geosearches
        cached = sum(g.cached_at is not None for g in searches)
        return (
            f"Prefetched {d.made} references for {candidates} candidates in {d.elapsed_s:.1f} s, "
            f"{d.failed} failed"
            + (f", {d.carried} carried from earlier calls" if d.carried else "")
            + (f", {d.refused} refused by a server" if d.refused else "")
            + (
                f"; {len(searches)} geosearched, "
                f"{sum(g.outcome == 'accepted' for g in searches)} found an article"
                + (f", {cached} answered from the cache." if cached else ".")
                if searches
                else "."
            )
        )

    def data(self, candidates: int) -> dict[str, Any]:
        return _prefetch_data(self.document, self.path, self.lang, candidates, self.names)


def switched_off() -> bool:
    """Whether the session has the prefetch off, for both commands that fetch."""
    return os.environ.get(PREFETCH_ENVIRONMENT, "").strip() == "off"


def earlier_in_run(run: Run) -> tuple[Earlier, dict, dict[str, Source]]:
    """What the run's prefetches already hold: answered pages and geosearches (rule 2).

    Returns the index the fetch reads, each carried page's entry with the call
    that fetched it, and every source by id. A failed fetch is not held: the
    next call that needs it tries it again.
    """
    calls = []
    for row in run.documents(PREFETCH):
        path = str(row.get("path"))
        try:
            calls.append((path, Prefetch.model_validate_json((run.path / path).read_text("utf-8"))))
        except (OSError, ValueError):
            continue
    return held_by(calls)


def local_facts_of(run: Run) -> LocalFacts | None:
    """The route's local facts from the run's request record; None where it holds none."""
    row = run.latest_document("request-record")
    if row is None:
        return None
    try:
        record = RequestRecord.model_validate_json((run.path / str(row["path"])).read_text("utf-8"))
    except (OSError, ValueError):
        return None
    return LocalFacts(record.request)


def write_prefetch(
    run: Run,
    places: list[RankedPlace],
    *,
    geosearch: set[str],
    lang: str,
    ranking: str,
    ranking_version: int | None,
    skipped: list[str],
    parameters: dict[str, Any],
    research_plan: str | None = None,
    planner_waits: bool = True,
) -> WrittenPrefetch:
    """Fetch ``places``' references the run does not hold yet, and record the call (D-80).

    Pages and geosearches an earlier call answered are carried, each entry
    naming the call it came from; a brand homepage the store covers is left
    (rule 7). The sources are numbered in the order the fetches were planned.
    Without ``planner_waits`` its searches give way to another command's (D-80b).
    """
    earlier, held, sources_before = earlier_in_run(run)
    started = time.perf_counter()
    done = _fetch(
        run,
        places,
        lang,
        geosearch,
        earlier,
        store_homepage(local_facts_of(run)),
        planner_waits,
    )
    elapsed = round(time.perf_counter() - started, 3)
    names = {p.ref: p.name for p in places}
    # Two calls of one run can end together, as a day's two parts do.
    with run.numbered_alone():
        number = run.next_number(PREFETCH, directory="workers")
        entries, sources = _store_fetches(run, done, number, names, held, sources_before)
        geosearches = _store_geosearches(run, done, number, held)
        document = prefetch_record(
            done,
            entries,
            sources,
            geosearches,
            number=number,
            run_id=run.run_id,
            created_at=datetime.now(UTC),
            ranking=ranking,
            ranking_version=ranking_version,
            research_plan=research_plan,
            skipped=skipped,
            elapsed_s=elapsed,
        )
        entries = document.fetched
        written = run.write_document(
            PREFETCH,
            document.model_dump(mode="json"),
            directory="workers",
            parameters=parameters,
            derived_from=[
                ranking,
                *([research_plan] if research_plan else []),
                *dict.fromkeys(
                    path for e in entries if not e.carried_from for path in (e.raw, e.text) if path
                ),
                *(g.raw for g in geosearches if g.raw),
                *dict.fromkeys(e.carried_from for e in entries if e.carried_from),
            ],
        )
    return WrittenPrefetch(
        document,
        written.path,
        written.relative,
        names,
        lang,
        [
            *prefetch_issues(document.made, document.failed, entries),
            *contact_issues(run, sent=document.made > 0),
            *pace_issues(run, done.pace_alone),
        ],
    )


def _fetch(
    run: Run,
    places: list[RankedPlace],
    lang: str,
    geosearch: set[str],
    earlier: Earlier,
    homepage: Callable[[RankedPlace, str], str | None],
    planner_waits: bool,
) -> Prefetched:
    """The places' references fetched, a geosearch from the cache beside the runs where it holds it.

    A replay answers in place of the HTTP call, the cache off (D-100).
    """
    replay = from_environment()
    if replay is not None:
        return prefetch_all(
            places,
            lang=lang,
            transport=replay.prefetch,
            sleep=replay.sleep,
            clock=replay.clock,
            geosearch=geosearch,
            earlier=earlier,
            homepage=homepage,
        )
    return prefetch_all(
        places,
        lang=lang,
        geosearch=geosearch,
        earlier=earlier,
        homepage=homepage,
        cache=_geosearch_cache(run),
        shared=shared_pace_of(run),
        planner_waits=planner_waits,
    )


def _geosearch_cache(run: Run) -> FileCache:
    """Wikipedia's answers to geosearches, kept beside the runs (D-80c)."""
    return FileCache(run.path.parent / ".cache" / "wikipedia", ttl=TTL_GEOSEARCH)


def search_ahead(
    run: Run, places: list[RankedPlace], lang: str
) -> tuple[dict[str, int], list[Issue]]:
    """Geosearch ``places`` into the cache beside the runs, and nothing into the run (D-80c).

    A replay has no cache to fill, so it searches for none (D-100).
    """
    if from_environment() is not None:
        return {"searches": 0, "cached": 0, "answered": 0, "failed": 0}, []
    done = search_early(places, lang=lang, cache=_geosearch_cache(run), shared=shared_pace_of(run))
    return (
        {
            "searches": done.searches,
            "cached": done.cached,
            "answered": done.answered,
            "failed": done.failed,
        },
        [*contact_issues(run, sent=done.sent > 0), *pace_issues(run, done.pace_alone)],
    )


def _store_geosearches(run: Run, done: Prefetched, number: int, held: dict) -> list[Geosearch]:
    """Each geosearch's record, its last response saved beside the fetches' (D-80).

    A search judged again from an earlier call's articles names that call.
    """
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
        carried = held["searches"].get(record.url) if not record.attempts else None
        stored.append(
            record.model_copy(update={"raw": raw, "carried_from": carried[1] if carried else None})
        )
    return stored


def _store_fetches(
    run: Run,
    done: Prefetched,
    number: int,
    names: dict[str, str | None],
    held: dict,
    sources_before: dict[str, Source],
) -> tuple[list[PrefetchedReference], list[Source]]:
    """Save each fetch's raw response and text, and a Source per fetch that returned one.

    In the order planned. A carried page is an entry per candidate naming the
    call that fetched it, its source copied in, so a brief reads one record.
    """
    entries: list[PrefetchedReference] = []
    sources: list[Source] = []
    index = 0
    for item in done.planned:
        if isinstance(item, Carried):
            entry, origin = held["pages"][item.key]
            for ref in item.candidate_refs:
                entries.append(
                    entry.model_copy(
                        update={
                            "candidate_ref": ref,
                            "carried_from": origin,
                            "started_s": None,
                            "ended_s": None,
                            "refusals": [],
                        }
                    )
                )
            source = sources_before.get(entry.source_id or "")
            if source is not None and all(s.id != source.id for s in sources):
                sources.append(source)
            continue
        fetch = item
        index += 1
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
    path: Path,
    lang: str,
    candidates: int,
    names: dict[str, str | None],
) -> dict[str, Any]:
    return {
        "path": str(path),
        "lang": lang,
        # The monitoring: code's fetches beside the workers' retrievals, not
        # counted against A-17 (D-80).
        "made": document.made,
        "failed": document.failed,
        "carried": document.carried,
        "refused": document.refused,
        "elapsed_s": document.elapsed_s,
        "fetch_time_s": document.fetch_time_s,
        "candidates": candidates,
        "skipped": len(document.skipped),
        "homepages_left": [
            {"candidate_ref": h.candidate_ref, "name": names.get(h.candidate_ref), "url": h.url}
            for h in document.homepages
        ],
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
                "carried": e.carried_from is not None,
            }
            for e in document.fetched
        ],
        "note": (
            "A fetch is not a finding: the summaries reach the workers as sources the run "
            "holds, and the claim stays theirs. Wikipedia is crowd_sourced (D-29)."
        ),
    }
