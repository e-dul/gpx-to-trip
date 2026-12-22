"""Tests for resolve-stops, save-stop-candidates and settle-stop (§3.1, D-55)."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    _found,
    _issue,
    _issue_codes,
    _new_run,
    _run,
    _searched_run,
    _write,
)

from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK


def _save_request(capsys, tmp_path, run: str, mandatory: list[str], name: str = "record") -> str:
    request = {
        "title": "Bardo to Swidnica",
        "track": "example/single-day.gpx",
        "default_start_time": "08:00",
        "mandatory_stops": mandatory,
    }
    stated = {"default_start_time": "eight in the morning"}
    quotes = {"mandatory_stops": {line: [f"I want to see {line}"] for line in mandatory}}
    path = _write(
        tmp_path / f"{name}.json",
        {
            "request": request,
            "stated": stated,
            "quotes": quotes if mandatory else {},
            "source": "conversation with the rider",
        },
    )
    code, envelope = _run(capsys, "save-request", path, "--run", run)
    assert code == EXIT_OK, envelope
    return envelope["data"]["path"]


def _readings(tmp_path, readings: list[dict], name: str = "readings") -> str:
    """A draft naming each line by its id, written from readings that quote it, for legibility."""
    drafts = [
        {"candidate_id": candidate_id(r.pop("field"), r.pop("line")), **r} if "line" in r else r
        for r in (dict(r) for r in readings)
    ]
    return _write(tmp_path / f"{name}.json", {"readings": drafts})


def _grodno_run(capsys, tmp_path, single_day_gpx) -> str:
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [
            _found("Zamek Grodno", 38.0, category="attraction", osm_id=1),
            _found("Biedronka", 64.2, category="supplies", osm_id=2),
            _found("Biedronka", 64.6, category="supplies", osm_id=3),
        ],
        {"attraction": 500.0, "supplies": 300.0},
    )
    _save_request(capsys, tmp_path, run, ["Zamek Grodno", "Biedronka"])
    return run


def _resolve(capsys, tmp_path, run: str, *extra: str) -> tuple[int, dict]:
    readings = _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Zamek Grodno",
                "name": "Zamek Grodno",
                "kind": "attraction",
            },
            {
                "field": "mandatory_stops",
                "line": "Biedronka",
                "name": "Biedronka",
                "kind": "resupply",
            },
        ],
    )
    return _run(capsys, "resolve-stops", readings, "--run", run, *extra)


def _edited_draft(tmp_path, resolved: dict, osm_id: int) -> tuple[str, str]:
    """The written v1, edited the way the agent does: one outcome replaced."""
    document = json.loads(Path(resolved["data"]["path"]).read_text(encoding="utf-8"))
    unresolved = next(
        c for c in document["candidates"] if c["outcome"]["resolution"] == "unresolved"
    )
    unresolved["outcome"] = {
        "resolution": "place",
        "osm_type": "node",
        "osm_id": osm_id,
        "category": "supplies",
        "at_km": 0.0,
        "offset_m": 0.0,
    }
    return _write(tmp_path / "draft.json", document), unresolved["candidate_id"]


def _sourced_readings(tmp_path, source_ids: list[str]) -> str:
    return _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Zamek Grodno",
                "name": "Zamek Grodno",
                "kind": "attraction",
                "minutes": 45,
                "minutes_source_ids": source_ids,
            },
            {
                "field": "mandatory_stops",
                "line": "Biedronka",
                "name": "Biedronka",
                "kind": "resupply",
            },
        ],
    )


def test_resolve_stops_refuses_a_run_with_no_pass_or_no_request(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    readings = _readings(tmp_path, [])

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"request_missing"}

    _save_request(capsys, tmp_path, run, [])
    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"places_unreadable"}


def test_resolve_stops_with_no_stop_lines_records_an_empty_answer(capsys, tmp_path, single_day_gpx):
    run = _searched_run(capsys, tmp_path, single_day_gpx, [], {"food": 100.0})
    _save_request(capsys, tmp_path, run, [])

    code, envelope = _run(capsys, "resolve-stops", _readings(tmp_path, []), "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == []
    assert Path(envelope["data"]["path"]).is_file()


def test_resolve_stops_refuses_an_id_the_request_does_not_hold_and_writes_nothing(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    # The id of a line as it was before an edit: "Grodno castle" is now "Zamek Grodno".
    readings = _readings(
        tmp_path,
        [
            {"field": "mandatory_stops", "line": "Grodno castle", "kind": "attraction"},
            {"field": "mandatory_stops", "line": "Biedronka", "kind": "resupply"},
        ],
    )

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)

    # Refused by a check, as save-request refuses a record: nothing is written.
    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"stop_line_not_in_request"}
    issue = _issue(envelope, "stop_line_not_in_request")
    assert issue["detail"]["candidate_ids"] == [candidate_id("mandatory_stops", "Grodno castle")]
    assert candidate_id("mandatory_stops", "Zamek Grodno") in issue["message"]
    assert open_run(run).latest_document("stop-candidates") is None


def test_resolve_stops_drops_a_reading_of_a_line_gone_and_carries_an_unchanged_one(
    capsys, tmp_path, single_day_gpx
):
    """D-96 for the readings draft: the file kept whole across a correction is saved."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _resolve(capsys, tmp_path, run)
    _save_request(capsys, tmp_path, run, ["Zamek Grodno", "Biedronka, 10 min"], name="v2")
    # The file as the planner kept it: Grodno's reading, the old Biedronka line's, and
    # the edited line read anew.
    readings = _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Biedronka",
                "name": "Biedronka",
                "kind": "resupply",
            },
            {
                "field": "mandatory_stops",
                "line": "Biedronka, 10 min",
                "name": "Biedronka",
                "kind": "resupply",
                "minutes": 10,
            },
        ],
        name="kept",
    )
    before = Path(readings).read_text(encoding="utf-8")

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)

    assert code == EXIT_OK, envelope
    assert Path(readings).read_text(encoding="utf-8") == before
    issues = {i["code"]: i for i in envelope["issues"]}
    assert issues["stop_reading_line_gone"]["severity"] == "info"
    assert issues["stop_reading_line_gone"]["detail"]["candidate_ids"] == [
        candidate_id("mandatory_stops", "Biedronka")
    ]
    assert issues["stop_reading_carried"]["detail"]["candidate_ids"] == [
        candidate_id("mandatory_stops", "Zamek Grodno")
    ]
    written = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert [c["reading"]["line"] for c in written["candidates"]] == [
        "Zamek Grodno",
        "Biedronka, 10 min",
    ]


