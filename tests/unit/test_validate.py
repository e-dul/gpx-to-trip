"""Tests for deterministic plan validation."""

from __future__ import annotations

from datetime import date, datetime, time

import pytest

from gpx_to_trip.models import (
    Candidate,
    ClaimFinding,
    DailyLimits,
    DayPlan,
    FailedResearch,
    NearestCandidate,
    OvernightArea,
    Plan,
    PlannedStop,
    Source,
    StopAlternative,
    StopCandidate,
    StopHours,
    StopPlacement,
    StopReading,
    StopSearch,
    StopSpan,
    TripRequest,
    UnresolvedResolution,
    UnresolvedStop,
    WorkerResult,
    candidate_id,
)
from gpx_to_trip.pacing import SpeedModel, TripPacing
from gpx_to_trip.validate import validate_plan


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
        "overnight": OvernightArea(area="Nowy Sacz area", source_ids=["s1"]),
    }
    return DayPlan(**{**defaults, **overrides})


def _checks(report) -> dict[str, str]:
    return {check.code: check.status for check in report.checks}


def _check(report, code: str):
    """The one check with ``code``, for assertions on its detail."""
    return next(check for check in report.checks if check.code == code)


def test_a_sound_plan_passes():
    plan = _plan([_day()], sources=[Source(id="s1", title="Regional tourism board")])
    report = validate_plan(plan)
    assert report.status in ("pass", "warn")
    assert _checks(report)["explicit_start_times"] == "pass"
    assert _checks(report)["hard_limits_respected"] == "pass"
    assert not report.failed


def test_empty_plan_fails():
    report = validate_plan(_plan([]))
    assert report.failed
    assert _checks(report)["has_days"] == "fail"


def test_duplicate_day_numbers_fail():
    report = validate_plan(_plan([_day(1), _day(1)]))
    assert _checks(report)["has_days"] == "fail"


def test_chained_days_pass_as_one_journey():
    plan = _plan([_day(1), _day(2, start_km=60.0, end_km=120.0)])
    check = _check(validate_plan(plan), "trip_is_continuous")
    assert check.status == "pass"
    assert check.detail["covered_km"] == 120.0


def test_a_gap_between_days_fails():
    """R-01: a stretch of the supplied track in no day at all means route is lost."""
    plan = _plan([_day(1), _day(2, start_km=75.0, end_km=135.0)])
    report = validate_plan(plan)
    check = _check(report, "trip_is_continuous")
    assert report.failed
    assert check.status == "fail"
    assert check.detail["breaks"][0]["reason"] == "gap"
    assert check.detail["breaks"][0]["size_km"] == 15.0


def test_overlapping_days_fail():
    plan = _plan([_day(1), _day(2, start_km=50.0, end_km=110.0)])
    check = _check(validate_plan(plan), "trip_is_continuous")
    assert check.status == "fail"
    assert check.detail["breaks"][0]["reason"] == "overlap"


def test_snapped_boundaries_are_not_treated_as_a_gap():
    """Day boundaries snap to recorded track points (D-07), so they never line up exactly."""
    plan = _plan([_day(1), _day(2, start_km=60.2, end_km=120.2)])
    assert _check(validate_plan(plan), "trip_is_continuous").status == "pass"


def test_a_missing_day_number_fails():
    plan = _plan([_day(1), _day(3, start_km=60.0, end_km=120.0)])
    assert _check(validate_plan(plan), "trip_is_continuous").status == "fail"


def test_days_given_out_of_order_still_chain():
    """The check reads the day numbers, not the order they happen to be stored in."""
    plan = _plan([_day(2, start_km=60.0, end_km=120.0), _day(1)])
    assert _check(validate_plan(plan), "trip_is_continuous").status == "pass"


def test_a_trip_not_starting_at_the_route_start_warns():
    plan = _plan([_day(1, start_km=20.0, end_km=80.0)])
    check = _check(validate_plan(plan), "trip_is_continuous")
    assert check.status == "warn"
    assert check.detail["first_day_starts_at_km"] == 20.0


