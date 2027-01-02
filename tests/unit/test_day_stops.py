"""A variant's day: its schedule assessed, its stops placed and named (D-58)."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, time
from typing import get_args

import pytest
from helpers.place_helpers import _place
from helpers.stage_helpers import _pins

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.day.stops import label_stops
from gpx_to_trip.models.base import PlaceRef, StopKind
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.request import DailyLimits, StopRhythm, TripRequest
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import PlaceInside, PlannedStop, StopSpan, candidate_id
from gpx_to_trip.stage.proposal import DaySchedules, propose_variants
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.validate import validate_plan
from gpx_to_trip.variants import stops_without_minutes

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


def test_a_break_takes_a_place_in_reach_and_one_with_none_keeps_its_search():
    """80 km at 20 km/h: rests at the first and third hours (km 20, 60), the meal at the second."""
    context = StopContext(_discovered(_food(40.3, 1, name="Bar")))
    named, area = propose_variants(
        DaySchedules(_view(80), _request(), PACING, context=context), [1]
    )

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
    named, area = propose_variants(
        DaySchedules(_view(80), _request(), PACING, context=context), [1]
    )

    assert area.variant_id == "1d-area-based"
    assert named.variant_id == "1d"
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
    assert meal.minutes == _stops_by_kind(named.days[0])["meal"].minutes
    # The rest at km 20 has nothing in its stretch, so it is matched like any other.
    rest = _stops_by_kind(area.days[0])["rest"]
    assert rest.span is None
    assert rest.search is not None


def test_the_riders_resolved_stop_is_a_decided_stop_carrying_its_candidate():
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    context = StopContext(_discovered(_place(20.1, "attraction", 1, name="Zamek Grodno")))
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [visit], context), [1])

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == visit.candidate_id]
    assert stop.minutes == 120
    assert stop.placement is not None
    assert stop.placement.placed_by == "decision"
    assert stop.at_km == pytest.approx(20.1)  # the place's position, not the reading's
    # The plan carries what §3.1 resolved, so the report counts it.
    assert stop.resolution == "place"


def test_a_stop_at_a_place_names_the_discovered_place_it_took():
    """The join from a planned stop to discovery is its placement's ref (D-37, D-40)."""
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    grodno = _place(20.1, "attraction", 1, name="Zamek Grodno")
    context = StopContext(_discovered(grodno))
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [visit], context), [1])

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == visit.candidate_id]
    assert stop.placement is not None and stop.placement.place_ref is not None
    ref = PlaceRef.parse(stop.placement.place_ref)
    assert ref is not None
    assert context.discovered.by_reference()[ref.osm_key] == grodno


def test_a_stop_resolved_to_an_unnamed_place_is_named_as_every_stop_names_it():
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
    named, _ = propose_variants(
        DaySchedules(_view(80), _request(), PACING, [viewpoint], context), [1]
    )

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == viewpoint.candidate_id]
    # survey.place_label, the one labeller every stop path uses, not "attraction at km 42.2".
    assert stop.name == "Unnamed attraction (OSM node/7)"
    # The day holds the rider's stop once, as a stop: no addition beside it (D-38).
    assert "stop_additions" not in named.days[0].schedule


def test_a_stop_research_settled_cites_the_research_sources():
    """A recorded run: the verified fortress cited only the discovery query (D-64)."""
    visit = _candidate("Zamek Grodno", 20.0, minutes=120)
    places = (_place(20.1, "attraction", 1, name="Zamek Grodno"), _food(40.3, 2, name="Bar"))
    research = {("node", 1): ["s1-operator"], ("node", 2): ["s2-menu"]}
    context = StopContext(_discovered(*places), researched=research)
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [visit], context), [1])

    stops = {s.name: s for s in named.days[0].stops}
    assert "s1-operator" in stops["Zamek Grodno"].source_ids
    assert "s2-menu" in stops["Bar"].source_ids
    assert stops["Bar"].placement.placed_by == "effort"

    unread, _ = propose_variants(
        DaySchedules(_view(80), _request(), PACING, [visit], StopContext(_discovered(*places))), [1]
    )
    assert all("s1-operator" not in s.source_ids for s in unread.days[0].stops)


