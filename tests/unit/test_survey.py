"""Tests for the discovery pass: parsing, deduplication, spacing, gaps and the survey.

Offline throughout. The responses in tests/fixtures/overpass are recorded
Overpass output, trimmed; nothing here reaches the network.
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
from helpers.paths import FIXTURES as TEST_FIXTURES
from helpers.place_helpers import _candidate, _fixture, _line, _place

from gpx_to_trip.constants.places import CATEGORIES, CENTRE_TOLERANCE_FRACTION
from gpx_to_trip.steps.places import _water_sentence
from gpx_to_trip.survey import (
    category_summary,
    centre_tolerance_for,
    dedupe,
    detail_dict,
    gaps,
    kind_tags,
    longest_gap,
    place_from_element,
    query_places,
    stretch_gaps,
    survey_dict,
    tag_breakdown,
    water_summary,
    within_radius,
)
from gpx_to_trip.types.places import CategoryResult, Place, PlaceSurvey
from gpx_to_trip.utils.geo import TrackIndex

# --- parsing Overpass elements -----------------------------------------------


def test_node_is_positioned_against_the_track():
    element = _fixture("water-1.json")["elements"][0]
    place = place_from_element(element, "water", CATEGORIES["water"].tags, TrackIndex(_line()))

    assert place.osm_type == "node"
    assert place.osm_id == 1001
    assert place.name == "Zdroj przy moscie"
    assert place.at_km == pytest.approx(0.0, abs=0.1)
    assert place.tags == {"amenity": "drinking_water"}


def test_an_address_and_a_contact_are_kept_apart_from_the_tags():
    """D-79: a worker's search terms, out of what is ranked and filtered on."""
    element = {
        "type": "node",
        "id": 7,
        "lat": 50.0,
        "lon": 20.0,
        "tags": {
            "amenity": "drinking_water",
            "addr:street": "Ogrodowa",
            "addr:city:simc": "0881740",
            "contact:facebook": "https://example.org/fb",
            "phone": "+48 600 000 000",
            "operator": "Gmina",
        },
    }
    place = place_from_element(element, "water", CATEGORIES["water"].tags, TrackIndex(_line()))

    assert place.tags == {"amenity": "drinking_water"}
    assert place.contact == {
        "addr:street": "Ogrodowa",
        "contact:facebook": "https://example.org/fb",
        "phone": "+48 600 000 000",
    }
    assert Place.from_dict(place.to_dict()).contact == place.contact
    bare = place_from_element(
        _fixture("water-1.json")["elements"][0],
        "water",
        CATEGORIES["water"].tags,
        TrackIndex(_line()),
    )
    assert "contact" not in bare.to_dict()


def test_a_places_kind_is_every_filter_of_its_category_it_answers():
    """D-02e: a castle mapped as an attraction too says both, in the filters' order."""
    tags = {"tourism": "attraction", "historic": "castle", "name": "Zamek", "shop": "gift"}
    castle = _place(1.0, category="attraction", tags=tags)
    assert sorted(kind_tags(castle)) == ["historic=castle", "tourism=attraction"]
    assert kind_tags(replace(castle, tags={"name": "Zamek"})) == []


def test_a_place_of_no_searched_category_has_no_kind():
    assert kind_tags(_place(1.0, category="rider", tags={"shop": "gift"})) == []


def test_way_and_relation_are_read_from_their_centre():
    """Campsites and hotels are often mapped as areas, not nodes."""
    elements = _fixture("overnight-1.json")["elements"]
    places = [
        place_from_element(element, "overnight", CATEGORIES["overnight"].tags, TrackIndex(_line()))
        for element in elements
    ]

    assert places[0].osm_type == "way"
    assert places[0].name == "Camping Dunajec"
    assert places[1].osm_type == "relation"
    assert places[1].name is None
    # No coordinate and no centre: dropped rather than guessed at.
    assert places[2] is None


