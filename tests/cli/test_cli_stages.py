"""Tests for propose-stages (D-57, increment 3)."""

from __future__ import annotations

import json
from datetime import time
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _bins,
    _found,
    _issue,
    _issue_codes,
    _new_run,
    _run,
    _searched_run,
    _staged_run,
)

from gpx_to_trip.cli import main
from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H
from gpx_to_trip.constants.research import MERGED_CANDIDATES, RESEARCH_PLAN, WORKER_RESULT
from gpx_to_trip.models.request import DayTerms, TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import WorkerResult
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.stages import StageProposal
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    StopCandidate,
    StopCandidates,
    StopReading,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK


def test_an_unpinned_split_is_an_outline_for_the_rider_to_pin(capsys, tmp_path, single_day_gpx):
    """D-103, D-104: over more than one day no split is assessed in full until pinned."""
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 120, {59: 3}, limits={"max_distance_km": 80.0}
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert data["variants"] == []
    assert "split_to_pin" in [i["code"] for i in envelope["issues"]]
    # One day rides 120 km against the 80 km limit: ruled out, with the figure.
    (ruled_out,) = data["counts_ruled_out"]
    assert (ruled_out["day_count"], ruled_out["limit_name"]) == (1, "max_distance_km")
    assert (ruled_out["limit"], ruled_out["actual"]) == (80.0, pytest.approx(120.0))
    # The split to pin, its one night with no other area either side.
    two = data["outline"][0]
    assert (two["day_count"], [d["to_km"] for d in two["days"]]) == (2, [60.0, 120.0])
    assert two["night_sources"] == ["starting"]
    (night,) = two["nights"]
    assert (night["before"], night["after"]) == (None, None)
    assert list(data["outline_areas"]) == [night["area_id"]]


def test_a_split_the_rider_names_is_weighed_and_one_it_cannot_be_says_why(
    capsys, tmp_path, single_day_gpx
):
    """D-104: the rider's split weighed beside the outline, never pinned for them."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 120, {39: 3, 79: 3})
    splits = tmp_path / "splits.json"
    splits.write_text(
        json.dumps(
            {
                "splits": [
                    {"day_count": 2, "nights": [{"night": 1, "area_id": "area-km79"}]},
                    {"day_count": 2, "nights": [{"night": 1, "area_id": "area-km5"}]},
                ]
            }
        ),
        "utf-8",
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run, "--splits", str(splits))

    assert code == EXIT_OK
    data = envelope["data"]
    (asked,) = data["asked_splits"]
    assert asked["night_sources"] == ["asked"]
    assert [d["to_km"] for d in asked["days"]] == [80.0, 120.0]
    issue = _issue(envelope, "asked_split_not_weighed")
    assert issue["detail"] == {"split": 2, "day_count": 2}
    proposal = StageProposal.model_validate_json(Path(data["path"]).read_text("utf-8"))
    assert [line.nights for line in proposal.asked_splits] == [["area-km79"]]
    row = open_run(run).latest_document("stages")
    assert "splits" in row["parameters"]


def test_propose_stages_writes_the_first_version_and_names_what_it_read(
    capsys, tmp_path, single_day_gpx
):
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        limits={"max_distance_km": 80.0},
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert Path(data["path"]).relative_to(run).as_posix() == "stages/stages-v1.json"
    # A night pinned after day 1 leaves one day no count to rule out.
    assert data["counts_ruled_out"] == []
    assert data["day_counts"][0] == 2
    # The rider's pin holds the night: the outline shows no other area for it.
    (two,) = data["outline"]
    assert (two["night_sources"], two["nights"]) == (["pinned"], [])
    summary = data["variants"][0]
    assert summary["boundaries_km"] == [60.0] and summary["meets_hard_limits"] is True
    # Only hotels were found, so no break has a better kilometre to report (D-65).
    assert summary["readings"] == []
    assert data["pacing"]["speed"]["model"] == "stated-average-speed"

    proposal = StageProposal.model_validate_json(Path(data["path"]).read_text("utf-8"))
    assert proposal.view and proposal.areas[0].candidates == 3
    # Every day's breaks are placed (D-58): nothing but hotels was found, so
    # each stays a position with its search, and one variant is area-based.
    assert sum(v.area_based for v in proposal.variants) == 1
    assert sum(s["area_based"] for s in data["variants"]) == 1
    day = proposal.variants[0].days[0]
    assert day.stops and all(stop.search is not None for stop in day.stops)
    assert day.schedule["placement"]["targets"]["meal"] == ["food", "supplies"]
    row = open_run(run).latest_document("stages")
    assert row["derived_from"] == [
        "input/request-record-v1.json",
        "places/places-001.json",
        "places/route-bins-001.json",
        "stops/stop-candidates-v1.json",
    ]
    # Proposed again over the same inputs: the run already holds it (D-44).
    _, again = _run(capsys, "propose-stages", "--run", run)
    assert Path(again["data"]["path"]).name == "stages-v1.json"
    assert "revision_unchanged" in _issue_codes(again)
    assert (
        "Unchanged: stages/stages-v1.json is current, so nothing was written." in (again["message"])
    )


def test_the_stage_responses_say_each_days_room_before_its_deadline(
    capsys, tmp_path, single_day_gpx
):
    """D-68: a day well inside its limit is put to the rider, not left unsaid."""
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        40,
        limits={"max_day_duration_h": 8.0},
    )

    _, proposed = _run(capsys, "propose-stages", "--run", run)

    (entry,) = proposed["data"]["variants"][0]["spare_time"]
    # 40 km at 20 km/h is two hours of riding against an eight-hour day.
    assert entry["day"] == 1
    assert entry["outcome"] == "ask"
    assert entry["room_minutes"] > entry["buffer_minutes"]
    assert entry["deadline"] == "17:00"

    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(json.dumps({"adjustments": []}))
    _, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)
    assert adjusted["data"]["spare_time"] == [entry], adjusted


def test_no_variant_meeting_the_hard_limits_exits_3_with_every_variant(
    capsys, tmp_path, single_day_gpx
):
    """The near miss: 82 km against 80, one day. Evidence, not a refusal."""
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 82, days=1, limits={"max_distance_km": 80.0}
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "no_variant_meets_hard_limits" in _issue_codes(envelope)
    assert envelope["data"]["variants"][0]["meets_hard_limits"] is False
    assert Path(envelope["data"]["path"]).is_file()
    closest = _issue(envelope, "no_variant_meets_hard_limits")["detail"]["closest"]
    assert (closest["limit_name"], closest["actual"]) == ("max_distance_km", 82.0)


def test_propose_stages_needs_a_request_and_a_route_table(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "propose-stages", "--run", run)
    assert (code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {"request_missing"})

    open_run(run).write_revision(
        "request-record",
        RequestRecord(
            request=TripRequest(title="T", track="t.gpx", default_start_time="09:00"),
            source="test",
        ).model_dump(mode="json"),
        directory="input",
    )
    code, envelope = _run(capsys, "propose-stages", "--run", run)
    assert (code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {"route_bins_missing"})


def test_the_pass_read_is_the_one_the_route_table_was_built_from(capsys, tmp_path, single_day_gpx):
    """A later pass of another category must not stand in for the table's own."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 100, {49: 2})
    open_run(run).write_document(
        "places",
        {"length_km": 100.0, "categories": {"water": {"radius_m": 400.0}}, "places": []},
        directory="places",
    )

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    assert envelope["data"]["places_read"]["number"] == 1
    proposal = json.loads(Path(envelope["data"]["path"]).read_text("utf-8"))
    assert any(row["overnight_offset_m"] == 150.0 for row in proposal["view"])


