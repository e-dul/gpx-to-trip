"""Tests for the geodesic and elevation calculations."""

from __future__ import annotations

import json
import random
from math import cos, degrees, pi, radians, sin

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.utils.geo import (
    DEFAULT_CELL_M,
    EARTH_RADIUS_M,
    Point,
    TrackIndex,
    TrackPosition,
    bounding_box,
    cumulative_distances_m,
    decimate,
    decimate_indices,
    elevation_profile,
    elevation_stats,
    haversine_m,
    path_length_m,
    rounded,
    segment_lengths_m,
    unmeasured_stretches,
)

EXAMPLES = REPO_ROOT / "example"


def _climbing_points(count: int = 50, step_m: float = 1.0) -> list[Point]:
    """A steady climb of ``step_m`` per point, roughly 200 m apart."""
    return [Point(50.0 + i * 0.0018, 16.0, 100 + i * step_m) for i in range(count)]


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


def test_profile_bins_sum_to_the_route_total():
    """The profile must not disagree with the headline ascent for one track.

    This is why the profile is measured in a single pass: the threshold carries
    a moving reference, so measuring each bin on its own undercounts a climb
    that spans a bin boundary.
    """
    points = _climbing_points()
    stats = elevation_stats(points, threshold_m=3.0)
    profile = elevation_profile(points, bin_km=1.0, threshold_m=3.0)

    assert profile.ascent_m == pytest.approx(stats.ascent_m)
    assert sum(b.ascent_m for b in profile.bins) == pytest.approx(stats.ascent_m)


