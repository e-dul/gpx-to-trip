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
from gpx_to_trip.request import review_request as _review_request
from gpx_to_trip.request import set_fields


def review_request(record, track_found: bool | None = True):
    """The review, with the track resolving unless a test says otherwise.

    Whether the track is there is the caller's to establish, so a test that is
    not about the track says so once rather than in every assertion.
    """
    return _review_request(record, track_found=track_found)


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


def _codes(review) -> list[str]:
    return [issue.code for issue in review.issues]


def test_a_request_whose_values_are_all_the_rider_s_passes():
    review = review_request(_record())

    assert not review.refused
    assert "request_field_without_provenance" not in _codes(review)


def test_a_value_nothing_accounts_for_is_refused():
    """The fault: a limit the planner supplied reads like one the rider stated."""
    review = review_request(_record(stated={"default_start_time": "nine in the morning"}))

    assert review.refused
    assert "request_field_without_provenance" in _codes(review)
    issue = next(i for i in review.issues if i.code == "request_field_without_provenance")
    assert issue.detail["fields"] == ["limits"]


def test_an_assumed_value_passes_when_it_says_why():
    review = review_request(
        _record(
            stated={"limits": "no more than 80 km"},
            assumed={"default_start_time": "the rider named no time; 09:00 is a daylight start"},
        )
    )

    assert not review.refused
    assert "request_timing_assumed" in _codes(review)


def test_an_assumption_with_no_reason_is_rejected_by_the_model():
    """A value with no reason is the silence, wearing a label."""
    with pytest.raises(ValueError, match="assumed"):
        _record(assumed={"days": "   "})


def test_a_field_cannot_be_both_stated_and_assumed():
    review = review_request(
        _record(
            stated={"limits": "no more than 80 km", "default_start_time": "nine"},
            assumed={"default_start_time": "a daylight start"},
        )
    )

    assert review.refused
    assert "request_field_stated_and_assumed" in _codes(review)


@pytest.mark.parametrize(
    ("field", "key"),
    [
        ("mandatory_stops", "mandatory_stops"),
        ("locked_decisions", "locked_decisions"),
        ("interests", "preferences.interests"),
        ("stop_preferences", "preferences.stop_preferences"),
        ("interests", "preferences"),
    ],
)
def test_a_decision_only_the_rider_can_make_is_never_assumed(field, key):
    """An invented interest or mandatory stop is a request the rider never made."""
    value = ["something the rider never said"]
    request = {
        "title": "T",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        **(
            {field: value}
            if key in ("mandatory_stops", "locked_decisions")
            else {"preferences": {field: value}}
        ),
    }
    review = review_request(
        _record(
            request=request,
            stated={"default_start_time": "nine"},
            assumed={key: "it seemed likely from the route"},
        )
    )

    assert review.refused
    assert "request_decision_assumed" in _codes(review)


def test_provenance_naming_a_field_the_request_does_not_set_is_a_warning():
    review = review_request(
        _record(stated={"limits": "no more than 80 km", "default_start_time": "nine", "notes": "x"})
    )

    assert not review.refused
    assert "request_provenance_names_no_value" in _codes(review)


def test_provenance_for_a_handed_over_field_is_not_a_missing_value():
    """`title` and `track` need no provenance entry, so an entry is not a fault.

    It fired on both in pass 2 and cost a `save-request` version that reads
    like a rider correction and was not one; its message offered two
    explanations of which neither was the answer.
    """
    review = review_request(_record(stated={"title": "the rider's own name for it"}))

    assert "request_provenance_names_no_value" not in _codes(review)


def test_provenance_naming_no_request_field_at_all_is_rejected_by_the_model():
    with pytest.raises(ValueError, match="not a request field"):
        _record(stated={"max_distance": "80"})


def test_a_preferred_limit_past_its_own_maximum_is_refused():
    """One of the two was read as the other (D-03)."""
    review = review_request(
        _record(
            request={
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
                "limits": {"preferred_distance_km": 90.0, "max_distance_km": 80.0},
            },
            stated={"limits": "80 at most, 90 preferred", "default_start_time": "nine"},
        )
    )

    assert review.refused
    assert "request_preferred_exceeds_max" in _codes(review)


def test_a_request_with_no_limit_at_all_is_a_warning_not_a_refusal():
    review = review_request(
        _record(
            request={
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
            },
            stated={"default_start_time": "nine"},
        )
    )

    assert not review.refused
    assert "request_states_no_limits" in _codes(review)


def test_open_questions_are_reported_and_do_not_block_planning():
    review = review_request(_record(open_questions=["Which Saturday?"]))

    assert not review.refused
    assert "request_has_open_questions" in _codes(review)


