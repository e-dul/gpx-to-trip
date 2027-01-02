"""``apply_change``: a rider's answer taken to a new proposal in one call (D-122)."""

from __future__ import annotations

import json
import shutil
from itertools import combinations

import pytest
from helpers.change_helpers import (
    CASTLE,
    MUSEUM,
    NIGHT,
    OTHER_NIGHT,
    PARTS,
    _adds,
    _discovered,
    _pin,
    _reads,
    chosen_run,
    started_run,
)

from gpx_to_trip.constants.research import RANKING
from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.models.stop_candidates import StopReadings
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.change import apply_change
from gpx_to_trip.steps.request import save_request
from gpx_to_trip.steps.stages import propose_stages
from gpx_to_trip.steps.stops import resolve_readings
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_OK


@pytest.fixture
def run(capsys, tmp_path, single_day_gpx) -> Run:
    """Two days, the night pinned, the first proposal's variant chosen."""
    return chosen_run(capsys, tmp_path, single_day_gpx)


def _apply(run: Run, **draft):
    return apply_change(run, RequestChange.model_validate(draft), draft="change.json")


def _ran(result) -> list[str]:
    return [step["command"] for step in result.data["steps"]]


def _paths(run: Run) -> list[str]:
    return [row["path"] for row in run.documents()]


WHOLE = ["save-request", "resolve-stops", "propose-stages", "select-variant"]
SHOP = "The shop, 5 min"


# --- the cases of the design --------------------------------------------------


def test_a_stop_added_and_read_goes_through_every_step(run):
    result = _apply(
        run, amendment=_adds(CASTLE), readings=[_reads(CASTLE, "Castle", minutes=10)], rank_days=[1]
    )

    assert _ran(result) == [*WHOLE, "rank-candidates"]
    assert result.data["stopped"] is None and result.data["to_send"] == []
    assert result.data["stops"]["changed"] == [candidate_id("mandatory_stops", CASTLE)]
    assert "Castle" in result.data["selection"]["day_view"]
    assert [day["day"] for day in result.data["ranking"]["days"]] == [1]


def test_a_stop_added_with_no_length_is_reported_once_and_its_length_clears_it(run):
    """D-90: the answer that adds a stop says its length is still to ask."""
    result = _apply(run, amendment=_adds(CASTLE), readings=[_reads(CASTLE, "Castle")])

    assert _ran(result) == WHOLE
    (issue,) = [i for i in result.issues if i.code == "stop_without_minutes"]
    assert [row["line"] for row in issue.detail["stops"]] == [CASTLE]

    given = _apply(run, readings=[_reads(CASTLE, "Castle", minutes=10)])
    assert "stop_without_minutes" not in {i.code for i in given.issues}


def test_a_choice_that_did_not_change_is_repeated_with_its_reason(run):
    before = run.latest_document("selection")["path"]

    result = _apply(
        run,
        amendment={
            "request": {"notes": "avoid the main road"},
            "stated": {"notes": "avoid the main road"},
        },
    )

    row = run.latest_document("selection")
    assert _ran(result) == WHOLE and result.data["selection"]["repeated"] is True
    assert run.read_json(row["path"])["reason"] == "The even split."
    # The row says it is the earlier choice, and names the proposal it now answers.
    assert row["parameters"] == {"selection": before}
    assert row["derived_from"] == [run.latest_document("stages")["path"]]


def test_a_line_added_and_settled_in_one_draft(run):
    result = _apply(
        run,
        amendment=_adds(SHOP),
        readings=[_reads(SHOP, "Shop")],
        settled=[{"field": "mandatory_stops", "line": SHOP, "place": "node/4"}],
    )

    assert _ran(result)[1:3] == ["resolve-stops", "settle-stop"]
    # The match was ambiguous and is settled: nothing is said to be open any more.
    assert "stop_unresolved" not in [issue.code for issue in result.issues]
    (line,) = result.data["stops"]["changed"]
    held = {c["candidate_id"]: c for c in result.data["stops"]["candidates"]}
    assert held[line]["outcome"]["ref"] == "node/4"


def test_a_name_matching_two_places_is_reported_and_settled_by_the_next_call(run):
    first = _apply(run, amendment=_adds(SHOP), readings=[_reads(SHOP, "Shop")])

    assert _ran(first) == WHOLE and first.exit_code == EXIT_OK
    assert "stop_unresolved" in [issue.code for issue in first.issues]

    second = _apply(run, settled=[{"field": "mandatory_stops", "line": SHOP, "position": 40.5}])

    assert _ran(second) == ["settle-stop", "propose-stages", "select-variant"]
    assert "stop_unresolved" not in [issue.code for issue in second.issues]


