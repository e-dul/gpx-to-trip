"""Tests for the discovery pass: parsing, deduplication, gaps, and binning.

Offline throughout. The responses in tests/fixtures/overpass are recorded
Overpass output, trimmed; nothing here reaches the network.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from gpx_to_trip.geo import Point, ProfileBin
from gpx_to_trip.places import (
    CATEGORIES,
    VERTEX_SPACING_FRACTION,
    CategoryResult,
    DensityBin,
    Place,
    PlaceSurvey,
    bin_candidate_weights,
    candidate_weight,
    centre_tolerance_for,
    dedupe,
    density_scan,
    density_windows,
    gaps,
    is_researched,
    longest_gap,
    place_from_element,
    query_radius_for,
    route_bins,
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


def _candidate(
    name: str | None, at_km: float, offset_m: float = 50.0, category: str = "food"
) -> Place:
    """A place at a position, identified by that position so keys stay distinct."""
    return Place(
        osm_type="node",
        osm_id=int(at_km * 1000) + int(offset_m),
        category=category,
        name=name,
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags={},
    )


def _reference(place: Place) -> tuple[str, int]:
    return (place.osm_type, place.osm_id)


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
    place = place_from_element(element, "natural", CATEGORIES["natural"].tags, _line())

    assert place is not None
    assert place.osm_type == "way"
    assert place.name == "Zbiornik Sudety"
    assert place.tags == {"landuse": "reservoir"}


def test_every_natural_tag_the_pass_named_is_matched():
    """`natural=water`, `landuse=reservoir`, `natural=peak`, `natural=beach`."""
    wanted = [("natural", "water"), ("landuse", "reservoir"), ("natural", "peak")]
    wanted.append(("natural", "beach"))
    for index, (key, value) in enumerate(wanted):
        element = {
            "type": "node",
            "id": 600 + index,
            "lat": 49.4717,
            "lon": 20.0192,
            "tags": {key: value},
        }
        place = place_from_element(element, "natural", CATEGORIES["natural"].tags, _line())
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
        results=[CategoryResult(name="water", radius_m=400.0, places=places)],
    )
    worst = survey.category_summary()["water"]["longest_gap"]

    assert worst["length_km"] == pytest.approx(65.0)
    assert (worst["from_km"], worst["to_km"]) == (5.0, 70.0)


def test_longest_gap_of_nothing_is_none():
    assert longest_gap([]) is None


def test_vertex_spacing_follows_the_search_radius():
    """Spacing is meaningful against the radius, not in absolute metres."""
    assert vertex_spacing_for(4000.0) == pytest.approx(3000.0)
    assert vertex_spacing_for(1200.0) == pytest.approx(900.0)
    assert vertex_spacing_for(2500.0) < 2500.0


def test_a_small_radius_is_spaced_by_the_floor_margin():
    """Under the floor the spacing is ``1200 - radius``, which covers the radius (D-52)."""
    assert query_radius_for(400.0) == pytest.approx(1200.0)
    assert vertex_spacing_for(400.0) == pytest.approx(800.0)
    assert query_radius_for(600.0) == pytest.approx(1200.0)
    assert vertex_spacing_for(600.0) == pytest.approx(600.0)


def test_the_floor_never_makes_a_query_denser_than_the_default():
    """Just under 1200 m the margin would vanish; such a radius is queried as it stands."""
    assert query_radius_for(700.0) == pytest.approx(700.0)
    assert vertex_spacing_for(700.0) == pytest.approx(525.0)
    for radius in (100.0, 400.0, 600.0, 685.0, 700.0, 1100.0, 1200.0, 2500.0):
        assert vertex_spacing_for(radius) >= radius * VERTEX_SPACING_FRACTION - 1e-9, radius


def test_under_the_floor_every_place_within_the_radius_is_inside_a_circle():
    """The guarantee, on a track that winds: no place near the track falls between circles.

    Every skipped track point is within the spacing of a kept vertex, so a place
    within ``radius`` of any track point is within ``query radius`` of a vertex.
    Checked directly: places are put at ``radius`` off every track point.
    """
    from gpx_to_trip.geo import decimate_indices, haversine_m

    track = [
        Point(49.47 + i * 0.0009, 20.02 + (0.004 if (i // 3) % 2 else -0.004)) for i in range(120)
    ]
    radius = 400.0
    query = query_radius_for(radius)
    kept = [track[index] for index in decimate_indices(track, vertex_spacing_for(radius))]
    metres_per_degree_lon = 111_320.0 * 0.6494  # cos(49.5 deg)
    for point in track:
        place = Point(point.lat, point.lon + radius / metres_per_degree_lon)
        assert min(haversine_m(place, vertex) for vertex in kept) <= query + 1.0


def test_a_way_centre_keeps_the_tolerance_it_had_before_the_floor():
    """A wider query must not widen what a category accepts."""
    assert centre_tolerance_for(400.0) == pytest.approx(300.0)
    assert centre_tolerance_for(4000.0) == pytest.approx(3000.0)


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


# --- the joined per-bin table ------------------------------------------------


def _profile_bin(from_km: float, to_km: float, ascent_m: float | None, cumulative=None):
    return ProfileBin(
        from_km=from_km,
        to_km=to_km,
        point_count=10,
        points_with_elevation=10 if ascent_m is not None else 0,
        ascent_m=ascent_m,
        descent_m=0.0 if ascent_m is not None else None,
        min_elevation_m=None,
        max_elevation_m=None,
        cumulative_ascent_m=cumulative,
    )


def _flat_rules():
    """Ten minutes a kilometre ridden, one minute of rest per ten ridden."""
    return (
        lambda distance_km, ascent_m: None if ascent_m is None else distance_km * 10.0,
        lambda riding_min, ascent_m: None if riding_min is None else riding_min / 10.0,
    )


def _table(profile_bins, results, **overrides):
    riding, rest = _flat_rules()
    kwargs = {
        "bin_km": 1.0,
        "length_km": profile_bins[-1].to_km,
        "ascent_threshold_m": 3.0,
        "riding_minutes": riding,
        "rest_minutes": rest,
    }
    return route_bins(profile_bins, results, **{**kwargs, **overrides})


def test_the_table_carries_terrain_density_and_accrual_side_by_side():
    """The reading a day is made from is all three at once, never one score."""
    bins = [_profile_bin(0.0, 1.0, 10.0), _profile_bin(1.0, 2.0, 50.0)]
    results = [
        CategoryResult(
            name="food", radius_m=1200.0, places=[_place(0.5, "food"), _place(1.5, "food", 2)]
        )
    ]

    table = _table(bins, results)

    first, second = table.bins
    assert first.counts == {"food": 1}
    assert first.profile.ascent_m == 10.0
    assert first.riding_min == pytest.approx(10.0)
    assert first.rest_min_accrued == pytest.approx(1.0)
    assert second.rest_min_cumulative == pytest.approx(2.0)


def test_per_bin_counts_sum_to_what_the_category_found():
    """A cluster past the last track point must not fall out of the final bin."""
    bins = [_profile_bin(0.0, 1.0, 5.0), _profile_bin(1.0, 2.0, 5.0)]
    places = [_place(0.5, "water", 1), _place(1.5, "water", 2), _place(2.4, "water", 3)]
    results = [CategoryResult(name="water", radius_m=400.0, places=places)]

    table = _table(bins, results)

    assert [bin_.counts["water"] for bin_ in table.bins] == [1, 2]
    assert sum(bin_.counts["water"] for bin_ in table.bins) == table.categories["water"]["found"]


def test_a_failed_category_is_absent_from_the_counts_rather_than_zero():
    """A zero is a negative search result; a lost query is not one (D-04)."""
    bins = [_profile_bin(0.0, 1.0, 5.0)]
    results = [
        CategoryResult(name="water", radius_m=400.0, places=[]),
        CategoryResult(name="food", radius_m=1200.0, places=None, error="rate_limited"),
    ]

    table = _table(bins, results)

    assert table.bins[0].counts == {"water": 0}
    assert table.categories["food"]["status"] == "failed"
    assert table.categories["food"]["found"] is None


def test_an_unmeasured_bin_stops_the_running_total_instead_of_guessing_it():
    bins = [
        _profile_bin(0.0, 1.0, 10.0),
        _profile_bin(1.0, 2.0, None),
        _profile_bin(2.0, 3.0, 10.0),
    ]

    table = _table(bins, [])

    accrued = [bin_.rest_min_accrued for bin_ in table.bins]
    cumulative = [bin_.rest_min_cumulative for bin_ in table.bins]
    assert accrued == [pytest.approx(1.0), None, pytest.approx(1.0)]
    assert cumulative[0] == pytest.approx(1.0)
    assert cumulative[1] is None and cumulative[2] is None, "an understated total is not reported"


def test_a_sheltered_rest_place_is_counted_separately_from_a_bench():
    """498 rest places on the example route hold 76 roofed ones; the flat count hides it."""
    bins = [_profile_bin(0.0, 1.0, 5.0)]
    places = [
        _place(0.1, "rest", 1, tags={"amenity": "bench"}),
        _place(0.2, "rest", 2, tags={"amenity": "shelter"}),
        _place(0.3, "rest", 3, tags={"highway": "bus_stop", "shelter": "yes"}),
        _place(0.4, "rest", 4, tags={"highway": "bus_stop", "shelter": "no"}),
        _place(0.5, "rest", 5, tags={"highway": "bus_stop"}),
        _place(0.6, "rest", 6, tags={"tourism": "picnic_site"}),
    ]

    table = _table(bins, [CategoryResult(name="rest", radius_m=600.0, places=places)])

    counts = table.bins[0].counts
    assert counts["rest"] == 6
    # A bus stop silent about a roof is unknown, and a picnic site's tags do not
    # establish one either: only shelter=yes, covered=yes and amenity=shelter do.
    assert counts["rest_sheltered"] == 2


def test_the_table_records_the_threshold_its_terrain_was_measured_with():
    """Without it a reader cannot tell whether it matches the route step's profile."""
    table = _table([_profile_bin(0.0, 1.0, 5.0)], [], ascent_threshold_m=8.0)

    assert table.to_dict()["ascent_threshold_m"] == 8.0
    assert "no day boundary" in table.to_dict()["note"]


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

    assert candidate_weight(with_hours).components == ("named",)


