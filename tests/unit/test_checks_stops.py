"""Tests for the checks on a plan's stops."""

from __future__ import annotations

from datetime import date

from helpers.validate_helpers import (
    _check,
    _checks,
    _day,
    _plan,
    _request,
)

from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import (
    NearestCandidate,
    PlannedStop,
    StopHours,
    StopPlacement,
    StopSearch,
    StopSpan,
)
from gpx_to_trip.validate import validate_plan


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
