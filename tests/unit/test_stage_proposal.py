"""§4: stage variants proposed from the route view (D-57)."""

from __future__ import annotations

from datetime import date, time

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.constants.route import STRATEGIES
from gpx_to_trip.models.request import DailyLimits, StopRhythm, Stretch, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.pacing import SpeedModel, TripPacing
from gpx_to_trip.stage_proposal import propose_variants
from gpx_to_trip.stage_readings import with_daylight
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.stops import StopContext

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
    (variant,) = propose_variants(_view(length_km), request, PACING, [1])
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


def test_without_a_pass_no_stop_is_placed_and_no_area_variant_is_added():
    (variant,) = propose_variants(_view(80), _request(), PACING, [1])

    assert variant.days[0].stops == []
    assert "placement" not in variant.days[0].schedule


def test_a_place_the_request_declines_is_never_placed():
    """A recorded run: declined_places reached only save-research-plan."""
    context = _two_cafes()
    request = _request()
    request.preferences.declined_places = ["node/1"]

    named, _ = propose_variants(_view(80), request, PACING, [1], context=context)

    assert _meal(named).name == "Bistro"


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

    variant, *_ = propose_variants(_view(80), request, PACING, [1], context=shops)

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