def test_missing_candidates_for_mandatory_stops_is_said(capsys, tmp_path, single_day_gpx):
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, mandatory_stops=["Zamek Grodno"])

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    assert "stop_candidates_missing" in _issue_codes(envelope)


# --- the selection and the plan built from it (D-59) ------------------


def _proposed(capsys, tmp_path, single_day_gpx, **request) -> tuple[str, dict]:
    run = _staged_run(capsys, tmp_path, single_day_gpx, 120, {59: 3}, pins={1: 60.0}, **request)
    _, envelope = _run(capsys, "propose-stages", "--run", run)
    return run, envelope["data"]


def _first_break(summary: dict) -> str:
    """The first rule-placed break of a variant summary's first day, as an agent reads it."""
    return next(row["break_id"] for row in summary["days"][0]["stops"] if row["break_id"])


def _select(capsys, tmp_path, run, variant_id, **extra) -> tuple[int, dict]:
    draft = tmp_path / "selection.json"
    draft.write_text(
        json.dumps({"variant_id": variant_id, "reason": "Closest to the preferred day.", **extra})
    )
    return _run(capsys, "select-variant", str(draft), "--run", run)


def test_a_correction_names_the_days_it_reached_and_those_it_kept(capsys, tmp_path, single_day_gpx):
    """D-103: day 2's start moved; the response names day 2 reached and changed, day 1 kept."""
    run, first = _proposed(capsys, tmp_path, single_day_gpx)
    assert first["reach"] is None
    _select(capsys, tmp_path, run, first["variants"][0]["variant_id"])
    opened = open_run(run)
    row = opened.latest_document("request-record")
    record = RequestRecord.model_validate_json((Path(run) / row["path"]).read_text("utf-8"))
    amended = record.request.model_copy(
        update={"day_terms": {2: DayTerms(start_time=time(10, 30))}}
    )
    opened.write_revision(
        "request-record",
        RequestRecord(request=amended, source="test").model_dump(mode="json"),
        directory="input",
    )

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    reach = envelope["data"]["reach"]
    assert reach["compared_with"] == "stages/stages-v1.json"
    assert reach["request"] == {
        "from": "input/request-record-v1.json",
        "to": "input/request-record-v2.json",
    }
    assert reach["changes"] == [{"field": "day_terms.2.start_time", "reach": "day", "days": [2]}]
    assert (reach["days_reached"], reach["days_differ"], reach["days_kept"]) == ([2], [2], [1])
    assert reach["other_inputs"] == []
    assert "day_changed_outside_reach" not in {i["code"] for i in envelope["issues"]}


def test_select_variant_records_the_choice_against_the_newest_proposal(
    capsys, tmp_path, single_day_gpx
):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    chosen = proposed["variants"][0]["variant_id"]

    code, envelope = _select(
        capsys, tmp_path, run, chosen, alternatives={"9d-nothing": "Not proposed."}
    )

    assert code == EXIT_OK
    assert Path(envelope["data"]["path"]).relative_to(run).as_posix() == (
        "stages/selection-v1.json"
    )
    assert "alternative_not_in_proposal" in _issue_codes(envelope)
    row = open_run(run).latest_document("selection")
    assert row["derived_from"] == ["stages/stages-v1.json"]


def test_select_variant_refuses_an_id_the_proposal_does_not_hold(capsys, tmp_path, single_day_gpx):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx)

    code, envelope = _select(capsys, tmp_path, run, "7d-preferred")

    assert code == EXIT_INPUT_ERROR
    detail = _issue(envelope, "variant_not_found")["detail"]
    assert detail["variant_ids"] == [v["variant_id"] for v in proposed["variants"]]
    assert open_run(run).latest_document("selection") is None


def test_select_variant_refuses_a_variant_breaking_a_hard_limit(capsys, tmp_path, single_day_gpx):
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 82, days=1, limits={"max_distance_km": 80.0}
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    breaking = proposed["data"]["variants"][0]["variant_id"]

    code, envelope = _select(capsys, tmp_path, run, breaking)

    assert code == EXIT_INPUT_ERROR
    (violation,) = _issue(envelope, "variant_breaks_hard_limits")["detail"]["violations"]
    assert violation["code"] == "max_distance_exceeded"


def test_a_split_over_a_hard_limit_kept_on_the_riders_words_is_a_partial_result(
    capsys, tmp_path, single_day_gpx
):
    """D-57: selected with the rider's words, the plan fails its hard limits, the report names it."""
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 82, days=1, limits={"max_distance_km": 80.0}
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    breaking = proposed["data"]["variants"][0]["variant_id"]
    words = "Keep the one day, I'll ride the extra two kilometres."

    code, selected = _select(capsys, tmp_path, run, breaking, over_limit_accepted=words)

    assert code == EXIT_OK
    issue = _issue(selected, "selection_over_hard_limit")
    assert issue["severity"] == "warning"
    assert issue["detail"]["words"] == words
    assert [v["code"] for v in issue["detail"]["violations"]] == ["max_distance_exceeded"]

    _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)
    code, validated = _run(capsys, "validate-plan", f"{run}/plans/plan-v1.json", "--run", run)
    assert code == EXIT_CHECKS_FAILED
    outcomes = {c["check"]: c["outcome"] for c in validated["data"]["checks"]}
    assert outcomes["hard_limits_respected"] == "fail"

    _, report = _run(capsys, "save-report", "--run", run)

    assert [(v["day"], v["code"]) for v in report["data"]["over_hard_limits"]] == [
        (1, "max_distance_exceeded")
    ]
    written = (Path(run) / "report-v1.md").read_text(encoding="utf-8")
    assert f"- A partial result: the plan breaks a hard limit, kept on your word: «{words}»." in (
        written
    )
    assert "  - Day 1: Distance 82.0 km exceeds the hard limit of 80.0 km." in written


def _plan_draft(run: str, tmp_path) -> str:
    record = json.loads((Path(run) / "input/request-record-v1.json").read_text())
    draft = tmp_path / "plan.json"
    draft.write_text(json.dumps({"title": "Test", "request": record["request"]}))
    return str(draft)


