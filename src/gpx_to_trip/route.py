"""Route inspection: structured summaries and input data-quality findings.

The model works from the summary produced here rather than from the raw GPX.
Problems with the input are reported as findings instead of being smoothed over,
so that missing information stays visible in the plan.

The findings are ``Issue``s from ``result``, so they reach a caller in the
shape of a constraint violation or a failed check. A new finding goes in
``_findings``; choose ``error`` only when the summary itself is not
trustworthy.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any

from .geo import (
    DEFAULT_ASCENT_THRESHOLD_M,
    DEFAULT_PROFILE_BIN_KM,
    ElevationProfile,
    Point,
    bounding_box,
    elevation_profile,
    elevation_stats,
    haversine_m,
    path_length_m,
    segment_lengths_m,
)
from .gpx_io import Track
from .result import Issue

# Consecutive track points further apart than this suggest a recording gap or a
# straight-line jump rather than a surveyed route.
DEFAULT_GAP_THRESHOLD_M = 500.0

# Below this many points a route summary is unlikely to be meaningful.
MIN_USEFUL_POINTS = 10

# A response carries at most this many items of any one repeated detail. The
# reader is a model with a context budget, and a count plus a sample answers
# "is this track usable?" as well as the full list does (D-02b). Truncation is
# always declared, so a short list is never mistaken for the whole of one.
MAX_REPORTED_ITEMS = 20

# How many profile bins the response itself carries. The full profile is a run
# artifact; this is the shape of it a model can read in one go (D-02d). It is a
# target bin count rather than a cap: an elevation profile is ordered data, so
# truncating it would delete the end of the route rather than shorten a list.
SUMMARY_PROFILE_BINS = 12


@dataclass(frozen=True)
class RouteSummary:
    """Deterministic summary of one GPX track."""

    name: str | None
    source_path: str
    creator: str | None
    point_count: int
    track_count: int
    segment_count: int
    segment_point_counts: list[int]
    waypoint_count: int
    distance_km: float
    ascent_m: float | None
    descent_m: float | None
    min_elevation_m: float | None
    max_elevation_m: float | None
    elevation_coverage: float
    ascent_threshold_m: float
    has_point_times: bool
    start: dict[str, float] | None
    end: dict[str, float] | None
    # Straight-line metres from the first point to the last: whether the track
    # returns to where it started, as a figure (procedure §2, *Code owns*).
    # Whether that matches the trip the rider described is the agent's reading,
    # so no threshold turns it into a verdict here.
    start_end_distance_m: float | None
    bbox: dict[str, float] | None
    findings: list[Issue]
    # Full resolution, as calculated. The response carries a coarsened form of
    # it; the whole thing belongs in a run artifact.
    profile: ElevationProfile | None

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, including the findings.

        The command line interface moves the findings into the response's issue
        list, so they do not appear twice there.

        ``segment_point_counts`` is capped: a pause-heavy recording can hold
        hundreds of segments, and ``segment_count`` already carries the total.
        """
        data = asdict(self)
        data["findings"] = [f.to_dict() for f in self.findings]
        data["segment_point_counts"] = self.segment_point_counts[:MAX_REPORTED_ITEMS]
        if self.segment_count > MAX_REPORTED_ITEMS:
            data["segment_point_counts_truncated"] = True
        data["profile"] = self.profile_summary()
        return data

    def profile_summary(self) -> dict[str, Any] | None:
        """The profile as the response carries it: aggregates and coarse bins.

        ``detail`` is left for the caller to fill in once it knows where the
        full profile was written, and stays None when it was not persisted.
        """
        if self.profile is None:
            return None
        summary = self.profile.coarsen(SUMMARY_PROFILE_BINS).to_dict()
        summary["detail"] = None
        return summary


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
    measured = elevation.coverage > 0.0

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
        # Without a single elevation value there is no ascent figure, only an
        # unmeasured route. Zero here would read as flat ground (D-04).
        ascent_m=elevation.ascent_m if measured else None,
        descent_m=elevation.descent_m if measured else None,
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

    if len(points) < MIN_USEFUL_POINTS:
        findings.append(
            Issue(
                code="too_few_points",
                severity="error",
                message=(
                    f"Track has only {len(points)} points, which is too few for a "
                    "meaningful route summary."
                ),
                detail={"point_count": len(points), "minimum": MIN_USEFUL_POINTS},
            )
        )

    if elevation_coverage == 0.0:
        findings.append(
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No track point carries elevation. Ascent is unknown and must not be "
                    "presented as zero."
                ),
            )
        )
    elif elevation_coverage < 1.0:
        findings.append(
            Issue(
                code="partial_elevation",
                severity="warning",
                message=(
                    f"Only {elevation_coverage:.1%} of track points carry elevation. "
                    "Ascent totals are incomplete."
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
