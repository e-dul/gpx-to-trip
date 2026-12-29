"""Tests for what a candidate place is worth: its tag weights and its research."""

from __future__ import annotations

import json
from dataclasses import replace
from functools import partial

import pytest
from helpers.paths import FIXTURES as TEST_FIXTURES
from helpers.place_helpers import _candidate, _reference

from gpx_to_trip.stops.match import match_stops
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.stops import StopPosition
from gpx_to_trip.weights import candidate_weight, is_researched, place_class


def test_a_candidate_weight_names_the_tags_that_produced_it():
    """A bare multiplier would be a score; the components make it checkable."""
    sheltered_stop = Place(
        osm_type="node",
        osm_id=1,
        category="rest",
        name="Bielawa Plac Koscielny",
        lat=0.0,
        lon=0.0,
        at_km=38.3,
        offset_m=20.0,
        tags={"highway": "bus_stop", "shelter": "yes", "bench": "yes", "website": "http://x"},
    )

    weight = candidate_weight(sheltered_stop)

    assert weight.components == ("roofed", "seating", "named", "contactable")
    assert weight.value == pytest.approx(2.5)


def test_an_opening_hours_tag_is_worth_nothing():
    """L-08 measured it: both values had to be verified and both misled."""
    with_hours = _candidate("Cafe", 10.0, offset_m=10.0)
    with_hours.tags["opening_hours"] = "Mo-Su 09:00-17:00"

    assert candidate_weight(with_hours, purpose="meal").components == ("eats", "named")


def test_the_research_join_is_the_osm_reference_and_not_the_name():
    """A worker's spelling cannot credit the wrong place (D-37)."""
    place = _candidate("Katedra św. Jana", 20.1, offset_m=100.0)

    assert is_researched(place, {_reference(place)}) is True
    assert is_researched(place, {("way", place.osm_id)}) is False
    assert candidate_weight(place, researched=True).components == ("eats", "named", "researched")


# --- the weight per purpose, fitted on both routes (D-87, A-19) ---

_CASES = json.loads((TEST_FIXTURES / "places" / "weight-cases.json").read_text("utf-8"))["cases"]
_TARGETS = {"rest": ["rest", "food", "supplies", "attraction"], "meal": ["food", "supplies"]}


def _pick(case: dict) -> Place | None:
    """What placement takes for the case's stop, by the same matching a break uses."""
    places = [Place(lat=0.0, lon=0.0, **entry) for entry in case["places"]]
    position = StopPosition(
        index=0,
        kind=case["kind"],
        at_km=case["at_km"],
        minutes=case["minutes"],
        window=tuple(case["window_km"]),
        prefer=tuple(case["prefer"]),
        priority=tuple(case["priority"]),
    )
    (match,) = match_stops([position], places, _TARGETS, speed_kmh=case["speed_kmh"])
    return match.place


def _case(name: str) -> dict:
    return next(case for case in _CASES if case["id"] == name)


def test_case_1_a_break_settles_on_a_sight_not_the_shelter():
    """Run 20261114T144756Z, break at km 15: the rider took the viaduct over a shelter.

    The weights take Fort Ostróg, a fortress on the track, with the viaduct tied second;
    the case holds where the break takes a sight, not the shelter (owner, 2026-11-19).
    """
    case = _case("1-viaduct-over-shelter")
    pick = _pick(case)
    assert pick is not None and place_class(pick) in case["accepted_classes"]
    assert f"{pick.osm_type}/{pick.osm_id}" != case["rule_pick"]
    places = [Place(lat=0.0, lon=0.0, **entry) for entry in case["places"]]
    viaduct = next(p for p in places if p.name == "Wiszący wiadukt" and "historic" in p.tags)
    weight = partial(candidate_weight, purpose="rest", priority=case["priority"])
    assert weight(viaduct).value == max(weight(p).value for p in places if p.key != pick.key)


def test_case_2_a_break_settles_on_the_palace_not_the_bus_stop():
    """Same run, break at km 44.6-45: the rider took Pieszyce palace."""
    pick = _pick(_case("2-palace-over-bus-stop"))
    assert pick is not None and pick.name == "Pałac Pieszyce"


