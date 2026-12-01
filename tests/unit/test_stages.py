"""Tests for §4's stage variants: day counts, overnight areas and the splits (D-57)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, time

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.geo import Point, elevation_profile, elevation_stats
from gpx_to_trip.models import (
    BreakAdjustment,
    DailyLimits,
    PlaceResolution,
    Plan,
    PlannedStop,
    PositionResolution,
    StopCandidate,
    StopReading,
    StopRhythm,
    StopSpan,
    TripRequest,
    UnresolvedResolution,
    candidate_id,
)
from gpx_to_trip.pacing import SpeedModel, TripPacing
from gpx_to_trip.places import CATEGORIES, Place
from gpx_to_trip.route_table import ViewBin
from gpx_to_trip.schedule import Leg, day_load, derive_stop_plan
from gpx_to_trip.stages import (
    STRATEGIES,
    StopContext,
    adjust_variant,
    day_counts,
    label_stops,
    minimum_days,
    overnight_areas,
    propose_variants,
    route_windows,
    spare_time,
    summary_issues,
    with_daylight,
)
from gpx_to_trip.stops import Discovered
from gpx_to_trip.validate import validate_plan

PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))


def _view(length_km: int, overnight: dict[int, int] | None = None, ascent=10.0) -> list[ViewBin]:
    """One bin per kilometre; ``overnight`` maps a bin's start km to its candidates."""
    overnight = overnight or {}
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=ascent(km) if callable(ascent) else ascent,
            counts={"overnight": overnight.get(km, 0)},
            riding_min=3.0,
            overnight_offset_m=200.0 if overnight.get(km) else None,
        )
        for km in range(length_km)
    ]


def _request(**limits) -> TripRequest:
    days = limits.pop("days", None)
    return TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        start_date=date(2026, 6, 12),
        days=days,
        limits=DailyLimits(**limits),
    )


# --- overnight areas -------------------------------------------------------------


def test_an_area_is_a_run_of_adjacent_bins_with_overnight_candidates():
    areas = overnight_areas(_view(10, {2: 1, 3: 4, 7: 2}))

    assert [(a.from_km, a.to_km, a.candidates, a.isolated) for a in areas] == [
        (2.0, 4.0, 5, False),
        (7.0, 8.0, 2, True),
    ]
    assert areas[0].nearest_offset_m == 200.0


# --- how many days -----------------------------------------------------------------


def test_distance_and_ascent_minimums_are_ceilings_of_an_even_split():
    view = _view(170, ascent=10.0)  # 1700 m over 170 km
    minimum = minimum_days(view, DailyLimits(max_distance_km=80.0, max_ascent_m=600.0), PACING)
    assert minimum == {"max_distance_km": 3, "max_ascent_m": 3}


def test_the_duration_minimum_is_the_first_even_day_that_fits():
    """An estimate: riding, A-12's budget and the buffer, as check_limits counts."""
    view = _view(160, ascent=0.0)
    days = minimum_days(view, DailyLimits(max_day_duration_h=6.0), PACING)["max_day_duration_h"]

    def riding_day(n: int) -> float:
        span = 160.0 / n
        plan = derive_stop_plan([Leg(0.0, span, 0.0)], PACING)
        return day_load(span, 0.0, pacing=PACING, stop_plan=plan).riding_day_h

    assert riding_day(days) <= 6.0 < riding_day(days - 1)


def test_day_counts_run_from_the_minimum_to_the_natural_count_plus_one():
    # 170 km at a preferred 60: ceil gives 3, so 3 and 4 after a minimum of 3.
    assert day_counts(170.0, _request(preferred_distance_km=60.0), {"max_distance_km": 3}) == [
        3,
        4,
    ]
    # No preferred distance: the minimum and one more.
    assert day_counts(170.0, _request(max_distance_km=80.0), {"max_distance_km": 3}) == [3, 4]
    # Capped.
    assert len(day_counts(500.0, _request(preferred_distance_km=20.0), {})) == 4


def test_a_fixed_day_count_is_the_base_and_the_minimum_is_added_where_it_falls_short():
    assert day_counts(170.0, _request(days=3), {"max_distance_km": 3}) == [3]
    assert day_counts(170.0, _request(days=2, max_distance_km=80.0), {"max_distance_km": 3}) == [
        2,
        3,
    ]


def test_a_request_that_bounds_nothing_tries_a_few_counts():
    assert day_counts(170.0, _request(), {}) == [1, 2, 3]


# --- where a day ends ----------------------------------------------------------------


def test_closeness_to_the_preferred_distance_beats_a_denser_area():
    """Preferred 60, max 80: an area at 58-62 beats a denser one at 40."""
    view = _view(120, {40: 20, 58: 1, 59: 1, 60: 1, 61: 1})
    variants = propose_variants(view, _request(preferred_distance_km=60.0), PACING, [2])

    preferred = next(v for v in variants if "preferred" in v.strategies)
    assert preferred.days[0].end_km == pytest.approx(60.0)
    assert preferred.days[0].overnight.at_km == pytest.approx(60.0)


def test_areas_within_one_bin_of_each_other_tie_and_the_larger_count_wins():
    view = _view(120, {58: 1, 61: 9})  # bins ending at 59 and 62, target 60
    variants = propose_variants(view, _request(preferred_distance_km=60.0), PACING, [2])

    preferred = next(v for v in variants if "preferred" in v.strategies)
    assert preferred.days[0].end_km == pytest.approx(62.0)


def test_identical_splits_are_one_variant_carrying_every_strategy():
    view = _view(100, {49: 3})  # a single area: every strategy ends day 1 there
    variants = propose_variants(view, _request(preferred_distance_km=50.0), PACING, [2])

    assert len(variants) == 1
    assert variants[0].strategies == list(STRATEGIES)


def test_long_first_and_short_first_mirror_each_other():
    """120 km at max 80 with areas ending at 40 and 80: 80+40 one way, 40+80 the other."""
    view = _view(120, {39: 2, 79: 2})
    variants = propose_variants(view, _request(max_distance_km=80.0), PACING, [2])

    by_tag = {tag: v for v in variants for tag in v.strategies}
    assert [d.distance_km for d in by_tag["long-first"].days] == [80.0, 40.0]
    assert [d.distance_km for d in by_tag["short-first"].days] == [40.0, 80.0]


def test_a_split_that_breaks_a_limit_is_still_proposed():
    """No area fits an 80 km day: the variant stands, and its days say how far over."""
    view = _view(170, {90: 4})
    variants = propose_variants(view, _request(max_distance_km=80.0), PACING, [2])

    assert variants
    assert all(v.days[0].distance_km == pytest.approx(91.0) for v in variants)


def test_a_day_count_with_too_few_areas_has_no_variant():
    assert propose_variants(_view(150), _request(preferred_distance_km=50.0), PACING, [3]) == []


def test_a_single_day_route_has_one_split_no_overnight_and_every_strategy():
    variants = propose_variants(_view(60, {30: 5}), _request(), PACING, [1])

    (variant,) = variants
    assert variant.variant_id == "1d-preferred"
    assert variant.strategies == list(STRATEGIES)
    assert variant.days[0].overnight is None
    assert variant.day_characteristics[0].overnight is None


# --- what each day carries --------------------------------------------------------------


def test_a_day_carries_its_dates_times_and_figures():
    climbing = {k: 100.0 if 70 <= k < 75 else 0.0 for k in range(150)}
    view = _view(150, {79: 2, 55: 1}, ascent=lambda km: climbing[km])
    variants = propose_variants(view, _request(preferred_distance_km=60.0), PACING, [2])

    long_day = next(v for v in variants if v.days[0].end_km == pytest.approx(80.0))
    first = long_day.days[0]
    assert (first.date, first.start_time) == (date(2026, 6, 12), time(9, 0))
    assert long_day.days[1].date == date(2026, 6, 13)
    figures = long_day.day_characteristics[0]
    assert figures.preferred_delta_km == pytest.approx(20.0)
    assert figures.ascent_vs_mean_m == pytest.approx(500.0 - 250.0)
    assert (figures.steepest_from_km, figures.steepest_to_km) == (70.0, 71.0)
    assert figures.overnight.candidates == 2
    # A long day says what a shorter one would have ended in.
    assert figures.previous_area_to_km == 56.0
    assert long_day.day_characteristics[1].overnight is None


