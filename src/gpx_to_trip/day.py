"""One riding day's span: its distance, its climbing and its legs.

The span turns a track and a pair of boundaries into the figures a budget is
built from. Where a day's stops go is ``stops``, which was the other half of
this module until the placement step gathered both halves of it (D-40).

Pure: the command line reads the arguments and the files, and this module does
the arithmetic and the prose.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from .geo import (
    elevation_profile,
    elevation_stats,
    path_length_m,
)
from .gpx_io import load_track, slice_points
from .result import Issue
from .schedule import Leg

__all__ = [
    "DaySpan",
    "legs_from_points",
    "span_findings",
    "track_span",
]


@dataclass(frozen=True)
class DaySpan:
    """The distance and ascent for one day, however they were obtained."""

    distance_km: float
    ascent_m: float | None
    # Present only when the figures came from a track, so a reader can see
    # which part of which file produced them.
    source: dict[str, Any] | None = None
    findings: list[Issue] = field(default_factory=list)
    # How the day's climbing is distributed along it, at the resolution the
    # track allows. The rest rule needs this to find the final hour; a span
    # given as bare figures has one leg and no distribution to read.
    legs: list[Leg] = field(default_factory=list)


def track_span(
    gpx: str,
    from_km: float | None,
    to_km: float | None,
    ascent_threshold_m: float,
) -> DaySpan:
    """Measure the span of ``gpx`` between ``from_km`` and ``to_km``."""
    track = load_track(gpx)
    total_km = path_length_m(track.points) / 1000.0

    start_km = 0.0 if from_km is None else from_km
    end_km = total_km if to_km is None else to_km
    if start_km < 0:
        raise ValueError("--from-km must not be negative.")
    if end_km <= start_km:
        raise ValueError(f"--to-km ({end_km}) must be greater than --from-km ({start_km}).")
    if start_km >= total_km:
        raise ValueError(
            f"--from-km ({start_km}) is at or past the track length of {total_km:.4f} km."
        )
    if end_km > total_km:
        # Four decimals, not one: a limit rounded to 64.7, or even to 64.651,
        # reads as no smaller than the 64.651 it has just rejected, and the
        # caller is left to guess by how much they overshot.
        raise ValueError(f"--to-km ({end_km}) is past the track length of {total_km:.4f} km.")

    points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
    elevation = elevation_stats(points, threshold_m=ascent_threshold_m)

    # An absent elevation is unknown, not zero (D-04): a day budget built on a
    # zero ascent would understate a climb rather than admit it is unmeasured.
    ascent_known = elevation.coverage > 0.0

    return DaySpan(
        distance_km=path_length_m(points) / 1000.0,
        ascent_m=elevation.ascent_m if ascent_known else None,
        source={
            "gpx": track.source_path,
            "requested_from_km": start_km,
            "requested_to_km": end_km,
            "track_length_km": total_km,
            "point_count": len(points),
            "elevation_coverage": elevation.coverage,
            "ascent_threshold_m": elevation.threshold_m,
            "note": (
                "The span snaps to the nearest recorded track points, so its distance "
                "differs slightly from the requested boundaries."
            ),
        },
        findings=span_findings(elevation.coverage),
        legs=legs_from_points(points, start_km, ascent_threshold_m),
    )


def legs_from_points(
    points: Sequence[Any], start_km: float, ascent_threshold_m: float
) -> list[Leg]:
    """Split a span into one-kilometre legs carrying their own climbing.

    The profile is reused rather than recomputed per leg: its bins already
    carry the threshold reference across their boundaries, so the legs sum to
    the span's ascent instead of disagreeing with it.

    Positions are absolute along the whole track, because a stop placed in a
    plan is read against the track and not against the day.
    """
    profile = elevation_profile(points, bin_km=1.0, threshold_m=ascent_threshold_m)
    if profile is None:
        # No elevation anywhere in the span. One leg with unknown climbing says
        # exactly that; a kilometre-by-kilometre list of unknowns would not.
        return [
            Leg(from_km=start_km, to_km=start_km + path_length_m(points) / 1000.0, ascent_m=None)
        ]
    return [
        Leg(
            from_km=start_km + bin_.from_km,
            to_km=start_km + bin_.to_km,
            ascent_m=bin_.ascent_m,
        )
        for bin_ in profile.bins
    ]


def span_findings(elevation_coverage: float) -> list[Issue]:
    """Report elevation gaps that make the derived ascent incomplete.

    These use the same codes as ``inspect-route`` so that a caller reading the
    issue list needs only one vocabulary.
    """
    if elevation_coverage == 0.0:
        return [
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No point in this span carries elevation. The ascent is unknown, so the "
                    "riding time excludes any climbing penalty and is optimistic."
                ),
            )
        ]
    if elevation_coverage < 1.0:
        return [
            Issue(
                code="partial_elevation",
                severity="warning",
                message=(
                    f"Only {elevation_coverage:.1%} of points in this span carry elevation, "
                    "so the ascent and the riding time are understated."
                ),
                detail={"coverage": elevation_coverage},
            )
        ]
    return []
