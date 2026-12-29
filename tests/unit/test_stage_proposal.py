"""§4: stage variants proposed from the route view (D-57)."""

from __future__ import annotations

from datetime import date, time

import pytest
from helpers.place_helpers import _place
from helpers.stage_helpers import PACING, _pins, _request, _view

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.request import StopRhythm, Stretch, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.stage.outline import outline
from gpx_to_trip.stage.proposal import DaySchedules, propose_variants
from gpx_to_trip.stage.readings import with_daylight
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.stops import StopContext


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


def _two_cafes() -> StopContext:
    """The meal at km 40 (d1-meal-2.00h of an 80 km day at 20 km/h) has two places in reach."""
    return StopContext(_discovered(_food(40.3, 1, name="Bar"), _food(40.8, 2, name="Bistro")))


def _meal(variant):
    return _stops_by_kind(variant.days[0])["meal"]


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


def _ZMIGROD(km: float) -> tuple[float, float]:
    return 51.47, 16.91


def _daylight_day(length_km: int, on: date, **request):
    request = _request().model_copy(
        update={"start_date": on, "stretches": [Stretch(time_zone="Europe/Warsaw")], **request}
    )
    (variant,) = propose_variants(DaySchedules(_view(length_km), request, PACING), [1])
    return with_daylight(variant, request, _ZMIGROD).days[0].schedule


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


def test_closeness_to_the_preferred_distance_beats_a_denser_area():
    """Preferred 60: the area at km 58-62 beats a denser one at 40; a night ends at its fullest
    bin, the first of equals (D-57)."""
    view = _view(120, {40: 20, 58: 1, 59: 1, 60: 1, 61: 1})
    (line,) = outline(DaySchedules(view, _request(preferred_distance_km=60.0), PACING), [2])

    assert line.days[0].to_km == pytest.approx(59.0)
    assert line.nights == ["area-km58"]


def test_a_split_over_more_than_one_day_waits_for_the_riders_pins():
    """D-103: until every night is pinned the outline is the answer, not a variant."""
    view = _view(120, {59: 2})
    assert (
        propose_variants(DaySchedules(view, _request(preferred_distance_km=60.0), PACING), [2])
        == []
    )

    (variant,) = propose_variants(
        DaySchedules(
            view, _request(preferred_distance_km=60.0), PACING, pins=_pins(view, {1: 60.0})
        ),
        [2],
    )
    assert variant.variant_id == "2d"
    assert variant.days[0].end_km == pytest.approx(60.0)


def test_a_pinned_night_breaking_a_limit_is_proposed_flagged_never_moved():
    """D-103: the rider's night holds; the day says how far over it is."""
    view = _view(170, {60: 1, 90: 4})
    (variant,) = propose_variants(
        DaySchedules(view, _request(max_distance_km=80.0), PACING, pins=_pins(view, {1: 91.0})), [2]
    )

    assert variant.days[0].distance_km == pytest.approx(91.0)
    assert variant.meets_hard_limits is False


def test_a_day_count_with_too_few_areas_has_no_variant():
    assert (
        propose_variants(
            DaySchedules(_view(150), _request(preferred_distance_km=50.0), PACING), [3]
        )
        == []
    )


def test_a_single_day_route_has_one_split_and_no_overnight():
    variants = propose_variants(DaySchedules(_view(60, {30: 5}), _request(), PACING), [1])

    (variant,) = variants
    assert variant.variant_id == "1d"
    assert variant.days[0].overnight is None
    assert variant.day_characteristics[0].overnight is None


def test_a_day_carries_its_dates_times_and_figures():
    climbing = {k: 100.0 if 70 <= k < 75 else 0.0 for k in range(150)}
    view = _view(150, {79: 2, 55: 1}, ascent=lambda km: climbing[km])
    variants = propose_variants(
        DaySchedules(
            view, _request(preferred_distance_km=60.0), PACING, pins=_pins(view, {1: 80.0})
        ),
        [2],
    )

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


def test_a_day_records_its_load_at_the_trips_pace_and_no_pacing_of_its_own():
    (variant,) = propose_variants(DaySchedules(_view(60), _request(), PACING), [1])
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