def test_a_missing_start_date_is_reported_so_a_11_reaches_the_plan():
    review = review_request(_record())

    assert "request_has_no_start_date" in _codes(review)


def test_a_given_start_date_needs_no_assumption():
    review = review_request(
        _record(
            request={
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
                "start_date": "2026-11-07",
            },
            stated={"default_start_time": "nine", "start_date": "I'm riding on Saturday"},
        )
    )

    assert "request_has_no_start_date" not in _codes(review)
    assert not review.refused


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


def test_a_track_that_does_not_resolve_is_refused():
    """Cheaper here than at §2, and far cheaper than after a research pass."""
    review = review_request(_record(), track_found=False)

    assert review.refused
    assert "request_track_not_found" in _codes(review)
    issue = next(i for i in review.issues if i.code == "request_track_not_found")
    assert issue.detail["track"] == "example/single-day.gpx"


def test_a_track_nobody_checked_is_unknown_rather_than_passed_over():
    review = review_request(_record(), track_found=None)

    assert not review.refused
    assert "request_track_unchecked" in _codes(review)


def test_a_track_that_resolves_says_nothing_about_it():
    review = review_request(_record(), track_found=True)

    assert [code for code in _codes(review) if code.startswith("request_track")] == []


def test_a_stated_stop_preference_is_recorded_as_given():
    """§1 records what the rider wants out of stops; no step here reasons about it."""
    review = review_request(
        _record(
            request={
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
                "preferences": {"stop_preferences": ["Rather ride than stand in a museum."]},
            },
            stated={"default_start_time": "nine"},
            quotes={
                "preferences.stop_preferences": {
                    "Rather ride than stand in a museum.": [
                        "I'd rather ride than stand in a museum"
                    ]
                }
            },
        )
    )

    assert not review.refused
    assert review.record.request.preferences.stop_preferences == [
        "Rather ride than stand in a museum."
    ]


def _categories_request(categories: list[str]) -> dict:
    return {
        "title": "T",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "preferences": {"interest_categories": categories},
    }


def test_a_stated_category_priority_is_recorded_as_given():
    """The agent maps the rider's words onto the vocabulary; the words stay in `stated`."""
    review = review_request(
        _record(
            request=_categories_request(["natural", "attraction"]),
            stated={
                "default_start_time": "nine",
                "preferences.interest_categories": "lakes and old churches, mostly",
            },
        )
    )

    assert not review.refused
    assert review.record.request.preferences.interest_categories == ["natural", "attraction"]


def test_a_category_priority_is_never_assumed():
    """A priority nobody stated ranks the trip by a preference nobody gave (D-53)."""
    review = review_request(
        _record(
            request=_categories_request(["attraction"]),
            stated={"default_start_time": "nine"},
            assumed={"preferences.interest_categories": "riders usually like sights"},
        )
    )

    assert review.refused
    assert "request_decision_assumed" in _codes(review)


def test_no_category_priority_needs_no_provenance():
    """Empty is the default and means no priority, so there is nothing to account for."""
    review = review_request(_record())

    assert not review.refused
    assert review.record.request.preferences.interest_categories == []
    assert "preferences" not in set_fields(review.record.request)


def test_each_preference_keeps_its_own_quote():
    """Two preferences stated apart are accounted for apart, by dotted key."""
    request = {
        "title": "T",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "preferences": {
            "interests": ["castles"],
            "resupply_every": {"every": {"km": 25}},
            "declined_places": ["way/42"],
        },
    }
    quoted = {
        "default_start_time": "nine",
        "preferences.resupply_every": "a shop at least every 25 km",
    }
    interests = {"preferences.interests": {"castles": ["castles would be nice"]}}
    partial = review_request(_record(request=request, stated=quoted, quotes=interests))
    assert partial.refused
    assert "request_field_without_provenance" in _codes(partial)

    whole = review_request(
        _record(
            request=request,
            stated={**quoted, "preferences.declined_places": "skip the sugar factory"},
            quotes=interests,
        )
    )
    assert not whole.refused
    unquoted = review_request(
        _record(
            request=request,
            stated={**quoted, "preferences.declined_places": "skip the sugar factory"},
        )
    )
    assert unquoted.refused
    assert unquoted.issues[0].detail["unquoted_items"] == {"preferences.interests": ["castles"]}


