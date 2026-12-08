"""`discovery` directly: what a pass decides and checks, apart from fetching and writing."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.discovery import (
    answer_age_s,
    carried_results,
    carries,
    category_geometry,
    category_result,
    check_categories,
    nothing_retrieved,
    outside_boxes,
    overpass_source,
    place_issues,
    places_answer,
    query_span,
    select_categories,
    stretch_view,
)
from gpx_to_trip.models.request import RouteInterval
from gpx_to_trip.models.sources import Source
from gpx_to_trip.place_rules import CategoryResult
from gpx_to_trip.survey import PlaceSurvey
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.utils.geo import BoundingBox, Point


def _place(osm_id: int, at_km: float, offset_m: float, category: str = "food") -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category=category,
        name=f"Place {osm_id}",
        lat=50.0,
        lon=16.0,
        at_km=at_km,
        offset_m=offset_m,
        tags={"amenity": "cafe"},
    )


def test_select_categories_applies_a_radius_override_and_refuses_an_unsearched_one():
    selected = select_categories(["food", "water"], ["water=250"])

    assert selected["water"].radius_m == 250.0
    assert selected["food"].radius_m == CATEGORIES["food"].radius_m
    with pytest.raises(ValueError, match="does not search"):
        select_categories(["food"], ["overnight=500"])
    with pytest.raises(ValueError, match="must be positive"):
        select_categories(["food"], ["food=0"])


def test_a_pass_is_carried_only_with_the_same_track_and_parameters():
    previous = {"gpx": "a.gpx", "radius": [], "segment_km": 10.0, "query_budget": 4}

    assert carries(previous, {**previous, "endpoint": None})
    assert not carries(previous, {**previous, "gpx": "b.gpx"})
    assert not carries(previous, {**previous, "query_budget": 8})
    assert not carries(previous, {**previous, "segment_km": 5.0})


def test_a_pass_of_the_circles_geometry_is_not_carried():
    """A pass written before rectangles has a vertex spacing and no segment length (D-11)."""
    circles = {"gpx": "a.gpx", "radius": [], "vertex_spacing_m": None, "query_budget": 420}
    current = {"gpx": "a.gpx", "radius": [], "segment_km": 10.0, "query_budget": 420}

    assert not carries(circles, current)


def test_only_a_category_answered_is_carried_with_its_own_sources():
    document = {
        "categories": {
            "food": {"status": "ok", "radius_m": 1200.0},
            "water": {"status": "failed", "radius_m": 400.0},
        }
    }
    register = [
        Source(id="osm-food-1", title="t", tier="crowd_sourced"),
        Source(id="osm-water-1", title="t", tier="crowd_sourced"),
    ]

    carried = carried_results(document, [_place(1, 3.0, 50.0)], register)

    assert list(carried) == ["food"]
    result, sources = carried["food"]
    assert [p.osm_id for p in result.places] == [1]
    assert [s.id for s in sources] == ["osm-food-1"]


def test_a_category_result_keeps_what_is_within_its_radius_and_the_segment_length():
    category = CATEGORIES["water"]
    places = [_place(1, 1.0, 100.0, "water"), _place(2, 2.0, 650.0, "water")]
    places.append(_place(3, 3.0, 900.0, "water"))

    result = category_result("water", category, places, failure=None, segment_km=10.0)

    # 400 m and the 300 m centre tolerance: 650 m is a way's centre, 900 m is past it.
    assert [p.osm_id for p in result.places] == [1, 2]
    assert result.segment_km == 10.0
    failed = category_result("water", category, places, failure="timeout", segment_km=10.0)
    assert failed.places is None and failed.error == "timeout"


def test_a_place_outside_every_rectangle_of_its_request_is_counted():
    box = BoundingBox(min_lat=49.9, min_lon=15.9, max_lat=50.1, max_lon=16.1)
    far = BoundingBox(min_lat=51.0, min_lon=17.0, max_lat=51.1, max_lon=17.1)
    inside = _place(1, 1.0, 100.0)

    assert outside_boxes([inside], [box]) == 0
    assert outside_boxes([inside], [far]) == 1
    assert outside_boxes([inside], [far, box]) == 0


def test_nothing_retrieved_names_the_first_error_only_when_every_search_failed():
    failed = CategoryResult(name="food", radius_m=1.0, places=None, error="down")
    unasked = CategoryResult(name="water", radius_m=1.0, places=None, searched=False)
    answered = CategoryResult(name="toilets", radius_m=1.0, places=[])

    assert nothing_retrieved([failed, unasked]) == "down"
    assert nothing_retrieved([failed, answered]) is None


def test_a_source_is_dated_by_the_answer_not_the_clock():
    fetched = datetime(2026, 10, 1, tzinfo=UTC)

    source = overpass_source("https://example.test", "food", "food-cafe", 2, fetched, 7)

    assert source.id == "osm-food-cafe-2"
    assert source.retrieved_at == fetched
    assert "Returned 7 elements." in source.limitations
    assert answer_age_s(False, fetched) == 0.0
    assert answer_age_s(True, fetched, fetched + timedelta(hours=2)) == 7200.0


def test_place_issues_say_unknown_apart_from_none_found():
    survey = PlaceSurvey(
        length_km=20.0,
        bin_km=5.0,
        endpoint="e",
        results=[
            CategoryResult(name="food", radius_m=1200.0, places=None, error="timeout"),
            CategoryResult(name="toilets", radius_m=600.0, places=[]),
        ],
    )

    codes = {issue.code: issue for issue in place_issues(survey)}

    assert codes["places_query_failed"].severity == "warning"
    assert codes["places_not_found"].severity == "info"


def test_a_query_is_a_point_with_its_reach_or_a_stretch():
    assert query_span(10.0, 2.0, None, None) == (8.0, 12.0)
    assert query_span(None, None, 3.0, None) == (3.0, None)
    with pytest.raises(Refusal) as point_and_stretch:
        query_span(10.0, 2.0, 1.0, None)
    assert point_and_stretch.value.code == "query_point_and_stretch"
    with pytest.raises(Refusal) as no_reach:
        query_span(10.0, None, None, None)
    assert no_reach.value.code == "query_point_needs_reach"
    with pytest.raises(Refusal) as unknown:
        check_categories(["food", "castles"])
    assert unknown.value.code == "unknown_category"


def test_a_cut_keeps_the_quickest_to_reach_and_counts_the_rest_by_tag():
    places = [_place(i, float(i), 100.0 * i) for i in range(1, 6)]

    answer = places_answer(
        places,
        categories=[],
        from_km=None,
        to_km=None,
        name=None,
        tags=[],
        at_km=None,
        speed_kmh=None,
        limit=2,
    )

    assert answer.cut and len(answer.matched) == 5
    assert [p.osm_id for p, _ in answer.listed] == [1, 2]
    assert answer.breakdown == [("amenity=cafe", 5)]
    assert answer.speed_kmh > 0


def _bin(from_km: float, food: int) -> dict:
    return {"from_km": from_km, "to_km": from_km + 10.0, "counts": {"food": food}}


def test_a_stretch_view_leaves_out_what_was_not_searched_and_names_a_gap_over_the_rhythm():
    table = {
        "bins": [_bin(0.0, 2), _bin(10.0, 0), _bin(20.0, 0), _bin(30.0, 0), _bin(40.0, 1)],
        "categories": {"food": {"status": "ok"}, "water": {"status": "not_searched"}},
    }

    view = stretch_view(
        table,
        ["food", "water"],
        from_km=None,
        to_km=None,
        every=RouteInterval(km=20.0),
        speed_kmh=None,
    )

    assert view.categories == ["food"]
    assert view.not_searched == ["water"]
    assert view.longest_without == 30.0
    assert [issue.code for issue in view.over_issues()] == ["stretch_longer_than_resupply_every"]


def test_a_failed_category_is_left_out_and_named_not_counted_as_none():
    """Route 2: food answered 504 and read as no food along the whole route."""
    bins = [
        {"from_km": km, "to_km": km + 10.0, "counts": {"supplies": 1 if km in (0.0, 40.0) else 0}}
        for km in (0.0, 10.0, 20.0, 30.0, 40.0)
    ]
    table = {
        "bins": bins,
        "categories": {"food": {"status": "failed"}, "supplies": {"status": "ok"}},
    }

    view = stretch_view(
        table, ["food", "supplies"], from_km=None, to_km=None, every=None, speed_kmh=None
    )

    assert (view.categories, view.failed, view.not_searched) == (["supplies"], ["food"], [])
    assert all("food" not in s.counts for s in view.stretches)
    assert view.longest_without == 30.0


def test_nothing_left_to_roll_up_is_no_stretch_not_an_unserved_route():
    table = {
        "bins": [{"from_km": 0.0, "to_km": 10.0, "counts": {}}],
        "categories": {"food": {"status": "failed"}, "water": {"status": "not_searched"}},
    }

    view = stretch_view(
        table,
        ["food", "water"],
        from_km=None,
        to_km=None,
        every=RouteInterval(km=5.0),
        speed_kmh=None,
    )

    assert (view.stretches, view.longest_without, view.over_issues()) == ([], None, [])
    assert (view.failed, view.not_searched) == (["food"], ["water"])


def test_a_category_is_searched_in_rectangles_padded_by_its_own_radius():
    points = [Point(50.0, 16.0 + i * 0.001) for i in range(300)]
    distances = [float(i * 71.5) for i in range(300)]

    narrow = category_geometry(CATEGORIES["water"], points, distances)
    wide = category_geometry(CATEGORIES["overnight"], points, distances)
    short = category_geometry(CATEGORIES["water"], points, distances, segment_km=5.0)

    assert len(narrow) == len(wide) == 3
    assert len(short) == 5
    assert narrow[0].box.max_lat < wide[0].box.max_lat
    assert narrow[-1].to_km == pytest.approx(distances[-1] / 1000.0)


def _kind(osm_id: int, tags: dict[str, str]) -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category="attraction",
        name=f"Place {osm_id}",
        lat=50.0,
        lon=16.0,
        at_km=float(osm_id),
        offset_m=100.0,
        tags=tags,
    )


def test_a_minor_kind_the_request_did_not_name_is_set_aside():
    """Searched, so never not searched; out of the places every reader reads (D-84)."""
    places = [
        _kind(1, {"historic": "castle"}),
        _kind(2, {"historic": "memorial"}),
        _kind(3, {"tourism": "artwork"}),
    ]
    category = CATEGORIES["attraction"]

    result = category_result("attraction", category, places, failure=None, segment_km=10.0)
    assert [p.osm_id for p in result.places] == [1]
    assert result.set_aside_counts == {"artwork": 1, "memorial": 1}
    assert result.status == "ok"

    kept = category_result(
        "attraction", category, places, failure=None, segment_km=10.0, kept_kinds=["memorial"]
    )
    assert [p.osm_id for p in kept.places] == [1, 2]
    assert kept.set_aside_counts == {"artwork": 1}


def test_a_kind_asked_for_later_comes_back_from_the_carried_pass_with_no_query():
    castle, memorial = _kind(1, {"historic": "castle"}), _kind(2, {"historic": "memorial"})
    document = {
        "categories": {"attraction": {"status": "ok", "radius_m": 2500.0, "segment_km": 10.0}},
        "set_aside": [memorial.to_dict()],
    }

    (before,) = carried_results(document, [castle], []).values()
    assert [p.osm_id for p in before[0].places] == [1]
    assert before[0].set_aside_counts == {"memorial": 1}

    (after,) = carried_results(document, [castle], [], ["memorial"]).values()
    assert [p.osm_id for p in after[0].places] == [1, 2]
    assert after[0].set_aside == []
