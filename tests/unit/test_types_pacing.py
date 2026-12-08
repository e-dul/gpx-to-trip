"""The pacing records: how a day's time budget is written."""

from __future__ import annotations

from gpx_to_trip.types.pacing import DaySchedule
from gpx_to_trip.types.result import Issue


def test_a_schedule_writes_its_violations_as_issues():
    schedule = DaySchedule(
        day=1,
        start_time="08:00",
        riding_start_time="08:00",
        distance_km=40.0,
        ascent_m=None,
        riding_time_h=2.0,
        stop_time_h=0.0,
        stop_budget_minutes=0.0,
        stop_addition_minutes=0.0,
        buffer_h=0.0,
        riding_day_h=2.0,
        off_ride_time_h=0.0,
        total_time_h=2.0,
        finish_time="10:00",
        finish_date_offset_days=0,
        day_end_time="10:00",
        day_end_date_offset_days=0,
        end_arrival="10:00",
        end_arrival_date_offset_days=0,
        assumptions={},
        violations=[Issue("late", "warning", "Late.")],
    )

    data = schedule.to_dict()

    assert data["violations"] == [{"code": "late", "severity": "warning", "message": "Late."}]
    # Climbing never recorded stays unknown.
    assert data["ascent_m"] is None