def test_another_night_stops_for_the_choice_with_every_variant_shown(run):
    result = _apply(
        run,
        amendment={
            "request": {"locked_decisions": [OTHER_NIGHT]},
            "quotes": {"locked_decisions": {OTHER_NIGHT: ["rather km 80"]}},
            "released": [{"line": NIGHT, "words": "rather km 80"}],
        },
        readings=[_pin(OTHER_NIGHT, 80)],
        rank_days=[1],
    )

    assert _ran(result) == WHOLE[:3], result.to_dict()
    assert (result.data["stopped"]["at"], result.data["stopped"]["code"]) == (
        "select-variant",
        "days_moved",
    )
    assert result.data["to_send"] == ["selection", "rank_days"]
    assert result.exit_code == EXIT_OK

    rest = _apply(run, selection={"variant_id": "2d", "reason": "Their night."}, rank_days=[1])
    assert _ran(rest) == ["select-variant", "rank-candidates"]
    assert rest.data["selection"]["repeated"] is False


def test_a_day_over_a_hard_limit_keeps_the_request_and_stops_at_the_choice(run):
    result = _apply(
        run,
        amendment={
            "request": {"limits": {"max_distance_km": 50.0}},
            "stated": {"limits.max_distance_km": "50 at most"},
        },
    )

    assert _ran(result) == WHOLE[:3]
    assert result.data["stopped"]["code"] == "breaks_hard_limits"
    # The proposal's own error: something was written, so the data is there.
    assert result.exit_code == EXIT_CHECKS_FAILED
    assert result.data["request"]["version"] == 2


def test_with_no_night_pinned_the_call_stops_after_the_proposal(capsys, tmp_path, single_day_gpx):
    run = started_run(capsys, tmp_path, single_day_gpx, pinned=False)

    result = _apply(run, amendment=_adds(CASTLE), readings=[_reads(CASTLE, "Castle")])

    assert _ran(result) == WHOLE[:3]
    assert result.data["stopped"]["code"] == "no_choice" and result.exit_code == EXIT_OK


def test_a_planned_stops_other_minutes_are_the_riders_before_a_choice(run):
    """D-89: asked before a selection, so the call does not repeat one over it."""
    selected = run.latest_document("selection")["derived_from"][0]
    variant = run.read_json(selected)["variants"][0]
    days = json.loads(json.dumps(variant["days"]))
    stop = next(s for s in days[0]["stops"] if s.get("candidate_id"))
    stop["minutes"] += 15
    request = run.read_json(run.latest_document("request-record")["path"])["request"]
    plan = {"title": "Test", "request": request, "days": days, "sources": [], "assumptions": ["x"]}
    run.write_revision("plan", plan, directory="plans")

    result = _apply(run, amendment={"request": {"notes": "slowly"}, "stated": {"notes": "slowly"}})

    assert _ran(result) == WHOLE[:3], result.to_dict()
    assert result.data["stopped"]["code"] == "stop_minutes_to_ask"
    assert "Museum" in result.data["stopped"]["because"]


def test_an_empty_draft_goes_on_from_a_new_pass_and_does_nothing_twice(run):
    _discovered(run)

    assert _ran(_apply(run)) == WHOLE[1:]

    held = _paths(run)
    again = _apply(run)
    assert _ran(again) == [] and _paths(run) == held and again.exit_code == EXIT_OK


# --- a refused draft writes nothing ------------------------------------------

AFTER = {"day_part": "after_ride"}


