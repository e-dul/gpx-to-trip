"""The endpoint bench's query construction, offline: nothing here sends a request."""

from __future__ import annotations

import importlib.util
import itertools
import sys

import pytest
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.overpass_query import filter_count

_SCRIPT = REPO_ROOT / "scripts" / "measure" / "bench_endpoints.py"
_spec = importlib.util.spec_from_file_location("bench_endpoints", _SCRIPT)
bench = importlib.util.module_from_spec(_spec)
sys.modules["bench_endpoints"] = bench
_spec.loader.exec_module(bench)

GPX = str(REPO_ROOT / "example" / "single-day.gpx")


def test_radius_overrides_group_by_category_in_order():
    radii = bench.parse_radius_overrides(
        ["water=400", "rest=1000", "water=1000"], ["water", "rest"]
    )
    assert radii == {"water": [400.0, 1000.0], "rest": [1000.0]}


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ("food=1000", "not being queried"),
        ("water=wide", "not a number"),
        ("water=0", "must be positive"),
    ],
)
def test_radius_override_refuses_what_the_cli_refuses(override, message):
    with pytest.raises(ValueError, match=message):
        bench.parse_radius_overrides([override], ["water"])


def test_repeated_radius_is_refused():
    with pytest.raises(ValueError, match="given twice"):
        bench.parse_radius_overrides(["water=400", "water=400"], ["water"])


def test_each_radius_is_its_own_query_with_spacing_derived_from_it():
    queries = bench.build_queries(GPX, ["water"], 304, {"water": [400.0, 1000.0]})
    (narrow_label, narrow), (wide_label, wide) = [(q.label, q.query) for q in queries]
    assert narrow_label.startswith("water @ 400 m")
    assert wide_label.startswith("water @ 1000 m")
    assert "around:400," in narrow and "around:1000," in wide
    # Spacing follows the radius, so the wider query carries fewer vertices.
    assert wide.count("around:") < narrow.count("around:")


def test_category_without_override_keeps_its_own_radius():
    ((label, query),) = [(q.label, q.query) for q in bench.build_queries(GPX, ["food"], 304, {})]
    radius = CATEGORIES["food"].radius_m
    assert label.startswith(f"food @ {radius:.0f} m")
    assert f"around:{radius:.0f}," in query


def test_exact_form_keeps_the_geometry_and_splits_each_value_list():
    regex_query, exact_query = bench.build_queries(GPX, ["supplies"], 304, {}, ["regex", "exact"])
    regex, exact_label, exact = regex_query.query, exact_query.label, exact_query.query
    vertices = regex.count('nwr["shop"~')
    # shop has four values and amenity one, so five exact filters per vertex.
    assert exact.count("(around:") == 5 * vertices
    assert '["shop"="bakery"]' in exact and "~" not in exact
    assert f"{5 * vertices} statements" in exact_label
    # Only the filter differs: the same vertices, in the same order.
    coords = lambda q: [line.split(",", 1)[1] for line in q.splitlines() if "around:" in line]
    assert sorted(set(coords(exact))) == sorted(set(coords(regex)))


def test_exact_form_leaves_a_key_only_filter_as_it_is():
    ((exact),) = [q.query for q in bench.build_queries(GPX, ["attraction"], 304, {}, ["exact"])]
    assert 'nwr["historic"](around:' in exact


# --- the bbox geometry form ------------------------------------------------------


def _boxes_and_circles(km: float = 5.0):
    circles, boxes = bench.build_queries(
        GPX, ["food"], 304, {}, ["exact"], ["around", "bbox"], [km]
    )
    return circles, boxes


def test_a_box_query_covers_the_circles_route_span_in_exact_statements():
    circles, boxes = _boxes_and_circles()
    assert boxes.corridor == circles.corridor and boxes.pair == circles.pair
    assert boxes.geometry == "bbox" and "(around:" not in boxes.query
    assert "~" not in boxes.query and boxes.query.endswith("out center tags;")
    filters = filter_count(CATEGORIES["food"])
    statements = bench.statement_count(boxes.query)
    assert statements % filters == 0
    assert f"{statements // filters} boxes, {statements} statements" in boxes.label