def test_the_matched_tags_are_kept_and_so_is_an_opening_time():
    """Tags outside the filters and _KEPT_TAGS are dropped; those two are not.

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
    place = place_from_element(element, "food", CATEGORIES["food"].tags, TrackIndex(_line()))
    assert place.tags == {"amenity": "cafe", "opening_hours": "Mo-Fr 08:00-17:00"}


def test_a_value_free_filter_accepts_any_value():
    """``historic=*`` covers the many kinds of historic site without listing them."""
    element = {"type": "node", "id": 7, "lat": 49.48, "lon": 20.02, "tags": {"historic": "ruins"}}
    place = place_from_element(
        element, "attraction", CATEGORIES["attraction"].tags, TrackIndex(_line())
    )
    assert place.tags == {"historic": "ruins"}


def test_a_reservoir_mapped_as_an_area_is_a_natural_candidate():
    """The category pass 2 lacked: a water body is a way, read from its centre.

    The centre is the feature's, not where the route meets it, which is why the
    candidate's reach cost is the figure that says how far away it is.
    """
    element = {
        "type": "way",
        "id": 5150,
        "center": {"lat": 49.4717, "lon": 20.0192},
        "tags": {"landuse": "reservoir", "name": "Zbiornik Sudety"},
    }
    place = place_from_element(element, "natural", CATEGORIES["natural"].tags, TrackIndex(_line()))

    assert place is not None
    assert place.osm_type == "way"
    assert place.name == "Zbiornik Sudety"
    assert place.tags == {"landuse": "reservoir"}


def test_every_natural_tag_the_pass_named_is_matched():
    """Lakes, reservoirs, summits, beaches, and a pass mapped either way."""
    wanted = [("natural", "water"), ("landuse", "reservoir"), ("natural", "peak")]
    wanted += [("natural", "beach"), ("natural", "saddle"), ("mountain_pass", "yes")]
    for index, (key, value) in enumerate(wanted):
        element = {
            "type": "node",
            "id": 600 + index,
            "lat": 49.4717,
            "lon": 20.0192,
            "tags": {key: value},
        }
        place = place_from_element(
            element, "natural", CATEGORIES["natural"].tags, TrackIndex(_line())
        )
        assert place is not None and place.tags == {key: value}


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
        results=[CategoryResult(name="toilets", radius_m=600.0, places=places)],
    )
    worst = category_summary(survey)["toilets"]["longest_gap"]

    assert worst["length_km"] == pytest.approx(65.0)
    assert (worst["from_km"], worst["to_km"]) == (5.0, 70.0)


def test_longest_gap_of_nothing_is_none():
    assert longest_gap([]) is None


def test_a_way_centre_is_kept_within_three_quarters_of_the_radius_past_it():
    """What a category accepts, whatever shape the query had (D-11)."""
    assert centre_tolerance_for(400.0) == pytest.approx(300.0)
    assert centre_tolerance_for(4000.0) == pytest.approx(3000.0)
    assert CENTRE_TOLERANCE_FRACTION == 0.75


def test_a_radius_of_zero_has_no_tolerance_to_derive():
    with pytest.raises(ValueError):
        centre_tolerance_for(0.0)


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
            "fee": "yes",
            "building:material": "brick",
            "source": "survey",
        },
    }
    place = place_from_element(
        element, "attraction", CATEGORIES["attraction"].tags, TrackIndex(_line(4))
    )

    assert place.tags["historic"] == "castle"
    assert place.tags["heritage"] == "2"
    assert place.tags["ref:nid"] == "123/456"
    assert place.tags["wikidata"] == "Q1"
    assert place.tags["website"] == "https://example.invalid/"
    assert place.tags["opening_hours"] == "Tu-Su 10:00-17:00"
    assert place.tags["fee"] == "yes"
    # Still not a tag soup: nothing outside the matched filters and _KEPT_TAGS.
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
    summary = category_summary(_survey())

    assert summary["overnight"]["found"] is None
    assert summary["overnight"]["status"] == "failed"
    assert summary["overnight"]["error"] == "rate_limited"
    assert "longest_gap" not in summary["overnight"]


def test_an_empty_category_reports_zero_and_a_whole_route_gap():
    summary = category_summary(_survey())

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
    data = survey_dict(_survey())
    assert "places" not in data
    assert data["endpoint"] == "https://example.invalid/api"
    assert set(data["categories"]) == {"water", "food", "overnight"}


def test_the_detail_payload_carries_every_place_and_its_caveats():
    detail = detail_dict(_survey())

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


# --- a gap in one category is not a gap in everything -----------------------


def test_a_reported_gap_says_which_categories_cover_it():
    """A run on route 1 warned about 43.7 km of dry route past a supermarket."""
    toilets = CategoryResult(
        name="toilets", radius_m=600.0, places=[_candidate(None, 5.0, category="toilets")]
    )
    supplies = CategoryResult(
        name="supplies",
        radius_m=1500.0,
        places=[
            _candidate("Market", 38.2, offset_m=43.0, category="supplies"),
            _candidate("Shop", 40.0, offset_m=120.0, category="supplies"),
        ],
    )
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[toilets, supplies])

    entry = category_summary(survey)["toilets"]

    assert entry["longest_gap"]["length_km"] == pytest.approx(59.7)
    assert entry["longest_gap_covered_by"] == [
        {"category": "supplies", "count": 2, "nearest_km": 38.2, "nearest_offset_m": 43.0}
    ]
    assert entry["longest_gap_unknown_categories"] == []


def test_a_category_whose_query_failed_is_unknown_inside_a_gap():
    """Silence from a failed query is not absence (D-04)."""
    toilets = CategoryResult(name="toilets", radius_m=600.0, places=[])
    food = CategoryResult(name="food", radius_m=1200.0, places=None, error="gateway timeout")
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[toilets, food])

    entry = category_summary(survey)["toilets"]

    assert entry["longest_gap_covered_by"] == []
    assert entry["longest_gap_unknown_categories"] == ["food"]


def test_the_nearest_covering_candidate_is_the_one_nearest_the_track():
    """A gap has no reference position; what a rider acts on is the offset."""
    toilets = CategoryResult(name="toilets", radius_m=600.0, places=[])
    rest = CategoryResult(
        name="rest",
        radius_m=600.0,
        places=[
            _candidate("Far bench", 10.0, offset_m=500.0, category="rest"),
            _candidate("Close bench", 50.0, offset_m=12.0, category="rest"),
        ],
    )
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[toilets, rest])

    covering = category_summary(survey)["toilets"]["longest_gap_covered_by"]

    assert covering[0]["nearest_km"] == pytest.approx(50.0)
    assert covering[0]["nearest_offset_m"] == pytest.approx(12.0)


# --- the places query (D-84) -------------------------------------------------


def _pass_for_query():
    return [
        _place(65.0, "supplies", 1, name="Dino", tags={"shop": "supermarket"}),
        _place(64.5, "supplies", 2, name="Żabka", tags={"shop": "convenience"}),
        _place(64.6, "rest", 3, tags={"amenity": "bench"}),
        _place(64.7, "rest", 4, name="Wiata", tags={"amenity": "shelter"}),
        _place(82.5, "supplies", 5, name="Sklep", tags={"shop": "convenience"}),
    ]


def test_a_query_lists_a_stretch_along_the_route():
    places = query_places(_pass_for_query(), from_km=64.0, to_km=70.0)

    assert [p.osm_id for p in places] == [2, 3, 4, 1]


def test_a_query_filters_by_category_folded_name_and_tag():
    places = _pass_for_query()

    def ids(**filters):
        return [p.osm_id for p in query_places(places, **filters)]

    assert ids(categories=["supplies"]) == [2, 1, 5]
    assert ids(names=["zabka"]) == [2]
    # Several names: a place matching any, still in route order.
    assert ids(names=["zabka", "SKLEP"]) == [2, 5]
    assert ids(names=["zabka", "nowhere"]) == [2]
    assert ids(tags=[("shop", "convenience")]) == [2, 5]
    assert ids(tags=[("shop", None)]) == [2, 1, 5]


def test_a_tag_breakdown_counts_the_queried_keys_most_first():
    places = [
        *_pass_for_query(),
        _place(70.0, "attraction", 6, tags={"historic": "castle", "website": "x"}),
    ]

    breakdown = tag_breakdown(places, {"shop", "amenity", "historic"})

    assert breakdown == [
        ("shop=convenience", 2),
        ("amenity=bench", 1),
        ("amenity=shelter", 1),
        ("historic=castle", 1),
        ("shop=supermarket", 1),
    ]


def test_a_settlement_has_no_gap_and_covers_no_other_categorys():
    """D-83: a village node is a label, not a service."""
    toilets = CategoryResult(name="toilets", radius_m=600.0, places=[])
    settlement = CategoryResult(
        name="settlement",
        radius_m=1500.0,
        places=[_candidate("Bielawa", 40.0, category="settlement")],
    )
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[toilets, settlement])

    summary = category_summary(survey)

    assert summary["toilets"]["longest_gap_covered_by"] == []
    assert summary["toilets"]["longest_gap_unknown_categories"] == []
    assert summary["settlement"]["found"] == 1
    assert "longest_gap" not in summary["settlement"]


def test_the_settlement_category_queries_the_place_ranks_and_keeps_the_rank():
    query = CATEGORIES["settlement"].tags
    assert query == [("place", ["city", "town", "village", "hamlet"])]
    element = {
        "type": "node",
        "id": 7,
        "lat": _line()[1].lat,
        "lon": _line()[1].lon,
        "tags": {"place": "town", "name": "Bielawa", "population": "30000"},
    }
    place = place_from_element(element, "settlement", query, TrackIndex(_line()))
    assert place.tags == {"place": "town"}


def _route_2(*, water_points: bool) -> PlaceSurvey:
    """Route 2's supplies, food and water places (run `20261118T111127Z`, trimmed)."""
    fixture = json.loads((TEST_FIXTURES / "places" / "route-2-services.json").read_text("utf-8"))
    places = [Place(**entry, name=None, lat=0.0, lon=0.0, tags={}) for entry in fixture["places"]]
    results = [
        CategoryResult(
            name=name,
            radius_m=fixture["radius_m"][name],
            places=[p for p in places if p.category == name] if searched else None,
            searched=searched,
        )
        for name, searched in (("water", water_points), ("food", True), ("supplies", True))
    ]
    return PlaceSurvey(length_km=fixture["length_km"], bin_km=15.0, endpoint="x", results=results)


