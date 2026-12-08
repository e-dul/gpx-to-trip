"""Route inspection: structured summaries and input data-quality findings.

The model works from the summary produced here rather than from the raw GPX.
Problems with the input are reported as findings instead of being smoothed over,
so that missing information stays visible in the plan.

The findings are ``Issue``s from ``types.result``, so they reach a caller in the
shape of a constraint violation or a failed check. A new finding goes in
``_findings``; choose ``error`` only when the summary itself is not
trustworthy.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from gpx_to_trip.constants.route import (
    DEFAULT_GAP_THRESHOLD_M,
    MAX_REPORTED_ITEMS,
)
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import RouteSummary, Track
from gpx_to_trip.utils.geo import (
    DEFAULT_ASCENT_THRESHOLD_M,
    DEFAULT_PROFILE_BIN_KM,
    Point,
    bounding_box,
    elevation_profile,
    elevation_stats,
    haversine_m,
    path_length_m,
    segment_lengths_m,
)

# Below this many points a route summary is unlikely to be meaningful.
_MIN_USEFUL_POINTS = 10


def inspect_route(
    track: Track,
    ascent_threshold_m: float = DEFAULT_ASCENT_THRESHOLD_M,
    gap_threshold_m: float = DEFAULT_GAP_THRESHOLD_M,
    profile_bin_km: float = DEFAULT_PROFILE_BIN_KM,
) -> RouteSummary:
    """Summarise ``track`` and report problems with the input data."""
    points = track.points
    elevation = elevation_stats(points, threshold_m=ascent_threshold_m)
    box = bounding_box(points)

    return RouteSummary(
        name=track.name,
        source_path=track.source_path,
        creator=track.creator,
        point_count=len(points),
        track_count=track.track_count,
        segment_count=len(track.segment_point_counts),
        segment_point_counts=list(track.segment_point_counts),
        waypoint_count=track.waypoint_count,
        distance_km=path_length_m(points) / 1000.0,
        # Flat where elevation is missing; the coverage and the findings say
        # where that is the model and not a measurement (D-09).
        ascent_m=elevation.ascent_m,
        descent_m=elevation.descent_m,
        min_elevation_m=elevation.min_ele_m,
        max_elevation_m=elevation.max_ele_m,
        elevation_coverage=elevation.coverage,
        ascent_threshold_m=elevation.threshold_m,
        has_point_times=track.has_point_times,
        start=_coords(points[0]) if points else None,
        end=_coords(points[-1]) if points else None,
        start_end_distance_m=round(haversine_m(points[0], points[-1]), 1) if points else None,
        bbox=_bbox_dict(box),
        findings=_findings(track, elevation.coverage, gap_threshold_m),
        profile=elevation_profile(
            points,
            bin_km=profile_bin_km,
            threshold_m=ascent_threshold_m,
        ),
    )


def _coords(point: Point) -> dict[str, float]:
    coords = {"lat": point.lat, "lon": point.lon}
    if point.ele is not None:
        coords["ele"] = point.ele
    return coords


def _bbox_dict(box: Any) -> dict[str, float] | None:
    if box is None:
        return None
    return {
        "min_lat": box.min_lat,
        "min_lon": box.min_lon,
        "max_lat": box.max_lat,
        "max_lon": box.max_lon,
    }


def _capped(
    key: str,
    items: list[Any],
    detail: dict[str, Any],
) -> dict[str, Any]:
    """``detail`` with ``items`` added under ``key``, capped and declared.

    ``<key>_truncated`` appears only when something was left out, so an issue
    reporting a short list stays a short object.
    """
    data = dict(detail)
    data[key] = items[:MAX_REPORTED_ITEMS]
    if len(items) > MAX_REPORTED_ITEMS:
        data[f"{key}_truncated"] = True
    return data


def _findings(track: Track, elevation_coverage: float, gap_threshold_m: float) -> list[Issue]:
    """Collect data-quality findings for ``track``."""
    points = track.points
    findings: list[Issue] = []

    if len(points) < _MIN_USEFUL_POINTS:
        findings.append(
            Issue(
                code="too_few_points",
                severity="error",
                message=(
                    f"Track has only {len(points)} points, which is too few for a "
                    "meaningful route summary."
                ),
                detail={"point_count": len(points), "minimum": _MIN_USEFUL_POINTS},
            )
        )

    if elevation_coverage == 0.0:
        findings.append(
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No track point carries elevation: the elevation profile is missing and "
                    "is considered flat."
                ),
            )
        )
    elif elevation_coverage < 1.0:
        findings.append(
            Issue(
                code="partial_elevation",
                severity="warning",
                message=(
                    f"Only {elevation_coverage:.1%} of track points carry elevation: the "
                    "elevation profile is partial and is considered flat where it is missing."
                ),
                detail={"coverage": elevation_coverage},
            )
        )

    if not track.has_point_times:
        findings.append(
            Issue(
                code="no_point_times",
                severity="info",
                message=(
                    "Track points carry no timestamps, so riding time cannot be derived "
                    "from the track and must be estimated from a speed model."
                ),
            )
        )

    if len(track.segment_point_counts) > 1:
        findings.append(
            Issue(
                code="multiple_segments",
                severity="info",
                message=(
                    f"Track contains {len(track.segment_point_counts)} segments, which were "
                    "concatenated in file order. Segment breaks may indicate route gaps."
                ),
                detail=_capped(
                    "segment_point_counts",
                    list(track.segment_point_counts),
                    {"segment_count": len(track.segment_point_counts)},
                ),
            )
        )

    if track.track_count > 1:
        findings.append(
            Issue(
                code="multiple_tracks",
                severity="warning",
                message=(
                    f"File contains {track.track_count} tracks, which were concatenated in "
                    "file order. V1 expects a single route backbone; confirm the order is "
                    "intended."
                ),
                detail={"track_count": track.track_count},
            )
        )

    findings.extend(_gap_findings(points, gap_threshold_m))

    duplicates = sum(1 for length in segment_lengths_m(points) if length == 0.0)
    if duplicates:
        findings.append(
            Issue(
                code="duplicate_points",
                severity="info",
                message=f"{duplicates} consecutive point pairs are at an identical position.",
                detail={"count": duplicates},
            )
        )

    return findings


def _gap_findings(points: Sequence[Point], gap_threshold_m: float) -> list[Issue]:
    """Report consecutive points separated by more than ``gap_threshold_m``."""
    gaps = [
        {"after_point_index": index, "distance_m": length}
        for index, length in enumerate(segment_lengths_m(points))
        if length > gap_threshold_m
    ]
    if not gaps:
        return []

    largest = max(gaps, key=lambda gap: gap["distance_m"])
    return [
        Issue(
            code="large_point_gaps",
            severity="warning",
            message=(
                f"{len(gaps)} point pairs are more than {gap_threshold_m:.0f} m apart. "
                "These sections are straight lines between recorded positions, not "
                "surveyed route."
            ),
            detail=_capped(
                "gaps",
                gaps,
                {
                    "count": len(gaps),
                    "threshold_m": gap_threshold_m,
                    "largest_gap_m": largest["distance_m"],
                    "largest_gap_after_point_index": largest["after_point_index"],
                },
            ),
        )
    ]
