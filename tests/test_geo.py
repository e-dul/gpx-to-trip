"""Tests for the geodesic and elevation calculations."""

from __future__ import annotations

import pytest

from gpx_to_trip.geo import (
    Point,
    bounding_box,
    cumulative_distances_m,
    elevation_stats,
    haversine_m,
    path_length_m,
    segment_lengths_m,
)


def test_haversine_zero_for_identical_points():
    point = Point(50.0, 16.0)
    assert haversine_m(point, point) == 0.0


def test_haversine_one_degree_of_latitude():
    """One degree of latitude is close to 111.2 km anywhere on the globe."""
    distance = haversine_m(Point(50.0, 16.0), Point(51.0, 16.0))
    assert distance == pytest.approx(111_195, rel=0.001)


def test_haversine_known_city_distance():
    """Krakow to Warsaw is about 252 km as the crow flies."""
    krakow = Point(50.0647, 19.9450)
    warsaw = Point(52.2297, 21.0122)
    assert haversine_m(krakow, warsaw) / 1000 == pytest.approx(252, rel=0.02)


def test_haversine_is_symmetric():
    a, b = Point(50.0, 16.0), Point(50.5, 16.5)
    assert haversine_m(a, b) == pytest.approx(haversine_m(b, a))


def test_path_length_sums_segments():
    points = [Point(50.0, 16.0), Point(50.1, 16.0), Point(50.2, 16.0)]
    expected = haversine_m(points[0], points[1]) + haversine_m(points[1], points[2])
    assert path_length_m(points) == pytest.approx(expected)


def test_path_length_of_short_input_is_zero():
    assert path_length_m([]) == 0.0
    assert path_length_m([Point(50.0, 16.0)]) == 0.0


def test_cumulative_distances_start_at_zero_and_increase():
    points = [Point(50.0, 16.0), Point(50.1, 16.0), Point(50.2, 16.0)]
    distances = cumulative_distances_m(points)
    assert len(distances) == len(points)
    assert distances[0] == 0.0
    assert distances == sorted(distances)
    assert distances[-1] == pytest.approx(path_length_m(points))


def test_cumulative_distances_empty():
    assert cumulative_distances_m([]) == []


def test_segment_lengths_has_one_fewer_entry_than_points():
    points = [Point(50.0, 16.0), Point(50.1, 16.0), Point(50.2, 16.0)]
    assert len(segment_lengths_m(points)) == len(points) - 1


def test_bounding_box_covers_all_points():
    points = [Point(50.0, 16.0), Point(51.0, 17.0), Point(50.5, 15.5)]
    box = bounding_box(points)
    assert (box.min_lat, box.max_lat) == (50.0, 51.0)
    assert (box.min_lon, box.max_lon) == (15.5, 17.0)


def test_bounding_box_of_empty_input_is_none():
    assert bounding_box([]) is None


def test_elevation_stats_without_elevation_reports_unknown_not_zero():
    """Absent elevation must be distinguishable from flat terrain."""
    stats = elevation_stats([Point(50.0, 16.0), Point(50.1, 16.0)])
    assert stats.min_ele_m is None
    assert stats.max_ele_m is None
    assert stats.points_with_elevation == 0
    assert stats.coverage == 0.0


def test_elevation_stats_counts_sustained_climb_in_full():
    points = [Point(50.0, 16.0, ele) for ele in (100, 120, 140, 160)]
    stats = elevation_stats(points, threshold_m=3.0)
    assert stats.ascent_m == pytest.approx(60.0)
    assert stats.descent_m == pytest.approx(0.0)


def test_elevation_stats_ignores_jitter_below_threshold():
    """Alternating one-metre noise must not accumulate into ascent."""
    points = [Point(50.0, 16.0, 100 + (i % 2)) for i in range(200)]
    stats = elevation_stats(points, threshold_m=3.0)
    assert stats.ascent_m == 0.0
    assert stats.descent_m == 0.0


def test_elevation_stats_threshold_of_zero_counts_every_delta():
    points = [Point(50.0, 16.0, 100 + (i % 2)) for i in range(11)]
    stats = elevation_stats(points, threshold_m=0.0)
    assert stats.ascent_m > 0.0


def test_elevation_stats_tracks_descent_and_extremes():
    points = [Point(50.0, 16.0, ele) for ele in (100, 200, 50)]
    stats = elevation_stats(points, threshold_m=3.0)
    assert stats.ascent_m == pytest.approx(100.0)
    assert stats.descent_m == pytest.approx(150.0)
    assert stats.min_ele_m == 50
    assert stats.max_ele_m == 200


def test_elevation_coverage_reports_partial_data():
    points = [Point(50.0, 16.0, 100), Point(50.1, 16.0), Point(50.2, 16.0, 120)]
    stats = elevation_stats(points)
    assert stats.points_total == 3
    assert stats.points_with_elevation == 2
    assert stats.coverage == pytest.approx(2 / 3)
