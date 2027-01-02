"""§3.1's pin: a locked line read as a day's end, resolved to a night (D-103)."""

from __future__ import annotations

from datetime import time

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stop_candidates import (
    AreaResolution,
    DayEndLineReading,
    DayEndReading,
    LineReading,
    PositionResolution,
    StopCandidate,
    StopReadings,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.resolve.lines import read_lines
from gpx_to_trip.resolve.pins import checked_pins, night_by_place, night_km, resolve_day_end
from gpx_to_trip.resolve.stops import resolve_stops

LINES = ["Day 1 ends in Szczawnica", "Day 2 ends near Gródek", "Day 2 ends at km 90"]


def _request(days: int | None = 3, locked: list[str] | None = None) -> TripRequest:
    return TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        days=days,
        limits=DailyLimits(),
        locked_decisions=LINES if locked is None else locked,
    )


def _area(from_km: float, to_km: float, name: str | None, named_by: str | None) -> StageArea:
    return StageArea(
        area_id=f"area-km{from_km:g}",
        name=name,
        settlement_rank="village" if name else None,
        named_by=named_by,
        from_km=from_km,
        to_km=to_km,
        night_km=to_km,
        candidates=3,
        isolated=False,
        night_offset_m=300.0,
    )


AREAS = [
    _area(59.0, 61.0, "Szczawnica", "inside"),
    _area(129.0, 131.0, "Gródek", "nearest"),
]
TOWNS = [
    _place(60.0, "settlement", 1, name="Szczawnica", tags={"place": "town"}),
    _place(133.0, "settlement", 2, name="Gródek", tags={"place": "village"}),
]


def _pin(line: str, day: int, **place) -> DayEndReading:
    return DayEndReading(field="locked_decisions", line=line, day=day, **place)


def _resolve(reading: DayEndReading, areas=AREAS):
    return resolve_day_end(reading, areas, TOWNS, [], 1.0)


def test_a_pin_naming_an_areas_town_resolves_to_that_area():
    outcome = _resolve(_pin(LINES[0], 1, settlement="szczawnica"))

    assert isinstance(outcome, AreaResolution)
    assert (outcome.matched_on, outcome.area.area_id) == ("name", "area-km59")
    assert night_km(outcome) == 61.0


def test_an_area_near_a_town_does_not_hold_it_and_the_pin_falls_back_to_its_position():
    """The area "near Gródek" lies 2 km before it; Gródek has no area of its own."""
    outcome = _resolve(_pin(LINES[1], 2, settlement="Gródek"))

    assert isinstance(outcome, PositionResolution)
    assert (outcome.at_km, outcome.settlement) == (133.0, "Gródek")
    assert outcome.considered == []


def test_a_kilometre_inside_an_area_resolves_to_it_and_one_outside_to_a_position():
    inside = _resolve(_pin(LINES[2], 2, at_km=130.0))
    outside = _resolve(_pin(LINES[2], 2, at_km=90.0))

    assert isinstance(inside, AreaResolution) and inside.matched_on == "km"
    assert inside.area.area_id == "area-km129"
    assert isinstance(outside, PositionResolution) and outside.at_km == 90.0


def test_a_town_off_the_route_is_unresolved():
    assert isinstance(_resolve(_pin(LINES[0], 1, settlement="Kraków")), UnresolvedResolution)


def _candidate(line: str, day: int, at_km: float) -> StopCandidate:
    return StopCandidate(
        candidate_id=candidate_id("locked_decisions", line),
        reading=_pin(line, day, at_km=at_km),
        outcome=PositionResolution(at_km=at_km),
    )


