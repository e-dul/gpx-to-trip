"""What a ride date is where the route is, read from the store of local facts (D-101).

``load`` reads one country's file of the package's store; ``day_facts`` reads
one date against it -- a public holiday or not, a trading-ban day or not, an
early closing or not, each unknown where the store does not say -- and
``LocalFacts`` reads the date at a kilometre of a request's route, through the
stretch it lies in (A-03). ``covered`` says whether a place is one a trading
ban may close: the tags the country's rule names, or, where the store holds no
rule for the country, the supplies category (D-101). ``chain_leads`` is what
the store knows about a place's chain: a lead, never a verified claim.

Strict throughout (D-04): a date whose status the store cannot place is
unknown, and so is every place a ban may cover on it.

Pure but for the store, which ``local_facts_store`` reads: no network, no run.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass, field

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.local_facts_store import load, store_countries
from gpx_to_trip.models.country_facts import CountryFacts, DateList
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stops import LocalFactCited
from gpx_to_trip.types.places import Place

__all__ = [
    "DayFacts",
    "LocalFacts",
    "chain_leads",
    "covered",
    "day_facts",
    "load",
    "run_days",
    "store_countries",
]

# What a trading ban may cover where the store holds no rule for the country,
# or the route no country: the supplies category's tags (D-101), so an unknown
# ban reads the shops it would close unknown rather than open.
_FALLBACK_COVERS: tuple[str, ...] = tuple(
    f"{key}={value}"
    for group in CATEGORIES["supplies"].groups
    for key, values in group.tags
    for value in values
)


@dataclass(frozen=True)
class DayFacts:
    """One date in one country, as the store reads it.

    ``holiday``, ``ban`` and ``early_closing`` are each True, False or None,
    unknown. ``unknown_why`` says why one is unknown; ``facts`` are the
    local facts each known answer rests on.

    The closest existing type is :class:`~gpx_to_trip.types.stops.Verdict`, one
    value read at one moment, and it cannot hold the invariant this exists
    for: **one date's status, read once for every place read on it**, with
    the ban's coverage beside it so each place is read against the same rule.
    """

    date: dt.date
    country: str | None
    holiday: bool | None
    ban: bool | None
    early_closing: bool | None
    covers: tuple[str, ...]
    unknown_why: str | None = None
    facts: tuple[LocalFactCited, ...] = field(default_factory=tuple)

    @property
    def status(self) -> str:
        """The day in one word: ban, early_closing, holiday, ordinary, or unknown."""
        if self.ban:
            return "ban"
        if self.early_closing:
            return "early_closing"
        if self.holiday:
            return "holiday"
        if None in (self.holiday, self.ban, self.early_closing):
            return "unknown"
        return "ordinary"

    def to_dict(self) -> dict[str, object]:
        return {
            "date": self.date.isoformat(),
            "country": self.country,
            "status": self.status,
            "holiday": self.holiday,
            "ban": self.ban,
            "early_closing": self.early_closing,
            "covers": list(self.covers),
            "unknown_why": self.unknown_why,
            "facts": [fact.model_dump(mode="json") for fact in self.facts],
        }

    @property
    def restricts(self) -> bool:
        """Whether the places a ban covers read unknown today: a ban, an early closing, or not known."""
        return self.ban is not False or self.early_closing is not False

    def restriction(self) -> str:
        """Why a covered place reads unknown on this date, in words."""
        where = self.country or "the route's country"
        on = self.date.strftime("%a %Y-%m-%d")
        if self.ban:
            return f"{on} is a trading-ban day in {where}, so its mapped hours do not hold"
        if self.early_closing:
            return f"{on} is a day shops close early in {where}, so its mapped hours do not hold"
        unknown = (
            "whether a trading ban closes shops"
            if self.ban is None
            else "whether shops close early"
            if self.early_closing is None
            else "the day's status"
        )
        return (
            f"{unknown} in {where} on {on} is unknown ({self.unknown_why}), so its mapped hours "
            "may not hold"
        )


def _listed(
    held: DateList | None, on: dt.date, what: str
) -> tuple[bool | None, LocalFactCited | None]:
    """Whether ``on`` is in a year's list: known where listed, or absent from a complete list."""
    if held is None:
        return None, None
    for fact in held.dates:
        if fact.date == on:
            return True, LocalFactCited.of(f"{on} is {fact.name or what}", fact.source)
    if held.complete and held.complete_source is not None:
        return False, LocalFactCited.of(
            f"{on} is not {what}: the list is the whole year's", held.complete_source
        )
    return None, None


