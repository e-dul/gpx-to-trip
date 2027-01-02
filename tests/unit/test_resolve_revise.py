"""Tests for a decision on a stop line carried, settled or revised (D-55)."""

from __future__ import annotations

import pytest
from helpers.resolve_helpers import _codes, _one, _place, _reading, _request

from gpx_to_trip.models.request import RiderPreferences
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidates,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.resolve.revise import (
    parse_place_ref,
    revise_candidates,
    revised_ids,
    settled,
    settled_outcome,
)
from gpx_to_trip.resolve.stops import resolve_stops
from gpx_to_trip.types.result import Refusal

# --- the revision -----------------------------------------------------------------


def _resolved_biedronka():
    places = [
        _place("Biedronka", 64.2, osm_id=1, category="supplies"),
        _place("Biedronka", 64.6, osm_id=2, category="supplies"),
        _place("Wieża", 64.0, osm_id=7, category="attraction"),
        _place("Wieża", 64.0, osm_id=7, category="food"),
    ]
    request = _request(mandatory=["Biedronka", "somewhere scenic"])
    readings = [_reading("Biedronka", name="Biedronka"), _reading("somewhere scenic")]
    previous = StopCandidates(
        request_record="input/request-record-v1.json",
        places="places/places-001.json",
        window_km=4.0,
        candidates=resolve_stops(readings, request, places).candidates,
    )
    return request, places, previous


def _edited(previous: StopCandidates, index: int, outcome: dict, **document) -> StopCandidates:
    """The version as the agent hands it back: the whole document, one outcome edited."""
    data = previous.model_dump(mode="json")
    data["candidates"][index]["outcome"] = outcome
    data.update(document)
    return StopCandidates.model_validate(data)


def _place_outcome(osm_id, category="supplies", **retyped) -> dict:
    return {
        "resolution": "place",
        "osm_type": "node",
        "osm_id": osm_id,
        "category": category,
        "at_km": retyped.get("at_km", 0.0),
        "offset_m": retyped.get("offset_m", 0.0),
        "name": retyped.get("name"),
    }


def test_a_revision_refills_the_chosen_place_from_the_pass_and_keeps_the_rest():
    request, places, previous = _resolved_biedronka()
    # A retyped position is not trusted: it is refilled from the pass.
    draft = _edited(previous, 0, _place_outcome(2, at_km=99.0, name="typo"))

    revised = revise_candidates(previous, draft, request, places)

    assert not revised.refused
    outcome = revised.candidates[0].outcome
    assert isinstance(outcome, PlaceResolution)
    assert (outcome.osm_id, outcome.at_km, outcome.name) == (2, 64.6, "Biedronka")
    assert outcome.matched_on is None  # the agent chose it, not the rule
    assert revised.candidates[1] == previous.candidates[1]
    # The other line is still unresolved, and the structural checks still say so.
    assert _codes(revised) == {"stop_unresolved"}


def test_a_revision_may_choose_a_place_the_tool_never_offered():
    request, places, previous = _resolved_biedronka()
    draft = _edited(previous, 1, _place_outcome(7, category="attraction"))
    revised = revise_candidates(previous, draft, request, places)
    assert revised.candidates[1].outcome.osm_id == 7


def test_an_unchanged_draft_keeps_every_outcome_and_a_reordered_one_keeps_the_order():
    request, places, previous = _resolved_biedronka()
    data = previous.model_dump(mode="json")
    data["candidates"].reverse()

    revised = revise_candidates(previous, StopCandidates.model_validate(data), request, places)

    assert revised.candidates == previous.candidates


# --- a new call keeps what a revision decided ------------------------------------


def _decided_biedronka():
    """The run's previous version: the agent chose Biedronka 2 for the ambiguous line."""
    request, places, resolved = _resolved_biedronka()
    decided = revise_candidates(
        resolved, _edited(resolved, 0, _place_outcome(2)), request, places
    ).candidates
    return request, places, resolved.model_copy(update={"candidates": decided})


def test_a_revision_marks_only_what_it_changed_as_decided_and_a_draft_cannot():
    request, places, resolved = _resolved_biedronka()
    data = _edited(resolved, 0, _place_outcome(2)).model_dump(mode="json")
    data["candidates"][1]["decided"] = True  # unchanged: the agent cannot mark it

    revised = revise_candidates(resolved, StopCandidates.model_validate(data), request, places)

    assert [c.decided for c in revised.candidates] == [True, False]


def test_a_tools_outcome_is_made_afresh_when_the_request_changes():
    """The order of an unresolved line's options follows interest_categories (D-53)."""
    request, places, previous = _decided_biedronka()
    reordered = request.model_copy(
        update={"preferences": RiderPreferences(interest_categories=["attraction"])}
    )

    resolution = resolve_stops(
        [c.reading for c in previous.candidates], reordered, places, previous=previous
    )

    assert resolution.carried == [previous.candidates[0].candidate_id]
    assert resolution.candidates[1].decided is False