def test_an_unresolved_line_makes_every_day_provisional_naming_it():
    unknown = _candidate("Bardo", 70.0, resolved=False)
    context = StopContext(_discovered())
    variants = propose_variants(
        DaySchedules(_view(100, {49: 2}), _request(), PACING, [unknown], context), [2]
    )

    for variant in variants:
        for day in variant.days:
            assert day.provisional is True
            assert any(unknown.candidate_id in note for note in day.uncertainties)


def test_a_break_the_rule_matches_past_its_mark_arrives_when_its_place_is_reached():
    """Route 2: Rabat at km 48.08 kept the 10:24 of a meal marked at km 44.0."""
    unplaced, _ = propose_variants(
        DaySchedules(_view(80), _request(), PACING, context=StopContext(_discovered())), [1]
    )
    matched, _ = propose_variants(
        DaySchedules(
            _view(80),
            _request(),
            PACING,
            context=StopContext(_discovered(_food(43.0, 1, name="Far"))),
        ),
        [1],
    )

    position, meal = _meal(unplaced), _meal(matched)
    assert position.placement is not None and position.placement.within_stop_time is None
    assert position.placement.placed_by == "effort" and meal.name == "Far"
    assert meal.placement.placed_by == "effort"
    clock = lambda hhmm: int(hhmm[:2]) * 60 + int(hhmm[3:])
    # 3.0 km past the mark at 3 riding minutes a km: about nine minutes later.
    assert clock(meal.arrival) - clock(position.arrival) == pytest.approx(9, abs=1)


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
    without, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [visit], context), [1])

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


def test_a_visit_before_the_ride_arrives_when_the_day_starts():
    """Route 2: a 20-minute walk from 08:00 arrived at 08:20, its end."""
    walk = _candidate("Stare Miasto", 0.0, minutes=20)
    context = StopContext(_discovered(_place(0.0, "attraction", 1, name="Stare Miasto")))
    (variant,) = propose_variants(
        DaySchedules(_view(60), _request(), PACING, [walk], context), [1]
    )[:1]

    day = variant.days[0]
    assert day.schedule["riding_start_time"] == "09:20"
    (stop,) = [s for s in day.stops if s.name == "Stare Miasto"]
    assert stop.arrival == "09:00"


def test_the_riders_priority_orders_the_reading_and_excludes_nothing():
    shops = [_place(43.0 + i / 10, "supplies", 30 + i, name=f"Shop {i}") for i in range(2)]
    context = _cluster_behind_the_meal(*shops)
    plain, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    context = StopContext(context.discovered, priority=("supplies",))
    prioritised, _ = propose_variants(
        DaySchedules(_view(80), _request(), PACING, context=context), [1]
    )

    assert _meal(plain).alternatives[0].span.from_km == 36.0  # three food beat two shops
    assert _meal(prioritised).alternatives[0].span.from_km == 43.0  # the rider's priority
    assert _meal(prioritised).name == _meal(plain).name  # placement unchanged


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


def test_a_stop_in_a_settlement_with_nothing_mapped_is_labelled_with_empty_counts():
    discovered = Discovered(
        places=[_place(30.2, "settlement", 9, name="Jemna", tags={"place": "village"})],
        radius_m={"food": 1200.0, "supplies": 1500.0, "settlement": 1500.0},
        source_ids={},
    )
    stop = PlannedStop(name="rest at km 30", kind="rest", at_km=30.0, derived=True)

    (labelled,) = label_stops([stop], discovered)

    assert labelled.settlements == ["Jemna"]
    assert labelled.near["food"].count == 0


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

    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [walk], context), [1])

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == walk.candidate_id]
    assert (stop.name, stop.at_km) == ("Bardo", 0.0)
    assert stop.source_ids == ["osm-settlement-1"]
    # At the route's start, the walk is before the ride, not a break in it.
    assert stop.day_part == "before_ride"
    assert stop.detour_min == 0.0  # over a settlement the stop is on the route (D-86)