def day_facts(country: str | None, on: dt.date, facts: CountryFacts | None = None) -> DayFacts:
    """What ``on`` is in ``country``, from the store, each answer unknown where it does not say.

    A public holiday or not is known where the year's list names the date or
    lists the whole year. A ban day follows the country's rule: a public
    holiday where the rule names holidays, a Sunday not among the year's
    trading Sundays where it names Sundays; unknown where either list it needs
    is. An early closing is known where the year's list names the date or
    lists the whole year. A fact covers its own year only.
    """
    if country is None:
        return DayFacts(
            on, None, None, None, None, _FALLBACK_COVERS, "the request names no country"
        )
    facts = facts if facts is not None else load(country)
    if facts is None:
        return DayFacts(
            on,
            country,
            None,
            None,
            None,
            _FALLBACK_COVERS,
            f"the store holds no facts for {country}",
        )
    year = facts.years.get(str(on.year))
    cited: list[LocalFactCited] = []
    why: list[str] = []

    holiday, fact = _listed(year.public_holidays if year else None, on, "a public holiday")
    if fact:
        cited.append(fact)
    early, fact = _listed(year.early_closing if year else None, on, "a day shops close early")
    if fact:
        cited.append(fact)
    if holiday is None:
        why.append(f"no complete list of {country}'s {on.year} public holidays")
    if early is None:
        why.append(f"no complete list of {country}'s {on.year} early closings")

    rule = facts.rules.trading_ban
    ban: bool | None
    if rule is None:
        ban = None
        why.append(f"the store holds no trading rule for {country}")
        covers = _FALLBACK_COVERS
    else:
        covers = tuple(rule.covers)
        answers: list[bool | None] = []
        if "public_holiday" in rule.days:
            answers.append(holiday)
        if "sunday" in rule.days and on.weekday() == 6:
            trading, fact = _listed(year.trading_sundays if year else None, on, "a trading Sunday")
            if fact:
                cited.append(fact)
            if trading is None:
                why.append(f"no complete list of {country}'s {on.year} trading Sundays")
            answers.append(None if trading is None else not trading)
        ban = True if True in answers else None if None in answers else False
        if ban is not None:
            cited.append(LocalFactCited.of(_rule_words(rule.days, country), rule.source))
    return DayFacts(
        on,
        country,
        holiday,
        ban,
        early,
        covers,
        "; ".join(why) if why else None,
        tuple(cited),
    )


def _rule_words(days: Sequence[str], country: str) -> str:
    named = " and ".join(
        {"sunday": "Sundays other than trading Sundays", "public_holiday": "public holidays"}[d]
        for d in days
    )
    return f"{country}'s trading ban closes the shops it covers on {named}"


def covered(place: Place, day: DayFacts) -> bool:
    """Whether ``place`` is one the day's trading rule may close (D-101)."""
    return any(
        place.tags.get(key) == value for key, _, value in (t.partition("=") for t in day.covers)
    )


def chain_leads(place: Place, country: str | None) -> list[LocalFactCited]:
    """What the store knows about ``place``'s chain: leads, never verified (D-101).

    Matched on OSM's ``brand``, and on ``brand:wikidata`` where both are mapped.
    """
    brand = place.tags.get("brand")
    facts = load(country) if country else None
    if not brand or facts is None:
        return []
    chain = facts.chains.get(brand)
    if chain is None:
        return []
    mapped = place.tags.get("brand:wikidata")
    if mapped and chain.brand_wikidata and mapped != chain.brand_wikidata:
        return []
    return [LocalFactCited.of(f"{brand}: {fact.statement}", fact.source) for fact in chain.facts]


@dataclass(frozen=True)
class LocalFacts:
    """The request's route as dates read in its countries: the stretch at a kilometre (A-03, D-101).

    The closest existing type is :class:`TripRequest`, which holds the
    stretches and the start date but not the store, and a reader of a date
    needs both together, one reading per date and country however many places
    are read on it.
    """

    request: TripRequest
    # Every fact a reading through these local facts rested on, by id: what a
    # day's stops cite is looked up here, so the day holds each once.
    cited: dict[str, LocalFactCited] = field(default_factory=dict, compare=False)

    def country_at(self, km: float | None) -> str | None:
        stretch = self.request.stretch_at(km)
        return stretch.country if stretch is not None else None

    def day(self, km: float | None, on: dt.date) -> DayFacts:
        """The facts of ``on`` where the route is at ``km``."""
        return day_facts(self.country_at(km), on)


def run_days(request: TripRequest) -> list[dict[str, object]]:
    """Each day of a request and each stretch it rides, read against the store (D-101).

    A day is read in every stretch of the route, since V1 does not split a
    route's days by stretch; a request with no start date has no dates to read.
    """
    days = request.days or 1
    stretches = request.stretches or []
    read: list[dict[str, object]] = []
    for number in range(1, days + 1):
        on = request.date_of(number)
        if on is None:
            continue
        for index, stretch in enumerate(stretches or [None]):
            country = stretch.country if stretch is not None else None
            read.append(
                {
                    "day": number,
                    "stretch": index,
                    "from_km": stretch.from_km if stretch is not None else None,
                    **day_facts(country, on).to_dict(),
                }
            )
    return read
