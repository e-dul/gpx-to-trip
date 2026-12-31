"""``apply-change`` at the command line: its event, its short view, its refusal of a shape (D-122)."""

from __future__ import annotations

import json

import pytest
from helpers.change_helpers import (
    CASTLE,
    MUSEUM,
    NIGHT,
    PARTS,
    _adds,
    _pin,
    _reads,
    chosen_run,
    saved_run,
    started_run,
)
from helpers.cli_helpers import _issue_codes, _run

from gpx_to_trip.cli import main
from gpx_to_trip.constants.runs import REQUIRED_FOR_COMPLETE
from gpx_to_trip.runs import Run, missing_required_commands, performed
from gpx_to_trip.types.result import EXIT_OK


@pytest.fixture
def run(capsys, tmp_path, single_day_gpx) -> Run:
    return chosen_run(capsys, tmp_path, single_day_gpx)


def test_a_run_whose_steps_ran_inside_the_call_closes_complete(capsys, tmp_path, single_day_gpx):
    run = started_run(capsys, tmp_path, single_day_gpx)
    draft = tmp_path / "change.json"
    draft.write_text(
        json.dumps(
            {
                "amendment": PARTS["amendment"],
                "readings": PARTS["readings"],
                "selection": PARTS["selection"],
            }
        )
    )
    code, _ = _run(capsys, "apply-change", str(draft), "--run", str(run.path))
    assert code == EXIT_OK
    inside = {"resolve-stops", "propose-stages", "select-variant"}
    assert not inside & set(missing_required_commands(run))
    for command in set(REQUIRED_FOR_COMPLETE) - inside:
        run.append_event("tool_call", command=command, status="ok", exit_code=0)

    code, closed = _run(capsys, "close-run", "--run", str(run.path), "--status", "complete")

    assert code == EXIT_OK, closed


def test_an_event_lists_its_steps_and_a_refused_call_is_itself(capsys, run, tmp_path):
    draft = tmp_path / "change.json"
    for parts in ({"rank_days": [1]}, {"rank_days": [9]}, {"amendment": _adds(CASTLE)}):
        draft.write_text(json.dumps(parts))
        _run(capsys, "apply-change", str(draft), "--run", str(run.path))

    calls = [e for e in run.events() if e.get("command") == "apply-change"]
    ranked, stopped, refused = calls

    assert [step["command"] for step in ranked["steps"]] == ["rank-candidates"]
    assert set(ranked["steps"][0]) == {
        "command", "status", "exit_code", "duration_ms", "issue_codes",
    }  # fmt: skip
    assert stopped["steps"][0]["status"] == "error" and "change_stopped" in stopped["issue_codes"]
    assert "steps" not in refused
    assert [(c["command"], c.get("within")) for c in performed(calls)] == [
        ("rank-candidates", "apply-change"),
        ("rank-candidates", "apply-change"),
        ("apply-change", None),
    ]


def test_the_short_view_holds_the_changed_lines_the_chosen_variant_and_its_days_issues(
    capsys, run, tmp_path
):
    draft = tmp_path / "change.json"
    draft.write_text(json.dumps({k: PARTS[k] for k in ("amendment", "readings", "rank_days")}))
    main(["apply-change", str(draft), "--run", str(run.path)])
    data = json.loads(capsys.readouterr().out)["data"]

    assert [c["reading"]["line"] for c in data["stops"]["candidates"]] == [CASTLE]
    (variant,) = data["proposal"]["variants"]
    assert variant["variant_id"] == "2d" and all("issues" in day for day in variant["days"])
    assert "outline" not in data["proposal"] and data["proposal"]["reach"]["days_reached"] == [1]
    assert "Castle" in data["selection"]["day_view"]
    # The buffer the first proposal states, and what the ranking left and cut.
    assert data["proposal"]["pacing"] == {"buffer_h": 0.75, "sources": {"buffer_h": "default"}}
    topic = data["ranking"]["days"][0]["topics"][0]
    assert topic["counts"]["ranked"] and "cut" in topic
    places = topic["places"]
    assert places and set(places[0]) == {"rank", "ref", "name", "at_km", "trigger", "alternative"}
    # What was left out, once per key of a part.
    assert "stops.candidates" in data["omitted"] and "proposal.variants" in data["omitted"]
    assert all(path.count(".") == 1 for path in data["omitted"])
    assert len(data["omitted"]) == len(set(data["omitted"]))


def test_a_run_opens_through_the_call_the_choice_the_planners(capsys, tmp_path, single_day_gpx):
    run = saved_run(capsys, tmp_path, single_day_gpx)
    draft = tmp_path / "change.json"
    readings = [_reads(MUSEUM, "Museum", minutes=20), _pin(NIGHT, 60)]
    choice = {**PARTS["selection"], "alternatives": {"2d-area-based": "None."}}
    responses = []
    for parts in ({"readings": readings}, {"selection": choice, "rank_days": [1, 2]}):
        draft.write_text(json.dumps(parts))
        main(["apply-change", str(draft), "--run", str(run.path)])
        responses.append(json.loads(capsys.readouterr().out))

    stopped, chosen = responses
    assert "change_stopped" in _issue_codes(stopped)
    assert stopped["data"]["proposal"]["variants"] and not stopped["data"].get("selection")
    assert stopped["data"]["proposal"]["pacing"]["buffer_h"] == 0.75
    assert [day["day"] for day in chosen["data"]["ranking"]["days"]] == [1, 2]


def test_a_misshapen_draft_is_refused(capsys, run, tmp_path):
    draft = tmp_path / "change.json"
    draft.write_text(json.dumps({"settled": [{"field": "mandatory_stops", "line": MUSEUM}]}))
    code, envelope = _run(capsys, "apply-change", str(draft), "--run", str(run.path))
    assert code != EXIT_OK and _issue_codes(envelope) == {"change_invalid"}
