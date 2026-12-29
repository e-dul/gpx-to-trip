"""What §1 establishes: a request fit to plan from, and where its values came from.

The rule under test is procedure §1's: do not plan around a silence. A rider
arrives with a track and a sentence, the agent drafts the request, and the one
thing the `TripRequest` cannot say afterwards is which values were the rider's.
"""

from __future__ import annotations

import datetime as dt

import pytest
from pydantic import ValidationError

from gpx_to_trip.constants.pacing import (
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    DEFAULT_FOOD_MINUTES_PER_HOUR,
    DEFAULT_REST_MINUTES_PER_ASCENT_STEP,
    DEFAULT_REST_MINUTES_PER_HOUR,
)
from gpx_to_trip.models.request import (
    DailyLimits,
    RiderFacts,
    RiderPreferences,
    RouteInterval,
    StopRhythm,
    Stretch,
    TripRequest,
)
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.request.draft import set_fields


def _record(**overrides) -> RequestRecord:
    document = {
        "request": {
            "title": "Bardo to Swidnica",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "limits": {"max_distance_km": 80.0},
        },
        "stated": {
            "limits": "I don't want more than 80 km",
            "default_start_time": "nine in the morning",
        },
        "source": "conversation",
    }
    document.update(overrides)
    return RequestRecord.model_validate(document)


def test_an_assumption_with_no_reason_is_rejected_by_the_model():
    """A value with no reason is the silence, wearing a label."""
    with pytest.raises(ValueError, match="assumed"):
        _record(assumed={"days": "   "})


def test_provenance_naming_no_request_field_at_all_is_rejected_by_the_model():
    with pytest.raises(ValueError, match="not a request field"):
        _record(stated={"max_distance": "80"})


def test_only_fields_carrying_a_value_have_to_be_accounted_for():
    """The track and the title are what the rider handed over; empty is not a value."""
    record = _record(
        request={
            "title": "T",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "days": 2,
            "start_date": "2026-11-07",
        }
    )

    assert set_fields(record.request) == ["days", "default_start_time", "start_date"]
    assert record.request.start_date == dt.date(2026, 11, 7)


# --- the track has to resolve, or every later step fails on it ---------------


def test_a_provenance_key_into_no_nested_field_is_refused():
    with pytest.raises(ValidationError, match="one level into"):
        _record(stated={"default_start_time": "nine", "preferences.wishes": "x"})


def test_an_interval_takes_exactly_the_riders_unit():
    """'every 25 km' and 'every 30 min' are both what riders said; one per request."""
    assert RouteInterval(km=25).km == 25
    assert RouteInterval(minutes=30).minutes == 30
    for given in ({}, {"km": 25, "minutes": 30}):
        with pytest.raises(ValidationError, match="exactly one"):
            RouteInterval(**given)


def test_the_closing_requests_rhythms_are_typed_fields():
    """D-54: the three lines the 8a runs left in stop_preferences."""
    preferences = RiderPreferences(
        break_every={"every": {"km": 28}, "minutes": 5, "prefer": ["supplies", "attraction"]},
        resupply_every={"every": {"minutes": 30}},
    )
    assert preferences.break_every is not None
    assert preferences.break_every.every.km == 28
    assert preferences.break_every.minutes == 5
    assert preferences.break_every.prefer == ["supplies", "attraction"]
    assert preferences.resupply_every is not None
    assert preferences.resupply_every.every.minutes == 30
    assert preferences.resupply_every.minutes is None  # backups: no stop in the day
    assert preferences.stop_preferences == []


def test_a_rhythm_may_leave_its_length_unstated():
    rhythm = StopRhythm(every={"km": 20})
    assert rhythm.minutes is None and rhythm.prefer == []
    with pytest.raises(ValidationError, match="more than once"):
        StopRhythm(every={"km": 20}, prefer=["supplies", "supplies"])
    with pytest.raises(ValidationError):
        StopRhythm(every={"km": 20}, prefer=["shops"])


def test_a_stops_length_is_apart_from_its_spacing():
    """'every 30 min, 10 min each': two minutes, one under every (D-81)."""
    rhythm = StopRhythm(every={"minutes": 30}, minutes=10)
    assert (rhythm.every.minutes, rhythm.minutes) == (30, 10)
    with pytest.raises(ValidationError):
        StopRhythm.model_validate({"every": {"km": 25}, "km": 25})