def test_measuring_bins_independently_would_undercount():
    """Guards the single-pass design by showing what the naive version costs."""
    points = _climbing_points()
    distances = cumulative_distances_m(points)

    groups: dict[int, list[Point]] = {}
    for point, distance in zip(points, distances, strict=True):
        groups.setdefault(int(distance // 1000), []).append(point)
    naive = sum(elevation_stats(group, threshold_m=3.0).ascent_m for group in groups.values())

    whole = elevation_stats(points, threshold_m=3.0).ascent_m
    assert naive < whole
    assert elevation_profile(points, bin_km=1.0, threshold_m=3.0).ascent_m == pytest.approx(whole)


def test_profile_cumulative_ascent_is_monotone_and_ends_at_the_total():
    profile = elevation_profile(_climbing_points(), bin_km=1.0, threshold_m=3.0)
    cumulative = [b.cumulative_ascent_m for b in profile.bins]

    assert cumulative == sorted(cumulative)
    assert cumulative[-1] == pytest.approx(profile.ascent_m)


def test_profile_span_ascent_is_the_difference_of_two_cumulative_figures():
    """What a candidate stage boundary is priced with."""
    profile = elevation_profile(_climbing_points(), bin_km=1.0, threshold_m=3.0)
    first, last = profile.bins[1], profile.bins[4]
    between = sum(b.ascent_m for b in profile.bins[2:5])

    assert last.cumulative_ascent_m - first.cumulative_ascent_m == pytest.approx(between)


def test_a_profile_without_any_elevation_is_flat():
    """D-09: the model is continuous, and the coverage says nothing was measured."""
    profile = elevation_profile([Point(50.0 + i / 100, 16.0) for i in range(20)])

    assert len(profile.bins) > 1
    assert all((b.ascent_m, b.descent_m, b.cumulative_ascent_m) == (0, 0, 0) for b in profile.bins)
    assert profile.ascent_m == 0.0
    assert profile.ascent_per_km == 0.0
    assert profile.coverage == 0.0
    assert all(b.min_elevation_m is None for b in profile.bins)


def test_a_profile_bin_without_elevation_is_flat_and_keeps_the_running_total():
    points = [Point(50.0, 16.0, 100), Point(50.0005, 16.0, 140)]
    # A second kilometre of points carrying no elevation at all.
    points += [Point(50.01 + i / 1000, 16.0) for i in range(5)]
    profile = elevation_profile(points, bin_km=1.0, threshold_m=3.0)

    unmeasured = [b for b in profile.bins if b.points_with_elevation == 0]
    assert unmeasured
    for bin_ in unmeasured:
        assert bin_.ascent_m == 0.0
        assert bin_.net_m == 0.0
        assert bin_.cumulative_ascent_m == 40.0
        assert bin_.coverage == 0.0


@pytest.mark.parametrize(
    "missing", [range(0), range(15), range(20, 35), range(40, 50), range(1, 50, 3), range(50)]
)
def test_missing_elevation_is_the_last_known_level_held_flat(missing):
    """D-09: the same bins as a track whose gaps were filled with that level."""
    levels = [100.0 + (i % 17) * 9 for i in range(50)]
    track, filled = [], []
    held = next((level for i, level in enumerate(levels) if i not in missing), 0.0)
    for i, level in enumerate(levels):
        known = i not in missing
        held = level if known else held
        track.append(Point(50.0 + i * 0.0045, 16.0, level if known else None))
        filled.append(Point(50.0 + i * 0.0045, 16.0, held))

    profile = elevation_profile(track)
    flat = elevation_profile(filled)

    assert [b.ascent_m for b in profile.bins] == [b.ascent_m for b in flat.bins]
    assert profile.ascent_m == pytest.approx(elevation_stats(track).ascent_m)


def test_a_bin_holding_no_point_is_not_missing_climbing():
    """Every point has elevation, two kilometres apart: the total is the track's."""
    points = [Point(50.0 + i * 0.018, 16.0, 100.0 + i * 30) for i in range(10)]

    profile = elevation_profile(points, bin_km=1.0)

    assert any(b.point_count == 0 for b in profile.bins)
    assert all(b.ascent_m >= 0 for b in profile.bins)
    assert profile.ascent_m == pytest.approx(270.0)


def test_profile_reports_the_steepest_bin_and_average_gradient():
    points = [Point(50.0 + i * 0.0018, 16.0, 100) for i in range(10)]
    points += [Point(50.0 + (10 + i) * 0.0018, 16.0, 100 + i * 20) for i in range(10)]
    profile = elevation_profile(points, bin_km=1.0, threshold_m=3.0)

    steepest = profile.steepest_bin
    assert steepest.from_km >= 1.0
    assert profile.ascent_per_km == pytest.approx(profile.ascent_m / profile.length_km)


def test_coarsening_preserves_the_totals():
    profile = elevation_profile(_climbing_points(count=200), bin_km=1.0, threshold_m=3.0)
    coarse = profile.coarsen(12)

    assert len(coarse.bins) <= 12
    assert coarse.ascent_m == pytest.approx(profile.ascent_m)
    assert coarse.bins[0].from_km == profile.bins[0].from_km
    assert coarse.bins[-1].to_km == profile.bins[-1].to_km
    assert coarse.bin_km > profile.bin_km


def test_coarsening_a_short_profile_changes_nothing():
    profile = elevation_profile(_climbing_points(count=20), bin_km=1.0, threshold_m=3.0)
    assert profile.coarsen(12) is profile


def test_profile_rejects_a_non_positive_bin_width():
    with pytest.raises(ValueError):
        elevation_profile(_climbing_points(), bin_km=0.0)


# --- projecting a place onto the track ---------------------------------------
#
# The scan of every point is the oracle: the grid must return its answer, the
# same point index and so the same figures, on every case (backward
# compatibility, D-07). The sweep (scripts/testing/sweep.py --case projection)
# confirms it over each input's whole range.

CELLS = (10.0, 50.0, DEFAULT_CELL_M, 1000.0, 5000.0)


def _scan(points, targets):
    """The oracle: every point measured for each target, ties to the lower index."""
    distances = cumulative_distances_m(points)
    out = []
    for target in targets:
        index = min(range(len(points)), key=lambda i: haversine_m(points[i], target))
        out.append(
            TrackPosition(
                at_km=distances[index] / 1000.0,
                offset_m=haversine_m(points[index], target),
                point_index=index,
            )
        )
    return out


def _agrees(points, targets, cells=CELLS):
    expected = _scan(points, targets)
    for cell in cells:
        index = TrackIndex(points, cell_m=cell)
        for target, position in zip(targets, expected, strict=True):
            assert index.project(target) == position, (cell, target)


def _recorded_places(route: str) -> list[Point]:
    """Every element of a route's recorded discovery answers that has a position."""
    found = []
    for path in sorted((FIXTURES / "recordings" / route).glob("overpass-*.json")):
        for attempt in json.loads(path.read_text(encoding="utf-8"))["attempts"]:
            if attempt.get("status") != 200:
                continue
            for element in json.loads(attempt["body"]).get("elements", []):
                where = element if "lat" in element else element.get("center") or {}
                if "lat" in where:
                    found.append(Point(where["lat"], where["lon"]))
    return found


@pytest.mark.parametrize(
    ("track", "route"), [("single-day.gpx", "single-day"), ("single-day-alt.gpx", "single-day-alt")]
)
def test_every_recorded_place_is_projected_as_the_scan_projects_it(track, route):
    points = load_track(EXAMPLES / track).points
    places = sorted(set(_recorded_places(route)), key=lambda p: (p.lat, p.lon))
    assert len(places) > 500
    _agrees(points, places, cells=(DEFAULT_CELL_M,))


@pytest.mark.parametrize("track", ["single-day.gpx", "single-day-alt.gpx", "multi-day.gpx"])
def test_random_points_near_and_far_and_the_ends_agree_with_the_scan(track):
    points = load_track(EXAMPLES / track).points
    rng = random.Random(track)
    targets = [points[0], points[-1]]
    for _ in range(150):
        base = rng.choice(points)
        # Within the 2.5 km a place is searched in, and up to 60 km off.
        spread = rng.choice((0.0005, 0.03, 0.5))
        targets.append(
            Point(base.lat + rng.uniform(-spread, spread), base.lon + rng.uniform(-spread, spread))
        )
    # Beyond each end, along the track's own direction.
    for a, b in ((points[1], points[0]), (points[-2], points[-1])):
        targets.append(Point(b.lat + 20 * (b.lat - a.lat), b.lon + 20 * (b.lon - a.lon)))
    _agrees(points, targets)


def test_a_tie_goes_to_the_lower_index_as_the_scan_has_it():
    west, east = Point(50.0, 20.0), Point(50.0, 20.002)
    points = [Point(49.99, 20.001), west, east, west, Point(50.01, 20.001)]
    between = Point(50.0, 20.001)
    assert haversine_m(west, between) == haversine_m(east, between)
    _agrees(points, [between, Point(50.005, 20.001), west, east])
    assert TrackIndex(points).project(between).point_index == 1


def test_points_on_cell_edges_and_corners_agree_with_the_scan():
    points = [Point(50.0 + i * 0.0004, 20.0 + (i % 7) * 0.0003) for i in range(300)]
    for cell in CELLS:
        index = TrackIndex(points, cell_m=cell)
        origin, scale = points[0], EARTH_RADIUS_M * cos(radians(max(p.lat for p in points)))
        targets = [
            Point(
                origin.lat + degrees(ky * cell / EARTH_RADIUS_M),
                origin.lon + degrees(kx * cell / scale),
            )
            for kx in range(-3, 12)
            for ky in range(-3, 12)
        ]
        for target, position in zip(targets, _scan(points, targets), strict=True):
            assert index.project(target) == position, (cell, target)


def test_a_track_doubling_back_and_a_loop_agree_with_the_scan():
    out = [Point(50.0 + i * 0.0003, 20.0 + i * 0.0001) for i in range(200)]
    # Back along the same road, a few metres to one side: every place has two
    # near points, the outward one first.
    back = [Point(p.lat + 0.00002, p.lon) for p in reversed(out)]
    loop = [
        Point(50.0 + 0.02 * sin(2 * pi * i / 300), 20.0 + 0.03 * cos(2 * pi * i / 300))
        for i in range(301)
    ]
    rng = random.Random(7)
    for points in (out + back, out + out[::-1], loop):
        targets = [
            Point(p.lat + rng.uniform(-0.01, 0.01), p.lon + rng.uniform(-0.01, 0.01))
            for p in rng.sample(points, 60)
        ] + [Point(50.0, 20.0)]
        _agrees(points, targets)


def test_far_north_south_and_across_the_equator_agree_with_the_scan():
    rng = random.Random(3)
    for lat in (-45.0, -0.01, 79.0, 85.0):
        points = [Point(lat + i * 0.001, 20.0 + i * 0.002) for i in range(200)]
        targets = [
            Point(lat + rng.uniform(-0.3, 0.5), 20.0 + rng.uniform(-0.5, 0.9)) for _ in range(80)
        ]
        _agrees(points, targets)


def test_projection_reports_where_along_and_how_far_off():
    """``offset_m`` is a straight line from the nearest point, not the cost of riding there."""
    points = [Point(49.0 + i * 0.01, 20.0) for i in range(10)]
    on = TrackIndex(points).project(Point(49.03, 20.0))
    off = TrackIndex(points).project(Point(49.05, 20.02))

    assert on.point_index == 3
    assert on.offset_m == pytest.approx(0.0, abs=1.0)
    assert on.at_km == pytest.approx(cumulative_distances_m(points)[3] / 1000.0)
    assert off.offset_m == pytest.approx(haversine_m(points[5], Point(49.05, 20.02)))
    assert off.offset_m > 1000.0


def test_projection_needs_a_track_and_a_cell():
    with pytest.raises(ValueError):
        TrackIndex([])
    with pytest.raises(ValueError):
        TrackIndex([Point(49.0, 20.0)], cell_m=0.0)


# --- thinning the track for a query ------------------------------------------


def test_decimation_respects_the_minimum_spacing():
    points = [Point(49.0 + i * 0.0002, 20.0) for i in range(200)]  # about 22 m apart
    thinned = decimate(points, min_spacing_m=250.0)

    assert len(thinned) < len(points)
    gaps = segment_lengths_m(thinned)
    # The final hop may be shorter: the last point is always kept.
    assert all(gap >= 250.0 for gap in gaps[:-1])


def test_decimation_keeps_the_route_ends():
    points = [Point(49.0 + i * 0.0002, 20.0) for i in range(200)]
    thinned = decimate(points, min_spacing_m=250.0)

    assert thinned[0] == points[0]
    assert thinned[-1] == points[-1]


def test_decimation_leaves_a_sparse_track_alone():
    points = [Point(49.0 + i * 0.01, 20.0) for i in range(5)]
    assert decimate(points, min_spacing_m=250.0) == points


def test_decimation_rejects_a_non_positive_spacing():
    with pytest.raises(ValueError):
        decimate([Point(49.0, 20.0)] * 5, min_spacing_m=0.0)


def test_decimate_indices_point_back_at_the_original_track():
    """The indices are what let a thinned vertex be placed on the route again.

    A thinned line is shorter than the route it follows, so its own distances
    cannot say where one of its vertices is.
    """
    points = [Point(49.0 + i * 0.001, 20.0) for i in range(40)]
    indices = decimate_indices(points, min_spacing_m=250.0)

    assert [points[i] for i in indices] == decimate(points, min_spacing_m=250.0)
    assert indices[0] == 0
    assert indices[-1] == len(points) - 1
    assert indices == sorted(set(indices))


def test_decimate_indices_of_a_short_track_keep_every_point():
    points = [Point(49.0, 20.0), Point(49.001, 20.0)]
    assert decimate_indices(points, min_spacing_m=250.0) == [0, 1]


def test_decimate_indices_reject_a_non_positive_spacing():
    with pytest.raises(ValueError, match="must be positive"):
        decimate_indices([Point(49.0, 20.0)] * 5, min_spacing_m=0.0)


def test_rounding_keeps_an_unknown_value_unknown():
    assert rounded(None) is None
    assert rounded(2.449) == 2.4
    assert rounded(2.449, 2) == 2.45


def test_a_stretch_with_no_height_runs_between_the_heights_around_it_or_to_the_tracks_end():
    """D-09: the level is held from the last height before it to the first after it."""
    heights = [None, None, 100.0, 101.0, None, None, 103.0, None]
    points = [Point(50.0, 16.0 + i * 0.001, ele) for i, ele in enumerate(heights)]
    km = [d / 1000.0 for d in cumulative_distances_m(points)]

    stretches = unmeasured_stretches(points, cumulative_distances_m(points))

    assert stretches == [(km[0], km[2]), (km[3], km[6]), (km[6], km[7])]
    assert unmeasured_stretches(points[2:4], cumulative_distances_m(points[2:4])) == []


def test_a_track_with_no_height_is_one_stretch_and_the_scenarios_gap_is_found():
    track = load_track(
        FIXTURES / "scenarios" / "route-1-elevation-missing" / "inputs" / "elevation-part.gpx"
    )
    cumulative = cumulative_distances_m(track.points)
    bare = [Point(p.lat, p.lon) for p in track.points]

    ((from_km, to_km),) = unmeasured_stretches(track.points, cumulative)

    assert round(from_km) == 20 and round(to_km) == 40
    assert unmeasured_stretches(bare, cumulative) == [(0.0, cumulative[-1] / 1000.0)]
