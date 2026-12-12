"""Plans, days and sources the tests of the plan checks share."""

from __future__ import annotations

from datetime import datetime, time

from gpx_to_trip.models.plan import DayPlan, OvernightArea, Plan
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import PlannedStop


def _request(**limits) -> TripRequest:
    return TripRequest(
        title="Test trip",
        track="example/multi-day.gpx",
        default_start_time=time(9, 0),
        limits=DailyLimits(**limits),
    )


def _plan(days: list[DayPlan], request: TripRequest | None = None, **extra) -> Plan:
    defaults = {
        "title": "Test trip",
        "request": request or _request(),
        "days": days,
        "assumptions": ["Riding times are estimates."],
    }
    return Plan(**{**defaults, **extra})


def _day(day: int = 1, **overrides) -> DayPlan:
    defaults = {
        "day": day,
        "start_time": time(9, 0),
        "start_km": 0.0,
        "end_km": 60.0,
        "distance_km": 60.0,
        "ascent_m": 300.0,
        "overnight": OvernightArea(area="Nowy Sacz area", offset_m=0.0, source_ids=["s1"]),
    }
    return DayPlan(**{**defaults, **overrides})


def _checks(report) -> dict[str, str]:
    return {check.code: check.status for check in report.checks}


def _check(report, code: str):
    """The one check with ``code``, for assertions on its detail."""
    return next(check for check in report.checks if check.code == code)


def _official(**overrides) -> Source:
    defaults = {
        "id": "s2",
        "title": "Operator's own site",
        "tier": "official",
        "retrieved_at": datetime(2026, 11, 1, 12, 0),
        "applies_to": "2026-11-05",
    }
    return Source(**{**defaults, **overrides})


def _visit(**overrides) -> PlannedStop:
    defaults = {
        "name": "Zamek",
        "kind": "attraction",
        "duration_min": 40.0,
        "at_km": 12.0,
        "source_ids": ["s2"],
    }
    return PlannedStop(**{**defaults, **overrides})
