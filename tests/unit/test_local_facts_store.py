"""Tests for the store of local facts as package data (D-101). Offline."""

from __future__ import annotations

import pytest

from gpx_to_trip import local_facts_store
from gpx_to_trip.local_facts_store import label, merge, unquoted
from gpx_to_trip.models.country_facts import CountryFacts


def test_every_file_shipped_with_the_package_reads_as_its_country():
    """Every file in the package's store is one its model accepts, named by its country."""
    for code in local_facts_store.store_countries():
        assert local_facts_store.load(code).country == code


def test_a_country_the_store_holds_no_file_for_is_none():
    assert local_facts_store.load("XX") is None


# --- a proposal's way into the store: labels and merge (D-101) ------------------------


def _page(url: str, quote: str = "the page says so") -> dict:
    return {
        "url": url,
        "title": "A page",
        "retrieved": "2026-12-02",
        "extracted_from": "page",
        "quote": quote,
    }


def _facts(holidays: dict | None = None, rule: dict | None = None, chains=None) -> CountryFacts:
    raw: dict = {"country": "PL", "years": {}, "chains": chains or {}}
    if holidays is not None:
        raw["years"]["2026"] = {"public_holidays": holidays}
    if rule is not None:
        raw["rules"] = {"trading_ban": rule}
    return CountryFacts.model_validate(raw)


def _dates(*days: tuple[str, str | None], complete: str | None = None, url="https://a.pl") -> dict:
    out = {
        "dates": [{"date": d, "name": n, "source": _page(url)} for d, n in days],
        "complete": complete is not None,
    }
    if complete:
        out["complete_source"] = _page(complete)
    return out


def _statuses(labels) -> dict[str, str]:
    return {entry.path: entry.status for entry in labels}


def test_two_partial_lists_from_two_pages_keep_both_citations():
    """The case one source per list could not hold."""
    store = _facts(_dates(("2026-11-11", "Independence Day"), url="https://run-one.pl"))
    proposal = _facts(_dates(("2026-12-24", "Christmas Eve"), url="https://run-two.pl"))

    assert _statuses(label(proposal, store)) == {"years.2026.public_holidays.2026-12-24": "new"}
    merged = merge(proposal, store).years["2026"].public_holidays
    assert {str(d.source.url) for d in merged.dates} == {
        "https://run-one.pl/",
        "https://run-two.pl/",
    }
    assert merged.complete is False


def test_a_whole_year_list_makes_a_partial_one_complete_and_keeps_each_dates_page():
    store = _facts(_dates(("2026-11-11", None), url="https://run.pl"))
    proposal = _facts(
        _dates(("2026-11-11", "Independence Day"), ("2026-12-24", None), complete="https://gov.pl")
    )

    assert _statuses(label(proposal, store)) == {
        "years.2026.public_holidays.2026-11-11": "held",
        "years.2026.public_holidays.2026-12-24": "new",
        "years.2026.public_holidays.complete": "new",
    }
    merged = merge(proposal, store).years["2026"].public_holidays
    assert merged.complete and str(merged.complete_source.url) == "https://gov.pl/"
    assert str(merged.dates[0].source.url) == "https://run.pl/"


@pytest.mark.parametrize(
    ("held", "proposed", "where"),
    [
        # A date a held whole-year list does not hold.
        (
            _dates(("2026-11-11", None), complete="https://gov.pl"),
            _dates(("2026-11-12", None)),
            "years.2026.public_holidays.2026-11-12",
        ),
        # A held date under another name.
        (
            _dates(("2026-11-11", "Independence Day")),
            _dates(("2026-11-11", "Another Day")),
            "years.2026.public_holidays.2026-11-11",
        ),
        # A whole-year list without a held date.
        (
            _dates(("2026-11-11", None)),
            _dates(("2026-12-24", None), complete="https://gov.pl"),
            "years.2026.public_holidays.complete",
        ),
    ],
)
def test_a_conflict_is_labelled_and_refuses_the_merge(held, proposed, where):
    store, proposal = _facts(held), _facts(proposed)

    assert _statuses(label(proposal, store))[where] == "conflict"
    with pytest.raises(ValueError, match=where.replace(".", r"\.")):
        merge(proposal, store)


def test_a_different_trading_rule_conflicts_and_the_same_one_is_held():
    rule = {"covers": ["shop=supermarket"], "days": ["sunday"], "source": _page("https://a.pl")}
    store = _facts(rule=rule)

    assert _statuses(label(_facts(rule=rule), store)) == {"rules.trading_ban": "held"}
    other = {**rule, "days": ["sunday", "public_holiday"]}
    assert _statuses(label(_facts(rule=other), store)) == {"rules.trading_ban": "conflict"}
    assert _statuses(label(_facts(rule=rule), None)) == {"rules.trading_ban": "new"}


def test_a_chain_fact_already_held_is_not_added_twice():
    fact = {"statement": "opens on Sundays", "source": _page("https://chain.pl")}
    store = _facts(chains={"Żabka": {"facts": [fact]}})
    proposal = _facts(chains={"Żabka": {"facts": [fact, {**fact, "statement": "closes at 23:00"}]}})

    assert sorted(_statuses(label(proposal, store)).values()) == ["held", "new"]
    assert [f.statement for f in merge(proposal, store).chains["Żabka"].facts] == [
        "opens on Sundays",
        "closes at 23:00",
    ]


def test_a_fact_without_the_pages_words_is_named():
    page = {**_page("https://a.pl"), "quote": None}
    proposal = CountryFacts.model_validate(
        {
            "country": "PL",
            "years": {
                "2026": {
                    "public_holidays": {
                        "dates": [{"date": "2026-11-11", "source": page}],
                        "complete": False,
                    }
                }
            },
        }
    )

    assert unquoted(proposal) == ["years.2026.public_holidays.2026-11-11"]


def test_a_list_is_complete_exactly_where_it_names_the_whole_years_page():
    with pytest.raises(ValueError, match="complete_source"):
        _facts({"dates": [], "complete": True})
