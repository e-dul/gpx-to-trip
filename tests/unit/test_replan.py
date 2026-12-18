"""What a re-plan changed against the last saved plan (D-89)."""

from __future__ import annotations

from datetime import date, time

from helpers.place_helpers import _place
from helpers.stage_helpers import _pins

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.request import DailyLimits, DayTerms, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment
from gpx_to_trip.models.stop_candidates import PlaceResolution, StopCandidate, StopReading
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.replan import changes_from_plan
from gpx_to_trip.stage.adjust import adjust_variant
from gpx_to_trip.stage.proposal import DaySchedules, propose_variants
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.stops import StopContext

PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))
FASTER = TripPacing(speed=SpeedModel(avg_speed_kmh=25.0))
SLIGHTLY = TripPacing(speed=SpeedModel(avg_speed_kmh=21.0))


def _view(length_km: int = 80) -> list[ViewBin]:
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts={"overnight": 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(length_km)
    ]


def _request() -> TripRequest:
    return TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        start_date=date(2026, 6, 12),
        limits=DailyLimits(),
    )


def _context(*names: str) -> StopContext:
    """The meal at km 40 (an 80 km day at 20 km/h) has two cafés in its window."""
    places = [
        _place(40.3, "food", 1, name="Bar"),
        _place(40.8, "food", 2, name="Bistro"),
    ]
    places = [p for p in places if not names or p.name in names]
    return StopContext(
        Discovered(
            places=places,
            radius_m={"food": CATEGORIES["food"].radius_m},
            source_ids={"food": ["osm-food-1"]},
        )
    )


def _settled_plan(context: StopContext) -> Plan:
    """The rider was shown the meal settled on Bistro, the second café."""
    variant = propose_variants(DaySchedules(_view(), _request(), PACING, context=context), [1])[0]
    settle = BreakAdjustment(
        break_id="d1-meal-2.00h",
        action="settle",
        osm_type="node",
        osm_id=2,
        reason="The rider's pick.",
    )
    adjusted, _ = adjust_variant(_view(), variant, _request(), PACING, [], context, [settle])
    return Plan(title="Test", request=_request(), days=adjusted.days)


def _codes(variant) -> list[str]:
    return [i["code"] for d in variant.days for i in (d.schedule or {}).get("violations") or []]


def _found(variant, code: str) -> dict:
    (issue,) = [
        i
        for d in variant.days
        for i in (d.schedule or {}).get("violations") or []
        if i["code"] == code
    ]
    return issue


def test_a_variant_the_plan_was_built_from_changes_nothing():
    context = _context()
    plan = _settled_plan(context)
    variant = propose_variants(DaySchedules(_view(), _request(), PACING, context=context), [1])[0]
    settled, _ = adjust_variant(
        _view(),
        variant,
        _request(),
        PACING,
        [],
        context,
        [
            BreakAdjustment(
                break_id="d1-meal-2.00h", action="settle", osm_type="node", osm_id=2, reason="r"
            )
        ],
    )

    assert changes_from_plan(plan, settled, _view(), PACING, set()) == settled


def test_a_place_the_plan_held_inside_a_breaks_window_can_be_reapplied():
    """The proposal takes Bar again; the rider had Bistro, 500 m on, in the same window."""
    context = _context()
    plan = _settled_plan(context)
    fresh = propose_variants(DaySchedules(_view(), _request(), PACING, context=context), [1])[0]

    compared = changes_from_plan(plan, fresh, _view(), PACING, set())

    issue = _found(compared, "planned_place_reapplicable")
    assert issue["severity"] == "info"
    assert issue["detail"]["place_ref"] == "node/2"
    assert issue["detail"]["break_id"] == "d1-meal-2.00h"
    assert issue["detail"]["holds"]["place_ref"] == "node/1"
    low, high = issue["detail"]["window_km"]
    assert low <= 40.8 <= high
    assert "planned_place_out_of_reach" not in _codes(compared)


def test_a_place_no_breaks_window_reaches_is_out_of_reach():
    """At 25 km/h the meal falls at km 50 and its window starts past km 43: Bistro is lost."""
    context = _context()
    plan = _settled_plan(context)
    faster = propose_variants(DaySchedules(_view(), _request(), FASTER, context=context), [1])[0]

    compared = changes_from_plan(plan, faster, _view(), FASTER, set())

    issue = _found(compared, "planned_place_out_of_reach")
    assert issue["severity"] == "warning"
    assert issue["detail"]["place_ref"] == "node/2"
    assert "planned_place_reapplicable" not in _codes(compared)


def _line(minutes: float | None) -> StopCandidate:
    line = "Fortress at km 20"
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, name="Fortress", kind="attraction", minutes=minutes
        ),
        outcome=PlaceResolution(
            osm_type="node", osm_id=9, category="attraction", at_km=20.0, offset_m=50.0
        ),
    )


