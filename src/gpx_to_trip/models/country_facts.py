"""The store of local facts: one file per country, package data, each fact with its source.

What a ride date is in a country -- a public holiday, a day its trading ban
closes shops, a day they close early -- and what is known about its store
chains. Every fact is extracted from a page a run or the owner read, and lands
as a reviewed diff of the country's file; none is written by hand and none is
computed from a statute's rule (D-101). A run reads the store as package data,
never as a source it retrieved (D-06d).
"""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import Field, HttpUrl, field_validator, model_validator

from gpx_to_trip.models.base import StrictModel

__all__ = [
    "ChainFact",
    "ChainFacts",
    "CountryFacts",
    "CountryRules",
    "DateList",
    "DatedFact",
    "FactSource",
    "TradingBan",
    "YearFacts",
]


class FactSource(StrictModel):
    """Where a fact was read, and from what the extraction took it.

    The closest existing type is a run's ``SourceRecord``, and it cannot hold
    the invariant this exists for: **a fact outlives the run that read it**, so
    it carries its own page and date rather than an id into one run's register.
    """

    url: HttpUrl
    title: str = Field(min_length=1)
    retrieved: dt.date = Field(description="When the page was read.")
    extracted_from: str = Field(
        min_length=1,
        description=(
            "The run id the fact was established for -- from its research, or a page "
            "fetched for its dates -- or 'page' where the owner named the page."
        ),
    )
    quote: str | None = Field(
        default=None,
        description=(
            "The page's own words stating the fact, so a reviewer reads the date beside the "
            "line it came from. save-local-facts refuses a fact without them."
        ),
    )


class TradingBan(StrictModel):
    """A country's rule closing shops on some days: what it covers and when (D-101).

    The closest existing type is the ``supplies`` category in ``constants.places``, a
    set of OSM tags, and it cannot hold the invariant this exists for: **which
    places close is the country's law, sourced**, not the package's choice of
    what a cyclist buys food at.
    """

    covers: list[str] = Field(
        min_length=1,
        description="The OSM tags it covers, 'key=value': 'shop=supermarket'.",
    )
    days: list[Literal["sunday", "public_holiday"]] = Field(
        min_length=1,
        description=(
            "The days it closes them: every Sunday not a trading Sunday of the year, every "
            "public holiday."
        ),
    )
    exceptions: list[str] = Field(
        default_factory=list,
        description="What it exempts, in words: a petrol station, an owner serving alone.",
    )
    source: FactSource

    @field_validator("covers")
    @classmethod
    def _tags(cls, value: list[str]) -> list[str]:
        for tag in value:
            key, _, tag_value = tag.partition("=")
            if not key or not tag_value:
                raise ValueError(f"{tag!r} is not an OSM tag written 'key=value'")
        return value


class CountryRules(StrictModel):
    """The country's standing rules, read on every date of every year.

    The closest existing type is :class:`YearFacts`, and it cannot hold the
    invariant this exists for: **a rule holds across years**, while a dated
    list covers its own year only.
    """

    trading_ban: TradingBan | None = None


class DatedFact(StrictModel):
    """One date of a year's list, with its name where the source gives one, and its source.

    The closest existing type is a bare ``date``, and it cannot hold the
    invariant this exists for: **each date keeps the page that stated it**, so
    two runs establishing two dates from two pages merge into one list with
    both citations, and the name the source gave the day ("Independence Day")
    is what a reading says to the rider.
    """

    date: dt.date
    name: str | None = None
    source: FactSource


class DateList(StrictModel):
    """A year's dates of one kind, and whether a source lists the whole year.

    ``complete`` is true only where ``complete_source`` lists every such date of
    the year; then a date absent from the list is known not to be one.
    Otherwise an absent date is unknown (D-04).

    The closest existing type is a list of :class:`DatedFact`, and it cannot
    hold the invariant this exists for: **an absent date means "not one" only
    where a page lists the whole year**, so completeness and the page that
    makes it travel with the dates, apart from each date's own page.
    """

    dates: list[DatedFact] = Field(default_factory=list)
    complete: bool = False
    complete_source: FactSource | None = Field(
        default=None,
        description="The page listing the whole year, which makes the list complete.",
    )

    @model_validator(mode="after")
    def _complete_has_its_page(self) -> DateList:
        if self.complete != (self.complete_source is not None):
            raise ValueError(
                "a list is complete exactly where complete_source names the page listing the "
                "whole year"
            )
        days = [fact.date for fact in self.dates]
        if len(days) != len(set(days)):
            raise ValueError("a list holds each date once")
        return self


class YearFacts(StrictModel):
    """One year's dated lists. A fact covers its own year only.

    The closest existing type is :class:`CountryRules`, and it cannot hold the
    invariant this exists for: **a date belongs to its own year's lists**, each
    complete or not on its own, where a rule holds every year.
    """

    public_holidays: DateList | None = None
    trading_sundays: DateList | None = None
    early_closing: DateList | None = None


class ChainFact(StrictModel):
    """One thing known about a chain, in words: a lead about any of its shops, never verified.

    The closest existing type is a worker's claim finding, and it cannot hold
    the invariant this exists for: **a statement about every shop of a brand,
    never about one place**, so it can only ever be a lead for a shop (D-101).
    """

    statement: str = Field(min_length=1)
    on: dt.date | None = Field(
        default=None,
        description=(
            "The one date the statement is about («its markets open 08:30-20:30 on Sunday 6 "
            "December»): cited only for a ride on it. None for a standing rule of the chain."
        ),
    )
    source: FactSource

    def holds_on(self, day: dt.date | None) -> bool:
        """Whether the fact is about ``day``: a standing rule always, a dated one on its date.

        With no date to read against, a dated fact is not cited: it says nothing
        about a day nobody named.
        """
        return self.on is None or self.on == day


class ChainFacts(StrictModel):
    """What is known about one store chain in the country, matched on OSM's ``brand``.

    The closest existing type is a ``Place``'s tags, and it cannot hold the
    invariant this exists for: **the facts are the chain's, sourced, and the
    match is the brand**, so a shop's own tags never become a chain's facts.
    """

    brand_wikidata: str | None = Field(
        default=None, pattern=r"^Q\d+$", description="OSM's brand:wikidata, where mapped."
    )
    facts: list[ChainFact] = Field(min_length=1)


class CountryFacts(StrictModel):
    """One country's file of the store (D-101).

    The closest existing type is a run's ``SourceRecord`` register, and it
    cannot hold the invariant this exists for: **facts that outlive a run,
    reviewed before they land**, read by every run as package data and cited
    with their own pages, never as a source a run retrieved (D-06d).
    """

    country: str = Field(pattern=r"^[A-Z]{2}$")
    rules: CountryRules = Field(default_factory=CountryRules)
    years: dict[str, YearFacts] = Field(default_factory=dict)
    chains: dict[str, ChainFacts] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _dates_in_their_year(self) -> CountryFacts:
        for year, facts in self.years.items():
            if not (len(year) == 4 and year.isdigit()):
                raise ValueError(f"years[{year!r}] is not a year written YYYY")
            for kind in ("public_holidays", "trading_sundays", "early_closing"):
                held: DateList | None = getattr(facts, kind)
                for fact in held.dates if held else ():
                    if fact.date.year != int(year):
                        raise ValueError(
                            f"years[{year}].{kind} holds {fact.date}: a fact covers its own year"
                        )
                    if kind == "trading_sundays" and fact.date.weekday() != 6:
                        raise ValueError(
                            f"years[{year}].trading_sundays holds {fact.date}, not a Sunday"
                        )
        return self
