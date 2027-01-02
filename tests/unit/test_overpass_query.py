"""The query text sent to Overpass, and each category's share of a broad answer (gpx_to_trip.overpass_query)."""

from __future__ import annotations

import itertools
import subprocess
import sys
from datetime import UTC, datetime
from math import asin, atan2, cos, degrees, radians, sin
from pathlib import Path

import pytest
from helpers.paths import FIXTURES as TEST_FIXTURES
from helpers.paths import REPO_ROOT

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass_query import (
    broad_queries,
    build_query,
    category_share,
    chunk_segments,
    filter_count,
    group_queries,
    max_boxes_for,
)
from gpx_to_trip.types.network import FetchResult
from gpx_to_trip.utils.geo import (
    BoundingBox,
    Point,
    Segment,
    cumulative_distances_m,
    haversine_m,
    padded_box,
    track_segments,
)

FIXTURES = TEST_FIXTURES / "overpass"


def _line(count: int = 10) -> list[Point]:
    return [Point(49.4717 + i * 0.0018, 20.0192) for i in range(count)]


def _boxes(count: int = 2) -> list[BoundingBox]:
    """``count`` rectangles over consecutive pairs of ``_line`` points, at 400 m."""
    line = _line(count + 1)
    return [padded_box(line[i : i + 2], 400.0) for i in range(count)]


def test_query_searches_one_rectangle_per_stretch_per_filter():
    """One statement per exact filter per rectangle, in ``(south,west,north,east)`` (D-11)."""
    boxes = _boxes(4)
    query = build_query(CATEGORIES["toilets"], boxes)

    assert "[out:json][timeout:120];" in query
    assert "around:" not in query
    assert query.count("nwr[") == 4 * filter_count(CATEGORIES["toilets"])
    assert 'nwr["amenity"="toilets"](49.468102,20.013663,49.477098,20.024737);' in query


def test_a_rectangles_edges_are_rounded_outward():
    """Rounding to six decimals never takes a point out of a rectangle."""
    box = BoundingBox(
        min_lat=50.1234567, min_lon=16.1234561, max_lat=50.2234561, max_lon=16.2234567
    )
    query = build_query(CATEGORIES["toilets"], [box])
    assert "(50.123456,16.123456,50.223457,16.223457);" in query


def test_every_value_is_matched_exactly_never_by_regex():
    """A regex selected the same objects at up to 17 times the cost (D-51)."""
    for name, category in CATEGORIES.items():
        query = build_query(category, _boxes(2))
        assert "~" not in query, name
        assert query.count("nwr[") == 2 * filter_count(category), name

    water = build_query(CATEGORIES["water"], _boxes(1))
    assert '["amenity"="drinking_water"]' in water
    assert '["amenity"="water_point"]' in water
    assert '["man_made"="water_tap"]' in water


def test_query_asks_for_ways_and_relations_by_their_centre():
    """A node-only query would miss most campsites and many guest houses."""
    query = build_query(CATEGORIES["overnight"], _boxes(3))

    assert query.startswith("[out:json]")
    assert "nwr[" in query
    assert "node[" not in query
    assert query.rstrip().endswith("out center tags;")


def test_a_value_free_filter_matches_any_value():
    query = build_query(CATEGORIES["attraction"], _boxes(2))
    assert 'nwr["historic"]["historic"!="building"](' in query
    assert '["tourism"="viewpoint"]' in query


def test_what_is_never_researched_is_left_out_by_the_query():
    """Unnamed water and unnamed historic buildings are not fetched (D-84).

    A narrowing is part of its filter's statement and adds none (D-51).
    """
    natural = build_query(CATEGORIES["natural"], _boxes(1))
    assert (
        'nwr["natural"="water"]["name"]["water"!="wastewater"]["water"!="basin"]'
        '["water"!="river"]["water"!="stream"]["water"!="canal"]('
    ) in natural
    assert 'nwr["natural"="peak"](' in natural
    attraction = build_query(CATEGORIES["attraction"], _boxes(1))
    assert 'nwr["historic"="building"]["name"](' in attraction
    assert filter_count(CATEGORIES["attraction"]) == 6
    assert attraction.count("nwr[") == 6


def test_query_needs_a_rectangle():
    with pytest.raises(ValueError):
        build_query(CATEGORIES["water"], [])


def _wiggly_track(count: int = 400) -> list[Point]:
    """A track that bends, so a rectangle has corners the track does not reach."""
    return [
        Point(49.4717 + i * 0.00018, 20.0192 + (0.0012 if i % 2 else -0.0012)) for i in range(count)
    ]


