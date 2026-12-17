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

from gpx_to_trip.constants.network import PREFETCH_ENVIRONMENT, REFUSED_STATUSES
from gpx_to_trip.constants.research import PREFETCH
from gpx_to_trip.local_facts import chain_leads
from gpx_to_trip.models.prefetch import Geosearch, HomepageLeft, Prefetch, PrefetchedReference
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.prefetch.fetch import prefetch_all, ranking_lang
from gpx_to_trip.prefetch.geosearch import linkless
from gpx_to_trip.prefetch.page import homepage
from gpx_to_trip.prefetch.records import (
    fetch_entries,
    fetch_source,
    geosearch_entry,
    prefetch_issues,
)
from gpx_to_trip.recorded import from_environment
from gpx_to_trip.runs import Run
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.network import Carried, Earlier, Prefetched
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue

__all__ = [
    "WrittenPrefetch",
    "earlier_in_run",
    "local_facts_of",
    "store_homepage",
    "switched_off",
    "top_up_places",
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
        return (
            f"Prefetched {d.made} references for {candidates} candidates in {d.elapsed_s:.1f} s, "
            f"{d.failed} failed"
            + (f", {d.carried} carried from earlier calls" if d.carried else "")
            + (f", {d.refused} refused by a server" if d.refused else "")
            + (
                f"; {len(searches)} geosearched, "
                f"{sum(g.outcome == 'accepted' for g in searches)} found an article."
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
    pages: dict[tuple[str, str], tuple[PrefetchedReference, str]] = {}
    searches: dict[str, tuple[Geosearch, str]] = {}
    sources: dict[str, Source] = {}
    for row in run.documents(PREFETCH):
        path = str(row.get("path"))
        try:
            document = Prefetch.model_validate_json((run.path / path).read_text("utf-8"))
        except (OSError, ValueError):
            continue
        for entry in document.fetched:
            if entry.ok and entry.source_id:
                key = (entry.found_by, entry.requested or entry.url)
                pages.setdefault(key, (entry, entry.carried_from or path))
        for source in document.sources:
            sources.setdefault(source.id, source)
        for record in document.geosearches:
            if record.outcome != "failed":
                searches.setdefault(record.url, (record, record.carried_from or path))
    earlier = Earlier(
        fetches=set(pages), searches={url: record for url, (record, _) in searches.items()}
    )
    return earlier, {"pages": pages, "searches": searches}, sources


def store_homepage(local_facts: LocalFacts | None) -> Callable[[RankedPlace, str], str | None]:
    """Why a shop's website is left unfetched: its brand's homepage, the store holding it.

    A homepage is a website with no path. Left only where the store holds facts
    for the place's ``brand`` in the country of its stretch (D-101); with no
    country, no store file or no facts for the brand it is fetched, so a chain
    new to the store keeps a source. A shop's own page is always fetched: it
    carries that shop's hours (rule 7).
    """

    def why(place: RankedPlace, url: str) -> str | None:
        if local_facts is None:
            return None
        if not homepage(url):
            return None
        country = local_facts.country_at(place.at_km)
        if not chain_leads(place, country):  # type: ignore[arg-type]
            return None
        return (
            f"the homepage of {place.tags.get('brand')}, whose facts the store holds for {country}"
        )

    return why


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
) -> WrittenPrefetch:
    """Fetch ``places``' references the run does not hold yet, and record the call (D-80).

    Pages and geosearches an earlier call answered are carried, each entry
    naming the call it came from; a brand homepage the store covers is left
    (rule 7). The sources are numbered in the order the fetches were planned.
    """
    earlier, held, sources_before = earlier_in_run(run)
    started = time.perf_counter()
    done = _fetch(places, lang, geosearch, earlier, store_homepage(local_facts_of(run)))
    elapsed = round(time.perf_counter() - started, 3)
    number = run.next_number(PREFETCH, directory="workers")
    names = {p.ref: p.name for p in places}
    entries, sources = _store_fetches(run, done, number, names, held, sources_before)
    geosearches = _store_geosearches(run, done, number, held)
    failed_searches = [e for e in map(geosearch_entry, geosearches) if e is not None]
    entries += failed_searches
    fetched = done.fetched
    document = Prefetch(
        version=number,
        run_id=run.run_id,
        created_at=datetime.now(UTC),
        ranking=ranking,
        ranking_version=ranking_version,
        research_plan=research_plan,
        fetched=entries,
        sources=sources,
        geosearches=geosearches,
        # A search two places at one coordinate shared is one request.
        made=len(fetched) + done.searches_made,
        failed=sum(1 for fetch in fetched if not fetch.ok) + len({e.url for e in failed_searches}),
        carried=len(done.carried),
        refused=sum(len(f.refusals) for f in fetched)
        + sum(1 for g in geosearches for a in g.attempts if _refused(a)),
        elapsed_s=elapsed,
        fetch_time_s=round(
            sum(f.elapsed_s for f in fetched)
            + sum(a.elapsed_s for g in geosearches for a in g.attempts),
            3,
        ),
        skipped=skipped,
        homepages=[HomepageLeft(candidate_ref=r, url=u, reason=w) for r, u, w in done.homepages],
    )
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
        prefetch_issues(document.made, document.failed, entries),
    )


def _refused(attempt: Any) -> bool:
    return attempt.error_code is not None or attempt.status in REFUSED_STATUSES


def _fetch(
    places: list[RankedPlace],
    lang: str,
    geosearch: set[str],
    earlier: Earlier,
    homepage: Callable[[RankedPlace, str], str | None],
) -> Prefetched:
    """The places' references fetched; a replay answers in place of the HTTP call (D-100)."""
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
    return prefetch_all(places, lang=lang, geosearch=geosearch, earlier=earlier, homepage=homepage)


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


def top_up_places(
    plan: ResearchPlan,
    ranking: CandidateRanking,
    discovered: dict[tuple[str, int], list[Place]],
) -> tuple[list[RankedPlace], set[str], str]:
    """A plan's candidates as the prefetch reads them, the sights geosearched, the language.

    In the plan's order, each once; a candidate the ranking does not hold is
    read from discovery. A linkless sight is geosearched as the prefetch's
    picks are; never a service (D-80).
    """
    places: list[RankedPlace] = []
    geosearch: set[str] = set()
    for topic in plan.topics:
        ranked = ranking.topic(topic.worker)
        for candidate in topic.candidates:
            ref = candidate.ref()
            if any(p.ref == ref for p in places):
                continue
            place = (ranked.place(ref) if ranked else None) or _as_ranked(
                list(discovered.get((candidate.osm_type, candidate.osm_id), [])), ref
            )
            if place is None:
                continue
            places.append(place)
            sights = ranked is not None and ranked.funnel == "places_to_see"
            if sights and place.name and linkless(place):
                geosearch.add(ref)
    return places, geosearch, ranking_lang(ranking)


def _as_ranked(found: list[Place], ref: str) -> RankedPlace | None:
    """A discovered place as the prefetch reads one, for a candidate the ranking does not hold."""
    if not found:
        return None
    first = found[0]
    tags: dict[str, str] = {}
    for place in found:
        tags.update(place.tags)
    return RankedPlace(
        ref=ref,
        osm_type=first.osm_type,  # type: ignore[arg-type]
        osm_id=first.osm_id,
        name=first.name,
        categories=list(dict.fromkeys(place.category for place in found)),
        at_km=first.at_km,
        offset_m=first.offset_m,
        lat=first.lat,
        lon=first.lon,
        tags=tags,
    )
