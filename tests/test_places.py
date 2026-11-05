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
    DEFAULT_REACH_BUDGET_M,
    CategoryResult,
    DensityBin,
    Place,
    PlaceSurvey,
    StopPosition,
    bin_candidate_weights,
    candidate_weight,
    dedupe,
    density_scan,
    density_windows,
    gaps,
    is_researched,
    longest_gap,
    match_stops,
    place_from_element,
    reach_cost_m,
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


# --- matching a stop to a place ---------------------------------------------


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


def test_a_stop_takes_a_place_inside_its_reach_budget():
    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=21.867)],
        [_candidate("Dom pod twierdza", 21.887, offset_m=170.0)],
        {"meal": ["food"]},
    )

    assert matches[0].place is not None
    assert matches[0].place.name == "Dom pod twierdza"
    assert matches[0].delta_km == pytest.approx(0.02)


def test_a_stop_beyond_its_reach_budget_stays_a_position():
    """The stop is never moved further to reach a place: that is the point."""
    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=21.867)],
        [_candidate("Cafe", 30.0)],
        {"meal": ["food"]},
    )

    assert matches[0].place is None
    assert matches[0].delta_km is None
    # Still reported, because "the nearest is 8 km on" is actionable.
    assert [place.name for place in matches[0].nearest] == ["Cafe"]


def test_a_place_too_far_off_the_track_cannot_answer_a_stop():
    """A 2.5 km attraction corridor must not send a rider 2.5 km off the route.

    The corridor is how widely the route was searched. It is not how far a
    rider will ride for a fifteen-minute break, and no detour is costed
    anywhere in this project.
    """
    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=36.32)],
        [_candidate("Platforma widokowa", 36.45, offset_m=915.0, category="attraction")],
        {"rest": ["attraction"]},
    )

    assert matches[0].place is None
    assert matches[0].nearest[0].name == "Platforma widokowa"


def test_the_tie_break_weighs_a_detour_against_riding_on():
    """Two named candidates in the budget: the cheaper one wins.

    The detour counts double, being ridden out and back, while the route is
    ridden either way and so counts a fifth. A hundred metres nearer the track
    therefore does buy most of a kilometre of extra route -- which is the
    change D-31 made, and the reverse of what the gate it replaced decided.
    """
    near_track_far_on = _candidate("Pub Wacus", 22.817, offset_m=69.0)
    off_track_right_here = _candidate("Dom pod twierdza", 21.887, offset_m=170.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=21.867)],
        [near_track_far_on, off_track_right_here],
        {"meal": ["food"]},
    )

    assert matches[0].place is near_track_far_on
    assert matches[0].cost_m == pytest.approx(328.0)


def test_a_detour_still_outweighs_riding_further_along():
    """The weights are not equal: the point is which way they are unequal."""
    right_here_off_track = _candidate("Bar", 20.0, offset_m=300.0)
    further_on_the_route = _candidate("Cafe", 21.0, offset_m=0.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [right_here_off_track, further_on_the_route],
        {"meal": ["food"]},
    )

    assert matches[0].place is further_on_the_route
    assert matches[0].cost_m == pytest.approx(200.0)


def test_the_budget_is_what_admits_a_candidate_not_its_distance_along_the_route():
    """The town slice 4's run threw away: 2 km on, and nearer the track.

    The bound it replaced ran before the cost and discarded exactly what the
    cost exists to weigh: this candidate was rejected on 1.0 km of along-track
    tolerance while sitting 14 m from the track.
    """
    bielawa = _candidate("Bielawa Frankowskiego", 38.38, offset_m=14.0, category="rest")

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=36.32)],
        [bielawa],
        {"rest": ["rest"]},
    )

    assert matches[0].place is bielawa
    assert matches[0].cost_m == pytest.approx(440.0, abs=0.5)


def test_a_candidate_outside_the_budget_is_rejected_on_cost():
    """And the cost is reported, so the refusal is in the rule's own terms."""
    viewpoint = _candidate("Platforma widokowa", 36.45, offset_m=1470.0, category="attraction")

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=36.32)],
        [viewpoint],
        {"rest": ["attraction"]},
    )

    assert matches[0].place is None
    assert reach_cost_m(viewpoint, 36.32) == pytest.approx(2966.0)


def test_the_order_is_cost_alone_and_a_name_does_not_outrank_it():
    """A-15's precedence is gone with the gate that bounded it (D-31).

    Deliberate, and incomplete: "an unnamed bench is not somewhere a rider can
    be told to meet" was a real point, and this is the behaviour until what a
    name is worth is a weight on the candidate that a cost can be traded
    against. Asserted rather than left implicit so that the gap is visible in
    the suite, not only in the decision.
    """
    unnamed_right_here = _candidate(None, 10.0, offset_m=10.0)
    named_further_on = _candidate("Cafe Przelecz", 10.3, offset_m=60.0)

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=10.0)],
        [unnamed_right_here, named_further_on],
        {"rest": ["food"]},
    )

    assert matches[0].place is unnamed_right_here
    assert reach_cost_m(unnamed_right_here, 10.0) == pytest.approx(20.0)
    assert reach_cost_m(named_further_on, 10.0) == pytest.approx(180.0)