# --- each day's load and the verdict (increment 2) ---------------------------------


def _candidate(line: str, at_km: float, minutes=None, resolved: bool = True):
    outcome = (
        PlaceResolution(
            osm_type="node", osm_id=1, category="attraction", at_km=at_km, offset_m=50.0
        )
        if resolved
        else UnresolvedResolution(reason="nothing found")
    )
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, name=line, kind="attraction", minutes=minutes
        ),
        outcome=outcome,
    )


def test_a_day_records_its_load_at_the_trips_pace_and_no_pacing_of_its_own():
    (variant,) = propose_variants(_view(60), _request(), PACING, [1])
    schedule = variant.days[0].schedule

    assert schedule["riding_time_h"] == pytest.approx(3.0)  # 60 km at 20 km/h
    assert schedule["stop_budget_minutes"] > 0  # A-12's budget, over the day's legs
    assert schedule["riding_day_h"] == pytest.approx(
        3.0 + schedule["stop_time_h"] + PACING.buffer_h
    )
    # The pacing is the trip's, recorded once by the proposal holding the day.
    assert "pacing" not in schedule["assumptions"]
    assert variant.meets_hard_limits is True
    assert variant.longest_riding_day_h == pytest.approx(schedule["riding_day_h"], abs=1e-3)


# --- the room before a day's deadline (D-68) ---------------------------------------


def _one_day(limit_h=None, ascent=10.0):
    request = _request(max_day_duration_h=limit_h)
    (variant,) = propose_variants(_view(60, ascent=ascent), request, PACING, [1])
    return variant, request


def _whole_day_h() -> float:
    variant, _ = _one_day()
    return variant.days[0].schedule["total_time_h"]


def test_room_of_a_buffer_or_more_is_put_to_the_rider():
    whole = _whole_day_h()
    variant, request = _one_day(limit_h=whole + 2 * PACING.buffer_h)

    (entry,) = spare_time(variant, request.limits)

    assert entry["outcome"] == "ask"
    assert entry["room_minutes"] == round(2 * PACING.buffer_h * 60)
    assert entry["buffer_minutes"] == round(PACING.buffer_h * 60)
    # The deadline is the day's start plus the limit, on the clock.
    assert entry["deadline"] is not None
    assert entry["day_end_time"] == variant.days[0].schedule["day_end_time"]


def test_room_under_a_buffer_is_only_suggested():
    whole = _whole_day_h()
    variant, request = _one_day(limit_h=whole + 0.5 * PACING.buffer_h)

    (entry,) = spare_time(variant, request.limits)

    assert entry["outcome"] == "suggest"


def test_the_room_is_measured_with_the_buffer_included():
    # A day that fits only without its buffer has no room: the limit check speaks.
    whole = _whole_day_h()
    variant, request = _one_day(limit_h=whole - 0.5 * PACING.buffer_h)

    assert spare_time(variant, request.limits) == []


def test_a_finish_time_is_the_deadline_the_room_is_measured_to():
    """A recorded run: 15:00 read from 08:20 made the room 20 minutes short (D-74)."""
    variant, _ = _one_day()
    schedule = variant.days[0].schedule
    end = time.fromisoformat(schedule["day_end_time"])
    finish = time(end.hour + 2, end.minute)

    (entry,) = spare_time(variant, DailyLimits(max_finish_time=finish))

    assert entry["deadline"] == finish.isoformat(timespec="minutes")
    assert entry["room_minutes"] == 120
    assert entry["outcome"] == "ask"


def test_a_preferred_finish_alone_is_a_deadline():
    """Run 2: a soft 17:00 with the day ending 15:14 gave an empty spare_time (D-68)."""
    variant, _ = _one_day()
    end = time.fromisoformat(variant.days[0].schedule["day_end_time"])
    finish = time(end.hour + 2, end.minute)

    (entry,) = spare_time(variant, DailyLimits(preferred_finish_time=finish))

    assert entry["deadline"] == finish.isoformat(timespec="minutes")
    assert (entry["room_minutes"], entry["outcome"]) == (120, "ask")


def test_the_nearest_of_the_three_deadlines_is_read():
    """Preferred, maximum and the duration limit, the nearest whichever it is (D-68)."""
    variant, _ = _one_day()
    schedule = variant.days[0].schedule
    end = time.fromisoformat(schedule["day_end_time"])
    start = time.fromisoformat(schedule["start_time"])
    hours = (end.hour - start.hour) + (end.minute - start.minute) / 60.0

    nearest = {
        "preferred": DailyLimits(
            preferred_finish_time=time(end.hour + 1, end.minute),
            max_finish_time=time(end.hour + 3, end.minute),
            max_day_duration_h=hours + 2.0,
        ),
        "max": DailyLimits(
            preferred_finish_time=time(end.hour + 3, end.minute),
            max_finish_time=time(end.hour + 1, end.minute),
        ),
        "duration": DailyLimits(
            preferred_finish_time=time(end.hour + 3, end.minute),
            max_day_duration_h=hours + 1.0,
        ),
    }
    for limits in nearest.values():
        (entry,) = spare_time(variant, limits)
        assert entry["room_minutes"] == 60, limits


def test_no_duration_limit_is_no_deadline():
    variant, request = _one_day()

    assert spare_time(variant, request.limits) == []


def test_the_overnight_detour_is_folded_into_its_day():
    """D-49: twice the straight-line offset, out and back."""
    (variant,) = propose_variants(_view(100, {49: 2}), _request(), PACING, [2])

    first, last = variant.days
    assert first.schedule["detour_m"] == pytest.approx(400.0)
    assert first.schedule["distance_km"] == pytest.approx(50.4)
    assert first.distance_km == pytest.approx(50.0)  # the track's own figure is untouched
    assert last.schedule["detour_m"] == 0.0
    assert variant.detour_m == pytest.approx(400.0)


def test_the_riders_stop_adds_its_minutes_to_the_day_it_falls_in():
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    unknown = _candidate("Bardo", 70.0)
    (variant,) = propose_variants(
        _view(100, {49: 2}), _request(), PACING, [2], candidates=[visit, unknown]
    )

    first, second = variant.days
    assert first.schedule["stop_addition_minutes"] == 120
    # Bardo, named without minutes, falls at the second day's 1 h mark: the rest
    # mark folds into it and Bardo keeps the break's minutes (D-85).
    (addition,) = second.schedule["stop_additions"]
    assert "counts as 0" in addition["placed_by"]
    assert "rest" in addition["purposes"][1:]
    assert second.schedule["stop_addition_minutes"] == addition["minutes"] > 0


def test_the_near_miss_is_reported_with_its_figure():
    """82 km against an 80 km limit: the variant stands, the call says by how much."""
    request = _request(max_distance_km=80.0, days=1)
    variants = propose_variants(_view(82), request, PACING, [1])
    (issue,) = summary_issues(variants, request, [1])

    assert variants[0].meets_hard_limits is False
    assert issue.code == "no_variant_meets_hard_limits" and issue.severity == "error"
    assert issue.detail["closest"]["limit_name"] == "max_distance_km"
    assert issue.detail["closest"]["actual"] == pytest.approx(82.0)
    assert "82 against 80" in issue.message


def test_a_finish_miss_is_named_as_the_closest():
    """Every variant past 12:00 carried `closest: null` and no miss in its message."""
    request = _request(max_finish_time=time(12, 0), days=1)
    variants = propose_variants(_view(82), request, PACING, [1])
    (issue,) = summary_issues(variants, request, [1])

    closest = issue.detail["closest"]
    assert issue.code == "no_variant_meets_hard_limits"
    assert (closest["limit_name"], closest["limit"]) == ("max_finish_time", "12:00")
    assert closest["over_min"] > 0
    assert f"ending {closest['actual']} against 12:00, {closest['over_min']} min over" in (
        issue.message
    )