def test_save_plan_builds_from_the_selection_with_its_judgements(capsys, tmp_path, single_day_gpx):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    chosen = proposed["variants"][0]
    _select(capsys, tmp_path, run, chosen["variant_id"])
    plans = Path(run) / "plans"
    plans.mkdir(exist_ok=True)
    judgements = []
    for number in range(1, chosen["day_count"] + 1):
        path = plans / f"day-{number}-judgement.json"
        path.write_text(json.dumps({"boundary_reason": f"Day {number}'s own reason."}))
        judgements += ["--judgement", str(path)]

    code, envelope = _run(
        capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run, *judgements
    )

    assert code == EXIT_OK
    assert envelope["data"]["variant_id"] == chosen["variant_id"]
    plan = json.loads(Path(envelope["data"]["path"]).read_text())
    assert [d["end_km"] for d in plan["days"][:-1]] == chosen["boundaries_km"]
    assert plan["days"][0]["boundary_reason"] == "Day 1's own reason."
    assert plan["days"][0]["stops"]  # the variant's placed stops arrive with the day
    row = open_run(run).latest_document("plan")
    assert "stages/selection-v1.json" in row["derived_from"]
    assert "plans/day-1-judgement.json" in row["derived_from"]


def test_save_plan_refuses_judgements_that_do_not_match_the_days(capsys, tmp_path, single_day_gpx):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    judgement = tmp_path / "one.json"
    judgement.write_text("{}")

    code, envelope = _run(
        capsys,
        "save-plan",
        _plan_draft(run, tmp_path),
        "--run",
        run,
        "--judgement",
        str(judgement),
    )

    assert code == EXIT_INPUT_ERROR
    assert "judgement_count_mismatch" in _issue_codes(envelope)


# --- §6's adjustment (D-60) -------------------------------------------


def test_adjust_variant_writes_the_adjusted_variant_and_save_plan_builds_from_it(
    capsys, tmp_path, single_day_gpx
):
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    chosen = proposed["data"]["variants"][0]["variant_id"]
    _select(capsys, tmp_path, run, chosen)
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["data"]["variants"][0]),
                        "action": "decline",
                        "osm_type": "node",
                        "osm_id": 501,
                        "reason": "Closed for renovation, per the research.",
                    }
                ]
            }
        )
    )

    code, envelope = _run(capsys, "adjust-variant", str(draft), "--run", run)

    assert code == EXIT_OK, envelope
    assert Path(envelope["data"]["path"]).relative_to(run).as_posix() == (
        "stages/adjustment-v1.json"
    )
    row = open_run(run).latest_document("adjustment")
    assert row["derived_from"] == ["stages/selection-v1.json"]

    code, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)
    assert code == EXIT_OK, saved
    assert saved["data"]["adjustment"] == "stages/adjustment-v1.json"
    # A recorded run: the message named the selection and not the adjustment
    # the days came from, though the row was right.
    assert "stages/adjustment-v1.json adjusted it" in saved["message"]
    plan = json.loads(Path(saved["data"]["path"]).read_text())
    names = [stop["name"] for stop in plan["days"][0]["stops"]]
    assert "Bistro" in names and "Bar" not in names


def test_adjust_variant_applies_nothing_when_one_adjustment_is_wrong(
    capsys, tmp_path, single_day_gpx
):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["variants"][0]),
                        "action": "settle",
                        "osm_type": "node",
                        "osm_id": 999,
                        "reason": "A place nobody discovered.",
                    }
                ]
            }
        )
    )

    code, envelope = _run(capsys, "adjust-variant", str(draft), "--run", run)

    assert code == EXIT_INPUT_ERROR, envelope["issues"]
    assert "adjusted_place_not_discovered" in _issue_codes(envelope)
    assert open_run(run).latest_document("adjustment") is None


def _empty_draft(tmp_path) -> str:
    draft = tmp_path / "adjustment.json"
    draft.write_text(json.dumps({"adjustments": []}))
    return str(draft)


def _write_research(run: str, results: int, merged: int | None) -> None:
    """One day-1 research plan, ``results`` saved results answering it, and a merge of the
    first ``merged`` of them (none where None), as the run records them."""
    opened = open_run(run)
    plan = ResearchPlan(
        version=1,
        day=1,
        from_km=0.0,
        to_km=10.0,
        topics=[
            ResearchTopic(
                name="sights",
                worker="research-sights",
                depth="deep",
                claims=["identity"],
                candidates=[ResearchCandidate(osm_type="node", osm_id=1)],
            )
        ],
    )
    opened.write_document(RESEARCH_PLAN, plan.model_dump(mode="json"), directory="workers")
    paths = [
        str(
            opened.write_document(
                WORKER_RESULT,
                WorkerResult(
                    worker="research-sights", task="sights", research_plan_version=1
                ).model_dump(mode="json"),
                directory="workers",
                discriminator="research-sights",
            ).path
        )
        for _ in range(results)
    ]
    if merged is not None:
        opened.write_revision(
            MERGED_CANDIDATES, {"results": paths[:merged], "candidates": []}, directory="workers"
        )


def _declining_draft(tmp_path, proposed: dict) -> str:
    """A draft adjusting day 1's first break: refused before it is applied, or after."""
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["variants"][0]),
                        "action": "decline",
                        "osm_type": "node",
                        "osm_id": 999,
                        "reason": "Not wanted.",
                    }
                ]
            }
        )
    )
    return str(draft)


def test_adjust_variant_refuses_a_result_saved_since_the_newest_merge(
    capsys, tmp_path, single_day_gpx
):
    """A recorded run: a refused merge left the pass-1 list, and the adjustment read it (D-71)."""
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _write_research(run, results=2, merged=1)

    code, envelope = _run(capsys, "adjust-variant", _empty_draft(tmp_path), "--run", run)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_not_merged")
    assert issue["detail"]["results_not_merged"] == ["worker-result-research-sights-002.json"]
    assert issue["detail"]["merged_candidates"] == "merged-candidates-v1.json"
    assert open_run(run).latest_document("adjustment") is None


def test_adjust_variant_refuses_only_the_day_whose_research_is_open(
    capsys, tmp_path, single_day_gpx
):
    """D-109: a plan still being answered holds back its own day, never another's."""
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _write_research(run, results=0, merged=None)

    draft = _declining_draft(tmp_path, proposed)
    code, envelope = _run(capsys, "adjust-variant", draft, "--run", run)
    assert code == EXIT_CHECKS_FAILED
    assert _issue(envelope, "research_not_merged")["detail"]["open"] == [
        {"research_plan": 1, "day": 1, "topics": ["sights"]}
    ]

    # Adjusting no break of day 1 reads nothing day 1's research is still to give.
    code, envelope = _run(capsys, "adjust-variant", _empty_draft(tmp_path), "--run", run)
    assert code == EXIT_OK, envelope


def test_adjust_variant_reads_a_merge_of_every_saved_result(capsys, tmp_path, single_day_gpx):
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _write_research(run, results=1, merged=1)

    code, envelope = _run(capsys, "adjust-variant", _empty_draft(tmp_path), "--run", run)

    assert code == EXIT_OK, envelope


