"""The prefetch's records: a candidate's own tagged references, fetched by code (D-80)."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveInt,
)

from gpx_to_trip.models.base import StrictModel
from gpx_to_trip.models.sources import Source


class FetchRefusal(StrictModel):
    """A server's refusal of one request of a fetch, and what was done about it (D-80).

    The closest existing type is ``GeosearchAttempt``, one request of a
    geosearch; a page's fetch keeps only its outcome, so a refusal its retry
    then answered would leave no trace.
    """

    status: int | None = None
    retry_after: str | None = Field(
        default=None, description="The Retry-After the refusal carried, as the server sent it."
    )
    waited_s: NonNegativeFloat | None = Field(
        default=None, description="The wait before the retry; null where none was made."
    )
    over_ceiling: bool = Field(
        default=False,
        description="The server asked a longer wait than the prefetch's ceiling: not retried.",
    )


class PrefetchedReference(StrictModel):
    """One fetch of a candidate's own tagged reference (D-80).

    The closest existing type is ``Source``, which a fetch also writes; it
    cannot hold what the fetch returned for a reader to act on -- the first
    line and the extract -- or which candidate and tag it was fetched for, and
    a fetch that failed has no source at all.
    """

    candidate_ref: str
    kind: Literal["wikipedia", "website"]
    url: str
    ok: bool
    source_id: str | None = None
    raw: str | None = Field(default=None, description="The saved response, inside the run.")
    text: str | None = Field(
        default=None,
        description=(
            "A website's readable text and links, saved inside the run beside the raw "
            "response: markup stripped, nothing extracted (D-80)."
        ),
    )
    title: str | None = None
    first_line: str | None = Field(
        default=None,
        description=(
            "What the page says the place is: a summary's extract unsplit, cut at a word "
            "past 300 characters with «…»; a website's meta description (D-80)."
        ),
    )
    extract: str | None = None
    error: str | None = None
    elapsed_s: NonNegativeFloat | None = None
    found_by: Literal["tag", "geosearch"] = Field(
        default="tag",
        description=(
            "How the page was reached: the place's own reference, or a "
            "Wikipedia geosearch at its coordinate whose article shares a word of its name "
            "(D-80)."
        ),
    )
    requested: str | None = Field(
        default=None,
        description=(
            "The reference as planned where the fetch read another URL: a wikidata: entity "
            "resolved to its article. A later call of the run carries the page by it."
        ),
    )
    carried_from: str | None = Field(
        default=None,
        description=(
            "The earlier prefetch of the run that fetched this page, which this call served "
            "again with no request; null for a page fetched in this call (D-80)."
        ),
    )
    started_s: NonNegativeFloat | None = Field(
        default=None, description="When the fetch started, in seconds from the call's start."
    )
    ended_s: NonNegativeFloat | None = Field(
        default=None, description="When the fetch ended, in seconds from the call's start."
    )
    refusals: list[FetchRefusal] = Field(default_factory=list)
    answered: Literal["identity"] | None = Field(
        default=None,
        description=(
            "The claim this page settles confirmed: identity, for a Wikipedia summary reached "
            "by the place's own wikipedia or wikidata tag -- OpenStreetMap links the object "
            "to the article, or the place is known by it, and the article exists. A geosearched page and a website answer "
            "nothing (D-80)."
        ),
    )


class HomepageLeft(StrictModel):
    """A chain's homepage the prefetch left to the local-facts store, and why (D-80, D-101)."""

    candidate_ref: str
    url: str
    reason: str


class GeosearchAttempt(StrictModel):
    """One request of a geosearch: what the search service answered, and when (D-80).

    The closest existing type is ``PrefetchedReference``, one per fetch; it
    cannot hold a refused attempt that a retry then answered, which is what
    the search service's stability is read from.
    """

    at: dt.datetime
    status: int | None = Field(
        default=None, description="The HTTP status; null where no answer came back."
    )
    error_code: str | None = Field(
        default=None,
        description="The API's own error code, such as cirrussearch-too-busy-error.",
    )
    error: str | None = None
    elapsed_s: NonNegativeFloat
    retry_after: str | None = Field(
        default=None, description="The Retry-After a refusal carried, as the server sent it."
    )
    waited_s: NonNegativeFloat | None = Field(
        default=None, description="The wait before the retry this refusal drew; null for none."
    )
    over_ceiling: bool = Field(
        default=False,
        description="Refused, asking a longer wait than the prefetch's ceiling: not retried.",
    )


