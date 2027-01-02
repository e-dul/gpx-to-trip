"""A request's versions: an amendment carries every quote, lock and line edit forward.

A correction makes a new version of the request (procedure §10). What the rider
said before must survive it: each item's quotes (D-42), each locked decision
unless the rider released it (D-72), and each edited line's link to the one it
replaces.
"""

from __future__ import annotations

import itertools

import pytest

from gpx_to_trip.models.request import RiderPreferences, TripRequest
from gpx_to_trip.models.request_record import RequestAmendment, RequestRecord
from gpx_to_trip.request.draft import refusal_reason
from gpx_to_trip.request.review import review_request as _review_request
from gpx_to_trip.request.review import save_issues
from gpx_to_trip.request.versions import (
    amend_record,
    assumed_values,
    assumption_issues,
    day_count_issues,
    line_successors,
    lock_issues,
    replacement_issues,
)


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


def review_request(record: RequestRecord):
    """The review, the track resolving: no test here is about the track."""
    return _review_request(record, track_found=True)


def _codes(review) -> list[str]:
    return [issue.code for issue in review.issues]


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


def test_an_amendment_restating_a_value_in_another_form_changes_nothing():
    """A recorded run was refused "08:00" against the stored "08:00:00" (D-44)."""
    record = RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "t.gpx",
                "default_start_time": "09:00",
                "preferences": {"resupply_every": {"every": {"km": 25}}},
                "day_terms": {"2": {"start_time": "10:00"}},
            },
            "stated": {
                "default_start_time": "nine",
                "preferences.resupply_every": "a shop every 25 km",
                "day_terms.2.start_time": "day 2 from 10",
            },
        }
    )
    stored = record.request.model_dump(mode="json")
    assert stored["default_start_time"] == "09:00:00"

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={
                "default_start_time": "09:00",
                "preferences": {"resupply_every": {"every": {"km": 25}}},
                "day_terms": {"2": {"start_time": "10:00:00"}},
            }
        ),
    )

    assert not issues and amended is not None
    assert amended.request == record.request
    assert amended.stated == record.stated


def test_an_amendment_in_another_form_still_needs_a_quote_for_a_real_change():
    record = _record()

    _, issues = amend_record(
        record,
        RequestAmendment(
            request={"default_start_time": "09:00", "limits": {"max_distance_km": 90}}
        ),
    )

    assert [issue.code for issue in issues] == ["amend_change_unaccounted"]
    assert issues[0].detail["fields"] == ["limits.max_distance_km"]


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


def test_a_self_quoting_field_amends_with_no_stated_key():
    """A day's ``spare_time_taken`` entries quote the rider themselves (D-68)."""
    record = RequestRecord(
        request=TripRequest(title="T", track="t.gpx", default_start_time="09:00"),
        stated={"default_start_time": "nine"},
    )
    entry = {"minutes": 20, "stated": "Yes, 20 min.", "lines": ["20 min in Nysa"]}

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={
                "mandatory_stops": ["20 min in Nysa"],
                "day_terms": {"1": {"spare_time_taken": [entry]}},
            },
            quotes={"mandatory_stops": {"20 min in Nysa": ["Nysa then"]}},
        ),
    )

    assert not issues and amended is not None
    assert amended.request.day_terms[1].spare_time_taken[0].stated == "Yes, 20 min."
    assert not [key for key in amended.stated if key.startswith("day_terms")]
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


def test_a_day_and_a_lock_added_keep_the_words_already_held():
    """Replayed on 0.27.0: 'start Day 2 at 10:00' dropped Day 1's, a second lock the first's."""
    record = RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "example/single-day.gpx",
                "default_start_time": "09:00",
                "day_terms": {"1": {"start_time": "11:00"}},
                "locked_decisions": ["night 1 in Nysa"],
            },
            "stated": {"default_start_time": "nine", "day_terms.1.start_time": "day 1 at 11"},
            "quotes": {"locked_decisions": {"night 1 in Nysa": ["lock Nysa"]}},
        }
    )

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={
                "day_terms": {"2": {"start_time": "10:00"}},
                "locked_decisions": ["night 1 in Nysa", "night 2 in Opole"],
            },
            stated={"day_terms.2.start_time": "start Day 2 at 10:00"},
            quotes={"locked_decisions": {"night 2 in Opole": ["and Opole too"]}},
        ),
    )

    assert not issues and amended is not None
    assert amended.request.for_day(1).start_time.hour == 11
    assert amended.request.for_day(2).start_time.hour == 10
    assert amended.stated["day_terms.1.start_time"] == "day 1 at 11"
    assert amended.stated["day_terms.2.start_time"] == "start Day 2 at 10:00"
    assert amended.quotes["locked_decisions"]["night 1 in Nysa"] == ["lock Nysa"]

    moved, issues = amend_record(
        amended, RequestAmendment(request={"day_terms": {"1": {"start_time": "10:30"}}})
    )
    assert moved is None and issues[0].detail["fields"] == ["day_terms.1.start_time"]


