"""A drafted request reviewed against where its values came from."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from gpx_to_trip.constants.stops import MANDATORY_STOPS
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.stops import PlannedStop, candidate_id
from gpx_to_trip.request.draft import set_fields
from gpx_to_trip.request.review import review_request as _review_request
from gpx_to_trip.request.review import spare_time_issues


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


@pytest.mark.parametrize("account", ["assumed", "stated"])
@pytest.mark.parametrize("on_a_day", [False, True])
def test_a_buffer_alone_bounds_no_day(account, on_a_day):
    """It is time kept, so the warning that nothing bounds a day stands."""
    held = {"limits": {"buffer_minutes": 20}}
    path = "day_terms.1.limits.buffer_minutes" if on_a_day else "limits.buffer_minutes"
    accounts = {"stated": {"default_start_time": "nine"}, "assumed": {}}
    accounts[account][path] = "20 min"
    record = _record(
        request={
            "title": "T",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            **({"day_terms": {"1": held}} if on_a_day else held),
        },
        **accounts,
    )

    assert "request_states_no_limits" in _codes(review_request(record))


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


# --- an agreement to fill a day, read back at save-plan (D-68) ---------------

_LINES = ["5 min at the mill", "5 min at the ruins", "10 min at the park"]


def _agreed(minutes, lines=tuple(_LINES), released=None) -> TripRequest:
    taken = {"stated": "Use up to 30 min of it, your pick. / ok, add them.", "lines": list(lines)}
    if minutes is not None:
        taken["minutes"] = minutes
    if released is not None:
        taken["released"] = released
    return TripRequest(
        title="T",
        track="t.gpx",
        default_start_time="09:00",
        mandatory_stops=_LINES,
        day_terms={1: {"spare_time_taken": [taken]}},
    )


def _day(number, lines=(), detour=0.0) -> DayPlan:
    stops = [
        PlannedStop(
            name=line,
            kind="attraction",
            minutes=float(line.split()[0]),
            at_km=10.0 + i,
            candidate_id=candidate_id(MANDATORY_STOPS, line),
            detour_min=detour,
        )
        for i, line in enumerate(lines)
    ]
    return DayPlan(day=number, start_km=0.0, end_km=40.0, distance_km=40.0, stops=stops)


@pytest.mark.parametrize(
    ("minutes", "detour"),
    [
        (30, 3.1),  # «up to 30», 20 + 9.3 placed: the closing run's case
        (30, 0.0),  # «use 30 min», 20 placed, the rider's yes to them
        (15, 3.0),  # «up to 15», 29 placed, the rider's yes to them
        (None, 1.0),  # «ok» to a proposal: no figure of the rider's
    ],
)
def test_an_agreement_whose_lines_are_its_days_stops_is_taken_whatever_its_figure(minutes, detour):
    request = _agreed(minutes)
    assert spare_time_issues(request, [_day(1, _LINES, detour)]) == []


def test_an_agreement_naming_no_line_yet_is_refused():
    (issue,) = spare_time_issues(_agreed(30, lines=()), [_day(1)])
    assert issue.code == "spare_time_not_placed" and issue.severity == "error"
    assert "names no stop line yet" in issue.message and "(30 min)" in issue.message
    assert issue.detail["agreed_minutes"] == 30 and issue.detail["lines_not_placed"] == []


def test_a_line_no_stop_of_its_day_answers_is_refused_naming_it():
    """A line moved to unresolved_stops, or dropped: no stop of the day answers it."""
    (issue,) = spare_time_issues(_agreed(30), [_day(1, _LINES[:2])])
    assert issue.detail["lines_not_placed"] == [_LINES[2]]
    assert repr(_LINES[2]) in issue.message


def test_a_line_answered_on_another_day_is_refused():
    (issue,) = spare_time_issues(_agreed(None), [_day(1, _LINES[:2]), _day(2, _LINES[2:])])
    assert issue.detail["day"] == 1 and issue.detail["lines_not_placed"] == [_LINES[2]]
    assert issue.detail["agreed_minutes"] is None and "min)" not in issue.message


def test_a_released_agreement_needs_no_line_placed():
    request = _agreed(30, released="skip the extra stops after all")
    assert spare_time_issues(request, [_day(1)]) == []