def test_route_2_has_no_95_km_water_gap_and_reads_water_points_not_searched():
    """D-35: one broken tap at km 0.5 made a 95.7 km gap past 84 shops and cafes."""
    survey = _route_2(water_points=False)

    water = water_summary(survey)
    assert water["answered_from"] == ["supplies", "food"]
    assert water["water_points"] == "not_searched"
    assert water["unknown_categories"] == ["water"]
    assert water["longest_gap"]["length_km"] < 30.0
    assert "longest_gap" not in category_summary(survey)["water"]
    assert _water_sentence(survey).endswith(
        f"longest gap {water['longest_gap']['length_km']:.1f} km, water points not searched."
    )
    assert _water_sentence(survey).startswith(" Water: from supplies and food,")


def test_water_points_join_the_water_row_once_fetched_and_have_no_gap_of_their_own():
    survey = _route_2(water_points=True)

    water = water_summary(survey)
    assert water["answered_from"] == ["supplies", "food", "water"]
    assert water["water_points"] == "ok"
    assert water["unknown_categories"] == []
    assert category_summary(survey)["water"]["found"] == 1
    assert "longest_gap" not in category_summary(survey)["water"]


def test_a_stretchs_gaps_are_bounded_by_its_own_ends_and_ignore_places_outside():
    found = stretch_gaps([5.0, 62.0, 70.0, 90.0, 120.0], 60.0, 100.0)

    assert [(g.from_km, g.to_km) for g in found] == [
        (60.0, 62.0),
        (62.0, 70.0),
        (70.0, 90.0),
        (90.0, 100.0),
    ]
    assert stretch_gaps([], 60.0, 100.0)[0].length_km == 40.0
    assert stretch_gaps([1.0], 50.0, 50.0) == []
