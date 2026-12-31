"""§6: the selected variant again, with the adjustments applied (D-60)."""

from __future__ import annotations

from datetime import date, time

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.stage.adjust import adjust_variant
from gpx_to_trip.stage.proposal import DaySchedules, propose_variants
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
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


def _move(at_km: float, break_id: str = "d1-meal-2.00h") -> BreakAdjustment:
    return BreakAdjustment(break_id=break_id, action="move", at_km=at_km, reason="Food is there.")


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


def test_a_declined_place_is_replaced_and_the_break_keeps_its_minutes():
    context = _two_cafes()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    assert _meal(named).name == "Bar"

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("decline", 1)]
    )

    assert issues == []
    assert _meal(adjusted).name == "Bistro"
    assert _meal(adjusted).minutes == _meal(named).minutes
    assert adjusted.days[0].schedule["riding_day_h"] == named.days[0].schedule["riding_day_h"]
    assert adjusted.days[0].schedule["placement"]["adjustments"][0]["action"] == "decline"


def test_a_settled_place_is_a_decision_at_the_breaks_own_minutes():
    context = _two_cafes()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("settle", 2, minutes=20)]
    )

    assert issues == []
    meal = _meal(adjusted)
    assert meal.name == "Bistro"
    assert meal.placement.placed_by == "decision"
    assert meal.placement.candidates_in_reach is None  # nothing was ranked
    assert meal.minutes == _meal(named).minutes


def test_a_break_settled_past_its_mark_arrives_when_its_place_is_reached():
    """A recorded run: Tkalnia at km 39.4 kept the 12:15 of a break marked at km 36.0."""
    far = _food(43.4, 3, name="Tkalnia")
    context = StopContext(_discovered(_food(40.3, 1, name="Bar"), far))
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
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
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])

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
        named, _ = propose_variants(
            DaySchedules(_view(80), _request(), PACING, context=context), [1]
        )
        adjusted, _ = adjust_variant(
            _view(80), named, _request(), PACING, [], context, [_adjust("settle", 3)]
        )
        meal = _meal(adjusted)
        (after,) = [s for s in adjusted.days[0].stops if s.at_km > meal.at_km]
        arrivals[label] = (meal, after)

    near_meal, near_after = arrivals["near"]
    far_meal, far_after = arrivals["far"]
    extra = far_meal.detour_min - near_meal.detour_min  # 33.0 - 0.3 minutes
    # The meal is reached half its ride out later (D-86), the stop after it
    # the whole of it.
    assert clock(far_meal.arrival) - clock(near_meal.arrival) == pytest.approx(extra / 2, abs=1)
    assert clock(far_after.arrival) - clock(near_after.arrival) == pytest.approx(extra, abs=1)


def test_a_visit_longer_than_its_break_is_the_riders_question_and_adds_nothing():
    context = _two_cafes()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_adjust("settle", 2, minutes=120)]
    )

    (issue,) = issues
    assert issue.code == "visit_exceeds_break"
    assert issue.detail["extra_minutes"] == 120 - _meal(named).minutes
    assert adjusted.days[0].schedule["riding_day_h"] == named.days[0].schedule["riding_day_h"]
    assert adjusted.days[0].schedule["stop_addition_minutes"] == 0


def test_the_area_variants_break_is_settled_to_one_of_its_options():
    context = _two_cafes()
    _, area = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    assert _meal(area).span is not None

    adjusted, _ = adjust_variant(
        _view(80), area, _request(), PACING, [], context, [_adjust("settle", 2)]
    )

    assert _meal(adjusted).span is None
    assert _meal(adjusted).name == "Bistro"
    assert adjusted.area_based is True  # the other breaks stay areas where they can


def test_an_adjustment_naming_what_the_variant_does_not_hold_applies_nothing():
    context = _two_cafes()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])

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
    without, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [visit], context), [1])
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


def test_a_break_keeps_its_id_when_a_rider_stop_absorbs_the_one_before_it():
    """A number shifted here (break 2 became break 1); the id names the mark, so it holds."""
    visit = _candidate("Twierdza", 18.0, minutes=60)
    context = StopContext(
        _discovered(_place(18.0, "attraction", 1, name="Twierdza"), _food(40.3, 3, name="Bar"))
    )
    without, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, [visit], context), [1])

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