def test_compliant_variants_come_first_and_the_rest_warn():
    view = _view(150, {59: 2, 99: 2})  # at 85: 60+90 and 100+50 break; 60+40+50 fits
    request = _request(max_distance_km=85.0)
    variants = propose_variants(view, request, PACING, [2, 3])
    issues = summary_issues(variants, request, [2, 3])

    verdicts = [v.meets_hard_limits for v in variants]
    assert verdicts == sorted(verdicts, key=lambda v: {True: 0, None: 1, False: 2}[v])
    assert verdicts[0] is True and False in verdicts
    assert [i.code for i in issues] == ["variants_break_hard_limits"]


@pytest.mark.parametrize("pacing", [PACING, TripPacing()], ids=["average", "default"])
@pytest.mark.parametrize("missing", [range(12), range(20, 35), range(52, 61), range(61)])
def test_a_gap_in_elevation_is_flat_and_the_day_is_timed_one_way(missing, pacing):
    """D-09: the last arrival is the riding's end, and every limit is read on the one profile."""
    points = [
        Point(50.0 + i * 0.009, 16.0, None if i in missing else 100.0 + (i % 13) * 30)
        for i in range(61)
    ]
    profile = elevation_profile(points)
    view = [
        ViewBin(
            from_km=b.from_km,
            to_km=b.to_km,
            ascent_m=b.ascent_m,
            counts={},
            riding_min=0.0,
            overnight_offset_m=None,
        )
        for b in profile.bins
    ]
    line = "a look around at the end"
    visit = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(field="mandatory_stops", line=line, kind="attraction", minutes=15),
        outcome=PositionResolution(at_km=view[-1].to_km),
    )
    request = _request(max_ascent_m=2000.0, max_day_duration_h=16.0)

    variant = propose_variants(
        view, request, pacing, [1], [visit], StopContext(Discovered([], {}, {}))
    )[0]

    day = variant.days[0]
    assert day.ascent_m == pytest.approx(elevation_stats(points).ascent_m)
    arrived = day.stops[-1].arrival
    ends = day.schedule["end_arrival"]
    assert abs(_clock_minutes(arrived) - _clock_minutes(ends)) <= 1
    assert variant.meets_hard_limits is True
    assert spare_time(variant, request.limits)[0]["room_minutes"] is not None


def _clock_minutes(clock: str) -> int:
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


def test_the_summary_names_what_nothing_can_place_or_bound():
    lost = _candidate("lunch in Bielawa", 0.0, resolved=False)
    request = _request()
    variants = propose_variants(_view(60), request, PACING, [1], candidates=[lost])

    codes = {i.code for i in summary_issues(variants, request, [1, 2, 3], [lost])}
    assert codes == {"day_count_unbounded", "stage_constraint_unplaced"}


def test_no_split_at_all_is_an_error_naming_the_day_counts():
    (issue,) = summary_issues([], _request(preferred_distance_km=50.0), [3])
    assert issue.code == "no_stage_variant" and issue.severity == "error"


# --- a variant's stops (D-58) -------------------------------------------


def _discovered(*places: Place) -> Discovered:
    return Discovered(
        places=list(places),
        radius_m={p.category: CATEGORIES[p.category].radius_m for p in places},
        source_ids={p.category: [f"osm-{p.category}-1"] for p in places},
    )


def _food(at_km: float, osm_id: int, **overrides) -> Place:
    return _place(at_km, "food", osm_id, **overrides)


def _stops_by_kind(day) -> dict:
    """The first stop of each kind along the day."""
    found: dict = {}
    for stop in day.stops:
        found.setdefault(stop.kind, stop)
    return found


def test_without_a_pass_no_stop_is_placed_and_no_area_variant_is_added():
    (variant,) = propose_variants(_view(80), _request(), PACING, [1])

    assert variant.days[0].stops == []
    assert "placement" not in variant.days[0].schedule


def test_a_break_takes_a_place_in_reach_and_one_with_none_keeps_its_search():
    """80 km at 20 km/h: rests at the first and third hours (km 20, 60), the meal at the second."""
    context = StopContext(_discovered(_food(40.3, 1, name="Bar")))
    named, area = propose_variants(_view(80), _request(), PACING, [1], context=context)

    assert (named.area_based, area.area_based) == (False, True)
    stops = _stops_by_kind(named.days[0])
    assert stops["meal"].name == "Bar"
    assert stops["meal"].derived is False
    assert stops["meal"].placement is not None
    assert stops["meal"].arrival is not None
    assert stops["rest"].derived is True
    assert stops["rest"].search is not None
    record = named.days[0].schedule["placement"]
    assert record["area_h"] is None
    assert record["researched"] is False
    assert record["date"] == "2026-06-12"


def test_the_area_based_variant_offers_a_stretch_with_its_best_options():
    context = StopContext(
        _discovered(
            _food(37.0, 1, name="Bar A"),
            _food(41.0, 2),
            _food(44.0, 3, name="Bistro", tags={"website": "https://example.org"}),
            _food(46.0, 4, name="Outside"),  # past km 45: 15 minutes at 20 km/h is 5 km
            _food(42.0, 5, offset_m=800.0),  # off the track, inside the radius: counted (D-86)
        )
    )
    named, area = propose_variants(_view(80), _request(), PACING, [1], context=context)

    assert area.variant_id == "1d-area-based"
    assert area.strategies == named.strategies
    assert [d.end_km for d in area.days] == [d.end_km for d in named.days]
    meal = _stops_by_kind(area.days[0])["meal"]
    assert meal.span is not None
    assert (meal.span.from_km, meal.span.to_km) == (pytest.approx(35.0), pytest.approx(45.0))
    assert meal.span.count == 4
    assert meal.span.source_ids == ["osm-food-1"]
    assert [option.name for option in meal.alternatives] == [
        "Bistro",
        "Bar A",
        "Unnamed food (OSM node/2)",
    ]
    assert meal.at_km == pytest.approx(40.0)  # the mark, not a chosen place
    assert meal.placement is None
    assert meal.arrival is not None
    assert meal.duration_min == _stops_by_kind(named.days[0])["meal"].duration_min
    # The rest at km 20 has nothing in its stretch, so it is matched like any other.
    rest = _stops_by_kind(area.days[0])["rest"]
    assert rest.span is None
    assert rest.search is not None


def test_the_riders_resolved_stop_is_a_decided_stop_carrying_its_candidate():
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    context = StopContext(_discovered(_place(20.1, "attraction", 1, name="Zamek Grodno")))
    named, _ = propose_variants(_view(80), _request(), PACING, [1], [visit], context)

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == visit.candidate_id]
    assert stop.duration_min == 120
    assert stop.placement is not None
    assert stop.placement.placed_by == "decision"
    assert stop.at_km == pytest.approx(20.1)  # the place's position, not the reading's
    # The plan carries what §3.1 resolved, so the report counts it.
    assert stop.resolution == "place"


def test_a_stop_resolved_to_an_unnamed_place_is_named_by_category_and_kilometre():
    """Run `20261118T111127Z-single-day-alt`: the stop was named "Viewpoint, km 42.2: 5 min"."""
    line = "Viewpoint, km 42.2: 5 min"
    viewpoint = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, kind="attraction", at_km=42.2, minutes=5
        ),
        outcome=PlaceResolution(
            osm_type="node", osm_id=7, category="attraction", at_km=42.21, offset_m=80.0
        ),
    )
    context = StopContext(_discovered(_place(42.21, "attraction", 7)))
    named, _ = propose_variants(_view(80), _request(), PACING, [1], [viewpoint], context)

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == viewpoint.candidate_id]
    assert stop.name == "attraction at km 42.2"
    (addition,) = named.days[0].schedule["stop_additions"]
    assert addition["name"] == "attraction at km 42.2"


def test_a_stop_research_settled_cites_the_research_sources():
    """A recorded run: the verified fortress cited only the discovery query (D-64)."""
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    places = (_place(20.1, "attraction", 1, name="Zamek Grodno"), _food(40.3, 2, name="Bar"))
    research = {("node", 1): ["s1-operator"], ("node", 2): ["s2-menu"]}
    context = StopContext(_discovered(*places), researched=research)
    named, _ = propose_variants(_view(80), _request(), PACING, [1], [visit], context)

    stops = {s.name: s for s in named.days[0].stops}
    assert "s1-operator" in stops["Zamek Grodno"].source_ids
    assert "s2-menu" in stops["Bar"].source_ids
    assert stops["Bar"].placement.placed_by == "effort"

    unread, _ = propose_variants(
        _view(80), _request(), PACING, [1], [visit], StopContext(_discovered(*places))
    )
    assert all("s1-operator" not in s.source_ids for s in unread.days[0].stops)


