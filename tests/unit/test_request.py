"""What §1 establishes: a request fit to plan from, and where its values came from.

The rule under test is procedure §1's: do not plan around a silence. A rider
arrives with a track and a sentence, the agent drafts the request, and the one
thing the `TripRequest` cannot say afterwards is which values were the rider's.
"""

from __future__ import annotations

import datetime as dt

import pytest
from pydantic import ValidationError

from gpx_to_trip.models.request import (
    RequestAmendment,
    RequestRecord,
    RiderPreferences,
    RouteInterval,
    StopRhythm,
    Stretch,
    TripRequest,
)
from gpx_to_trip.request import amend_record, lock_issues, set_fields
from gpx_to_trip.request import review_request as _review_request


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


def test_an_amended_preference_drops_its_old_quote_and_keeps_the_others():
    record = RequestRecord(
        request=TripRequest(
            title="T",
            track="example/single-day.gpx",
            default_start_time="09:00",
            preferences=RiderPreferences(
                interests=["castles"], resupply_every={"every": {"km": 25}}
            ),
        ),
        stated={
            "default_start_time": "nine",
            "preferences.resupply_every": "a shop every 25 km",
        },
        quotes={"preferences.interests": {"castles": ["castles"]}},
    )
    unquoted, issues = amend_record(
        record, RequestAmendment(request={"preferences": {"resupply_every": {"every": {"km": 20}}}})
    )
    assert unquoted is None
    assert issues[0].code == "amend_change_unaccounted"

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={"preferences": {"resupply_every": {"every": {"km": 20}}}},
            stated={"preferences.resupply_every": "make it every 20 km"},
        ),
    )
    assert not issues and amended is not None
    assert amended.request.preferences.interests == ["castles"]
    assert amended.quotes["preferences.interests"] == {"castles": ["castles"]}
    assert amended.stated["preferences.resupply_every"] == "make it every 20 km"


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

_LOCK = "lunch stays in the km 48 village"


def _locked(*locks: str, released: list[dict] | None = None) -> RequestRecord:
    request = {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "limits": {"max_distance_km": 80.0},
        "locked_decisions": list(locks),
    }
    stated = {"limits": "I don't want more than 80 km", "default_start_time": "nine"}
    quotes = {"locked_decisions": {lock: [lock] for lock in locks}} if locks else {}
    return RequestRecord.model_validate(
        {"request": request, "stated": stated, "quotes": quotes, "released": released or []}
    )


def _lock_codes(previous, record) -> list[str]:
    return [issue.code for issue in lock_issues(previous, record, "input/request-record-v1.json")]


def test_a_first_version_has_no_lock_to_keep():
    assert lock_issues(None, _locked(_LOCK)) == []


def test_a_lock_carried_verbatim_passes():
    assert _lock_codes(_locked(_LOCK), _locked(_LOCK, "start at 08:00")) == []


def test_a_lock_dropped_without_the_rider_is_refused():
    """The fault: a correction that quietly relaxes what the rider accepted (R-06)."""
    issues = lock_issues(_locked(_LOCK), _locked(), "input/request-record-v1.json")

    assert [issue.code for issue in issues] == ["request_lock_dropped"]
    assert issues[0].severity == "error"
    assert issues[0].detail["dropped"] == [_LOCK]


def test_a_reworded_lock_is_a_dropped_one():
    """Verbatim, so a paraphrase cannot pass for the decision the rider took."""
    assert _lock_codes(_locked(_LOCK), _locked("lunch in the km 48 village")) == [
        "request_lock_dropped"
    ]


def test_a_lock_the_rider_released_in_their_words_passes():
    released = [{"line": _LOCK, "words": "forget the km 48 lunch, eat in Zawonia"}]

    assert _lock_codes(_locked(_LOCK), _locked(released=released)) == []


def test_a_release_naming_no_previous_lock_is_reported():
    released = [{"line": "some older lock", "words": "drop it"}]

    assert _lock_codes(_locked(_LOCK), _locked(_LOCK, released=released)) == [
        "request_release_names_no_lock"
    ]


