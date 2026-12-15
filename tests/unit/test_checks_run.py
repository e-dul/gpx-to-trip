"""Tests for the checks of a plan against what the run holds."""

from __future__ import annotations

from datetime import date

from helpers.validate_helpers import (
    _check,
    _checks,
    _day,
    _official,
    _plan,
    _request,
    _visit,
)

from gpx_to_trip.models.plan import Plan, UnresolvedStop
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.research import Candidate, ClaimFinding, FailedResearch, WorkerResult
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stop_candidates import (
    AreaResolution,
    DayEndReading,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import PlannedStop, StopPlacement, candidate_id
from gpx_to_trip.types.result import Issue
from gpx_to_trip.validate import validate_plan


def _result(**overrides) -> WorkerResult:
    defaults = {
        "worker": "research-sights",
        "task": "Sights worth the detour",
        "candidates": [Candidate(name="Zamek", osm_type="node", osm_id=11, source_ids=["s2"])],
        "sources": [_official()],
        "retrievals_spent": 4,
    }
    return WorkerResult(**{**defaults, **overrides})


def _candidate(line: str, field: str = "mandatory_stops"):
    return StopCandidate(
        candidate_id=candidate_id(field, line),
        reading=StopReading(field=field, line=line, kind="attraction"),
        outcome=UnresolvedResolution(reason="nothing found"),
    )


def _named_request(mandatory: list[str]) -> TripRequest:
    return _request().model_copy(update={"mandatory_stops": mandatory})


def test_no_worker_result_passed_is_unverifiable_not_a_pass():
    plan = _plan([_day()], sources=[Source(id="s1", title="x")])

    report = validate_plan(plan)
    assert _checks(report)["worker_findings_reach_the_plan"] == "warn"
    assert _check(report, "worker_findings_reach_the_plan").detail["results"] is None


def test_everything_a_worker_recorded_still_visible_passes():
    plan = _plan(
        [_day(date=date(2026, 11, 5), stops=[_visit()], uncertainties=["The tap is unverified."])],
        sources=[Source(id="s1", title="x"), _official()],
    )

    report = validate_plan(
        plan,
        worker_results=[_result(failed_research=[FailedResearch(what="The shop has no page.")])],
    )
    assert _checks(report)["worker_findings_reach_the_plan"] == "pass"


def test_a_conflicting_source_absent_from_the_plan_is_a_dropped_fact():
    plan = _plan([_day()], sources=[Source(id="s1", title="x")])
    conflicted = _result(
        sources=[
            _official(),
            Source(id="s9", title="Undated blog", tier="editorial", status="conflicting"),
        ]
    )

    report = validate_plan(plan, worker_results=[conflicted])
    check = _check(report, "worker_findings_reach_the_plan")
    assert check.status == "warn"
    assert check.detail["conflicting_sources_absent"] == [
        {"source_id": "s9", "worker": "research-sights"}
    ]


def test_unsuccessful_searches_against_a_plan_carrying_nothing_are_a_dropped_fact():
    plan = Plan(
        title="Test trip",
        request=_request(),
        days=[_day()],
        sources=[Source(id="s1", title="x")],
    )

    report = validate_plan(
        plan,
        worker_results=[
            _result(failed_research=[FailedResearch(what="Two searches returned nothing.")])
        ],
    )
    check = _check(report, "worker_findings_reach_the_plan")
    assert check.status == "warn"
    assert check.detail["unsuccessful_searches"] == [
        {"worker": "research-sights", "failed_research": 1}
    ]


def test_a_stop_at_a_researched_place_citing_none_of_the_research_is_a_dropped_fact():
    answered = {"identity": ClaimFinding(status="confirmed", value="as found", source_ids=["s2"])}
    researched = _result(
        candidates=[
            Candidate(
                name="Zamek", osm_type="node", osm_id=11, source_ids=["s2", "s7"], claims=answered
            )
        ]
    )
    at_the_place = StopPlacement(placed_by="decision", place_ref="node/11")

    def plan(stop_sources):
        stop = PlannedStop(
            name="Zamek", at_km=20.0, source_ids=stop_sources, placement=at_the_place
        )
        return _plan(
            [_day(stops=[stop], uncertainties=["Hours unverified."])],
            sources=[Source(id="s1", title="x"), _official()],
        )

    uncited = _check(
        validate_plan(plan(["s1"]), worker_results=[researched]), "worker_findings_reach_the_plan"
    )
    assert uncited.status == "warn"
    assert uncited.detail["researched_stops_uncited"] == [
        {"day": 1, "stop": "Zamek", "ref": "node/11", "missing": ["s2"]}
    ]
    cited = validate_plan(plan(["s1", "s2"]), worker_results=[researched])
    assert _checks(cited)["worker_findings_reach_the_plan"] == "pass"


def test_every_resolved_line_answered_by_a_stop_or_listed_unresolved_passes():
    castle, lunch = _candidate("Zamek Grodno"), _candidate("lunch in Bielawa")
    plan = _plan(
        [_day(stops=[PlannedStop(name="Zamek Grodno", candidate_id=castle.candidate_id)])],
        request=_named_request(["Zamek Grodno", "lunch in Bielawa"]),
        unresolved_stops=[UnresolvedStop(candidate_id=lunch.candidate_id, reason="no town yet")],
    )
    report = validate_plan(plan, stop_candidates=[castle, lunch], superseded=[])
    assert _checks(report)["request_reaches_the_plan"] == "pass"
    assert _checks(report)["plan_inputs_are_current"] == "pass"


def test_a_line_neither_a_stop_nor_unresolved_fails_by_the_riders_words():
    castle = _candidate("Zamek Grodno")
    plan = _plan([_day()], request=_named_request(["Zamek Grodno"]))
    check = _check(validate_plan(plan, stop_candidates=[castle]), "request_reaches_the_plan")
    assert check.status == "fail"
    assert check.detail["candidates_dropped"][0]["line"] == "Zamek Grodno"
    assert "'Zamek Grodno'" in check.message


def test_a_mandatory_stop_never_resolved_fails_and_an_empty_request_passes():
    """No candidates document is an empty list: §3.1 was skipped, not unverified."""
    unread = _check(
        validate_plan(
            _plan([_day()], request=_named_request(["Zamek Grodno"])), stop_candidates=[]
        ),
        "request_reaches_the_plan",
    )
    assert unread.status == "fail"
    assert unread.detail["mandatory_stops_not_resolved"] == ["Zamek Grodno"]

    nothing_asked = validate_plan(_plan([_day()]), stop_candidates=[])
    assert _checks(nothing_asked)["request_reaches_the_plan"] == "pass"


def test_an_id_the_candidates_do_not_hold_fails_and_one_listed_twice_warns():
    castle = _candidate("Zamek Grodno")
    request = _named_request(["Zamek Grodno"])
    invented = _plan(
        [_day(stops=[PlannedStop(name="Somewhere", candidate_id="stop-somewhere-000000")])],
        request=request,
        unresolved_stops=[UnresolvedStop(candidate_id=castle.candidate_id, reason="none")],
    )
    check = _check(validate_plan(invented, stop_candidates=[castle]), "request_reaches_the_plan")
    assert (check.status, check.detail["unknown_candidates"]) == (
        "fail",
        ["stop-somewhere-000000"],
    )

    twice = _plan(
        [_day(stops=[PlannedStop(name="Zamek Grodno", candidate_id=castle.candidate_id)])],
        request=request,
        unresolved_stops=[UnresolvedStop(candidate_id=castle.candidate_id, reason="stale")],
    )
    assert _checks(validate_plan(twice, stop_candidates=[castle]))["request_reaches_the_plan"] == (
        "warn"
    )


def test_unread_candidates_and_derivation_are_unverifiable_not_passing():
    report = validate_plan(_plan([_day()]))
    assert _checks(report)["request_reaches_the_plan"] == "warn"
    assert _checks(report)["plan_inputs_are_current"] == "warn"


def test_a_superseded_input_warns_and_names_its_replacement():
    superseded = [
        {
            "document": "input/request-record-v1.json",
            "superseded_by": "input/request-record-v2.json",
        }
    ]
    check = _check(
        validate_plan(_plan([_day()]), stop_candidates=[], superseded=superseded),
        "plan_inputs_are_current",
    )
    assert check.status == "warn"
    assert "now input/request-record-v2.json" in check.message


def test_a_failed_category_warns_and_an_unread_pass_is_unverifiable():
    """D-28: the pass's own status against the plan built from it."""
    plan = _plan([_day()], sources=[Source(id="s1", title="Regional tourism board")])
    code = "searched_categories_answered"

    failed = _check(validate_plan(plan, failed_categories=["rest"]), code)

    assert (failed.status, failed.detail) == ("warn", {"failed": ["rest"]})
    assert "rest" in failed.message
    assert not validate_plan(plan, failed_categories=["rest"]).failed
    assert _checks(validate_plan(plan, failed_categories=[]))[code] == "pass"
    assert _check(validate_plan(plan), code).detail == {"failed": None}


def _pin(day: int, outcome) -> StopCandidate:
    line = f"Day {day} ends in Szczawnica"
    return StopCandidate(
        candidate_id=candidate_id("locked_decisions", line),
        reading=DayEndReading(field="locked_decisions", line=line, day=day),
        outcome=outcome,
    )


_AREA = AreaResolution(
    matched_on="name",
    area=StageArea(
        area_id="area-km59",
        name="Szczawnica",
        named_by="inside",
        from_km=59.0,
        to_km=61.0,
        night_km=61.0,
        candidates=4,
        isolated=False,
    ),
)


def _two_days(end_km: float) -> Plan:
    return _plan(
        [_day(1, end_km=end_km, distance_km=end_km), _day(2, start_km=end_km, end_km=120.0)]
    )


def _pin_check(plan: Plan, candidates) -> tuple[str, str]:
    check = _check(validate_plan(plan, stop_candidates=candidates), "pins_are_boundaries")
    return check.status, check.message


def test_a_pinned_night_the_plan_ends_its_day_in_is_kept():
    """D-103: the area spans km 59-61; a day ending at km 60 keeps it."""
    assert _pin_check(_two_days(60.0), [_pin(1, _AREA)])[0] == "pass"


def test_a_plan_ending_the_day_elsewhere_does_not_keep_the_pin():
    status, message = _pin_check(_two_days(70.0), [_pin(1, _AREA)])
    assert status == "fail"
    assert "Szczawnica" in message and "km 70" in message


def test_a_pin_of_the_last_day_or_a_day_the_plan_lacks_is_not_kept():
    assert _pin_check(_two_days(60.0), [_pin(2, _AREA)])[0] == "fail"


def test_an_unresolved_pin_warns_and_no_pin_passes():
    unresolved = _pin(1, UnresolvedResolution(reason="not on the route"))
    assert _pin_check(_two_days(60.0), [unresolved])[0] == "warn"
    assert _pin_check(_two_days(60.0), [])[0] == "pass"
    assert _pin_check(_two_days(60.0), None)[0] == "warn"


def _stops_on_days(stops_on: tuple[int, ...]) -> Plan:
    return _plan(
        [
            _day(
                day,
                start_km=60.0 * (day - 1),
                end_km=60.0 * day,
                stops=[PlannedStop(name="Rynek", duration_min=20, at_km=60.0 * day - 30)]
                if day in stops_on
                else [],
            )
            for day in (1, 2)
        ]
    )


def test_a_day_with_stops_and_no_research_plan_warns():
    """D-109: its stops come from discovery alone, and nothing else says so."""
    report = validate_plan(_stops_on_days((1, 2)), unanswered_topics=[], research_days={2})

    check = _check(report, "research_answered")
    assert check.status == "warn"
    assert check.detail == {"unanswered": [], "never_researched": [1]}
    assert check.message.startswith("Day 1 has stops and no research plan")


def test_a_day_without_stops_or_with_its_research_passes():
    assert (
        _checks(validate_plan(_stops_on_days((1,)), unanswered_topics=[], research_days={1}))[
            "research_answered"
        ]
        == "pass"
    )
    assert (
        _checks(validate_plan(_stops_on_days((1, 2)), unanswered_topics=[], research_days={1, 2}))[
            "research_answered"
        ]
        == "pass"
    )


def test_an_unanswered_topic_fails_and_names_the_days_never_researched_beside_it():
    unanswered = [
        Issue(
            code="research_topic_unanswered",
            severity="error",
            message="",
            detail={"topic": "sights", "worker": "research-sights", "research_plan": 1, "day": 2},
        )
    ]
    report = validate_plan(_stops_on_days((1, 2)), unanswered_topics=unanswered, research_days={2})

    check = _check(report, "research_answered")
    assert check.status == "fail"
    assert check.detail["never_researched"] == [1]
    assert "Day 1 has stops and no research plan" in check.message