def test_an_unresolved_line_makes_every_day_provisional_naming_it():
    unknown = _candidate("Bardo", 70.0, resolved=False)
    context = StopContext(_discovered())
    variants = propose_variants(_view(100, {49: 2}), _request(), PACING, [2], [unknown], context)

    for variant in variants:
        for day in variant.days:
            assert day.provisional is True
            assert any(unknown.candidate_id in note for note in day.uncertainties)


def test_the_route_lists_its_windows_once_with_their_strength():
    view = _view(80)
    for b in view:
        b.counts["food"] = 4  # a background of about 4.1 per occupied kilometre
    view[30].counts["food"] = 7  # a weak cluster on day 1: enough for an hour, ratio 1.7
    view[70].counts["food"] = 12  # a strong one on day 2: ratio 2.9
    view[49].counts["overnight"] = 2
    view[49] = ViewBin(**{**view[49].__dict__, "overnight_offset_m": 200.0})
    context = StopContext(_discovered(_food(30.5, 1)))
    variant = propose_variants(view, _request(), PACING, [2], context=context)[0]
    windows = route_windows(view, context.discovered)

    def passed(day):
        return [
            w
            for w in windows
            if w.category == "food" and w.from_km < day.end_km and w.to_km > day.start_km
        ]

    first, second = variant.days
    (weak,) = passed(first)
    (strong,) = passed(second)
    assert weak.peak_ratio < 2.0 < strong.peak_ratio  # both kept; the reader weighs them
    assert strong.count >= 12
    assert strong.source_ids == ["osm-food-1"]
    assert not [w for w in windows if w.category == "overnight"]
    # Stored once on the proposal, not per day of every variant.
    assert "windows" not in variant.day_characteristics[0].model_dump()


# --- §6 adjusts the selected variant (D-60) ----------------------------


def _adjust(action: str, osm_id: int, break_id: str = "d1-meal-2.00h", **extra) -> BreakAdjustment:
    return BreakAdjustment(
        break_id=break_id,
        action=action,
        osm_type="node",
        osm_id=osm_id,
        reason="The agent's reason.",
        **extra,
    )


def _two_cafes() -> StopContext:
    """The meal at km 40 (d1-meal-2.00h of an 80 km day at 20 km/h) has two places in reach."""
    return StopContext(_discovered(_food(40.3, 1, name="Bar"), _food(40.8, 2, name="Bistro")))


def _meal(variant):
    return _stops_by_kind(variant.days[0])["meal"]


def test_a_declined_place_is_replaced_and_the_break_keeps_its_minutes():
    context = _two_cafes()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    assert _meal(named).name == "Bar"

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("decline", 1)]
    )

    assert issues == []
    assert _meal(adjusted).name == "Bistro"
    assert _meal(adjusted).duration_min == _meal(named).duration_min
    assert adjusted.days[0].schedule["riding_day_h"] == named.days[0].schedule["riding_day_h"]
    assert adjusted.days[0].schedule["placement"]["adjustments"][0]["action"] == "decline"


def test_a_place_the_request_declines_is_never_placed():
    """A recorded run: declined_places reached only save-research-plan."""
    context = _two_cafes()
    request = _request()
    request.preferences.declined_places = ["node/1"]

    named, _ = propose_variants(_view(80), request, PACING, [1], context=context)

    assert _meal(named).name == "Bistro"


def test_a_settled_place_is_a_decision_at_the_breaks_own_minutes():
    context = _two_cafes()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("settle", 2, minutes=20)]
    )

    assert issues == []
    meal = _meal(adjusted)
    assert meal.name == "Bistro"
    assert meal.placement.placed_by == "decision"
    assert meal.placement.candidates_in_reach is None  # nothing was ranked
    assert meal.duration_min == _meal(named).duration_min


def test_a_break_settled_past_its_mark_arrives_when_its_place_is_reached():
    """A recorded run: Tkalnia at km 39.4 kept the 12:15 of a break marked at km 36.0."""
    far = _food(43.4, 3, name="Tkalnia")
    context = StopContext(_discovered(_food(40.3, 1, name="Bar"), far))
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    marked = _meal(named)

    adjusted, _ = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("settle", 3)]
    )

    meal = _meal(adjusted)
    assert meal.name == "Tkalnia"
    assert meal.at_km == pytest.approx(43.4)
    clock = lambda hhmm: int(hhmm[:2]) * 60 + int(hhmm[3:])
    # 3.1 km past the Bar at 3 riding minutes a km: about nine minutes later.
    assert clock(meal.arrival) - clock(marked.arrival) == pytest.approx(9, abs=1)


def test_a_break_settled_to_a_detour_longer_than_its_minutes_is_said():
    """Route 2: Dino settled 705 m off the track raised nothing (D-86)."""
    context = StopContext(
        # Inside the meal's window (km 40, 15 riding minutes either side), far off the track.
        _discovered(_food(40.3, 1, name="Bar"), _food(44.0, 3, name="Far", offset_m=8000.0))
    )
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("settle", 3)]
    )

    meal = _meal(adjusted)
    assert meal.placement.within_stop_time is False
    assert meal.detour_min == pytest.approx(48.0)  # 2 x 8 km at 20 km/h, past a 45-min meal
    (issue,) = [i for i in issues if i.code == "detour_exceeds_stop_time"]
    assert issue.severity == "warning"
    assert issue.detail["detour_min"] > issue.detail["minutes"]
    # The day's time holds the detour, as riding.
    assert adjusted.days[0].schedule["assumptions"]["stop_detours"]["minutes"] == pytest.approx(
        sum(s.detour_min or 0 for s in adjusted.days[0].stops)
    )


def test_a_stop_after_a_detour_arrives_later_by_that_detour():
    """A recorded run: Pałac Kornów read 13:11, 13:14 with the earlier detours."""
    # Inside the meal's window (km 40, 15 riding minutes either side).
    near = StopContext(_discovered(_food(44.0, 3, name="Near", offset_m=50.0)))
    far = StopContext(_discovered(_food(44.0, 3, name="Far", offset_m=5500.0)))
    clock = lambda hhmm: int(hhmm[:2]) * 60 + int(hhmm[3:])
    arrivals = {}
    for label, context in (("near", near), ("far", far)):
        named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
        adjusted, _ = adjust_variant(
            _view(80), named, _request(), PACING, [], context, [_adjust("settle", 3)]
        )
        meal = _meal(adjusted)
        (after,) = [s for s in adjusted.days[0].stops if s.at_km > meal.at_km]
        arrivals[label] = (meal, after)

    near_meal, near_after = arrivals["near"]
    far_meal, far_after = arrivals["far"]
    # The meal itself is reached at the same time; its own detour is after it.
    assert near_meal.arrival == far_meal.arrival
    extra = far_meal.detour_min - near_meal.detour_min  # 33.0 - 0.3 minutes
    assert clock(far_after.arrival) - clock(near_after.arrival) == pytest.approx(extra, abs=1)


def test_a_break_the_rule_matches_past_its_mark_arrives_when_its_place_is_reached():
    """Route 2: Rabat at km 48.08 kept the 10:24 of a meal marked at km 44.0."""
    unplaced, _ = propose_variants(
        _view(80), _request(), PACING, [1], context=StopContext(_discovered())
    )
    matched, _ = propose_variants(
        _view(80),
        _request(),
        PACING,
        [1],
        context=StopContext(_discovered(_food(43.0, 1, name="Far"))),
    )

    position, meal = _meal(unplaced), _meal(matched)
    assert position.placement is not None and position.placement.within_stop_time is None
    assert position.placement.placed_by == "effort" and meal.name == "Far"
    assert meal.placement.placed_by == "effort"
    clock = lambda hhmm: int(hhmm[:2]) * 60 + int(hhmm[3:])
    # 3.0 km past the mark at 3 riding minutes a km: about nine minutes later.
    assert clock(meal.arrival) - clock(position.arrival) == pytest.approx(9, abs=1)


