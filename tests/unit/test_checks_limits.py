"""Tests for the checks of a day against the request's limits and preferences."""

from __future__ import annotations

from datetime import time

import pytest
from helpers.validate_helpers import (
    _check,
    _checks,
    _day,
    _plan,
    _request,
)

from gpx_to_trip.models.plan import DayPlan, OvernightArea, Plan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import PlannedStop, StopAlternative, StopSpan
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.validate import validate_plan


def _paced(day: DayPlan, **limits) -> Plan:
    """60 km at the rider's 20 km/h: three hours of riding from 09:00."""
    return _plan([day], request=_request(**limits)).model_copy(
        update={"pacing": TripPacing(speed=SpeedModel(avg_speed_kmh=20.0)).assumptions()}
    )


def test_hard_distance_limit_breach_fails():
    plan = _plan(
        [_day(start_km=0, end_km=120, distance_km=120)],
        request=_request(max_distance_km=90.0),
    )
    report = validate_plan(plan)
    assert report.failed
    assert _checks(report)["hard_limits_respected"] == "fail"


def test_preference_breach_warns_but_does_not_fail():
    plan = _plan(
        [_day(start_km=0, end_km=80, distance_km=80)],
        request=_request(preferred_distance_km=70.0, max_distance_km=90.0),
        sources=[Source(id="s1", title="Regional tourism board")],
    )
    report = validate_plan(plan)
    assert not report.failed
    assert _checks(report)["hard_limits_respected"] == "warn"


def test_a_day_ending_after_the_hard_finish_time_fails():
    """D-74: the finish is a clock time, checked against the whole day from its start."""
    plan = _plan(
        [_day(start_km=0, end_km=85, distance_km=85, ascent_m=600)],
        request=_request(max_finish_time=time(11, 0)),
    )
    report = validate_plan(plan)
    assert _checks(report)["hard_limits_respected"] == "fail"
    (check,) = [c for c in report.checks if c.code == "hard_limits_respected"]
    assert {v["code"] for v in check.detail["violations"]} == {"max_finish_exceeded"}


def test_duration_limit_is_rechecked_from_the_plans_own_numbers():
    """Validation recomputes the budget rather than trusting a stored figure."""
    plan = _plan(
        [
            _day(
                start_km=0,
                end_km=85,
                distance_km=85,
                ascent_m=1200,
                stops=[PlannedStop(name="Long lunch", duration_min=120)],
                schedule={"buffer_h": 1.0},
            )
        ],
        request=_request(max_day_duration_h=7.0),
    )
    report = validate_plan(plan)
    assert _checks(report)["hard_limits_respected"] == "fail"


def test_an_after_ride_activity_is_outside_the_rechecked_day_limit():
    """D-39: the limit bounds the day the rider rides, recomputed from positions."""
    plan = _plan(
        [
            _day(
                start_km=0,
                end_km=85,
                distance_km=85,
                ascent_m=1200,
                stops=[PlannedStop(name="Fortress tour", duration_min=120, at_km=85.0)],
                schedule={"buffer_h": 1.0},
            )
        ],
        request=_request(max_day_duration_h=10.0),
        sources=[Source(id="s1", title="Regional tourism board")],
    )
    report = validate_plan(plan)
    check = _check(report, "hard_limits_respected")
    assert check.status in ("pass", "warn")
    assert check.detail["off_ride_activities"][0]["stop"] == "Fortress tour"
    assert check.detail["off_ride_activities"][0]["position"] == "after_ride"


def test_a_stops_recorded_part_of_the_day_outranks_its_kilometre():
    """D-107: an evening walk inside the night's area, before the day's end km, is off the bike."""

    def walk(**part):
        return PlannedStop(name="Town walk", duration_min=60, at_km=82.0, **part)

    def checked(stop):
        plan = _plan(
            [_day(start_km=0, end_km=85, distance_km=85, stops=[stop], schedule={"buffer_h": 0.5})],
            request=_request(max_day_duration_h=10.0),
        )
        return _check(validate_plan(plan), "hard_limits_respected").detail["off_ride_activities"]

    assert checked(walk()) == []
    (evening,) = checked(walk(day_part="after_ride"))
    assert evening["position"] == "after_ride" and evening["at_km"] == 82.0


