"""Tests for the report's section *The trip as a whole* (D-108)."""

from __future__ import annotations

import pytest
from helpers.validate_helpers import _day as _plan_day
from helpers.validate_helpers import _plan

from gpx_to_trip.day.figures import trip_figures
from gpx_to_trip.report.trip import trip_lines
from gpx_to_trip.types.pacing import SpeedModel, TripPacing


def _day(day: int, **overrides) -> dict:
    defaults = {
        "day": day,
        "load": {
            "start": "09:00",
            "distance_km": 62.0,
            "overnight_legs_km": 2.0,
            "ascent_m": 300.0,
            "riding_h": 3.1,
            "day_h": 4.6,
            "ends_at": "13:36",
        },
        "stops": [{"kind": "attraction", "count": 1, "minutes": 40.0}],
        "lines": {"answered": [{"line": "Zamek"}], "not_answered": []},
        "ends": {"night": "Lgotka | Kroczyce", "at_km": 60.0, "offset_m": 2000.0},
    }
    return {**defaults, **overrides}


def test_no_recorded_figures_is_said_not_left_blank():
    assert trip_lines(None)[0].startswith("- No recorded validation")
    assert trip_lines({"days": None})[0].startswith("- No recorded validation")


def test_a_day_is_one_row_of_the_verdicts_figures():
    rows = trip_lines({"days": [_day(1)], "lines_on_no_day": []})
    assert rows[2] == (
        "| 1 | 09:00 to 13:36 (4 h 36 min) | 62.0 km, 2.0 of it to or from a night | 300 m "
        "| 3 h 6 min | 1 attraction (40 min) | 1 kept | Lgotka \\| Kroczyce, km 60.0, "
        "2.0 km off the track |"
    )
    assert len(rows) == 3


def test_the_day_ends_at_the_schedules_time_as_the_days_own_line_does():
    # The validation rounds its end up for the limit it checks (D-74): 13:36
    # where the schedule, and the day's line, say 13:35; its 4.595 h rounds
    # to 4 h 36 min, which the two times shown would contradict.
    day = _day(1, load={**_day(1)["load"], "day_h": 4.595})

    row = trip_lines({"days": [day], "lines_on_no_day": []}, {1: "13:35"})[2]

    assert row.startswith("| 1 | 09:00 to 13:35 (4 h 35 min) |")


def test_what_is_unknown_or_missed_is_said():
    day = _day(
        2,
        load={**_day(2)["load"], "ends_at": None, "day_h": None, "ascent_m": None},
        stops=[],
        lines={
            "answered": [],
            "not_answered": [{"line": "Jaskinia", "reason": "shut"}],
        },
        ends={"arrival_km": 180.0},
    )
    rows = trip_lines({"days": [day], "lines_on_no_day": [{"line": "Somewhere", "reason": None}]})
    cells = rows[2].split(" | ")
    assert cells[1] == "09:00 to unknown (no buffer recorded)"
    assert cells[3] == "unknown"
    assert cells[5:] == ["none", "1 not kept", "arrival, km 180.0 |"]
    assert rows[-3:] == [
        "Your stops not kept: day 2: Jaskinia (shut).",
        "",
        "Your stops on no day: Somewhere.",
    ]


def test_lines_nobody_read_are_not_read():
    rows = trip_lines({"days": [_day(1, lines=None)], "lines_on_no_day": None})
    assert "| not read |" in rows[2]


def test_a_count_of_stops_is_worded_as_a_count_and_legs_of_nothing_are_not_said():
    day = _day(
        1,
        load={**_day(1)["load"], "overnight_legs_km": 0.04},
        stops=[
            {"kind": "attraction", "count": 5, "minutes": 75.0},
            {"kind": "meal", "count": 1, "minutes": 40.0},
            {"kind": "resupply", "count": 2, "minutes": 20.0},
        ],
    )
    cells = trip_lines({"days": [day], "lines_on_no_day": []})[2].split(" | ")

    assert cells[2] == "62.0 km"
    assert cells[5] == "5 attractions (75 min), 1 meal (40 min), 2 resupply stops (20 min)"


@pytest.mark.xfail(
    strict=True,
    reason="riding time a minute short: the trip's figures round hours before the minutes",
)
def test_a_days_riding_reads_the_same_in_the_trip_table():
    """Run 20261230T112847Z: 3 h 53 min in the trip's table, 3 h 54 min in the day's section."""
    plan = _plan([_plan_day(1, end_km=77.886, distance_km=77.886, ascent_m=0.0, overnight=None)])
    pacing = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))

    # 77.886 km at 20 km/h is 233.66 minutes, which the day's section reads as 3 h 54 min.
    text = "\n".join(trip_lines(trip_figures(plan, pacing, None)))

    assert "3 h 54 min" in text
