"""Reading GPX tracks and writing route slices back out as GPX.

``load_track`` flattens every track and segment into one list of points,
because the GPX is a single route backbone; the segment counts are kept so
``route`` can report possible gaps. ``slice_points`` snaps to the nearest
recorded point rather than interpolating, so an exported file holds only
recorded positions, and consecutive slices share their boundary point, which a
test enforces: without it every day boundary would lose a short section of
route (D-07). A failure raises ``GpxError`` with the path in it.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import gpxpy
import gpxpy.gpx

from gpx_to_trip.utils.geo import Point, cumulative_distances_m


class GpxError(ValueError):
    """Raised when a GPX file cannot be read or contains no usable track."""


@dataclass(frozen=True)
class Track:
    """A flattened track: all segments of all tracks, in file order.

    V1 treats the supplied GPX as a single route backbone, so segments are
    concatenated. ``segment_point_counts`` is retained because a segment break
    may indicate a gap in the recorded route.
    """

    points: list[Point]
    name: str | None
    creator: str | None
    segment_point_counts: list[int]
    track_count: int
    has_point_times: bool
    waypoint_count: int
    source_path: str


def load_track(path: str | Path) -> Track:
    """Read a GPX file and flatten its track points.

    Raises :class:`GpxError` when the file is unreadable or has no track points.
    """
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as handle:
            gpx = gpxpy.parse(handle)
    except FileNotFoundError:
        raise GpxError(f"GPX file not found: {path}") from None
    except Exception as exc:  # gpxpy raises several parser-specific errors
        raise GpxError(f"Could not parse GPX file {path}: {exc}") from exc

    points: list[Point] = []
    segment_point_counts: list[int] = []
    has_point_times = False

    for track in gpx.tracks:
        for segment in track.segments:
            segment_point_counts.append(len(segment.points))
            for gpx_point in segment.points:
                if gpx_point.time is not None:
                    has_point_times = True
                points.append(
                    Point(
                        lat=gpx_point.latitude,
                        lon=gpx_point.longitude,
                        ele=gpx_point.elevation,
                    )
                )

    if not points:
        raise GpxError(f"GPX file contains no track points: {path}")

    name = next((t.name for t in gpx.tracks if t.name), None)

    return Track(
        points=points,
        name=name,
        creator=gpx.creator,
        segment_point_counts=segment_point_counts,
        track_count=len(gpx.tracks),
        has_point_times=has_point_times,
        waypoint_count=len(gpx.waypoints),
        source_path=str(path),
    )


def slice_points(
    points: Sequence[Point],
    start_m: float,
    end_m: float,
) -> list[Point]:
    """Return the points lying between ``start_m`` and ``end_m`` along the path.

    Boundaries snap to the nearest track point rather than interpolating a new
    one, so an exported slice contains only positions present in the original
    track. The slice always includes at least two points where the track allows.
    """
    if start_m > end_m:
        raise ValueError("start_m must not be greater than end_m")
    if len(points) < 2:
        return list(points)

    distances = cumulative_distances_m(points)
    start_index = _nearest_index(distances, start_m)
    end_index = _nearest_index(distances, end_m)

    if end_index <= start_index:
        end_index = min(start_index + 1, len(points) - 1)
        start_index = min(start_index, end_index - 1)

    return list(points[start_index : end_index + 1])


def _nearest_index(distances: Sequence[float], target_m: float) -> int:
    """Index of the point whose cumulative distance is closest to ``target_m``."""
    return min(range(len(distances)), key=lambda i: abs(distances[i] - target_m))


def write_gpx(
    points: Sequence[Point],
    path: str | Path,
    name: str | None = None,
    description: str | None = None,
) -> Path:
    """Write ``points`` as a single-track, single-segment GPX 1.1 file."""
    if not points:
        raise ValueError("Cannot write a GPX file with no points")

    gpx = gpxpy.gpx.GPX()
    gpx.creator = "gpx-to-trip"

    track = gpxpy.gpx.GPXTrack(name=name, description=description)
    segment = gpxpy.gpx.GPXTrackSegment()
    segment.points.extend(
        gpxpy.gpx.GPXTrackPoint(latitude=p.lat, longitude=p.lon, elevation=p.ele) for p in points
    )
    track.segments.append(segment)
    gpx.tracks.append(track)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(gpx.to_xml(), encoding="utf-8")
    return path
