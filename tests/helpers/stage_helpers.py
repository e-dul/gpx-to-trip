"""A route view, a request and a pacing the stage proposal's tests share."""

from __future__ import annotations

from datetime import date, time

from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.stop_candidates import AreaResolution, DayEndReading, StopCandidate
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.route_table import overnight_areas
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.types.route import ViewBin

PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))


def _view(length_km: int, overnight: dict[int, int] | None = None, ascent=10.0) -> list[ViewBin]:
    """One bin per kilometre; ``overnight`` maps a bin's start km to its candidates."""
    overnight = overnight or {}
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=ascent(km) if callable(ascent) else ascent,
            counts={"overnight": overnight.get(km, 0)},
            riding_min=3.0,
            overnight_offset_m=200.0 if overnight.get(km) else None,
        )
        for km in range(length_km)
    ]


def _request(**limits) -> TripRequest:
    days = limits.pop("days", None)
    return TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        start_date=date(2026, 6, 12),
        days=days,
        limits=DailyLimits(**limits),
    )


def _pins(view: list[ViewBin], nights: dict[int, float]) -> list[StopCandidate]:
    """The rider's pins: each day's night at the area holding ``km`` (D-103).

    As resolve-stops leaves them: a locked line read as a day's end, its
    outcome the overnight area holding the kilometre.
    """
    areas = overnight_areas(view)
    pins = []
    for day, km in nights.items():
        line = f"Day {day} ends at km {km:g}"
        area = next(a for a in areas if a.from_km <= km <= a.to_km)
        pins.append(
            StopCandidate(
                candidate_id=candidate_id("locked_decisions", line),
                reading=DayEndReading(field="locked_decisions", line=line, day=day, at_km=km),
                outcome=AreaResolution(matched_on="km", area=area),
            )
        )
    return pins