class GeosearchArticle(StrictModel):
    """One article a geosearch returned, and the name rule's verdict on it (D-80).

    The closest existing type is ``Source``, and it cannot hold an article that
    was never fetched, nor why the rule did not take it.
    """

    title: str
    dist_m: NonNegativeFloat
    accepted: bool
    reason: Literal["no_shared_word", "parish", "settlement", "nearer_accepted"] | None = Field(
        default=None,
        description=(
            "Why it was not accepted: its title shares no word of the place's name, it "
            "is a parish's or a settlement's, or a nearer article was accepted. Null when "
            "accepted."
        ),
    )


class Geosearch(StrictModel):
    """One Wikipedia geosearch for a linkless sight: the record V2 reviews (D-80).

    Kept whole, attempts and rejected articles included, so the service's
    stability and the name rule's accuracy can be read afterwards with no new
    call. The closest existing type is ``PrefetchedReference``, and it cannot
    hold a search that fetched nothing (``no_match``, ``empty``), which is most
    of them.
    """

    candidate_ref: str
    name: str
    lat: float
    lon: float
    radius_m: PositiveInt
    lang: str
    url: str
    attempts: list[GeosearchAttempt] = Field(default_factory=list)
    articles: list[GeosearchArticle] = Field(default_factory=list)
    outcome: Literal["accepted", "no_match", "empty", "failed"]
    title: str | None = Field(default=None, description="The accepted article's title.")
    raw: str | None = Field(default=None, description="The last saved response, inside the run.")
    carried_from: str | None = Field(
        default=None,
        description=(
            "The earlier prefetch of the run whose search at this coordinate was judged again, "
            "with no request; null for a search sent in this call."
        ),
    )
    cached_at: dt.datetime | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "When Wikipedia gave the answer, where the local cache held it and no request "
            "answered this call (D-80c); ``attempts`` has then only those refused before it."
        ),
    )


class Prefetch(StrictModel):
    """One prefetch-references call: what was fetched, what failed, what it took.

    Code, as discovery's queries are, so it is bounded and monitored rather
    than counted against A-17's cap (D-80).
    """

    version: PositiveInt = 1
    run_id: str | None = None
    created_at: dt.datetime | None = None
    ranking: str
    ranking_version: PositiveInt | None = None
    limit: PositiveInt | None = Field(
        default=None,
        description="A record from before D-80's per-topic scope: the most ranked candidates fetched for.",
    )
    research_plan: str | None = Field(
        default=None,
        description=(
            "The research plan whose candidates this call topped up (save-research-plan); "
            "null for a call on a ranking. Its briefs read this record (D-80)."
        ),
    )
    fetched: list[PrefetchedReference] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    geosearches: list[Geosearch] = Field(
        default_factory=list,
        description="The linkless sights' geosearches, in the order made (D-80).",
    )
    made: int = Field(
        ge=0,
        description=(
            "Fetches made; a URL two candidates share is one, a geosearch is one and the "
            "summary it accepted another."
        ),
    )
    failed: int = Field(ge=0)
    carried: int = Field(
        default=0, ge=0, description="Pages an earlier call of the run fetched, served again."
    )
    refused: int = Field(
        default=0,
        ge=0,
        description="Requests a server refused (429, 503, a busy search), retried or not.",
    )
    elapsed_s: NonNegativeFloat
    fetch_time_s: NonNegativeFloat | None = Field(
        default=None,
        description=(
            "The fetches' and searches' own times summed: beside elapsed_s, what ran "
            "alongside what, and what the waits took."
        ),
    )
    skipped: list[str] = Field(
        default_factory=list,
        description="Ranked candidates research does not read, or carrying no reference, by ref.",
    )
    homepages: list[HomepageLeft] = Field(
        default_factory=list,
        description="Chain homepages left unfetched, the store holding the brand's facts.",
    )