def test_the_overnight_detour_is_half_on_each_day_it_borders():
    """D-49's twice the straight-line offset, out and back; D-103 the ride out
    ending day 1 and the ride back starting day 2."""
    view = _view(100, {49: 2})
    (variant,) = propose_variants(
        DaySchedules(view, _request(), PACING, pins=_pins(view, {1: 50.0})), [2]
    )

    first, last = variant.days
    assert first.schedule["detour_m"] == pytest.approx(200.0)
    assert first.schedule["distance_km"] == pytest.approx(50.2)
    assert first.distance_km == pytest.approx(50.0)  # the track's own figure is untouched
    assert last.schedule["detour_m"] == pytest.approx(200.0)
    assert last.schedule["distance_km"] == pytest.approx(50.2)
    assert variant.detour_m == pytest.approx(400.0)
    # The plan's area records the offset, so the recheck can count it again.
    assert first.overnight is not None and first.overnight.offset_m == pytest.approx(200.0)


def test_an_area_cites_the_records_its_facts_rest_on():
    """Its places to stay and each category it counts; nothing it does not."""
    view = _view(100, {49: 2})
    pinned = _pins(view, {1: 50.0})
    context = StopContext(_discovered(_food(49.5, 1), _place(49.5, "overnight", 2), _food(10.0, 3)))
    (with_food,) = propose_variants(
        DaySchedules(view, _request(), PACING, context=context, pins=pinned), [2]
    )[:1]

    area = with_food.days[0].overnight
    assert area is not None
    assert area.source_ids == ["osm-food-1", "osm-overnight-1"]


def test_the_riders_stop_adds_its_minutes_to_the_day_it_falls_in():
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    unknown = _candidate("Bardo", 70.0)
    view = _view(100, {49: 2})
    variant = next(
        v
        for v in propose_variants(
            DaySchedules(
                view,
                _request(),
                PACING,
                candidates=[visit, unknown],
                context=StopContext(_discovered()),
                pins=_pins(view, {1: 50.0}),
            ),
            [2],
        )
        if not v.area_based
    )

    first, second = variant.days
    assert first.schedule["stop_addition_minutes"] == 120
    # Bardo, named without minutes, falls at the second day's 1 h mark: the rest
    # mark folds into it and Bardo keeps the break's minutes (D-85).
    (bardo,) = [s for s in second.stops if s.candidate_id == unknown.candidate_id]
    assert bardo.minutes_origin == "effort"
    assert "rest" in bardo.purposes[1:]
    assert second.schedule["stop_addition_minutes"] == bardo.minutes > 0


def test_without_a_pass_no_stop_is_placed_and_no_area_variant_is_added():
    (variant,) = propose_variants(DaySchedules(_view(80), _request(), PACING), [1])

    assert variant.days[0].stops == []
    assert "placement" not in variant.days[0].schedule


def test_a_place_the_request_declines_is_never_placed():
    """A recorded run: declined_places reached only save-research-plan."""
    context = _two_cafes()
    request = _request()
    request.preferences.declined_places = ["node/1"]

    named, _ = propose_variants(DaySchedules(_view(80), request, PACING, context=context), [1])

    assert _meal(named).name == "Bistro"


def test_a_variant_day_carries_its_clock_times_as_the_report_reads_them():
    """D-61: the report reads finish_time and day_end_time off the plan's day."""
    (variant,) = propose_variants(DaySchedules(_view(60), _request(), PACING), [1])
    schedule = variant.days[0].schedule

    assert schedule["start_time"] == "09:00"
    assert schedule["riding_start_time"] == "09:00"
    hours = schedule["riding_day_h"]
    expected = f"{9 + int(hours):02d}:{round((hours % 1) * 60):02d}"
    assert schedule["finish_time"] == expected
    assert schedule["day_end_time"] == expected  # nothing is done off the bike after


def test_a_named_variants_break_reads_the_better_kilometre_within_reach():
    named, _ = propose_variants(
        DaySchedules(_view(80), _request(), PACING, context=_cluster_behind_the_meal()), [1]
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
        DaySchedules(_view(80), _request(), PACING, context=_cluster_behind_the_meal()), [1]
    )

    assert _meal(area).span is not None
    assert all(option.span is None for option in _meal(area).alternatives)  # its options only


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


