"""A plan's day from a stage variant's day (D-59, D-61)."""

from __future__ import annotations

from gpx_to_trip.models.plan import DayJudgement, OvernightArea

# --- a judgement over a variant's day (D-59) ---------------------------


def test_a_judgement_over_a_variant_day_adds_and_never_clears_what_the_variant_said():
    from gpx_to_trip.assemble import judge_variant_day
    from gpx_to_trip.models.plan import DayPlan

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


def test_a_judgements_area_keeps_the_variants_figures_and_both_sides_sources():
    from gpx_to_trip.assemble import judge_variant_day
    from gpx_to_trip.models.plan import DayPlan

    area = OvernightArea(
        area="km 51-52", rationale="2 mapped.", at_km=52.0, offset_m=60.0, source_ids=["osm-1"]
    )
    day = DayPlan(day=1, start_km=0.0, end_km=52.0, distance_km=52.0, overnight=area)
    judgement = DayJudgement(
        overnight=OvernightArea(
            area="Bardo", at_km=10.0, source_ids=["rs-1"], uncertainties=["No room checked."]
        )
    )

    judged = judge_variant_day(day, judgement).overnight

    assert (judged.area, judged.rationale) == ("Bardo", "2 mapped.")
    assert (judged.at_km, judged.offset_m) == (52.0, 60.0)
    assert judged.source_ids == ["osm-1", "rs-1"]
    assert judged.uncertainties == ["No room checked."]
    # A night the variant holds no area for is the judgement's as it stands.
    bare = day.model_copy(update={"overnight": None})
    assert judge_variant_day(bare, judgement).overnight == judgement.overnight


# --- what saving a plan computes ----------------------------------------------


def _plan_with(days, sources=()):
    from datetime import time

    from gpx_to_trip.models.plan import Plan
    from gpx_to_trip.models.request import TripRequest

    request = TripRequest(title="t", track="t.gpx", default_start_time=time(9, 0))
    return Plan(title="t", request=request, days=days, sources=list(sources))


def _day(day, end_km, stops=(), source_ids=()):
    from gpx_to_trip.models.plan import DayPlan

    return DayPlan(
        day=day,
        start_km=end_km - 10.0,
        end_km=end_km,
        distance_km=10.0,
        overnight=OvernightArea(area="a", source_ids=list(source_ids)),
        stops=list(stops),
    )


def test_a_plan_is_filled_with_the_sources_it_cites_or_conflicts_on_and_no_other():
    from gpx_to_trip.assemble import fill_sources
    from gpx_to_trip.models.sources import Source

    held = {sid: Source(id=sid, title=sid) for sid in ("s1", "s2", "s3")}
    plan = _plan_with([_day(1, 10.0, source_ids=["s1", "gone"])])

    filled, ids = fill_sources(plan, held, conflicting={"s3"})

    assert ids == ["s1", "s3"]
    assert {s.id for s in filled.sources} == {"s1", "s3"}
    assert fill_sources(filled, held, conflicting={"s3"}) == (filled, [])


def test_a_plan_is_filled_with_what_its_alternatives_and_backups_cite():
    from gpx_to_trip.assemble import fill_sources
    from gpx_to_trip.models.sources import Source
    from gpx_to_trip.models.stops import (
        NearestCandidate,
        PlannedStop,
        StopAlternative,
        StretchBackups,
    )

    held = {sid: Source(id=sid, title=sid) for sid in ("osm-food-1", "osm-supplies-1")}
    stop = PlannedStop(
        name="Lake",
        kind="meal",
        alternatives=[
            StopAlternative(
                name="Bar", kind="meal", duration_min=30, at_km=5.0, source_ids=["osm-food-1"]
            )
        ],
    )
    shop = NearestCandidate(
        category="supplies",
        at_km=6.0,
        delta_km=0.0,
        offset_m=50.0,
        osm_type="node",
        osm_id=2,
        source_ids=["osm-supplies-1"],
    )
    day = _day(1, 10.0, stops=[stop]).model_copy(
        update={"backups": [StretchBackups(from_km=0.0, to_km=10.0, found=1, places=[shop])]}
    )

    _, ids = fill_sources(_plan_with([day]), held, conflicting=set())

    assert ids == ["osm-food-1", "osm-supplies-1"]


