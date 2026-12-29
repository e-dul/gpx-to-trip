"""A chosen variant's checks, its breaks and what an adjustment waits for."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stages import StageProposal, StageSelection, StageVariant
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.stage.selected import break_at, check_selection, research_not_merged, unapplied
from gpx_to_trip.types.result import Issue, Refusal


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
