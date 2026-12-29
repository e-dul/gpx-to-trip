"""`variants` directly: what §4 and §6 decide about a stage variant apart from computing it."""

from __future__ import annotations

from datetime import time

import pytest

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageVariant
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
)
from gpx_to_trip.models.stops import PlannedStop, candidate_id
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.variants import (
    candidate_notes,
    check_buffer,
    check_overnight,
    off_ride_stops_unplaced,
    propose,
    removed_services,
)


def _request(**extra) -> TripRequest:
    return TripRequest(title="t", track="t.gpx", default_start_time=time(9, 0), **extra)


def _day(number: int = 1, **extra) -> DayPlan:
    return DayPlan(day=number, start_km=0.0, end_km=40.0, distance_km=40.0, **extra)


def _variant(variant_id: str, meets: bool = True, days=None, day_count: int = 1) -> StageVariant:
    return StageVariant(
        variant_id=variant_id,
        day_count=day_count,
        days=days or [_day()],
        day_characteristics=[],
        meets_hard_limits=meets,
    )


def _refused(code: str, call, *args, **kwargs) -> Refusal:
    with pytest.raises(Refusal) as refused:
        call(*args, **kwargs)
    assert refused.value.code == code
    return refused.value


def test_a_negative_buffer_and_a_multi_day_pass_without_overnight_are_refused():
    check_buffer(None)
    check_buffer(0.5)
    _refused("buffer_invalid", check_buffer, -0.1)
    discovered = Discovered(places=[], radius_m={"food": 1200.0}, source_ids={})
    check_overnight(_request(days=1), discovered, "places/places-001.json")
    refusal = _refused(
        "overnight_not_searched", check_overnight, _request(days=2), discovered, "p.json"
    )
    assert refusal.detail == {"places": "p.json"}


def test_a_route_without_bins_is_not_staged():
    discovered = Discovered(places=[], radius_m={}, source_ids={})

    refusal = _refused(
        "route_bins_empty",
        propose,
        _request(),
        [],
        discovered,
        [],
        buffer_minutes=None,
        locate=None,
        bins_path="places/route-bins-001.json",
    )
    assert refusal.message.startswith("places/route-bins-001.json holds no bins")


def test_candidate_notes_name_stops_unaccounted_for_and_candidates_of_another_request():
    named = _request(mandatory_stops=["Bardo"])
    document = StopCandidates(
        request_record="input/request-record-v1.json", places="p", window_km=None, candidates=[]
    )

    assert [i.code for i in candidate_notes(None, named, "input/request-record-v2.json")] == [
        "stop_candidates_missing"
    ]
    assert candidate_notes(None, _request(), "r") == []
    assert [i.code for i in candidate_notes(document, named, "input/request-record-v2.json")] == [
        "stop_candidates_stale"
    ]
    assert candidate_notes(document, named, "input/request-record-v1.json") == []


def test_a_removed_service_is_listed_once_with_every_variant_that_holds_it():
    removed = {
        "code": "only_service_removed",
        "severity": "warning",
        "message": "The merge removed the only shop.",
        "detail": {"ref": "node/1", "change": "folded"},
    }
    day = _day(schedule={"placement": {"issues": [removed]}})

    (issue,) = removed_services([_variant("a", days=[day]), _variant("b", days=[day])])

    assert issue.detail["variants"] == ["a", "b"]
    assert issue.message.startswith("Day 1 (a, b): ")


def _stop(line: str, **reading) -> StopCandidate:
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(field="mandatory_stops", line=line, name=line, **reading),
        outcome=PlaceResolution(
            osm_type="node", osm_id=1, category="attraction", at_km=30.0, offset_m=50.0
        ),
    )