def test_an_after_ride_activity_past_the_day_limit_is_reported_not_hidden():
    plan = _plan(
        [
            _day(
                start_km=0,
                end_km=85,
                distance_km=85,
                ascent_m=1200,
                stops=[PlannedStop(name="Fortress tour", duration_min=120, at_km=85.0)],
                schedule={"buffer_h": 1.0},
            )
        ],
        request=_request(max_day_duration_h=8.0),
        sources=[Source(id="s1", title="Regional tourism board")],
    )
    report = validate_plan(plan)
    check = _check(report, "hard_limits_respected")
    assert check.status == "warn"
    codes = {entry["code"] for entry in check.detail["preference_violations"]}
    assert "off_ride_time_passes_the_day_limit" in codes


def test_a_break_inside_the_ride_still_spends_the_day_limit():
    """The same 120 minutes and the same 8 h limit, placed where riding follows."""
    plan = _plan(
        [
            _day(
                start_km=0,
                end_km=85,
                distance_km=85,
                ascent_m=1200,
                stops=[PlannedStop(name="Long lunch", duration_min=120, at_km=40.0)],
                schedule={"buffer_h": 1.0},
            )
        ],
        request=_request(max_day_duration_h=8.0),
    )
    report = validate_plan(plan)
    assert _checks(report)["hard_limits_respected"] == "fail"


def test_an_alternative_is_not_counted_into_the_day():
    """The whole reason alternatives are nested: an hour offered must not inflate a day.

    Sixty minutes of wandering offered beside a forty-minute visit is a choice,
    not a hundred minutes off the bike. The limit here is set so the difference
    decides the check: the day passes with the visit alone and fails once the
    same hour is counted as well, which is what the nesting prevents.
    """

    def area(**overrides: object) -> dict[str, object]:
        return {
            "name": "Swidnica centre",
            "duration_min": 60.0,
            "at_km": 64.0,
            "source_ids": ["s1"],
            "span": StopSpan(
                from_km=63.0,
                to_km=65.0,
                category="attraction",
                count=193,
                per_km=96.5,
                source_ids=["s1"],
            ),
            **overrides,
        }

    visit = PlannedStop(
        name="Kosciol Pokoju",
        duration_min=40.0,
        at_km=64.2,
        source_ids=["s1"],
        alternatives=[StopAlternative(**area())],
    )
    request = _request(max_day_duration_h=6.0)
    spans = {
        "distance_km": 64.7,
        "end_km": 64.7,
        "schedule": {"buffer_h": 0.5},
    }

    offered = validate_plan(_plan([_day(stops=[visit], **spans)], request=request))
    assert _checks(offered)["hard_limits_respected"] == "pass"
    # The alternative's own span is still checked, nested or not.
    assert _checks(offered)["area_stops_name_their_density"] == "pass"

    # The same hour taken as well as the visit, rather than instead of it.
    taken = validate_plan(
        _plan(
            [
                _day(
                    stops=[visit.model_copy(update={"alternatives": []}), PlannedStop(**area())],
                    **spans,
                )
            ],
            request=request,
        )
    )
    assert _checks(taken)["hard_limits_respected"] == "fail"


def test_a_plan_built_on_a_stated_average_is_checked_against_that_average():
    """P4: a day is not rechecked with a model it was never built with.

    85 km with 1200 m of climbing is 6.5 h at the project's own parameters and
    4.25 h at the 20 km/h the rider stated. With a 7 h limit and an hour of
    buffer, the same day fails one way and passes the other, and the rider's
    own figure is an input like the limit itself.
    """
    day = _day(
        start_km=0,
        end_km=85,
        distance_km=85,
        ascent_m=1200,
        schedule={"buffer_h": 1.0},
    )
    plan = _plan([day], request=_request(max_day_duration_h=7.0)).model_copy(
        update={"pacing": TripPacing(speed=SpeedModel(avg_speed_kmh=20.0)).assumptions()}
    )

    report = validate_plan(plan)

    check = _check(report, "hard_limits_respected")
    assert check.status == "pass"
    assert check.detail["speed_models"] == {1: "stated-average-speed"}


def test_a_day_recording_no_model_is_checked_with_the_callers():
    """A plan recording no pacing is checked at the caller's."""
    day = _day(
        start_km=0,
        end_km=85,
        distance_km=85,
        ascent_m=1200,
        schedule={"buffer_h": 1.0},
    )
    plan = _plan([day], request=_request(max_day_duration_h=7.0))

    report = validate_plan(plan)

    check = _check(report, "hard_limits_respected")
    assert check.status == "fail"
    assert check.detail["speed_models"] == {1: "flat-speed-with-ascent-penalty"}


