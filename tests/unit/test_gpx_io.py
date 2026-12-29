"""Tests for reading GPX tracks and writing route slices."""

from __future__ import annotations

import pytest

from gpx_to_trip.gpx_io import GpxError, load_track, slice_points, write_gpx
from gpx_to_trip.utils.geo import Point, cumulative_distances_m, path_length_m


def test_load_single_day_track(single_day_gpx):
    track = load_track(single_day_gpx)
    assert track.name == "Bardo-Swidnica"
    assert len(track.points) == 2189
    assert len(track.segment_point_counts) == 1
    assert track.track_count == 1
    assert track.waypoint_count == 0


def test_load_multi_day_track(multi_day_gpx):
    track = load_track(multi_day_gpx)
    assert track.name == "Velo Dunajec"
    assert len(track.points) == 4400


def test_example_tracks_have_no_point_timestamps(single_day_gpx, multi_day_gpx):
    """Riding time cannot be derived from these tracks; it must be modelled.

    The files carry a single metadata timestamp but no per-point times. If this
    ever changes, the speed model is no longer the only option.
    """
    assert load_track(single_day_gpx).has_point_times is False
    assert load_track(multi_day_gpx).has_point_times is False


def test_example_tracks_have_full_elevation_coverage(single_day_gpx, multi_day_gpx):
    for path in (single_day_gpx, multi_day_gpx):
        track = load_track(path)
        assert all(point.ele is not None for point in track.points)


def test_load_missing_file_raises_gpx_error(tmp_path):
    with pytest.raises(GpxError, match="not found"):
        load_track(tmp_path / "absent.gpx")


def test_load_malformed_file_raises_gpx_error(tmp_path):
    bad = tmp_path / "bad.gpx"
    bad.write_text("this is not xml", encoding="utf-8")
    with pytest.raises(GpxError, match="Could not parse"):
        load_track(bad)


def test_load_track_without_points_raises_gpx_error(tmp_path):
    empty = tmp_path / "empty.gpx"
    empty.write_text(
        '<?xml version="1.0"?>'
        '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
        "<trk><name>Empty</name><trkseg></trkseg></trk></gpx>",
        encoding="utf-8",
    )
    with pytest.raises(GpxError, match="no track points"):
        load_track(empty)


def test_slice_points_returns_requested_span(multi_day_gpx):
    track = load_track(multi_day_gpx)
    sliced = slice_points(track.points, 10_000, 30_000)
    assert path_length_m(sliced) / 1000 == pytest.approx(20, abs=0.5)


def test_slice_points_boundaries_snap_to_existing_points(multi_day_gpx):
    track = load_track(multi_day_gpx)
    sliced = slice_points(track.points, 10_000, 30_000)
    assert sliced[0] in track.points
    assert sliced[-1] in track.points


def test_slice_points_covers_whole_track_when_span_is_full(multi_day_gpx):
    track = load_track(multi_day_gpx)
    total_m = path_length_m(track.points)
    sliced = slice_points(track.points, 0, total_m)
    assert len(sliced) == len(track.points)


def test_consecutive_slices_join_without_gap(multi_day_gpx):
    """Day N must end where day N+1 begins, or the exports lose route."""
    track = load_track(multi_day_gpx)
    first = slice_points(track.points, 0, 60_000)
    second = slice_points(track.points, 60_000, 120_000)
    assert first[-1] == second[0]


def test_slice_points_rejects_reversed_span():
    points = [Point(50.0, 16.0), Point(50.1, 16.0)]
    with pytest.raises(ValueError, match="start_m must not be greater"):
        slice_points(points, 1000, 0)


def test_slice_points_returns_at_least_two_points():
    points = [Point(50.0, 16.0), Point(50.1, 16.0), Point(50.2, 16.0)]
    sliced = slice_points(points, 0, 0)
    assert len(sliced) == 2


def test_write_gpx_roundtrip_preserves_positions(tmp_path, single_day_gpx):
    original = load_track(single_day_gpx)
    sliced = slice_points(original.points, 0, 5_000)

    out = write_gpx(sliced, tmp_path / "slice.gpx", name="Test slice")
    reread = load_track(out)

    assert len(reread.points) == len(sliced)
    assert reread.name == "Test slice"
    for written, read_back in zip(sliced, reread.points):
        assert read_back.lat == pytest.approx(written.lat)
        assert read_back.lon == pytest.approx(written.lon)
        assert read_back.ele == pytest.approx(written.ele)


def test_write_gpx_roundtrip_preserves_length(tmp_path, single_day_gpx):
    original = load_track(single_day_gpx)
    out = write_gpx(original.points, tmp_path / "all.gpx", name="All")
    assert path_length_m(load_track(out).points) == pytest.approx(path_length_m(original.points))


def test_write_gpx_creates_parent_directories(tmp_path):
    points = [Point(50.0, 16.0, 100), Point(50.01, 16.0, 110)]
    out = write_gpx(points, tmp_path / "nested" / "deeper" / "x.gpx")
    assert out.is_file()


def test_write_gpx_rejects_empty_points(tmp_path):
    with pytest.raises(ValueError, match="no points"):
        write_gpx([], tmp_path / "empty.gpx")


def test_cumulative_distance_matches_track_length(single_day_gpx):
    track = load_track(single_day_gpx)
    distances = cumulative_distances_m(track.points)
    assert distances[-1] == pytest.approx(path_length_m(track.points))