def test_a_day_given_null_is_removed_with_its_words():
    record = RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "t.gpx",
                "default_start_time": "09:00",
                "day_terms": {"2": {"start_time": "10:00", "limits": {"max_finish_time": "17:00"}}},
            },
            "stated": {"default_start_time": "nine", "day_terms.2": "day 2 from 10, done by 17"},
        }
    )

    amended, issues = amend_record(record, RequestAmendment(request={"day_terms": {"2": None}}))

    assert not issues and amended is not None
    assert amended.request.day_terms == {}
    assert "day_terms.2" in amended.stated  # a whole-day quote stays, as a whole-field one does
    assert "request_provenance_names_no_value" in _codes(review_request(amended))


def test_a_day_limit_amended_keeps_the_days_other_values():
    record = RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "t.gpx",
                "default_start_time": "09:00",
                "day_terms": {"2": {"start_time": "10:00", "limits": {"max_finish_time": "17:00"}}},
            },
            "stated": {
                "default_start_time": "nine",
                "day_terms.2.start_time": "day 2 from 10",
                "day_terms.2.limits.max_finish_time": "done by 17",
            },
        }
    )

    amended, issues = amend_record(
        record,
        RequestAmendment(
            request={"day_terms": {"2": {"limits": {"max_finish_time": "18:00"}}}},
            stated={"day_terms.2.limits.max_finish_time": "18 is fine"},
        ),
    )

    assert not issues and amended is not None
    day = amended.request.for_day(2)
    assert (day.start_time.hour, day.limits.max_finish_time.hour) == (10, 18)
    assert amended.stated["day_terms.2.start_time"] == "day 2 from 10"


def test_an_amendment_naming_a_moved_field_is_told_where_it_went():
    record = RequestRecord(
        request=TripRequest(title="T", track="t.gpx", default_start_time="09:00"),
        stated={"default_start_time": "nine"},
    )

    amended, issues = amend_record(
        record, RequestAmendment(request={"start_time_overrides": {"2": "10:00"}})
    )

    assert amended is None
    assert issues[0].code == "amend_field_unknown"
    assert issues[0].detail["renamed"] == {"start_time_overrides": "day_terms.<day>.start_time"}


def _three_days(**day_terms) -> RequestRecord:
    """Three days, day 2 ending by 19:00 in the rider's words, or the ``day_terms`` given."""
    return RequestRecord.model_validate(
        {
            "request": {
                "title": "T",
                "track": "example/multi-day.gpx",
                "default_start_time": "09:00",
                "days": 3,
                "day_terms": day_terms or {"2": {"limits": {"max_finish_time": "19:00"}}},
                "mandatory_stops": ["Castle, 20 min"],
            },
            "stated": {
                "default_start_time": "nine",
                "days": "three days",
                "day_terms.2.limits.max_finish_time": "day 2 ~19:00",
            },
            "quotes": {"mandatory_stops": {"Castle, 20 min": ["the castle, 20 min"]}},
            "source": "conversation",
        }
    )


def test_a_day_count_change_reads_back_each_days_values():
    previous = _three_days()
    amended, issues = amend_record(
        previous, RequestAmendment(request={"days": 2}, stated={"days": "make it two days"})
    )
    assert not issues
    found = day_count_issues(previous, amended, "input/request-record-001.json")
    assert [issue.code for issue in found] == ["request_day_terms_unconfirmed"]
    assert found[0].severity == "error"
    entry = found[0].detail["entries"][0]
    assert entry["day"] == 2
    assert entry["values"] == {"limits": {"max_finish_time": "19:00:00"}}
    assert entry["words"] == {"stated:day_terms.2.limits.max_finish_time": "day 2 ~19:00"}
    assert "'day 2 ~19:00'" in found[0].message
    saved = save_issues(amended, previous, "input/request-record-001.json", track_found=True)
    assert "the day count changed" in refusal_reason(saved)


def test_a_day_kept_in_the_riders_words_or_dropped_passes():
    previous = _three_days()
    kept, _ = amend_record(
        previous,
        RequestAmendment(
            request={"days": 2},
            stated={"days": "make it two days", "day_terms.2": "keep 19:00 on day 2"},
        ),
    )
    dropped, _ = amend_record(
        previous,
        RequestAmendment(request={"days": 2, "day_terms": {"2": None}}, stated={"days": "two"}),
    )
    assert day_count_issues(previous, kept) == []
    assert day_count_issues(previous, dropped) == []