@pytest.mark.parametrize(
    ("pins", "unresolved"),
    [
        ([("a", 1, 60.0), ("b", 2, 120.0)], []),
        ([("a", 3, 60.0)], ["a"]),  # the last of three days
        ([("a", 1, 60.0), ("b", 1, 70.0)], ["b"]),  # one night ends a day
        ([("a", 1, 120.0), ("b", 2, 60.0)], ["b"]),  # out of route order
    ],
)
def test_pins_no_split_can_hold_are_unresolved_with_the_reason(pins, unresolved):
    request = _request(locked=[line for line, _, _ in pins])
    checked = checked_pins([_candidate(*pin) for pin in pins], request)

    assert [c.reading.line for c in checked] == [line for line, _, _ in pins]
    assert [
        c.reading.line for c in checked if isinstance(c.outcome, UnresolvedResolution)
    ] == unresolved


def test_a_reading_with_a_day_is_a_pin_and_one_with_a_kind_a_stop():
    readings = StopReadings.model_validate(
        {
            "readings": [
                {"candidate_id": "a", "settlement": "Szczawnica", "day": 1},
                {"candidate_id": "b", "name": "Zamek", "kind": "attraction"},
            ]
        }
    )
    assert [type(r) for r in readings.readings] == [DayEndLineReading, LineReading]
    with pytest.raises(ValueError, match="kind"):
        StopReadings.model_validate(
            {"readings": [{"candidate_id": "a", "day": 1, "kind": "attraction"}]}
        )


def test_a_mandatory_stop_read_as_a_days_end_is_refused():
    request = TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        mandatory_stops=["Szczawnica"],
    )
    draft = DayEndLineReading(
        candidate_id=candidate_id("mandatory_stops", "Szczawnica"), settlement="Szczawnica", day=1
    )
    readings, issues = read_lines([draft], request)

    assert readings == []
    assert [i.code for i in issues] == ["day_end_not_a_lock"]


def test_resolve_stops_resolves_a_pin_beside_the_stops():
    request = _request(locked=[LINES[0]])
    (reading,), _ = read_lines(
        [
            DayEndLineReading(
                candidate_id=candidate_id("locked_decisions", LINES[0]),
                settlement="Szczawnica",
                day=1,
            )
        ],
        request,
    )
    resolution = resolve_stops([reading], request, TOWNS, areas=AREAS)

    (candidate,) = resolution.candidates
    assert candidate.day_end
    assert isinstance(candidate.outcome, AreaResolution)
    assert not [i for i in resolution.issues if i.severity == "error"]


# multi-day-alt's (20261214T082706Z): Kroczyce is 2.5 km off the route at
# km 69.3, inside the area named by Lgotka; Morsko's areas are named by the
# nearest village, which they do not hold.
ALT_AREAS = [
    _area(65.0, 68.0, "Rzędkowice", "inside"),
    _area(69.0, 73.0, "Lgotka", "inside"),
    _area(76.0, 77.0, "Morsko", "nearest"),
]
ALT_TOWNS = [
    _place(69.335, "settlement", 1, name="Kroczyce", tags={"place": "village"}),
    _place(70.5, "settlement", 2, name="Lgotka", tags={"place": "village"}),
    _place(78.6, "settlement", 3, name="Morsko", tags={"place": "village"}),
]


@pytest.mark.parametrize(
    ("word", "area_id", "said"),
    [
        ("Kroczyce", "area-km69", False),  # held by the area another village names
        ("Lgotka", "area-km69", False),  # the area's own name
        ("Morsko", "area-km76", True),  # no area holds it: the nearest, said so
    ],
)
def test_a_night_named_by_a_place_is_the_area_holding_it_else_the_nearest(word, area_id, said):
    area, note = night_by_place(word, 1, ALT_AREAS, ALT_TOWNS, _request(locked=[]))

    assert area is not None and area.area_id == area_id
    assert (note is not None) == said
    if said:
        assert "no overnight area holds Morsko" in str(note)


def test_a_night_named_by_a_place_not_on_the_route_is_not_placed():
    area, note = night_by_place("Kraków", 1, ALT_AREAS, ALT_TOWNS, _request(locked=[]))

    assert area is None
    assert str(note).startswith("Kraków was not found on the route")