def test_one_place_answers_one_stop():
    """Two breaks near one cafe do not both become it."""
    cafe = _candidate("Cafe", 21.9)
    matches = match_stops(
        [
            StopPosition(index=0, kind="meal", at_km=21.8),
            StopPosition(index=1, kind="meal", at_km=22.0),
        ],
        [cafe],
        {"meal": ["food"]},
    )

    assert matches[0].place is cafe
    assert matches[1].place is None
    assert matches[1].taken_elsewhere is cafe


def test_a_stop_kind_with_no_target_categories_matches_nothing():
    """Water is not a match target, so a kind mapped to nothing stays a position."""
    matches = match_stops(
        [StopPosition(index=0, kind="other", at_km=21.9)],
        [_candidate("Tap", 21.9, category="water")],
        {"meal": ["food"]},
    )

    assert matches[0].place is None
    assert matches[0].categories == ()


def test_matching_is_deterministic_for_identical_candidates():
    """Two places alike in every ranked term still order the same way each run."""
    pool = [_candidate("Cafe", 21.9, offset_m=50.0), _candidate("Cafe", 21.9, offset_m=50.0)]
    stop = [StopPosition(index=0, kind="meal", at_km=21.9)]

    first = match_stops(stop, pool, {"meal": ["food"]})[0].place
    second = match_stops(stop, list(reversed(pool)), {"meal": ["food"]})[0].place

    assert first is not None and second is not None
    assert first.key == second.key


def test_the_budget_fixes_the_along_route_reach_at_five_kilometres():
    """One number bounds both directions, which is the point of one number."""
    just_inside = _candidate("Bar", 24.9, offset_m=0.0)
    just_outside = _candidate("Cafe", 25.1, offset_m=0.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [just_outside],
        {"meal": ["food"]},
    )
    assert matches[0].place is None

    inside = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [just_inside],
        {"meal": ["food"]},
    )
    assert inside[0].place is just_inside
    assert inside[0].cost_m == pytest.approx(980.0)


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


def test_at_equal_cost_the_roofed_place_wins():
    """The slice-4 case: 7.8 m of reach cost chose between these two."""
    shelter = _candidate(None, 10.536, offset_m=47.1, category="rest")
    shelter.tags["amenity"] = "shelter"
    picnic = _candidate(None, 10.536, offset_m=43.2, category="rest")
    picnic.tags["tourism"] = "picnic_site"

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=10.88)],
        [shelter, picnic],
        {"rest": ["rest"]},
    )

    # The shelter is the dearer of the two to reach, and still the better stop.
    assert reach_cost_m(shelter, 10.88) > reach_cost_m(picnic, 10.88)
    assert matches[0].place is shelter
    assert matches[0].weight is not None
    assert matches[0].weight.components == ("roofed",)


def test_a_weight_orders_candidates_and_does_not_buy_reach():
    """Admissibility stays on the unweighted cost, or the budget would drift."""
    far_but_sheltered = _candidate("Shelter", 26.0, offset_m=0.0, category="rest")
    far_but_sheltered.tags["shelter"] = "yes"

    matches = match_stops(
        [StopPosition(index=0, kind="rest", at_km=20.0)],
        [far_but_sheltered],
        {"rest": ["rest"]},
    )

    assert reach_cost_m(far_but_sheltered, 20.0) == pytest.approx(1200.0)
    assert matches[0].place is None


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


# --- research as a weight component, not reach (D-32) ------------------------


def _reference(place: Place) -> tuple[str, int]:
    return (place.osm_type, place.osm_id)


def test_research_orders_two_candidates_already_in_reach():
    """Both reachable; the one the run researched answers the stop."""
    researched = _candidate("Cafe Ratusz", 20.3, offset_m=200.0)
    plain = _candidate("Bar Mleczny", 20.2, offset_m=190.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [researched, plain],
        {"meal": ["food"]},
        researched={_reference(researched)},
    )

    # The researched place is the dearer of the two to reach, and still chosen.
    assert reach_cost_m(researched, 20.0) > reach_cost_m(plain, 20.0)
    assert matches[0].place is researched
    assert matches[0].researched is True
    assert matches[0].weight is not None
    assert "researched" in matches[0].weight.components


def test_research_does_not_make_a_candidate_reachable():
    """A researched cafe three kilometres off-route is still three kilometres off."""
    far = _candidate("Cafe Ratusz", 23.0, offset_m=1500.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [far],
        {"meal": ["food"]},
        researched={_reference(far)},
    )

    assert reach_cost_m(far, 20.0) > DEFAULT_REACH_BUDGET_M
    assert matches[0].place is None


def test_an_unresearched_match_carries_no_research_component():
    plain = _candidate("Bar Mleczny", 20.1, offset_m=100.0)

    matches = match_stops(
        [StopPosition(index=0, kind="meal", at_km=20.0)],
        [plain],
        {"meal": ["food"]},
        researched={("node", 999999)},
    )

    assert matches[0].place is plain
    assert matches[0].researched is False
    assert matches[0].weight is not None
    assert matches[0].weight.components == ("named",)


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


def test_a_negative_reach_budget_is_refused():
    with pytest.raises(ValueError, match="reach_budget_m"):
        match_stops([], [], {}, reach_budget_m=-1.0)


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