def test_a_visit_longer_than_its_break_is_the_riders_question_and_adds_nothing():
    context = _two_cafes()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("settle", 2, minutes=120)]
    )

    (issue,) = issues
    assert issue.code == "visit_exceeds_break"
    assert issue.detail["extra_minutes"] == 120 - _meal(named).duration_min
    assert adjusted.days[0].schedule["riding_day_h"] == named.days[0].schedule["riding_day_h"]
    assert adjusted.days[0].schedule["stop_addition_minutes"] == 0


def test_the_area_variants_break_is_settled_to_one_of_its_options():
    context = _two_cafes()
    _, area = propose_variants(_view(80), _request(), PACING, [1], context=context)
    assert _meal(area).span is not None

    adjusted, _ = adjust_variant(
        _view(80), area, _request(), PACING, [], context, [_adjust("settle", 2)]
    )

    assert _meal(adjusted).span is None
    assert _meal(adjusted).name == "Bistro"
    assert adjusted.area_based is True  # the other breaks stay areas where they can


def test_an_adjustment_naming_what_the_variant_does_not_hold_applies_nothing():
    context = _two_cafes()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    adjusted, issues = adjust_variant(
        _view(80),
        named,
        _request(),
        PACING,
        [],
        context,
        [_adjust("decline", 1, break_id="d1-rest-9.00h"), _adjust("settle", 77)],
    )

    assert adjusted is None
    assert [i.code for i in issues] == ["break_not_found", "adjusted_place_not_discovered"]


def test_an_approved_visit_counts_once_through_proposal_and_adjustment():
    """The regression: one visit, its minutes once, its stop once."""
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    context = StopContext(
        _discovered(
            _place(20.1, "attraction", 1, name="Zamek Grodno"),
            _food(40.3, 2, name="Bar"),
            _food(40.8, 3, name="Bistro"),
        )
    )
    without, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    named, _ = propose_variants(_view(80), _request(), PACING, [1], [visit], context)
    adjusted, _ = adjust_variant(
        _view(80), named, _request(), PACING, [visit], context, [_adjust("decline", 2)]
    )

    for variant in (named, adjusted):
        day = variant.days[0]
        assert day.schedule["stop_addition_minutes"] == 120
        assert [s.candidate_id for s in day.stops].count(visit.candidate_id) == 1
        # The visit sits within A-18's stretch of the first rest break and is
        # longer, so it takes that break's place (D-63): the day gains the
        # visit's two hours less the break it absorbed, never both.
        absorbed = day.schedule["assumptions"]["stop_budget"]["absorbed_minutes"]
        assert absorbed > 0
        assert day.schedule["riding_day_h"] == pytest.approx(
            without.days[0].schedule["riding_day_h"] + 2.0 - absorbed / 60.0
        )


def test_a_rider_visit_takes_the_place_of_the_rest_break_beside_it():
    """A recorded run: a 60-minute fortress visit was followed by the 1 h rest 400 m on."""
    visit = _candidate("Twierdza", 18.0, minutes=60)  # the 1 h mark is km 20 at 20 km/h
    context = StopContext(
        _discovered(
            _place(18.0, "attraction", 1, name="Twierdza"),
            _place(19.9, "attraction", 2, name="Fort Rogowy"),
            _food(32.0, 3, name="Bar"),
        )
    )
    without, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    named, _ = propose_variants(_view(80), _request(), PACING, [1], [visit], context)

    before = [s["kind"] for s in without.days[0].schedule["stops"]]
    after = [s["kind"] for s in named.days[0].schedule["stops"]]
    assert before.count("rest") == after.count("rest") + 1
    assert before.count("meal") == after.count("meal")
    assert "Fort Rogowy" not in [s.name for s in named.days[0].stops]
    # The visit at 0.9 h resets the break clock (D-85): the next
    # break is due at 1.9 h and folds into the 2 h meal, so none falls 400 m on.
    assert not [
        s for s in named.days[0].schedule["stops"] if s["kind"] == "rest" and s["at_km"] < 30
    ]


def test_a_break_keeps_its_id_when_a_rider_stop_absorbs_the_one_before_it():
    """A number shifted here (break 2 became break 1); the id names the mark, so it holds."""
    visit = _candidate("Twierdza", 18.0, minutes=60)
    context = StopContext(
        _discovered(_place(18.0, "attraction", 1, name="Twierdza"), _food(40.3, 3, name="Bar"))
    )
    without, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    named, _ = propose_variants(_view(80), _request(), PACING, [1], [visit], context)

    ids = [s["break_id"] for s in without.days[0].schedule["stops"]]
    kept = [s["break_id"] for s in named.days[0].schedule["stops"]]
    assert ids[0] == "d1-rest-1.00h" and ids[0] not in kept
    assert set(kept) == set(ids[1:])
    assert _meal(named).break_id == "d1-meal-2.00h"
    assert next(s for s in named.days[0].stops if s.name == "Twierdza").break_id is None

    # An adjustment written against the first proposal still lands on its break,
    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [visit], context, [_adjust("decline", 3)]
    )
    assert issues == [] and _meal(adjusted).name != "Bar"
    # and one about the absorbed break is refused rather than landing on another.
    refused, issues = adjust_variant(
        _view(80),
        named,
        _request(),
        PACING,
        [visit],
        context,
        [_adjust("decline", 3, break_id="d1-rest-1.00h")],
    )
    assert refused is None and [i.code for i in issues] == ["break_not_found"]


def test_a_variant_day_carries_its_clock_times_as_the_report_reads_them():
    """D-61: the report reads finish_time and day_end_time off the plan's day."""
    (variant,) = propose_variants(_view(60), _request(), PACING, [1])
    schedule = variant.days[0].schedule

    assert schedule["start_time"] == "09:00"
    assert schedule["riding_start_time"] == "09:00"
    hours = schedule["riding_day_h"]
    expected = f"{9 + int(hours):02d}:{round((hours % 1) * 60):02d}"
    assert schedule["finish_time"] == expected
    assert schedule["day_end_time"] == expected  # nothing is done off the bike after


def test_a_visit_before_the_ride_arrives_when_the_day_starts():
    """Route 2: a 20-minute walk from 08:00 arrived at 08:20, its end."""
    walk = _candidate("Stare Miasto", 0.0, minutes=20)
    context = StopContext(_discovered(_place(0.0, "attraction", 1, name="Stare Miasto")))
    (variant,) = propose_variants(_view(60), _request(), PACING, [1], [walk], context)[:1]

    day = variant.days[0]
    assert day.schedule["riding_start_time"] == "09:20"
    (stop,) = [s for s in day.stops if s.name == "Stare Miasto"]
    assert stop.arrival == "09:00"


# --- a break's position read against what is near it (D-65) -------------


def _cluster_behind_the_meal(*extra: Place) -> StopContext:
    """The meal mark at km 40 takes the one cafe there; three sit at km 36, 4 km back."""
    return StopContext(
        _discovered(
            _food(40.3, 1, name="Bar"),
            _food(36.2, 11, name="A"),
            _food(36.5, 12, name="B"),
            _food(36.8, 13, name="C"),
            *extra,
        )
    )


def test_a_named_variants_break_reads_the_better_kilometre_within_reach():
    named, _ = propose_variants(
        _view(80), _request(), PACING, [1], context=_cluster_behind_the_meal()
    )

    meal = _meal(named)
    assert meal.name == "Bar"  # the reading changes nothing
    (where,) = meal.alternatives
    assert where.span.from_km == 36.0 and where.span.category == "food"
    assert where.span.count == 3
    assert where.at_km == pytest.approx(36.5)
    # From the mark at km 40 to the middle of km 36-37: 3.5 km at 3 riding minutes a
    # km, inside A-18's 15 minutes.
    assert "3.5 km back, 10 riding minutes" in where.notes
    assert "against 1 food at km 40-41" in where.notes