def test_an_evening_past_civil_dusk_is_a_hint_beside_a_finish_before_it():
    """D-75: riding done by 15:45, two hours in town after it, civil dusk at 16:39."""
    request = _request().model_copy(
        update={
            "start_date": date(2026, 11, 16),
            "default_start_time": time(11, 0),
            "stretches": [Stretch(time_zone="Europe/Warsaw")],
        }
    )
    walk = _read_as(
        _candidate("Town walk after the ride, 120 min", 59.5, minutes=120), "after_ride", day=1
    )
    (variant,) = propose_variants(DaySchedules(_view(60), request, PACING, [walk]), [1])
    schedule = with_daylight(variant, request, _ZMIGROD).days[0].schedule
    codes = [v["code"] for v in schedule["violations"]]

    (issue,) = [v for v in schedule["violations"] if v["code"] == "day_end_after_dusk"]
    assert "finish_after_dusk" not in codes
    assert issue["severity"] == "info"
    assert (
        schedule["finish_time"] <= issue["detail"]["civil_dusk"] < issue["detail"]["day_end_time"]
    )
    assert issue["detail"]["after_ride_minutes"] == 120


def test_a_stop_resolved_to_a_town_is_called_by_the_town():
    town = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", "lunch in Bielawa"),
        reading=StopReading(
            field="mandatory_stops", line="lunch in Bielawa", kind="meal", settlement="Bielawa"
        ),
        outcome=PositionResolution(at_km=44.6, settlement="Bielawa"),
    )
    variant = next(
        v
        for v in propose_variants(
            DaySchedules(
                _view(80), _request(), PACING, candidates=[town], context=StopContext(_discovered())
            ),
            [1],
        )
        if not v.area_based
    )

    (stop,) = [s for s in variant.days[0].stops if s.candidate_id == town.candidate_id]
    assert stop.name == "Bielawa"


def test_a_rider_stop_absorbing_the_rest_beside_the_only_shop_is_a_finding():
    """20261118T111127Z: the rider's Platforma stop (km 24.0) absorbed the rule rest at Rabat."""
    platforma = _candidate("Platforma widokowa, 5 min", 23.0, minutes=5)
    context = _rabat_context()

    (variant,) = [
        v
        for v in propose_variants(
            DaySchedules(_view(80), _request(), PACING, [platforma], context), [1]
        )
        if not v.area_based
    ]

    stops = variant.days[0].stops
    assert "d1-rest-1.00h" not in {s.break_id for s in stops}
    placement = variant.days[0].schedule["placement"]
    (issue,) = [i for i in placement["issues"] if i["code"] == "only_service_removed"]
    assert issue["detail"]["ref"] == "node/21"
    assert issue["detail"]["change"].startswith("the rest mark due at km 20.0 folded into")


def test_a_rhythm_with_minutes_is_the_riders_and_one_without_is_the_efforts():
    stated = TripPacing(
        speed=SpeedModel(avg_speed_kmh=20.0),
        break_every=StopRhythm(every={"km": 25}, minutes=5),
    )
    unstated = TripPacing(
        speed=SpeedModel(avg_speed_kmh=20.0), break_every=StopRhythm(every={"km": 25})
    )

    (with_minutes,) = propose_variants(DaySchedules(_view(80), _request(), stated), [1])
    (without,) = propose_variants(DaySchedules(_view(80), _request(), unstated), [1])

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


def test_agreed_minutes_are_placed_by_the_requests_own_stop_lines():
    base = {"title": "T", "track": "t.gpx", "default_start_time": "09:00"}
    taken = {"minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Rynek"]}

    def day(*entries):
        return {1: {"spare_time_taken": list(entries)}}

    with pytest.raises(ValueError, match="mandatory_stops does not hold"):
        TripRequest(**base, day_terms=day(taken))
    with pytest.raises(ValueError, match="in more than one entry"):
        TripRequest(**base, mandatory_stops=["20 min in Rynek"], day_terms=day(taken, taken))
    # Released, the line may be gone with the minutes.
    released = TripRequest(**base, day_terms=day({**taken, "released": "Skip it."}))
    assert released.for_day(1).spare_time_taken[0].released == "Skip it."


def test_two_agreements_on_one_day_are_two_entries_each_quoted_whole():
    """The 40-min meal, then 30 min for short stops: merged by hand into one `stated`."""
    base = {"title": "T", "track": "t.gpx", "default_start_time": "09:00"}
    meal = {"minutes": 40, "stated": "40 min for lunch.", "lines": ["40 min lunch"]}
    short = {"minutes": 30, "stated": "use 30min of buffers", "lines": ["5 min Zamek"]}

    request = TripRequest(
        **base,
        mandatory_stops=["40 min lunch", "5 min Zamek"],
        day_terms={1: {"spare_time_taken": [meal, short]}},
    )

    assert [t.stated for t in request.for_day(1).spare_time_taken] == [
        "40 min for lunch.",
        "use 30min of buffers",
    ]


