"""Daily schedule calculations.

The example tracks carry no point timestamps, so riding time cannot be measured
from a track and is always modelled. :class:`SpeedModel` therefore reports its
parameters alongside every result: an estimated riding time is never a bare
number whose origin is unclear.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from .models import DailyLimits
from .result import Issue

# A moderately loaded touring cyclist on mixed surfaces.
DEFAULT_FLAT_SPEED_KMH = 16.0

# Extra riding time per 1000 m of ascent. A starting figure to be calibrated
# against real rides, not a measured constant.
DEFAULT_ASCENT_PENALTY_H_PER_1000M = 1.0

# Unallocated time held back for navigation errors, mechanicals, and delays.
DEFAULT_BUFFER_H = 0.75


@dataclass(frozen=True)
class SpeedModel:
    """Converts distance and ascent into an estimated riding time."""

    flat_speed_kmh: float = DEFAULT_FLAT_SPEED_KMH
    ascent_penalty_h_per_1000m: float = DEFAULT_ASCENT_PENALTY_H_PER_1000M
    name: str = "flat-speed-with-ascent-penalty"

    def __post_init__(self) -> None:
        if self.flat_speed_kmh <= 0:
            raise ValueError("flat_speed_kmh must be greater than zero")
        if self.ascent_penalty_h_per_1000m < 0:
            raise ValueError("ascent_penalty_h_per_1000m must not be negative")

    def riding_time_h(self, distance_km: float, ascent_m: float | None) -> float:
        """Estimated riding time in hours, excluding stops and buffer."""
        if distance_km < 0:
            raise ValueError("distance_km must not be negative")
        hours = distance_km / self.flat_speed_kmh
        if ascent_m:
            hours += (ascent_m / 1000.0) * self.ascent_penalty_h_per_1000m
        return hours

    def assumptions(self) -> dict[str, Any]:
        """The parameters behind an estimate, for inclusion in output."""
        return {
            "model": self.name,
            "flat_speed_kmh": self.flat_speed_kmh,
            "ascent_penalty_h_per_1000m": self.ascent_penalty_h_per_1000m,
            "basis": (
                "Estimated from distance and ascent. Track point timestamps were not "
                "used and may be absent. Not calibrated against this rider."
            ),
        }


@dataclass(frozen=True)
class DaySchedule:
    """The computed time budget for one riding day."""

    day: int
    start_time: str
    distance_km: float
    ascent_m: float | None
    riding_time_h: float
    stop_time_h: float
    buffer_h: float
    total_time_h: float
    finish_time: str
    finish_date_offset_days: int
    ascent_known: bool
    assumptions: dict[str, Any]
    violations: list[Issue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, including the violations.

        The command line interface moves the violations into the response's
        issue list, so they do not appear twice there.
        """
        data = asdict(self)
        data["violations"] = [v.to_dict() for v in self.violations]
        return data


def evaluate_day(
    day: int,
    start_time: time,
    distance_km: float,
    ascent_m: float | None = None,
    stop_minutes: float = 0.0,
    buffer_h: float = DEFAULT_BUFFER_H,
    speed_model: SpeedModel | None = None,
    limits: DailyLimits | None = None,
) -> DaySchedule:
    """Build the time budget for one riding day and check it against ``limits``.

    The day budget covers riding time, stops, and buffer. ``ascent_m`` of None
    means the ascent is unknown, which is recorded rather than treated as zero.
    """
    if distance_km < 0:
        raise ValueError("distance_km must not be negative")
    if stop_minutes < 0:
        raise ValueError("stop_minutes must not be negative")
    if buffer_h < 0:
        raise ValueError("buffer_h must not be negative")

    model = speed_model or SpeedModel()
    limits = limits or DailyLimits()

    riding_h = model.riding_time_h(distance_km, ascent_m)
    stop_h = stop_minutes / 60.0
    total_h = riding_h + stop_h + buffer_h

    finish, offset_days = _add_hours(start_time, total_h)

    assumptions = model.assumptions()
    assumptions["buffer_h"] = buffer_h
    if ascent_m is None:
        assumptions["ascent"] = (
            "Unknown for this day. Riding time excludes any climbing penalty and is "
            "therefore optimistic."
        )

    return DaySchedule(
        day=day,
        start_time=start_time.isoformat(timespec="minutes"),
        distance_km=distance_km,
        ascent_m=ascent_m,
        riding_time_h=riding_h,
        stop_time_h=stop_h,
        buffer_h=buffer_h,
        total_time_h=total_h,
        finish_time=finish.isoformat(timespec="minutes"),
        finish_date_offset_days=offset_days,
        ascent_known=ascent_m is not None,
        assumptions=assumptions,
        violations=check_limits(distance_km, ascent_m, total_h, limits),
    )


def check_limits(
    distance_km: float,
    ascent_m: float | None,
    total_time_h: float,
    limits: DailyLimits,
) -> list[Issue]:
    """Compare a day against its preferences and hard limits.

    A breached preference is a warning; a breached hard limit is an error. The
    limit and the actual value travel in the issue's detail so a caller can act
    on them without parsing the message.
    """
    violations: list[Issue] = []

    if limits.preferred_distance_km is not None and distance_km > limits.preferred_distance_km:
        violations.append(
            Issue(
                code="preferred_distance_exceeded",
                severity="warning",
                message=(
                    f"Distance {distance_km:.1f} km exceeds the preferred "
                    f"{limits.preferred_distance_km:.1f} km. This is a preference, not a "
                    "hard limit, but it needs an explanation."
                ),
                detail={"limit": limits.preferred_distance_km, "actual": distance_km},
            )
        )

    if limits.max_distance_km is not None and distance_km > limits.max_distance_km:
        violations.append(
            Issue(
                code="max_distance_exceeded",
                severity="error",
                message=(
                    f"Distance {distance_km:.1f} km exceeds the hard limit of "
                    f"{limits.max_distance_km:.1f} km."
                ),
                detail={"limit": limits.max_distance_km, "actual": distance_km},
            )
        )

    if limits.max_ascent_m is not None:
        if ascent_m is None:
            violations.append(
                Issue(
                    code="max_ascent_unverifiable",
                    severity="warning",
                    message=(
                        f"A hard ascent limit of {limits.max_ascent_m:.0f} m is set, but the "
                        "ascent for this day is unknown, so compliance cannot be checked."
                    ),
                    detail={"limit": limits.max_ascent_m, "actual": None},
                )
            )
        elif ascent_m > limits.max_ascent_m:
            violations.append(
                Issue(
                    code="max_ascent_exceeded",
                    severity="error",
                    message=(
                        f"Ascent {ascent_m:.0f} m exceeds the hard limit of "
                        f"{limits.max_ascent_m:.0f} m."
                    ),
                    detail={"limit": limits.max_ascent_m, "actual": ascent_m},
                )
            )

    if limits.max_day_duration_h is not None and total_time_h > limits.max_day_duration_h:
        violations.append(
            Issue(
                code="max_duration_exceeded",
                severity="error",
                message=(
                    f"Day budget {total_time_h:.1f} h exceeds the hard limit of "
                    f"{limits.max_day_duration_h:.1f} h."
                ),
                detail={"limit": limits.max_day_duration_h, "actual": total_time_h},
            )
        )

    return violations


def _add_hours(start: time, hours: float) -> tuple[time, int]:
    """Add ``hours`` to ``start``, returning the time and any day rollover."""
    base = datetime.combine(date(2000, 1, 1), start)
    finished = base + timedelta(hours=hours)
    return finished.time(), (finished.date() - base.date()).days