def test_a_new_call_keeps_the_place_a_revision_decided_and_remakes_the_tools_own():
    """Route 2: every resolve-stops call dropped the decided outcomes."""
    request, places, previous = _decided_biedronka()
    readings = [c.reading for c in previous.candidates]

    resolution = resolve_stops(readings, request, places, previous=previous)

    decided, scenic = resolution.candidates
    assert decided.outcome == previous.candidates[0].outcome
    assert scenic.outcome == previous.candidates[1].outcome  # remade, not carried
    assert resolution.carried == [decided.candidate_id]
    assert resolution.to_dict()["carried"] == [decided.candidate_id]
    assert "stop_decision_not_carried" not in _codes(resolution)


def test_a_decided_place_is_refilled_from_the_new_pass():
    request, places, previous = _decided_biedronka()
    moved = [
        p if p.osm_id != 2 else _place("Biedronka", 64.7, osm_id=2, category="supplies")
        for p in places
    ]

    resolution = resolve_stops(
        [c.reading for c in previous.candidates], request, moved, previous=previous
    )

    assert resolution.candidates[0].outcome.at_km == 64.7


def test_a_decision_that_cannot_be_kept_is_said_and_the_line_resolved_afresh():
    request, places, previous = _decided_biedronka()
    readings = [c.reading for c in previous.candidates]
    cases = {
        "its line was read differently this time": (
            [_reading("Biedronka", name="Biedronka", at_km=64.2), readings[1]],
            places,
        ),
        "its place is not in this discovery pass": (
            readings,
            [p for p in places if p.osm_id != 2],
        ),
    }
    for reason, (given, pass_) in cases.items():
        resolution = resolve_stops(given, request, pass_, previous=previous)

        assert resolution.carried == []
        (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
        assert issue.severity == "warning" and issue.detail["reason"] == reason

    gone = _request(mandatory=["somewhere scenic"])
    resolution = resolve_stops([readings[1]], gone, places, previous=previous)
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
    assert issue.detail["reason"] == (
        "its line is not in this request version, and no replaces names its edit"
    )


def test_a_revision_refuses_what_it_is_not_for():
    request, places, previous = _resolved_biedronka()
    data = previous.model_dump(mode="json")

    def _codes_of(draft):
        refused = revise_candidates(previous, draft, request, places)
        assert refused.refused and refused.candidates == []
        return _codes(refused)

    # A place the pass does not hold.
    assert _codes_of(_edited(previous, 0, _place_outcome(99))) == {"stop_place_not_in_pass"}
    # A changed reading: a better reading is a new resolve-stops call.
    changed = {**data, "candidates": [dict(c) for c in data["candidates"]]}
    changed["candidates"][0] = {
        **changed["candidates"][0],
        "reading": {**changed["candidates"][0]["reading"], "name": "Lidl"},
    }
    assert _codes_of(StopCandidates.model_validate(changed)) == {"stop_reading_changed"}
    # A candidate left out.
    dropped = {**data, "candidates": data["candidates"][:1]}
    assert _codes_of(StopCandidates.model_validate(dropped)) == {"stop_candidate_missing"}
    # A candidate the version revised does not hold: a line it never read.
    extra = dict(data["candidates"][0])
    extra["reading"] = {**extra["reading"], "line": "a line resolve-stops never read"}
    extra["candidate_id"] = candidate_id(extra["reading"]["field"], extra["reading"]["line"])
    invented = {**data, "candidates": [*data["candidates"], extra]}
    assert _codes_of(StopCandidates.model_validate(invented)) == {"stop_candidate_unknown"}
    # Another request version or pass named in the draft.
    other = _edited(previous, 0, data["candidates"][0]["outcome"], places="places/places-002.json")
    assert _codes_of(other) == {"stop_candidates_draft_mismatch"}


def test_a_revision_cannot_adjust_the_riders_minutes():
    """D-90's rider row: nothing may adjust the rider's figure."""
    places = [_place("Twierdza", 20.0, osm_id=1)]
    line = "two hours at the fortress"
    request = _request(locked=[line])
    previous = StopCandidates(
        request_record="input/request-record-v1.json",
        places="places/places-001.json",
        window_km=4.0,
        candidates=resolve_stops(
            [_reading(line, field="locked_decisions", name="Twierdza", minutes=120)],
            request,
            places,
        ).candidates,
    )
    unchanged = revise_candidates(previous, previous, request, places)
    assert unchanged.candidates[0].reading.minutes == 120

    data = previous.model_dump(mode="json")
    data["candidates"][0]["reading"]["minutes"] = 45
    adjusted = revise_candidates(previous, StopCandidates.model_validate(data), request, places)
    assert _codes(adjusted) == {"stop_reading_changed"}
    assert adjusted.candidates == []


# --- a decision carried across an edited line (D-55) ----------------


def _edited_lines(*lines_and_readings):
    """A new request version with these mandatory lines, beside the scenic one."""
    readings = [*lines_and_readings, _reading("somewhere scenic")]
    return _request(mandatory=[r.line for r in readings]), readings


_EDIT = {("mandatory_stops", "Biedronka"): "Biedronka, 10 min"}


def test_a_line_edited_only_in_its_minutes_keeps_its_settled_place():
    """A recorded run: "…; merge total 40min" dropped the lunch's place, and the stop fell back.

    The request's replaces names the edit (D-55); without it the old line is
    gone, and the decision with it, said.
    """
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(_reading("Biedronka, 10 min", name="Biedronka", minutes=10))

    resolution = resolve_stops(readings, request, places, previous=previous, successors=_EDIT)

    edited = resolution.candidates[0]
    assert edited.decided and edited.outcome.osm_id == 2
    assert resolution.carried == [edited.candidate_id]
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_carried_across_edit"]
    assert issue.severity == "info"
    assert issue.detail["to"] == edited.candidate_id
    assert "stop_decision_not_carried" not in _codes(resolution)

    unnamed = resolve_stops(readings, request, places, previous=previous)
    assert unnamed.carried == []
    (issue,) = [i for i in unnamed.issues if i.code == "stop_decision_not_carried"]
    assert issue.detail["reason"].startswith("its line is not in this request version")


def test_an_edit_goes_to_the_line_replaces_names_beside_one_sharing_its_place():
    """Two lines reading one place no longer drop the decision: replaces says which is the edit."""
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(
        _reading("Biedronka, 10 min", name="Biedronka", minutes=10),
        _reading("Biedronka again on the way", name="Biedronka"),
    )

    resolution = resolve_stops(readings, request, places, previous=previous, successors=_EDIT)

    assert resolution.carried == [resolution.candidates[0].candidate_id]
    assert not resolution.candidates[1].decided


def test_an_edit_that_moves_the_place_drops_the_decision():
    """Runs 1 and 3: each decided line later edited also named another place."""
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(
        _reading("Biedronka, 10 min", name="Biedronka", at_km=64.2, minutes=10)
    )

    resolution = resolve_stops(readings, request, places, previous=previous, successors=_EDIT)

    assert resolution.carried == []
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
    assert issue.detail["reason"] == "its line was read differently this time"


def test_the_same_line_read_with_new_minutes_keeps_its_place_too():
    request, places, previous = _decided_biedronka()
    readings = [c.reading for c in previous.candidates]
    readings[0] = readings[0].model_copy(update={"minutes": 10})

    resolution = resolve_stops(readings, request, places, previous=previous)

    assert resolution.candidates[0].decided and resolution.candidates[0].outcome.osm_id == 2


def test_a_line_whose_settlement_changed_drops_its_decision():
    _, places, previous = _decided_biedronka()
    request, readings = _edited_lines(
        _reading("Biedronka in Bielawa", name="Biedronka", settlement="Bielawa")
    )

    resolution = resolve_stops(readings, request, places, previous=previous)

    assert resolution.carried == []
    (issue,) = [i for i in resolution.issues if i.code == "stop_decision_not_carried"]
    assert "settle-stop" in issue.message and "save-stop-candidates" not in issue.message


def test_settling_names_one_place_of_the_pass_or_refuses():
    both = [
        _place("Rynek", 5.0, osm_id=7, category="food"),
        _place("Rynek", 5.0, osm_id=7, category="supplies"),
    ]

    assert parse_place_ref("way/12") == ("way", 12)
    with pytest.raises(Refusal) as invalid:
        parse_place_ref("node/x")
    assert invalid.value.code == "settle_place_invalid"
    with pytest.raises(Refusal) as ambiguous:
        settled_outcome(place=("node", 7), position=None, category=None, places=both, pass_name="p")
    assert ambiguous.value.code == "settle_place_ambiguous"
    # Each caller's own way: the command's option, and the draft's key.
    assert "food, supplies" in str(ambiguous.value)
    assert "`--category` on `settle-stop`" in str(ambiguous.value)
    assert "`category` beside `place`" in str(ambiguous.value)
    with pytest.raises(Refusal) as absent:
        settled_outcome(place=("node", 8), position=None, category=None, places=both, pass_name="p")
    assert absent.value.code == "stop_place_not_in_pass"
    outcome = settled_outcome(
        place=("node", 7), position=None, category="food", places=both, pass_name="p"
    )
    assert (outcome.category, outcome.at_km) == ("food", 5.0)
    with pytest.raises(Refusal) as stray:
        settled_outcome(place=None, position=3.0, category="food", places=[], pass_name="p")
    assert stray.value.code == "settle_category_without_place"
    assert (
        settled_outcome(place=None, position=3.0, category=None, places=[], pass_name="p").at_km
        == 3.0
    )


def test_a_settled_version_changes_one_outcome_and_reports_it():
    places = [_place("Fort", 12.0, osm_id=1)]
    resolution = _one([_reading("Fort", name="Fort", at_km=12.0)], places)
    previous = StopCandidates(
        request_record="r", places="p", window_km=None, candidates=resolution.candidates
    )
    (candidate,) = previous.candidates

    draft = settled(previous, candidate.candidate_id, PositionResolution(at_km=13.0), "v1")

    assert revised_ids(previous, draft.candidates) == [candidate.candidate_id]
    with pytest.raises(Refusal) as missing:
        settled(previous, "nope", PositionResolution(at_km=13.0), "v1")
    assert missing.value.code == "stop_candidate_not_found"