def test_a_declined_place_is_an_osm_ref_named_once():
    assert RiderPreferences(declined_places=["way/1", "node/2"]).declined_places
    with pytest.raises(ValidationError):
        RiderPreferences(declined_places=["the sugar factory"])
    with pytest.raises(ValidationError, match="more than once"):
        RiderPreferences(declined_places=["way/1", "way/1"])


# --- derived values (D-69) ---------------------------------------------------

_EIGHT_HOURS = {
    "from_words": ["starting around 9:00", "before train ~17:00h"],
    "reasoning": "From the 09:00 start to the 17:00 train is 8 hours.",
}


@pytest.mark.parametrize("key", ["limits.max_speed", "title.length", "pace"])
def test_a_derived_key_naming_no_request_value_is_rejected_by_the_model(key):
    with pytest.raises(ValueError):
        _record(derived={key: _EIGHT_HOURS})


@pytest.mark.parametrize(
    "derivation",
    [{"from_words": [], "reasoning": "x"}, {"from_words": ["9:00"], "reasoning": " "}],
)
def test_a_derivation_needs_the_words_and_the_step(derivation):
    with pytest.raises(ValueError):
        _record(derived={"limits.max_day_duration_h": derivation})


def test_a_draft_becomes_a_whole_record_a_wrapped_bare_request_or_an_amendment():
    import pytest

    from gpx_to_trip.request.draft import drafted_record
    from gpx_to_trip.types.result import Refusal

    whole = _record()
    bare = whole.request.model_dump(mode="json")

    record, refused = drafted_record(whole.model_dump(mode="json"), "draft.json", None, False)
    assert record == whole and refused == []
    wrapped, _ = drafted_record(bare, "rider.json", None, False)
    assert wrapped.source == "rider.json" and wrapped.request == whole.request
    with pytest.raises(Refusal) as nothing:
        drafted_record({"set": {}}, "amend.json", None, True)
    assert nothing.value.code == "amend_without_request"


def test_a_refused_save_names_the_checks_that_refused_it_once_each():
    from gpx_to_trip.request.draft import refusal_reason
    from gpx_to_trip.request.review import save_issues
    from gpx_to_trip.types.result import Issue

    def issue(code, severity="error"):
        return Issue(code=code, severity=severity, message=code)

    reason = refusal_reason(
        [
            issue("request_track_not_found"),
            issue("request_track_not_found"),
            issue("request_lock_dropped"),
            issue("request_note", "info"),
        ]
    )

    assert reason == (
        "its track does not resolve to a readable file; "
        "it drops a locked decision the rider did not release"
    )
    codes = {i.code for i in save_issues(_record(), None, None, track_found=False)}
    assert "request_track_not_found" in codes


def test_a_recorded_time_zone_reads_as_one_stretch_with_no_country():
    """A request and its record from before 0.38.0, as a run stored them (A-03)."""
    record = RequestRecord.model_validate(
        {
            "request": {
                "title": "One day",
                "track": "input/route.gpx",
                "default_start_time": "09:00",
                "time_zone": "Europe/Warsaw",
            },
            "assumed": {"time_zone": "The route is in Poland; the rider named no zone."},
        }
    )

    assert record.request.stretches == [Stretch(time_zone="Europe/Warsaw")]
    assert record.request.stretch_at(12.0).country is None
    assert set(record.assumed) == {"stretches"}


@pytest.mark.parametrize(
    "stretches",
    [
        [{"country": "PL", "from_km": 0.0}],
        [{"country": "PL"}, {"country": "CZ"}],
        [{"country": "PL"}, {"country": "CZ", "from_km": 40.0}, {"country": "PL", "from_km": 30.0}],
        [{"country": "PL"}, {"country": "PL", "from_km": 40.0}],
        [{"country": "pl"}],
    ],
)
def test_stretches_are_ordered_along_the_route_and_never_repeat_a_neighbour(stretches):
    with pytest.raises(ValidationError):
        TripRequest(title="t", track="t.gpx", default_start_time="09:00", stretches=stretches)


