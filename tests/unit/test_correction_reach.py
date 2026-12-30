"""Tests for what a correction reached: D-103's table, row by row, and the days compared."""

from __future__ import annotations

from datetime import date, time

import pytest
from helpers.validate_helpers import _day

from gpx_to_trip.correction_reach import _TABLE, inputs_changed, reach, request_reach
from gpx_to_trip.models.request import DailyLimits, DayTerms, RiderFacts, Stretch, TripRequest
from gpx_to_trip.models.request_record import LineReplacement, RequestRecord
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.models.stop_candidates import (
    DayEndReading,
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id

# Three days of 60 km; nights in areas around km 60 and km 120.
_DAYS = [
    _day(1, start_km=0.0, end_km=60.0),
    _day(2, start_km=60.0, end_km=120.0),
    _day(3, start_km=120.0, end_km=180.0, overnight=None),
]
_AREAS = [
    StageArea(
        area_id=f"area-km{km - 2:g}",
        from_km=km - 2.0,
        to_km=km + 2.0,
        night_km=km,
        candidates=3,
        isolated=False,
    )
    for km in (60.0, 120.0)
]


def _request(**fields) -> TripRequest:
    defaults = {"title": "Three days", "track": "t.gpx", "days": 3, "default_start_time": time(9)}
    return TripRequest(**{**defaults, **fields})


def _record(request: TripRequest, **extra) -> RequestRecord:
    return RequestRecord(request=request, source="test", **extra)


def _stop(line: str, at_km: float | None, field: str = "mandatory_stops", **reading):
    return StopCandidate(
        candidate_id=candidate_id(field, line),
        reading=StopReading(field=field, line=line, kind="attraction", **reading),
        outcome=PositionResolution(at_km=at_km)
        if at_km is not None
        else UnresolvedResolution(reason="nothing found"),
    )


def _pin(line: str, day: int) -> StopCandidate:
    return StopCandidate(
        candidate_id=candidate_id("locked_decisions", line),
        reading=DayEndReading(field="locked_decisions", line=line, day=day),
        outcome=UnresolvedResolution(reason="not looked up here"),
    )


def _reach(before: TripRequest, after: TripRequest, candidates=(), previous=(), **record):
    changes = request_reach(
        _record(before), _record(after, **record), _DAYS, _AREAS, candidates, previous
    )
    return [(c.field, c.reach, c.days) for c in changes]


def test_the_table_names_every_request_field():
    """A new field fails here, not as ``unnamed`` reaching every day in a run (D-103)."""
    assert set(_TABLE) == set(TripRequest.model_fields)


def test_a_days_own_terms_reach_that_day():
    after = _request(day_terms={2: DayTerms(start_time=time(10, 30))})
    assert _reach(_request(), after) == [("day_terms.2.start_time", "day", [2])]


def test_a_trip_wide_start_or_limit_reaches_the_days_without_their_own():
    own = {2: DayTerms(start_time=time(10), limits=DailyLimits(max_distance_km=70.0))}
    before = _request(day_terms=own)
    after = _request(
        day_terms=own, default_start_time=time(8), limits=DailyLimits(max_distance_km=90.0)
    )
    assert _reach(before, after) == [
        ("default_start_time", "trip", [1, 3]),
        ("limits.max_distance_km", "trip", [1, 3]),
    ]


@pytest.mark.parametrize(
    ("after", "field"),
    [
        (_request(rider=RiderFacts(avg_speed_kmh=18.0)), "rider.avg_speed_kmh"),
        (_request(limits=DailyLimits(buffer_minutes=30.0)), "limits.buffer_minutes"),
    ],
)
def test_the_pace_reaches_every_day(after, field):
    assert _reach(_request(), after) == [(field, "pace", [1, 2, 3])]


def test_the_trips_buffer_reaches_the_days_without_their_own():
    own = {2: DayTerms(limits=DailyLimits(buffer_minutes=0.0))}
    after = _request(day_terms=own, limits=DailyLimits(buffer_minutes=30.0))
    assert _reach(_request(day_terms=own), after) == [("limits.buffer_minutes", "pace", [1, 3])]


def test_a_stop_reaches_its_readings_day_off_the_ride_else_its_kilometres():
    """D-107: an off-ride item reaches the day its reading names; any other stop the
    day whose riding passes it, the night's area aside."""
    lines = ["Zamek", "Kościół", "Rynek", "Wieża"]
    candidates = [
        _stop("Zamek", 30.0),
        _stop("Kościół", 61.0, day_part="after_ride", day=1),
        _stop("Rynek", 59.0, day_part="before_ride", day=2),
        _stop("Wieża", 61.0),
    ]
    assert _reach(_request(), _request(mandatory_stops=lines), candidates) == [
        ("mandatory_stops: 'Zamek' added", "stop", [1]),
        ("mandatory_stops: 'Kościół' added", "stop", [1]),
        ("mandatory_stops: 'Rynek' added", "stop", [2]),
        ("mandatory_stops: 'Wieża' added", "stop", [2]),
    ]


def test_a_stop_removed_is_placed_where_it_was_and_one_unresolved_reaches_no_day():
    before = _request(mandatory_stops=["Zamek", "Jaskinia"])
    changes = request_reach(
        _record(before),
        _record(_request()),
        _DAYS,
        _AREAS,
        [],
        [_stop("Zamek", 95.0), _stop("Jaskinia", None)],
    )
    assert [(c.field, c.days) for c in changes] == [
        ("mandatory_stops: 'Zamek' removed", [2]),
        ("mandatory_stops: 'Jaskinia' removed", []),
    ]
    assert "reaches no day" in changes[1].note


def test_an_edited_line_is_one_change_reaching_both_its_days():
    before = _request(mandatory_stops=["Zamek"])
    after = _request(mandatory_stops=["Zamek Ogrodzieniec"])
    edit = LineReplacement(field="mandatory_stops", line="Zamek Ogrodzieniec", replaces="Zamek")
    assert _reach(
        before,
        after,
        [_stop("Zamek Ogrodzieniec", 130.0)],
        [_stop("Zamek", 30.0)],
        replaces=[edit],
    ) == [("mandatory_stops: 'Zamek' edited to 'Zamek Ogrodzieniec'", "stop", [1, 3])]


def test_a_pin_reaches_the_two_days_beside_its_night():
    after = _request(locked_decisions=["Day 1 ends in Lgotka"])
    assert _reach(_request(), after, [_pin("Day 1 ends in Lgotka", 1)]) == [
        ("locked_decisions: 'Day 1 ends in Lgotka' added", "pin", [1, 2])
    ]


def test_preferences_reach_every_days_ranking_not_the_split():
    after = _request().model_copy(
        update={"preferences": _request().preferences.model_copy(update={"interests": ["castles"]})}
    )
    assert _reach(_request(), after) == [("preferences.interests", "ranking", [1, 2, 3])]


def test_a_stretch_reaches_the_days_it_covers():
    before = _request(stretches=[Stretch(country="PL"), Stretch(country="CZ", from_km=100.0)])
    after = _request(stretches=[Stretch(country="PL"), Stretch(country="SK", from_km=100.0)])
    assert _reach(before, after) == [("stretches.1", "stretch", [2, 3])]


@pytest.mark.parametrize(
    ("after", "expected"),
    [
        (_request(start_date=date(2027, 5, 1)), [("start_date", "dates", [1, 2, 3])]),
        (_request(days=4), [("days", "frame", [1, 2, 3])]),
        (_request(track="other.gpx"), [("track", "frame", [1, 2, 3])]),
        (_request(title="Renamed", notes="a note"), [("notes", "none", []), ("title", "none", [])]),
    ],
)
def test_the_date_the_frame_and_the_words_alone(after, expected):
    assert sorted(_reach(_request(), after)) == sorted(expected)


def test_the_days_compared_name_what_differs_and_what_was_kept():
    changed = [_DAYS[0], _DAYS[1].model_copy(update={"start_time": time(10, 30)}), _DAYS[2]]
    after = _request(day_terms={2: DayTerms(start_time=time(10, 30))})
    changes = request_reach(_record(_request()), _record(after), changed, _AREAS, [], [])

    reached = reach("stages/stages-v1.json", "a", "b", changes, _DAYS, changed, "3d")

    assert (reached.days_reached, reached.days_differ, reached.days_kept) == ([2], [2], [1, 3])
    assert reached.issues() == []


def test_a_day_that_differs_outside_the_reach_is_warned_of():
    changed = [_DAYS[0].model_copy(update={"ascent_m": 400.0}), _DAYS[1], _DAYS[2]]

    reached = reach("stages/stages-v1.json", "a", "a", [], _DAYS, changed, "3d")

    (issue,) = reached.issues()
    assert issue.code == "day_changed_outside_reach"
    assert issue.detail == {"days": [1], "days_reached": []}


def test_a_count_change_returns_to_the_outline_and_compares_no_day():
    changes = request_reach(_record(_request()), _record(_request(days=2)), _DAYS, _AREAS, [], [])

    reached = reach("stages/stages-v1.json", "a", "b", changes, _DAYS, _DAYS[:2], "3d")

    assert reached.frame and reached.days_differ is None
    assert reached.issues() == []


def test_the_inputs_changed_beside_the_request_are_named():
    previous = {
        "derived_from": ["input/request-v1.json", "places/places-001.json"],
        "parameters": {"splits": "a.json"},
    }
    records = {"input/request-v1.json", "input/request-v2.json"}
    now = ["input/request-v2.json", "places/places-002.json"]
    assert inputs_changed(previous, records, now, {"splits": "b.json"}) == [
        "places/places-001.json",
        "places/places-002.json",
        "splits",
    ]
    same = ["input/request-v2.json", "places/places-001.json"]
    assert inputs_changed(previous, records, same, {"splits": "a.json"}) == []