def test_a_town_position_names_its_town_only_when_the_line_names_no_subject():
    """D-83: a line placed at a town holds the town; one naming its own subject keeps that name."""
    town = _place(0.52, "settlement", 9, name="Bardo", tags={"place": "town"})
    lines = {"30min in Bardo to see the Town": None, "Window Rock at Bardo": "Window Rock"}
    candidates = [
        StopCandidate(
            candidate_id=candidate_id("mandatory_stops", line),
            reading=StopReading(
                field="mandatory_stops",
                line=line,
                name=name,
                kind="attraction",
                settlement="Bardo",
                at_km=0.0,
            ),
            outcome=PositionResolution(at_km=0.0, settlement="Bardo"),
        )
        for line, name in lines.items()
    ]

    named, _ = propose_variants(
        DaySchedules(_view(80), _request(), PACING, candidates, StopContext(_discovered(town))),
        [1],
    )

    by_id = {s.candidate_id: s for s in named.days[0].stops}
    walk, rock = (by_id[c.candidate_id] for c in candidates)
    assert (walk.name, walk.town) == ("Bardo", "Bardo")
    assert (rock.name, rock.town) == ("Window Rock", None)


def test_the_days_riding_time_holds_the_detours_to_its_stops():
    """D-86: a stop's time is its minutes plus the ride out and back."""
    near = StopContext(_discovered(_food(40.3, 1, name="Bar", offset_m=20.0)))
    off = StopContext(_discovered(_food(40.3, 1, name="Bar", offset_m=2000.0)))
    by_track, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=near), [1])
    off_track, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=off), [1])

    meal = _meal(off_track)
    assert meal.name == "Bar" and meal.detour_min == pytest.approx(12.0)  # 2 x 2 km at 20 km/h
    extra = meal.detour_min - _meal(by_track).detour_min
    assert off_track.days[0].schedule["riding_time_h"] == pytest.approx(
        by_track.days[0].schedule["riding_time_h"] + extra / 60.0, abs=0.01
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
        for v in propose_variants(DaySchedules(_view(120), _request(), PACING, lines, context), [1])
        if not v.area_based
    ]

    by_name = {s.name: s for s in variant.days[0].stops}
    assert (by_name["Kościół, 20 min"].minutes_origin, by_name["Kościół, 20 min"].minutes) == (
        "rider",
        20.0,
    )
    sourced = by_name["Twierdza, 45 min, as the site states"]
    assert (sourced.minutes_origin, sourced.minutes) == ("source", 45.0)
    assert "web-1" in sourced.source_ids
    # A visit with neither figure is ridden past: zero, never the effort share.
    assert (by_name["Krzyż"].minutes_origin, by_name["Krzyż"].minutes) == ("none", 0.0)
    rest = next(s for s in variant.days[0].stops if s.kind == "rest")
    meal = next(s for s in variant.days[0].stops if s.kind == "meal")
    assert rest.minutes_origin == "effort" and rest.minutes > 0
    assert meal.minutes_origin == "effort"


def test_a_fold_gives_a_stop_the_longer_lengths_origin():
    """A rider line with no minutes beside the meal mark keeps the meal's share (D-85)."""
    context = StopContext(_discovered(_place(40.0, "attraction", 4, name="Jezioro")))
    (variant,) = [
        v
        for v in propose_variants(
            DaySchedules(_view(80), _request(), PACING, [_line("Jezioro", 40.0, 4)], context), [1]
        )
        if not v.area_based
    ]

    lake = next(s for s in variant.days[0].stops if s.name == "Jezioro")
    assert "meal" in lake.purposes
    assert (lake.minutes_origin, lake.minutes) == ("effort", 45.0)


