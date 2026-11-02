"""Tests for the discovery pass: parsing, deduplication, gaps, and binning.

Offline throughout. The responses in tests/fixtures/overpass are recorded
Overpass output, trimmed; nothing here reaches the network.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from gpx_to_trip.geo import Point
from gpx_to_trip.places import (
    CATEGORIES,
    CategoryResult,
    Place,
    PlaceSurvey,
    dedupe,
    gaps,
    longest_gap,
    place_from_element,
    vertex_spacing_for,
    within_radius,
)


def _line(count: int = 200) -> list[Point]:
    """A straight north-going track, roughly 200 m between points."""
    return [Point(49.4717 + i * 0.0018, 20.0192) for i in range(count)]


def _place(at_km: float, category: str = "water", osm_id: int = 1, **overrides) -> Place:
    defaults = {
        "osm_type": "node",
        "osm_id": osm_id,
        "category": category,
        "name": None,
        "lat": 49.0,
        "lon": 20.0,
        "at_km": at_km,
        "offset_m": 100.0,
        "tags": {},
    }
    return Place(**{**defaults, **overrides})


def _fixture(name: str) -> dict:
    path = Path(__file__).parent / "fixtures" / "overpass" / name
    return json.loads(path.read_text(encoding="utf-8"))


# --- parsing Overpass elements -----------------------------------------------


def test_node_is_positioned_against_the_track():
    element = _fixture("water-1.json")["elements"][0]
    place = place_from_element(element, "water", CATEGORIES["water"].tags, _line())

    assert place.osm_type == "node"
    assert place.osm_id == 1001
    assert place.name == "Zdroj przy moscie"
    assert place.at_km == pytest.approx(0.0, abs=0.1)
    assert place.tags == {"amenity": "drinking_water"}


def test_way_and_relation_are_read_from_their_centre():
    """Campsites and hotels are often mapped as areas, not nodes."""
    elements = _fixture("overnight-1.json")["elements"]
    places = [
        place_from_element(element, "overnight", CATEGORIES["overnight"].tags, _line())
        for element in elements
    ]

    assert places[0].osm_type == "way"
    assert places[0].name == "Camping Dunajec"
    assert places[1].osm_type == "relation"
    assert places[1].name is None
    # No coordinate and no centre: dropped rather than guessed at.
    assert places[2] is None


def test_the_matched_tags_are_kept_and_so_is_an_opening_time():
    """Tags outside the filters and KEPT_TAGS are dropped; those two are not.

    ``cuisine`` says nothing a plan can use and goes. ``opening_hours`` is what
    a research worker would otherwise spend a search establishing, so it stays.
    """
    element = {
        "type": "node",
        "id": 9,
        "lat": 49.4717,
        "lon": 20.0192,
        "tags": {"amenity": "cafe", "cuisine": "coffee_shop", "opening_hours": "Mo-Fr 08:00-17:00"},
    }
    place = place_from_element(element, "food", CATEGORIES["food"].tags, _line())
    assert place.tags == {"amenity": "cafe", "opening_hours": "Mo-Fr 08:00-17:00"}


def test_a_value_free_filter_accepts_any_value():
    """``historic=*`` covers the many kinds of historic site without listing them."""
    element = {"type": "node", "id": 7, "lat": 49.48, "lon": 20.02, "tags": {"historic": "ruins"}}
    place = place_from_element(element, "attraction", CATEGORIES["attraction"].tags, _line())
    assert place.tags == {"historic": "ruins"}


# --- deduplication -----------------------------------------------------------


def test_the_same_object_from_two_chunks_is_one_place():
    """Chunk corridors overlap, so duplicates are the normal case."""
    first = _place(at_km=10.0, osm_id=1002, offset_m=180.0)
    second = _place(at_km=10.0, osm_id=1002, offset_m=90.0)

    deduped = dedupe([first, second])
    assert len(deduped) == 1
    # The occurrence closest to the track is kept.
    assert deduped[0].offset_m == 90.0


def test_one_object_may_appear_in_two_categories():
    """A guest house with a restaurant is both, and must not be collapsed."""
    deduped = dedupe([_place(at_km=5.0, category="overnight"), _place(at_km=5.0, category="food")])
    assert {place.category for place in deduped} == {"overnight", "food"}


def test_deduped_places_are_ordered_along_the_route():
    deduped = dedupe([_place(at_km=30.0, osm_id=3), _place(at_km=1.0, osm_id=1)])
    assert [place.at_km for place in deduped] == [1.0, 30.0]


# --- gaps --------------------------------------------------------------------


def test_the_stretch_before_the_first_place_is_a_gap():
    """A route whose first water point is 40 km in has a 40 km gap."""
    found = gaps([_place(at_km=40.0)], length_km=100.0)
    assert found[0].from_km == 0.0
    assert found[0].to_km == 40.0


def test_the_stretch_after_the_last_place_is_a_gap():
    found = gaps([_place(at_km=10.0)], length_km=100.0)
    assert found[-1].from_km == 10.0
    assert found[-1].to_km == 100.0


def test_a_route_with_nothing_found_is_one_whole_gap():
    found = gaps([], length_km=80.0)
    assert len(found) == 1
    assert found[0].length_km == 80.0


def test_the_longest_gap_is_measured_across_bin_edges():
    """The figure that moves a stage boundary must not be cut at a bin edge."""
    places = [_place(at_km=5.0, osm_id=1), _place(at_km=70.0, osm_id=2)]
    survey = PlaceSurvey(
        length_km=100.0,
        bin_km=15.0,
        endpoint="test",
        results=[CategoryResult(name="water", radius_m=400.0, places=places)],
    )
    worst = survey.category_summary()["water"]["longest_gap"]

    assert worst["length_km"] == pytest.approx(65.0)
    assert (worst["from_km"], worst["to_km"]) == (5.0, 70.0)


def test_longest_gap_of_nothing_is_none():
    assert longest_gap([]) is None


def test_vertex_spacing_follows_the_search_radius():
    """Spacing is meaningful against the radius, not in absolute metres."""
    assert vertex_spacing_for(400.0) == pytest.approx(300.0)
    assert vertex_spacing_for(4000.0) == pytest.approx(3000.0)
    assert vertex_spacing_for(2500.0) < 2500.0


def test_a_wider_search_is_thinned_further():
    """Every category in CATEGORIES gets geometry proportional to its radius."""
    spacings = {name: vertex_spacing_for(c.radius_m) for name, c in CATEGORIES.items()}
    assert spacings["water"] < spacings["food"] < spacings["attraction"] < spacings["overnight"]


def test_a_radius_of_zero_has_no_spacing_to_derive():
    with pytest.raises(ValueError):
        vertex_spacing_for(0.0)


def test_a_place_keeps_the_tags_that_say_how_significant_it_is():
    """Dropped, these cost a research search each to rediscover."""
    element = {
        "type": "way",
        "id": 42,
        "center": {"lat": 49.4717, "lon": 20.0192},
        "tags": {
            "name": "Zamek",
            "historic": "castle",
            "heritage": "2",
            "ref:nid": "123/456",
            "wikidata": "Q1",
            "wikipedia": "pl:Zamek",
            "website": "https://example.invalid/",
            "opening_hours": "Tu-Su 10:00-17:00",
            "building:material": "brick",
            "source": "survey",
        },
    }
    place = place_from_element(element, "attraction", CATEGORIES["attraction"].tags, _line(4))

    assert place.tags["historic"] == "castle"
    assert place.tags["heritage"] == "2"
    assert place.tags["ref:nid"] == "123/456"
    assert place.tags["wikidata"] == "Q1"
    assert place.tags["website"] == "https://example.invalid/"
    assert place.tags["opening_hours"] == "Tu-Su 10:00-17:00"
    # Still not a tag soup: nothing outside the matched filters and KEPT_TAGS.
    assert "building:material" not in place.tags
    assert "source" not in place.tags


# --- the survey payloads -----------------------------------------------------


def _survey(**overrides) -> PlaceSurvey:
    defaults = {
        "length_km": 60.0,
        "bin_km": 15.0,
        "endpoint": "https://example.invalid/api",
        "results": [
            CategoryResult(
                name="water",
                radius_m=400.0,
                places=[
                    _place(at_km=2.0, osm_id=1, name="Tap", offset_m=50.0),
                    _place(at_km=3.0, osm_id=2, offset_m=20.0),
                    _place(at_km=50.0, osm_id=3, name="Spring"),
                ],
            ),
            CategoryResult(name="food", radius_m=1200.0, places=[]),
            CategoryResult(name="overnight", radius_m=4000.0, places=None, error="rate_limited"),
        ],
    }
    return PlaceSurvey(**{**defaults, **overrides})


def test_a_failed_category_is_unknown_not_empty():
    """The difference a lost query must never lose (D-04)."""
    summary = _survey().category_summary()

    assert summary["overnight"]["found"] is None
    assert summary["overnight"]["status"] == "failed"
    assert summary["overnight"]["error"] == "rate_limited"
    assert "longest_gap" not in summary["overnight"]


def test_an_empty_category_reports_zero_and_a_whole_route_gap():
    summary = _survey().category_summary()

    assert summary["food"]["found"] == 0
    assert summary["food"]["status"] == "ok"
    assert summary["food"]["longest_gap"]["length_km"] == pytest.approx(60.0)


def test_bin_counts_sum_to_the_places_found():
    survey = _survey()
    rows = survey.bins()
    counted = sum(row["water"]["n"] for row in rows if "water" in row)

    assert counted == 3
    assert len(rows) == 4


def test_the_last_bin_counts_a_place_at_the_route_end():
    """A place past the final track point projects onto the end exactly.

    A destination town supplies many of them. Dropped from the last bin, the
    busiest stretch of the route would report the fewest candidates.
    """
    survey = _survey(
        results=[
            CategoryResult(
                name="water",
                radius_m=400.0,
                places=[
                    _place(at_km=2.0, osm_id=1, name="Tap"),
                    _place(at_km=60.0, osm_id=2, name="Town fountain"),
                    # Projected along the thinned line, marginally past the
                    # measured length. Still the last bin's.
                    _place(at_km=60.04, osm_id=3, name="Town museum"),
                ],
            )
        ]
    )
    rows = survey.bins()

    assert rows[-1]["to_km"] == pytest.approx(60.0)
    assert rows[-1]["water"]["n"] == 2
    assert sum(row["water"]["n"] for row in rows if "water" in row) == 3


def test_a_bin_omits_categories_with_nothing_in_it():
    """Writing a zero for every empty bin would be most of the payload."""
    rows = _survey().bins()
    assert "food" not in rows[0]
    assert "water" not in rows[1]


def test_a_bin_names_its_nearest_place_preferring_named_ones():
    """The unnamed tap is closer, but a name is what later research needs."""
    nearest = _survey().bins()[0]["water"]["nearest"]
    assert nearest["name"] == "Tap"


def test_the_response_carries_no_place_list():
    data = _survey().to_dict()
    assert "places" not in data
    assert data["endpoint"] == "https://example.invalid/api"
    assert set(data["categories"]) == {"water", "food", "overnight"}


def test_the_detail_payload_carries_every_place_and_its_caveats():
    detail = _survey().detail_dict()

    assert [place["osm_id"] for place in detail["places"]] == [1, 2, 3]
    assert detail["places"][0]["name"] == "Tap"
    assert "not a detour distance" in detail["note"]
    assert "does not mean none exists" in detail["note"]
    assert detail["categories"]["overnight"]["status"] == "failed"


# --- checking the server answered the query it was sent ----------------------


def test_places_beyond_the_searched_radius_are_separated_out():
    """A four-hundred-metre category must not acquire a place ten kilometres away."""
    near = _place(at_km=1.0, osm_id=1, offset_m=300.0)
    far = _place(at_km=2.0, osm_id=2, offset_m=10065.0)

    inside, outside = within_radius([near, far], radius_m=400.0, tolerance_m=250.0)

    assert inside == [near]
    assert outside == [far]


def test_the_tolerance_allows_for_measuring_to_a_vertex():
    """The query measures to the line; offset_m measures to the nearest point."""
    marginal = _place(at_km=1.0, offset_m=520.0)
    inside, outside = within_radius([marginal], radius_m=400.0, tolerance_m=250.0)

    assert inside == [marginal]
    assert outside == []