def test_a_padded_box_holds_every_point_within_the_radius_of_the_track():
    """Every point at the radius from a track point, in every direction, is inside."""
    track = [Point(50.5, 16.6), Point(50.55, 16.7), Point(50.62, 16.65)]
    radius_m = 2500.0
    box = padded_box(track, radius_m)
    for point in track:
        for bearing in range(0, 360, 15):
            # A point radius_m away from ``point`` on ``bearing``, on the sphere.
            d = radius_m * (1 - 1e-9) / 6371008.8
            lat1, lon1, b = radians(point.lat), radians(point.lon), radians(bearing)
            lat2 = asin(sin(lat1) * cos(d) + cos(lat1) * sin(d) * cos(b))
            lon2 = lon1 + atan2(sin(b) * sin(d) * cos(lat1), cos(d) - sin(lat1) * sin(lat2))
            edge = Point(degrees(lat2), degrees(lon2))
            assert haversine_m(point, edge) <= radius_m
            assert box.min_lat <= edge.lat <= box.max_lat, bearing
            assert box.min_lon <= edge.lon <= box.max_lon, bearing


def test_segments_cover_the_route_without_a_seam():
    """Consecutive stretches share their boundary point, so no place falls between them."""
    track = _wiggly_track(2000)
    distances = cumulative_distances_m(track)
    segments = track_segments(track, distances, 600.0, segment_km=5.0)

    assert len(segments) > 1
    assert segments[0].from_km == 0.0
    for earlier, later in itertools.pairwise(segments):
        assert earlier.to_km == pytest.approx(later.from_km)
        assert earlier.to_km - earlier.from_km <= 5.0 + 1e-9
    assert segments[-1].to_km == pytest.approx(distances[-1] / 1000.0)


def test_every_track_point_lies_a_radius_inside_its_rectangle():
    track = _wiggly_track(2000)
    distances = cumulative_distances_m(track)
    radius_m = 600.0
    for segment in track_segments(track, distances, radius_m, segment_km=5.0):
        inside = [
            p
            for p, at_m in zip(track, distances, strict=True)
            if segment.from_km * 1000.0 <= at_m <= segment.to_km * 1000.0
        ]
        assert inside
        for point in inside:
            assert segment.box.min_lat < point.lat < segment.box.max_lat
            assert segment.box.min_lon < point.lon < segment.box.max_lon


def test_a_gap_longer_than_a_stretch_still_joins_its_two_points():
    track = [Point(50.0, 16.0), Point(50.2, 16.0), Point(50.21, 16.0)]  # 22 km, then 1 km
    segments = track_segments(track, cumulative_distances_m(track), 400.0, segment_km=10.0)
    assert [(round(s.from_km), round(s.to_km)) for s in segments] == [(0, 22), (22, 23)]


def test_a_single_point_is_one_rectangle():
    segments = track_segments([Point(50.0, 16.0)], [0.0], 400.0, segment_km=10.0)
    assert len(segments) == 1 and segments[0].from_km == segments[0].to_km == 0.0


def test_segments_refuse_what_is_not_a_track():
    with pytest.raises(ValueError, match="positive"):
        track_segments(_line(3), [0.0, 1.0, 2.0], 400.0, segment_km=0.0)
    with pytest.raises(ValueError, match="one distance per point"):
        track_segments(_line(3), [0.0], 400.0, segment_km=10.0)
    with pytest.raises(ValueError, match="at least one"):
        track_segments([], [], 400.0, segment_km=10.0)


def test_chunks_take_the_segments_in_order_and_report_their_span():
    track = _wiggly_track(2000)
    segments = track_segments(track, cumulative_distances_m(track), 600.0, segment_km=2.0)
    chunks = chunk_segments(segments, max_boxes=5)

    assert len(chunks) > 1
    assert [box for chunk in chunks for box in chunk.boxes] == [s.box for s in segments]
    assert all(len(chunk.boxes) <= 5 for chunk in chunks)
    for earlier, later in itertools.pairwise(chunks):
        assert earlier.to_km == pytest.approx(later.from_km)
    assert chunks[-1].to_km == segments[-1].to_km
    assert [chunk.index for chunk in chunks] == list(range(1, len(chunks) + 1))


def test_a_chunk_holds_no_more_statements_than_the_budget_allows():
    """The budget is per request, so every chunk of every category obeys it.

    Counted off the query itself rather than recomputed from the same
    arithmetic the split used.
    """
    track = _wiggly_track(4000)
    distances = cumulative_distances_m(track)
    for name, category in CATEGORIES.items():
        segments = track_segments(track, distances, category.radius_m, segment_km=1.0)
        for request in group_queries(category, segments, query_budget=60):
            assert request.query.count("nwr[") <= 60, f"{name} chunk {request.chunk.index}"


def test_a_budget_too_small_for_one_rectangle_is_refused():
    """``rest`` carries the most tag filters, so a low budget starves it first."""
    filters = filter_count(CATEGORIES["rest"])
    assert max_boxes_for(CATEGORIES["rest"], query_budget=filters) == 1
    with pytest.raises(ValueError, match="cannot hold one rectangle"):
        max_boxes_for(CATEGORIES["rest"], query_budget=filters - 1)