def test_a_rider_stop_whose_minutes_changed_is_asked_about():
    fortress = _line(None)
    shown = propose_variants(
        DaySchedules(_view(), _request(), PACING, candidates=[fortress], context=_context()), [1]
    )[0]
    stop = next(s for s in shown.days[0].stops if s.candidate_id == fortress.candidate_id)
    # The plan the rider saw held it at 25 minutes; this proposal gives another length.
    days = [
        shown.days[0].model_copy(
            update={
                "stops": [
                    s.model_copy(update={"duration_min": stop.duration_min + 25.0})
                    if s.candidate_id == fortress.candidate_id
                    else s
                    for s in shown.days[0].stops
                ]
            }
        )
    ]
    plan = Plan(title="Test", request=_request(), days=days)

    compared = changes_from_plan(plan, shown, _view(), PACING, {fortress.candidate_id})

    issue = _found(compared, "planned_stop_minutes_changed")
    assert issue["severity"] == "warning"
    assert issue["detail"]["minutes_before"] == stop.duration_min + 25.0
    assert issue["detail"]["minutes_after"] == stop.duration_min


def test_a_line_the_rider_changed_is_not_asked_back():
    """Its words changed, so its id did: the rider's change is not theirs to confirm."""
    fortress = _line(None)
    shown = propose_variants(
        DaySchedules(_view(), _request(), PACING, candidates=[fortress], context=_context()), [1]
    )[0]
    plan = Plan(title="Test", request=_request(), days=shown.days)

    compared = changes_from_plan(plan, shown, _view(), PACING, set())

    assert "planned_stop_minutes_changed" not in _codes(compared)


def test_a_rule_breaks_change_is_told_never_asked():
    """At 21 km/h the day ends earlier and the café is still the meal's: told, one info a day."""
    plan = Plan(
        title="Test",
        request=_request(),
        days=propose_variants(
            DaySchedules(_view(), _request(), PACING, context=_context("Bar")), [1]
        )[0].days,
    )
    faster = propose_variants(
        DaySchedules(_view(), _request(), SLIGHTLY, context=_context("Bar")), [1]
    )[0]

    compared = changes_from_plan(plan, faster, _view(), SLIGHTLY, set())

    issue = _found(compared, "planned_day_changed")
    assert issue["severity"] == "info"
    assert issue["detail"]["changes"][0].startswith("the day ends ")
    assert set(_codes(compared)) == {"planned_day_changed"}


def test_a_settle_beyond_its_breaks_window_is_refused():
    """Run 2's km 21.6 break settled onto km 82.7 went through with no issue (D-60)."""
    far = _place(70.0, "food", 3, name="Far")
    context = StopContext(
        Discovered(
            places=[far],
            radius_m={"food": CATEGORIES["food"].radius_m},
            source_ids={"food": ["osm-food-1"]},
        )
    )
    variant = propose_variants(DaySchedules(_view(), _request(), PACING, context=context), [1])[0]
    settle = BreakAdjustment(
        break_id="d1-meal-2.00h", action="settle", osm_type="node", osm_id=3, reason="r"
    )

    adjusted, issues = adjust_variant(_view(), variant, _request(), PACING, [], context, [settle])

    assert adjusted is None
    (issue,) = [i for i in issues if i.code == "settle_beyond_stretch"]
    assert issue.severity == "error"
    assert issue.detail["break_id"] == "d1-meal-2.00h"


def test_a_planned_place_a_riders_line_now_holds_is_told_never_asked():
    """Run 3: the rule break at Fort Ostróg became the rider's 10-minute Fort Ostróg line."""
    context = _context()
    plan = _settled_plan(context)
    line = "Lunch at Bistro, 25 min"
    lunch = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, name="Bistro", kind="meal", minutes=25
        ),
        outcome=PlaceResolution(
            osm_type="node", osm_id=2, category="food", at_km=40.8, offset_m=50.0
        ),
    )
    variant = propose_variants(DaySchedules(_view(), _request(), PACING, [lunch], context), [1])[0]

    compared = changes_from_plan(plan, variant, _view(), PACING, {lunch.candidate_id})

    assert not {"planned_place_reapplicable", "planned_place_out_of_reach"} & set(_codes(compared))
    told = _found(compared, "planned_day_changed")
    assert any("(Bistro)" in change for change in told["detail"]["changes"]), told


def test_on_several_days_each_day_is_compared_with_its_own_day():
    """D-89 per day: day 2 starting later is told on day 2 alone; days 1 and 3 say nothing."""
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts={"overnight": 2 if km in (79, 159) else 0},
            riding_min=3.0,
            overnight_offset_m=200.0 if km in (79, 159) else None,
        )
        for km in range(240)
    ]
    pins = _pins(view, {1: 80.0, 2: 160.0})
    request = _request().model_copy(update={"days": 3})
    later = request.model_copy(update={"day_terms": {2: DayTerms(start_time=time(10, 30))}})

    def shown(trip: TripRequest):
        return next(
            v
            for v in propose_variants(DaySchedules(view, trip, PACING, pins=pins), [3])
            if not v.area_based
        )

    plan = Plan(title="Test", request=request, days=shown(request).days)
    compared = changes_from_plan(plan, shown(later), view, PACING, set())

    told = {
        d.day: [i["code"] for i in (d.schedule or {}).get("violations") or []]
        for d in compared.days
    }
    assert "planned_day_changed" in told[2]
    assert "planned_day_changed" not in told[1] + told[3]