def test_case_3_a_break_joined_with_resupply_settles_on_the_shops():
    """Route 2: the rider named the Zawonia shops; the rule took a shelter 1.6 km on."""
    case = _case("3-shops-for-a-break-joined-with-resupply")
    pick = _pick(case)
    low, high = case["rider_pick_km"]
    assert pick is not None and pick.category == "supplies" and low <= pick.at_km <= high
    # Without the rider's prefer, the shops are not the pick: the term carries it.
    unpreferred = _pick({**case, "prefer": []})
    assert unpreferred is None or unpreferred.category != "supplies"


def test_case_4_a_meal_settles_on_a_restaurant_not_a_supermarket():
    """Run 20261113T203317Z, meal at km 36: 'a proper lunch' took Tkalnia over Dino."""
    pick = _pick(_case("4-restaurant-for-a-proper-lunch"))
    assert pick is not None and pick.tags.get("amenity") == "restaurant"


def test_case_5_a_break_does_not_settle_on_an_artwork():
    """Route 2, the rider's verdict: the rest break at an artwork did not hold."""
    pick = _pick(_case("5-not-an-artwork-for-a-break"))
    assert (
        pick is not None
        and pick.name not in _case("5-not-an-artwork-for-a-break")["rejected_names"]
    )
    assert pick.tags.get("tourism") != "artwork"


def test_case_7_a_1_h_rest_does_not_settle_on_a_tomb():
    """Route 2's closing run: the rest went to Grób Powstańca, a tomb 708 m off."""
    case = _case("7-not-a-tomb-for-a-1-h-rest")
    pick = _pick(case)
    assert pick is not None and pick.name not in case["rejected_names"]


def test_case_6_a_break_at_shops_settles_on_the_shop_not_the_palace():
    """A recorded run: "snack breaks ... at shops etc." took Pałac 932 m off the track."""
    case = _case("6-a-shop-for-a-break-at-shops")
    pick = _pick(case)
    assert pick is not None and f"{pick.osm_type}/{pick.osm_id}" == case["rider_pick"]
    # "Resupply or viewpoint" keeps the palace: the stop asked for both, and it is the better sight.
    either = _pick({**case, "prefer": ["supplies", "attraction"]})
    assert either is not None and f"{either.osm_type}/{either.osm_id}" == case["rule_pick"]


def test_a_stops_prefer_replaces_the_riders_priority_and_prices_a_shop():
    case = _case("6-a-shop-for-a-break-at-shops")
    places = {
        f"{p['osm_type']}/{p['osm_id']}": Place(lat=0.0, lon=0.0, **p) for p in case["places"]
    }
    shop, palace = places[case["rider_pick"]], places[case["rule_pick"]]

    shop_weight = candidate_weight(
        shop, purpose="rest", priority=["attraction"], prefer=["supplies"]
    )
    palace_weight = candidate_weight(
        palace, purpose="rest", priority=["attraction"], prefer=["supplies"]
    )

    assert shop_weight.components == ("sells", "preferred")
    assert shop_weight.value == pytest.approx(2.75)
    assert "priority" not in palace_weight.components
    assert palace_weight.value == pytest.approx(2.75)  # a tie, settled by the smaller detour
    # With no prefer the priority stands, and a shop is worth nothing to a break.
    plain = candidate_weight(shop, purpose="rest", priority=["attraction"])
    assert plain.components == ()