def test_no_read_back_without_a_count_before_or_a_change():
    previous = _three_days()
    unchanged, _ = amend_record(
        previous, RequestAmendment(request={"title": "U"}, stated={"title": "call it U"})
    )
    assert day_count_issues(previous, unchanged) == []
    no_count = previous.model_copy(
        update={"request": previous.request.model_copy(update={"days": None})}
    )
    assert day_count_issues(no_count, previous) == []
    assert day_count_issues(None, previous) == []


def test_spare_time_agreed_on_a_day_is_read_back_with_its_words():
    agreed = {"minutes": 20, "stated": "yes, 20 min", "lines": ["Castle, 20 min"]}
    previous = _three_days(**{"3": {"spare_time_taken": [agreed]}})
    amended, _ = amend_record(
        previous, RequestAmendment(request={"days": 4}, stated={"days": "four days then"})
    )
    found = day_count_issues(previous, amended)
    assert found[0].detail["entries"][0]["words"] == {
        "agreed:day_terms.3.spare_time_taken.1": "yes, 20 min"
    }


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

    previous = _stops_record({"meal": ["m"], "Fort": ["f"]})

    def reason(lines: dict[str, list[str]], *replaces: dict, before=previous) -> list[str]:
        record = _stops_record(lines).model_copy(
            update={"replaces": RequestAmendment(request={}, replaces=list(replaces)).replaces}
        )
        issues = replacement_issues(before, record)
        assert {(i.code, i.severity) for i in issues} <= {("request_replacement_invalid", "error")}
        return [issue.detail["reason"] for issue in issues]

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


_RIDERS = ("stated", "derived")
_ACCOUNTS = (None, "assumed", *_RIDERS)
_TRIP_AND_DAY = {
    "buffer": ("limits.buffer_minutes", "day_terms.2.limits.buffer_minutes", 25.0, 10.0),
    "distance": ("limits.max_distance_km", "day_terms.2.limits.max_distance_km", 80.0, 100.0),
    "start": ("default_start_time", "day_terms.2.start_time", "08:00:00", "10:00:00"),
}


def _account(kind: str, key: str) -> dict:
    """One value's account of ``kind``, as a record or an amendment holds it."""
    words = f"{kind} words for {key}"
    return {kind: {key: {"from_words": [words], "reasoning": "r"} if kind == "derived" else words}}


def _at(path: str, value) -> dict:
    """The request holding ``value`` at a dotted ``path``."""
    for part in reversed(path.split(".")):
        value = {part: value}
    return value


def _giving(path: str, kind: str, value) -> RequestAmendment:
    return RequestAmendment.model_validate({"request": _at(path, value), **_account(kind, path)})


def _bare() -> RequestRecord:
    """A request whose start is assumed and which sets no limit."""
    return RequestRecord.model_validate(
        {
            "request": {"title": "T", "track": "t.gpx", "default_start_time": "09:00"},
            "assumed": {"default_start_time": "the usual start"},
            "source": "conversation",
        }
    )


def _saved(steps) -> tuple[RequestRecord, bool]:
    """The last version ``steps`` leave, a refused one not saved, and whether any was refused."""
    held, refused = _bare(), False
    for path, kind, value in steps:
        amended, issues = amend_record(held, _giving(path, kind, value))
        assert amended is not None, issues
        errors = [
            issue
            for issue in save_issues(amended, held, "v", track_found=True)
            if issue.severity == "error"
        ]
        assert {issue.code for issue in errors} <= {"request_assumption_over_rider"}
        refused = refused or bool(errors)
        held = held if errors else amended
    return held, refused


@pytest.mark.parametrize("field", _TRIP_AND_DAY)
@pytest.mark.parametrize("day_first", [False, True])
@pytest.mark.parametrize(("trip", "day"), list(itertools.product(_ACCOUNTS, _ACCOUNTS)))
def test_day_2_is_never_planned_on_an_assumption_over_the_riders_value(field, day_first, trip, day):
    trip_path, day_path, trip_value, day_value = _TRIP_AND_DAY[field]
    steps = [
        step
        for step in ((trip_path, trip, trip_value), (day_path, day, day_value))
        if step[1] is not None
    ]
    steps = steps[::-1] if day_first else steps

    held, refused = _saved(steps)

    assert refused == (trip in _RIDERS and day == "assumed")
    # A refused version is not saved: day 2 is planned on what was held before it.
    values = {path: value for path, _, value in (steps[:-1] if refused else steps)}
    untouched = "09:00:00" if field == "start" else None
    planned = held.request.for_day(2)
    now = (
        planned.start_time.isoformat()
        if field == "start"
        else getattr(planned.limits, trip_path.removeprefix("limits."))
    )
    assert now == values.get(day_path, values.get(trip_path, untouched))