def test_bin_weights_are_a_mean_and_an_empty_bin_has_none():
    """A bin with no candidate is absent, not 1.0: unknown is not average."""
    bins = [
        DensityBin(from_km=0.0, to_km=1.0, counts={"rest": 2}),
        DensityBin(from_km=1.0, to_km=2.0, counts={"rest": 0}),
    ]
    plain = _candidate(None, 0.2, offset_m=10.0, category="rest")
    named_and_roofed = _candidate("Shelter", 0.8, offset_m=10.0, category="rest")
    named_and_roofed.tags["shelter"] = "yes"

    weights = bin_candidate_weights([plain, named_and_roofed], "rest", bins)

    assert weights == {0: pytest.approx((1.0 + 2.0) / 2)}


def test_the_research_join_is_the_osm_reference_and_not_the_name():
    """A worker's spelling cannot credit the wrong place (D-37)."""
    place = _candidate("Katedra św. Jana", 20.1, offset_m=100.0)

    assert is_researched(place, {_reference(place)}) is True
    assert is_researched(place, {("way", place.osm_id)}) is False
    assert candidate_weight(place, researched=True).components == ("named", "researched")


def test_research_reaches_a_window_score_as_well_as_a_match():
    """One weight, used at both places a candidate is weighed (D-32)."""
    bins = [DensityBin(from_km=0.0, to_km=1.0, counts={"rest": 1})]
    place = _candidate(None, 0.5, offset_m=10.0, category="rest")

    assert bin_candidate_weights([place], "rest", bins) == {0: pytest.approx(1.0)}
    weighted = bin_candidate_weights([place], "rest", bins, researched={_reference(place)})
    assert weighted == {0: pytest.approx(1.5)}


