"""The prefetch's records: what a fetch becomes in the run (D-80, R-05).

A fetch that answered is a ``Source``, dated by the fetch (D-12); each
candidate it served gets a ``PrefetchedReference``; a geosearch refused after
its retry is a failed fetch; the failures are one ``Issue``. Pure: the run
assigns the source ids and saves the files.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime

from gpx_to_trip.constants.network import REFUSED_STATUSES
from gpx_to_trip.models.prefetch import (
    FetchRefusal,
    Geosearch,
    HomepageLeft,
    Prefetch,
    PrefetchedReference,
)
from gpx_to_trip.models.ranking import CandidateRanking, RankedPlace
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.prefetch.fetch import host, ranking_lang
from gpx_to_trip.prefetch.geosearch import linkless
from gpx_to_trip.types.network import Earlier, Fetched, Prefetched
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue

__all__ = [
    "article_searches",
    "fetch_entries",
    "fetch_source",
    "first_lines",
    "geosearch_entry",
    "held_by",
    "prefetch_issues",
    "prefetch_record",
    "top_up_places",
]


def fetch_source(fetch: Fetched, source_id: str, names: Mapping[str, str | None]) -> Source:
    """The source record of one fetch that answered (R-05), dated by the fetch (D-12).

    A Wikipedia page is crowd-sourced; an operator's own site is ``unknown``
    until a worker weighs it (D-29). It says what the page says, nothing about
    hours or access on the ride date.
    """
    served = ", ".join(names.get(ref) or ref for ref in fetch.candidate_refs)
    return Source(
        id=source_id,
        title=fetch.title or fetch.url,
        publisher="Wikipedia" if fetch.kind == "wikipedia" else host(fetch.url),
        url=fetch.url,
        retrieved_at=fetch.retrieved_at,
        claim=f"identity of {served}",
        tier="crowd_sourced" if fetch.kind == "wikipedia" else "unknown",
        limitations=(
            "Fetched by code from the place's own reference (the prefetch, D-80). "
            "It says what the page says; nothing about hours or access on the ride "
            "date."
            if fetch.found_by == "tag"
            else "Found by code (the prefetch, D-80): a Wikipedia geosearch at the place's "
            "coordinate, the nearest article whose title shares a word of its name. "
            "OpenStreetMap names no article for it, so the page may be a neighbour's or "
            "a larger whole's. It says what the page says; nothing about hours or access "
            "on the ride date."
        ),
        candidate_refs=list(fetch.candidate_refs),
    )


def fetch_entries(
    fetch: Fetched, source_id: str | None, raw: str | None, text: str | None
) -> list[PrefetchedReference]:
    """One entry per candidate a fetch served, sharing its one source and one raw.

    So a brief finds each candidate's summary; ``raw`` and ``text`` are where
    the run wrote the response and its readable text, None where it holds none.
    A Wikipedia summary reached by the place's own tag answers ``identity``
    (``answered``): OpenStreetMap links the object to the article, or the place
    is known by it (D-123), and the article exists -- the tag and a fetch, no
    reading of the page (D-11).
    """
    answered = (
        "identity" if fetch.ok and fetch.kind == "wikipedia" and fetch.found_by == "tag" else None
    )
    return [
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
            found_by=fetch.found_by,  # type: ignore[arg-type]
            requested=fetch.requested,
            started_s=fetch.started_s,
            ended_s=fetch.ended_s,
            refusals=[
                FetchRefusal(
                    status=r.status,
                    retry_after=r.retry_after,
                    waited_s=r.waited_s,
                    over_ceiling=r.over_ceiling,
                )
                for r in fetch.refusals
            ],
            answered=answered,  # type: ignore[arg-type]
        )
        for ref in fetch.candidate_refs
    ]


def geosearch_entry(record: Geosearch) -> PrefetchedReference | None:
    """A geosearch refused after its retry, as a failed fetch; None for any other.

    So ``prefetch_failed`` names it as any failed fetch: the candidate stays
    without a page, unknown, not "no article" (D-80). A search that found no
    article it accepts is in the record only.
    """
    if record.outcome != "failed":
        return None
    last = record.attempts[-1] if record.attempts else None
    return PrefetchedReference(
        candidate_ref=record.candidate_ref,
        kind="wikipedia",
        url=record.url,
        ok=False,
        error=(last.error_code or last.error) if last else None,
        elapsed_s=round(sum(a.elapsed_s for a in record.attempts), 3),
        found_by="geosearch",
    )


def prefetch_issues(made: int, failed: int, entries: Sequence[PrefetchedReference]) -> list[Issue]:
    """The ``failed`` of ``made`` fetches: their references stay the brief's starting points."""
    if not failed:
        return []
    return [
        Issue(
            code="prefetch_failed",
            severity="warning",
            message=(
                f"{failed} of {made} fetches failed. Their candidates' "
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
    ]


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
            ref = candidate.place_ref
            if any(p.ref == ref for p in places):
                continue
            place = (ranked.place(ref) if ranked else None) or as_ranked(
                list(discovered.get(candidate.osm_key, [])), ref
            )
            if place is None:
                continue
            places.append(place)
            sights = ranked is not None and ranked.funnel == "places_to_see"
            if sights and place.name and linkless(place):
                geosearch.add(ref)
    return places, geosearch, ranking_lang(ranking)


def as_ranked(found: list[Place], ref: str) -> RankedPlace | None:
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


def held_by(
    calls: Iterable[tuple[str, Prefetch]],
) -> tuple[Earlier, dict, dict[str, Source]]:
    """What earlier prefetch calls hold: answered pages and geosearches (rule 2).

    ``calls`` are each call's document with its path, oldest first. Returns the
    index the fetch reads, each carried page's entry with the call that fetched
    it, and every source by id. A failed fetch is not held: the next call that
    needs it tries it again.
    """
    pages: dict[tuple[str, str], tuple[PrefetchedReference, str]] = {}
    searches: dict[str, tuple[Geosearch, str]] = {}
    sources: dict[str, Source] = {}
    for path, document in calls:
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


def prefetch_record(
    done: Prefetched,
    entries: list[PrefetchedReference],
    sources: list[Source],
    geosearches: list[Geosearch],
    *,
    number: int,
    run_id: str,
    created_at: datetime,
    ranking: str,
    ranking_version: int | None,
    research_plan: str | None,
    skipped: list[str],
    elapsed_s: float,
) -> Prefetch:
    """A prefetch call as its document, with what it made, carried and was refused.

    ``entries``, ``sources`` and ``geosearches`` are the call's as saved, each
    naming its files; a geosearch refused after its retry adds its failed
    entry. ``elapsed_s`` is the call's wall time.
    """
    failed = [e for e in map(geosearch_entry, geosearches) if e is not None]
    fetched = done.fetched
    return Prefetch(
        version=number,
        run_id=run_id,
        created_at=created_at,
        ranking=ranking,
        ranking_version=ranking_version,
        research_plan=research_plan,
        fetched=[*entries, *failed],
        sources=sources,
        geosearches=geosearches,
        # A search two places at one coordinate shared is one request.
        made=len(fetched) + done.searches_made,
        failed=sum(1 for fetch in fetched if not fetch.ok) + len({e.url for e in failed}),
        carried=len(done.carried),
        refused=sum(len(f.refusals) for f in fetched)
        + sum(
            1
            for g in geosearches
            for a in g.attempts
            if a.error_code is not None or a.status in REFUSED_STATUSES
        ),
        elapsed_s=elapsed_s,
        fetch_time_s=round(
            sum(f.elapsed_s for f in fetched)
            + sum(a.elapsed_s for g in geosearches for a in g.attempts),
            3,
        ),
        skipped=skipped,
        homepages=[HomepageLeft(candidate_ref=r, url=u, reason=w) for r, u, w in done.homepages],
    )


def wikipedia_pages(calls: Iterable[Prefetch]) -> dict[str, PrefetchedReference]:
    """Each place's fetched Wikipedia page that says what it is, by reference; ``calls`` newest first."""
    pages: dict[str, PrefetchedReference] = {}
    for call in calls:
        for entry in call.fetched:
            if entry.ok and entry.kind == "wikipedia" and entry.first_line:
                pages.setdefault(entry.candidate_ref, entry)
    return pages


def first_lines(calls: Iterable[Prefetch]) -> dict[str, str]:
    """Each candidate's prefetched ``first_line``, by reference; ``calls`` newest first."""
    lines: dict[str, str] = {}
    for call in calls:
        # The fetches are in the prefetch's order, Wikipedia before a website.
        for entry in call.fetched:
            if entry.ok and entry.first_line and entry.candidate_ref not in lines:
                lines[entry.candidate_ref] = entry.first_line
    return lines


def article_searches(calls: Iterable[Prefetch]) -> dict[str, str]:
    """How each geosearched candidate's search ended, by reference: ``found``, ``none``, ``failed``.

    ``none`` only where Wikipedia answered and no article near is the place's.
    A search one call failed and another had answered reads as the answer, so
    ``failed`` is a place no call has an answer for (D-80c).
    """
    ended: dict[str, str] = {}
    for call in calls:
        for search in call.geosearches:
            if search.outcome == "failed":
                ended.setdefault(search.candidate_ref, "failed")
            elif ended.get(search.candidate_ref, "failed") == "failed":
                ended[search.candidate_ref] = "found" if search.outcome == "accepted" else "none"
    return ended