def test_resolve_stops_still_refuses_an_edited_line_left_unread(capsys, tmp_path, single_day_gpx):
    """The run cannot read an edited line: its old reading is dropped, not carried onto it."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _resolve(capsys, tmp_path, run)
    _save_request(capsys, tmp_path, run, ["Zamek Grodno", "Biedronka, 10 min"], name="v2")

    code, envelope = _resolve(capsys, tmp_path, run)

    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"mandatory_stop_unread", "stop_reading_line_gone"}
    issue = _issue(envelope, "mandatory_stop_unread")
    assert issue["detail"]["candidate_id"] == candidate_id("mandatory_stops", "Biedronka, 10 min")


def test_resolve_stops_names_each_place_by_its_ref_in_the_response_only(
    capsys, tmp_path, single_day_gpx
):
    """A place is named one way in every response; the stored candidates keep their fields."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)

    code, envelope = _run(
        capsys,
        "resolve-stops",
        _readings(
            tmp_path,
            [
                {
                    "field": "mandatory_stops",
                    "line": "Zamek Grodno",
                    "name": "Zamek Grodno",
                    "kind": "attraction",
                },
                {
                    "field": "mandatory_stops",
                    "line": "Biedronka",
                    "name": "Biedronka",
                    "kind": "resupply",
                },
            ],
        ),
        "--run",
        run,
        "--field",
        "candidates.*.outcome.ref",
        "--field",
        "candidates.*.outcome.considered.*.ref",
    )

    assert code == EXIT_OK, envelope
    rows = envelope["data"]["candidates"]
    assert rows[0]["outcome.ref"] == "node/1"
    # Two Biedronkas: unresolved, each option named by its ref.
    assert [o["ref"] for o in rows[1]["outcome.considered"]] == ["node/2", "node/3"]
    stored = json.loads(
        (Path(run) / open_run(run).latest_document("stop-candidates")["path"]).read_text(
            encoding="utf-8"
        )
    )
    assert "ref" not in stored["candidates"][0]["outcome"]