def test_a_variant_without_an_off_ride_stops_day_is_named_for_it():
    """With no day count stated, a variant shorter than the reading's day holds the stop on none."""
    walk = _stop("day 3 walk after the ride", kind="attraction", day_part="after_ride", day=3)
    ride = _stop("castle on the way", kind="attraction", day_part="ride")
    variants = [_variant("2d", day_count=2), _variant("3d", day_count=3)]

    (issue,) = off_ride_stops_unplaced(variants, [walk, ride])

    assert issue.code == "off_ride_stop_past_last_day"
    assert issue.severity == "warning"
    assert issue.detail == {
        "field": "mandatory_stops",
        "line": "day 3 walk after the ride",
        "day": 3,
        "variants": ["2d"],
    }
    assert off_ride_stops_unplaced(variants[1:], [walk, ride]) == []


def test_an_off_ride_stop_naming_no_day_is_named_as_held_by_no_variant():
    """A reading stored before readings named the day: placed on none, said so."""
    walk = _stop("walk after the ride", kind="attraction", day_part="after_ride")

    (issue,) = off_ride_stops_unplaced([_variant("1d")], [walk])

    assert (issue.code, issue.severity) == ("off_ride_stop_without_day", "warning")
    assert issue.detail["day_part"] == "after_ride"


def test_a_day_row_quotes_its_durations_and_copies_every_other_figure():
    from gpx_to_trip.variants import day_rows

    rider = PlannedStop(name="Fort", kind="attraction", at_km=12.0, candidate_id="stop-fort")
    schedule = {"riding_time_h": 4.37, "stop_time_h": 1.0, "buffer_h": 0.0, "start_time": "09:00"}
    (row,) = day_rows(_variant("v1", days=[_day(stops=[rider], schedule=schedule)]))

    assert row["riding"] == {"minutes": 262, "text": "4 h 22 min"}
    assert row["stop_time"] == {"minutes": 60, "text": "1 h"}
    assert row["buffer"] == {"minutes": 0, "text": "0 min"}
    assert row["total"] is None  # unknown stays unknown
    assert row["start_time"] == "09:00"
    assert row["stops"][0]["placed_by"] == "rider"


def test_a_day_row_carries_its_issues_and_its_daylight():
    from gpx_to_trip.variants import day_rows

    daylight = {"known": True, "sunrise": "07:30", "sunset": "15:59", "civil_dusk": "16:36"}
    short = {"code": "stop_time_below_effort_floor", "severity": "warning", "message": "Short."}
    shut = {"code": "stop_place_mapped_shut_on_arrival", "severity": "warning", "message": "Shut."}
    schedule = {
        "daylight": daylight,
        "violations": [{**short, "detail": {"shortfall_minutes": 6}}],
        "placement": {"issues": [shut]},
    }
    (row,) = day_rows(_variant("v1", days=[_day(schedule=schedule)]))

    assert row["daylight"] == daylight
    assert row["issues"] == [short, shut]


def test_a_multi_day_pass_whose_overnight_failed_is_refused_as_failed():
    request = TripRequest(title="T", track="t.gpx", default_start_time="09:00", days=2)
    discovered = Discovered(places=[], radius_m={}, source_ids={}, failed=frozenset({"overnight"}))

    refusal = _refused("overnight_not_searched", check_overnight, request, discovered, "p.json")

    assert "query failed" in refusal.message


def test_the_buffer_flag_fills_only_days_with_no_buffer_stated():
    """D-105: refused where the trip states one, or every day of a stated count does."""
    from gpx_to_trip.models.request import TripRequest

    def request(days=None, trip=None, **own):
        return TripRequest(
            title="T",
            track="t.gpx",
            default_start_time="09:00",
            days=days,
            limits={"buffer_minutes": trip},
            day_terms={int(d[1:]): {"limits": {"buffer_minutes": m}} for d, m in own.items()},
        )

    check_buffer(20.0, request(days=2, d2=0.0))
    check_buffer(20.0, request(d1=10.0, d2=10.0))
    _refused("buffer_stated_by_rider", check_buffer, 20.0, request(trip=30.0))
    refusal = _refused(
        "buffer_stated_by_rider", check_buffer, 20.0, request(days=2, d1=10.0, d2=0.0)
    )
    assert refusal.detail["day_buffers"] == {1: 10.0, 2: 0.0}
