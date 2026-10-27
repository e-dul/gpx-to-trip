"""Geodesic and elevation calculations.

Deliberately free of GPX-library dependencies so the results can be tested
directly and cross-checked against an independent implementation.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt

# IUGG mean earth radius.
EARTH_RADIUS_M = 6371008.8

# Elevation noise below this threshold is not counted as ascent or descent.
# Consumer GPS elevation jitters by a metre or two per sample, and summing
# every positive delta across thousands of points inflates total ascent badly.
DEFAULT_ASCENT_THRESHOLD_M = 3.0


@dataclass(frozen=True)
class Point:
    """A single track point. Elevation is optional and often absent."""

    lat: float
    lon: float
    ele: float | None = None


@dataclass(frozen=True)
class BoundingBox:
    min_lat: float
    min_lon: float
    max_lat: float
    max_lon: float


@dataclass(frozen=True)
class ElevationStats:
    """Elevation totals, reported together with the threshold that produced them."""

    ascent_m: float
    descent_m: float
    min_ele_m: float | None
    max_ele_m: float | None
    threshold_m: float
    points_with_elevation: int
    points_total: int

    @property
    def coverage(self) -> float:
        """Fraction of points carrying an elevation value, 0.0 when there are none."""
        if self.points_total == 0:
            return 0.0
        return self.points_with_elevation / self.points_total


def haversine_m(a: Point, b: Point) -> float:
    """Great-circle distance between two points in metres.

    Accurate to well under 1% over cycling distances, which is finer than the
    uncertainty in the underlying GPS trace.
    """
    lat1, lon1, lat2, lon2 = map(radians, (a.lat, a.lon, b.lat, b.lon))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(h))


def cumulative_distances_m(points: Sequence[Point]) -> list[float]:
    """Distance from the first point to each point, in metres.

    The returned list is the same length as ``points`` and starts at 0.0.
    """
    if not points:
        return []
    out = [0.0]
    total = 0.0
    for previous, current in itertools.pairwise(points):
        total += haversine_m(previous, current)
        out.append(total)
    return out


def path_length_m(points: Sequence[Point]) -> float:
    """Total length of the path through ``points``, in metres."""
    return sum(haversine_m(a, b) for a, b in itertools.pairwise(points))


def segment_lengths_m(points: Sequence[Point]) -> list[float]:
    """Distance between each consecutive pair of points, in metres."""
    return [haversine_m(a, b) for a, b in itertools.pairwise(points)]


def bounding_box(points: Sequence[Point]) -> BoundingBox | None:
    """Latitude and longitude extent of ``points``, or None when empty."""
    if not points:
        return None
    lats = [p.lat for p in points]
    lons = [p.lon for p in points]
    return BoundingBox(min(lats), min(lons), max(lats), max(lons))


def elevation_stats(
    points: Sequence[Point],
    threshold_m: float = DEFAULT_ASCENT_THRESHOLD_M,
) -> ElevationStats:
    """Total ascent and descent, ignoring movements smaller than ``threshold_m``.

    Elevation is compared against the last point that was far enough from the
    previous reference to count. A rise or fall only contributes once it exceeds
    the threshold, so sustained climbs are captured in full while jitter is not.
    """
    elevations = [p.ele for p in points if p.ele is not None]
    if not elevations:
        return ElevationStats(
            ascent_m=0.0,
            descent_m=0.0,
            min_ele_m=None,
            max_ele_m=None,
            threshold_m=threshold_m,
            points_with_elevation=0,
            points_total=len(points),
        )

    ascent = 0.0
    descent = 0.0
    reference = elevations[0]
    for ele in elevations[1:]:
        delta = ele - reference
        if delta >= threshold_m:
            ascent += delta
            reference = ele
        elif delta <= -threshold_m:
            descent += -delta
            reference = ele

    return ElevationStats(
        ascent_m=ascent,
        descent_m=descent,
        min_ele_m=min(elevations),
        max_ele_m=max(elevations),
        threshold_m=threshold_m,
        points_with_elevation=len(elevations),
        points_total=len(points),
    )