def test_named_filters_add_one_box_query_of_task_2s_filters_beside_each():
    queries = bench.build_queries(
        GPX, ["natural", "food"], 420, geometries=["bbox"], bbox_km=[5.0], named=True
    )
    named = [q for q in queries if q.form == "named"]
    assert [q.category for q in named] == ["natural"]
    plain = next(q for q in queries if q.category == "natural" and q.form == "exact")
    assert named[0].pair == plain.pair and named[0].corridor == plain.corridor
    assert '["natural"="water"]["name"]["water"!="wastewater"]' in named[0].query
    assert "~" not in named[0].query


def test_without_named_filters_no_named_query():
    queries = bench.build_queries(GPX, ["natural"], 420, geometries=["bbox"], bbox_km=[5.0])
    assert all(q.form == "exact" for q in queries)


def test_every_track_point_lies_a_radius_inside_some_box():
    """The superset the comparison rests on: no circle reaches past the boxes."""
    _, boxes = _boxes_and_circles(2.0)
    corridor = list(boxes.corridor)
    distances = bench.cumulative_distances_m(corridor)
    built = bench.segment_boxes(corridor, distances, 2.0, boxes.radius_m)
    pad = boxes.radius_m / bench._M_PER_DEG_LAT
    for point in corridor:
        assert any(
            s + pad <= point.lat + 1e-9 and point.lat - 1e-9 <= n - pad and w < point.lon < e
            for s, w, n, e in built
        )


def test_boxes_share_their_boundary_and_a_long_gap_still_joins():
    points = [bench.Point(50.0, 16.0 + 0.1 * i) for i in range(4)]  # ~7 km apart
    distances = bench.cumulative_distances_m(points)
    boxes = bench.segment_boxes(points, distances, 2.0, 100.0)
    assert len(boxes) == 3
    for (_, _, _, east), (_, west, _, _) in itertools.pairwise(boxes):
        assert west < east  # overlapping: the shared point is in both


def test_a_non_positive_segment_is_refused():
    with pytest.raises(ValueError, match="must be positive"):
        bench.segment_boxes([bench.Point(50.0, 16.0)], [0.0], 0.0, 100.0)


def test_the_coverage_table_counts_missed_gained_and_discarded():
    circles, boxes = _boxes_and_circles()
    on_track = boxes.corridor[len(boxes.corridor) // 2]
    far = bench.Point(on_track.lat + 0.5, on_track.lon)  # ~55 km off
    endpoint = "https://example.invalid/api/interpreter"
    circle_answer = bench.Attempt(
        endpoint,
        circles.label,
        elapsed_s=10.0,
        references={("node", 1), ("way", 2)},
        centers={("node", 1): on_track, ("way", 2): far},
    )
    box_answer = bench.Attempt(
        endpoint,
        boxes.label,
        elapsed_s=5.0,
        references={("node", 1), ("node", 3), ("node", 4)},
        centers={("node", 1): on_track, ("node", 3): on_track, ("node", 4): far},
    )
    (row,) = [
        line
        for line in bench.coverage_table([circle_answer, box_answer], [circles, boxes])
        if line.startswith(f"| {boxes.label}")
    ]
    cells = [cell.strip() for cell in row.strip("|").split("|")]
    # returned, within radius, missed (way 2), gained (node 3), discarded (node 4),
    # centre outside (way 2, matched by a part), s/km
    assert cells[2:8] == ["3", "2", "1", "1", "1", "1"]
    assert float(cells[8]) > 0


def test_no_box_query_no_coverage_table():
    queries = bench.build_queries(GPX, ["food"], 304, {})
    assert bench.coverage_table([], queries) == []


def test_the_default_endpoints_are_distinct_and_lead_with_the_clis():
    """The list once named the default instance twice and compared it with itself."""
    assert bench.ENDPOINTS[0] == bench.DEFAULT_ENDPOINT
    assert len(bench.ENDPOINTS) == len(set(bench.ENDPOINTS)) >= 2