def test_the_area_variants_break_carries_no_reading():
    """An area break already offers its stretch; a reading would repeat it."""
    _, area = propose_variants(
        _view(80), _request(), PACING, [1], context=_cluster_behind_the_meal()
    )

    assert _meal(area).span is not None
    assert all(option.span is None for option in _meal(area).alternatives)  # its options only


def test_the_riders_priority_orders_the_reading_and_excludes_nothing():
    shops = [_place(43.0 + i / 10, "supplies", 30 + i, name=f"Shop {i}") for i in range(2)]
    context = _cluster_behind_the_meal(*shops)
    plain, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    context = StopContext(context.discovered, priority=("supplies",))
    prioritised, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    assert _meal(plain).alternatives[0].span.from_km == 36.0  # three food beat two shops
    assert _meal(prioritised).alternatives[0].span.from_km == 43.0  # the rider's priority
    assert _meal(prioritised).name == _meal(plain).name  # placement unchanged


def _move(at_km: float, break_id: str = "d1-meal-2.00h") -> BreakAdjustment:
    return BreakAdjustment(break_id=break_id, action="move", at_km=at_km, reason="Food is there.")


def test_a_moved_break_is_placed_from_its_new_kilometre_at_its_own_minutes():
    context = _cluster_behind_the_meal()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    later = [s for s in named.days[0].stops if s.at_km and s.at_km > 50]

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(36.5)]
    )

    assert issues == []
    meal = _meal(adjusted)
    assert meal.name in {"A", "B", "C"}
    assert meal.duration_min == _meal(named).duration_min
    assert "Moved by the agent" in meal.notes
    assert adjusted.days[0].schedule["riding_day_h"] == named.days[0].schedule["riding_day_h"]
    after = [s for s in adjusted.days[0].stops if s.at_km and s.at_km > 50]
    assert [s.arrival for s in after] == [s.arrival for s in later]  # later marks kept


def test_a_move_beyond_the_stretch_or_outside_the_day_applies_nothing():
    context = _cluster_behind_the_meal()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(20.0), _move(95.0)]
    )

    assert adjusted is None
    assert [i.code for i in issues] == ["move_beyond_stretch", "move_outside_the_day"]


def test_an_adjustments_fields_must_match_its_action():
    with pytest.raises(ValueError, match="at_km"):
        BreakAdjustment(break_id="d1-rest-1.00h", action="move", reason="r")
    with pytest.raises(ValueError, match="osm_type"):
        BreakAdjustment(break_id="d1-rest-1.00h", action="settle", reason="r")
    with pytest.raises(ValueError, match="kilometre, not a place"):
        BreakAdjustment(
            break_id="d1-rest-1.00h",
            action="move",
            at_km=3.0,
            osm_type="node",
            osm_id=1,
            reason="r",
        )


# --- the sun's times on a day (D-75) ---------------------------------------------


def _ZMIGROD(km: float) -> tuple[float, float]:
    return 51.47, 16.91


def _daylight_day(length_km: int, on: date, **request):
    request = _request().model_copy(
        update={"start_date": on, "time_zone": "Europe/Warsaw", **request}
    )
    (variant,) = propose_variants(_view(length_km), request, PACING, [1])
    return with_daylight(variant, request, _ZMIGROD).days[0].schedule


def test_a_day_carries_the_suns_times_on_its_date():
    schedule = _daylight_day(60, date(2026, 6, 21))
    daylight = schedule["daylight"]

    assert daylight["known"] is True
    assert daylight["date"] == "2026-06-21"
    assert daylight["sunrise"] < "05:00" and daylight["sunset"] > "21:00"
    assert daylight["civil_dusk"] > daylight["sunset"]
    assert "finish_after_dusk" not in {v["code"] for v in schedule["violations"]}


def test_riding_past_civil_dusk_is_a_hint_with_the_three_times():
    """Daylight is a hint, never a limit (D-75): the info carries what the agent words."""
    schedule = _daylight_day(140, date(2026, 11, 16))

    (issue,) = [v for v in schedule["violations"] if v["code"] == "finish_after_dusk"]
    assert issue["severity"] == "info"
    assert issue["detail"]["finish_time"] == schedule["finish_time"]
    assert issue["detail"]["civil_dusk"] < schedule["finish_time"]
    assert issue["detail"]["civil_dusk"] == schedule["daylight"]["civil_dusk"]
    assert issue["detail"]["sunset"] == schedule["daylight"]["sunset"]
    assert "lights" not in issue["message"] and "?" not in issue["message"]


def test_the_suns_times_are_unknown_without_a_zone_a_date_or_a_track():
    (variant,) = propose_variants(_view(60), _request(), PACING, [1])

    no_zone = with_daylight(variant, _request(), _ZMIGROD).days[0].schedule["daylight"]
    assert no_zone == {"known": False, "reason": no_zone["reason"]}
    assert "time_zone" in no_zone["reason"]

    zoned = _request().model_copy(update={"time_zone": "Europe/Warsaw"})
    no_track = with_daylight(variant, zoned, None).days[0].schedule["daylight"]
    assert "track" in no_track["reason"]

    undated = zoned.model_copy(update={"start_date": None})
    no_date = with_daylight(variant, undated, _ZMIGROD).days[0].schedule["daylight"]
    assert "start_date" in no_date["reason"]


def test_a_settlement_names_a_window_and_never_makes_one():
    """D-83: a label category is left out of route_windows."""
    dense = {"food": 6, "settlement": 6}
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts=dense if 20 <= km < 23 else {"food": 0, "settlement": 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(60)
    ]
    found = route_windows(view, Discovered(places=[], radius_m={}, source_ids={}))

    assert {w.category for w in found} == {"food"}


def test_a_window_is_called_by_the_settlement_in_it_and_unlabelled_where_none_was_searched():
    """D-83: the label is span membership; not searched is None, not no town."""
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts={"food": 6} if 20 <= km < 23 else {"food": 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(60)
    ]
    town = _place(21.5, "settlement", 9, name="Bielawa", tags={"place": "town"})
    bar = _food(21.2, 1, name="Bar")
    searched = Discovered(
        places=[town, bar],
        radius_m={"food": 1200.0, "settlement": 1500.0},
        source_ids={},
    )

    (window,) = route_windows(view, searched)
    assert window.settlements == ["Bielawa"]
    assert window.near["food"].count == 1 and window.near["food"].names == ["Bar"]
    assert "settlement" not in window.near

    unsearched = Discovered(places=[bar], radius_m={"food": 1200.0}, source_ids={})
    (window,) = route_windows(view, unsearched)
    assert window.settlements is None


def test_a_point_stop_takes_the_nearest_town_and_an_area_break_its_span():
    town = _place(30.2, "settlement", 9, name="Pieszyce", tags={"place": "town"})
    village = _place(34.0, "settlement", 8, name="Kamionki", tags={"place": "village"})
    discovered = Discovered(
        places=[town, village, _food(30.1, 1, name="Bar")],
        radius_m={"food": 1200.0, "settlement": 1500.0},
        source_ids={},
    )
    point = PlannedStop(name="Bar", kind="meal", at_km=30.1)
    area = PlannedStop(
        name="Area",
        kind="rest",
        at_km=32.0,
        span=StopSpan(from_km=29.0, to_km=35.0, category="food", count=1),
    )

    labelled_point, labelled_area = label_stops([point, area], discovered)

    assert labelled_point.settlements == ["Pieszyce"]
    assert labelled_point.near["food"].names == ["Bar"]
    assert labelled_area.settlements == ["Pieszyce", "Kamionki"]


def test_a_stop_in_a_settlement_with_nothing_mapped_says_so_in_its_notes():
    discovered = Discovered(
        places=[_place(30.2, "settlement", 9, name="Jemna", tags={"place": "village"})],
        radius_m={"food": 1200.0, "supplies": 1500.0, "settlement": 1500.0},
        source_ids={},
    )
    stop = PlannedStop(name="rest at km 30", kind="rest", at_km=30.0, derived=True, notes="x.")

    (labelled,) = label_stops([stop], discovered)

    assert labelled.notes == "x. Jemna: a mapped settlement, nothing mapped in it."
    assert labelled.near["food"].count == 0