def test_the_merge_window_is_a_quarter_hour_of_riding_at_the_detour_speed():
    from gpx_to_trip.constants.pacing import AREA_STRETCH_H

    assert PACING.merge_window_km == AREA_STRETCH_H * 20.0
    flat = TripPacing(speed=SpeedModel(flat_speed_kmh=16.0))
    assert flat.merge_window_km == AREA_STRETCH_H * 16.0


def test_a_country_fact_two_stops_rest_on_is_held_once_on_the_day(monkeypatch):
    """D-101: the stops' hours cite it by id; the day holds it once, with its page."""
    from gpx_to_trip import local_facts
    from gpx_to_trip.models.country_facts import CountryFacts

    source = {
        "url": "https://example.gov.pl/sundays",
        "title": "Trading Sundays 2026",
        "retrieved": "2026-11-20",
        "extracted_from": "page",
    }
    store = CountryFacts.model_validate(
        {
            "country": "PL",
            "rules": {
                "trading_ban": {
                    "covers": ["shop=convenience"],
                    "days": ["sunday"],
                    "source": source,
                }
            },
            "years": {
                "2026": {
                    "trading_sundays": {
                        "dates": [{"date": "2026-12-13", "source": source}],
                        "complete": True,
                        "complete_source": source,
                    }
                }
            },
        }
    )
    monkeypatch.setattr(local_facts, "load", lambda country: store if country == "PL" else None)
    shops = StopContext(
        _discovered(
            _place(20.3, "supplies", 31, name="Sklep A", tags={"shop": "convenience"}),
            _place(40.3, "supplies", 32, name="Sklep B", tags={"shop": "convenience"}),
        )
    )
    request = _request().model_copy(
        update={
            "start_date": date(2026, 11, 22),  # a non-trading Sunday
            "stretches": [Stretch(country="PL", time_zone="Europe/Warsaw")],
        }
    )

    variant, *_ = propose_variants(DaySchedules(_view(80), request, PACING, context=shops), [1])

    day = variant.days[0]
    cited = [
        stop.placement.hours.local_facts
        for stop in day.stops
        if stop.placement is not None and stop.placement.hours is not None
    ]
    assert len([ids for ids in cited if ids]) == 2
    assert cited[0] == cited[1]
    assert [fact.id for fact in day.local_facts] == cited[0]
    assert {fact.url for fact in day.local_facts} == {source["url"]}
    assert all(
        stop.placement.hours.reading == "unknown"
        for stop in day.stops
        if stop.placement is not None and stop.placement.hours is not None
    )


# --- a day's own limits (D-105) ----------------------------------------------


def test_a_days_own_preferred_distance_moves_the_starting_split():
    """Areas at km 40 and 60: an even 60 km pair ends at 60; a short first day of 40 at 40."""
    view = _view(120, {39: 2, 59: 2})
    trip = _request(preferred_distance_km=60.0)
    short_first = TripRequest.model_validate(
        {**trip.model_dump(), "day_terms": {"1": {"limits": {"preferred_distance_km": 40.0}}}}
    )

    (even,) = outline(DaySchedules(view, trip, PACING), [2])
    (short,) = outline(DaySchedules(view, short_first, PACING), [2])

    assert even.days[0].to_km == pytest.approx(60.0)
    assert short.days[0].to_km == pytest.approx(40.0)


def test_each_count_reads_the_values_of_the_days_it_has():
    """Day 3's own 30 km makes the 3-day split 45/45/30 and leaves the 2-day one as it was."""
    view = _view(120, {39: 2, 44: 2, 59: 2, 79: 2, 89: 2})
    trip = _request(preferred_distance_km=45.0)
    short_third = TripRequest.model_validate(
        {**trip.model_dump(), "day_terms": {"3": {"limits": {"preferred_distance_km": 30.0}}}}
    )

    (two, _) = outline(DaySchedules(view, trip, PACING), [2, 3])
    two_own, three_own = outline(DaySchedules(view, short_third, PACING), [2, 3])

    assert two_own.model_dump() == two.model_dump()
    assert [d.to_km for d in three_own.days] == pytest.approx([45.0, 90.0, 120.0])


