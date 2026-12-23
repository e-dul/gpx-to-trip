"""Geodesic and elevation calculations.

Deliberately free of GPX-library dependencies so the results can be tested
directly and cross-checked against an independent implementation.

``Point`` is a plain frozen dataclass: latitude, longitude and an optional
elevation. ``haversine_m`` gives great-circle distance, and ``path_length_m``
and ``cumulative_distances_m`` build on it (D-08).

``TrackIndex`` positions a target against a track by its nearest recorded
point (D-07), built once per track so that a command placing thousands of
places measures the track once: a grid searched ring by ring, which returns
exactly what a scan of every point would.

``elevation_stats`` returns ascent, descent, the extremes and *the threshold it
used*: raw per-point deltas over thousands of samples inflate ascent, so
changes below the threshold are noise, and since the figure depends on that
choice it travels with it. Coverage is reported apart from the totals, and a
track with no elevation gives ``min_ele_m = None``, not zero: a level is not
modelled, and climbing where it is missing is, as flat (D-09).

``elevation_profile`` bins ascent and descent in one traversal, carrying the
noise threshold's moving reference across bin edges. Measuring each bin on its
own would restart the reference at every edge and undercount a climb spanning
one -- on a steady one-metre-per-point climb it loses over a third of the
ascent -- so the bins would not sum to the ascent ``inspect-route`` reports.
Each bin carries its ascent and the cumulative ascent to its end: a day's
effort is a sum of bins, a boundary's cost the difference of two cumulative
figures. ``coarsen`` merges bins by addition rather than remeasuring, so a
coarse profile reports the same totals (D-09). ``unmeasured_stretches`` says
where that level is held: each stretch with no height, between the heights
around it.
"""

from __future__ import annotations