def test_a_stop_resolved_to_a_town_is_called_by_the_town():
    town = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", "lunch in Bielawa"),
        reading=StopReading(
            field="mandatory_stops", line="lunch in Bielawa", kind="meal", settlement="Bielawa"
        ),
        outcome=PositionResolution(at_km=44.6, settlement="Bielawa"),
    )
    (variant,) = propose_variants(_view(80), _request(), PACING, [1], candidates=[town])

    (addition,) = variant.days[0].schedule["stop_additions"]
    assert addition["name"] == "Bielawa"


def test_a_stop_resolved_to_a_town_cites_the_source_its_node_came_from():
    """Run `20261118T172107Z`: the Bardo walk cited nothing, `claims_have_sources` warned."""
    line = "30min in Bardo to see the Town"
    walk = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, kind="attraction", settlement="Bardo", at_km=0.0
        ),
        outcome=PositionResolution(at_km=0.0, settlement="Bardo"),
    )
    town = _place(0.52, "settlement", 9, name="Bardo", tags={"place": "town"})
    context = StopContext(_discovered(town))

    named, _ = propose_variants(_view(80), _request(), PACING, [1], [walk], context)

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == walk.candidate_id]
    assert (stop.name, stop.at_km) == ("Bardo", 0.0)
    assert stop.source_ids == ["osm-settlement-1"]
    # At the route's start, the walk is before the ride, not a break in it.
    (addition,) = named.days[0].schedule["stop_additions"]
    assert addition["position"] == "before_ride"
    assert stop.detour_min == 0.0  # over a settlement the stop is on the route (D-86)


def test_the_days_riding_time_holds_the_detours_to_its_stops():
    """D-86: a stop's time is its minutes plus the ride out and back."""
    near = StopContext(_discovered(_food(40.3, 1, name="Bar", offset_m=20.0)))
    off = StopContext(_discovered(_food(40.3, 1, name="Bar", offset_m=2000.0)))
    by_track, _ = propose_variants(_view(80), _request(), PACING, [1], context=near)
    off_track, _ = propose_variants(_view(80), _request(), PACING, [1], context=off)

    meal = _meal(off_track)
    assert meal.name == "Bar" and meal.detour_min == pytest.approx(12.0)  # 2 x 2 km at 20 km/h
    extra = meal.detour_min - _meal(by_track).detour_min
    assert off_track.days[0].schedule["riding_time_h"] == pytest.approx(
        by_track.days[0].schedule["riding_time_h"] + extra / 60.0, abs=0.01
    )


# --- what a change takes away (D-89) -----------------------------------


def _rabat_context(*extra: Place) -> StopContext:
    """Route 2's first stretch, scaled to an 80 km day at 20 km/h: Rabat, the one shop
    before the meal, beside the rest mark at km 20; a pond shore 6 km on."""
    return StopContext(
        _discovered(
            _place(20.3, "supplies", 21, name="Rabat", tags={"shop": "convenience"}),
            _place(26.0, "attraction", 22, name="Staw", tags={"tourism": "viewpoint"}),
            _food(40.3, 23, name="Bar"),
            *extra,
        )
    )


def test_a_move_off_the_only_shop_is_a_finding_naming_the_shop_and_the_stretch():
    """A run on route 2 moved break 1 from Rabat (km 22.3) to a pond shore."""
    context = _rabat_context()
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)
    rest = next(s for s in named.days[0].stops if s.break_id == "d1-rest-1.00h")
    assert rest.placement.place_ref == "node/21"  # the rule took Rabat

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(25.0, "d1-rest-1.00h")]
    )

    moved = next(s for s in adjusted.days[0].stops if s.break_id == "d1-rest-1.00h")
    assert moved.placement.place_ref == "node/22"
    (issue,) = [i for i in issues if i.code == "only_service_removed"]
    assert issue.severity == "warning"
    assert issue.detail["ref"] == "node/21" and issue.detail["stretch_km"] == [0.0, 26.0]
    assert issue.detail["change"] == "break d1-rest-1.00h was moved to km 25"
    assert "Rabat" in issue.message


def test_a_move_that_leaves_another_shop_in_the_stretch_is_no_finding():
    context = _rabat_context(_place(12.0, "supplies", 24, name="Sklep"))
    named, _ = propose_variants(_view(80), _request(), PACING, [1], context=context)

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(25.0, "d1-rest-1.00h")]
    )

    moved = next(s for s in adjusted.days[0].stops if s.break_id == "d1-rest-1.00h")
    assert moved.placement.place_ref == "node/22"  # moved off Rabat all the same
    assert "only_service_removed" not in {i.code for i in issues}


def test_a_rider_stop_absorbing_the_rest_beside_the_only_shop_is_a_finding():
    """20261118T111127Z: the rider's Platforma stop (km 24.0) absorbed the rule rest at Rabat."""
    platforma = _candidate("Platforma widokowa, 5 min", 23.0, minutes=5)
    context = _rabat_context()

    (variant,) = [
        v
        for v in propose_variants(_view(80), _request(), PACING, [1], [platforma], context)
        if not v.area_based
    ]

    stops = variant.days[0].stops
    assert "d1-rest-1.00h" not in {s.break_id for s in stops}
    placement = variant.days[0].schedule["placement"]
    (issue,) = [i for i in placement["issues"] if i["code"] == "only_service_removed"]
    assert issue["detail"]["ref"] == "node/21"
    assert issue["detail"]["change"].startswith("the rest mark due at km 20.0 folded into")


# --- where a stop's minutes come from (D-90) ---------------------------------


def _line(line: str, at_km: float, osm_id: int, minutes=None, sources=()) -> StopCandidate:
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops",
            line=line,
            name=line,
            kind="attraction",
            minutes=minutes,
            minutes_source_ids=list(sources),
        ),
        outcome=PlaceResolution(
            osm_type="node", osm_id=osm_id, category="attraction", at_km=at_km, offset_m=50.0
        ),
    )


def test_each_stop_says_where_its_minutes_came_from():
    """Decision 6's three rows and the effort model, on one 120 km day at 20 km/h."""
    lines = [
        _line("Kościół, 20 min", 10.0, 1, minutes=20),
        _line("Twierdza, 45 min, as the site states", 30.0, 2, minutes=45, sources=["web-1"]),
        _line("Krzyż", 70.0, 3),
    ]
    context = StopContext(
        _discovered(
            *(
                _place(km, "attraction", i, name=f"P{i}")
                for i, km in ((1, 10.0), (2, 30.0), (3, 70.0))
            )
        )
    )
    (variant,) = [
        v
        for v in propose_variants(_view(120), _request(), PACING, [1], lines, context)
        if not v.area_based
    ]

    by_name = {s.name: s for s in variant.days[0].stops}
    assert (by_name["Kościół, 20 min"].minutes_origin, by_name["Kościół, 20 min"].duration_min) == (
        "rider",
        20.0,
    )
    sourced = by_name["Twierdza, 45 min, as the site states"]
    assert (sourced.minutes_origin, sourced.duration_min) == ("source", 45.0)
    assert "web-1" in sourced.source_ids
    # A visit with neither figure is ridden past: zero, never the effort share.
    assert (by_name["Krzyż"].minutes_origin, by_name["Krzyż"].duration_min) == ("none", 0.0)
    rest = next(s for s in variant.days[0].stops if s.kind == "rest")
    meal = next(s for s in variant.days[0].stops if s.kind == "meal")
    assert rest.minutes_origin == "effort" and rest.duration_min > 0
    assert meal.minutes_origin == "effort"


def test_a_fold_gives_a_stop_the_longer_lengths_origin():
    """A rider line with no minutes beside the meal mark keeps the meal's share (D-85)."""
    context = StopContext(_discovered(_place(40.0, "attraction", 4, name="Jezioro")))
    (variant,) = [
        v
        for v in propose_variants(
            _view(80), _request(), PACING, [1], [_line("Jezioro", 40.0, 4)], context
        )
        if not v.area_based
    ]

    lake = next(s for s in variant.days[0].stops if s.name == "Jezioro")
    assert "meal" in lake.purposes
    assert (lake.minutes_origin, lake.duration_min) == ("effort", 45.0)