def test_save_stop_candidates_records_the_choice_against_what_v1_read(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, chosen_id = _edited_draft(tmp_path, resolved, 3)

    code, envelope = _run(capsys, "save-stop-candidates", draft, "--run", run)

    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    data = envelope["data"]
    assert data["counts"] == {"place": 2, "position": 0, "unresolved": 0}
    assert data["revised"] == [chosen_id]
    chosen = next(c for c in data["candidates"] if c["candidate_id"] == chosen_id)
    # Refilled from the pass, not the draft's zeros.
    assert (chosen["outcome"]["at_km"], chosen["outcome"]["category"]) == (64.6, "supplies")
    assert Path(data["path"]).name == "stop-candidates-v2.json"
    row = open_run(run).latest_document("stop-candidates")
    assert row["derived_from"][-1] == "stops/stop-candidates-v1.json"
    assert data["supersedes"] == "stops/stop-candidates-v1.json"


def test_resolve_stops_keeps_what_save_stop_candidates_decided(capsys, tmp_path, single_day_gpx):
    """Route 2: every resolve-stops call dropped the decided outcomes."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, chosen_id = _edited_draft(tmp_path, resolved, 3)
    _run(capsys, "save-stop-candidates", draft, "--run", run)

    code, envelope = _resolve(capsys, tmp_path, run)

    assert code == EXIT_OK
    # Kept, the decision leaves the candidates as v2 holds them, so v2 stays
    # current and no version is written (D-44).
    assert _issue_codes(envelope) == {"revision_unchanged"}
    data = envelope["data"]
    assert data["carried"] == [chosen_id]
    chosen = next(c for c in data["candidates"] if c["candidate_id"] == chosen_id)
    assert chosen["outcome"]["osm_id"] == 3
    assert Path(data["path"]).name == "stop-candidates-v2.json"
    assert open_run(run).latest_document("stop-candidates")["path"] == (
        "stops/stop-candidates-v2.json"
    )


def test_a_decision_follows_its_line_through_two_edits(capsys, tmp_path, single_day_gpx):
    """D-55: each request version's replaces names the edit, and resolve-stops follows both."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, chosen_id = _edited_draft(tmp_path, resolved, 3)
    _run(capsys, "save-stop-candidates", draft, "--run", run)
    line = "Biedronka"
    for index, edit in enumerate(("Biedronka, 10 min", "Biedronka, 15 min")):
        amendment = {
            "request": {"mandatory_stops": ["Zamek Grodno", edit]},
            "quotes": {"mandatory_stops": {edit: [f"make it {edit[-6:]}"]}},
            "replaces": [{"field": "mandatory_stops", "line": edit, "replaces": line}],
        }
        path = _write(tmp_path / f"amend-{index}.json", amendment)
        code, saved = _run(capsys, "save-request", path, "--amend", "--run", run)
        assert code == EXIT_OK, saved
        assert saved["data"]["replaces"] == amendment["replaces"]
        assert saved["data"]["quoted_items"] == {"mandatory_stops": 2}
        line = edit
    readings = _readings(
        tmp_path,
        [
            {
                "field": "mandatory_stops",
                "line": "Zamek Grodno",
                "name": "Zamek Grodno",
                "kind": "attraction",
            },
            {"field": "mandatory_stops", "line": line, "name": "Biedronka", "kind": "resupply"},
        ],
    )

    code, envelope = _run(capsys, "resolve-stops", readings, "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    edited = next(c for c in data["candidates"] if c["reading"]["line"] == line)
    assert data["carried"] == [edited["candidate_id"]] != [chosen_id]
    assert edited["outcome"]["osm_id"] == 3
    assert _issue_codes(envelope) == {"stop_decision_carried_across_edit"}


def test_save_stop_candidates_refuses_a_place_the_pass_does_not_hold(
    capsys, tmp_path, single_day_gpx
):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    draft, _ = _edited_draft(tmp_path, resolved, 999)

    _, envelope = _run(capsys, "save-stop-candidates", draft, "--run", run)

    assert _issue_codes(envelope) == {"stop_place_not_in_pass"}
    assert open_run(run).latest_document("stop-candidates")["number"] == 1


def test_settle_stop_revises_one_line_without_the_whole_document(capsys, tmp_path, single_day_gpx):
    """D-55: the same revision as an edited draft, one line named."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)
    _, resolved = _resolve(capsys, tmp_path, run)
    chosen_id = next(
        c["candidate_id"]
        for c in resolved["data"]["candidates"]
        if c["outcome"]["resolution"] == "unresolved"
    )

    code, envelope = _run(capsys, "settle-stop", chosen_id, "--place", "node/3", "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert data["revised"] == [chosen_id]
    chosen = next(c for c in data["candidates"] if c["candidate_id"] == chosen_id)
    assert (chosen["outcome"]["at_km"], chosen["outcome"]["category"]) == (64.6, "supplies")
    assert chosen["decided"] is True
    assert Path(data["path"]).name == "stop-candidates-v2.json"

    code, moved = _run(capsys, "settle-stop", chosen_id, "--position", "30.5", "--run", run)
    assert code == EXIT_OK, moved
    again = next(c for c in moved["data"]["candidates"] if c["candidate_id"] == chosen_id)
    assert again["outcome"] == {**again["outcome"], "resolution": "position", "at_km": 30.5}

    _, missing = _run(capsys, "settle-stop", chosen_id, "--place", "node/999", "--run", run)
    assert _issue_codes(missing) == {"stop_place_not_in_pass"}
    _, unknown = _run(capsys, "settle-stop", "no-such-line", "--position", "1", "--run", run)
    assert _issue_codes(unknown) == {"stop_candidate_not_found"}
    assert open_run(run).latest_document("stop-candidates")["number"] == 3


def test_sourced_minutes_citing_an_id_the_run_does_not_hold_are_refused(
    capsys, tmp_path, single_day_gpx
):
    """minutes_origin: source rests on a record the run holds (D-68, D-90)."""
    run = _grodno_run(capsys, tmp_path, single_day_gpx)

    code, envelope = _run(
        capsys, "resolve-stops", _sourced_readings(tmp_path, ["web-zamek-1"]), "--run", run
    )

    assert code != EXIT_OK
    issue = _issue(envelope, "minutes_source_not_recorded")
    assert issue["detail"]["readings"] == [{"line": "Zamek Grodno", "source_ids": ["web-zamek-1"]}]
    assert open_run(run).latest_document("stop-candidates") is None


def test_sourced_minutes_citing_a_recorded_id_are_resolved(capsys, tmp_path, single_day_gpx):
    run = _grodno_run(capsys, tmp_path, single_day_gpx)

    code, envelope = _run(
        capsys, "resolve-stops", _sourced_readings(tmp_path, ["osm-attraction-1"]), "--run", run
    )

    assert code == EXIT_OK, envelope
    assert "minutes_source_not_recorded" not in _issue_codes(envelope)