def test_a_moved_break_is_placed_from_its_new_kilometre_at_its_own_minutes():
    context = _cluster_behind_the_meal()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
    later = [s for s in named.days[0].stops if s.at_km and s.at_km > 50]

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(36.5)]
    )

    assert issues == []
    meal = _meal(adjusted)
    assert meal.name in {"A", "B", "C"}
    assert meal.minutes == _meal(named).minutes
    assert adjusted.days[0].schedule["riding_day_h"] == named.days[0].schedule["riding_day_h"]
    after = [s for s in adjusted.days[0].stops if s.at_km and s.at_km > 50]
    assert [s.arrival for s in after] == [s.arrival for s in later]  # later marks kept


def _notes(value) -> list[str]:
    """Every ``notes`` text in a stored document, at any depth."""
    if isinstance(value, dict):
        own = [value["notes"]] if value.get("notes") else []
        return own + [note for held in value.values() for note in _notes(held)]
    if isinstance(value, list):
        return [note for held in value for note in _notes(held)]
    return []


def test_code_writes_no_notes_on_a_stop_or_an_alternative():
    """D-40: the fields hold the figures, whichever way the stop was placed."""
    visit = _candidate("Twierdza", 70.0)
    lunch = visit.model_copy(
        update={
            "candidate_id": candidate_id("mandatory_stops", "Lunch at the lake"),
            "reading": StopReading(
                field="mandatory_stops", line="Lunch at the lake", kind="meal", minutes=30
            ),
            "outcome": PlaceResolution(
                osm_type="node", osm_id=4, category="natural", at_km=60.0, offset_m=50.0
            ),
        }
    )
    context = _cluster_behind_the_meal(
        _place(70.0, "attraction", 1, name="Twierdza"),
        _place(60.0, "natural", 4, name="Jezioro"),
        _food(60.5, 5, name="Przystan"),
        _place(20.2, "rest", 6, name="Wiata", offset_m=390.0),
    )
    lines = [visit]
    named = propose_variants(DaySchedules(_view(80), _request(), PACING, lines, context), [1])
    lake = propose_variants(DaySchedules(_view(80), _request(), PACING, [lunch], context), [1])
    adjusted = [
        adjust_variant(_view(80), named[0], _request(), PACING, lines, context, [change])[0]
        for change in (_move(36.5), _adjust("settle", 12), _adjust("decline", 1))
    ]

    variants = [*named, *lake, *adjusted]
    stops = [s for v in variants for d in v.days for s in d.stops]
    # Every way a stop is written is here: matched, a position, an area, decided,
    # and with alternatives of its own, a better stretch and a place for a purpose.
    assert {s.placement.placed_by for s in stops if s.placement} == {"effort", "decision"}
    assert any(s.search for s in stops) and any(s.span for s in stops)
    assert any(a.span for s in stops for a in s.alternatives)
    assert any(s.candidate_id and s.alternatives for s in stops)
    assert [note for v in variants for note in _notes(v.model_dump(mode="json"))] == []


def test_a_move_beyond_the_stretch_or_outside_the_day_applies_nothing():
    context = _cluster_behind_the_meal()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(20.0), _move(95.0)]
    )

    assert adjusted is None
    assert [i.code for i in issues] == ["move_beyond_stretch", "move_outside_the_day"]


def test_a_move_off_the_only_shop_is_a_finding_naming_the_shop_and_the_stretch():
    """A run on route 2 moved break 1 from Rabat (km 22.3) to a pond shore."""
    context = _rabat_context()
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])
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
    named, _ = propose_variants(DaySchedules(_view(80), _request(), PACING, context=context), [1])

    adjusted, issues = adjust_variant(
        _view(80), named, _request(), PACING, [], context, [_move(25.0, "d1-rest-1.00h")]
    )

    moved = next(s for s in adjusted.days[0].stops if s.break_id == "d1-rest-1.00h")
    assert moved.placement.place_ref == "node/22"  # moved off Rabat all the same
    assert "only_service_removed" not in {i.code for i in issues}