@pytest.mark.parametrize("minutes", [0, 10])
def test_a_lines_stated_minutes_stand_through_a_fold(minutes):
    """Through the proposal: the stop, its note and the day's load (D-85)."""
    context = StopContext(_discovered(_place(40.0, "attraction", 4, name="Jezioro")))
    line = _line("Jezioro", 40.0, 4, minutes=minutes)
    (variant,) = [
        v
        for v in propose_variants(_view(80), _request(), PACING, [1], [line], context)
        if not v.area_based
    ]

    day = variant.days[0]
    lake = next(s for s in day.stops if s.name == "Jezioro")
    assert "meal" in lake.purposes
    assert (lake.minutes_origin, lake.duration_min) == ("rider", float(minutes))
    assert "it keeps" not in lake.notes
    assert day.schedule["stop_addition_minutes"] == minutes


@pytest.mark.parametrize(
    ("kind", "rhythm_minutes", "at_km", "expected"),
    [
        # On the ride, the day's one meal: its share, all 45 of a 3-hour day's food.
        ("meal", None, 30.0, ("effort", 45.0)),
        # Off the ride, in no merge and no share: A-12's meal, as before (D-39).
        ("meal", None, 0.0, ("effort", 30.0)),
        # A meal rhythm's minutes are each meal's, on the ride or off it.
        ("meal", 20.0, 30.0, ("rider", 20.0)),
        ("meal", 20.0, 0.0, ("rider", 20.0)),
        ("food", None, 30.0, ("none", 0.0)),
        ("food", 20.0, 0.0, ("none", 0.0)),
    ],
)
def test_a_meal_line_without_minutes_takes_the_days_meal_length(
    kind, rhythm_minutes, at_km, expected
):
    """A food line stays a line with no figure (D-90)."""
    pacing = PACING
    if rhythm_minutes:
        pacing = replace(
            PACING, meal_every=StopRhythm(every={"minutes": 120}, minutes=rhythm_minutes)
        )
    line = _line("Bar", at_km, 4)
    line = line.model_copy(update={"reading": line.reading.model_copy(update={"kind": kind})})
    context = StopContext(_discovered(_place(at_km, "attraction", 4, name="Bar")))
    (variant,) = [
        v
        for v in propose_variants(_view(80), _request(), pacing, [1], [line], context)
        if not v.area_based
    ]

    day = variant.days[0]
    bar = next(s for s in day.stops if s.name == "Bar")
    assert (bar.minutes_origin, bar.duration_min) == expected
    assert day.schedule["stop_addition_minutes"] == expected[1]
    if kind == "meal":
        assert f"takes the day's meal length, {expected[1]:.0f} minutes" in bar.notes
        assert "it keeps" not in bar.notes
    else:
        assert "counts as 0" in bar.notes


def test_a_rhythm_with_minutes_is_the_riders_and_one_without_is_the_efforts():
    stated = TripPacing(
        speed=SpeedModel(avg_speed_kmh=20.0),
        break_every=StopRhythm(every={"km": 25}, minutes=5),
    )
    unstated = TripPacing(
        speed=SpeedModel(avg_speed_kmh=20.0), break_every=StopRhythm(every={"km": 25})
    )

    (with_minutes,) = propose_variants(_view(80), _request(), stated, [1])
    (without,) = propose_variants(_view(80), _request(), unstated, [1])

    def rests(variant):
        return {
            s["minutes_origin"] for s in variant.days[0].schedule["stops"] if s["kind"] == "rest"
        }

    assert rests(with_minutes) == {"rider"}
    assert rests(without) == {"effort"}


def test_sourced_minutes_need_a_figure():
    with pytest.raises(ValueError, match="names the sources of minutes"):
        StopReading(
            field="mandatory_stops", line="Twierdza", kind="attraction", minutes_source_ids=["w"]
        )


# --- spare time's labelled windows and its typed record (D-68) ------


def test_a_days_room_lists_its_labelled_windows_the_one_it_ends_in_first():
    """Decision 7: the agent proposes "20 min in Pieszyce" against the room listed."""
    dense = {range(20, 23), range(50, 53)}
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts={"food": 6 if any(km in r for r in dense) else 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(60)
    ]
    context = StopContext(
        Discovered(
            places=[
                _place(21.5, "settlement", 9, name="Bielawa", tags={"place": "town"}),
                _place(51.5, "settlement", 10, name="Pieszyce", tags={"place": "town"}),
                _food(21.2, 1, name="Bar"),
                _food(51.2, 2, name="Bistro"),
            ],
            radius_m={"food": 1200.0, "settlement": 1500.0},
            source_ids={},
        )
    )
    request = _request(max_day_duration_h=10.0)
    variant = next(
        v for v in propose_variants(view, request, PACING, [1], context=context) if not v.area_based
    )

    (entry,) = spare_time(variant, request.limits)

    assert entry["outcome"] == "ask"
    assert [w["label"] for w in entry["windows"]] == ["Pieszyce", "Bielawa"]
    assert entry["windows"][0]["categories"] == ["food"]


def test_agreed_minutes_are_placed_by_the_requests_own_stop_lines():
    base = {"title": "T", "track": "t.gpx", "default_start_time": "09:00"}
    taken = {"day": 1, "minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Rynek"]}

    with pytest.raises(ValueError, match="mandatory_stops does not hold"):
        TripRequest(**base, spare_time_taken=[taken])
    with pytest.raises(ValueError, match="in more than one entry"):
        TripRequest(**base, mandatory_stops=["20 min in Rynek"], spare_time_taken=[taken, taken])
    # Released, the line may be gone with the minutes.
    released = TripRequest(**base, spare_time_taken=[{**taken, "released": "Skip it."}])
    assert released.spare_time_taken[0].released == "Skip it."


def test_two_agreements_on_one_day_are_two_entries_each_quoted_whole():
    """The 40-min meal, then 30 min for short stops: merged by hand into one `stated`."""
    base = {"title": "T", "track": "t.gpx", "default_start_time": "09:00"}
    meal = {"day": 1, "minutes": 40, "stated": "40 min for lunch.", "lines": ["40 min lunch"]}
    short = {"day": 1, "minutes": 30, "stated": "use 30min of buffers", "lines": ["5 min Zamek"]}

    request = TripRequest(
        **base, mandatory_stops=["40 min lunch", "5 min Zamek"], spare_time_taken=[meal, short]
    )

    assert [t.stated for t in request.spare_time_taken] == [
        "40 min for lunch.",
        "use 30min of buffers",
    ]


def test_the_merge_window_is_a_quarter_hour_of_riding_at_the_detour_speed():
    from gpx_to_trip.stages import AREA_STRETCH_H, merge_window_km

    assert merge_window_km(PACING) == AREA_STRETCH_H * 20.0
    flat = TripPacing(speed=SpeedModel(flat_speed_kmh=16.0))
    assert merge_window_km(flat) == AREA_STRETCH_H * 16.0


def test_the_limit_check_reads_the_day_the_proposal_timed():
    """The plan's day, recomputed, is the one it carries, detours included (D-74, D-86)."""
    shop = _food(20.4, 1, offset_m=700.0)
    context = StopContext(_discovered(shop))
    request = _request()
    fort = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", "20 min at the bar"),
        reading=StopReading(
            field="mandatory_stops", line="20 min at the bar", kind="food", minutes=20
        ),
        outcome=PlaceResolution(
            osm_type=shop.osm_type,
            osm_id=shop.osm_id,
            category=shop.category,
            name=shop.name,
            at_km=shop.at_km,
            offset_m=shop.offset_m,
        ),
    )
    variant = propose_variants(_view(60), request, PACING, [1], [fort], context)[0]
    day = variant.days[0]
    assert day.schedule["assumptions"]["stop_detours"]["minutes"] > 0
    total = day.schedule["total_time_h"]

    def verdict(limit_h: float) -> str:
        limited = request.model_copy(update={"limits": DailyLimits(max_day_duration_h=limit_h)})
        plan = Plan(title="T", request=limited, days=[day], pacing=PACING.assumptions())
        return next(
            c.status for c in validate_plan(plan).checks if c.code == "hard_limits_respected"
        )

    assert verdict(total + 1e-6) == "pass"
    assert verdict(total - 1e-3) == "fail"
