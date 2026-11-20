"""Geodesic and elevation calculations.

Deliberately free of GPX-library dependencies so the results can be tested
directly and cross-checked against an independent implementation.

``Point`` is a plain frozen dataclass: latitude, longitude and an optional
elevation. ``haversine_m`` gives great-circle distance, and ``path_length_m``
and ``cumulative_distances_m`` build on it (D-08).

``elevation_stats`` returns ascent, descent, the extremes and *the threshold it
used*: raw per-point deltas over thousands of samples inflate ascent, so
changes below the threshold are noise, and since the figure depends on that
choice it travels with it. Coverage is reported apart from the totals, and a
track with no elevation gives ``min_ele_m = None``, not zero.

``elevation_profile`` bins ascent and descent in one traversal, carrying the
noise threshold's moving reference across bin edges. Measuring each bin on its
own would restart the reference at every edge and undercount a climb spanning
one -- on a steady one-metre-per-point climb it loses over a third of the
ascent -- so the bins would not sum to the ascent ``inspect-route`` reports.
Each bin carries its ascent and the cumulative ascent to its end: a day's
effort is a sum of bins, a boundary's cost the difference of two cumulative
figures. ``coarsen`` merges bins by addition rather than remeasuring, so a
coarse profile reports the same totals (D-09).
"""

from __future__ import annotations

import bisect
import itertools
from collections.abc import Sequence
from dataclasses import dataclass
from math import asin, ceil, cos, radians, sin, sqrt
from typing import Any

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
    """The smallest latitude/longitude rectangle containing a set of points.

    Carried on a route summary (``route.summarise``) so a reader can see where
    a track is without opening it. Overpass is queried with one ``around`` per
    vertex rather than by box, so nothing else in the package needs one.
    """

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


def point_at_km(points: Sequence[Point], cumulative_m: Sequence[float], km: float) -> Point:
    """The track point nearest ``km`` along it, by ``cumulative_distances_m``.

    The nearest recorded point rather than an interpolated one: a figure read
    at a position is read where the track was recorded (D-07).
    """
    if not points:
        raise ValueError("a track with no points has no position along it")
    target = km * 1000.0
    index = bisect.bisect_left(cumulative_m, target)
    if index == 0:
        return points[0]
    if index >= len(points):
        return points[-1]
    before, after = cumulative_m[index - 1], cumulative_m[index]
    return points[index] if after - target < target - before else points[index - 1]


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


# Full-resolution profile bins are this wide by default. One kilometre is finer
# than any stage boundary needs and keeps the artifact small enough to read.
DEFAULT_PROFILE_BIN_KM = 1.0


