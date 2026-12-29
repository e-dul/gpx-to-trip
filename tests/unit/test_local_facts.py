"""Tests for what a ride date is where the route is, and how a place's hours read on it (D-101).

A fixture store stands in for the package's: the store ships empty, and what
it holds is extracted, never written by hand (D-101). Offline throughout."""

from __future__ import annotations

import datetime as dt

import pytest
from helpers.place_helpers import _place

from gpx_to_trip import local_facts
from gpx_to_trip.hours import read_place
from gpx_to_trip.local_facts import day_facts
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.models.request import Stretch, TripRequest
from gpx_to_trip.types.local_facts import LocalFacts

_SOURCE = {
    "url": "https://example.gov.pl/list",
    "title": "Example list",
    "retrieved": "2026-11-20",
    "extracted_from": "page",
}


def _store(**overrides) -> CountryFacts:
    """PL as the sweep's prototype held it, 2026's lists complete."""
    raw = {
        "country": "PL",
        "rules": {
            "trading_ban": {
                "covers": [
                    "shop=supermarket",
                    "shop=convenience",
                    "shop=bakery",
                    "shop=greengrocer",
                    "amenity=marketplace",
                ],
                "days": ["sunday", "public_holiday"],
                "exceptions": ["petrol stations"],
                "source": _SOURCE,
            }
        },
        "years": {
            "2026": {
                "public_holidays": {
                    "dates": [
                        {"date": "2026-11-11", "name": "Independence Day", "source": _SOURCE}
                    ],
                    "complete": True,
                    "complete_source": _SOURCE,
                },
                "trading_sundays": {
                    "dates": [{"date": "2026-12-13", "source": _SOURCE}],
                    "complete": True,
                    "complete_source": _SOURCE,
                },
                "early_closing": {
                    "dates": [{"date": "2026-04-04", "name": "Holy Saturday", "source": _SOURCE}],
                    "complete": True,
                    "complete_source": _SOURCE,
                },
            }
        },
        "chains": {
            "Żabka": {
                "brand_wikidata": "Q2589061",
                "facts": [
                    {"statement": "most shops open on Sundays", "source": _SOURCE},
                    {
                        "statement": "its shops open 08:00-20:00 on Sunday 13 December",
                        "on": "2026-12-13",
                        "source": _SOURCE,
                    },
                ],
            }
        },
    }
    raw.update(overrides)
    return CountryFacts.model_validate(raw)


@pytest.fixture
def store(monkeypatch):
    held = {"PL": _store()}
    monkeypatch.setattr(local_facts, "load", lambda country: held.get(country))
    return held


def _local(country: str | None = "PL") -> LocalFacts:
    return LocalFacts(
        TripRequest(
            title="t",
            track="t.gpx",
            default_start_time="09:00",
            stretches=[Stretch(country=country, time_zone="Europe/Warsaw")],
        )
    )


VALUES = (
    "Mo-Su 06:00-23:00",
    "Mo-Su 06:00-23:00; PH off",
    "Mo-Sa 06:00-23:00; PH,Su 10:00-21:00",
    "Mo-Sa 06:00-23:00; Su, PH off",
    None,
)


def _readings(on: dt.date, tags: dict, country: str | None = "PL") -> list[str]:
    local = _local(country)
    when = dt.datetime.combine(on, dt.time(12, 0))
    return [
        read_place(
            _place(10.0, "supplies", tags={**tags, **({"opening_hours": v} if v else {})}),
            when,
            local,
        ).reading
        for v in VALUES
    ]


SHOP = {"shop": "supermarket"}
CAFE = {"amenity": "restaurant"}


@pytest.mark.parametrize(
    ("on", "supplies", "food"),
    [
        # An ordinary weekday.
        (
            dt.date(2026, 11, 26),
            ["open", "open", "open", "open", "unknown"],
            ["open", "open", "open", "open", "unknown"],
        ),
        # A non-trading Sunday: the ban; the food places as mapped.
        (
            dt.date(2026, 11, 22),
            ["unknown"] * 5,
            ["open", "open", "open", "shut", "unknown"],
        ),
        # A trading Sunday: as mapped.
        (
            dt.date(2026, 12, 13),
            ["open", "open", "open", "shut", "unknown"],
            ["open", "open", "open", "shut", "unknown"],
        ),
        # A public holiday: the ban; PH read.
        (
            dt.date(2026, 11, 11),
            ["unknown"] * 5,
            ["open", "shut", "open", "shut", "unknown"],
        ),
        # Holy Saturday, shops close early.
        (
            dt.date(2026, 4, 4),
            ["unknown"] * 5,
            ["open", "open", "open", "open", "unknown"],
        ),
        # A year the store holds no list for: strict.
        (
            dt.date(2027, 3, 10),
            ["unknown"] * 5,
            ["open", "unknown", "unknown", "unknown", "unknown"],
        ),
    ],
)
def test_each_date_reads_as_the_sweeps_table(store, on, supplies, food):
    assert _readings(on, SHOP) == supplies
    assert _readings(on, CAFE) == food