def test_a_days_own_limit_is_checked_on_that_day_only():
    """Two 60 km days: day 2 at most 50 km breaks its own limit, day 1 is under the trip's 90."""
    view = _view(120, {59: 2})
    request = TripRequest.model_validate(
        {
            **_request(max_distance_km=90.0).model_dump(),
            "day_terms": {"2": {"limits": {"max_distance_km": 50.0}}},
        }
    )

    (variant,) = propose_variants(
        DaySchedules(view, request, PACING, pins=_pins(view, {1: 60.0})), [2]
    )

    errors = {
        day.day: [v["code"] for v in day.schedule["violations"] if v["severity"] == "error"]
        for day in variant.days
    }
    assert errors == {1: [], 2: ["max_distance_exceeded"]}
    assert variant.meets_hard_limits is False


def test_a_fit_is_shared_by_days_under_the_same_terms_only():
    """The same stretch as day 2 and day 3: one fit where their terms agree, two where not."""
    view = _view(60)
    trip = _request(max_distance_km=50.0)
    own = TripRequest.model_validate(
        {**trip.model_dump(), "day_terms": {"3": {"limits": {"max_distance_km": 70.0}}}}
    )

    same = DaySchedules(view, trip, PACING)
    assert same.fit(-1, 59, 2, True) is same.fit(-1, 59, 3, True)
    assert same.fit(-1, 59, 3, True).miss["limit_name"] == "max_distance_km"

    differ = DaySchedules(view, own, PACING)
    assert differ.fit(-1, 59, 2, True).miss["limit_name"] == "max_distance_km"
    assert differ.fit(-1, 59, 3, True).miss is None


@pytest.mark.parametrize(
    "limits",
    [
        {"max_distance_km": 50.0},
        {"max_distance_km": 50.0, "max_ascent_m": 400.0},
        {"max_ascent_m": 400.0, "preferred_distance_km": 40.0},
        {},
    ],
)
def test_a_fit_with_no_time_limit_is_the_schedules_own(limits):
    """Read from the stretch alone, the fit is the one the day's whole schedule gives."""
    view = _view(120, {29: 2, 59: 2, 89: 2}, ascent=lambda km: 5.0 + km % 7)
    timed = _request(**limits, max_day_duration_h=40.0)
    light = DaySchedules(view, _request(**limits), PACING)
    full = DaySchedules(view, timed, PACING)
    for before, end, last in [(-1, 29, False), (29, 89, False), (59, 119, True), (-1, 119, True)]:
        assert light.fit(before, end, 1, last) == full.fit(before, end, 1, last)
    assert not light._evaluated


def test_a_days_own_buffer_times_that_day_only():
    view = _view(120, {59: 2})
    request = TripRequest.model_validate(
        {
            **_request().model_dump(),
            "day_terms": {"2": {"limits": {"buffer_minutes": 0}}},
        }
    )

    (variant,) = propose_variants(
        DaySchedules(view, request, PACING, pins=_pins(view, {1: 60.0})), [2]
    )

    buffers = [day.schedule["buffer_h"] for day in variant.days]
    assert buffers == [PACING.buffer_h, 0.0]


def test_an_after_ride_item_is_the_day_its_reading_names():
    """A walk past the night's km, read as day 1's evening: day 1's, after its ride (D-107)."""
    view = _view(120, {37: 1, 38: 1, 39: 3, 40: 1, 41: 1, 42: 1})
    walk = _read_as(
        _candidate("Walk around the town centre after the ride, 60 min", 41.5, minutes=60),
        "after_ride",
        day=1,
    )

    variant = next(
        v
        for v in propose_variants(
            DaySchedules(
                view,
                _request(),
                PACING,
                [walk],
                StopContext(_discovered()),
                pins=_pins(view, {1: 40.0}),
            ),
            [2],
        )
        if not v.area_based
    )

    first, second = variant.days
    assert first.end_km == pytest.approx(40.0)
    assert _parts(first) == [(walk.candidate_id, "after_ride")]
    assert first.schedule["assumptions"]["off_ride"]["after_ride_minutes"] == 60
    assert not _parts(second)


def _read_as(candidate: StopCandidate, day_part: str, day: int | None = None) -> StopCandidate:
    return candidate.model_copy(
        update={"reading": candidate.reading.model_copy(update={"day_part": day_part, "day": day})}
    )


def _area_day(*stops: StopCandidate, context: StopContext | None = None):
    """Two days, the night at km 40 in the area km 37-43."""
    context = context or StopContext(_discovered())
    view = _view(120, {37: 1, 38: 1, 39: 3, 40: 1, 41: 1, 42: 1})
    variants = propose_variants(
        DaySchedules(view, _request(), PACING, list(stops), context, pins=_pins(view, {1: 40.0})),
        [2],
    )
    return next(v for v in variants if not v.area_based)


