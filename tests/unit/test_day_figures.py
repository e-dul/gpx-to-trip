"""Tests for §7's figures: each day's load, its lines, its stops and where it ends (D-108)."""

from __future__ import annotations

from datetime import time

import pytest
from helpers.validate_helpers import _check, _day, _plan, _request, _visit

from gpx_to_trip.day.figures import trip_figures
from gpx_to_trip.models.plan import OvernightArea, Plan, UnresolvedStop
from gpx_to_trip.models.stop_candidates import (
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.validate import validate_plan

_PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))
_BUFFER = {"buffer_h": 0.5}


def _line(line: str, at_km: float | None = None) -> StopCandidate:
    """A rider's line, resolved to a position at ``at_km``, or unresolved without one."""
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(field="mandatory_stops", line=line, kind="attraction"),
        outcome=PositionResolution(at_km=at_km)
        if at_km is not None
        else UnresolvedResolution(reason="nothing found"),
    )


def _three_days(*lines: str) -> Plan:
    """Three days of 60 km, two nights 2 km off the track, a visit on day 1."""
    return _plan(
        [
            _day(
                1,
                schedule=_BUFFER,
                stops=[
                    _visit(candidate_id=candidate_id("mandatory_stops", "Zamek")),
                    _visit(name="Kawa", kind="food", duration_min=20.0, at_km=40.0),
                ],
                overnight=OvernightArea(area="Lgotka", at_km=60.0, offset_m=2000.0),
            ),
            _day(
                2,
                start_km=60.0,
                end_km=120.0,
                start_time=time(10, 30),
                schedule=_BUFFER,
                overnight=OvernightArea(area="Olsztyn", at_km=120.0, offset_m=0.0),
            ),
            _day(3, start_km=120.0, end_km=180.0, schedule=_BUFFER, overnight=None),
        ],
        request=_request().model_copy(update={"mandatory_stops": list(lines)}),
    ).model_copy(update={"pacing": _PACING.assumptions()})


def test_a_days_figures_are_the_load_the_hard_limit_check_reads():
    """One computation: a limit set at a day's figure passes, and just below it fails."""
    plan = _three_days()
    days = trip_figures(plan, _PACING, None)["days"]
    one, two, three = (day["load"] for day in days)

    # Day 1 rides the 2 km out to Lgotka, day 2 the 2 km back; day 3 ends the trip.
    assert [one["distance_km"], two["distance_km"], three["distance_km"]] == [62.0, 62.0, 60.0]
    assert one["overnight_legs_km"] == 2.0
    assert one["riding_h"] == pytest.approx(3.1)
    assert one["breaks_h"] == pytest.approx(1.0)
    assert one["day_h"] == pytest.approx(4.6)
    assert (one["start"], one["ends_at"]) == ("09:00", "13:36")
    assert (two["start"], two["ends_at"]) == ("10:30", "14:06")

    def hard_limits(limit_h: float):
        limited = plan.model_copy(
            update={"request": plan.request.model_copy(update={"limits": _limits(limit_h)})}
        )
        return _check(validate_plan(limited), "hard_limits_respected")

    assert hard_limits(one["day_h"]).status == "pass"
    failed = hard_limits(one["day_h"] - 0.01)
    assert [v["day"] for v in failed.detail["violations"]] == [1]


def _limits(max_day_duration_h: float):
    return _request(max_day_duration_h=max_day_duration_h).limits


def test_a_rider_line_no_stop_answers_is_named_on_its_day():
    plan = _three_days("Zamek", "Jaskinia", "Somewhere")
    plan = plan.model_copy(
        update={
            "unresolved_stops": [
                UnresolvedStop(
                    candidate_id=candidate_id("mandatory_stops", "Jaskinia"), reason="shut"
                ),
                UnresolvedStop(
                    candidate_id=candidate_id("mandatory_stops", "Somewhere"), reason="not found"
                ),
            ]
        }
    )
    figures = trip_figures(
        plan, _PACING, [_line("Zamek", 12.0), _line("Jaskinia", 95.0), _line("Somewhere")]
    )
    one, two, three = figures["days"]

    assert one["lines"]["answered"] == [
        {"field": "mandatory_stops", "line": "Zamek", "stop": "Zamek"}
    ]
    assert one["lines"]["not_answered"] == []
    assert two["lines"]["not_answered"] == [
        {"field": "mandatory_stops", "line": "Jaskinia", "at_km": 95.0, "reason": "shut"}
    ]
    assert three["lines"] == {"answered": [], "not_answered": []}
    assert [row["line"] for row in figures["lines_on_no_day"]] == ["Somewhere"]


def test_lines_nobody_read_are_unknown_not_none_answered():
    figures = trip_figures(_three_days(), _PACING, None)
    assert figures["lines_on_no_day"] is None
    assert all(day["lines"] is None for day in figures["days"])


def test_a_days_stops_by_kind_and_where_it_ends():
    days = trip_figures(_three_days(), _PACING, [])["days"]

    assert days[0]["stops"] == [
        {"kind": "attraction", "count": 1, "minutes": 40.0},
        {"kind": "food", "count": 1, "minutes": 20.0},
    ]
    assert days[1]["stops"] == []
    assert days[0]["ends"] == {"night": "Lgotka", "at_km": 60.0, "offset_m": 2000.0}
    assert days[2]["ends"] == {"arrival_km": 180.0}


def test_an_unknown_buffer_leaves_the_day_and_its_end_unknown():
    plan = _plan([_day(schedule=None, overnight=None)])
    load = trip_figures(plan, _PACING, None)["days"][0]["load"]
    assert (load["buffer_h"], load["day_h"], load["ends_at"]) == (None, None, None)
    assert load["riding_h"] == pytest.approx(3.0)


def test_one_day_has_its_figures_and_ends_in_an_arrival():
    plan = _plan([_day(schedule=_BUFFER, overnight=None)], request=_request(max_distance_km=90.0))
    report = validate_plan(plan, pacing=_PACING)
    (day,) = report.to_dict()["days"]
    assert day["ends"] == {"arrival_km": 60.0}
    assert day["limits"] == {"max_distance_km": 90.0}
    assert day["lines"] is None