def test_no_country_reads_every_covered_shop_unknown_naming_why(store):
    """The supplies category stands in for the rule nothing stored (D-101)."""
    assert _readings(dt.date(2026, 11, 26), SHOP, country=None) == ["unknown"] * 5
    assert _readings(dt.date(2026, 11, 26), CAFE, country=None) == [
        "open",
        "unknown",
        "unknown",
        "unknown",
        "unknown",
    ]
    reading = read_place(
        _place(10.0, "supplies", tags={**SHOP, "opening_hours": VALUES[0]}),
        dt.datetime(2026, 11, 26, 12, 0),
        _local(None),
    )
    assert "the request names no country" in reading.reason
    assert "says open" in reading.reason


def test_a_country_the_store_holds_nothing_for_reads_covered_shops_unknown(store):
    reading = read_place(
        _place(10.0, "supplies", tags={**SHOP, "opening_hours": VALUES[0]}),
        dt.datetime(2026, 11, 26, 12, 0),
        _local("CZ"),
    )
    assert reading.reading == "unknown"
    assert "the store holds no facts for CZ" in reading.reason


def test_a_ban_day_names_the_ban_and_cites_its_facts(store):
    local = _local()
    reading = read_place(
        _place(10.0, "supplies", tags={**SHOP, "opening_hours": VALUES[0]}),
        dt.datetime(2026, 11, 22, 12, 0),
        local,
    )
    assert "Sun 2026-11-22 is a trading-ban day in PL" in reading.reason
    facts = [local.cited[fact_id] for fact_id in reading.local_facts]
    assert {fact.url for fact in facts} == {_SOURCE["url"]}
    assert any("trading Sunday" in fact.statement for fact in facts)


def test_a_chain_fact_is_a_lead_never_a_verdict(store):
    """On a ban day and for a shop with no mapped hours; matched on brand and wikidata."""
    zabka = {"shop": "convenience", "brand": "Żabka", "brand:wikidata": "Q2589061"}
    on_ban = read_place(
        _place(10.0, "supplies", tags=zabka), dt.datetime(2026, 11, 22, 12), _local()
    )
    assert on_ban.reading == "unknown"
    assert "A lead about its chain, not verified: Żabka: most shops open on Sundays" in (
        on_ban.reason
    )
    other = {**zabka, "brand:wikidata": "Q1"}
    assert (
        "lead"
        not in read_place(
            _place(10.0, "supplies", tags=other), dt.datetime(2026, 11, 22, 12), _local()
        ).reason
    )


def test_a_chain_fact_about_one_date_is_cited_on_that_date_only(store):
    """Run 20261221T143734Z: a trading Sunday of December cited for a July Tuesday."""
    zabka = {"shop": "convenience", "brand": "Żabka"}

    def leads(when: dt.datetime) -> str:
        return read_place(_place(10.0, "supplies", tags=zabka), when, _local()).reason

    assert "08:00-20:00 on Sunday 13 December" in leads(dt.datetime(2026, 12, 13, 12))
    assert "08:00-20:00" not in leads(dt.datetime(2026, 11, 22, 12))
    assert "most shops open on Sundays" in leads(dt.datetime(2026, 11, 22, 12))


def test_a_fact_has_one_id_wherever_it_is_read(store):
    one = day_facts("PL", dt.date(2026, 11, 22))
    two = day_facts("PL", dt.date(2026, 11, 22))
    assert [f.id for f in one.facts] == [f.id for f in two.facts]
    assert all(f.id.startswith("lf-") for f in one.facts)


def test_a_date_outside_its_year_is_refused():
    with pytest.raises(ValueError, match="covers its own year"):
        _store(
            years={
                "2026": {
                    "public_holidays": {
                        "dates": [{"date": "2027-01-01", "source": _SOURCE}],
                        "complete": False,
                    }
                }
            }
        )


def test_a_day_with_no_ban_and_unknown_early_closing_says_which_is_unknown(store, monkeypatch):
    """A Friday with no ban: the reason names the early closing, not the ban."""
    facts = _store()
    facts.years["2026"].early_closing = None
    monkeypatch.setattr(local_facts, "load", lambda country: facts)

    reading = read_place(
        _place(10.0, "supplies", tags={**SHOP, "opening_hours": VALUES[0]}),
        dt.datetime(2026, 11, 27, 12, 0),
        _local(),
    )

    assert reading.reading == "unknown"
    assert reading.reason.startswith("whether shops close early in PL on Fri 2026-11-27")
