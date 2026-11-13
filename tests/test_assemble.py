"""Building a day from the documents a run already holds.

The point of these tests is the fault class hand-assembly left open: a day
whose figures came from one evaluation and whose stops came from another
agrees with itself afterwards, so no later check can see it.
"""

from __future__ import annotations

import datetime as dt

import pytest

from gpx_to_trip.assemble import STOP_TIME_TOLERANCE_MIN, assemble_day, schedule_payload
from gpx_to_trip.models import DayJudgement, OvernightArea


def _schedule(**overrides) -> dict:
    """An evaluate-day payload with three derived stops over one hour each."""
    schedule = {
        "day": 1,
        "start_time": "09:00",
        "distance_km": 60.0,
        "ascent_m": 300.0,
        "riding_time_h": 4.0,
        "stop_time_h": 1.0,
        "buffer_h": 0.5,
        "total_time_h": 5.5,
        "finish_time": "14:30",
        "span": {"requested_from_km": 0.0, "requested_to_km": 60.0},
        "stops": [
            {
                "kind": "rest",
                "name": "Rest stop",
                "duration_min": 20.0,
                "at_km": 16.0,
                "after_h": 1.0,
                "derived": True,
            },
            {
                "kind": "meal",
                "name": "Meal stop",
                "duration_min": 30.0,
                "at_km": 32.0,
                "after_h": 2.0,
                "derived": True,
            },
            {
                "kind": "rest",
                "name": "Second rest",
                "duration_min": 10.0,
                "at_km": 48.0,
                "after_h": 3.0,
                "derived": True,
            },
        ],
    }
    schedule.update(overrides)
    return schedule


def test_every_figure_comes_from_the_schedule():
    built = assemble_day(_schedule())

    assert built.day.day == 1
    assert built.day.start_time == dt.time(9, 0)
    assert built.day.distance_km == 60.0
    assert built.day.ascent_m == 300.0
    assert built.day.start_km == 0.0
    assert built.day.end_km == 60.0
    assert built.day.schedule == _schedule()
    assert [stop.duration_min for stop in built.day.stops] == [20.0, 30.0, 10.0]
    assert not [issue for issue in built.issues if issue.severity != "info"]


def test_a_stop_list_the_schedule_does_not_cover_is_an_error():
    """The fault hand-assembly had no equivalent of: two documents stitched."""
    schedule = _schedule()
    without_the_meal = {"stops": [stop for stop in schedule["stops"] if stop["kind"] != "meal"]}

    built = assemble_day(schedule, [without_the_meal])

    issue = next(i for i in built.issues if i.code == "stop_time_disagrees_with_schedule")
    assert issue.severity == "error"
    assert issue.detail["stop_minutes"] == 30.0
    assert issue.detail["schedule_stop_minutes"] == 60.0
    assert issue.detail["difference_min"] == -30.0


def test_rounding_between_hours_and_minutes_is_not_a_disagreement():
    schedule = _schedule(stop_time_h=1.0 + (STOP_TIME_TOLERANCE_MIN / 2) / 60.0)

    built = assemble_day(schedule)

    assert "stop_time_disagrees_with_schedule" not in {i.code for i in built.issues}


def test_stops_from_several_documents_are_ordered_along_the_route():
    """An area decided on afterwards arrives as its own file, never edited in."""
    schedule = _schedule(stop_time_h=1.5)
    visit = {
        "stops": [
            {"kind": "attraction", "name": "Church", "duration_min": 30.0, "at_km": 24.0},
        ]
    }

    built = assemble_day(schedule, [schedule, visit])

    assert [stop.name for stop in built.day.stops] == [
        "Rest stop",
        "Church",
        "Meal stop",
        "Second rest",
    ]
    assert "stop_time_disagrees_with_schedule" not in {i.code for i in built.issues}


def test_a_dropped_schedule_field_is_reported_rather_than_dropped_quietly():
    built = assemble_day(_schedule())

    issue = next(i for i in built.issues if i.code == "stop_fields_dropped")
    assert issue.severity == "info"
    assert built.dropped_fields == {
        "Rest stop": ["after_h"],
        "Meal stop": ["after_h"],
        "Second rest": ["after_h"],
    }


def test_the_criterion_is_dropped_as_a_field_and_kept_in_the_note():
    """A plan's stop carries why it is there as prose; the figures stay put."""
    schedule = _schedule()
    schedule["stops"][0]["criterion"] = {"rule": "riding-time mark", "mark_h": 1.0}
    schedule["stops"][0]["notes"] = "Placed at the 1.0 h riding mark. Derived from the rule."

    built = assemble_day(schedule)

    assert built.dropped_fields["Rest stop"] == ["after_h", "criterion"]
    assert built.day.stops[0].notes is not None
    assert built.day.stops[0].notes.startswith("Placed at the 1.0 h riding mark")


def test_the_judgement_is_carried_and_nothing_else_is_invented():
    judgement = DayJudgement(
        date=dt.date(2026, 5, 1),
        assumptions=["Riding time is modelled, not measured."],
        uncertainties=["No water was established after km 20."],
        overnight=OvernightArea(area="Swidnica area", source_ids=["s1"]),
        provisional=True,
    )

    built = assemble_day(_schedule(), judgement=judgement)

    assert built.day.date == dt.date(2026, 5, 1)
    assert built.day.assumptions == ["Riding time is modelled, not measured."]
    assert built.day.uncertainties == ["No water was established after km 20."]
    assert built.day.overnight is not None
    assert built.day.overnight.area == "Swidnica area"
    assert built.day.provisional is True