def test_the_split_of_the_example_track_is_the_one_the_cache_was_built_for():
    """The cache is keyed on the query text, so a split change strands entries.

    D-11's rectangles stranded every entry once, deliberately. These are the
    rectangle counts of ``example/single-day.gpx``, so a later change that
    moves one -- and silently re-queries a free public service -- fails here
    first and says which category moved.
    """
    track = load_track("example/single-day.gpx").points
    distances = cumulative_distances_m(track)
    for name, category in CATEGORIES.items():
        segments = track_segments(track, distances, category.radius_m, segment_km=10.0)
        requests = group_queries(category, segments)
        assert [len(r.chunk.boxes) for r in requests] == [7], name


def test_a_tag_group_is_named_after_its_category():
    """A source id is ``osm-<group>-<chunk>`` and is read back to its category by
    the prefix ``osm-<category>-`` (``stops.discovered_places``)."""
    names = [group.name for category in CATEGORIES.values() for group in category.groups]
    assert len(names) == len(set(names))
    for name, category in CATEGORIES.items():
        assert category.groups[0].name == name
        for group in category.groups[1:]:
            assert group.name.startswith(f"{name}-"), group.name


def _query_digest_script(gpx: Path) -> str:
    return (
        "from gpx_to_trip.utils.geo import cumulative_distances_m, track_segments\n"
        "from gpx_to_trip.gpx_io import load_track\n"
        "from gpx_to_trip.overpass_query import group_queries\n"
        "from gpx_to_trip.constants.places import CATEGORIES\n"
        "import hashlib\n"
        f"points = load_track({str(gpx)!r}).points\n"
        "category = CATEGORIES['water']\n"
        "segments = track_segments(points, cumulative_distances_m(points), category.radius_m, 10.0)\n"
        "bodies = [r.query for r in group_queries(category, segments)]\n"
        "print(hashlib.sha256('\\n'.join(bodies).encode()).hexdigest())\n"
    )


def test_the_same_track_builds_the_same_query_text(single_day_gpx):
    """Segmenting, chunking, and formatting are all deterministic."""
    category = CATEGORIES["water"]

    def build() -> list[str]:
        points = load_track(single_day_gpx).points
        segments = track_segments(
            points, cumulative_distances_m(points), category.radius_m, segment_km=10.0
        )
        return [request.query for request in group_queries(category, segments)]

    assert build() == build()


def test_query_text_is_stable_across_processes(single_day_gpx):
    """A cache shared between runs is worthless if the digest moves per process.

    Run in a subprocess rather than compared in-process: this is the check that
    nothing env-dependent -- hash ordering, locale-sensitive float formatting --
    reaches the text the key is taken from.
    """
    digests = {
        subprocess.run(
            [sys.executable, "-I", "-c", _query_digest_script(single_day_gpx)],
            capture_output=True,
            text=True,
            check=True,
            cwd=REPO_ROOT,
        ).stdout.strip()
        for _ in range(2)
    }

    assert len(digests) == 1


def _share(tags: dict, category: str, kind: str = "node", lat: float = 50.0) -> bool:
    """Whether a category's share of a broad answer holds an object with ``tags``."""
    where = {"lat": lat, "lon": 20.0} if kind == "node" else {"center": {"lat": lat, "lon": 20.0}}
    parsed = {"elements": [{"type": kind, "id": 1, **where, "tags": tags}]}
    answer = FetchResult(parsed, "", datetime.now(UTC), False)
    box = BoundingBox(49.9, 19.9, 50.1, 20.1)
    return category_share(answer, CATEGORIES[category], [box]).elements == 1


@pytest.mark.parametrize(
    ("tags", "category", "held"),
    [
        ({"amenity": "cafe"}, "food", True),
        ({"amenity": "bench"}, "food", False),
        ({"amenity": "cafe"}, "supplies", False),
        ({"historic": "castle"}, "attraction", True),
        # The exact query asks these narrowed, so the share is narrowed too.
        ({"historic": "building"}, "attraction", False),
        ({"historic": "building", "name": "Ratusz"}, "attraction", True),
        ({"natural": "water", "name": "Staw", "water": "basin"}, "natural", False),
        ({"natural": "water", "name": "Staw"}, "natural", True),
    ],
)
def test_a_category_takes_from_a_broad_answer_what_its_exact_query_selects(tags, category, held):
    assert _share(tags, category) is held


def test_a_node_outside_the_categorys_rectangles_is_dropped_and_an_outline_kept():
    assert not _share({"amenity": "cafe"}, "food", lat=50.2)
    assert _share({"amenity": "cafe"}, "food", kind="way", lat=50.2)


def test_a_broad_query_never_asks_any_natural_or_any_highway():
    names = ("natural", "rest")
    box = Segment(0.0, 10.0, BoundingBox(49.9, 19.9, 50.1, 20.1))
    queries = broad_queries({n: CATEGORIES[n] for n in names}, {n: [box] for n in names})

    (query,) = {request.query for requests in queries.values() for request in requests}
    assert 'nwr["leisure"](' in query
    assert 'nwr["natural"](' not in query and 'nwr["highway"](' not in query