@dataclass(frozen=True)
class ProfileBin:
    """Elevation change over one stretch of the route.

    ``ascent_m`` is the climbing inside this bin; ``cumulative_ascent_m`` is the
    climbing from the route start to the end of it. Both are reported because
    they answer different questions: a day's effort is the sum of its bins,
    while the cost of a boundary at one kilometre mark is the difference of two
    cumulative figures.

    A bin whose points carry no elevation reports every figure as None. Zero
    would read as flat ground (D-04).
    """

    from_km: float
    to_km: float
    point_count: int
    points_with_elevation: int
    ascent_m: float | None
    descent_m: float | None
    min_elevation_m: float | None
    max_elevation_m: float | None
    cumulative_ascent_m: float | None

    @property
    def net_m(self) -> float | None:
        """Elevation gained less elevation lost, or None when unmeasured."""
        if self.ascent_m is None or self.descent_m is None:
            return None
        return self.ascent_m - self.descent_m

    @property
    def coverage(self) -> float:
        """Fraction of this bin's points carrying an elevation value."""
        if self.point_count == 0:
            return 0.0
        return self.points_with_elevation / self.point_count

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, with the derived figures included.

        Metre figures are rounded to a decimetre. Elevation is not measured to
        anything like that precision, and the unrounded floats make a profile
        tiring to read for no gain.
        """
        return {
            "from_km": round(self.from_km, 3),
            "to_km": round(self.to_km, 3),
            "ascent_m": _rounded(self.ascent_m),
            "descent_m": _rounded(self.descent_m),
            "net_m": _rounded(self.net_m),
            "cumulative_ascent_m": _rounded(self.cumulative_ascent_m),
            "min_elevation_m": _rounded(self.min_elevation_m),
            "max_elevation_m": _rounded(self.max_elevation_m),
            "point_count": self.point_count,
            "elevation_coverage": round(self.coverage, 4),
        }


@dataclass(frozen=True)
class ElevationProfile:
    """How a route's climbing is distributed along it.

    The totals equal :func:`elevation_stats` for the same points and threshold.
    That is not incidental: a profile whose bins disagreed with the headline
    ascent would make two tools describe the same track differently.
    """

    bin_km: float
    threshold_m: float
    bins: list[ProfileBin]

    @property
    def length_km(self) -> float:
        return self.bins[-1].to_km if self.bins else 0.0

    @property
    def ascent_m(self) -> float:
        """Total counted ascent. Bins without elevation contribute nothing."""
        return sum(b.ascent_m for b in self.bins if b.ascent_m is not None)

    @property
    def coverage(self) -> float:
        """Fraction of all points carrying an elevation value."""
        total = sum(b.point_count for b in self.bins)
        if total == 0:
            return 0.0
        return sum(b.points_with_elevation for b in self.bins) / total

    @property
    def ascent_per_km(self) -> float | None:
        """Average climbing per kilometre, or None when nothing was measured.

        The figure a stage proposal reads first: it says whether a day on this
        route is limited by distance or by climbing.
        """
        if self.length_km == 0.0 or self.coverage == 0.0:
            return None
        return self.ascent_m / self.length_km

    @property
    def steepest_bin(self) -> ProfileBin | None:
        """The bin with the most climbing, or None when none was measured."""
        measured = [b for b in self.bins if b.ascent_m is not None]
        if not measured:
            return None
        return max(measured, key=lambda b: b.ascent_m)

    def coarsen(self, max_bins: int) -> ElevationProfile:
        """Merge adjacent bins until at most ``max_bins`` remain.

        Merging adds the per-bin figures rather than recomputing them, so a
        coarse profile reports exactly the same totals as the full one. The
        alternative -- rerunning the threshold pass over wider bins -- would
        give slightly different numbers for the same track.
        """
        if max_bins < 1:
            raise ValueError("max_bins must be at least 1")
        if len(self.bins) <= max_bins:
            return self

        group = ceil(len(self.bins) / max_bins)
        merged = [
            _merge_bins(self.bins[index : index + group])
            for index in range(0, len(self.bins), group)
        ]
        return ElevationProfile(
            bin_km=self.bin_km * group,
            threshold_m=self.threshold_m,
            bins=merged,
        )

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, aggregates first."""
        steepest = self.steepest_bin
        return {
            "bin_km": self.bin_km,
            "bin_count": len(self.bins),
            "length_km": round(self.length_km, 3),
            "ascent_threshold_m": self.threshold_m,
            "ascent_m": _rounded(self.ascent_m),
            "ascent_per_km": _rounded(self.ascent_per_km, 2),
            "elevation_coverage": round(self.coverage, 4),
            "steepest_bin": steepest.to_dict() if steepest is not None else None,
            "bins": [b.to_dict() for b in self.bins],
        }


def _rounded(value: float | None, digits: int = 1) -> float | None:
    """``value`` rounded, keeping None as None so unknown stays unknown."""
    return None if value is None else round(value, digits)


def _merge_bins(bins: Sequence[ProfileBin]) -> ProfileBin:
    """One bin covering the span of ``bins``, with their figures added."""
    measured = [b for b in bins if b.ascent_m is not None]
    elevations = [b.min_elevation_m for b in bins if b.min_elevation_m is not None]
    maxima = [b.max_elevation_m for b in bins if b.max_elevation_m is not None]

    return ProfileBin(
        from_km=bins[0].from_km,
        to_km=bins[-1].to_km,
        point_count=sum(b.point_count for b in bins),
        points_with_elevation=sum(b.points_with_elevation for b in bins),
        ascent_m=sum(b.ascent_m for b in measured) if measured else None,
        descent_m=sum(b.descent_m for b in measured) if measured else None,
        min_elevation_m=min(elevations) if elevations else None,
        max_elevation_m=max(maxima) if maxima else None,
        # The running total at the end of the span, which is the last bin's.
        cumulative_ascent_m=bins[-1].cumulative_ascent_m,
    )