def test_the_manifest_maps_a_plan_version_to_the_documents_it_was_built_from(
    capsys, tmp_path, single_day_gpx
):
    """The mapping is read off the per-document rows, through the chain that builds a plan.

    report -> plan version -> selection -> proposal -> pass and route table
    (D-45, on D-61's chain).
    """
    run, proposed = _proposed(capsys, tmp_path, single_day_gpx, limits={"max_distance_km": 80.0})
    _select(capsys, tmp_path, run, proposed["variants"][0]["variant_id"])
    _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)
    _, report = _run(capsys, "save-report", "--run", run)

    rows = {row["path"]: row for row in open_run(run).documents()}
    assert rows["report-v1.md"]["derived_from"] == ["plans/plan-v1.json"]
    # The pin's candidates are read by the proposal and answered by the plan.
    assert rows["plans/plan-v1.json"]["derived_from"] == [
        "input/request-record-v1.json",
        "stops/stop-candidates-v1.json",
        "stages/selection-v1.json",
    ]
    assert rows["stages/selection-v1.json"]["derived_from"] == ["stages/stages-v1.json"]
    assert rows["stages/stages-v1.json"]["derived_from"] == [
        "input/request-record-v1.json",
        "places/places-001.json",
        "places/route-bins-001.json",
        "stops/stop-candidates-v1.json",
    ]
    assert report["data"]["plan_derived_from"] == [
        "input/request-record-v1.json",
        "stops/stop-candidates-v1.json",
        "stages/selection-v1.json",
    ]


def test_the_planners_buffer_reaches_every_day_and_survives_an_adjustment(
    capsys, tmp_path, single_day_gpx
):
    """Procedure §6: one buffer for the trip, the agent's setting, set at §4 (D-60)."""
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )

    code, proposed = _run(capsys, "propose-stages", "--buffer-minutes", "90", "--run", run)

    assert code == EXIT_OK, proposed
    proposal = StageProposal.model_validate_json(Path(proposed["data"]["path"]).read_text())
    for variant in proposal.variants:
        for day in variant.days:
            assert day.schedule["buffer_h"] == 1.5
            assert "pacing" not in day.schedule["assumptions"]
    # One pacing per trip, on the proposal (§6).
    assert proposal.pacing["sources"]["buffer_h"] == "flag"
    assert open_run(run).latest_document("stages")["parameters"]["buffer_minutes"] == 90

    _select(capsys, tmp_path, run, proposal.variants[0].variant_id)
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": _first_break(proposed["data"]["variants"][0]),
                        "action": "decline",
                        "osm_type": "node",
                        "osm_id": 501,
                        "reason": "Closed.",
                    }
                ]
            }
        )
    )
    _, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)
    document = json.loads(Path(adjusted["data"]["path"]).read_text())
    # The adjustment stores its list; the variant it leaves is applied again (D-60).
    assert set(document) == {"adjustments"}

    code, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)
    assert code == EXIT_OK, saved
    plan = json.loads(Path(saved["data"]["path"]).read_text())
    assert saved["data"]["adjustment"] == "stages/adjustment-v1.json"
    assert {day["schedule"]["buffer_h"] for day in plan["days"]} == {1.5}
    assert plan["pacing"]["sources"]["buffer_h"] == "flag"
    # The declined place is not taken by the recomputed variant.
    names = [stop["name"] for day in plan["days"] for stop in day["stops"]]
    assert "Bistro" in names and "Bar" not in names


def test_the_riders_buffer_is_read_from_the_request_and_the_flag_refused(
    capsys, tmp_path, single_day_gpx
):
    """Entry 17: a buffer the rider states is theirs, and the room is measured by it."""
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        60,
        days=1,
        limits={"max_day_duration_h": 8.0, "buffer_minutes": 10},
    )

    code, proposed = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK, proposed
    proposal = StageProposal.model_validate_json(Path(proposed["data"]["path"]).read_text())
    assert proposal.pacing["buffer_h"] == 10 / 60
    assert proposal.pacing["sources"]["buffer_h"] == "request"
    entry = proposed["data"]["variants"][0]["spare_time"][0]
    assert entry["buffer_minutes"] == 10
    assert entry["outcome"] == ("ask" if entry["room_minutes"] >= 10 else "suggest")

    code, refused = _run(capsys, "propose-stages", "--buffer-minutes", "30", "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(refused) == {"buffer_stated_by_rider"}


def test_a_stated_zero_buffer_is_a_known_zero(capsys, tmp_path, single_day_gpx):
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, days=1, limits={"buffer_minutes": 0})

    code, proposed = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK, proposed
    proposal = StageProposal.model_validate_json(Path(proposed["data"]["path"]).read_text())
    assert proposal.pacing["buffer_h"] == 0
    assert proposal.pacing["sources"]["buffer_h"] == "request"


def test_a_negative_buffer_is_refused(capsys, tmp_path, single_day_gpx):
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60)

    code, envelope = _run(capsys, "propose-stages", "--buffer-minutes", "-1", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert "buffer_invalid" in _issue_codes(envelope)


def test_a_report_on_the_area_based_variant_says_it_is_a_proposition_to_refine(
    capsys, tmp_path, single_day_gpx
):
    """Procedure § Completion: an area-level plan never reads as a specific one."""
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    (area,) = [v for v in proposed["data"]["variants"] if v["area_based"]]
    _select(capsys, tmp_path, run, area["variant_id"])
    _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    _, report = _run(capsys, "save-report", "--run", run)

    assert report["data"]["stops"]["areas"] >= 1
    assert "To refine with the rider" in report["data"]["sections"]
    text = Path(report["data"]["path"]).read_text(encoding="utf-8")
    assert "## To refine with the rider" in text
    assert "- Stops: " in text


def test_propose_stages_reads_the_suns_times_at_the_request_tracks_positions(
    capsys, tmp_path, single_day_gpx
):
    """D-75: the bins carry no coordinates, so the request's own track gives them."""
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        40,
        track=str(single_day_gpx),
        time_zone="Europe/Warsaw",
        start_date="2026-11-16",
    )

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    proposal = StageProposal.model_validate_json(Path(envelope["data"]["path"]).read_text())
    daylight = proposal.variants[0].days[0].schedule["daylight"]
    assert daylight["known"] is True, daylight
    assert "15:30" < daylight["sunset"] < "16:30"


def test_an_unreadable_track_leaves_the_suns_times_unknown(capsys, tmp_path, single_day_gpx):
    run = _staged_run(
        capsys, tmp_path, single_day_gpx, 40, time_zone="Europe/Warsaw", start_date="2026-11-16"
    )

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    proposal = StageProposal.model_validate_json(Path(envelope["data"]["path"]).read_text())
    daylight = proposal.variants[0].days[0].schedule["daylight"]
    assert daylight["known"] is False and "track" in daylight["reason"]


