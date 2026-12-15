"""`variants` directly: what §4 and §6 decide about a stage variant apart from computing it."""

from __future__ import annotations

from datetime import time

import pytest
from pydantic import ValidationError

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageProposal, StageSelection, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidates
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.variants import (
    break_at,
    candidate_notes,
    check_buffer,
    check_overnight,
    check_selection,
    propose,
    removed_services,
    research_not_merged,
    unapplied,
)


def _request(**extra) -> TripRequest:
    return TripRequest(title="t", track="t.gpx", default_start_time=time(9, 0), **extra)


def _day(number: int = 1, **extra) -> DayPlan:
    return DayPlan(day=number, start_km=0.0, end_km=40.0, distance_km=40.0, **extra)


def _variant(variant_id: str, meets: bool = True, days=None) -> StageVariant:
    return StageVariant(
        variant_id=variant_id,
        day_count=1,
        days=days or [_day()],
        day_characteristics=[],
        meets_hard_limits=meets,
    )


def _proposal(*variants: StageVariant, request: str = "input/request-record-v1.json"):
    return StageProposal(
        request_record=request,
        places="places/places-001.json",
        route_bins="places/route-bins-001.json",
        pacing={},
        day_counts=[1],
        areas=[],
        variants=list(variants),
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


def test_a_selection_names_a_variant_the_proposal_holds_that_breaks_no_hard_limit():
    violation = {"code": "max_distance_exceeded", "severity": "error", "message": "m"}
    breaking = _variant("v2", meets=False, days=[_day(schedule={"violations": [violation]})])
    proposal = _proposal(_variant("v1"), breaking)

    _refused(
        "variant_not_found",
        check_selection,
        proposal,
        StageSelection(variant_id="v9", reason="r"),
        "stages/stages-v1.json",
        None,
    )
    refusal = _refused(
        "variant_breaks_hard_limits",
        check_selection,
        proposal,
        StageSelection(variant_id="v2", reason="r"),
        "stages/stages-v1.json",
        None,
    )
    assert refusal.detail["violations"][0]["day"] == 1
    chosen, issues = check_selection(
        proposal,
        StageSelection(variant_id="v1", reason="r", alternatives={"v7": "gone"}),
        "stages/stages-v1.json",
        "input/request-record-v2.json",
    )
    assert chosen.variant_id == "v1"
    assert [i.code for i in issues] == [
        "alternative_not_in_proposal",
        "stages_stale",
    ]


def test_a_variant_over_a_hard_limit_is_chosen_on_the_riders_words_and_warned_of():
    violation = {"code": "max_distance_exceeded", "severity": "error", "message": "m"}
    breaking = _variant("v2", meets=False, days=[_day(schedule={"violations": [violation]})])
    words = "Keep it, I'll manage."

    chosen, issues = check_selection(
        _proposal(breaking),
        StageSelection(variant_id="v2", reason="r", over_limit_accepted=words),
        "stages/stages-v1.json",
        None,
    )

    assert chosen.variant_id == "v2"
    (issue,) = issues
    assert (issue.code, issue.severity) == ("selection_over_hard_limit", "warning")
    assert issue.detail["words"] == words and issue.detail["violations"][0]["day"] == 1
    with pytest.raises(ValidationError):
        StageSelection(variant_id="v2", reason="r", over_limit_accepted="  ")


def test_an_adjustment_waits_for_its_results_merge_and_its_days_open_plan():
    from gpx_to_trip.models.research import OpenPlan

    merged = "workers/merged-candidates-v1.json"
    assert research_not_merged([], [], set(), None) is None
    late = research_not_merged(["worker-result-research-sights-002.json"], [], set(), merged)
    assert late.code == "research_not_merged"
    assert late.detail["results_not_merged"] == ["worker-result-research-sights-002.json"]
    assert late.detail["merged_candidates"] == "merged-candidates-v1.json"

    # Day 2 still being answered refuses only an adjustment of day 2 (D-109).
    day_2 = [OpenPlan(research_plan=2, day=2, topics=["sights"])]
    assert research_not_merged([], day_2, {1}, merged) is None
    waiting = research_not_merged([], day_2, {1, 2}, merged)
    assert waiting.detail["open"] == [{"research_plan": 2, "day": 2, "topics": ["sights"]}]
    assert "day 2" in waiting.message


def test_a_set_of_adjustments_one_of_which_cannot_apply_is_refused_whole():
    issues = [
        Issue(code="adjustment_break_unknown", severity="error", message="No break d1-x."),
        Issue(code="adjustment_noted", severity="info", message="Fine."),
    ]

    refusal = unapplied(issues)

    assert refusal.code == "adjustment_break_unknown"
    assert refusal.message.startswith("1 adjustment(s) cannot be applied")
    assert len(refusal.detail["issues"]) == 2


def test_a_break_is_found_by_its_id_and_measured_from_where_it_now_stands():
    moved = PlannedStop(
        name="Rynek",
        kind="meal",
        at_km=21.0,
        break_id="d1-meal-2.00h",
        placement=StopPlacement(placed_by="effort", position_at_km=22.5),
    )
    schedule = {
        "stops": [{"break_id": "d1-meal-2.00h", "at_km": 20.0, "kind": "meal"}],
        "placement": {"targets": {"meal": ["food"]}},
    }
    variant = _variant("v1", days=[_day(stops=[moved], schedule=schedule)])

    day, stop, kind, at_km, placement = break_at(variant, "d1-meal-2.00h")

    assert (day.day, stop.name, kind, at_km) == (1, "Rynek", "meal", 22.5)
    assert placement["targets"] == {"meal": ["food"]}
    refusal = _refused("break_not_found", break_at, variant, "d1-rest-9.00h")
    assert "d1-meal-2.00h" in refusal.message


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