import bisect
import itertools
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from math import asin, ceil, cos, pi, radians, sin, sqrt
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
    a track is without opening it, and the shape discovery queries Overpass
    with: one per stretch of track, padded by the search radius
    (``padded_box``, D-11).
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

    A bin without elevation, whether its points carry none or it holds no
    point, is flat: no climbing and no descent (D-09). ``coverage`` says what
    was measured, and the two levels stay None.
    """

    from_km: float
    to_km: float
    point_count: int
    points_with_elevation: int
    ascent_m: float
    descent_m: float
    min_elevation_m: float | None
    max_elevation_m: float | None
    cumulative_ascent_m: float

    @property
    def net_m(self) -> float:
        """Elevation gained less elevation lost."""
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
            "ascent_m": rounded(self.ascent_m),
            "descent_m": rounded(self.descent_m),
            "net_m": rounded(self.net_m),
            "cumulative_ascent_m": rounded(self.cumulative_ascent_m),
            "min_elevation_m": rounded(self.min_elevation_m),
            "max_elevation_m": rounded(self.max_elevation_m),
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
        """Total counted ascent."""
        return sum(b.ascent_m for b in self.bins)

    @property
    def coverage(self) -> float:
        """Fraction of all points carrying an elevation value."""
        total = sum(b.point_count for b in self.bins)
        if total == 0:
            return 0.0
        return sum(b.points_with_elevation for b in self.bins) / total

    @property
    def ascent_per_km(self) -> float | None:
        """Average climbing per kilometre, or None for a route of no length.

        The figure a stage proposal reads first: it says whether a day on this
        route is limited by distance or by climbing.
        """
        if self.length_km == 0.0:
            return None
        return self.ascent_m / self.length_km

    @property
    def steepest_bin(self) -> ProfileBin | None:
        """The bin with the most climbing, or None when there is no bin."""
        return max(self.bins, key=lambda b: b.ascent_m, default=None)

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
            "ascent_m": rounded(self.ascent_m),
            "ascent_per_km": rounded(self.ascent_per_km, 2),
            "elevation_coverage": round(self.coverage, 4),
            "steepest_bin": steepest.to_dict() if steepest is not None else None,
            "bins": [b.to_dict() for b in self.bins],
        }


def rounded(value: float | None, digits: int = 1) -> float | None:
    """``value`` rounded, keeping None as None so unknown stays unknown."""
    return None if value is None else round(value, digits)


def _merge_bins(bins: Sequence[ProfileBin]) -> ProfileBin:
    """One bin covering the span of ``bins``, with their figures added."""
    elevations = [b.min_elevation_m for b in bins if b.min_elevation_m is not None]
    maxima = [b.max_elevation_m for b in bins if b.max_elevation_m is not None]

    return ProfileBin(
        from_km=bins[0].from_km,
        to_km=bins[-1].to_km,
        point_count=sum(b.point_count for b in bins),
        points_with_elevation=sum(b.points_with_elevation for b in bins),
        ascent_m=sum(b.ascent_m for b in bins),
        descent_m=sum(b.descent_m for b in bins),
        min_elevation_m=min(elevations) if elevations else None,
        max_elevation_m=max(maxima) if maxima else None,
        # The running total at the end of the span, which is the last bin's.
        cumulative_ascent_m=bins[-1].cumulative_ascent_m,
    )


def elevation_profile(
    points: Sequence[Point],
    bin_km: float = DEFAULT_PROFILE_BIN_KM,
    threshold_m: float = DEFAULT_ASCENT_THRESHOLD_M,
) -> ElevationProfile:
    """Distribute a route's climbing into bins of ``bin_km`` along the track.

    The profile is continuous (D-09). Where elevation is missing the last
    known level is held, so nothing is gained or lost there, and a different
    level where it resumes counts in the bin of the point that shows it. A
    track with none at all is flat throughout.

    The threshold reference is carried across bin boundaries in a single pass,
    rather than each bin being measured on its own. Measuring bins separately
    would restart the reference at every edge, so a climb spanning two bins
    would be counted differently than it is in :func:`elevation_stats`, and the
    bins would not sum to the route total.
    """
    if bin_km <= 0:
        raise ValueError("bin_km must be positive")
    bin_m = bin_km * 1000.0
    distances = cumulative_distances_m(points)
    length_m = distances[-1] if distances else 0.0
    bin_count = max(1, ceil(length_m / bin_m))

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
        running += ascent[index]
        bins.append(
            ProfileBin(
                from_km=index * bin_km,
                to_km=min((index + 1) * bin_km, length_m / 1000.0),
                point_count=counts[index],
                points_with_elevation=with_elevation[index],
                ascent_m=ascent[index],
                descent_m=descent[index],
                min_elevation_m=minima[index],
                max_elevation_m=maxima[index],
                cumulative_ascent_m=running,
            )
        )

    return ElevationProfile(bin_km=bin_km, threshold_m=threshold_m, bins=bins)


def unmeasured_stretches(
    points: Sequence[Point], cumulative_m: Sequence[float]
) -> list[tuple[float, float]]:
    """The stretches with no height in the track, as (from km, to km), in track order.

    A stretch runs from the last point with a height before it to the first
    after it, where the model holds the level (D-09); at an end of the track
    it runs to the end. A track with no height at all is one stretch.
    """
    stretches: list[tuple[float, float]] = []
    start: int | None = None
    for i, point in enumerate(points):
        if point.ele is None:
            if start is None:
                start = max(i - 1, 0)
        elif start is not None:
            stretches.append((cumulative_m[start] / 1000.0, cumulative_m[i] / 1000.0))
            start = None
    if start is not None:
        stretches.append((cumulative_m[start] / 1000.0, cumulative_m[-1] / 1000.0))
    return stretches


# Metres per degree of latitude on the sphere ``haversine_m`` measures on, so
# a rectangle padded by a radius holds every point within it of the track.
_M_PER_DEGREE = EARTH_RADIUS_M * pi / 180.0


@dataclass(frozen=True)
class Segment:
    """One stretch of track and the rectangle that searches it.

    ``from_km`` and ``to_km`` are kilometres along the route, the same measure
    as a place's ``at_km``. ``box`` is the stretch's bounding box over every
    track point in it, padded by the search radius.
    """

    from_km: float
    to_km: float
    box: BoundingBox


def padded_box(points: Sequence[Point], radius_m: float) -> BoundingBox:
    """The bounding box of ``points`` widened by ``radius_m`` on every side.

    The longitude pad is taken at the box's most poleward edge, where a degree
    of longitude is shortest, so the box holds every point within the radius of
    one of ``points`` on the sphere ``haversine_m`` measures on. A track
    crossing the antimeridian is not handled.
    """
    if not points:
        raise ValueError("A rectangle needs at least one track point")
    if radius_m <= 0:
        raise ValueError("radius_m must be positive")
    dlat = radius_m / _M_PER_DEGREE
    south = min(p.lat for p in points) - dlat
    north = max(p.lat for p in points) + dlat
    pole = min(max(abs(south), abs(north)), 89.0)
    dlon = radius_m / (_M_PER_DEGREE * cos(radians(pole)))
    return BoundingBox(
        min_lat=south,
        min_lon=min(p.lon for p in points) - dlon,
        max_lat=north,
        max_lon=max(p.lon for p in points) + dlon,
    )


def track_segments(
    points: Sequence[Point],
    distances_m: Sequence[float],
    radius_m: float,
    segment_km: float,
) -> list[Segment]:
    """The track cut into ``segment_km`` stretches, each with its padded rectangle (D-11).

    Consecutive stretches share their boundary point, so the rectangles leave
    no seam; a gap between two points longer than a stretch still joins them,
    since the straight line between them is where the rider goes. Every track
    point is used: a rectangle has no vertices to thin.
    """
    if segment_km <= 0:
        raise ValueError("segment_km must be positive")
    if len(distances_m) != len(points):
        raise ValueError("distances_m must give one distance per point")
    if not points:
        raise ValueError("A track needs at least one point")
    segments: list[Segment] = []
    start = 0
    while True:
        end = start
        limit = distances_m[start] + segment_km * 1000.0
        while end + 1 < len(points) and distances_m[end + 1] <= limit:
            end += 1
        if end == start and end + 1 < len(points):
            end += 1
        segments.append(
            Segment(
                from_km=distances_m[start] / 1000.0,
                to_km=distances_m[end] / 1000.0,
                box=padded_box(points[start : end + 1], radius_m),
            )
        )
        if end == len(points) - 1:
            return segments
        start = end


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


# The grid's cell, in local metres. Track points lie about 20 to 30 m apart and
# a place is searched for within 2.5 km of the track, so a cell holds about ten
# points and a far place still stops within a few rings.
DEFAULT_CELL_M = 250.0

# Beyond this latitude the local metres stretch too far for the bound to stay
# useful; such a track is scanned point by point, as everywhere it once was.
_GRID_MAX_LAT = 80.0

# Slack on the bound: relative for the planar approximation's second-order
# error (under 1e-6 at 5 km), absolute for rounding at a cell's edge.
_BOUND_SLACK = 1e-4
_BOUND_SLACK_M = 0.01


class TrackIndex:
    """A track's points, searchable by position: where a target sits against it.

    A target is positioned by the nearest recorded point rather than an
    interpolated position on the segment between two of them, so a reported
    position is one the supplied track actually contains (D-07). "Nearest" is
    by ``haversine_m``, ties to the lower index: the answer a scan of every
    point gives, which the tests hold as the oracle.

    Built once per track: the cumulative distances, and a grid of the points
    in local metres (an equirectangular projection at the track's most poleward
    latitude). ``project`` searches the grid ring by ring around the target's
    cell, ranking every point it meets by ``haversine_m``, and stops only when
    every point not yet searched is provably farther than the best found. A
    point outside ring ``k`` lies at least ``k`` cells away in the plane, and
    the plane shortens no distance by more than the ratio of the scale at the
    projection's latitude to the scale at the target's, so a ring is skipped
    only when that lower bound, less a slack, is strictly greater than the
    best distance: a point at an equal distance is always searched, and the
    lower index kept. A track reaching beyond ``_GRID_MAX_LAT`` is scanned
    point by point, and so is a target whose rings would visit more cells than
    the track has points, one far off it: the scan is the same answer, cheaper
    there.
    """

    def __init__(self, points: Sequence[Point], cell_m: float = DEFAULT_CELL_M) -> None:
        if not points:
            raise ValueError("Cannot project onto a track with no points")
        if cell_m <= 0:
            raise ValueError("cell_m must be positive")
        self.points = list(points)
        self.distances_m = cumulative_distances_m(self.points)
        self.cell_m = cell_m
        self._lat0 = max(abs(p.lat) for p in self.points)
        self._scanned = self._lat0 > _GRID_MAX_LAT
        self._cells: dict[tuple[int, int], list[int]] = {}
        if self._scanned:
            return
        self._origin = self.points[0]
        self._cos0 = cos(radians(self._lat0))
        for index, point in enumerate(self.points):
            self._cells.setdefault(self._cell(point), []).append(index)
        keys = self._cells.keys()
        self._bounds = (
            min(k[0] for k in keys),
            max(k[0] for k in keys),
            min(k[1] for k in keys),
            max(k[1] for k in keys),
        )

    def _cell(self, point: Point) -> tuple[int, int]:
        x = EARTH_RADIUS_M * self._cos0 * radians(point.lon - self._origin.lon)
        y = EARTH_RADIUS_M * radians(point.lat - self._origin.lat)
        return int(x // self.cell_m), int(y // self.cell_m)

    def _ring(self, centre: tuple[int, int], k: int) -> Iterator[tuple[int, int]]:
        """The cells ``k`` cells from ``centre`` (Chebyshev), within the grid's bounds."""
        cx, cy = centre
        x0, x1, y0, y1 = self._bounds
        if k == 0:
            yield centre
            return
        for dy in (-k, k):
            if y0 <= cy + dy <= y1:
                for x in range(max(cx - k, x0), min(cx + k, x1) + 1):
                    yield x, cy + dy
        for dx in (-k, k):
            if x0 <= cx + dx <= x1:
                for y in range(max(cy - k + 1, y0), min(cy + k - 1, y1) + 1):
                    yield cx + dx, y

    def _scan(self, target: Point) -> int:
        return min(range(len(self.points)), key=lambda i: haversine_m(self.points[i], target))

    def nearest(self, target: Point) -> int:
        """The index of the recorded point nearest ``target``, ties to the lower index."""
        if self._scanned:
            return self._scan(target)
        centre = self._cell(target)
        x0, x1, y0, y1 = self._bounds
        cx, cy = centre
        # Rings that miss the grid hold nothing; the first that can reach it.
        first = max(x0 - cx, cx - x1, y0 - cy, cy - y1, 0)
        last = max(cx - x0, x1 - cx, cy - y0, y1 - cy)
        # How much the plane can shorten a distance from this target.
        far = min(max(self._lat0, abs(target.lat)), 89.9)
        shrink = cos(radians(far)) / self._cos0 * (1 - _BOUND_SLACK)
        best: tuple[float, int] | None = None
        # A target far off the track would walk many empty cells: past as many
        # cells as the track has points, a scan of every point costs less.
        visited = 0
        for k in range(first, last + 1):
            for cell in self._ring(centre, k):
                visited += 1
                if visited > len(self.points):
                    return self._scan(target)
                for index in self._cells.get(cell, ()):
                    candidate = (haversine_m(self.points[index], target), index)
                    if best is None or candidate < best:
                        best = candidate
            # Every point not searched lies beyond ring k: at least k cells away.
            if best is not None and k * self.cell_m * shrink - _BOUND_SLACK_M > best[0]:
                break
        assert best is not None  # the rings reach every cell
        return best[1]

    def project(self, target: Point) -> TrackPosition:
        """Where ``target`` sits against the track: its nearest point's distance along it."""
        index = self.nearest(target)
        return TrackPosition(
            at_km=self.distances_m[index] / 1000.0,
            offset_m=haversine_m(self.points[index], target),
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
