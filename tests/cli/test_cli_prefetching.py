"""The prefetch as the run records it (D-80): a chain's homepage left to the store, the top-up's places."""

from __future__ import annotations

from helpers.prefetch_helpers import _ranked

from gpx_to_trip import local_facts
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.models.ranking import CandidateRanking, TopicRanking
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.prefetch.fetch import store_homepage
from gpx_to_trip.prefetch.records import top_up_places
from gpx_to_trip.types.places import Place


class _Route:
    """The one thing the homepage rule reads of the route: the country at a kilometre."""

    def __init__(self, country: str | None):
        self.country = country

    def country_at(self, km: float | None) -> str | None:
        return self.country


def _shop(website: str, brand: str = "Dino"):
    return _ranked(website=website, brand=brand, shop="supermarket")


def test_a_chains_homepage_the_store_holds_is_left_unfetched_with_why():
    why = store_homepage(_Route("PL"))  # type: ignore[arg-type]

    reason = why(_shop("https://www.marketdino.pl/"), "https://www.marketdino.pl/")

    assert reason is not None and "Dino" in reason and "PL" in reason


def test_a_shops_own_page_a_new_brand_and_an_unknown_country_are_fetched():
    store = store_homepage(_Route("PL"))  # type: ignore[arg-type]
    page = "https://zabka.pl/sklep/zmigrod-1"
    # A shop's own page carries that shop's hours.
    assert (
        store(_shop("https://www.marketdino.pl/sklep/1"), "https://www.marketdino.pl/sklep/1")
        is None
    )
    # A brand the store does not hold keeps its one source for extraction.
    assert store(_shop(page, brand="Lewiatan"), "https://lewiatan.pl/") is None
    # No country on the stretch, or no request at all: fetched.
    nowhere = store_homepage(_Route(None))  # type: ignore[arg-type]
    assert nowhere(_shop("https://www.marketdino.pl/"), "https://www.marketdino.pl/") is None
    assert (
        store_homepage(None)(_shop("https://www.marketdino.pl/"), "https://www.marketdino.pl/")
        is None
    )


def test_a_chain_whose_only_facts_are_dated_is_still_one_the_store_holds(monkeypatch):
    """D-101: a fact for one date is cited on it only, and the chain is the store's whatever the date."""
    source = {
        "url": "https://example.org/",
        "title": "Example Mart",
        "retrieved": "2026-12-02",
        "extracted_from": "a-run",
        "quote": "open on Sunday 6 December",
    }
    held = CountryFacts.model_validate(
        {
            "country": "PL",
            "chains": {
                "Example Mart": {
                    "facts": [
                        {
                            "statement": "open on Sunday 6 December",
                            "on": "2026-12-06",
                            "source": source,
                        }
                    ]
                }
            },
        }
    )
    monkeypatch.setattr(local_facts, "load", lambda country: held if country == "PL" else None)
    why = store_homepage(_Route("PL"))  # type: ignore[arg-type]

    reason = why(_shop("https://example.org/", brand="Example Mart"), "https://example.org/")

    assert reason is not None and "Example Mart" in reason


def test_the_top_up_reads_a_candidate_the_ranking_lacks_from_discovery():
    castle = _ranked(wikipedia="pl:Zamek").model_copy(update={"rank": 1})
    ranking = CandidateRanking(
        day=1,
        from_km=0.0,
        to_km=60.0,
        cluster_factor=3.0,
        places="p",
        topics=[
            TopicRanking(
                worker="research-sights",
                funnel="places_to_see",
                categories=["attraction"],
                quota=4,
                spans=1,
                places=[castle],
            )
        ],
    )
    plan = ResearchPlan.model_validate(
        {
            "day": 1,
            "from_km": 0.0,
            "to_km": 60.0,
            "retrieval_cap": 10,
            "cap_reason": "test",
            "topics": [
                {
                    "name": "sights",
                    "worker": "research-sights",
                    "claims": ["identity"],
                    "depth": "shallow",
                    "candidates": [
                        {"osm_type": "node", "osm_id": 1, "selected_by": "planner"},
                        {"osm_type": "node", "osm_id": 7, "selected_by": "rider"},
                    ],
                }
            ],
        }
    )
    ruin = Place("node", 7, "attraction", "Ruiny Zamku", 51.0, 16.0, 30.0, 50.0, {})

    places, geosearch, lang = top_up_places(plan, ranking, {("node", 7): [ruin]})

    assert [p.ref for p in places] == ["node/1", "node/7"] and lang == "pl"
    # The rider's addition is a linkless sight: geosearched, as a pick is.
    assert geosearch == {"node/7"} and places[1].name == "Ruiny Zamku"