# --- a gap in one category is not a gap in everything -----------------------


def test_a_reported_gap_says_which_categories_cover_it():
    """The slice-4 run warned about 43.7 km of dry route past a supermarket."""
    water = CategoryResult(
        name="water", radius_m=400.0, places=[_candidate(None, 5.0, category="water")]
    )
    supplies = CategoryResult(
        name="supplies",
        radius_m=1500.0,
        places=[
            _candidate("Market", 38.2, offset_m=43.0, category="supplies"),
            _candidate("Shop", 40.0, offset_m=120.0, category="supplies"),
        ],
    )
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[water, supplies])

    entry = survey.category_summary()["water"]

    assert entry["longest_gap"]["length_km"] == pytest.approx(59.7)
    assert entry["longest_gap_covered_by"] == [
        {"category": "supplies", "count": 2, "nearest_km": 38.2, "nearest_offset_m": 43.0}
    ]
    assert entry["longest_gap_unknown_categories"] == []


def test_a_category_whose_query_failed_is_unknown_inside_a_gap():
    """Silence from a failed query is not absence (D-04)."""
    water = CategoryResult(name="water", radius_m=400.0, places=[])
    food = CategoryResult(name="food", radius_m=1200.0, places=None, error="gateway timeout")
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[water, food])

    entry = survey.category_summary()["water"]

    assert entry["longest_gap_covered_by"] == []
    assert entry["longest_gap_unknown_categories"] == ["food"]


