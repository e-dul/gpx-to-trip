"""Tests for the records of a correction's reach (D-103)."""

from __future__ import annotations

from gpx_to_trip.types.correction import Change, Reached


def _reached(**overrides) -> Reached:
    defaults = {
        "compared_with": "stages/stages-v1.json",
        "request_from": "input/request-record-v1.json",
        "request_to": "input/request-record-v2.json",
        "variant_id": "3d",
        "changes": [Change("day_terms.2.start_time", "day", [2])],
        "frame": False,
        "days_reached": [2],
        "days_differ": [2],
        "days_kept": [1, 3],
        "other_inputs": [],
    }
    return Reached(**{**defaults, **overrides})


def test_a_change_says_its_note_only_where_it_has_one():
    assert Change("title", "none", []).to_dict() == {"field": "title", "reach": "none", "days": []}
    assert Change("x", "unnamed", [1], "every day").to_dict()["note"] == "every day"


def test_the_reach_is_the_response_shape():
    assert _reached().to_dict() == {
        "compared_with": "stages/stages-v1.json",
        "request": {"from": "input/request-record-v1.json", "to": "input/request-record-v2.json"},
        "variant_id": "3d",
        "changes": [{"field": "day_terms.2.start_time", "reach": "day", "days": [2]}],
        "outline_again": False,
        "days_reached": [2],
        "days_differ": [2],
        "days_kept": [1, 3],
        "other_inputs": [],
    }


def test_only_a_day_changed_outside_the_reach_is_warned_of_and_never_on_a_new_outline():
    assert _reached().issues() == []
    assert [i.detail["days"] for i in _reached(days_differ=[1, 2]).issues()] == [[1]]
    assert _reached(days_differ=[1, 2], frame=True).issues() == []
    assert _reached(days_differ=None).issues() == []


def test_a_day_another_input_moved_is_not_warned_of():
    """A new pass or new candidates explain a day the request does not reach."""
    reached = _reached(days_differ=[1, 2], other_inputs=["places/places-003.json"])
    assert reached.issues() == []
    assert reached.to_dict()["other_inputs"] == ["places/places-003.json"]