def test_the_stretch_at_a_kilometre_is_the_last_one_started_by_then():
    """PL, CZ, PL is three stretches, two of them PL."""
    request = TripRequest(
        title="t",
        track="t.gpx",
        default_start_time="09:00",
        stretches=[
            {"country": "PL", "time_zone": "Europe/Warsaw"},
            {"country": "CZ", "time_zone": "Europe/Prague", "from_km": 40.0},
            {"country": "PL", "time_zone": "Europe/Warsaw", "from_km": 55.0},
        ],
    )

    assert [request.stretch_at(km).country for km in (0.0, 39.9, 40.0, 54.0, 80.0)] == [
        "PL",
        "PL",
        "CZ",
        "CZ",
        "PL",
    ]


@pytest.mark.parametrize(
    ("model", "field", "figure"),
    [
        (DailyLimits, "buffer_minutes", f"{DEFAULT_BUFFER_H * 60:g} min"),
        (RiderFacts, "avg_speed_kmh", f"{DEFAULT_FLAT_SPEED_KMH:g} km/h"),
        (RiderFacts, "rest_minutes_per_hour", f"A-12's {DEFAULT_REST_MINUTES_PER_HOUR:g}."),
        (
            RiderFacts,
            "rest_minutes_per_climb_step",
            f"A-12's {DEFAULT_REST_MINUTES_PER_ASCENT_STEP:g}.",
        ),
        (RiderFacts, "food_minutes_per_hour", f"A-12's {DEFAULT_FOOD_MINUTES_PER_HOUR:g}."),
    ],
)
def test_a_field_left_to_a_code_default_names_the_figure_from_its_constant(model, field, figure):
    """The schema is where a planner can read a default: never a hand-written number (D-60)."""
    assert figure in (model.model_fields[field].description or "")


# --- a day's own values, one entry per day (D-105) ---------------------------


_BEFORE_0_61_1 = {
    "title": "T",
    "track": "t.gpx",
    "default_start_time": "09:00",
    "start_time_overrides": {"2": "10:00"},
    "mandatory_stops": ["20 min in Nysa"],
    "spare_time_taken": [
        {"day": 1, "minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Nysa"]}
    ],
}


def test_a_request_from_before_reads_its_day_values_into_day_terms():
    request = TripRequest.model_validate(_BEFORE_0_61_1)

    assert request.for_day(1).start_time == dt.time(9, 0)
    assert request.for_day(2).start_time == dt.time(10, 0)
    assert request.for_day(1).spare_time_taken[0].stated == "Yes, 20 min."
    assert request.for_day(2).spare_time_taken == []
    assert "start_time_overrides" not in request.model_dump()


def test_a_day_holding_nothing_is_dropped():
    request = TripRequest(
        title="T", track="t.gpx", default_start_time="09:00", day_terms={2: {"limits": {}}}
    )

    assert request.day_terms == {}


def test_a_days_limit_is_its_own_and_the_rest_are_the_trips():
    request = TripRequest(
        title="T",
        track="t.gpx",
        default_start_time="09:00",
        limits={"max_distance_km": 90.0, "max_finish_time": "17:00"},
        day_terms={2: {"limits": {"max_finish_time": "19:00"}}},
    )

    day_1, day_2 = request.for_day(1), request.for_day(2)
    assert day_1.limits.max_finish_time == dt.time(17, 0)
    assert day_2.limits.max_finish_time == dt.time(19, 0)
    assert day_2.limits.max_distance_km == 90.0
    assert day_2.own.limits.max_distance_km is None


def test_a_midnight_start_is_the_days_own():
    request = TripRequest(
        title="T", track="t.gpx", default_start_time="09:00", day_terms={1: {"start_time": "00:00"}}
    )

    assert request.for_day(1).start_time == dt.time(0, 0)


def test_a_new_draft_naming_a_moved_field_is_refused_with_the_new_path():
    from gpx_to_trip.request.draft import drafted_record

    record, issues = drafted_record({"request": _BEFORE_0_61_1}, "draft.json", None, False)

    assert record is None
    assert issues[0].code == "request_field_renamed"
    assert issues[0].detail["fields"] == ["spare_time_taken", "start_time_overrides"]


def test_a_new_draft_with_the_old_fields_empty_is_read():
    from gpx_to_trip.request.draft import drafted_record

    draft = {
        "request": {
            "title": "T",
            "track": "t.gpx",
            "default_start_time": "09:00",
            "start_time_overrides": {},
            "spare_time_taken": [],
        },
        "stated": {"default_start_time": "nine"},
    }

    record, issues = drafted_record(draft, "draft.json", None, False)

    assert issues == [] and record is not None and record.request.day_terms == {}