def test_per_day_checks_alone_do_not_catch_a_broken_trip():
    """Every day is internally sound here; only the whole-trip check sees the problem."""
    plan = _plan([_day(1), _day(2, start_km=100.0, end_km=160.0)])
    checks = _checks(validate_plan(plan))
    assert checks["distances_consistent"] == "pass"
    assert checks["hard_limits_respected"] == "pass"
    assert checks["trip_is_continuous"] == "fail"


def test_missing_start_time_fails():
    """Procedure requires every riding day to have an explicit start time."""
    report = validate_plan(_plan([_day(start_time=None)]))
    assert report.failed
    assert _checks(report)["explicit_start_times"] == "fail"


def test_missing_start_time_names_the_day():
    report = validate_plan(_plan([_day(1), _day(2, start_time=None)]))
    check = next(c for c in report.checks if c.code == "explicit_start_times")
    assert check.detail["days"] == [2]


def test_inconsistent_distance_fails():
    report = validate_plan(_plan([_day(start_km=0, end_km=60, distance_km=95)]))
    assert _checks(report)["distances_consistent"] == "fail"


def test_reversed_day_span_fails():
    report = validate_plan(_plan([_day(start_km=60, end_km=0, distance_km=60)]))
    assert _checks(report)["distances_consistent"] == "fail"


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


