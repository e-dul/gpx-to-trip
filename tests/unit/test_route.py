"""Tests for route inspection and data-quality findings."""

from __future__ import annotations

import gpxpy
import pytest

from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS, SUMMARY_PROFILE_BINS
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.route import inspect_route
from gpx_to_trip.types.route import Track
from gpx_to_trip.utils.geo import Point, haversine_m


def _finding_codes(summary) -> set[str]:
    return {finding.code for finding in summary.findings}


def _track(points, **overrides) -> Track:
    defaults = {
        "points": points,
        "name": "Test",
        "creator": "test",
        "segment_point_counts": [len(points)],
        "track_count": 1,
        "has_point_times": True,
        "waypoint_count": 0,
        "source_path": "test.gpx",
    }
    return Track(**{**defaults, **overrides})


def test_multi_day_distance_matches_the_files_own_description(multi_day_gpx):
    """The GPX description states 181 km; our calculation must agree.

    This is an independent check on the distance maths: the figure comes from
    Locus Map, not from this codebase.
    """
    summary = inspect_route(load_track(multi_day_gpx))
    assert summary.distance_km == pytest.approx(181, rel=0.03)


def test_distance_agrees_with_gpxpy(single_day_gpx, multi_day_gpx):
    """Cross-check our haversine sum against an independent implementation."""
    for path in (single_day_gpx, multi_day_gpx):
        summary = inspect_route(load_track(path))
        with open(path, encoding="utf-8") as handle:
            reference_km = gpxpy.parse(handle).length_2d() / 1000.0
        assert summary.distance_km == pytest.approx(reference_km, rel=0.01)


def test_single_day_summary_fields(single_day_gpx):
    summary = inspect_route(load_track(single_day_gpx))
    assert summary.name == "Bardo-Swidnica"
    assert summary.point_count == 2189
    assert summary.segment_count == 1
    assert summary.elevation_coverage == 1.0
    assert summary.distance_km > 0
    assert summary.ascent_m > 0
    assert summary.min_elevation_m is not None
    assert summary.start is not None and "lat" in summary.start
    assert summary.bbox is not None
    assert summary.bbox["min_lat"] <= summary.bbox["max_lat"]


def test_summary_is_json_serialisable(single_day_gpx):
    import json

    summary = inspect_route(load_track(single_day_gpx))
    data = summary.to_dict()
    json.dumps(data)
    assert isinstance(data["findings"], list)


def test_example_tracks_report_missing_timestamps(single_day_gpx, multi_day_gpx):
    for path in (single_day_gpx, multi_day_gpx):
        summary = inspect_route(load_track(path))
        assert "no_point_times" in _finding_codes(summary)


def test_example_tracks_do_not_report_elevation_problems(single_day_gpx, multi_day_gpx):
    for path in (single_day_gpx, multi_day_gpx):
        codes = _finding_codes(inspect_route(load_track(path)))
        assert "no_elevation" not in codes
        assert "partial_elevation" not in codes


def test_ascent_threshold_reduces_reported_ascent(single_day_gpx):
    """A higher threshold must not report more ascent than a lower one."""
    track = load_track(single_day_gpx)
    noisy = inspect_route(track, ascent_threshold_m=0.0)
    filtered = inspect_route(track, ascent_threshold_m=10.0)
    assert filtered.ascent_m < noisy.ascent_m
    assert filtered.ascent_threshold_m == 10.0


def test_missing_elevation_is_reported_as_warning_and_considered_flat():
    summary = inspect_route(_track([Point(50.0 + i / 100, 16.0) for i in range(20)]))
    (finding,) = [found for found in summary.findings if found.code == "no_elevation"]
    assert finding.severity == "warning"
    assert "considered flat" in finding.message
    # Flat is the model (D-09); what was measured is still said to be nothing.
    assert summary.ascent_m == 0.0
    assert summary.descent_m == 0.0
    assert summary.elevation_coverage == 0.0
    assert summary.min_elevation_m is None
    assert summary.profile.ascent_m == 0.0


def test_partial_elevation_is_reported():
    points = [Point(50.0 + i / 100, 16.0, 100 if i % 2 else None) for i in range(20)]
    assert "partial_elevation" in _finding_codes(inspect_route(_track(points)))


def test_too_few_points_is_an_error():
    summary = inspect_route(_track([Point(50.0, 16.0), Point(50.1, 16.0)]))
    findings = {f.code: f for f in summary.findings}
    assert findings["too_few_points"].severity == "error"


def test_multiple_segments_is_reported():
    points = [Point(50.0 + i / 100, 16.0, 100) for i in range(20)]
    summary = inspect_route(_track(points, segment_point_counts=[10, 10]))
    assert "multiple_segments" in _finding_codes(summary)