@pytest.mark.parametrize("path_at", [0, 1])
@pytest.mark.parametrize("field", _TRIP_AND_DAY)
@pytest.mark.parametrize("same_value", [False, True])
@pytest.mark.parametrize(("first", "then"), list(itertools.product(_ACCOUNTS[1:], _ACCOUNTS[1:])))
def test_an_assumption_never_replaces_the_riders_value_and_their_words_replace_it(
    path_at, field, same_value, first, then
):
    path = _TRIP_AND_DAY[field][path_at]
    value, other = _TRIP_AND_DAY[field][2:]
    held, refused = _saved([(path, first, value), (path, then, value if same_value else other)])

    assert refused == (first in _RIDERS and then == "assumed")
    owner = first if refused else then
    accounts = {k: getattr(held, k) for k in _ACCOUNTS[1:]}
    assert [name for name, account in accounts.items() if path in account] == [owner]


def test_an_assumed_value_is_confirmed_in_the_riders_words_without_restating_it():
    assumed, _ = amend_record(_bare(), _giving("limits.buffer_minutes", "assumed", 20))

    confirmed, issues = amend_record(
        assumed,
        RequestAmendment(request={}, stated={"limits.buffer_minutes": "20 is fine"}),
    )

    assert not issues and confirmed is not None
    assert confirmed.request.limits.buffer_minutes == 20
    assert confirmed.stated["limits.buffer_minutes"] == "20 is fine"
    assert "limits.buffer_minutes" not in confirmed.assumed
    assert not [
        issue
        for issue in save_issues(confirmed, assumed, "v", track_found=True)
        if issue.severity == "error"
    ]


def test_a_refused_assumption_names_the_riders_value_and_words():
    stated, _ = amend_record(_bare(), _giving("limits.buffer_minutes", "stated", 25))
    amended, _ = amend_record(stated, _giving("limits.buffer_minutes", "assumed", 10))

    found = assumption_issues(stated, amended, "input/request-record-v2.json")

    assert [(issue.code, issue.severity) for issue in found] == [
        ("request_assumption_over_rider", "error")
    ]
    entry = found[0].detail["entries"][0]
    assert (entry["field"], entry["value"], entry["riders_value"]) == (
        "limits.buffer_minutes",
        10.0,
        25.0,
    )
    assert "'stated words for limits.buffer_minutes'" in found[0].message
    assert "input/request-record-v2.json" in found[0].message
    assert "an assumed value stands" in refusal_reason(found)


def test_a_whole_field_account_covers_the_values_no_longer_key_names():
    """'limits' quoted whole is the rider's for each limit but the one assumed by its own key."""
    record = _record(
        request={
            **_record().request.model_dump(mode="json"),
            "limits": {"max_distance_km": 80, "buffer_minutes": 10},
        },
        assumed={"limits.buffer_minutes": "a usual margin"},
    )
    assert assumption_issues(None, record) == []
    assert assumption_issues(record, record) == []

    whole = record.model_copy(
        update={
            "stated": {"default_start_time": "nine"},
            "assumed": {"limits": "usual figures"},
        }
    )
    found = assumption_issues(record, whole)
    assert [entry["field"] for entry in found[0].detail["entries"]] == ["limits.max_distance_km"]


def test_the_assumed_values_are_read_by_the_longest_key():
    record = _record(
        request={
            **_record().request.model_dump(mode="json"),
            "limits": {"max_distance_km": 80, "buffer_minutes": 10},
            "day_terms": {"2": {"limits": {"buffer_minutes": 5, "max_distance_km": 40}}},
        },
        stated={
            "limits.max_distance_km": "80 at most",
            "default_start_time": "nine",
            "day_terms.2.limits.max_distance_km": "40 on day 2",
        },
        assumed={"limits": "usual figures", "day_terms.2": "a short day"},
    )

    assert assumed_values(record) == {
        "limits.buffer_minutes",
        "day_terms.2.limits.buffer_minutes",
    }


def test_a_value_the_rider_gave_up_may_be_assumed_and_a_days_null_restores_the_trips():
    stated, _ = amend_record(_bare(), _giving("limits.buffer_minutes", "stated", 25))
    cleared, _ = amend_record(
        stated, RequestAmendment(request={"limits": {"buffer_minutes": None}})
    )
    assumed, _ = amend_record(cleared, _giving("limits.buffer_minutes", "assumed", 10))
    assert assumption_issues(stated, cleared) == []
    assert assumption_issues(cleared, assumed) == []

    day, _ = amend_record(_bare(), _giving("day_terms.2.limits.buffer_minutes", "assumed", 10))
    amendment = _giving("limits.buffer_minutes", "stated", 25)
    kept, _ = amend_record(day, amendment)
    assert assumption_issues(day, kept)[0].detail["entries"][0]["held_in"] == "this version"
    dropped, _ = amend_record(
        day,
        amendment.model_copy(update={"request": {**amendment.request, "day_terms": {"2": None}}}),
    )
    assert assumption_issues(day, dropped) == []