def test_a_dotted_quote_naming_no_value_is_a_warning():
    review = review_request(
        _record(
            stated={
                "limits": "no more than 80 km",
                "default_start_time": "nine",
                "preferences.resupply_every": "a shop every 25 km",
            },
            quotes={"preferences.interests": {"castles": ["castles"]}},
        )
    )

    assert not review.refused
    assert "request_provenance_names_no_value" in _codes(review)
    named = next(i for i in review.issues if i.code == "request_provenance_names_no_value")
    assert named.detail["fields"] == [
        "preferences.interests 'castles'",
        "preferences.resupply_every",
    ]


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


def _rider_request(avg_speed_kmh: float) -> dict:
    return {
        "title": "T",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "rider": {"avg_speed_kmh": avg_speed_kmh},
    }


def test_a_stated_rider_fact_is_recorded_as_given():
    """The rider's own figure, with their words beside it (D-54)."""
    review = review_request(
        _record(
            request=_rider_request(20.0),
            stated={"default_start_time": "nine", "rider": "I ride about 20 on average"},
        )
    )

    assert not review.refused
    assert review.record.request.rider.avg_speed_kmh == 20.0


def test_a_rider_fact_is_never_assumed():
    """An assumed average is a figure nobody gave; the project's model is the default."""
    review = review_request(
        _record(
            request=_rider_request(18.0),
            stated={"default_start_time": "nine"},
            assumed={"rider": "a typical touring pace"},
        )
    )

    assert review.refused
    assert "request_decision_assumed" in _codes(review)


def test_no_rider_fact_needs_no_provenance():
    review = review_request(_record())

    assert not review.refused
    assert review.record.request.rider.avg_speed_kmh is None
    assert "rider" not in set_fields(review.record.request)


def test_a_rider_fact_without_provenance_is_refused():
    review = review_request(
        _record(request=_rider_request(20.0), stated={"default_start_time": "nine"})
    )

    assert review.refused
    assert "request_field_without_provenance" in _codes(review)


# --- derived values (D-69) ---------------------------------------------------

_EIGHT_HOURS = {
    "from_words": ["starting around 9:00", "before train ~17:00h"],
    "reasoning": "From the 09:00 start to the 17:00 train is 8 hours.",
}


def _limits_request(**limits) -> dict:
    return {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "limits": limits,
    }


def test_a_limit_worked_out_from_the_riders_words_is_derived_not_quoted():
    """A recorded run filed an 8 h day under `stated`; it was arithmetic."""
    record = _record(
        request=_limits_request(max_distance_km=80.0, max_day_duration_h=8.0),
        derived={"limits.max_day_duration_h": _EIGHT_HOURS},
    )
    review = review_request(record)
    assert not review.refused
    assert record.derived["limits.max_day_duration_h"].from_words == _EIGHT_HOURS["from_words"]


def test_derived_subfields_alone_account_for_their_field():
    record = _record(
        request=_limits_request(max_day_duration_h=8.0),
        stated={"default_start_time": "nine in the morning"},
        derived={"limits.max_day_duration_h": _EIGHT_HOURS},
    )
    codes = _codes(review_request(record))
    assert "request_field_without_provenance" not in codes
    assert "request_limits_without_the_riders_words" not in codes


def test_a_subfield_left_out_of_derived_leaves_its_field_unaccounted():
    record = _record(
        request=_limits_request(max_distance_km=80.0, max_day_duration_h=8.0),
        stated={"default_start_time": "nine in the morning"},
        derived={"limits.max_day_duration_h": _EIGHT_HOURS},
    )
    review = review_request(record)
    assert review.refused
    assert "request_field_without_provenance" in _codes(review)


def test_a_value_cannot_be_both_derived_and_stated():
    record = _record(
        stated={"limits": "80 km", "default_start_time": "nine in the morning"},
        derived={"limits": _EIGHT_HOURS},
    )
    review = review_request(record)
    assert review.refused
    assert "request_field_derived_and_quoted" in _codes(review)


def test_a_derivation_of_an_unset_value_is_a_warning():
    record = _record(derived={"limits.max_ascent_m": _EIGHT_HOURS})
    review = review_request(record)
    assert not review.refused
    assert "request_derivation_names_no_value" in _codes(review)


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


# --- a newer version keeps every lock of the one before it (D-72) -------------
def test_agreed_spare_time_quotes_the_rider_itself_and_needs_no_stated_key():
    """D-68: each entry carries the rider's words, so 'stated' does not repeat them."""
    request = {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "limits": {"max_distance_km": 80.0},
        "mandatory_stops": ["20 min in Świdnica"],
        "day_terms": {
            "1": {
                "spare_time_taken": [
                    {"minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Świdnica"]}
                ]
            }
        },
    }
    stated = {
        "limits": "I don't want more than 80 km",
        "default_start_time": "nine in the morning",
    }
    quotes = {"mandatory_stops": {"20 min in Świdnica": ["Yes, 20 min — in Świdnica."]}}

    review = review_request(_record(request=request, stated=stated, quotes=quotes))

    assert "request_field_without_provenance" not in _codes(review)
    assert "request_provenance_names_no_value" not in _codes(review)