@pytest.mark.parametrize("minutes", [0, 10])
def test_a_lines_stated_minutes_stand_through_a_fold(minutes):
    """Through the proposal: the stop and the day's load (D-85)."""
    context = StopContext(_discovered(_place(40.0, "attraction", 4, name="Jezioro")))
    line = _line("Jezioro", 40.0, 4, minutes=minutes)
    (variant,) = [
        v
        for v in propose_variants(DaySchedules(_view(80), _request(), PACING, [line], context), [1])
        if not v.area_based
    ]

    day = variant.days[0]
    lake = next(s for s in day.stops if s.name == "Jezioro")
    assert "meal" in lake.purposes
    assert (lake.minutes_origin, lake.minutes) == ("rider", float(minutes))
    assert day.schedule["stop_addition_minutes"] == minutes


@pytest.mark.parametrize("minutes", [0, 10])
def test_a_lines_stated_minutes_stand_on_day_two_of_three(minutes):
    """D-85, D-90 on several days: the line's minutes are day 2's alone, through its meal."""
    view = _view(240, {79: 2, 159: 2})
    context = StopContext(_discovered(_place(120.0, "attraction", 4, name="Jezioro")))
    line = _line("Jezioro", 120.0, 4, minutes=minutes)
    (variant,) = [
        v
        for v in propose_variants(
            DaySchedules(
                view,
                _request(days=3),
                PACING,
                [line],
                context,
                pins=_pins(view, {1: 80.0, 2: 160.0}),
            ),
            [3],
        )
        if not v.area_based
    ]

    one, two, three = variant.days
    lake = next(s for s in two.stops if s.name == "Jezioro")
    assert "meal" in lake.purposes
    assert (lake.minutes_origin, lake.minutes) == ("rider", float(minutes))
    assert two.schedule["stop_addition_minutes"] == minutes
    for other in (one, three):
        assert all(s.name != "Jezioro" for s in other.stops)
        assert other.schedule["stop_addition_minutes"] == 0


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
        for v in propose_variants(DaySchedules(_view(80), _request(), pacing, [line], context), [1])
        if not v.area_based
    ]

    day = variant.days[0]
    bar = next(s for s in day.stops if s.name == "Bar")
    assert (bar.minutes_origin, bar.minutes) == expected
    assert day.schedule["stop_addition_minutes"] == expected[1]


@pytest.mark.parametrize("kind", get_args(StopKind))
@pytest.mark.parametrize("minutes", [None, 0, 15])
def test_a_riders_stop_left_at_zero_with_no_length_given_is_reported(kind, minutes):
    """D-90: exactly the stops at 0 nobody chose, wherever in the day the line falls."""
    for at_km in (0.0, 5.0, 16.0, 20.0, 40.0, 63.0, 80.0):
        line = _line("Bar", at_km, 4, minutes=minutes)
        line = line.model_copy(update={"reading": line.reading.model_copy(update={"kind": kind})})
        context = StopContext(_discovered(_place(at_km, "attraction", 4, name="Bar")))
        variants = propose_variants(
            DaySchedules(_view(80), _request(), PACING, [line], context), [1]
        )
        left = [
            v.variant_id
            for v in variants
            for s in v.days[0].stops
            if s.candidate_id == line.candidate_id and s.minutes == 0 and minutes is None
        ]

        issues = stops_without_minutes(variants, [line])

        reported = [row for issue in issues for row in issue.detail["stops"]]
        assert [v for row in reported for v in row["variants"]] == left, at_km
        assert {i.severity for i in issues} <= {"warning"}
        if kind == "meal" or minutes is not None:
            assert issues == []
        elif at_km in (5.0, 80.0):
            assert (reported[0]["line"], reported[0]["day"]) == (line.reading.line, 1)
            assert line.reading.line in issues[0].message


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
    variant = propose_variants(DaySchedules(_view(60), request, PACING, [fort], context), [1])[0]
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


def _night(from_km: float, to_km: float, night_km: float):
    from gpx_to_trip.models.stages import StageArea

    return StageArea(
        area_id=f"area-km{from_km:g}",
        from_km=from_km,
        to_km=to_km,
        night_km=night_km,
        candidates=1,
        isolated=True,
    )