def test_the_fixture_reproduces_each_runs_rule_pick_under_d31():
    """The pools are the runs' own: D-31's cost over the old weight picks what the run did."""

    def old_weight(place: Place) -> float:
        tags = place.tags
        roofed = tags.get("amenity") == "shelter" or "yes" in (
            tags.get("shelter"),
            tags.get("covered"),
        )
        return (
            1.0
            + (0.5 if roofed else 0.0)
            + (0.25 if tags.get("bench") == "yes" else 0.0)
            + (0.5 if place.name else 0.0)
            + (0.25 if any(k in tags for k in ("heritage", "wikidata", "wikipedia")) else 0.0)
            + (0.25 if "website" in tags else 0.0)
        )

    for case in _CASES:
        if case.get("rule") == "D-86":
            continue  # recorded under D-86's placement, with no D-31 pick to replay
        pool = [Place(lat=0.0, lon=0.0, **entry) for entry in case["places"]]

        def cost(place: Place, at_km: float = case["at_km"]) -> float:
            return 2.0 * place.offset_m + 0.2 * abs(place.at_km - at_km) * 1000.0

        admitted = [p for p in pool if cost(p) <= 1000.0]
        best = min(admitted, key=lambda p: (cost(p) / old_weight(p), p.osm_id))
        if "rule_pick" in case:
            assert f"{best.osm_type}/{best.osm_id}" == case["rule_pick"], case["id"]
        else:
            assert best.name == case["rule_pick_name"], case["id"]


def test_the_kind_term_is_the_purposes_own():
    """A viaduct is worth a break and nothing to a meal; a restaurant the reverse."""
    viaduct = Place(
        osm_type="node",
        osm_id=1,
        category="attraction",
        name="Wiadukt",
        lat=0.0,
        lon=0.0,
        at_km=1.0,
        offset_m=10.0,
        tags={"historic": "yes"},
    )
    restaurant = Place(
        osm_type="node",
        osm_id=2,
        category="food",
        name="Tkalnia",
        lat=0.0,
        lon=0.0,
        at_km=1.0,
        offset_m=10.0,
        tags={"amenity": "restaurant"},
    )

    assert candidate_weight(viaduct, purpose="rest").components == ("historic", "named")
    assert candidate_weight(viaduct, purpose="meal").components == ("named",)
    assert candidate_weight(restaurant, purpose="meal").value == pytest.approx(2.5)
    assert candidate_weight(restaurant, purpose="rest").value == pytest.approx(1.75)


def test_a_minor_kind_is_a_glance_weighed_as_any_other_class():
    """A-19: a glance is in the pass only where asked for, then worth a short stop."""
    artwork = Place(
        osm_type="node",
        osm_id=3,
        category="attraction",
        name="Mural",
        lat=0.0,
        lon=0.0,
        at_km=1.0,
        offset_m=10.0,
        tags={"tourism": "artwork"},
    )

    assert candidate_weight(artwork, purpose="rest").components == ("glance", "named")
    assert candidate_weight(artwork, purpose="rest").value == pytest.approx(2.0)
    # Named an interest -- by its category or its kind -- it takes the priority term.
    for interest in ("attraction", "artwork"):
        assert candidate_weight(artwork, purpose="rest", priority=[interest]).components == (
            "glance",
            "named",
            "priority",
        )


def test_the_interest_names_a_class_inside_attraction():
    """D-53: ``historic`` is an interest beside the categories; ``attraction`` still covers all."""
    palace = Place(
        osm_type="way",
        osm_id=4,
        category="attraction",
        name="Pałac",
        lat=0.0,
        lon=0.0,
        at_km=1.0,
        offset_m=10.0,
        tags={"historic": "manor"},
    )
    lookout = replace(palace, osm_id=5, tags={"tourism": "viewpoint"})

    def priority(place: Place, *interests: str) -> bool:
        return "priority" in candidate_weight(place, priority=interests).components

    assert priority(palace, "historic") and not priority(lookout, "historic")
    assert priority(lookout, "viewpoint") and not priority(palace, "viewpoint")
    assert priority(palace, "attraction") and priority(lookout, "attraction")


def test_a_place_the_rider_picked_for_research_takes_the_priority_term():
    """D-67: the pick's own reference is among the interests, which a stop's prefer replaces."""
    shop = Place(
        osm_type="node",
        osm_id=6,
        category="supplies",
        name="Sklep",
        lat=0.0,
        lon=0.0,
        at_km=1.0,
        offset_m=10.0,
        tags={},
    )

    assert "priority" not in candidate_weight(shop).components
    assert "priority" in candidate_weight(shop, priority=["node/6"]).components
    assert (
        "priority"
        not in candidate_weight(shop, priority=["node/6"], prefer=["supplies"]).components
    )