@pytest.mark.parametrize(
    ("draft", "code"),
    [
        ({"readings": [_reads("Musuem, 20 min", "Museum")]}, "stop_line_not_in_request"),
        ({"amendment": _adds(CASTLE)}, "mandatory_stop_unread"),
        (
            {"amendment": _adds(CASTLE), "readings": [_reads(CASTLE, "Castle", **AFTER)]},
            "off_ride_stop_without_day",
        ),
        (
            {"amendment": _adds(CASTLE), "readings": [_reads(CASTLE, "Castle", day=9, **AFTER)]},
            "off_ride_stop_past_last_day",
        ),
        (
            {
                "amendment": {
                    "request": {"preferences": {"declined_places": ["node/2"]}},
                    "stated": {"preferences.declined_places": "not that museum"},
                }
            },
            "stop_line_names_declined_place",
        ),
        (
            {
                "amendment": _adds(CASTLE),
                "readings": [_reads(CASTLE, "Castle")],
                "settled": [{"field": "mandatory_stops", "line": CASTLE, "place": "node/999"}],
            },
            "stop_place_not_in_pass",
        ),
        (
            {"settled": [{"field": "mandatory_stops", "line": CASTLE, "position": 3}]},
            "stop_candidate_not_found",
        ),
        ({"amendment": {"request": {"days": 3}}}, "amend_change_unaccounted"),
        (
            {
                "amendment": {
                    "request": {"track": "example/single-day.gpx"},
                    "stated": {"track": "the other file"},
                }
            },
            "change_of_track",
        ),
    ],
)
def test_a_refused_draft_leaves_the_run_as_it_was(run, draft, code):
    held = _paths(run)

    result = _apply(run, **draft)

    assert code in [issue.code for issue in result.issues], result.to_dict()
    assert result.status == "error" and result.data is None and result.steps is None
    assert "nothing was written" in result.message
    assert _paths(run) == held


def test_a_settled_place_held_under_two_categories_is_taken_once_the_draft_names_one(run):
    """A recorded run: the refusal named an option of another command, and a draft has none."""
    passed = run.path / run.latest_document("places")["path"]
    document = json.loads(passed.read_text(encoding="utf-8"))
    (museum,) = [p for p in document["places"] if p["osm_id"] == 2]
    document["places"].append({**museum, "category": "overnight"})
    passed.write_text(json.dumps(document), encoding="utf-8")
    line = {"field": "mandatory_stops", "line": MUSEUM, "place": "node/2"}
    held = _paths(run)

    refused = _apply(run, settled=[line])

    (issue,) = refused.issues
    assert issue.code == "settle_place_ambiguous" and "`category` beside `place`" in issue.message
    assert _paths(run) == held

    taken = _apply(run, settled=[{**line, "category": "overnight"}])

    assert "settle-stop" in _ran(taken), taken.to_dict()
    (stop,) = [
        c
        for c in run.read_json(run.latest_document("stop-candidates")["path"])["candidates"]
        if c["reading"]["line"] == MUSEUM
    ]
    assert stop["decided"] and stop["outcome"]["category"] == "overnight"


# --- the draft's parts over what the run holds --------------------------------


def _amended_apart(run: Run) -> None:
    amended = {"request": {"notes": "slowly"}, "stated": {"notes": "slowly"}}
    assert save_request(run, amended, draft="a.json", amend=True).exit_code == EXIT_OK


def _resolved_apart(run: Run) -> None:
    _amended_apart(run)
    assert resolve_readings(run, StopReadings(), draft="r.json").exit_code == EXIT_OK


def _proposed_apart(run: Run) -> None:
    _resolved_apart(run)
    assert propose_stages(run).exit_code == EXIT_OK


STATES = {
    "current": lambda run: None,
    "request newer": _amended_apart,
    "pass newer": _discovered,
    "stops newer": _resolved_apart,
    "proposal newer": _proposed_apart,
}


@pytest.mark.parametrize("state", STATES)
def test_no_draft_ends_on_a_document_behind_what_it_reads(run, tmp_path, state):
    """Every subset of the parts, from every state an earlier call can leave (testing § 4)."""
    STATES[state](run)
    taken = 0
    for size in range(len(PARTS) + 1):
        for parts in combinations(PARTS, size):
            copy = tmp_path / "copy" / run.path.name
            shutil.rmtree(copy, ignore_errors=True)
            shutil.copytree(run.path, copy)
            result = _apply(open_run(copy), **{part: PARTS[part] for part in parts})
            if ("amendment" in parts) != ("readings" in parts):
                # A line unread, or a reading of no line: refused, by the test above.
                assert result.data is None, parts
                continue
            taken += 1
            assert result.data["stopped"] is None, (parts, result.message)
            after = open_run(copy)
            newest = {
                kind: after.latest_document(kind)
                for kind in ("request-record", "places", "stop-candidates", "stages", "selection")
            }
            for kind, source in (
                ("stop-candidates", "request-record"),
                ("stop-candidates", "places"),
                ("stages", "request-record"),
                ("stages", "stop-candidates"),
                ("selection", "stages"),
            ):
                assert newest[source]["path"] in newest[kind]["derived_from"], (parts, kind)
            if "rank_days" in parts:
                ranked = after.latest_document(RANKING, "day-1")
                assert newest["selection"]["path"] in ranked["derived_from"], parts
    assert taken == 16