def test_the_nearest_covering_candidate_is_the_one_nearest_the_track():
    """A gap has no reference position; what a rider acts on is the offset."""
    water = CategoryResult(name="water", radius_m=400.0, places=[])
    rest = CategoryResult(
        name="rest",
        radius_m=600.0,
        places=[
            _candidate("Far bench", 10.0, offset_m=500.0, category="rest"),
            _candidate("Close bench", 50.0, offset_m=12.0, category="rest"),
        ],
    )
    survey = PlaceSurvey(length_km=64.7, bin_km=15.0, endpoint="x", results=[water, rest])

    covering = survey.category_summary()["water"]["longest_gap_covered_by"]

    assert covering[0]["nearest_km"] == pytest.approx(50.0)
    assert covering[0]["nearest_offset_m"] == pytest.approx(12.0)


def test_a_category_row_reads_as_what_was_searched_for():
    """CATEGORIES carried descriptions nothing used, so rows were generated."""
    assert CATEGORIES["food"].description == "Restaurants, cafes, bars, pubs and takeaways"
    # An enumeration, not a caveat: the caveats belong to a source's
    # limitations, where a reader looks for them (D-35).
    assert "verification" not in CATEGORIES["attraction"].description


# --- density windows ---------------------------------------------------------


def _bins(counts: list[int], category: str = "attraction") -> list[DensityBin]:
    """One bin per kilometre, carrying only the count the rule reads."""
    return [
        DensityBin(from_km=float(index), to_km=float(index + 1), counts={category: count})
        for index, count in enumerate(counts)
    ]


def test_a_window_is_a_run_of_route_not_a_single_bin():
    """A cluster is a stretch a rider rides into, so the shoulder belongs to it.

    The measured case: the route's last two kilometres hold 15 and 178. A bin
    threshold keeps only the second; the window keeps both, which is the
    stretch someone would say the town is.
    """
    counts = [1] * 60 + [15, 178]
    windows = density_windows(_bins(counts), "attraction")

    assert len(windows) == 1
    assert (windows[0].from_km, windows[0].to_km) == (60.0, 62.0)
    assert windows[0].count == 193


# The attraction count per kilometre of ``example/single-day.gpx``, as the
# route-bins artifact of runs/20261103T092105Z-bins-offline holds it. The empty
# kilometres are load-bearing: they are two thirds of the route and they are
# what puts the mean occupied kilometre at 9.7, which is what lets the 15 at
# km 63 join the 178 at km 64 into one stretch.
MEASURED_ATTRACTION_COUNTS = [
    75,
    4,
    1,
    0,
    0,
    1,
    0,
    1,
    0,
    1,
    2,
    0,
    1,
    1,
    2,
    0,
    5,
    6,
    0,
    15,
    7,
    0,
    7,
    5,
    3,
    0,
    1,
    0,
    1,
    0,
    0,
    2,
    1,
    1,
    4,
    3,
    3,
    2,
    5,
    0,
    1,
    11,
    0,
    1,
    4,
    2,
    0,
    1,
    0,
    0,
    6,
    1,
    0,
    0,
    1,
    0,
    14,
    0,
    3,
    1,
    0,
    0,
    7,
    15,
    178,
]