def test_the_stage_responses_carry_each_day_as_compact_rows(capsys, tmp_path, single_day_gpx):
    """D-02c: the day's stops readable from the response, no script.

    Every figure is the document's, and a break carries the id an adjustment
    names it by, also after a decline settles it elsewhere.
    """
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    summary = proposed["data"]["variants"][0]
    proposal = StageProposal.model_validate_json(Path(proposed["data"]["path"]).read_text("utf-8"))
    document = next(v for v in proposal.variants if v.variant_id == summary["variant_id"])
    (first, *_) = summary["days"]
    day = document.days[0]
    assert first["finish_time"] == day.schedule["finish_time"]
    # Durations as the agent quotes them, from the code: no "4 h 22 min" by hand.
    riding = round(day.schedule["riding_time_h"] * 60)
    assert first["riding"]["minutes"] == riding
    assert first["riding"]["text"] == f"{riding // 60} h {riding % 60} min".replace(" 0 min", "")
    assert first["buffer"]["minutes"] == round(day.schedule["buffer_h"] * 60)
    assert [row["name"] for row in first["stops"]] == [stop.name for stop in day.stops]
    assert [row["arrival"] for row in first["stops"]] == [stop.arrival for stop in day.stops]
    bar = next(row for row in first["stops"] if row["name"] == "Bar")
    assert bar["break_id"] == "d1-meal-2.00h" and bar["placed_by"] == "effort"
    placed = day.stops[first["stops"].index(bar)]
    assert bar["detour_min"] == placed.detour_min and bar["detour_min"] is not None
    assert bar["within_stop_time"] is placed.placement.within_stop_time

    _select(capsys, tmp_path, run, summary["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": bar["break_id"],
                        "action": "decline",
                        "osm_type": "node",
                        "osm_id": 501,
                        "reason": "Closed for renovation, per the research.",
                    }
                ]
            }
        )
    )
    _, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)
    rows = adjusted["data"]["days"][0]["stops"]
    bistro = next(row for row in rows if row["name"] == "Bistro")
    assert bistro["break_id"] == bar["break_id"]
    assert "Bar" not in [row["name"] for row in rows]


def test_query_break_lists_what_a_break_could_take_with_its_figures(
    capsys, tmp_path, single_day_gpx
):
    """D-60, D-02c: the candidates in reach of a break, from code."""
    cafes = [_found("Bar", 40.3, osm_id=501), _found("Bistro", 40.8, osm_id=502)]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        120,
        {59: 3},
        pins={1: 60.0},
        extra=cafes,
        limits={"max_distance_km": 80.0},
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    summary = proposed["data"]["variants"][0]
    _select(capsys, tmp_path, run, summary["variant_id"])
    bar = next(row for row in summary["days"][0]["stops"] if row["name"] == "Bar")

    code, envelope = _run(capsys, "query-break", "--break", bar["break_id"], "--run", run)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    assert data["current"] == "Bar"
    names = [place["name"] for place in data["places"]]
    assert names[:2] == ["Bar", "Bistro"]
    first = data["places"][0]
    assert first["current"] is True and first["detour_min"] == bar["detour_min"]
    assert first["within_stop_time"] is True and data["duration_min"] == bar["duration_min"]
    assert first["weight"]["value"] >= 1.0 and first["hours"] == "unknown"

    code, missing = _run(capsys, "query-break", "--break", "d9-rest-1.00h", "--run", run)
    assert code == EXIT_INPUT_ERROR and _issue_codes(missing) == {"break_not_found"}


def test_a_request_that_is_not_a_single_day_needs_a_pass_that_searched_overnight(
    capsys, tmp_path, single_day_gpx
):
    """D-84: no overnight searched is unknown, not nowhere to stay."""
    run = _searched_run(
        capsys, tmp_path, single_day_gpx, [_found("Bar", 10.0, category="food")], {"food": 1200.0}
    )
    opened = open_run(run)
    opened.write_document(
        "route-bins",
        {"bin_km": 1.0, "bins": _bins(60, {})},
        directory="places",
        derived_from=[opened.latest_document("places")["path"]],
    )
    trip = TripRequest(title="T", track="t.gpx", default_start_time="09:00", days=2)
    opened.write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"overnight_not_searched"}


# --- the §4.1 reading of a day's supplies gap (D-88) --------


def _gap_readings(capsys, tmp_path, single_day_gpx, **request) -> list[dict]:
    """A 60 km day with shops at km 5 and km 50: km 5-50 holds none."""
    shops = [
        _found("Sklep A", 5.0, category="supplies", osm_id=901),
        _found("Sklep B", 50.0, category="supplies", osm_id=902),
    ]
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, extra=shops, days=1, **request)
    code, envelope = _run(capsys, "propose-stages", "--run", run)
    assert code == EXIT_OK, envelope
    readings = envelope["data"]["variants"][0]["readings"]
    return [r for r in readings if r["reading"] == "supplies_gap"]


def test_a_silent_request_reads_a_supplies_gap_longer_than_an_hours_riding(
    capsys, tmp_path, single_day_gpx
):
    (gap,) = _gap_readings(capsys, tmp_path, single_day_gpx)

    assert (gap["day"], gap["from_km"], gap["to_km"], gap["length_km"]) == (1, 5.0, 50.0, 45.0)
    # An hour at the rider's 20 km/h: the effort model's mark spacing (A-12).
    assert (gap["rhythm_km"], gap["rhythm"]) == (20.0, "effort")


def test_a_supplies_gap_is_read_against_the_riders_break_rhythm(capsys, tmp_path, single_day_gpx):
    shorter = {"break_every": {"every": {"km": 50}, "minutes": 5}}

    assert _gap_readings(capsys, tmp_path, single_day_gpx, preferences=shorter) == []


def test_a_stated_resupply_rhythm_is_not_asked_about_again(capsys, tmp_path, single_day_gpx):
    """The rider said what they want; the day's backups answer it (D-88)."""
    stated = {"resupply_every": {"every": {"km": 10}}}

    assert _gap_readings(capsys, tmp_path, single_day_gpx, preferences=stated) == []


# --- the meal in a food gap (D-89) ---------------------------------


def test_a_meal_whose_window_holds_no_food_is_a_reading_with_the_food_either_side(
    capsys, tmp_path, single_day_gpx
):
    """20261118T073335Z: the meal mark fell inside route 2's km 24.6-81.1 food gap."""
    places = [
        _found("Gospoda", 24.5, category="food", osm_id=911, tags={"amenity": "restaurant"}),
        _found("Bar pod lipą", 81.1, category="food", osm_id=912, tags={"amenity": "restaurant"}),
        _found("Rabat", 42.0, category="supplies", osm_id=913, tags={"shop": "convenience"}),
    ]
    run = _staged_run(capsys, tmp_path, single_day_gpx, 96, extra=places, days=1)

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK, envelope
    readings = envelope["data"]["variants"][0]["readings"]
    (gap,) = [r for r in readings if r["reading"] == "meal_in_food_gap"]
    # The meal is due at 2 h, km 40 at 20 km/h, and looks a quarter hour either side.
    assert (gap["day"], gap["at_km"], gap["window_km"]) == (1, 42.0, [37.0, 47.0])
    assert gap["food_before"] == {"name": "Gospoda", "at_km": 24.5}
    assert gap["food_after"] == {"name": "Bar pod lipą", "at_km": 81.1}
    assert gap["shops_in_window"] == 1