def test_every_day_off_the_preferred_distance_needs_a_reason_the_last_included():
    days = [
        _day(
            1, start_km=0.0, end_km=52.0, distance_km=52.0, boundary_reason="Climbing in km 40-52."
        ),
        _day(2, start_km=52.0, end_km=113.0, distance_km=61.0),  # within one km
        _day(3, start_km=113.0, end_km=148.0, distance_km=35.0, overnight=None),  # the last
    ]
    report = validate_plan(_plan(days, _request(preferred_distance_km=60.0)))

    check = _check(report, "off_preferred_days_give_a_reason")
    assert check.status == "warn"
    assert [d["day"] for d in check.detail["days"]] == [3]
    assert check.detail["days"][0]["off_km"] == -25.0


def test_with_no_preferred_distance_the_reason_check_says_it_does_not_apply():
    report = validate_plan(_plan([_day(1, distance_km=60.0)]))

    check = _check(report, "off_preferred_days_give_a_reason")
    assert check.status == "pass"
    assert "No preferred distance" in check.message


@pytest.mark.parametrize(
    ("limits", "code"),
    [
        ({"max_finish_time": time(13, 5)}, "max_finish_exceeded"),
        ({"max_day_duration_h": 4.05}, "max_duration_exceeded"),
    ],
)
def test_a_stops_detour_counts_in_the_rechecked_day(limits, code):
    """A recorded plan ended 16:47 and was checked as ending 16:39 (D-86)."""
    stop = PlannedStop(name="Fort", at_km=30.0, duration_min=0, detour_min=7.8)
    detoured = _paced(_day(stops=[stop], schedule={"buffer_h": 1.0}), **limits)
    direct = _paced(
        _day(stops=[stop.model_copy(update={"detour_min": None})], schedule={"buffer_h": 1.0}),
        **limits,
    )

    check = _check(validate_plan(detoured), "hard_limits_respected")

    assert check.status == "fail"
    assert [v["code"] for v in check.detail["violations"]] == [code]
    assert _checks(validate_plan(direct))["hard_limits_respected"] == "pass"


@pytest.mark.parametrize("limit", [{"max_finish_time": time(13, 0)}, {"max_day_duration_h": 4.0}])
@pytest.mark.parametrize("schedule", [None, {"buffer_h": None}])
def test_an_unknown_buffer_makes_a_time_limit_unverifiable(limit, schedule):
    """Not zero: a day that fits without its buffer is not a pass (D-74)."""
    check = _check(validate_plan(_paced(_day(schedule=schedule), **limit)), "hard_limits_respected")

    assert check.status == "warn"
    (entry,) = check.detail["unverifiable_limits"]
    assert entry["code"] == "max_day_duration_unverifiable"
    assert check.detail["preference_violations"] == []
    assert "records no buffer" in check.message


@pytest.mark.parametrize("schedule", [None, {"buffer_h": None}])
def test_an_unknown_buffer_makes_a_preferred_finish_unverifiable(schedule):
    """A day ending 15:55 before any buffer read as meeting a 16:00 preference."""
    plan = _paced(_day(schedule=schedule), preferred_finish_time=time(12, 5))

    check = _check(validate_plan(plan), "hard_limits_respected")

    assert check.status == "warn"
    (entry,) = check.detail["unverifiable_limits"]
    assert (entry["code"], entry["severity"]) == ("preferred_finish_unverifiable", "warning")
    assert check.detail["preference_violations"] == []
    assert "1 preference check(s) could not be made" in check.message
    assert "hard limit" not in check.message


def test_a_preferred_finish_passed_without_the_buffer_is_exceeded_not_unknown():
    plan = _paced(_day(schedule=None), preferred_finish_time=time(11, 30))

    check = _check(validate_plan(plan), "hard_limits_respected")

    assert [v["code"] for v in check.detail["preference_violations"]] == [
        "preferred_finish_exceeded"
    ]
    assert check.detail["unverifiable_limits"] == []


def test_a_recorded_buffer_decides_a_preferred_finish():
    plan = _paced(_day(schedule={"buffer_h": 0.0}), preferred_finish_time=time(12, 5))

    assert _checks(validate_plan(plan))["hard_limits_respected"] == "pass"


