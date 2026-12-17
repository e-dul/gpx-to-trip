"""The prefetch's records: what a fetch becomes in the run (D-80, R-05).

A fetch that answered is a ``Source``, dated by the fetch (D-12); each
candidate it served gets a ``PrefetchedReference``; a geosearch refused after
its retry is a failed fetch; the failures are one ``Issue``. Pure: the run
assigns the source ids and saves the files.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from gpx_to_trip.models.prefetch import FetchRefusal, Geosearch, PrefetchedReference
from gpx_to_trip.models.sources import Source
from gpx_to_trip.prefetch.fetch import host
from gpx_to_trip.types.network import Fetched
from gpx_to_trip.types.result import Issue

__all__ = ["fetch_entries", "fetch_source", "geosearch_entry", "prefetch_issues"]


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
            "Fetched by code from the place's own OpenStreetMap reference (the prefetch, D-80). "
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
    (``answered``): OpenStreetMap links the object to the article, and the
    article exists -- the tag and a fetch, no reading of the page (D-11).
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