def test_a_lock_both_released_and_kept_is_refused():
    released = [{"line": _LOCK, "words": "forget it"}]

    assert _lock_codes(_locked(_LOCK), _locked(_LOCK, released=released)) == [
        "request_lock_released_and_kept"
    ]


def test_a_release_needs_the_rider_s_words():
    with pytest.raises(ValueError):
        _locked(released=[{"line": _LOCK, "words": " "}])


def test_agreed_spare_time_quotes_the_rider_itself_and_needs_no_stated_key():
    """D-68: each entry carries the rider's words, so 'stated' does not repeat them."""
    request = {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "09:00",
        "limits": {"max_distance_km": 80.0},
        "mandatory_stops": ["20 min in Świdnica"],
        "spare_time_taken": [
            {"day": 1, "minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Świdnica"]}
        ],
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


def test_a_self_quoting_field_amends_with_no_stated_key():
    """``spare_time_taken``'s entries quote the rider themselves (D-68)."""
    record = RequestRecord(
        request=TripRequest(title="T", track="t.gpx", default_start_time="09:00"),
        stated={"default_start_time": "nine"},
    )
    entry = {"day": 1, "minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Nysa"]}

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={"mandatory_stops": ["20 min in Nysa"], "spare_time_taken": [entry]},
            quotes={"mandatory_stops": {"20 min in Nysa": ["Nysa then"]}},
        ),
    )

    assert not issues and amended is not None
    assert amended.request.spare_time_taken[0].stated == "Yes, 20 min."
    assert "spare_time_taken" not in amended.stated
    assert "request_field_without_provenance" not in _codes(review_request(amended))


# --- each list item keeps its quotes across an amendment (D-42) ---------------


def _stops_record(lines: dict[str, list[str]], **request) -> RequestRecord:
    return RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
                "mandatory_stops": list(lines),
                **request,
            },
            "stated": {"default_start_time": "nine"},
            "quotes": {"mandatory_stops": lines} if lines else {},
        }
    )


def _replace(line: str, replaces: str, field: str = "mandatory_stops") -> dict:
    return {"field": field, "line": line, "replaces": replaces}


def test_an_amendment_carries_each_items_quotes_and_appends_the_new_words():
    """D-42: an edit to one line kept no line's quotes, the joined string retyped."""
    record = _stops_record({"Fort, 10 min": ["Q: «Fort?» A: «10 min»"], "meal": ["a meal halfway"]})

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={"mandatory_stops": ["Fort, 10 min", "meal in Bielawa", "Żabka, 5 min"]},
            quotes={
                "mandatory_stops": {
                    "meal in Bielawa": ["«1. b»"],
                    "Żabka, 5 min": ["a snack at the end"],
                }
            },
            replaces=[_replace("meal in Bielawa", "meal")],
        ),
    )

    assert not issues and amended is not None
    assert amended.quotes["mandatory_stops"] == {
        "Fort, 10 min": ["Q: «Fort?» A: «10 min»"],
        "meal in Bielawa": ["a meal halfway", "«1. b»"],
        "Żabka, 5 min": ["a snack at the end"],
    }
    assert [r.replaces for r in amended.replaces] == ["meal"]
    assert not review_request(amended).refused


def test_a_new_or_edited_item_without_words_is_refused():
    """An old quote never covers a new value (D-42), a carried list of them included."""
    record = _stops_record({"meal": ["a meal halfway"]})

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={"mandatory_stops": ["meal in Bielawa"]},
            replaces=[_replace("meal in Bielawa", "meal")],
        ),
    )

    assert amended is None
    assert issues[0].code == "amend_change_unaccounted"
    assert issues[0].detail["unquoted_items"] == {"mandatory_stops": ["meal in Bielawa"]}


