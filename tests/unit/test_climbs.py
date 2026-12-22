"""A route's climbs and their order (D-110), on synthetic profiles."""

from __future__ import annotations

from gpx_to_trip.climbs import find_climbs, local_maxima, ordered, prominence
from gpx_to_trip.utils.geo import Point

# One point per 100 m due north: 0.0009 degrees of latitude.
STEP = 0.000899


def _track(*elevations: float | None) -> list[Point]:
    return [Point(50.0 + i * STEP, 16.0, ele) for i, ele in enumerate(elevations)]


def _rise(start: float, metres_per_point: float, points: int) -> list[float]:
    """``points`` heights after ``start``, each ``metres_per_point`` higher."""
    return [start + metres_per_point * (i + 1) for i in range(points)]


def _spans(points, **kwargs):
    return [
        (round(c.start_km, 1), round(c.end_km, 1), round(c.gain_m))
        for c in find_climbs(points, **kwargs)
    ]


def test_a_flat_top_is_one_peak_at_its_middle_and_prominence_is_scipys():
    values = [0, 5, 5, 5, 1, 20, 3]
    assert local_maxima(values) == [2, 5]
    assert prominence(values, 2) == 4  # its higher base, 1, before the higher peak
    assert prominence(values, 5) == 17  # its higher base, 3, after it


def test_a_dip_shallower_than_the_prominence_stays_inside_the_climb():
    points = _track(100, 120, 140, 135, 160, 180, 150, 120)
    assert _spans(points) == [(0.0, 0.5, 80)]


def test_a_descent_of_the_prominence_starts_a_new_climb():
    points = _track(100, 130, 160, 140, 150, 190, 170)
    assert _spans(points, min_prominence_m=10) == [(0.0, 0.2, 60), (0.3, 0.5, 50)]


def test_a_twin_summit_is_one_climb():
    """single-day.gpx km 20.05 and 20.14: two equal tops 7.5 m over their dip.

    One climb, to the first: the second gains nothing more.
    """
    points = _track(600, 640, 677.7, 670.2, 677.7, 660)
    assert _spans(points) == [(0.0, 0.2, 78)]


def test_a_rise_under_the_prominence_is_no_climb():
    assert _spans(_track(100, 110, 118, 110, 100)) == []


def test_a_track_ending_on_a_rise_ends_on_a_climb():
    assert _spans(_track(120, 100, *_rise(100, 5, 6))) == [(0.1, 0.7, 30)]


def test_level_road_of_two_km_inside_a_climb_cuts_it_in_two():
    """50 m over 1 km, level, 50 m over 1 km: two climbs where the level spans 2 km, one where 0.5 km.

    The second starts where the next km gains 10 m, 0.9 km before its rise.
    """
    long_level = [*_rise(100, 5, 10), *[150] * 20, *_rise(150, 5, 10), 100]
    assert _spans(_track(100, *long_level)) == [(0.0, 1.0, 50), (2.1, 4.0, 50)]
    short_level = [*_rise(100, 5, 10), *[150] * 5, *_rise(150, 5, 10), 100]
    assert _spans(_track(100, *short_level)) == [(0.0, 2.5, 100)]


def test_a_climbs_start_moves_past_level_road():
    """1.5 km level before 50 m over 1 km: the start moves to where the next km gains 10 m.

    That is 0.9 km before the rise: the level road a window sees ahead.
    """
    points = _track(*[100] * 16, *_rise(100, 5, 10), 100)
    assert _spans(points) == [(0.6, 2.5, 50)]


def test_the_steepest_stretch_is_measured_and_scores_the_climb():
    """1 km at 2%, then 1 km at 10%: 120 m, 6% on average, 10% at its steepest."""
    points = _track(100, *_rise(100, 2, 10), *_rise(120, 10, 10), 100)
    (climb,) = find_climbs(points)
    assert round(climb.average_grade_pct, 1) == 6.0
    assert round(climb.steepest_grade_pct, 1) == 10.0
    assert round(climb.score) == 1200


def test_a_span_cuts_a_climb_crossing_its_ends():
    points = _track(100, *_rise(100, 5, 20), 100)  # 100 m over 2 km
    (climb,) = find_climbs(points, from_km=0.95)
    assert (round(climb.start_km, 1), round(climb.gain_m), climb.cut_at) == (1.0, 50, ("start",))
    (climb,) = find_climbs(points, to_km=0.5)
    assert (round(climb.end_km, 1), round(climb.gain_m), climb.cut_at) == (0.5, 25, ("end",))
    assert find_climbs(points, from_km=1.85) == []  # 15 m left: under the prominence
    assert find_climbs(points, from_km=2.5) == []


def test_points_without_elevation_are_skipped_and_none_is_unknown():
    assert _spans(_track(100, None, 140, 120)) == [(0.0, 0.2, 40)]
    assert find_climbs(_track(None, None, None)) is None


def test_a_listing_takes_its_order_and_its_top():
    long = _track(100, *_rise(100, 4, 30), 100)  # 120 m over 3 km at 4%
    short = _track(100, 150, 100)  # 50 m over 100 m at 50%
    climbs = find_climbs(short) + find_climbs(long)
    assert [round(c.gain_m) for c in ordered(climbs)] == [50, 120]  # 2500 against 480
    assert [round(c.gain_m) for c in ordered(climbs, "gain")] == [120, 50]
    assert [round(c.gain_m) for c in ordered(climbs, "grade")] == [50, 120]
    assert [round(c.gain_m) for c in ordered(climbs, "route")] == [50, 120]
    assert len(ordered(climbs, top=1)) == 1