def test_a_settle_the_plan_does_not_carry_is_named_info_when_a_rider_stop_holds_it():
    from gpx_to_trip.assemble import earlier_settles, settles_not_carried
    from gpx_to_trip.models.stages import BreakAdjustment, StageAdjustment
    from gpx_to_trip.models.stops import PlannedStop, StopPlacement

    settle = BreakAdjustment(
        break_id="d1-rest-3.00h", action="settle", osm_type="node", osm_id=5, reason="r"
    )
    settles = earlier_settles(
        [("stages/adjustment-v1.json", StageAdjustment(adjustments=[settle]))]
    )
    rider = PlannedStop(
        name="Dino",
        at_km=64.7,
        candidate_id="stop-dino",
        placement=StopPlacement(placed_by="decision", place_ref="node/5"),
    )

    (held,) = settles_not_carried(_plan_with([_day(1, 70.0, stops=[rider])]), settles)
    (gone,) = settles_not_carried(_plan_with([_day(1, 70.0)]), settles)

    assert (held.code, held.severity) == ("settle_not_carried", "info")
    assert gone.severity == "warning"


def test_saving_names_a_reassigned_version_and_a_plan_without_days():
    from gpx_to_trip.assemble import saved_plan_issues

    plan = _plan_with([]).model_copy(update={"version": 3})

    codes = {issue.code for issue in saved_plan_issues(1, plan)}

    assert codes == {"plan_version_assigned", "plan_has_no_days"}
    assert saved_plan_issues(3, _plan_with([_day(1, 10.0)]).model_copy(update={"version": 3})) == []


def test_judgements_are_one_per_day_or_none():
    import pytest

    from gpx_to_trip.assemble import judged_days
    from gpx_to_trip.models.stages import StageVariant
    from gpx_to_trip.types.result import Refusal

    variant = StageVariant(
        meets_hard_limits=True,
        variant_id="v",
        day_count=2,
        days=[_day(1, 10.0), _day(2, 20.0)],
        day_characteristics=[],
    )

    assert len(judged_days(variant, [])) == 2
    with pytest.raises(Refusal) as mismatch:
        judged_days(variant, [DayJudgement()])
    assert mismatch.value.code == "judgement_count_mismatch"


def test_the_export_cuts_are_the_plans_own_day_ends_and_refuse_one_past_the_track():
    import pytest

    from gpx_to_trip.assemble import check_boundaries, parse_boundaries, plan_boundaries

    plan = _plan_with([_day(2, 124.0), _day(1, 62.0), _day(3, 180.0)])

    assert plan_boundaries(plan) == [62.0, 124.0]
    assert plan_boundaries(_plan_with([_day(1, 50.0)])) == []
    assert parse_boundaries("62, 124") == [62.0, 124.0]
    with pytest.raises(ValueError, match="strictly increasing"):
        parse_boundaries("124,62")
    assert check_boundaries([62.0], 100.0) == [0.0, 62.0, 100.0]
    with pytest.raises(ValueError, match="past the track length"):
        check_boundaries([62.0, 120.0], 100.0)


def test_a_stop_cites_the_research_about_the_place_it_took_and_nothing_moves():
    from gpx_to_trip.assemble import cite_research
    from gpx_to_trip.models.stages import StageVariant
    from gpx_to_trip.models.stops import PlannedStop, StopPlacement

    def stop(name, ref, sources):
        placement = StopPlacement(placed_by="decision", place_ref=ref)
        return PlannedStop(
            name=name, at_km=5.0, duration_min=10.0, source_ids=sources, placement=placement
        )

    variant = StageVariant(
        meets_hard_limits=True,
        variant_id="v",
        day_count=1,
        days=[
            _day(
                1,
                10.0,
                stops=[
                    stop("Twierdza", "way/1", ["osm-attraction-1"]),
                    stop("Shop", "node/2", ["osm-supplies-1"]),
                    stop("Rest", None, []),
                ],
            )
        ],
        day_characteristics=[],
    )
    researched = {"way/1": ["research-sights-1", "osm-attraction-1"], "node/9": ["s"]}

    cited, names = cite_research(variant, researched)

    first, shop, rest = cited.days[0].stops
    assert first.source_ids == ["osm-attraction-1", "research-sights-1"]
    assert (first.at_km, first.duration_min, first.placement) == (
        5.0,
        10.0,
        stop("Twierdza", "way/1", []).placement,
    )
    assert shop.source_ids == ["osm-supplies-1"] and rest.source_ids == []
    assert names == ["Twierdza (way/1)"]
    assert cite_research(cited, researched)[1] == []  # nothing left to add