@pytest.mark.parametrize("at_km", [69.5, 72.0])
def test_a_discovered_place_in_a_nights_area_is_the_arriving_days(at_km):
    """D-109: the ranking reads a place's day by the night's area, before or past its km."""
    from gpx_to_trip.day.stops import day_part_on

    lgotka = _night(69.0, 73.0, 71.0)
    assert day_part_on(at_km, 0.0, 71.0, False, lgotka, None) == (True, "after_ride")
    assert day_part_on(at_km, 71.0, 124.0, False, None, lgotka) == (False, None)


def _reading(day_part=None, day=None):
    from gpx_to_trip.models.stop_candidates import StopReading

    return StopReading(
        field="mandatory_stops", line="Zamek", kind="attraction", day_part=day_part, day=day
    )


@pytest.mark.parametrize(
    ("at_km", "day_part", "day", "day_1", "day_2"),
    [
        # Off the ride: the day the reading names, whatever the kilometre.
        (72.0, "after_ride", 1, (True, "after_ride"), (False, None)),
        (69.5, "before_ride", 2, (False, None), (True, "before_ride")),
        # 2026-12-21: Góra Zborów, «add to day 1 post ride activity», km 68.2
        # past day 1's end at 68.0, fell to day 2 by its kilometre.
        (71.2, "after_ride", 1, (True, "after_ride"), (False, None)),
        # On the ride, or no part read: the kilometre picks the day, the
        # night's area aside (D-107's area default gone).
        (69.5, None, None, (True, None), (False, None)),
        (72.0, None, None, (False, None), (True, None)),
        (72.0, "ride", None, (False, None), (True, "ride")),
    ],
)
def test_a_riders_stop_is_its_readings_day_off_the_ride_else_its_kilometres(
    at_km, day_part, day, day_1, day_2
):
    from gpx_to_trip.day.stops import stop_on_day

    reading = _reading(day_part, day)
    assert stop_on_day(at_km, reading, 1, 0.0, 71.0, False) == day_1
    assert stop_on_day(at_km, reading, 2, 71.0, 124.0, False) == day_2


def test_an_off_ride_reading_naming_no_day_is_on_none():
    """A stop candidates document written before readings named the day: no day is inferred."""
    from gpx_to_trip.day.stops import stop_on_day

    reading = _reading("after_ride")
    assert stop_on_day(70.0, reading, 1, 0.0, 71.0, False) == (False, None)
    assert stop_on_day(72.0, reading, 2, 71.0, 124.0, False) == (False, None)


def test_a_days_areas_are_those_holding_its_ends():
    from gpx_to_trip.day.stops import day_areas

    lgotka, rabsztyn = _night(69.0, 73.0, 71.0), _night(123.0, 124.0, 124.0)
    areas = [lgotka, rabsztyn]
    assert day_areas(areas, 0.0, 71.0, last=False) == (None, lgotka)
    assert day_areas(areas, 71.0, 124.0, last=False) == (lgotka, rabsztyn)
    assert day_areas(areas, 124.0, 189.5, last=True) == (rabsztyn, None)


def test_the_places_inside_a_stop_and_the_riders_word_reach_the_planned_stop():
    """D-83: copied from the reading; the stop's own name stays the map's."""
    line = "Radio mast, km 42.2"
    mast = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops",
            line=line,
            kind="attraction",
            at_km=42.2,
            minutes=5,
            called="Radio mast",
            places=[PlaceInside(ref=None, called="the gate")],
        ),
        outcome=PlaceResolution(
            osm_type="node",
            osm_id=7,
            name="Maszt",
            category="attraction",
            at_km=42.21,
            offset_m=80.0,
        ),
    )
    context = StopContext(_discovered(_place(42.21, "attraction", 7)))
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [mast], context), [1])

    (stop,) = [s for s in named.days[0].stops if s.candidate_id == mast.candidate_id]
    assert (stop.name, stop.called) == ("Maszt", "Radio mast")
    assert [place.called for place in stop.places] == ["the gate"]