def test_a_meal_with_food_in_its_window_is_no_reading(capsys, tmp_path, single_day_gpx):
    places = [_found("Bar", 43.0, category="food", osm_id=921, tags={"amenity": "restaurant"})]
    run = _staged_run(capsys, tmp_path, single_day_gpx, 96, extra=places, days=1)

    _, envelope = _run(capsys, "propose-stages", "--run", run)

    readings = envelope["data"]["variants"][0]["readings"]
    assert not [r for r in readings if r["reading"] == "meal_in_food_gap"]


# --- a settle an earlier selection made (D-89) ----------------------


def _settled_on_dino(capsys, tmp_path, single_day_gpx) -> str:
    """An 80 km day whose 3 h rest takes a viewpoint, settled by adjustment-v1 on Dino."""
    places = [
        _found("Widok", 60.2, category="attraction", osm_id=931, tags={"tourism": "viewpoint"}),
        _found("Dino", 61.0, category="supplies", osm_id=932, tags={"shop": "supermarket"}),
    ]
    run = _staged_run(capsys, tmp_path, single_day_gpx, 80, extra=places, days=1)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(
        json.dumps(
            {
                "adjustments": [
                    {
                        "break_id": "d1-rest-3.00h",
                        "action": "settle",
                        "osm_type": "node",
                        "osm_id": 932,
                        "reason": "The rider wants the snack at Dino.",
                    }
                ]
            }
        )
    )
    code, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)
    assert code == EXIT_OK, adjusted
    return run


def _proposed_again(capsys, tmp_path, run: str) -> None:
    """§10's correction: a new proposal and a new selection, the adjustment left behind.

    The proposal changes (another buffer): an unchanged one is no new version
    (D-44), and the adjustment would stay the current selection's.
    """
    _, proposed = _run(capsys, "propose-stages", "--buffer-minutes", "25", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])


def test_a_settle_whose_place_a_rider_line_now_holds_is_reported_not_carried(
    capsys, tmp_path, single_day_gpx
):
    """20261118T111127Z: the rider's Dino line absorbed d1-rest-3.00h, and plan v2 said nothing."""
    run = _settled_on_dino(capsys, tmp_path, single_day_gpx)
    dino = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", "Dino snack, 10 min"),
        reading=StopReading(
            field="mandatory_stops",
            line="Dino snack, 10 min",
            name="Dino",
            kind="resupply",
            minutes=10,
        ),
        outcome=PlaceResolution(
            osm_type="node", osm_id=932, category="supplies", at_km=61.0, offset_m=100.0
        ),
    )
    opened = open_run(run)
    opened.write_revision(
        "stop-candidates",
        StopCandidates(
            request_record="input/request-record-v1.json",
            places="places/places-001.json",
            candidates=[dino],
        ).model_dump(mode="json"),
        directory="stops",
    )
    _proposed_again(capsys, tmp_path, run)

    code, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code == EXIT_OK, saved
    issue = _issue(saved, "settle_not_carried")
    assert issue["severity"] == "info"
    assert issue["detail"]["adjustment"] == "stages/adjustment-v1.json"
    assert issue["detail"]["break_id"] == "d1-rest-3.00h"
    assert issue["detail"]["held_by"]["name"] == "Dino"


def test_a_settle_no_stop_holds_any_more_is_a_warning(capsys, tmp_path, single_day_gpx):
    run = _settled_on_dino(capsys, tmp_path, single_day_gpx)
    _proposed_again(capsys, tmp_path, run)

    code, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code == EXIT_OK, saved
    issue = _issue(saved, "settle_not_carried")
    assert issue["severity"] == "warning" and issue["detail"]["held_by"] is None
    plan = json.loads(Path(saved["data"]["path"]).read_text())
    assert "Dino" not in [stop["name"] for stop in plan["days"][0]["stops"]]


def test_a_settle_of_the_current_selection_is_carried_and_says_nothing(
    capsys, tmp_path, single_day_gpx
):
    run = _settled_on_dino(capsys, tmp_path, single_day_gpx)

    code, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code == EXIT_OK, saved
    assert "settle_not_carried" not in _issue_codes(saved)


def test_propose_stages_reports_a_fold_off_the_only_shop_once_with_its_variants(
    capsys, tmp_path, single_day_gpx
):
    """The finding is in each day's placement; the response is what the agent reads."""
    places = [
        _found("Rabat", 20.3, category="supplies", osm_id=941, tags={"shop": "convenience"}),
        _found("Platforma", 23.0, category="attraction", osm_id=942, tags={"tourism": "viewpoint"}),
    ]
    run = _staged_run(capsys, tmp_path, single_day_gpx, 80, extra=places, days=1)
    line = "Platforma widokowa, 5 min"
    platforma = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, name="Platforma", kind="attraction", minutes=5
        ),
        outcome=PlaceResolution(
            osm_type="node", osm_id=942, category="attraction", at_km=23.0, offset_m=100.0
        ),
    )
    open_run(run).write_revision(
        "stop-candidates",
        StopCandidates(
            request_record="input/request-record-v1.json",
            places="places/places-001.json",
            candidates=[platforma],
        ).model_dump(mode="json"),
        directory="stops",
    )

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK, envelope
    (issue,) = [i for i in envelope["issues"] if i["code"] == "only_service_removed"]
    assert issue["detail"]["ref"] == "node/941" and issue["detail"]["day"] == 1
    assert len(issue["detail"]["variants"]) >= 1
    assert "Rabat" in issue["message"]


# --- spare time the rider agreed (D-68) ----------------------


def _spare_time_run(
    capsys, tmp_path, single_day_gpx, taken: dict, lines=(), resolve=(), minutes=20, offset_m=100.0
) -> str:
    """A 60 km day with room; the rider agreed 20 minutes; ``resolve`` places lines."""
    places = [
        _found(
            "Rynek",
            50.0,
            offset_m=offset_m,
            category="attraction",
            osm_id=951,
            tags={"tourism": "attraction"},
        )
    ]
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        60,
        extra=places,
        days=1,
        limits={"max_day_duration_h": 8.0},
        mandatory_stops=list(lines),
        day_terms={1: {"spare_time_taken": [taken]}},
    )
    candidates = [
        StopCandidate(
            candidate_id=candidate_id("mandatory_stops", line),
            reading=StopReading(
                field="mandatory_stops",
                line=line,
                name="Rynek",
                kind="attraction",
                minutes=minutes,
            ),
            outcome=PlaceResolution(
                osm_type="node",
                osm_id=951,
                category="attraction",
                at_km=50.0,
                offset_m=offset_m,
            ),
        )
        for line in resolve
    ]
    open_run(run).write_revision(
        "stop-candidates",
        StopCandidates(
            request_record="input/request-record-v1.json",
            places="places/places-001.json",
            candidates=candidates,
        ).model_dump(mode="json"),
        directory="stops",
    )
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])
    return run


AGREED = {"minutes": 20, "stated": "Yes, 20 min."}