def test_the_core_factor_is_not_load_bearing_over_the_measured_range():
    """Two, three and four all select the same stretches on the measured route.

    That indifference is the property an absolute count per kilometre cannot
    have, and the reason the rule is relative to the route's own scale. The
    two stretches are the two town centres a rider would name.
    """
    bins = _bins(MEASURED_ATTRACTION_COUNTS)
    selected = {
        factor: [
            (window.from_km, window.to_km, window.count)
            for window in density_windows(bins, "attraction", core_factor=factor)
        ]
        for factor in (2.0, 3.0, 4.0)
    }

    assert selected[2.0] == selected[3.0] == selected[4.0]
    assert selected[2.0] == [(0.0, 1.0, 75), (63.0, 65.0, 193)]


def test_a_route_with_no_cluster_promotes_nothing():
    """The failure a purely relative rule would have: noise above a low mean.

    Where the mean occupied kilometre holds 1.5, a kilometre of three clears
    twice the mean. The occupancy bound is what rejects it, and it is stated in
    the unit of the decision rather than picked.
    """
    counts = [1, 2, 1, 3, 1, 2, 1, 1, 2, 1]
    assert density_windows(_bins(counts), "attraction") == []


def test_a_category_never_searched_has_no_density_rather_than_zero():
    """A bin omits a category whose query failed, so absent is unknown."""
    assert density_windows(_bins([75, 1, 178]), "rest") == []


def test_the_score_is_a_weight_per_kilometre_and_per_square_kilometre():
    """Per km2 is what makes two categories comparable: the corridor is 2r wide."""
    window = density_windows(_bins([1] * 10 + [60]), "attraction")[0]

    assert window.span_km == pytest.approx(1.0)
    assert window.per_km == pytest.approx(60.0)
    assert window.per_km2(2500.0) == pytest.approx(12.0)
    assert window.per_km2(0.0) is None


def test_a_weight_changes_the_score_without_changing_its_shape():
    """One museum against sixty wayside crosses, once ranking can tell them apart."""
    bins = _bins([1] * 10 + [60])
    plain = density_windows(bins, "attraction")[0]
    weighted = density_windows(bins, "attraction", weights={10: 0.5})[0]

    assert weighted.count == plain.count == 60
    assert weighted.weight == pytest.approx(30.0)
    assert weighted.per_km == pytest.approx(30.0)


def test_a_non_positive_core_factor_is_refused():
    with pytest.raises(ValueError, match="core_factor"):
        density_windows(_bins([1, 2]), "attraction", core_factor=0.0)


def test_a_scan_keeps_what_the_occupancy_bound_turned_down():
    """A stretch that cleared the core and held too little is a measured result.

    Kept for the reason an unmatched stop keeps its search: a reader who sees
    only the accepted windows cannot tell a route with no centre from a rule
    that came close and said no.
    """
    # Seven kilometres of one candidate each and one of three: the mean over
    # occupied kilometres is 1.25, so the core is 2.5 and the three clears it,
    # while three candidates cannot fill an hour at ten minutes each.
    counts = [1, 1, 1, 1, 1, 1, 1, 3]
    scan = density_scan(_bins(counts), "attraction")

    assert scan is not None
    assert scan.background_per_km == pytest.approx(1.25)
    assert scan.core_per_km == pytest.approx(2.5)
    assert scan.accepted == []
    assert [(window.from_km, window.count) for window in scan.rejected] == [(7.0, 3)]
    # The thin wrapper returns only what was accepted, which is why the scan
    # exists for a caller that has to write down the whole answer.
    assert density_windows(_bins(counts), "attraction") == []


def test_a_scan_of_a_category_never_counted_is_none_not_empty():
    """None says unknown; an empty accepted list says searched and nothing found."""
    assert density_scan(_bins([75, 1, 178]), "rest") is None

    searched = density_scan(_bins([1, 2, 1, 2]), "attraction")
    assert searched is not None
    assert searched.accepted == []