@pytest.mark.parametrize(("limit_h", "status"), [(5.0, "warn"), (4.7, "fail")])
def test_an_undefined_ascent_is_checked_as_flat_and_warned_of(limit_h, status):
    """D-09: 60 km at 16 km/h and an hour of buffer is 4.75 h, considered flat."""
    plan = _plan(
        [_day(ascent_m=None, schedule={"buffer_h": 1.0})],
        request=_request(max_day_duration_h=limit_h, max_ascent_m=100.0),
    )

    check = _check(validate_plan(plan), "hard_limits_respected")

    assert check.status == status
    assert [entry["code"] for entry in check.detail["considered_flat"]] == ["no_elevation"]
    if status == "warn":
        assert "considered flat" in check.message
        assert check.detail["preference_violations"] == []
        assert check.detail["unverifiable_limits"] == []
        assert "preferences are exceeded" not in check.message


def test_an_unverifiable_limit_is_worded_as_one():
    """It read "Hard limits are respected, but 1 preferences are exceeded"."""
    plan = _plan([_day(schedule=None)], request=_request(max_day_duration_h=9.0))

    check = _check(validate_plan(plan), "hard_limits_respected")

    assert check.status == "warn"
    assert "unknown" in check.message
    assert "Hard limits are respected" not in check.message
    assert "exceeded" not in check.message


def test_a_day_past_the_limit_without_its_buffer_still_fails():
    plan = _paced(_day(schedule=None), max_finish_time=time(11, 30))

    check = _check(validate_plan(plan), "hard_limits_respected")

    assert check.status == "fail"
    assert [v["code"] for v in check.detail["violations"]] == ["max_finish_exceeded"]
    assert check.detail["unverifiable_limits"] == []


def test_a_recorded_buffer_of_none_at_all_is_known():
    plan = _paced(_day(schedule={"buffer_h": 0.0}), max_day_duration_h=4.0)

    assert _checks(validate_plan(plan))["hard_limits_respected"] == "pass"


def test_a_missing_buffer_bounds_nothing_where_no_time_limit_is_set():
    assert _checks(validate_plan(_paced(_day(schedule=None))))["hard_limits_respected"] == "pass"


def test_the_recheck_counts_half_of_each_nights_detour_on_each_day():
    """D-49, D-103: a 2 km offset is ridden out at the end of day 1 and back at
    the start of day 2, so two 79 km days fail a limit of 80.9 and pass 81."""

    def plan(limit: float):
        return _plan(
            [
                _day(
                    1,
                    end_km=79.0,
                    distance_km=79.0,
                    overnight=OvernightArea(area="Szczawnica", offset_m=2000.0),
                ),
                _day(2, start_km=79.0, end_km=158.0, distance_km=79.0, overnight=None),
            ],
            request=_request(max_distance_km=limit),
        )

    failed = _check(validate_plan(plan(80.9)), "hard_limits_respected")
    assert failed.status == "fail"
    assert sorted(v["day"] for v in failed.detail["violations"]) == [1, 2]
    assert failed.detail["violations"][0]["detail"]["actual"] == pytest.approx(81.0)
    assert _check(validate_plan(plan(81.0)), "hard_limits_respected").status == "pass"


def test_a_night_with_no_recorded_offset_leaves_both_its_days_unverifiable():
    """D-49: a detour not known is not a zero one."""
    plan = _plan(
        [
            _day(1, overnight=OvernightArea(area="near Wola Kurowska")),
            _day(2, start_km=60.0, end_km=120.0, overnight=None),
        ]
    )
    check = _check(validate_plan(plan), "hard_limits_respected")
    assert check.status == "warn"
    entries = check.detail["unverifiable_limits"]
    assert [(e["day"], e["code"]) for e in entries] == [
        (1, "overnight_detour_unverifiable"),
        (2, "overnight_detour_unverifiable"),
    ]
    assert "near Wola Kurowska" in check.message
    assert check.message.startswith("2 hard limit check(s)")


def test_the_last_days_overnight_is_no_detour():
    """The trip ends at its last kilometre: no ride out is counted after it."""
    plan = _plan(
        [_day(1, overnight=OvernightArea(area="Home"))],
        request=_request(max_distance_km=60.0),
    )
    assert _check(validate_plan(plan), "hard_limits_respected").status == "pass"