def test_a_day_without_a_span_is_refused_rather_than_started_at_zero():
    """Unknown stays unknown (D-04): zero is a position nothing supplied."""
    schedule = _schedule()
    del schedule["span"]

    with pytest.raises(ValueError, match="start and end"):
        assemble_day(schedule)


def test_a_span_given_on_the_command_line_stands_in_for_a_missing_one():
    schedule = _schedule()
    del schedule["span"]

    built = assemble_day(schedule, start_km=10.0, end_km=70.0)

    assert (built.day.start_km, built.day.end_km) == (10.0, 70.0)


def test_a_distance_that_does_not_match_the_span_is_reported():
    built = assemble_day(_schedule(span={"requested_from_km": 0.0, "requested_to_km": 45.0}))

    issue = next(i for i in built.issues if i.code == "distance_disagrees_with_span")
    assert issue.severity == "warning"
    assert issue.detail["span_km"] == 45.0
    assert issue.detail["distance_km"] == 60.0


def test_a_stop_the_day_never_reaches_is_an_error():
    schedule = _schedule()
    schedule["stops"][0]["at_km"] = 95.0

    built = assemble_day(schedule)

    issue = next(i for i in built.issues if i.code == "stop_outside_the_day")
    assert issue.severity == "error"
    assert issue.detail["stops"] == [{"stop": "Rest stop", "at_km": 95.0}]


def test_a_day_that_ends_before_it_starts_is_an_error():
    built = assemble_day(
        _schedule(span={"requested_from_km": 60.0, "requested_to_km": 0.0}, distance_km=60.0)
    )

    assert "day_ends_before_it_starts" in {i.code for i in built.issues}


def test_a_schedule_without_a_day_number_is_refused():
    schedule = _schedule()
    del schedule["day"]

    with pytest.raises(ValueError, match="day number"):
        assemble_day(schedule)


def test_a_schedule_without_a_distance_is_refused():
    schedule = _schedule()
    del schedule["distance_km"]

    with pytest.raises(ValueError, match="distance"):
        assemble_day(schedule)


def test_either_the_envelope_or_its_data_is_accepted():
    """Both are things a caller has in hand: a saved response and an artifact."""
    payload = _schedule()

    assert schedule_payload({"command": "evaluate-day", "data": payload}) == payload
    assert schedule_payload(payload) == payload


def test_a_stop_s_placement_reaches_the_plan():
    """The figures the choice was made on are what a reader of the plan gets (D-40)."""
    schedule = _schedule()
    schedule["stops"][0]["placement"] = {
        "placed_by": "rule",
        "position_at_km": 16.0,
        "reach_budget_m": 1000.0,
        "reach_cost_m": 240.0,
        "within_budget": True,
        "weighted_cost_m": 160.0,
        "weight": {"value": 1.5, "components": ["named", "researched"]},
        "researched": True,
        "candidates_in_reach": 3,
    }

    built = assemble_day(schedule)

    placement = built.day.stops[0].placement
    assert placement is not None
    assert placement.weighted_cost_m == pytest.approx(160.0)
    assert placement.weight is not None
    assert placement.weight.components == ["named", "researched"]
    assert "placement" not in built.dropped_fields.get("Rest stop", [])


def test_a_decided_stop_s_osm_reference_does_not_reach_the_plan():
    """It is the join a placement was made on, not a source the plan cites."""
    schedule = _schedule()
    schedule["stops"][0]["osm_type"] = "way"
    schedule["stops"][0]["osm_id"] = 257204676

    built = assemble_day(schedule)

    assert {"osm_id", "osm_type"} <= set(built.dropped_fields["Rest stop"])
    assert "osm-way-257204676" not in built.day.stops[0].source_ids


# --- a judgement over a variant's day (slice 7e task 10) ---------------------------


def test_a_judgement_over_a_variant_day_adds_and_never_clears_what_the_variant_said():
    from gpx_to_trip.assemble import judge_variant_day
    from gpx_to_trip.models import DayPlan

    day = DayPlan(
        day=1,
        start_km=0.0,
        end_km=52.0,
        distance_km=52.0,
        overnight=OvernightArea(area="km 51-52", at_km=52.0),
        uncertainties=["mandatory_stops line 'Bardo' is unresolved."],
        provisional=True,
        schedule={"buffer_h": 0.75},
    )
    judgement = DayJudgement(
        overnight=OvernightArea(area="Bardo area", at_km=52.0),
        boundary_reason="The climbing in km 40-52 pays for a short day.",
        uncertainties=["Whether the bridge at km 30 is open."],
        provisional=False,
    )

    judged = judge_variant_day(day, judgement)

    assert judged.overnight.area == "Bardo area"
    assert judged.boundary_reason.startswith("The climbing")
    assert judged.uncertainties == [*day.uncertainties, "Whether the bridge at km 30 is open."]
    assert judged.provisional is True  # the unresolved line still stands
    assert (judged.distance_km, judged.schedule) == (52.0, {"buffer_h": 0.75})
    assert judge_variant_day(day, None) is day