def _parts(day) -> list[tuple[str, str]]:
    """The day's rider stops (the additions, D-38) and the part of the day each is in."""
    return [(s.candidate_id, s.day_part) for s in day.stops if s.candidate_id]


def test_a_stop_with_no_part_read_is_on_the_ride_by_its_kilometre():
    """D-107's area default gone: the night's area makes no stop an evening (2026-12-22)."""
    walk = _candidate("Walk, 60 min", 38.5, minutes=60)

    first, second = _area_day(walk).days

    assert _parts(first) == [(walk.candidate_id, "ride")]
    assert "off_ride" not in first.schedule["assumptions"]
    assert not _parts(second)


def test_before_the_ride_in_the_riders_words_is_the_next_mornings():
    # Before the night's km too: the day is the reading's, not the place's.
    castle = _read_as(
        _candidate("Castle before we ride on, 45 min", 38.5, minutes=45), "before_ride", day=2
    )

    first, second = _area_day(castle).days

    assert not _parts(first)
    assert _parts(second) == [(castle.candidate_id, "before_ride")]


def test_after_the_ride_in_the_riders_words_holds_outside_the_area():
    """Żmigród's castle lay 1.5 km before the night's area (2026-12-12): the words decide."""
    castle = _read_as(
        _candidate("Castle after the ride, 20 min", 30.0, minutes=20), "after_ride", day=1
    )
    plain = _candidate("Viewpoint, 10 min", 31.0, minutes=10)

    first = _area_day(castle, plain).days[0]

    assert dict(_parts(first)) == {
        castle.candidate_id: "after_ride",
        plain.candidate_id: "ride",
    }


def test_each_placed_rider_stop_records_its_part_of_the_day():
    walk = _read_as(_candidate("Walk after the ride, 60 min", 38.5, minutes=60), "after_ride", 1)
    viewpoint = _candidate("Viewpoint, 10 min", 20.0, minutes=10)

    variant = _area_day(walk, viewpoint, context=StopContext(_discovered()))

    parts = {s.candidate_id: s.day_part for s in variant.days[0].stops if s.candidate_id}
    assert parts == {walk.candidate_id: "after_ride", viewpoint.candidate_id: "ride"}
    # Reached once the riding ends -- 40 km at 20 km/h, 40 min of stops and
    # their detours from 09:00, 160.6 min rounded up (D-74) -- not at km 38.5:
    # its hours are read at that time (D-107).
    (placed,) = [s for s in variant.days[0].stops if s.candidate_id == walk.candidate_id]
    assert placed.arrival == "11:41"


def test_an_after_ride_stop_is_reached_when_the_riding_ends_to_the_minute():
    """The 2026-12-23 smoke run: «Riding ends 14:29», then the walk after it «arrives 14:28»."""
    walk = _read_as(_candidate("Walk after the ride, 60 min", 38.5, minutes=60), "after_ride", 1)
    viewpoint = _candidate("Viewpoint, 10 min", 20.0, minutes=10.5)  # the riding ends at :30 s

    first = _area_day(walk, viewpoint, context=StopContext(_discovered())).days[0]

    (placed,) = [s for s in first.stops if s.candidate_id == walk.candidate_id]
    assert placed.arrival == first.schedule["end_arrival"]


def test_an_evening_meal_in_the_nights_town_keeps_the_days_own_meal():
    """The first run's rider said yes to a Żmigród meal: the evening's, not the ride's lunch."""
    line = "Evening meal in Żmigród"
    meal = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops",
            line=line,
            kind="meal",
            settlement="Żmigród",
            day_part="after_ride",
            day=1,
        ),
        outcome=PositionResolution(at_km=39.0, settlement="Żmigród"),
    )
    context = StopContext(_discovered(_food(39.2, 5, name="Bar")))

    first = _area_day(meal, context=context).days[0]

    ((name, minutes, position),) = [
        (s.name, s.minutes, s.day_part) for s in first.stops if s.candidate_id
    ]
    assert (name, position) == ("Żmigród", "after_ride")
    assert minutes == 30  # no figure, no meal rhythm: A-12's meal
    assert [s["kind"] for s in first.schedule["stops"]] == ["meal"]  # the ride's own, kept
    (evening,) = [s for s in first.stops if s.candidate_id == meal.candidate_id]
    assert evening.day_part == "after_ride"
    assert [a.name for a in evening.alternatives or []] == ["Bar"]