def test_an_edit_replaces_does_not_name_starts_its_quotes_afresh():
    record = _stops_record({"meal": ["a meal halfway"]})

    amended, _ = amend_record(
        record,
        RequestAmendment(
            request={"mandatory_stops": ["meal in Bielawa"]},
            quotes={"mandatory_stops": {"meal in Bielawa": ["«1. b»"]}},
        ),
    )

    assert amended is not None
    assert amended.quotes["mandatory_stops"] == {"meal in Bielawa": ["«1. b»"]}


def test_a_day_and_a_lock_added_keep_the_quotes_already_held():
    """Replayed on 0.27.0: 'start Day 2 at 10:00' dropped Day 1's, a second lock the first's."""
    record = RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
                "start_time_overrides": {"1": "11:00"},
                "locked_decisions": ["night 1 in Nysa"],
            },
            "stated": {"default_start_time": "nine"},
            "quotes": {
                "start_time_overrides": {"1": ["day 1 at 11"]},
                "locked_decisions": {"night 1 in Nysa": ["lock Nysa"]},
            },
        }
    )

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={
                "start_time_overrides": {"1": "11:00", "2": "10:00"},
                "locked_decisions": ["night 1 in Nysa", "night 2 in Opole"],
            },
            quotes={
                "start_time_overrides": {"2": ["start Day 2 at 10:00"]},
                "locked_decisions": {"night 2 in Opole": ["and Opole too"]},
            },
        ),
    )

    assert not issues and amended is not None
    assert amended.quotes["start_time_overrides"] == {
        "1": ["day 1 at 11"],
        "2": ["start Day 2 at 10:00"],
    }
    assert amended.quotes["locked_decisions"]["night 1 in Nysa"] == ["lock Nysa"]

    moved, issues = amend_record(
        amended, RequestAmendment(request={"start_time_overrides": {"1": "10:30", "2": "10:00"}})
    )
    assert moved is None and issues[0].detail["unquoted_items"] == {"start_time_overrides": ["1"]}


def test_a_list_field_quoted_whole_is_refused():
    review = review_request(
        _record(
            request={**_record().request.model_dump(mode="json"), "mandatory_stops": ["Fort"]},
            stated={**_record().stated, "mandatory_stops": "the fort"},
        )
    )

    assert review.refused
    assert {"request_list_quoted_whole", "request_field_without_provenance"} <= set(_codes(review))


def test_a_replacement_names_an_edit_between_two_versions_or_is_refused():
    from gpx_to_trip.request import replacement_issues

    previous = _stops_record({"meal": ["m"], "Fort": ["f"]})

    def reason(lines: dict[str, list[str]], *replaces: dict, before=previous) -> list[str]:
        record = _stops_record(lines).model_copy(
            update={"replaces": RequestAmendment(request={}, replaces=list(replaces)).replaces}
        )
        return [issue.detail["reason"] for issue in replacement_issues(before, record)]

    edited = {"meal in Bielawa": ["b"], "Fort": ["f"]}
    assert reason(edited, _replace("meal in Bielawa", "meal")) == []
    assert reason(edited, _replace("meal in Bielawa", "meal"), before=None) == [
        "the run holds no earlier version for it to edit"
    ]
    assert reason(edited, _replace("lunch", "meal")) == ["the line is not in this version"]
    assert reason(edited, _replace("Fort", "meal"))[0].startswith("the line is already in")
    assert reason(edited, _replace("meal in Bielawa", "dinner"))[0].startswith(
        "the replaced line is not in"
    )
    kept = {"meal in Bielawa": ["b"], "meal": ["m"], "Fort": ["f"]}
    assert reason(kept, _replace("meal in Bielawa", "meal")) == [
        "the replaced line is still in this version"
    ]
    split = {"meal in Bielawa": ["b"], "meal by the lake": ["l"], "Fort": ["f"]}
    assert reason(
        split, _replace("meal in Bielawa", "meal"), _replace("meal by the lake", "meal")
    ) == ["the replaced line is named by another replacement too"]


