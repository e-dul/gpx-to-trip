"""Tests for the checks on a plan's claims and their sources."""

from __future__ import annotations

from datetime import date, datetime

import pytest
from helpers.validate_helpers import (
    _check,
    _checks,
    _day,
    _official,
    _plan,
    _request,
    _visit,
)

from gpx_to_trip.models.plan import OvernightArea, Plan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import NearestCandidate, PlannedStop, StopAlternative, StopSearch
from gpx_to_trip.validate import validate_plan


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


@pytest.mark.parametrize(
    ("without", "outcome"),
    [((), "pass"), ((3,), "pass"), ((2,), "warn"), ((1, 2, 3), "warn")],
)
def test_every_day_but_the_last_needs_an_overnight_area(without, outcome):
    area = OvernightArea(area="Nowy Sacz area", source_ids=["s1"])
    plan = _plan(
        [_day(day, overnight=None if day in without else area) for day in (1, 2, 3)],
        sources=[Source(id="s1", title="x")],
    )
    assert _checks(validate_plan(plan))["overnight_is_area"] == outcome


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


@pytest.mark.parametrize(
    ("applies_to", "verified"),
    [("--11-01/--03-31", True), ("--04-01/--10-31", False), ("--12-08", True)],
)
def test_a_period_stated_for_every_year_is_tested(applies_to, verified):
    """Run 20261207T162340Z: the fortress's «Nov–Mar» hours read as untestable for 8 Dec."""
    plan = _plan(
        [_day(date=date(2026, 12, 8), stops=[_visit()])],
        sources=[
            Source(id="s1", title="Regional tourism board"),
            _official(applies_to=applies_to),
        ],
    )

    detail = _check(validate_plan(plan), "claims_verified_or_leads").detail
    assert not detail.get("period_untestable")
    assert (not detail.get("leads")) is verified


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