def test_a_draft_becomes_a_whole_record_a_wrapped_bare_request_or_an_amendment():
    import pytest

    from gpx_to_trip.request import drafted_record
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
    from gpx_to_trip.request import refusal_reason, save_issues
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


def test_a_record_from_before_accounts_for_its_day_values_by_their_paths():
    record = RequestRecord.model_validate(
        {
            "request": _BEFORE_0_61_1,
            "stated": {"default_start_time": "nine", "spare_time_taken": "Yes, 20 min."},
            "quotes": {
                "start_time_overrides": {"2": ["day 2 later?", "10 then"]},
                "mandatory_stops": {"20 min in Nysa": ["Nysa, 20 min"]},
            },
        }
    )

    assert record.stated == {
        "default_start_time": "nine",
        "day_terms.2.start_time": "day 2 later? / 10 then",
    }
    assert "start_time_overrides" not in record.quotes
    assert "request_field_without_provenance" not in _codes(review_request(record))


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


def test_a_day_value_without_words_is_named_by_its_path():
    record = _record(
        request={
            "title": "T",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "limits": {"max_distance_km": 80.0},
            "day_terms": {"2": {"start_time": "10:00", "limits": {"max_finish_time": "17:00"}}},
        },
        stated={
            "default_start_time": "nine",
            "limits": "no more than 80",
            "day_terms.2.start_time": "day 2 at 10",
        },
    )

    issue = next(
        i for i in review_request(record).issues if i.code == "request_field_without_provenance"
    )
    assert issue.detail["fields"] == ["day_terms.2.limits.max_finish_time"]


def test_a_whole_day_quote_accounts_for_every_value_of_the_day():
    record = _record(
        request={
            "title": "T",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "limits": {"max_distance_km": 80.0},
            "day_terms": {"2": {"start_time": "10:00", "limits": {"max_finish_time": "17:00"}}},
        },
        stated={
            "default_start_time": "nine",
            "limits": "no more than 80",
            "day_terms.2": "day 2 from 10, done by 17",
        },
    )

    assert "request_field_without_provenance" not in _codes(review_request(record))


@pytest.mark.parametrize(
    "key", ["day_terms.0.start_time", "day_terms.2.finish", "day_terms.2.limits.speed", "day_terms"]
)
def test_a_key_into_a_day_names_a_day_and_its_field(key):
    stated = {"default_start_time": "nine", key: "words"}
    if key == "day_terms":
        # The whole field is a field: accepted, and names no value here.
        assert "request_provenance_names_no_value" in _codes(review_request(_record(stated=stated)))
        return
    with pytest.raises(ValidationError, match="not a path into a day's terms"):
        _record(stated=stated)


def test_a_new_draft_naming_a_moved_field_is_refused_with_the_new_path():
    from gpx_to_trip.request import drafted_record

    record, issues = drafted_record({"request": _BEFORE_0_61_1}, "draft.json", None, False)

    assert record is None
    assert issues[0].code == "request_field_renamed"
    assert issues[0].detail["fields"] == ["spare_time_taken", "start_time_overrides"]


def test_a_new_draft_with_the_old_fields_empty_is_read():
    from gpx_to_trip.request import drafted_record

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


def test_a_preferred_distance_past_a_days_own_maximum_is_refused_naming_the_day():
    record = _record(
        request={
            "title": "T",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "limits": {"preferred_distance_km": 70.0, "max_distance_km": 90.0},
            "day_terms": {"3": {"limits": {"max_distance_km": 50.0}}},
        },
        stated={
            "default_start_time": "nine",
            "limits": "about 70, never 90",
            "day_terms.3": "day 3 at most 50",
        },
    )

    (issue,) = [
        i for i in review_request(record).issues if i.code == "request_preferred_exceeds_max"
    ]
    assert issue.detail == {"preferred_distance_km": 70.0, "max_distance_km": 50.0, "day": 3}


def test_a_day_limit_alone_is_a_limit_stated():
    record = _record(
        request={
            "title": "T",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "day_terms": {"1": {"limits": {"max_finish_time": "17:00"}}},
        },
        stated={"default_start_time": "nine", "day_terms.1": "day 1 done by 17"},
    )

    assert "request_states_no_limits" not in _codes(review_request(record))