def test_an_edit_of_an_edit_is_followed_to_its_last_line():
    from gpx_to_trip.request import line_successors

    v2 = _stops_record({"meal in Bielawa": ["b"]}).model_copy(
        update={
            "replaces": RequestAmendment(
                request={}, replaces=[_replace("meal in Bielawa", "meal")]
            ).replaces
        }
    )
    v3 = _stops_record({"meal at the lake": ["l"]}).model_copy(
        update={
            "replaces": RequestAmendment(
                request={}, replaces=[_replace("meal at the lake", "meal in Bielawa")]
            ).replaces
        }
    )

    assert line_successors([v2, v3]) == {("mandatory_stops", "meal"): "meal at the lake"}
    assert line_successors([v3]) == {("mandatory_stops", "meal in Bielawa"): "meal at the lake"}


def test_an_edited_locked_stop_line_is_refused_until_released():
    """D-72: a lock identical to a stop line locks it; changing the line needs the release."""
    line = "Fort Ostróg, 10 min"
    locked = _stops_record({line: ["exactly lock that"]}, locked_decisions=[line])
    locked = locked.model_copy(
        update={"quotes": {**locked.quotes, "locked_decisions": {line: ["exactly lock that"]}}}
    )
    edited = _stops_record({"Fort Ostróg, 20 min": ["20 then"]}, locked_decisions=[line])

    assert "request_locked_stop_edited" in _lock_codes(locked, edited)
    assert _lock_codes(locked, locked) == []

    released = RequestRecord.model_validate(
        {
            **_stops_record({"Fort Ostróg, 20 min": ["20 then"]}).model_dump(mode="json"),
            "released": [{"line": line, "words": "make it 20"}],
        }
    )
    assert _lock_codes(locked, released) == []


def test_run_3s_amendments_keep_every_earlier_quote_of_the_meal_line():
    """D-42, replayed: run 3 lost the meal's «(project default 30 min)» at v3 and its options at v4.

    The fixture is the run's v1-v5 converted once to a v1 record and four
    amendments; replayed, they rebuild the run's v5 request, and the meal line
    holds the words of v1, v3 and v4 in order, byte for byte.
    """
    import json
    from pathlib import Path

    from gpx_to_trip.request import lock_issues, replacement_issues

    fixture = json.loads(
        (
            Path(__file__).parents[1] / "fixtures" / "requests" / "20261121T192906Z-single-day.json"
        ).read_text(encoding="utf-8")
    )
    record = RequestRecord.model_validate(fixture["record"])
    assert not review_request(record).refused
    meal = record.request.mandatory_stops[1]
    said = list(record.quotes["mandatory_stops"][meal])
    for raw in fixture["amendments"]:
        amendment = RequestAmendment.model_validate(raw)
        amended, issues = amend_record(record, amendment)
        assert not issues and amended is not None
        assert not review_request(amended).refused
        assert replacement_issues(record, amended) == [] == lock_issues(record, amended)
        meal = next((r.line for r in amendment.replaces if r.replaces == meal), meal)
        said += amendment.quotes.get("mandatory_stops", {}).get(meal, [])
        record = amended

    # The run's own v5, read as this version reads a recorded request.
    expected = TripRequest.model_validate(fixture["expected_request"]).model_dump(mode="json")
    assert record.request.model_dump(mode="json") == expected
    assert record.quotes["mandatory_stops"][meal] == said
    assert len(said) == 3 and "(project default 30 min)" in said[0]


def test_an_amendment_naming_no_request_field_is_refused_and_names_it():
    amended, issues = amend_record(_record(), RequestAmendment(request={"dayz": 2}))

    assert amended is None
    assert [i.code for i in issues] == ["amend_field_unknown"]
    assert issues[0].detail == {"fields": ["dayz"]}


def test_an_amendment_leaving_an_invalid_request_is_refused_with_the_models_reason():
    amended, issues = amend_record(
        _record(), RequestAmendment(request={"days": 0}, stated={"days": "zero days"})
    )

    assert amended is None
    assert [i.code for i in issues] == ["amend_invalid"]
    assert issues[0].detail["errors"]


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
