"""The prefetch's records: a candidate's own tagged references, fetched by code (D-80)."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import (
    Field,
    NonNegativeFloat,
    PositiveInt,
)

from .base import StrictModel
from .sources import Source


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
    first_line: str | None = None
    extract: str | None = None
    error: str | None = None
    elapsed_s: NonNegativeFloat | None = None
    found_by: Literal["tag", "geosearch"] = Field(
        default="tag",
        description=(
            "How the page was reached: the place's own OpenStreetMap reference, or a "
            "Wikipedia geosearch at its coordinate whose article shares a word of its name "
            "(D-80)."
        ),
    )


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
    limit: PositiveInt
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
    elapsed_s: NonNegativeFloat
    skipped: list[str] = Field(
        default_factory=list,
        description="Ranked candidates past the limit, or carrying no reference, by ref.",
    )