def test_long_segment_lists_are_capped_and_declared():
    """A pause-heavy recording must not spend the response on one integer each."""
    points = [Point(50.0 + i / 1000, 16.0, 100) for i in range(200)]
    summary = inspect_route(_track(points, segment_point_counts=[2] * 100))

    data = summary.to_dict()
    assert len(data["segment_point_counts"]) == MAX_REPORTED_ITEMS
    assert data["segment_point_counts_truncated"] is True
    assert data["segment_count"] == 100

    detail = {f.code: f for f in summary.findings}["multiple_segments"].detail
    assert len(detail["segment_point_counts"]) == MAX_REPORTED_ITEMS
    assert detail["segment_point_counts_truncated"] is True
    assert detail["segment_count"] == 100


def test_short_segment_lists_are_not_marked_truncated():
    points = [Point(50.0 + i / 100, 16.0, 100) for i in range(20)]
    data = inspect_route(_track(points, segment_point_counts=[10, 10])).to_dict()
    assert data["segment_point_counts"] == [10, 10]
    assert "segment_point_counts_truncated" not in data


def test_multiple_tracks_is_a_warning():
    points = [Point(50.0 + i / 100, 16.0, 100) for i in range(20)]
    summary = inspect_route(_track(points, track_count=2))
    findings = {f.code: f for f in summary.findings}
    assert findings["multiple_tracks"].severity == "warning"


def test_large_gaps_are_reported_with_detail():
    points = [Point(50.0, 16.0, 100) for _ in range(10)]
    points[5] = Point(51.0, 17.0, 100)
    summary = inspect_route(_track(points), gap_threshold_m=500.0)
    findings = {f.code: f for f in summary.findings}
    gap = findings["large_point_gaps"]
    assert gap.severity == "warning"
    assert gap.detail["count"] >= 1
    assert gap.detail["largest_gap_m"] > 500.0


def test_duplicate_points_are_reported():
    points = [Point(50.0, 16.0, 100) for _ in range(12)]
    assert "duplicate_points" in _finding_codes(inspect_route(_track(points)))


def test_clean_track_reports_no_warnings_or_errors():
    points = [Point(50.0 + i / 1000, 16.0, 100 + i) for i in range(50)]
    summary = inspect_route(_track(points))
    assert [f for f in summary.findings if f.severity in ("warning", "error")] == []


def test_summary_profile_describes_the_route_shape(multi_day_gpx):
    summary = inspect_route(load_track(multi_day_gpx))
    data = summary.to_dict()["profile"]

    assert data["bin_count"] == SUMMARY_PROFILE_BINS
    assert data["ascent_m"] == pytest.approx(summary.ascent_m, abs=0.1)
    assert data["ascent_per_km"] > 0
    assert data["steepest_bin"]["ascent_m"] > 0
    # Filled in by the caller once it knows where the full profile went.
    assert data["detail"] is None


def test_summary_profile_bin_count_is_bounded_for_any_route(multi_day_gpx, single_day_gpx):
    """A profile is ordered data, so it is coarsened rather than truncated."""
    for path in (multi_day_gpx, single_day_gpx):
        summary = inspect_route(load_track(path))
        bins = summary.to_dict()["profile"]["bins"]
        assert len(bins) <= SUMMARY_PROFILE_BINS
        assert bins[0]["from_km"] == 0.0
        assert bins[-1]["to_km"] == pytest.approx(summary.distance_km, rel=0.01)
        assert "bins_truncated" not in summary.to_dict()["profile"]


def test_profile_bin_width_is_configurable(multi_day_gpx):
    track = load_track(multi_day_gpx)
    fine = inspect_route(track, profile_bin_km=1.0)
    coarse = inspect_route(track, profile_bin_km=10.0)

    assert len(fine.profile.bins) > len(coarse.profile.bins)
    assert fine.profile.ascent_m == pytest.approx(coarse.profile.ascent_m, abs=1.0)


def test_profile_uses_the_ascent_threshold_given(multi_day_gpx):
    track = load_track(multi_day_gpx)
    summary = inspect_route(track, ascent_threshold_m=10.0)

    assert summary.profile.threshold_m == 10.0
    assert summary.profile.ascent_m == pytest.approx(summary.ascent_m, abs=0.1)


def test_the_start_to_end_distance_is_reported_as_a_figure(single_day_gpx):
    """Procedure §2: whether the track returns to its start is code's, as a figure."""
    track = load_track(single_day_gpx)
    summary = inspect_route(track)

    expected = haversine_m(track.points[0], track.points[-1])
    assert summary.start_end_distance_m == pytest.approx(expected, abs=0.1)
    assert summary.start_end_distance_m > 1000.0  # Bardo to Swidnica is one-way


def test_a_track_that_closes_on_itself_reports_a_small_gap():
    points = [Point(50.0, 16.0), Point(50.01, 16.01), Point(50.0, 16.0)]
    summary = inspect_route(_track(points))

    assert summary.start_end_distance_m == 0.0
