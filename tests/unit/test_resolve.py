"""Tests for §3.1's structural checks, revisions and carried decisions (D-55)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from gpx_to_trip.models.request import RiderPreferences, TripRequest
from gpx_to_trip.models.stop_candidates import (
    LineReading,
    PlaceResolution,
    PositionResolution,
    StopCandidates,
    StopReading,
    StopReadings,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.resolve import (
    minutes_source_issues,
    parse_place_ref,
    read_lines,
    resolve_stops,
    revise_candidates,
    revised_ids,
    settled,
    settled_outcome,
    stop_lines,
)
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Refusal


def _place(name, at_km, *, osm_id, category="attraction", offset_m=50.0, tags=None) -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category=category,
        name=name,
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags=tags or {},
    )


def _request(mandatory=(), locked=(), interest_categories=()) -> TripRequest:
    return TripRequest(
        title="Bardo to Swidnica",
        track="example/single-day.gpx",
        default_start_time="08:00",
        mandatory_stops=list(mandatory),
        locked_decisions=list(locked),
        preferences={"interest_categories": list(interest_categories)},
    )


def _reading(line, *, field="mandatory_stops", **parts) -> StopReading:
    return StopReading(field=field, line=line, kind=parts.pop("kind", "attraction"), **parts)


def _one(readings, places, request=None, **kwargs):
    request = request or _request(mandatory=[r.line for r in readings])
    resolution = resolve_stops(readings, request, places, **kwargs)
    assert not resolution.refused, resolution.issues
    return resolution


def _codes(resolution) -> set[str]:
    return {issue.code for issue in resolution.issues}


def test_a_line_naming_a_place_the_request_declines_is_refused():
    """A recorded run: the request says both stop there and not there."""
    places = [_place("Zamek Grodno", 38.0, osm_id=1)]
    reading = _reading("Zamek Grodno", name="Zamek Grodno")
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/1"]

    resolution = resolve_stops([reading], request, places)

    assert resolution.refused
    assert resolution.candidates == []
    assert _codes(resolution) == {"stop_line_names_declined_place"}


# --- the readings draft's repairs (D-96) ----------------------------------------

_STOP, _LOCK = "Zamek Grodno, 15 min", "start at 8:00 at Bardo station"
_EDITED = "Zamek Grodno, 20 min"


def _draft(field, line, **parts) -> LineReading:
    return LineReading(
        candidate_id=candidate_id(field, line), kind=parts.pop("kind", "attraction"), **parts
    )


def _previous_of(request, readings) -> StopCandidates:
    return StopCandidates(
        request_record="input/request-record-v1.json",
        places="places/places-001.json",
        window_km=4.0,
        candidates=resolve_stops(readings, request, []).candidates,
    )


# Each line state by whether the draft reads it and whether the previous stop
# candidates hold its reading: the reading used, by its minutes (the draft's 30,
# the stored 15), or None; and the repair or refusal said.
_SWEEP = [
    # A line of this version: the agent's reading wins; none given, the stored one is carried.
    ("stop", True, True, 30, None),
    ("stop", True, False, 30, None),
    ("stop", False, True, 15, "stop_reading_carried"),
    ("stop", False, False, None, "mandatory_stop_unread"),
    ("lock", True, True, 30, None),
    ("lock", False, True, 15, "stop_reading_carried"),
    ("lock", False, False, None, None),
    # A lock identical to a stop line is read once, from the stop line.
    ("lock_is_stop", True, False, None, "stop_reading_lock_is_stop"),
    # A line an earlier version held: its reading is dropped, never carried.
    ("gone", True, True, None, "stop_reading_line_gone"),
    ("gone", True, False, None, "stop_reading_line_gone"),
    ("gone", False, True, None, None),
    # An id the run never held is refused, as before.
    ("never", True, False, None, "stop_line_not_in_request"),
]


@pytest.mark.parametrize(("state", "given", "stored", "minutes", "said"), _SWEEP)
def test_a_readings_draft_is_repaired_where_the_run_determines_it(
    state, given, stored, minutes, said
):
    field, line = {
        "stop": ("mandatory_stops", _STOP),
        "lock": ("locked_decisions", _LOCK),
        "lock_is_stop": ("locked_decisions", _STOP),
        "gone": ("mandatory_stops", _EDITED),
        "never": ("mandatory_stops", "Grodno castle"),
    }[state]
    before = _request(mandatory=[_EDITED if state == "gone" else _STOP], locked=[_LOCK])
    now = _request(mandatory=[_STOP], locked=[_LOCK, _STOP] if state == "lock_is_stop" else [_LOCK])
    reads_stop = (field, line) == ("mandatory_stops", _STOP)
    others = [] if reads_stop else [_draft("mandatory_stops", _STOP, minutes=30)]
    drafts = [*others, *([_draft(field, line, minutes=30)] if given else [])]
    previous = (
        _previous_of(
            before,
            [_reading(line, field=field, minutes=15)]
            + ([] if field == "mandatory_stops" else [_reading(_STOP, minutes=15)]),
        )
        if stored and state != "lock_is_stop"
        else None
    )
    held = {candidate_id(r["field"], r["line"]) for r in stop_lines(before)} | {
        candidate_id(r["field"], r["line"]) for r in stop_lines(now)
    }

    readings, issues = read_lines(drafts, now, held=held, previous=previous)
    if not any(i.severity == "error" for i in issues):
        issues += resolve_stops(readings, now, []).issues

    used = [r.minutes for r in readings if (r.field, r.line) == (field, line)]
    assert used == ([minutes] if minutes is not None else [])
    codes = {i.code for i in issues} - {"stop_unresolved"}
    assert codes == ({said} if said else set())
    if said and said.startswith("stop_reading"):
        assert all(i.severity == "info" for i in issues if i.code == said)


def test_a_repaired_draft_names_each_line_it_repaired():
    request = _request(mandatory=[_STOP, "somewhere scenic"])
    previous = _previous_of(request, [_reading(_STOP, minutes=15), _reading("somewhere scenic")])
    gone = candidate_id("mandatory_stops", _EDITED)

    readings, issues = read_lines(
        [_draft("mandatory_stops", "somewhere scenic"), _draft("mandatory_stops", _EDITED)],
        request,
        held={gone},
        previous=previous,
    )

    assert [r.line for r in readings] == ["somewhere scenic", _STOP]
    by_code = {i.code: i.detail["candidate_ids"] for i in issues}
    assert by_code == {
        "stop_reading_line_gone": [gone],
        "stop_reading_carried": [candidate_id("mandatory_stops", _STOP)],
    }


# --- the structural checks ------------------------------------------------------


def test_a_reading_of_a_line_the_request_does_not_hold_is_refused_and_lists_the_lines():
    request = _request(mandatory=["Zamek Grodno"])
    resolution = resolve_stops([_reading("Grodno castle", name="Zamek Grodno")], request, [])
    assert resolution.refused
    assert resolution.candidates == []
    issue = next(i for i in resolution.issues if i.code == "stop_line_not_in_request")
    assert issue.detail["lines"] == ["Zamek Grodno"]
    assert "'Zamek Grodno'" in issue.message


def test_a_mandatory_line_with_no_reading_is_refused_and_a_locked_one_is_not():
    request = _request(
        mandatory=["Zamek Grodno", "somewhere scenic for coffee"],
        locked=["start at 8:00", "two hours at the fortress"],
    )
    readings = [
        _reading("Zamek Grodno", name="Zamek Grodno"),
        _reading("two hours at the fortress", field="locked_decisions", name="Twierdza"),
    ]
    resolution = resolve_stops(readings, request, [])
    assert _codes(resolution) == {"mandatory_stop_unread"}
    assert resolution.issues[0].detail["line"] == "somewhere scenic for coffee"

    fixed = resolve_stops([*readings, _reading("somewhere scenic for coffee")], request, [])
    assert not fixed.refused
    # In the request's order, mandatory lines first.
    assert [c.reading.line for c in fixed.candidates] == [
        "Zamek Grodno",
        "somewhere scenic for coffee",
        "two hours at the fortress",
    ]


def test_two_lines_on_one_place_is_a_warning():
    places = [_place("Bielawa Rynek", 40.0, osm_id=1)]
    request = _request(mandatory=["lunch at Bielawa Rynek", "see Bielawa Rynek"])
    resolution = _one(
        [
            _reading("lunch at Bielawa Rynek", name="Bielawa Rynek"),
            _reading("see Bielawa Rynek", name="Bielawa Rynek"),
        ],
        places,
        request=request,
    )
    assert _codes(resolution) == {"stops_share_place"}


def test_a_request_with_no_stop_lines_resolves_to_nothing_without_refusing():
    resolution = resolve_stops([], _request(), [])
    assert not resolution.refused
    assert resolution.candidates == []


def test_a_newer_request_version_is_a_warning():
    resolution = _one([], [], request=_request(), newer_request="input/request-record-v2.json")
    assert _codes(resolution) == {"request_superseded"}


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


# --- the rider's minutes (D-55) -------------------------------------


def test_the_riders_minutes_travel_with_the_candidate_and_an_absent_figure_stays_absent():
    places = [_place("Twierdza Srebrna Góra", 20.0, osm_id=1)]
    line = "two hours at the fortress"
    request = _request(mandatory=["Twierdza Srebrna Góra"], locked=[line])
    readings = [
        _reading("Twierdza Srebrna Góra", name="Twierdza Srebrna Góra"),
        _reading(line, field="locked_decisions", name="Twierdza Srebrna Góra", minutes=120),
    ]
    resolution = _one(readings, places, request=request)

    unstated, stated = resolution.candidates
    assert stated.reading.minutes == 120
    # Unknown is not zero: a line with no figure carries none.
    assert unstated.reading.minutes is None
    dumped = unstated.model_dump(mode="json")
    assert dumped["reading"]["minutes"] is None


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


def test_a_settlement_is_no_stop_lines_match_until_a_town_line_is_read():
    """D-83: a town in ``name`` is no match; the agent reads it into ``settlement``."""
    places = [_place("Bielawa", 40.0, osm_id=1, category="settlement")]
    outcome = _one([_reading("stop in Bielawa", name="Bielawa")], places).candidates[0].outcome
    assert isinstance(outcome, UnresolvedResolution)
    assert outcome.considered == []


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


def test_sourced_minutes_must_cite_a_source_the_run_holds():
    reading = _reading("Fort, 40 min", minutes=40, minutes_source_ids=["w-1", "osm-food-1"])

    (issue,) = minutes_source_issues([reading], held={"osm-food-1"})

    assert issue.code == "minutes_source_not_recorded"
    assert issue.detail["readings"] == [{"line": "Fort, 40 min", "source_ids": ["w-1"]}]
    assert minutes_source_issues([reading], held={"w-1", "osm-food-1"}) == []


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


def test_an_off_ride_item_names_its_day_and_the_trip_has_it():
    """D-107: the day of an item off the ride is the planner's reading; the run cannot
    infer it, so a reading with none is refused, as is a day the trip does not have."""
    line = "Góra Zborów after the ride, 20 min"
    places = [_place("Góra Zborów", 68.2, osm_id=7)]
    request = _request(mandatory=[line]).model_copy(update={"days": 3})

    unread = resolve_stops([_reading(line, day_part="after_ride")], request, places)
    assert unread.refused and _codes(unread) == {"off_ride_stop_without_day"}

    past = resolve_stops([_reading(line, day_part="after_ride", day=4)], request, places)
    assert past.refused and _codes(past) == {"off_ride_stop_past_last_day"}

    (read,) = _one([_reading(line, day_part="after_ride", day=1)], places, request).candidates
    assert (read.reading.day_part, read.reading.day) == ("after_ride", 1)


def test_a_day_is_read_only_beside_an_off_ride_part():
    """A stop on the ride is the day whose riding passes it (D-107); a pin has no kind."""
    with pytest.raises(ValueError, match="off-ride item"):
        _reading("Zamek", day_part="ride", day=1)
    with pytest.raises(ValueError, match="off-ride item"):
        _reading("Zamek", day=1)
    # With a kind it is a stop, its day beside it; without one a pin (D-103).
    readings = StopReadings.model_validate(
        {
            "readings": [
                {"candidate_id": "a", "kind": "meal", "day_part": "after_ride", "day": 2},
                {"candidate_id": "b", "day": 1, "settlement": "Olkusz"},
            ]
        }
    )
    stop, pin = readings.readings
    assert (type(stop).__name__, stop.day) == ("LineReading", 2)
    assert type(pin).__name__ == "DayEndLineReading"


def test_a_lock_on_a_stop_line_is_one_stop_read_once():
    """D-72: "exactly lock that" of a proposed stop is a lock identical to its line."""
    line = "Fort Ostróg, 10 min"
    request = _request(mandatory=[line], locked=[line])
    places = [_place("Fort Ostróg", 17.8, osm_id=5, category="attraction")]
    stop = _reading(line, name="Fort Ostróg")

    resolution = resolve_stops([stop], request, places)

    assert not resolution.refused
    assert [c.reading.field for c in resolution.candidates] == ["mandatory_stops"]

    twice = resolve_stops(
        [stop, _reading(line, field="locked_decisions", name="Fort Ostróg")], request, places
    )
    assert twice.refused and twice.candidates == []
    assert _codes(twice) == {"stop_lock_read_twice"}


# --- the places inside a stop (D-83) ------------------------------------------


def _with_places(*refs, **parts) -> StopReading:
    return _reading(
        "1 h in the town",
        at_km=10.0,
        places=[{"ref": ref, "called": f"Sight {i}"} for i, ref in enumerate(refs)],
        **parts,
    )


def test_a_place_inside_a_stop_is_named_by_the_pass_one_set_aside_included():
    castle, mural = _place("Zamek", 10.1, osm_id=1), _place("Mural", 10.2, osm_id=2)

    resolution = _one([_with_places("node/1", "node/2", None)], [castle], aside=[mural])

    (candidate,) = resolution.candidates
    assert [p.name for p in candidate.reading.places] == ["Zamek", "Mural", None]


def test_a_place_inside_a_stop_the_pass_lacks_is_refused():
    reading = _with_places("node/1", "node/9")

    resolution = resolve_stops(
        [reading], _request(mandatory=[reading.line]), [_place("Zamek", 10.1, osm_id=1)]
    )

    assert resolution.refused
    (issue,) = [i for i in resolution.issues if i.code == "stop_place_not_in_pass"]
    assert issue.detail["ref"] == "node/9"


def test_a_place_inside_a_stop_the_request_declines_is_refused():
    reading = _with_places("node/1")
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/1"]

    resolution = resolve_stops([reading], request, [_place("Zamek", 10.1, osm_id=1)])

    assert [i.code for i in resolution.issues] == ["stop_line_names_declined_place"]


def test_a_place_is_listed_once_inside_a_stop():
    with pytest.raises(ValueError, match="node/1 listed more than once"):
        _with_places("node/1", "node/1")


def test_a_reading_with_no_places_is_stored_as_before():
    stored = _reading("Zamek", name="Zamek").model_dump(mode="json")

    assert "places" not in stored and "called" not in stored


def _sights(count: int) -> list:
    """Named sights 100 m apart along the track from km 10, the second the nearest to it."""
    return [
        _place(f"Sight {i}", 10.0 + i * 0.1, osm_id=i + 1, offset_m=40.0 if i == 1 else 300.0)
        for i in range(count)
    ]


def test_time_in_a_dense_area_is_a_position_at_its_nearest_sight_with_its_figures():
    resolution = _one([_reading("1 h in the old town", dense_area="node/4")], _sights(7))

    outcome = resolution.candidates[0].outcome
    assert (outcome.resolution, outcome.at_km) == ("position", 10.1)
    assert (outcome.area.ref, outcome.area.sights) == ("node/2", 7)
    assert (outcome.area.from_km, outcome.area.to_km) == (10.0, 10.6)


def test_a_ref_in_no_dense_area_is_unresolved_and_says_so():
    resolution = _one([_reading("1 h in the old town", dense_area="node/4")], _sights(5))

    outcome = resolution.candidates[0].outcome
    assert outcome.resolution == "unresolved"
    assert "No dense area of the pass holds node/4" in outcome.reason


def test_a_dense_area_says_where_the_stop_is_alone():
    for part in ({"at_km": 10.0}, {"settlement": "Town"}, {"category": "attraction"}):
        with pytest.raises(ValidationError, match="dense_area says where the stop is"):
            _reading("1 h in the old town", dense_area="node/4", **part)


def _town(**parts) -> StopReading:
    return _reading("1 h of sights after the ride", settlement="Town", minutes=60, **parts)


def _town_sights(count: int = 7) -> list:
    return [*_sights(count), _place("Town", 10.2, osm_id=99, category="settlement")]


def _offered(resolution) -> list:
    return [i for i in resolution.issues if i.code == "stop_without_places"]


def test_sightseeing_time_in_a_town_with_no_place_picked_names_its_first_sights():
    """Run 20270102T082147Z: an hour in Olkusz, nine sights mapped there, showed none."""
    (issue,) = _offered(_one([_town()], _town_sights()))

    assert issue.severity == "info"
    assert issue.detail["dense_area"]["sights"] == 7
    assert [p["ref"] for p in issue.detail["places"]][:2] == ["node/2", "node/1"]
    assert len(issue.detail["places"]) == 5


@pytest.mark.parametrize("name", [None, "The hill of caves"])
def test_time_in_a_dense_area_with_no_place_picked_is_told_too(name):
    """An area with no town is called by a name of its own."""
    assert _offered(_one([_reading("1 h there", dense_area="node/4", name=name)], _town_sights()))


@pytest.mark.parametrize(
    ("parts", "count"),
    [
        ({"places": [{"ref": "node/1", "called": "Sight"}]}, 7),
        ({"kind": "meal"}, 7),
        ({"name": "Window Rock"}, 7),
        ({}, 5),
    ],
    ids=["places picked", "a meal", "a stop named by its subject", "no group of sights"],
)
def test_no_sights_are_offered_where_none_are_owed(parts, count):
    resolution = resolve_stops(
        [reading := _town(**parts)], _request(mandatory=[reading.line]), _town_sights(count)
    )

    assert not _offered(resolution)


def test_a_declined_sight_is_not_among_those_offered():
    reading = _town()
    request = _request(mandatory=[reading.line])
    request.preferences.declined_places = ["node/2"]

    (issue,) = _offered(resolve_stops([reading], request, _town_sights()))

    assert "node/2" not in {p["ref"] for p in issue.detail["places"]}
    assert issue.detail["dense_area"]["sights"] == 6