def elevation_profile(
    points: Sequence[Point],
    bin_km: float = DEFAULT_PROFILE_BIN_KM,
    threshold_m: float = DEFAULT_ASCENT_THRESHOLD_M,
) -> ElevationProfile | None:
    """Distribute a route's climbing into bins of ``bin_km`` along the track.

    Returns None when no point carries elevation: an all-unknown profile would
    say nothing that the absence of elevation does not already say.

    The threshold reference is carried across bin boundaries in a single pass,
    rather than each bin being measured on its own. Measuring bins separately
    would restart the reference at every edge, so a climb spanning two bins
    would be counted differently than it is in :func:`elevation_stats`, and the
    bins would not sum to the route total.
    """
    if bin_km <= 0:
        raise ValueError("bin_km must be positive")
    if not points or all(p.ele is None for p in points):
        return None

    bin_m = bin_km * 1000.0
    distances = cumulative_distances_m(points)
    bin_count = max(1, ceil(distances[-1] / bin_m))

    counts = [0] * bin_count
    with_elevation = [0] * bin_count
    ascent = [0.0] * bin_count
    descent = [0.0] * bin_count
    minima: list[float | None] = [None] * bin_count
    maxima: list[float | None] = [None] * bin_count

    reference: float | None = None
    for point, distance in zip(points, distances, strict=True):
        index = min(int(distance / bin_m), bin_count - 1)
        counts[index] += 1
        if point.ele is None:
            continue

        with_elevation[index] += 1
        minima[index] = point.ele if minima[index] is None else min(minima[index], point.ele)
        maxima[index] = point.ele if maxima[index] is None else max(maxima[index], point.ele)

        if reference is None:
            reference = point.ele
            continue

        delta = point.ele - reference
        # Attributed to the bin holding the point that completed the move, so
        # every counted metre lands in exactly one bin.
        if delta >= threshold_m:
            ascent[index] += delta
            reference = point.ele
        elif delta <= -threshold_m:
            descent[index] += -delta
            reference = point.ele

    bins: list[ProfileBin] = []
    running = 0.0
    for index in range(bin_count):
        measured = with_elevation[index] > 0
        if measured:
            running += ascent[index]
        bins.append(
            ProfileBin(
                from_km=index * bin_km,
                to_km=min((index + 1) * bin_km, distances[-1] / 1000.0),
                point_count=counts[index],
                points_with_elevation=with_elevation[index],
                ascent_m=ascent[index] if measured else None,
                descent_m=descent[index] if measured else None,
                min_elevation_m=minima[index],
                max_elevation_m=maxima[index],
                cumulative_ascent_m=running if measured else None,
            )
        )

    return ElevationProfile(bin_km=bin_km, threshold_m=threshold_m, bins=bins)


# Track vertices closer together than this are dropped when the track is used
# as query geometry. A corridor around the route does not need 40 m resolution,
# and a shorter linestring keeps a place query inside the server's time budget.
DEFAULT_VERTEX_SPACING_M = 250.0


@dataclass(frozen=True)
class TrackPosition:
    """Where something sits in relation to the track.

    ``offset_m`` is the straight line from the target to the nearest recorded
    track point. It is not a detour distance: riding there and back may be much
    further, or impossible. How detours are costed is an open question, so this
    figure must not be presented as one.
    """

    at_km: float
    offset_m: float
    point_index: int


def project_onto_track(points: Sequence[Point], target: Point) -> TrackPosition:
    """Position ``target`` against the track by its nearest recorded point.

    The nearest recorded point rather than an interpolated position on the
    segment between two of them, so a reported position is one the supplied
    track actually contains (D-07).
    """
    if not points:
        raise ValueError("Cannot project onto a track with no points")

    distances = cumulative_distances_m(points)
    index = min(range(len(points)), key=lambda i: haversine_m(points[i], target))
    return TrackPosition(
        at_km=distances[index] / 1000.0,
        offset_m=haversine_m(points[index], target),
        point_index=index,
    )


def decimate_indices(
    points: Sequence[Point], min_spacing_m: float = DEFAULT_VERTEX_SPACING_M
) -> list[int]:
    """Indices of the points ``decimate`` keeps.

    A thinned line loses length -- a 65 km route thinned at 1875 m measures
    48 km along its own vertices -- so a caller that has to report *where* a
    thinned vertex is needs its position on the original track, not on the
    thinned line. The indices are what make that possible, and they are exact
    where projecting a coordinate back onto the track would only be nearest.
    """
    if min_spacing_m <= 0:
        raise ValueError("min_spacing_m must be positive")
    if len(points) < 3:
        return list(range(len(points)))

    kept = [0]
    for index in range(1, len(points) - 1):
        if haversine_m(points[kept[-1]], points[index]) >= min_spacing_m:
            kept.append(index)
    kept.append(len(points) - 1)
    return kept


def decimate(
    points: Sequence[Point], min_spacing_m: float = DEFAULT_VERTEX_SPACING_M
) -> list[Point]:
    """Thin ``points`` so consecutive ones are at least ``min_spacing_m`` apart.

    The first and last points are always kept, so the thinned line spans the
    same route as the original.
    """
    return [points[index] for index in decimate_indices(points, min_spacing_m)]