def test_a_scan_scores_every_bin_not_only_the_selected_ones():
    """The selection is a filter; the scan keeps the table it filtered.

    A reader given only the chosen windows cannot check the choice without
    redoing its arithmetic, which is not review.
    """
    counts = [1, 1, 1, 1, 1, 1, 1, 20, 1, 1]
    scan = density_scan(_bins(counts), "attraction")

    assert scan is not None
    assert len(scan.bins) == len(counts)
    roles = [b.role for b in scan.bins]
    assert roles.count("core") == 1
    assert roles[7] == "core"
    assert scan.bins[7].window == 1
    assert scan.bins[7].ratio_to_background == pytest.approx(20 / scan.background_per_km)
    # A kilometre below the background belongs to no window and says so.
    assert scan.bins[0].role == "below"
    assert scan.bins[0].window is None


def test_a_bin_with_no_count_for_the_category_is_unknown_not_below():
    """A bin omits a category whose query failed, and absence is not a low score."""
    # Enough quiet kilometres that the busy one clears twice the background:
    # with only two counted bins the larger would dominate the mean it is
    # compared against, and nothing could ever be a core.
    bins = [
        DensityBin(from_km=0.0, to_km=1.0, counts={"attraction": 40}),
        DensityBin(from_km=1.0, to_km=2.0, counts={}),
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 1})
            for km in range(2, 10)
        ),
    ]
    scan = density_scan(bins, "attraction")

    assert scan is not None
    assert [b.role for b in scan.bins[:3]] == ["core", "unknown", "below"]
    assert scan.bins[1].count is None
    assert scan.bins[1].per_km is None
    assert scan.bins[1].ratio_to_background is None


def test_a_window_bounded_by_an_uncounted_kilometre_records_it():
    """F6: unknown bounds the window, and the window says which kilometre.

    The uncounted kilometre splits one stretch into two: it cannot seed a core
    and cannot extend a window, because neither test can be answered about it.
    What it must not do is pass silently, which would make each half's count
    read as a measurement over the whole stretch.
    """
    bins = [
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 40})
            for km in (0, 1)
        ),
        DensityBin(from_km=2.0, to_km=3.0, counts={}),
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 40})
            for km in (3, 4)
        ),
        *(
            DensityBin(from_km=float(km), to_km=float(km + 1), counts={"attraction": 1})
            for km in range(5, 20)
        ),
    ]
    scan = density_scan(bins, "attraction")

    assert scan is not None
    first, second = scan.accepted
    assert (first.from_km, first.to_km) == (0.0, 2.0)
    assert (second.from_km, second.to_km) == (3.0, 5.0)
    # Each is bounded by the one kilometre nobody counted, and says so.
    assert first.unknown_km == ((2.0, 3.0),)
    assert second.unknown_km == ((2.0, 3.0),)
    assert not first.span_measured and not second.span_measured
    # The count is over counted kilometres only: the unknown one adds no zero.
    assert first.count == second.count == 80


def test_a_window_whose_boundaries_were_counted_is_measured():
    """The negative: a stretch the route itself thins out around states nothing."""
    window = density_windows(_bins([1] * 10 + [60] + [1] * 5), "attraction")[0]

    assert window.unknown_km == ()
    assert window.span_measured


def test_a_short_final_bin_reports_its_own_density():
    """per_km divides by the bin's own length, so a part-kilometre is not read as one."""
    bins = [
        DensityBin(from_km=0.0, to_km=1.0, counts={"attraction": 10}),
        DensityBin(from_km=1.0, to_km=1.5, counts={"attraction": 10}),
    ]
    scan = density_scan(bins, "attraction")

    assert scan is not None
    assert scan.bins[0].per_km == pytest.approx(10.0)
    assert scan.bins[1].per_km == pytest.approx(20.0)
    # The threshold, however, is still compared against the raw count: both
    # bins carry 10 and both score the same ratio. That is the inconsistency
    # the per-bin table exposes, pinned here so a fix is a deliberate change.
    assert scan.bins[0].ratio_to_background == scan.bins[1].ratio_to_background