def test_save_plan_refuses_agreed_minutes_no_stop_line_holds(capsys, tmp_path, single_day_gpx):
    """A recorded run: "yes, 20 min" reached the day only as lines nothing checked."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)

    code, envelope = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code != EXIT_OK
    issue = _issue(envelope, "spare_time_not_placed")
    assert (issue["detail"]["agreed_minutes"], issue["detail"]["placed_minutes"]) == (20, 0)
    assert not list((Path(run) / "plans").glob("plan-v*.json"))


def test_save_plan_takes_agreed_minutes_a_stop_line_holds(capsys, tmp_path, single_day_gpx):
    line = "20 min in Rynek"
    taken = {**AGREED, "lines": [line]}
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, taken, lines=[line], resolve=[line])

    code, envelope = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code == EXIT_OK, envelope
    assert "spare_time_not_placed" not in _issue_codes(envelope)


def test_agreed_minutes_are_day_time_a_stops_detour_included(capsys, tmp_path, single_day_gpx):
    """Rule 11: 15 min at a place 1.5 km off the route holds a 20-min agreement."""
    line = "15 min in Rynek"
    taken = {**AGREED, "lines": [line]}
    run = _spare_time_run(
        capsys,
        tmp_path,
        single_day_gpx,
        taken,
        lines=[line],
        resolve=[line],
        minutes=15,
        offset_m=1500.0,
    )

    code, envelope = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code == EXIT_OK, envelope
    assert "spare_time_not_placed" not in _issue_codes(envelope)


def test_agreed_minutes_short_even_with_the_detour_are_refused_naming_it(
    capsys, tmp_path, single_day_gpx
):
    line = "10 min in Rynek"
    taken = {**AGREED, "lines": [line]}
    run = _spare_time_run(
        capsys,
        tmp_path,
        single_day_gpx,
        taken,
        lines=[line],
        resolve=[line],
        minutes=10,
        offset_m=500.0,
    )

    code, envelope = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code != EXIT_OK
    detail = _issue(envelope, "spare_time_not_placed")["detail"]
    assert 0 < detail["detour_minutes"] < 10
    assert detail["placed_minutes"] == round(10 + detail["detour_minutes"], 1)


def _fit(capsys, tmp_path, run: str, **draft) -> tuple[int, dict]:
    path = tmp_path / "fit.json"
    path.write_text(json.dumps({"day": 1, **draft}))
    return _run(capsys, "fit-stops", str(path), "--run", run)


def test_fit_stops_prices_a_draft_against_the_agreed_figure_and_the_room(
    capsys, tmp_path, single_day_gpx
):
    """Rule 10: each stop's minutes and detour, the total, and what fits, from code."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED, offset_m=1500.0)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    room = proposed["data"]["variants"][0]["spare_time"][0]["room_minutes"]
    stops = [
        {"place": "node/951", "minutes": 10},
        {"at_km": 30.0, "minutes": 5, "name": "Church B"},
    ]

    code, envelope = _fit(capsys, tmp_path, run, agreed_minutes=20, stops=stops)

    assert code == EXIT_OK, envelope
    data = envelope["data"]
    rynek, church = data["stops"]
    assert rynek["name"] == "Rynek" and rynek["detour_min"] > 0
    assert rynek["cost_min"] == round(10 + rynek["detour_min"], 1)
    assert church["detour_min"] == 0 and church["cost_min"] == 5
    assert data["total_min"] == round(15 + rynek["detour_min"], 1)
    assert data["over_agreed_min"] == round(data["total_min"] - 20, 1)
    assert data["room_minutes"] == room
    assert data["room_left_min"] == round(room - data["total_min"], 1)
    assert data["fit_count"] == 2


def test_fit_stops_counts_the_stops_that_fit_the_room_in_order(capsys, tmp_path, single_day_gpx):
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    room = proposed["data"]["variants"][0]["spare_time"][0]["room_minutes"]
    stops = [{"at_km": 10.0 + i, "minutes": room / 2 - 1} for i in range(4)]

    _, envelope = _fit(capsys, tmp_path, run, stops=stops)

    assert envelope["data"]["fit_count"] == 2
    assert envelope["data"]["over_agreed_min"] is None


def test_fit_stops_names_its_request_and_warns_when_a_newer_one_is_saved(
    capsys, tmp_path, single_day_gpx
):
    """The room and the agreements are the proposal's request's: named, and stale once superseded."""
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    held = open_run(run)
    answered = held.latest_document("request-record")["path"]

    _, current = _fit(capsys, tmp_path, run, stops=[{"at_km": 10.0, "minutes": 5}])
    record = json.loads((held.path / answered).read_text(encoding="utf-8"))
    record["request"]["title"] = "Renamed"
    held.write_revision("request-record", record, directory="input")
    _, stale = _fit(capsys, tmp_path, run, stops=[{"at_km": 10.0, "minutes": 5}])

    assert current["data"]["request_record"] == answered
    assert "stages_stale" not in _issue_codes(current)
    assert _issue(stale, "stages_stale")["detail"]["stages_request"] == answered
    assert proposed["data"]["variants"][0]["spare_time"][0]["agreed"][0]["minutes"] == 20


def test_fit_stops_refuses_a_place_off_the_pass_or_outside_the_day(
    capsys, tmp_path, single_day_gpx
):
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)

    code, unknown = _fit(capsys, tmp_path, run, stops=[{"place": "node/1234", "minutes": 5}])
    assert code == EXIT_INPUT_ERROR and _issue_codes(unknown) == {"fit_stop_place_unknown"}
    code, outside = _fit(capsys, tmp_path, run, stops=[{"at_km": 70.0, "minutes": 5}])
    assert code == EXIT_INPUT_ERROR and _issue_codes(outside) == {"fit_stop_outside_the_day"}


def test_fit_stops_prices_a_place_the_pass_set_aside(capsys, tmp_path, single_day_gpx):
    """A minor kind a stop line named (D-84) is priced with its detour, as a kept place is.

    Route 2's Kolumna Maryjna, a ``historic=monument`` the rider accepted as a
    stop, is such a place; only that scenario's replay priced one before.
    """
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, AGREED)
    held = open_run(run)
    pass_path = held.path / held.latest_document("places")["path"]
    document = json.loads(pass_path.read_text(encoding="utf-8"))
    column = _found(
        "Kolumna Maryjna",
        30.0,
        offset_m=300.0,
        category="attraction",
        osm_id=952,
        tags={"historic": "monument"},
    )
    document["set_aside"] = [column]
    pass_path.write_text(json.dumps(document), encoding="utf-8")

    code, envelope = _fit(capsys, tmp_path, run, stops=[{"place": "node/952", "minutes": 5}])

    assert code == EXIT_OK, envelope
    priced = envelope["data"]["stops"][0]
    assert priced["name"] == "Kolumna Maryjna" and priced["detour_min"] > 0
    assert priced["cost_min"] == round(5 + priced["detour_min"], 1)
    code, unknown = _fit(capsys, tmp_path, run, stops=[{"place": "node/953", "minutes": 5}])
    assert code == EXIT_INPUT_ERROR and _issue_codes(unknown) == {"fit_stop_place_unknown"}


