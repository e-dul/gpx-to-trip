"""A source record, and the period read out of its ``applies_to``."""

from __future__ import annotations

import datetime as dt
import re

from pydantic import (
    Field,
    field_validator,
)

from gpx_to_trip.models.base import SourceStatus, SourceTier, StrictModel

# What is read out of a source's free-text ``applies_to``. Nothing is inferred
# from the surrounding words: a period either carries dates or says nothing
# this code can test.
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_ISO_MONTH = re.compile(r"\b(\d{4}-\d{2})(?!-)")
_ISO_YEAR = re.compile(r"\b(\d{4})\b(?!-)")
# ISO 8601's month-day with no year (``--11-01``): a period the page states for
# every year, as a season's opening hours are.
_ISO_MONTH_DAY = re.compile(r"(?<![\d-])--(\d{2})-(\d{2})(?![\d-])")


class Source(StrictModel):
    """A record of one external source actually consulted.

    One record per retrieval, not per claim: ``claim`` says what planning role
    the retrieval served, and the per-claim wiring is the ``source_ids`` on the
    stop or overnight area that rests on it.

    Sources that turned out to be conflicting or inconclusive are recorded too,
    not only those supporting the final selection.

    ``status`` and ``tier`` answer different questions and are kept apart:
    ``status`` is what this plan did with the source, ``tier`` is what kind of
    source it is. Neither is a credibility score — a report states the tier and
    lets the reader weigh it rather than asserting a confidence this project
    cannot justify.
    """

    id: str
    title: str
    publisher: str | None = None
    url: str | None = None
    retrieved_at: dt.datetime | None = Field(
        default=None,
        description=(
            "When the page was read, in UTC. A worker writes the date alone (YYYY-MM-DD): it "
            "has no clock, and save-worker-result gives the save's time."
        ),
    )
    applies_to: str | None = Field(
        default=None,
        description=(
            "The date or period the information applies to, as ISO dates "
            "('2026-11-01 to 2027-03-31'), and nothing else. A period the page states "
            "for every year, with no year ('November to March'), as month-days: "
            "'--11-01/--03-31'. Null where the page states none; why it does not cover "
            "a date belongs in limitations."
        ),
    )
    claim: str | None = Field(
        default=None, description="The claim or planning decision this source informed."
    )
    status: SourceStatus = "used"
    tier: SourceTier = Field(
        default="unknown",
        description=(
            "What kind of source this is: the operator's or authority's own publication "
            "(official), a crowd-sourced dataset such as OpenStreetMap (crowd_sourced), "
            "a publication reporting on it (editorial), or a restatement of another source "
            "(derived). Left unknown rather than guessed."
        ),
    )
    original_id: str | None = Field(
        default=None,
        description=(
            "The source this one restates, required when the tier is derived. Several "
            "summaries of one original are not independent confirmation, and without this "
            "link they look like several sources."
        ),
    )
    limitations: str | None = None
    candidate_refs: list[str] = Field(
        default_factory=list,
        description=(
            "In a worker's result: the candidates this retrieval served, each as "
            "'<osm_type>/<osm_id>', or the candidate's name where it has no OSM reference. "
            "A retrieval serving two candidates names both and counts for both. Empty on a "
            "record no worker retrieved, such as discovery's register."
        ),
    )

    @field_validator("tier", mode="before")
    @classmethod
    def _tier_spelled_with_a_hyphen(cls, value: object) -> object:
        """``crowd-sourced`` is ``crowd_sourced``: one word, two spellings.

        Run ``20261207T162340Z``: a worker's ``crowd-sourced`` refused its whole
        result, and the planner saved a repair copy by hand (D-96).
        """
        return value.replace("-", "_") if isinstance(value, str) else value

    def covers(self, day: dt.date) -> bool | None:
        """Whether ``applies_to`` says this source covers ``day``.

        True, False, or **None for cannot be told** -- ``applies_to`` is free
        text, and text with no date in it says nothing either way. Reporting
        that as coverage would be D-04's fault applied to a period, and
        reporting it as a failure would call an unparsed note wrong.

        What is read: ISO dates in the text. Two or more mean the first and
        last bound a period; one means that day alone; a bare ``YYYY-MM``
        means that month, and a bare ``YYYY`` says nothing finer than the year
        and is read as that year. With no year at all, ISO month-days
        (``--11-01/--03-31``) bound a period repeated every year, wrapping
        the year's end; one means that day of every year.
        """
        return period_covers(self.applies_to, day)

    def verifies(self, day: dt.date | None) -> bool | None:
        """Whether this source verifies a claim for ``day``, in D-29's terms.

        A claim is verified by a source of tier ``official`` carrying it, with
        ``retrieved_at`` set and ``applies_to`` covering the date it is planned
        for. Anything short of official or unretrieved is False -- that is a
        lead, and the plan carries it as one. None means the bar cannot be
        tested: an official, retrieved source whose period says nothing, or a
        day with no date to test against. An official page retrieved in March
        stating summer hours is not verification for a November ride, and this
        is where that is noticed.

        A source whose ``status`` is not ``used`` is a lead whatever its tier:
        an inconclusive or conflicting page did not establish the claim, and
        its ``applies_to`` is often a sentence about why ("does not cover
        2026-11-14"), whose date ``covers`` would read as the period.
        """
        if self.tier != "official" or self.retrieved_at is None or self.status != "used":
            return False
        if day is None:
            return None
        return self.covers(day)


def period_covers(applies_to: str | None, day: dt.date) -> bool | None:
    """Whether a source's ``applies_to`` covers ``day``: :meth:`Source.covers`' reading."""
    dates = [dt.date.fromisoformat(match) for match in _ISO_DATE.findall(applies_to or "")]
    if len(dates) >= 2:
        return min(dates) <= day <= max(dates)
    if len(dates) == 1:
        return dates[0] == day
    months = _ISO_MONTH.findall(applies_to or "")
    if months:
        return day.strftime("%Y-%m") in months
    years = _ISO_YEAR.findall(applies_to or "")
    if years:
        return day.strftime("%Y") in years
    month_days = [(int(m), int(d)) for m, d in _ISO_MONTH_DAY.findall(applies_to or "")]
    if len(month_days) >= 2:
        start, end, today = month_days[0], month_days[-1], (day.month, day.day)
        if start <= end:
            return start <= today <= end
        return today >= start or today <= end
    if len(month_days) == 1:
        return month_days[0] == (day.month, day.day)
    return None
