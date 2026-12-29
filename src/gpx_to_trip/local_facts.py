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

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.local_facts_store import load, store_countries
from gpx_to_trip.models.country_facts import ChainFacts, CountryFacts, DateList
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stops import LocalFactCited
from gpx_to_trip.types.local_facts import DayFacts, LocalFacts
from gpx_to_trip.types.places import Place

__all__ = [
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


def store_chain(place: Place, country: str | None) -> ChainFacts | None:
    """The store's chain of ``place``, whatever its facts' dates; None where it holds none (D-101).

    Matched on OSM's ``brand``, and on ``brand:wikidata`` where both are mapped.
    """
    brand = place.tags.get("brand")
    facts = load(country) if country else None
    if not brand or facts is None:
        return None
    chain = facts.chains.get(brand)
    if chain is None:
        return None
    mapped = place.tags.get("brand:wikidata")
    if mapped and chain.brand_wikidata and mapped != chain.brand_wikidata:
        return None
    return chain


def chain_leads(
    place: Place, country: str | None, on: dt.date | None = None
) -> list[LocalFactCited]:
    """What the store knows about ``place``'s chain on ``on``: leads, never verified (D-101).

    A fact about one date is cited for that date only (``ChainFact.on``).
    """
    chain = store_chain(place, country)
    if chain is None:
        return []
    brand = place.tags["brand"]
    return [
        LocalFactCited.of(f"{brand}: {fact.statement}", fact.source)
        for fact in chain.facts
        if fact.holds_on(on)
    ]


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


def day_at(facts: LocalFacts, km: float | None, on: dt.date) -> DayFacts:
    """The facts of ``on`` where the route is at ``km``."""
    return day_facts(facts.country_at(km), on)