def test_a_saved_plan_that_cannot_be_read_is_compared_with_nothing(
    capsys, tmp_path, single_day_gpx
):
    """The variants are still proposed; the comparison with the plan is said to be missing."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, days=1)
    open_run(run).write_revision("plan", {"days": "not a list"}, directory="plans")

    code, envelope = _run(capsys, "propose-stages", "--run", run)

    assert code == EXIT_OK, envelope
    assert _issue(envelope, "plan_unreadable")["detail"] == {"plan": "plans/plan-v1.json"}
    assert envelope["data"]["variants"]


def test_fit_stops_on_a_day_with_no_deadline_counts_no_fit(capsys, tmp_path, single_day_gpx):
    """No finish and no duration stated: the room is unknown, not zero (D-105)."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 60, days=1)
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])

    code, envelope = _fit(capsys, tmp_path, run, stops=[{"at_km": 10.0, "minutes": 15}])

    assert code == EXIT_OK, envelope
    assert _issue(envelope, "fit_room_unknown")["detail"] == {"day": 1}
    assert envelope["data"]["fit_count"] is None
    assert envelope["data"]["room_minutes"] is None
    assert envelope["data"]["total_min"] == 15


def test_save_plan_takes_agreed_minutes_the_rider_released_in_their_words(
    capsys, tmp_path, single_day_gpx
):
    released = {**AGREED, "released": "Forget the extra 20 minutes, we'll ride on."}
    run = _spare_time_run(capsys, tmp_path, single_day_gpx, released)

    code, envelope = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)

    assert code == EXIT_OK, envelope


def test_both_stage_responses_warn_of_a_track_that_cannot_be_read(capsys, tmp_path, single_day_gpx):
    """It was ok, the reason in the stage document alone."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 40)

    _, proposed = _run(capsys, "propose-stages", "--run", run)

    assert proposed["status"] == "warning"
    assert _issue(proposed, "request_track_unreadable")["severity"] == "warning"
    variant = proposed["data"]["variants"][0]
    assert variant["days"][0]["daylight"]["known"] is False
    assert isinstance(variant["days"][0]["issues"], list)

    _select(capsys, tmp_path, run, variant["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(json.dumps({"adjustments": []}))
    _, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)

    assert adjusted["status"] == "warning"
    assert "request_track_unreadable" in _issue_codes(adjusted)
    assert adjusted["data"]["days"] == variant["days"]


def test_both_stage_responses_carry_a_days_issues_and_daylight(capsys, tmp_path, single_day_gpx):
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        64,
        track=str(single_day_gpx),
        time_zone="Europe/Warsaw",
        start_date="2026-12-20",
        default_start_time="14:00",
    )

    _, proposed = _run(capsys, "propose-stages", "--run", run)

    assert "request_track_unreadable" not in _issue_codes(proposed)
    variant = proposed["data"]["variants"][0]
    (day,) = [d for d in variant["days"] if d["day"] == 1]
    stored = StageProposal.model_validate_json(Path(proposed["data"]["path"]).read_text())
    assert day["daylight"] == stored.variants[0].days[0].schedule["daylight"]
    assert "finish_after_dusk" in {issue["code"] for issue in day["issues"]}

    _select(capsys, tmp_path, run, variant["variant_id"])
    draft = tmp_path / "adjustment.json"
    draft.write_text(json.dumps({"adjustments": []}))
    _, adjusted = _run(capsys, "adjust-variant", str(draft), "--run", run)

    assert "request_track_unreadable" not in _issue_codes(adjusted)
    assert adjusted["data"]["days"][0]["daylight"] == day["daylight"]
    assert adjusted["data"]["days"][0]["issues"] == day["issues"]


def _checked_and_reported(capsys, tmp_path, run: str) -> tuple[dict, dict, dict]:
    """Propose, select, save, validate and report: the three responses that read the pass."""
    _, proposed = _run(capsys, "propose-stages", "--run", run)
    _select(capsys, tmp_path, run, proposed["data"]["variants"][0]["variant_id"])
    _, saved = _run(capsys, "save-plan", _plan_draft(run, tmp_path), "--run", run)
    _, checked = _run(capsys, "validate-plan", saved["data"]["path"], "--run", run)
    _, report = _run(capsys, "save-report", "--run", run)
    return proposed, checked, report


def _check_outcome(checked: dict, code: str) -> str:
    return next(c["outcome"] for c in checked["data"]["checks"] if c["check"] == code)


def _fail_category(run: str, name: str) -> None:
    path = Path(run) / "places/places-001.json"
    document = json.loads(path.read_text())
    document["categories"][name] = {"radius_m": 400.0, "status": "failed"}
    path.write_text(json.dumps(document))


def test_a_failed_category_stays_failed_to_the_report_and_the_check(
    capsys, tmp_path, single_day_gpx
):
    """A run with rest failed five ways closed complete, nothing naming it."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 40)
    _fail_category(run, "rest")

    proposed, checked, report = _checked_and_reported(capsys, tmp_path, run)

    proposal = StageProposal.model_validate_json(Path(proposed["data"]["path"]).read_text())
    searches = [s.search for v in proposal.variants for s in v.days[0].stops if s.search]
    assert searches
    assert all("rest" not in search.categories for search in searches)
    assert _check_outcome(checked, "searched_categories_answered") == "warn"
    assert _issue(checked, "searched_categories_answered")["severity"] == "warning"
    assert checked["status"] == "warning"
    assert report["data"]["failed_searches"] == ["rest"]
    assert "- Search failed: rest (" in Path(report["data"]["path"]).read_text()


def test_the_plans_pass_is_its_proposals_not_its_candidates(capsys, tmp_path, single_day_gpx):
    """Stops resolved on a pass that failed, staged on one that did not: nothing failed."""
    run = _staged_run(capsys, tmp_path, single_day_gpx, 40)
    opened = open_run(run)
    other = opened.write_document(
        "places",
        {"categories": {"rest": {"radius_m": 400.0, "status": "failed"}}, "places": []},
        directory="places",
    )
    request_path = opened.latest_document("request-record")["path"]
    opened.write_revision(
        "stop-candidates",
        StopCandidates(
            request_record=request_path, places=other.relative, candidates=[]
        ).model_dump(mode="json"),
        directory="stops",
        derived_from=[request_path, other.relative],
    )

    _, checked, report = _checked_and_reported(capsys, tmp_path, run)

    assert _check_outcome(checked, "searched_categories_answered") == "pass"
    assert report["data"]["failed_searches"] == []


def test_the_buffer_flag_names_the_default_it_leaves_in_place(capsys):
    """Omitting --buffer-minutes is the default: its help states the figure from the constant."""
    with pytest.raises(SystemExit):
        main(["propose-stages", "--help"])
    text = " ".join(capsys.readouterr().out.split())
    assert f"the project's default applies, {DEFAULT_BUFFER_H * 60:g} min" in text