def test_accommodation_offer_in_overnight_area_fails():
    """Overnight suggestions must stay area-based."""
    plan = _plan(
        [_day(overnight=OvernightArea(area="Hotel Krakowiak", source_ids=["s1"]))],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert report.failed
    assert _checks(report)["overnight_is_area"] == "fail"


def test_availability_wording_in_rationale_fails():
    plan = _plan(
        [
            _day(
                overnight=OvernightArea(
                    area="Nowy Sacz area",
                    rationale="Several rooms available per night",
                    source_ids=["s1"],
                )
            )
        ],
        sources=[Source(id="s1", title="x")],
    )
    assert _checks(validate_plan(plan))["overnight_is_area"] == "fail"


def test_some_days_without_an_overnight_area_warns():
    plan = _plan(
        [_day(1), _day(2, overnight=None)],
        sources=[Source(id="s1", title="x")],
    )
    assert _checks(validate_plan(plan))["overnight_is_area"] == "warn"


def test_unsourced_researched_stop_warns():
    plan = _plan(
        [_day(stops=[PlannedStop(name="Castle", kind="attraction")])],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert _checks(report)["claims_have_sources"] == "warn"
    assert not report.failed


@pytest.mark.parametrize("where", ["alternative", "backup"])
def test_an_alternatives_or_a_backups_citation_must_resolve_too(where):
    """Two recorded plans carried 28 and 27 ids this check never read."""
    backup = NearestCandidate(
        category="food", at_km=20.0, delta_km=0.0, offset_m=50.0, osm_type="node", osm_id=1
    )
    alternative = StopAlternative(name="Bar", kind="meal", duration_min=30, at_km=20.0)
    cite = {"source_ids": ["osm-food-1"]}
    stop = PlannedStop(
        name="Lake",
        kind="meal",
        alternatives=[alternative.model_copy(update=cite)] if where == "alternative" else [],
    )
    stretch = {
        "from_km": 0.0,
        "to_km": 60.0,
        "found": 1,
        "places": [backup.model_copy(update=cite)],
    }
    day = _day(stops=[stop], backups=[stretch] if where == "backup" else None)
    known = [Source(id="s1", title="x")]

    assert _checks(validate_plan(_plan([day], sources=known)))["source_ids_resolve"] == "fail"
    held = [*known, Source(id="osm-food-1", title="food")]
    assert _checks(validate_plan(_plan([day], sources=held)))["source_ids_resolve"] == "pass"


def test_dangling_source_reference_fails():
    """A citation pointing at nothing is worse than no citation."""
    plan = _plan(
        [_day(stops=[PlannedStop(name="Castle", kind="attraction", source_ids=["missing"])])],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert report.failed
    assert _checks(report)["source_ids_resolve"] == "fail"


def test_derived_source_without_its_original_warns():
    """A restatement that names no original would be counted as a second source."""
    plan = _plan(
        [_day()],
        sources=[
            Source(id="s1", title="Trip report", tier="editorial"),
            Source(id="s2", title="Overview repeating it", tier="derived"),
        ],
    )
    report = validate_plan(plan)
    check = _check(report, "derived_sources_name_their_original")
    assert check.status == "warn"
    assert check.detail["derived_without_original"] == [
        {"source_id": "s2", "title": "Overview repeating it"}
    ]
    assert not report.failed


def test_derived_source_naming_its_original_passes():
    plan = _plan(
        [_day()],
        sources=[
            Source(id="s1", title="Trip report", tier="editorial"),
            Source(id="s2", title="Overview repeating it", tier="derived", original_id="s1"),
        ],
    )
    assert _checks(validate_plan(plan))["derived_sources_name_their_original"] == "pass"


def test_original_id_that_does_not_resolve_warns():
    plan = _plan(
        [_day()],
        sources=[Source(id="s1", title="Overview", tier="derived", original_id="missing")],
    )
    check = _check(validate_plan(plan), "derived_sources_name_their_original")
    assert check.status == "warn"
    assert check.detail["original_does_not_resolve"] == [
        {"source_id": "s1", "original_id": "missing"}
    ]


def test_source_restating_itself_warns():
    plan = _plan(
        [_day()],
        sources=[Source(id="s1", title="Overview", tier="derived", original_id="s1")],
    )
    check = _check(validate_plan(plan), "derived_sources_name_their_original")
    assert check.status == "warn"
    assert check.detail["original_does_not_resolve"] == [{"source_id": "s1", "original_id": "s1"}]


def test_original_id_on_a_non_derived_source_warns():
    """An original on an official record means one of the two fields is wrong."""
    plan = _plan(
        [_day()],
        sources=[
            Source(id="s1", title="Operator notice", tier="official"),
            Source(id="s2", title="Museum page", tier="official", original_id="s1"),
        ],
    )
    check = _check(validate_plan(plan), "derived_sources_name_their_original")
    assert check.status == "warn"
    assert check.detail["original_on_non_derived_source"] == [
        {"source_id": "s2", "tier": "official"}
    ]


def test_sources_of_unknown_tier_do_not_warn():
    """An unstated tier is reported as unknown elsewhere, not failed here."""
    plan = _plan([_day()], sources=[Source(id="s1", title="x")])
    assert _checks(validate_plan(plan))["derived_sources_name_their_original"] == "pass"


def test_plan_recording_no_uncertainty_at_all_warns():
    plan = Plan(
        title="t",
        request=_request(),
        days=[_day()],
        sources=[Source(id="s1", title="x")],
    )
    assert _checks(validate_plan(plan))["uncertainty_visible"] == "warn"


def test_report_is_json_serialisable():
    import json

    plan = _plan([_day()], sources=[Source(id="s1", title="x")])
    data = validate_plan(plan).to_dict()
    json.dumps(data)
    assert "checks" in data


def test_report_issues_exclude_passing_checks():
    """Passing checks belong in the report, not in what needs attention."""
    plan = _plan([_day(start_time=None)], sources=[Source(id="s1", title="x")])
    report = validate_plan(plan)

    issue_codes = {issue.code for issue in report.issues()}
    assert "explicit_start_times" in issue_codes
    assert "has_days" not in issue_codes
    assert len(report.issues()) < len(report.checks)


def test_report_issue_severities_map_from_check_status():
    plan = _plan([_day(start_time=None)], sources=[Source(id="s1", title="x")])
    by_code = {issue.code: issue for issue in validate_plan(plan).issues()}
    assert by_code["explicit_start_times"].severity == "error"


def test_a_derived_stop_needs_no_source():
    """A rule placed it; there is no source to cite and none may be invented."""
    plan = _plan(
        [
            _day(
                stops=[
                    PlannedStop(
                        name="Rest stop",
                        kind="rest",
                        duration_min=25.0,
                        at_km=11.0,
                        derived=True,
                    )
                ]
            )
        ],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert _checks(report)["claims_have_sources"] == "pass"
    assert not report.failed


def test_a_researched_stop_still_needs_a_source():
    """The exemption is for derived stops only, not for the kind of stop."""
    plan = _plan(
        [_day(stops=[PlannedStop(name="Cafe", kind="meal")])],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert _checks(report)["claims_have_sources"] == "warn"


def test_a_derived_stop_matched_to_a_place_is_checked_like_any_other():
    """Once research backs it, the exemption no longer applies."""
    plan = _plan(
        [
            _day(
                stops=[
                    PlannedStop(
                        name="Cafe at the pass",
                        kind="meal",
                        at_km=22.0,
                        derived=True,
                        source_ids=["s1"],
                    )
                ]
            )
        ],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert _checks(report)["claims_have_sources"] == "pass"
    assert _checks(report)["source_ids_resolve"] == "pass"


def test_a_provisional_day_must_say_what_blocks_it():
    plan = _plan([_day(provisional=True)], sources=[Source(id="s1", title="x")])
    report = validate_plan(plan)
    check = _check(report, "provisional_days_name_their_blocker")
    assert check.status == "warn"
    assert check.detail == {"days": [1]}


def test_a_provisional_day_that_names_its_blocker_passes():
    plan = _plan(
        [_day(provisional=True, uncertainties=["No overnight area researched for this day."])],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    assert _checks(report)["provisional_days_name_their_blocker"] == "pass"
    assert not report.failed


def test_a_day_with_a_benign_caveat_is_not_inferred_provisional():
    """Not every recorded uncertainty makes a day unfinished."""
    plan = _plan(
        [_day(uncertainties=["Exceeds the distance preference by 4 km."])],
        sources=[Source(id="s1", title="x")],
    )
    report = validate_plan(plan)
    check = _check(report, "provisional_days_name_their_blocker")
    assert check.status == "pass"
    assert "No day is marked provisional" in check.message


def test_a_provisional_day_does_not_fail_the_plan():
    """Provisional is a state of the work, not a broken plan."""
    plan = _plan(
        [_day(provisional=True, uncertainties=["Research incomplete."])],
        sources=[Source(id="s1", title="x")],
    )
    assert not validate_plan(plan).failed


# --- stops that are places, or say why not ----------------------------------


def test_a_rule_placed_stop_with_no_search_is_warned_about():
    """The failure D-25 exists to remove: silence where something was found."""
    report = validate_plan(
        _plan([_day(stops=[PlannedStop(name="Rest stop", derived=True, at_km=10.9)])])
    )

    assert _checks(report)["derived_stops_report_their_search"] == "warn"
    assert _check(report, "derived_stops_report_their_search").detail["stops"] == [
        {"day": 1, "stop": "Rest stop", "at_km": 10.9}
    ]


def test_a_rule_placed_stop_that_records_its_search_passes():
    """A stretch with nothing in reach is a correct outcome, not a fault."""
    report = validate_plan(
        _plan(
            [
                _day(
                    stops=[
                        PlannedStop(
                            name="Rest stop",
                            derived=True,
                            at_km=36.3,
                            search=StopSearch(
                                categories=["food", "supplies"],
                                not_searched=["rest"],
                                radius_m={"food": 1200.0, "supplies": 1500.0},
                                nearest=[
                                    NearestCandidate(
                                        category="food",
                                        name="Siesta",
                                        at_km=38.2,
                                        delta_km=1.896,
                                        offset_m=964.0,
                                        osm_type="node",
                                        osm_id=1,
                                    )
                                ],
                            ),
                        )
                    ]
                )
            ]
        )
    )

    assert _checks(report)["derived_stops_report_their_search"] == "pass"


def test_an_area_stop_without_its_density_fails():
    """Prose puts the figures past every check, which is why they are fields."""
    report = validate_plan(
        _plan(
            [
                _day(
                    stops=[
                        PlannedStop(
                            name="Swidnica centre",
                            duration_min=60.0,
                            at_km=64.0,
                            span=StopSpan(
                                from_km=63.0,
                                to_km=65.0,
                                category="attraction",
                                count=0,
                                per_km=0.0,
                            ),
                        )
                    ]
                )
            ]
        )
    )

    check = _check(report, "area_stops_name_their_density")
    assert check.status == "fail"
    assert set(check.detail["stops"][0]["missing"]) == {"count", "source_ids"}


def test_an_area_stop_that_states_its_measured_density_passes():
    report = validate_plan(
        _plan(
            [
                _day(
                    stops=[
                        PlannedStop(
                            name="Swidnica centre",
                            duration_min=60.0,
                            at_km=64.0,
                            source_ids=["s1"],
                            span=StopSpan(
                                from_km=63.0,
                                to_km=65.0,
                                category="attraction",
                                count=193,
                                per_km=96.5,
                                per_km2=19.3,
                                source_ids=["s1"],
                            ),
                        )
                    ]
                )
            ]
        )
    )

    assert _checks(report)["area_stops_name_their_density"] == "pass"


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


# --- claims_verified_or_leads ------------------------------------------------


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


def test_a_claim_verified_for_the_ride_date_passes():
    plan = _plan(
        [_day(date=date(2026, 11, 5), stops=[_visit()])],
        sources=[Source(id="s1", title="Regional tourism board"), _official()],
    )

    assert _checks(validate_plan(plan))["claims_verified_or_leads"] == "pass"


def test_a_claim_resting_only_on_the_discovery_query_is_a_lead():
    """Handing a worker an opening time invites it back as established fact."""
    plan = _plan(
        [_day(date=date(2026, 11, 5), stops=[_visit(source_ids=["osm-attraction-1"])])],
        sources=[
            Source(id="s1", title="Regional tourism board"),
            Source(
                id="osm-attraction-1",
                title="Overpass query",
                tier="crowd_sourced",
                retrieved_at=datetime(2026, 11, 1, 12, 0),
            ),
        ],
    )

    report = validate_plan(plan)
    # A lead is the normal state of research and the report marks it (D-29):
    # it passes, named in the detail, rather than warning every run.
    assert _checks(report)["claims_verified_or_leads"] == "pass"
    lead = _check(report, "claims_verified_or_leads").detail["leads"][0]
    assert lead["name"] == "Zamek"
    assert lead["tiers"] == ["crowd_sourced"]
    assert (
        "1 researched entries rest on leads" in _check(report, "claims_verified_or_leads").message
    )


def test_an_official_source_for_another_season_does_not_verify_the_ride_date():
    plan = _plan(
        [_day(date=date(2026, 11, 5), stops=[_visit()])],
        sources=[
            Source(id="s1", title="Regional tourism board"),
            _official(applies_to="2026-04-01 to 2026-09-30"),
        ],
    )

    report = validate_plan(plan)
    assert _checks(report)["claims_verified_or_leads"] == "pass"
    assert _check(report, "claims_verified_or_leads").detail["leads"][0]["date"] == "2026-11-05"


@pytest.mark.parametrize("status", ["inconclusive", "conflicting", "superseded"])
def test_an_official_source_that_did_not_establish_the_claim_is_a_lead(status):
    """A recorded run: an inconclusive menu page passed as verified.

    Its applies_to was a sentence saying it does not cover the date, and the
    date inside that sentence was read as the period.
    """
    plan = _plan(
        [_day(date=date(2026, 11, 5), stops=[_visit()])],
        sources=[
            Source(id="s1", title="Regional tourism board"),
            _official(
                status=status,
                applies_to="Undated menu page; it does not cover 2026-11-05 for opening",
            ),
        ],
    )

    detail = _check(validate_plan(plan), "claims_verified_or_leads").detail
    assert detail["leads"][0]["name"] == "Zamek"


def test_a_period_that_cannot_be_tested_is_reported_as_untestable():
    """An unparsed period says nothing either way, and neither does this check."""
    plan = _plan(
        [_day(date=date(2026, 11, 5), stops=[_visit()])],
        sources=[Source(id="s1", title="Regional tourism board"), _official(applies_to="winter")],
    )

    report = validate_plan(plan)
    assert _checks(report)["claims_verified_or_leads"] == "warn"
    detail = _check(report, "claims_verified_or_leads").detail
    assert detail["leads"] == []
    assert detail["period_untestable"][0]["name"] == "Zamek"


def test_a_riders_line_resolved_to_a_position_needs_no_source():
    """Run `20261118T172107Z`: the Bardo and Swidnica walks warned for citing nothing.

    A position names no place, so it has nothing to cite and makes no dated
    claim; a line resolved to a place is still checked (D-29).
    """
    walk = PlannedStop(
        name="30min in Bardo to see the Town",
        kind="attraction",
        at_km=0.0,
        candidate_id="stop-walk",
        resolution="position",
    )
    cafe = PlannedStop(name="Cafe", kind="meal", candidate_id="stop-cafe", resolution="place")
    plan = _plan([_day(date=date(2026, 11, 5), stops=[walk])], sources=[Source(id="s1", title="x")])
    report = validate_plan(plan)
    assert _checks(report)["claims_have_sources"] == "pass"
    assert _checks(report)["claims_verified_or_leads"] == "pass"

    plan = _plan([_day(stops=[walk, cafe])], sources=[Source(id="s1", title="x")])
    entries = _check(validate_plan(plan), "claims_have_sources").detail["entries"]
    assert [e["name"] for e in entries] == ["Cafe"]


def test_a_day_with_no_date_cannot_verify_its_claims():
    plan = _plan([_day(stops=[_visit()])], sources=[Source(id="s1", title="x"), _official()])

    report = validate_plan(plan)
    assert _checks(report)["claims_verified_or_leads"] == "warn"
    assert _check(report, "claims_verified_or_leads").detail["period_untestable"][0]["date"] is None


def test_a_derived_stop_is_not_a_claim_to_verify():
    plan = _plan(
        [
            _day(
                date=date(2026, 11, 5),
                stops=[
                    PlannedStop(
                        name="Rest stop",
                        kind="rest",
                        duration_min=10.0,
                        at_km=20.0,
                        derived=True,
                        search=StopSearch(
                            categories=["rest"],
                        ),
                    )
                ],
            )
        ],
        sources=[Source(id="s1", title="Regional tourism board")],
    )

    assert _checks(validate_plan(plan))["claims_verified_or_leads"] == "pass"


# --- worker_findings_reach_the_plan ------------------------------------------


def _result(**overrides) -> WorkerResult:
    defaults = {
        "worker": "research-sights",
        "task": "Sights worth the detour",
        "candidates": [Candidate(name="Zamek", osm_type="node", osm_id=11, source_ids=["s2"])],
        "sources": [_official()],
        "retrievals_spent": 4,
    }
    return WorkerResult(**{**defaults, **overrides})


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


# --- the hours the run already holds, against the arrival (D-40) -------------


def _placed(reading: str, **hours) -> StopPlacement:
    return StopPlacement(
        placed_by="effort",
        within_stop_time=True,
        hours=StopHours(
            opening_hours=hours.get("opening_hours", "Mo-Th off; Fr-Sa 16:00-24:00"),
            checked_at=hours.get("checked_at", "Thu 2026-11-05 11:30"),
            reading=reading,
            reason=hours.get("reason", "'Mo-Th off' has it shut at Thu 2026-11-05 11:30"),
        ),
    )


def test_a_stop_whose_mapped_hours_have_it_shut_on_arrival_is_reported():
    """The run holding data that contradicts its own plan and saying nothing."""
    stop = PlannedStop(
        name="Restauracja", kind="meal", duration_min=30.0, at_km=20.0, placement=_placed("shut")
    )
    plan = _plan(
        [_day(stops=[stop], date=date(2026, 11, 5))],
        sources=[Source(id="s1", title="Regional tourism board")],
    )

    report = validate_plan(plan)

    assert _checks(report)["stop_hours_allow_the_arrival"] == "warn"
    detail = _check(report, "stop_hours_allow_the_arrival").detail
    assert detail["stops"][0]["stop"] == "Restauracja"
    assert detail["stops"][0]["checked_at"] == "Thu 2026-11-05 11:30"
    # A lead, not an established closure: the plan is not failed over it.
    assert not report.failed


def test_a_stop_holding_a_declined_place_fails_and_one_elsewhere_passes():
    """A recorded run: a viewpoint the rider declined was still a break."""
    declined = _request()
    declined.preferences.declined_places = ["node/11221890615"]
    placement = StopPlacement(placed_by="effort", place_ref="node/11221890615")
    held = PlannedStop(
        name="Platforma widokowa", kind="rest", duration_min=20.0, at_km=24.0, placement=placement
    )
    elsewhere = PlannedStop(
        name="Rabat",
        kind="rest",
        duration_min=20.0,
        at_km=22.3,
        placement=StopPlacement(placed_by="effort", place_ref="way/397594555"),
    )
    sources = [Source(id="s1", title="Regional tourism board")]

    failing = validate_plan(_plan([_day(stops=[held])], declined, sources=sources))
    passing = validate_plan(_plan([_day(stops=[elsewhere])], declined, sources=sources))

    assert _checks(failing)["stops_avoid_declined_places"] == "fail"
    assert _check(failing, "stops_avoid_declined_places").detail["stops"][0]["place_ref"] == (
        "node/11221890615"
    )
    assert failing.failed
    assert _checks(passing)["stops_avoid_declined_places"] == "pass"


def test_a_stop_open_by_its_mapped_hours_passes_the_check():
    stop = PlannedStop(
        name="Bar Mleczny",
        kind="meal",
        duration_min=30.0,
        at_km=20.0,
        placement=_placed("open", reason="'Mo-Su 09:00-17:00' covers Thu 2026-11-05 11:30"),
    )
    plan = _plan([_day(stops=[stop])], sources=[Source(id="s1", title="Regional tourism board")])

    report = validate_plan(plan)

    assert _checks(report)["stop_hours_allow_the_arrival"] == "pass"
    assert _check(report, "stop_hours_allow_the_arrival").detail == {"read": 1, "unknown": 0}


def test_unmapped_hours_pass_and_are_counted_as_unknown_not_open():
    """Where the route offers no readable value the check says so, not that it passed."""
    stop = PlannedStop(name="Rest stop", kind="rest", duration_min=20.0, at_km=16.0, derived=True)
    plan = _plan([_day(stops=[stop])], sources=[Source(id="s1", title="Regional tourism board")])

    report = validate_plan(plan)

    check = _check(report, "stop_hours_allow_the_arrival")
    assert check.status == "pass"
    assert check.detail == {"read": 0, "unknown": 1}
    assert "unknown rather than open" in check.message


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


# --- the plan answers its request (D-56) -------------------------------------


def _candidate(line: str, field: str = "mandatory_stops"):
    return StopCandidate(
        candidate_id=candidate_id(field, line),
        reading=StopReading(field=field, line=line, kind="attraction"),
        outcome=UnresolvedResolution(reason="nothing found"),
    )


def _named_request(mandatory: list[str]) -> TripRequest:
    return _request().model_copy(update={"mandatory_stops": mandatory})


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


# --- a day off the preferred distance says why (D-59) ------------------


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


# --- the limit check reads the whole day (D-74) ------------------------------


def _paced(day: DayPlan, **limits) -> Plan:
    """60 km at the rider's 20 km/h: three hours of riding from 09:00."""
    return _plan([day], request=_request(**limits)).model_copy(
        update={"pacing": TripPacing(speed=SpeedModel(avg_speed_kmh=20.0)).assumptions()}
    )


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
