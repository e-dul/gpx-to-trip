"""Tests for save-plan and validate-plan."""

from __future__ import annotations

import json
from datetime import time
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _found,
    _issue,
    _issue_codes,
    _new_run,
    _record_request,
    _run,
    _run_exiting,
    _searched_run,
    _selected,
    _sound_plan,
    _staged_run,
    _write,
)
from helpers.paths import REPO_ROOT
from pydantic import ValidationError

from gpx_to_trip.constants.research import PREFETCH, WORKER_RESULT
from gpx_to_trip.constants.result import REQUIRED_NOTICE
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.request import RiderPreferences, TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import Candidate, ClaimFinding, FailedResearch, WorkerResult
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK


def _three_day_plan(tmp_path) -> str:
    return _write(
        tmp_path / "plan.json",
        Plan(
            title="Two days",
            request=TripRequest(title="Two days", track="t.gpx", default_start_time=time(9, 0)),
            days=[
                DayPlan(day=1, start_km=0.0, end_km=60.0, distance_km=60.0, start_time=time(9, 0)),
                DayPlan(
                    day=2, start_km=60.0, end_km=120.0, distance_km=60.0, start_time=time(9, 0)
                ),
            ],
        ).model_dump(mode="json"),
    )


def _validated_run(capsys, tmp_path) -> tuple[str, dict]:
    run = _new_run(capsys, tmp_path)
    three_day = _three_day_plan(tmp_path)
    _record_request(run, three_day)
    _run(capsys, "save-plan", three_day, "--run", run)
    _, envelope = _run(capsys, "validate-plan", f"{run}/plans/plan-v1.json", "--run", run)
    return run, envelope


def _research_check(capsys, tmp_path, run: str) -> dict:
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")
    _, envelope = _run(capsys, "validate-plan", str(path), "--run", run)
    return next(c for c in envelope["data"]["checks"] if c["check"] == "research_answered")


def _save_result(capsys, tmp_path, run: str, result: WorkerResult, name: str = "worker.json"):
    path = tmp_path / name
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return _run(capsys, "save-worker-result", str(path), "--run", run)


def _researched_run(capsys, tmp_path) -> str:
    """A run with a research plan and two workers' results already saved."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[
                _researched(
                    name="Zamek Ksiaz",
                    source_ids=["s1"],
                    notes="Open 09-17",
                    claims={
                        "identity": ClaimFinding(
                            status="confirmed", value="as found", source_ids=["s1"]
                        )
                    },
                )
            ],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
        name="sights.json",
    )
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-services",
            task="The one shop the gap turns on",
            candidates=[
                Candidate(
                    name="Sklep spozywczy",
                    kind="resupply",
                    osm_type="node",
                    osm_id=22,
                    at_km=30.0,
                    source_ids=["s2"],
                    claims={
                        "hours": ClaimFinding(
                            status="confirmed", value="as found", source_ids=["s2"]
                        )
                    },
                )
            ],
            sources=[Source(id="s2", title="Shop's own page", tier="official")],
        ),
        name="services.json",
    )
    return run


def _discovery_run(capsys, tmp_path, rank: bool = True) -> str:
    """A run whose discovery pass found one attraction and one shop, ranked for day 1.

    Ranked because a research plan selects from a ranking (D-78);
    ``rank=False`` is the run that has none.
    """
    run = _searched_run(
        capsys,
        tmp_path,
        None,
        [
            _found("Zamek", 12.0, category="attraction", osm_id=11),
            _found("Sklep", 30.0, category="food", osm_id=22),
            _found(None, 31.0, category="water", osm_id=33, tags={"amenity": "drinking_water"}),
        ],
        {"attraction": 2500.0, "food": 300.0, "water": 300.0},
    )
    if rank:
        _selected(capsys, tmp_path, run)
        _run(capsys, "rank-candidates", "--run", run)
    return run


def _research_plan(**overrides) -> dict:
    document = {
        "day": 1,
        "from_km": 0.0,
        "to_km": 64.7,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "retrieval_quota": 12,
                "claims": ["identity", "access"],
                "candidates": [{"osm_type": "node", "osm_id": 11, "note": "the one detour"}],
            },
            {
                "name": "services",
                "worker": "research-services",
                "depth": "shallow",
                "retrieval_quota": 5,
                "claims": ["hours"],
                "candidates": [{"osm_type": "node", "osm_id": 22}],
            },
        ],
    }
    document.update(overrides)
    return document


def _save_research_plan(capsys, tmp_path, run: str, document: dict):
    path = _write(tmp_path / "research-plan.json", document)
    return _run(capsys, "save-research-plan", path, "--run", run)


def _request_with_preferences(run: str, **preferences) -> None:
    trip = TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time="09:00",
        preferences=RiderPreferences(**preferences),
    )
    open_run(run).write_revision(
        "request-record",
        RequestRecord(request=trip, source="test").model_dump(mode="json"),
        directory="input",
    )


def _plan_without_services_candidates() -> dict:
    document = _research_plan(notes="Food plentiful along the route; no service is a dependency.")
    document["topics"][1]["candidates"] = []
    return document


def _worker_result(**overrides) -> WorkerResult:
    defaults = {
        "worker": "research-sights",
        "task": "Historic sites near the route",
        "candidates": [],
        "sources": [],
        "uncertainties": [],
        "failed_research": [],
        "budget_note": None,
    }
    return WorkerResult(**{**defaults, **overrides})


# Every claim _research_plan's sights topic asks, answered: a result that
# leaves one out is reported (worker_claim_unreported).
_SIGHTS_ANSWERED = {
    "identity": ClaimFinding(status="confirmed", source_ids=["s1"], value="a castle"),
    "access": ClaimFinding(status="not_found"),
}


def _researched(**overrides) -> Candidate:
    """A candidate joined back to discovery, which is how one normally comes back."""
    defaults = {
        "name": "Castle",
        "kind": "attraction",
        "osm_type": "node",
        "osm_id": 11,
        "at_km": 12.0,
        "source_ids": ["s1"],
    }
    return Candidate(**{**defaults, **overrides})


def _resolved_run(capsys, tmp_path, single_day_gpx) -> tuple[str, dict, str]:
    """A run whose request names one stop, resolved by resolve-stops."""
    run = _searched_run(
        capsys,
        tmp_path,
        single_day_gpx,
        [_found("Zamek Grodno", 38.0, category="attraction", osm_id=1)],
        {"attraction": 500.0},
    )
    plan = json.loads(_sound_plan().model_dump_json())
    plan["request"]["mandatory_stops"] = ["Zamek Grodno"]
    _record_request(run, plan)
    readings = _write(
        tmp_path / "readings.json",
        {
            "readings": [
                {
                    "candidate_id": candidate_id("mandatory_stops", "Zamek Grodno"),
                    "name": "Zamek Grodno",
                    "kind": "attraction",
                }
            ]
        },
    )
    _, resolved = _run(capsys, "resolve-stops", readings, "--run", run)
    return run, plan, resolved["data"]["candidates"][0]["candidate_id"]


def _second_pass(**overrides) -> dict:
    """One sights topic over the shop, with nothing stated: the budget fills it."""
    document = {
        "day": 1,
        "from_km": 25.0,
        "to_km": 35.0,
        "topics": [
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "claims": ["hours"],
                "candidates": [{"osm_type": "node", "osm_id": 22}],
            }
        ],
    }
    document.update(overrides)
    return document


def test_a_verdict_is_recorded_against_the_plan_version_it_checked(capsys, tmp_path):
    """FLW-08/09: the verdict is a run document, bound to its plan by derived_from."""
    run, envelope = _validated_run(capsys, tmp_path)

    assert envelope["data"]["recorded_as"] == "validation/validation-001.json"
    assert "validation_not_recorded" not in _issue_codes(envelope)
    recorded = json.loads((Path(run) / "validation/validation-001.json").read_text("utf-8"))
    assert recorded["plan"] == "plans/plan-v1.json"
    # The document has no envelope, so unlike the response it carries the status.
    assert recorded["status"] in ("pass", "warn", "fail")
    assert recorded["checks"] == envelope["data"]["checks"]
    (row,) = open_run(run).documents("validation")
    assert row["derived_from"] == ["plans/plan-v1.json"]


def test_a_verdict_with_no_plan_version_to_bind_to_is_reported(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, inside = _run(capsys, "validate-plan", str(path), "--run", run)
    _, outside = _run(capsys, "validate-plan", str(path))

    assert inside["data"]["recorded_as"] is None
    assert _issue(inside, "validation_not_recorded")["severity"] == "warning"
    # Without --run the call is exploratory, and unrecorded by design.
    assert outside["data"]["recorded_as"] is None
    assert "validation_not_recorded" not in _issue_codes(outside)
    assert not (Path(run) / "validation").exists()


def test_the_notice_in_the_code_is_the_one_the_procedure_states():
    """The text is decided in procedure/index.md § Required notice; this copy must match it."""
    procedure = (REPO_ROOT / "docs" / "trip-planning" / "procedure" / "index.md").read_text(
        encoding="utf-8"
    )
    quoted = procedure.split("## Required notice", 1)[1]
    block = [line[2:].strip() for line in quoted.splitlines() if line.startswith("> ")]
    stated = " ".join(block)
    assert stated == " ".join(REQUIRED_NOTICE.split("\n"))


def test_validate_plan_passes_a_sound_plan(capsys, tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_OK
    assert envelope["status"] in ("ok", "warning")
    assert "checks passed" in envelope["message"]


def test_validate_plan_reports_every_check_in_data(capsys, tmp_path):
    """The full report stays available; only what needs attention is an issue."""
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))
    codes = {check["check"] for check in envelope["data"]["checks"]}
    assert "explicit_start_times" in codes
    assert len(envelope["data"]["checks"]) > len(envelope["issues"])


def test_validate_plan_data_does_not_carry_a_second_status(capsys, tmp_path):
    """Two status fields in two vocabularies would be free to disagree."""
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))
    assert "status" not in envelope["data"]


def test_validate_plan_exits_nonzero_when_checks_fail(capsys, tmp_path):
    plan = Plan(
        title="Test",
        request=TripRequest(title="Test", track="t.gpx", default_start_time=time(9, 0)),
        days=[DayPlan(day=1, start_km=0, end_km=60, distance_km=60)],
    )
    path = tmp_path / "plan.json"
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_CHECKS_FAILED
    assert envelope["status"] == "error"
    assert _issue(envelope, "explicit_start_times")["severity"] == "error"


def test_validate_plan_reads_the_runs_worker_results(capsys, tmp_path):
    """The one check wanting a run artifact gets it from the cli, not from the package."""
    run = _researched_run(capsys, tmp_path)
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path), "--run", run)

    assert len(envelope["data"]["worker_results"]) == 2
    check = next(
        entry
        for entry in envelope["data"]["checks"]
        if entry["check"] == "worker_findings_reach_the_plan"
    )
    assert check["outcome"] == "pass"


def test_validate_plan_without_worker_results_says_so_rather_than_passing(capsys, tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))

    assert envelope["data"]["worker_results"] is None
    issue = _issue(envelope, "worker_findings_reach_the_plan")
    assert issue["severity"] == "warning"
    assert "unverifiable" in issue["message"]


def test_validate_plan_reports_a_dropped_worker_finding(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[
                Source(id="s1", title="Operator's own site", tier="official"),
                Source(id="s9", title="Undated blog", tier="editorial", status="conflicting"),
            ],
            retrievals_spent=4,
        ),
    )
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path), "--run", run)

    issue = _issue(envelope, "worker_findings_reach_the_plan")
    assert issue["detail"]["conflicting_sources_absent"][0]["source_id"] == "s9"


def test_a_research_plan_no_result_answers_fails_naming_each_topic(capsys, tmp_path):
    """D-71: less evidence must not give a cleaner verdict."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())

    check = _research_check(capsys, tmp_path, run)

    assert check["outcome"] == "fail"
    assert [topic["worker"] for topic in check["detail"]["unanswered"]] == [
        "research-sights",
        "research-services",
    ]


def test_every_kind_of_answer_passes_the_research_check(capsys, tmp_path):
    """A result, an empty result of a worker that searched, and a topic not delegated (D-70).

    A result recording only that no worker returned is none of them (D-71).
    """
    run = _researched_run(capsys, tmp_path)
    assert _research_check(capsys, tmp_path, run)["outcome"] == "pass"

    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    assert _research_check(capsys, tmp_path, run)["outcome"] == "fail"
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(failed_research=[{"what": "The worker returned no result."}]),
        name="failure.json",
    )
    assert _research_check(capsys, tmp_path, run)["outcome"] == "fail"
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            uncertainties=["Nothing on the castle could be confirmed."], retrievals_spent=3
        ),
        name="empty.json",
    )
    assert _research_check(capsys, tmp_path, run)["outcome"] == "pass"


def test_without_a_run_the_research_check_is_unverifiable(capsys, tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _, envelope = _run(capsys, "validate-plan", str(path))

    check = next(c for c in envelope["data"]["checks"] if c["check"] == "research_answered")
    assert (check["outcome"], check["detail"]) == ("warn", {"unanswered": None})


def test_validate_plan_reports_an_unreadable_worker_result_as_an_input_error(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)
    saved = open_run(run).documents("worker-result")[0]["path"]
    (Path(run) / saved).unlink()
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path), "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert envelope["issues"][0]["code"] == "worker_result_unreadable"


@pytest.mark.parametrize(
    "argv",
    [
        ("merge-research", "--result", "worker.json"),
        ("validate-plan", "plan.json", "--worker-result", "worker.json"),
    ],
)
def test_no_command_but_save_worker_result_takes_a_result_by_path(capsys, tmp_path, argv):
    """D-17: a result passed by path would be a copy from anywhere, past the boundary."""
    run = _new_run(capsys, tmp_path)

    code, envelope = _run_exiting(capsys, *argv, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_validate_plan_reports_a_malformed_plan_as_an_input_error(capsys, tmp_path):
    """A plan that will not parse is a bad call, not a failed check."""
    path = tmp_path / "plan.json"
    path.write_text('{"title": "incomplete"}', encoding="utf-8")

    code, envelope = _run(capsys, "validate-plan", str(path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    assert "request" in envelope["message"]


def test_validate_plan_missing_file_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(capsys, "validate-plan", str(tmp_path / "absent.json"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_a_draft_in_workers_is_not_a_research_plan(capsys, tmp_path):
    """Recorded runs: an agent's research-plan-draft.json was counted as a version."""
    run = _discovery_run(capsys, tmp_path)
    _write(Path(run) / "workers" / "research-plan-draft.json", _research_plan())

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert envelope["data"]["version"] == 1
    assert Path(envelope["data"]["path"]).name == "research-plan-001.json"


def test_save_plan_writes_the_first_version(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _record_request(run, str(plan_path))
    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert code == EXIT_OK
    assert envelope["data"]["version"] == 1
    assert envelope["data"]["previous_versions"] == []
    assert Path(envelope["data"]["path"]).is_file()
    assert Path(envelope["data"]["path"]).name == "plan-v1.json"


def test_save_plan_assigns_the_next_version_rather_than_overwriting(capsys, tmp_path):
    """A revision never replaces the plan it revises (R-06)."""
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _record_request(run, str(plan_path))
    _run(capsys, "save-plan", str(plan_path), "--run", run)
    plan_path.write_text(
        _sound_plan().model_copy(update={"assumptions": ["revised"]}).model_dump_json(indent=2),
        encoding="utf-8",
    )
    _, second = _run(capsys, "save-plan", str(plan_path), "--run", run)

    assert second["data"]["version"] == 2
    assert second["data"]["previous_versions"] == [1]
    assert (Path(run) / "plans" / "plan-v1.json").is_file()
    assert (Path(run) / "plans" / "plan-v2.json").is_file()


def test_save_plan_says_when_it_assigned_a_different_version(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan = _sound_plan().model_copy(update={"version": 7})
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    _record_request(run, str(plan_path))
    _, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert envelope["status"] == "ok"
    issue = _issue(envelope, "plan_version_assigned")
    assert issue["detail"] == {"submitted": 7, "assigned": 1}
    assert envelope["data"]["version"] == 1


def test_save_plan_rejects_an_unknown_field(capsys, tmp_path):
    """The template is enforced where the plan is written, not only when checked."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    plan["max_distance_km"] = 90.0
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    _record_request(run, str(plan_path))
    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    assert not list((Path(run) / "plans").glob("plan-v*.json"))


def test_save_plan_warns_about_a_plan_with_no_days(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan = _sound_plan().model_copy(update={"days": []})
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    _record_request(run, str(plan_path))
    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "plan_has_no_days" in _issue_codes(envelope)


def test_a_checklist_item_naming_a_stop_its_day_does_not_hold_is_refused(capsys, tmp_path):
    """D-16: the report writes the stop's arrival beside the item, so the stop must be the day's."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    plan["verification_tasks"] = [
        "Check the forecast.",
        {"day": 1, "text": "Bring lights."},
        {"day": 1, "stop": "Nowhere Inn", "text": "Phone it."},
    ]
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    _record_request(run, str(plan_path))
    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "Nothing was saved" in envelope["message"]
    issue = _issue(envelope, "checklist_stop_unknown")
    assert issue["detail"] == {"index": 2, "day": 1, "stop": "Nowhere Inn", "stops": []}
    assert not list((Path(run) / "plans").glob("plan-v*.json"))


@pytest.mark.parametrize(
    ("stop", "shown"),
    [
        (
            {
                "name": "Olkusz",
                "kind": "attraction",
                "resolution": "position",
                "town": "Olkusz",
                "day_part": "after_ride",
                "at_km": 59.6,
                "minutes": 40,
            },
            "Sightseeing in Olkusz",
        ),
        (
            {
                "name": "5 min stop after the climb at km 40.1-42.2 on day 1",
                "candidate_id": candidate_id(
                    "mandatory_stops", "5 min stop after the climb at km 40.1-42.2 on day 1"
                ),
                "kind": "rest",
                "resolution": "position",
                "at_km": 42.2,
                "minutes": 5,
            },
            "Break at km 42.2",
        ),
    ],
    ids=["after-ride town", "climb break"],
)
def test_a_checklist_item_naming_a_stop_as_the_rider_sees_it_is_kept(capsys, tmp_path, stop, shown):
    """A position stop is shown by its purpose and town or km; the rider and the planner name it so."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    plan["days"][0]["stops"] = [stop]
    # A stop named by the rider's line answers that line of the request.
    plan["request"]["mandatory_stops"] = [stop["name"]] if stop.get("candidate_id") else []
    plan["verification_tasks"] = [{"day": 1, "stop": shown, "text": "Decide what to see."}]
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    _record_request(run, str(plan_path))
    _, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)

    assert "checklist_stop_unknown" not in _issue_codes(envelope), envelope["message"]


def test_save_plan_stamps_the_time_it_was_saved(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _record_request(run, str(plan_path))
    _, envelope = _run(capsys, "save-plan", str(plan_path), "--run", run)
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["created_at"] is not None
    assert saved["version"] == 1


def test_save_plan_records_the_call_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    _record_request(run, str(plan_path))
    _run(capsys, "save-plan", str(plan_path), "--run", run)
    events = (Path(run) / "events.jsonl").read_text(encoding="utf-8")
    assert "save-plan" in events


def test_save_plan_requires_a_run(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run_exiting(capsys, "save-plan", str(plan_path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}
    assert "--run" in envelope["message"]


def test_save_plan_rejects_a_directory_that_is_not_a_run(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    code, envelope = _run(capsys, "save-plan", str(plan_path), "--run", str(tmp_path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_a_research_plan_is_saved_with_its_quotas_and_its_cap(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert code == EXIT_OK
    data = envelope["data"]
    assert data["allocated"] == 17
    assert data["cap"] == 40
    assert "A-17" in data["cap_reason"]
    saved = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert Path(data["path"]).name == "research-plan-001.json"
    assert [topic["retrieval_quota"] for topic in saved["topics"]] == [12, 5]
    assert saved["version"] == 1
    assert saved["run_id"] == Path(run).name
    assert saved["created_at"]


def test_a_research_plan_carrying_a_declined_place_is_refused(capsys, tmp_path):
    """A decline is the request's and holds across plan versions (D-67)."""
    run = _discovery_run(capsys, tmp_path)
    _request_with_preferences(run, declined_places=["node/11"])

    code, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert code != EXIT_OK
    issue = _issue(envelope, "research_plan_declined_place")
    assert issue["detail"]["candidates"][0]["candidate_ref"] == "node/11"
    assert not list((Path(run) / "workers").glob("research-plan-*.json"))


def test_a_research_plan_echoes_the_riders_prose_verbatim(capsys, tmp_path):
    """One tool shows the prose, none matches it (D-62 amended)."""
    run = _discovery_run(capsys, tmp_path)
    _request_with_preferences(
        run,
        interests=["castles and nice viewpoints"],
        stop_preferences=["quick 5 min stops"],
        declined_places=["way/99"],
    )

    code, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert code == EXIT_OK
    echoed = envelope["data"]["preferences"]
    assert echoed["interests"] == ["castles and nice viewpoints"]
    assert echoed["stop_preferences"] == ["quick 5 min stops"]
    assert echoed["declined_places"] == ["way/99"]
    # The selection's request is v1; the preferences were recorded after it.
    assert echoed["request_record"] == "input/request-record-v2.json"


def test_the_cap_reports_what_it_leaves_unallocated(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    issue = _issue(envelope, "research_cap_headroom")
    assert issue["severity"] == "info"
    assert issue["detail"]["unallocated"] == 23
    assert issue["detail"]["quotas"] == {"sights": 12, "services": 5}


def test_quotas_over_the_cap_are_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["retrieval_quota"] = 36

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    assert "research_quota_over_cap" in _issue_codes(envelope)
    assert "Nothing was written" in envelope["message"]
    assert not list((Path(run) / "workers").glob("research-plan-*.json"))


def test_the_budget_fills_the_quotas_the_plan_leaves_out(capsys, tmp_path):
    """The planner states no figure: the budget is the source of both numbers."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    for topic in document["topics"]:
        del topic["retrieval_quota"]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK
    data = envelope["data"]
    assert "budget" not in data
    assert data["cap"] == 40
    assert data["allocated"] == 17
    saved = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert [topic["retrieval_quota"] for topic in saved["topics"]] == [12, 5]
    assert "A-17" in saved["cap_reason"]
    issue = _issue(envelope, "research_budget_applied")
    assert issue["severity"] == "info"
    assert issue["detail"]["filled"] == [
        "retrieval_cap",
        "sights.retrieval_quota",
        "services.retrieval_quota",
    ]
    assert issue["detail"]["stated_by_plan"] == []


def test_a_figure_the_plan_states_itself_overrides_the_budget_and_says_so(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan(retrieval_cap=30)
    del document["topics"][1]["retrieval_quota"]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK
    assert envelope["data"]["cap"] == 30
    detail = _issue(envelope, "research_budget_applied")["detail"]
    assert detail["stated_by_plan"] == ["retrieval_cap", "sights.retrieval_quota"]
    assert detail["filled"] == ["services.retrieval_quota"]


def test_a_topic_the_budget_has_no_quota_for_is_refused_rather_than_given_zero(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["worker"] = "research-weather"
    del document["topics"][0]["retrieval_quota"]
    del document["topics"][1]["retrieval_quota"]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_quota_unbudgeted")
    assert issue["severity"] == "error"
    assert issue["detail"]["topics"] == ["sights (research-weather)"]
    assert envelope["data"]["allocated"] is None
    assert "research_cap_headroom" not in _issue_codes(envelope)
    assert not list((Path(run) / "workers").glob("research-plan-*.json"))


def test_a_candidate_is_named_and_positioned_from_discovery(capsys, tmp_path):
    """The planner gives an OSM reference; the name comes off the places artifact."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][1]["candidates"] = [{"osm_type": "node", "osm_id": 33}]

    _, envelope = _save_research_plan(capsys, tmp_path, run, document)

    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    sight = saved["topics"][0]["candidates"][0]
    assert sight["name"] == "Zamek"
    assert sight["at_km"] == 12.0
    assert sight["categories"] == ["attraction"]
    assert sight["note"] == "the one detour"
    unnamed = saved["topics"][1]["candidates"][0]
    assert unnamed["name"] == "Drinking water (unnamed, OSM node/33)"


def test_a_caller_supplied_name_is_replaced_by_the_discovered_one(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["candidates"] = [
        {"osm_type": "node", "osm_id": 11, "name": "Zamek Ksiaz", "at_km": 9.0}
    ]

    _, envelope = _save_research_plan(capsys, tmp_path, run, document)

    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = saved["topics"][0]["candidates"][0]
    assert candidate["name"] == "Zamek"
    assert candidate["at_km"] == 12.0


def test_a_candidate_the_run_never_discovered_is_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["candidates"] = [{"osm_type": "node", "osm_id": 999}]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_candidate_not_discovered")
    assert issue["detail"]["candidates"] == ["sights: node/999"]
    assert not list((Path(run) / "workers").glob("research-plan-*.json"))


def test_two_topics_buying_one_claim_about_one_place_are_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][1]["candidates"] = [{"osm_type": "node", "osm_id": 11}]
    document["topics"][1]["claims"] = ["access"]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_claim_in_two_topics")
    assert issue["detail"]["pairs"][0]["topics"] == ["services", "sights"]
    assert issue["detail"]["pairs"][0]["osm_id"] == 11


def test_two_topics_may_research_one_place_for_different_claims(capsys, tmp_path):
    """A node that is both food and attraction raises two different questions."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][1]["candidates"] = [{"osm_type": "node", "osm_id": 11}]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK
    assert "research_claim_in_two_topics" not in _issue_codes(envelope)


def test_one_candidate_listed_twice_in_a_topic_is_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["candidates"] = [
        {"osm_type": "node", "osm_id": 11},
        {"osm_type": "node", "osm_id": 11},
    ]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    assert "research_candidate_listed_twice" in _issue_codes(envelope)


def test_one_worker_owning_two_topics_is_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][1]["worker"] = "research-sights"

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_topic_workers_not_distinct")
    assert issue["detail"]["workers"] == ["research-sights"]


def test_two_topics_of_one_name_are_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][1]["name"] = "sights"

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    assert "research_topic_names_not_distinct" in _issue_codes(envelope)


def test_a_candidate_outside_the_stated_span_is_a_warning(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan(to_km=20.0)

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    issue = _issue(envelope, "research_candidate_outside_span")
    assert issue["severity"] == "warning"
    assert issue["detail"]["candidates"][0]["osm_id"] == 22
    # A warning does not stop the plan being saved.
    assert Path(envelope["data"]["path"]).exists()


def test_a_topic_with_no_candidates_is_saved_as_not_delegated(capsys, tmp_path):
    """A recorded run sent a worker a brief with nothing in it (D-70)."""
    run = _discovery_run(capsys, tmp_path)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())

    assert code == EXIT_OK
    [entry] = envelope["data"]["not_delegated"]
    assert entry["worker"] == "research-services"
    assert "research-services" in envelope["message"]
    saved = WorkerResult.model_validate_json(Path(entry["path"]).read_text(encoding="utf-8"))
    assert Path(entry["path"]).name == "worker-result-research-services-001.json"
    assert saved.delegated is False
    assert saved.retrievals_spent == 0
    assert saved.candidates == [] and saved.failed_research == []
    assert "Food plentiful" in saved.budget_note
    assert "water:" in saved.budget_note  # the discovery figures, read from the pass


def test_a_topic_with_candidates_is_left_for_its_worker(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert envelope["data"]["not_delegated"] == []
    assert not list((Path(run) / "workers").glob("research-services-*.json"))


def test_a_second_research_plan_does_not_overwrite_the_first(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert Path(envelope["data"]["path"]).name == "research-plan-002.json"
    assert envelope["data"]["version"] == 2
    assert len(list((Path(run) / "workers").glob("research-plan-*.json"))) == 2


def test_a_research_plan_is_saved_with_each_topics_candidate_cap(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    caps = {topic["name"]: topic["candidate_cap"] for topic in envelope["data"]["topics"]}
    assert caps == {"sights": 24, "services": 10}  # max(2, 2 x ceil(quota / 1))


def test_more_candidates_than_retrievals_is_refused(capsys, tmp_path):
    """D-77: a candidate the quota cannot reach once is a ranking not yet done."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["retrieval_quota"] = 1
    document["topics"][0]["candidates"] = [
        {"osm_type": "node", "osm_id": 11},
        {"osm_type": "node", "osm_id": 22},
    ]
    document["topics"] = document["topics"][:1]

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_CHECKS_FAILED
    assert _issue(envelope, "research_candidates_over_quota")["detail"]["topics"] == [
        {"topic": "sights", "candidates": 2, "quota": 1}
    ]
    assert not open_run(run).documents("research-plan")


def test_a_research_plan_without_a_places_artifact_is_an_input_error(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert code == EXIT_INPUT_ERROR
    assert envelope["issues"][0]["code"] == "places_unreadable"


def test_a_topic_must_name_a_claim(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    document["topics"][0]["claims"] = []

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_INPUT_ERROR
    assert envelope["issues"][0]["code"] == "invalid_plan"
    assert "claims" in envelope["issues"][0]["message"]


def test_save_worker_result_reports_the_spend_per_candidate(capsys, tmp_path):
    """D-77: the topic's candidates, each with what was spent on it."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[
            Source(
                id="s1", title="Operator's own site", tier="official", candidate_refs=["node/11"]
            )
        ],
        failed_research=[FailedResearch(what="no hours page", candidate_refs=["node/11"])],
    )

    code, envelope = _save_result(capsys, tmp_path, run, result)

    assert code == EXIT_OK, envelope["issues"]
    (row,) = envelope["data"]["spend"]["per_candidate"]
    assert row["candidate_ref"] == "node/11"
    assert row["planned"] is True
    assert row["retrievals"] == 2


def test_a_record_naming_a_candidate_outside_the_brief_is_refused(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[Source(id="s1", title="Operator's own site", candidate_refs=["node/22"])],
    )

    code, envelope = _save_result(capsys, tmp_path, run, result)

    assert code == EXIT_CHECKS_FAILED
    assert _issue(envelope, "worker_candidate_ref_unknown")["detail"]["refs"] == ["node/22"]
    assert not open_run(run).documents("worker-result")


def test_a_figure_with_no_source_is_refused():
    """A duration nobody stated is not an estimate but an invention (§6)."""
    with pytest.raises(ValidationError):
        _researched(claims={"visit_minutes": {"status": "confirmed", "value": 45.0}})


def test_a_claim_confirmed_below_its_bar_is_saved_as_a_lead(capsys, tmp_path):
    """D-29: hours confirmed by a blog are a lead whatever the worker called them."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    hours = ClaimFinding(status="confirmed", source_ids=["s1"], value="9-17")

    code, envelope = _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-services",
            candidates=[_researched(osm_id=22, claims={"hours": hours})],
            sources=[Source(id="s1", title="A travel blog", tier="editorial")],
        ),
        name="services.json",
    )

    assert code == EXIT_OK
    repair = _issue(envelope, "worker_claim_below_bar")["detail"]["repairs"][0]
    assert (repair["field"], repair["now"]) == ("claims.hours.status", "lead")
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["candidates"][0]["claims"]["hours"]["status"] == "lead"
    assert "worker_claim_below_bar" in {r["code"] for r in saved["repairs"]}


def test_save_plan_refuses_a_run_with_no_request_record(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan_path = _write(tmp_path / "plan.json", json.loads(_sound_plan().model_dump_json()))

    code, envelope = _run(capsys, "save-plan", plan_path, "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"request_missing"}
    assert "save-request" in envelope["message"]


def test_save_plan_refuses_a_request_that_differs_from_the_record(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    _record_request(run, plan)
    plan["request"]["title"] = "Retyped"

    code, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"plan_request_mismatch"}
    assert _issue(envelope, "plan_request_mismatch")["detail"]["fields"] == ["title"]
    assert not (Path(run) / "plans" / "plan-v1.json").exists()


def test_save_plan_copies_the_request_and_the_sources_the_days_cite_from_the_run(capsys, tmp_path):
    """Recorded runs: every run copied both into the draft by hand."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    _record_request(run, plan)
    held = {"id": "s1", "title": "Regional tourism board", "tier": "official"}
    open_run(run).write_document("sources", [held], directory="places")
    del plan["request"]
    plan["sources"] = []
    plan["days"][0]["overnight"]["source_ids"] = ["s1", "nowhere"]

    code, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert code == EXIT_OK, envelope
    assert envelope["data"]["sources_filled"] == ["s1"]
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["request"] == json.loads(_sound_plan().model_dump_json())["request"]
    assert [source["id"] for source in saved["sources"]] == ["s1"]
    # An id the run does not hold is not made up: validate-plan still fails on it.
    _, checked = _run(capsys, "validate-plan", envelope["data"]["path"], "--run", run)
    checks = {check["check"]: check["outcome"] for check in checked["data"]["checks"]}
    assert checks["source_ids_resolve"] == "fail"


def test_save_plan_fills_a_prefetch_record_a_stop_cites(capsys, tmp_path):
    """Run 20261207T162340Z: the merge cited `prefetch-1-6`, copied in by hand twice."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    _record_request(run, plan)
    prefetch = Prefetch(
        ranking="places/ranking-v1.json",
        sources=[Source(id="prefetch-1-6", title="Pałac w Rudnicy", tier="crowd_sourced")],
        made=1,
        failed=0,
        elapsed_s=0.1,
    )
    open_run(run).write_document(PREFETCH, prefetch.model_dump(mode="json"), directory="workers")
    plan["sources"] = []
    plan["days"][0]["overnight"]["source_ids"] = ["prefetch-1-6"]

    _, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert envelope["data"]["sources_filled"] == ["prefetch-1-6"]


def test_save_plan_brings_in_a_conflicting_worker_source_no_stop_cites(capsys, tmp_path):
    """A recorded run: `sights-s3` was copied in by hand (D-28)."""
    run = _new_run(capsys, tmp_path)
    plan = json.loads(_sound_plan().model_dump_json())
    _record_request(run, plan)
    result = WorkerResult(
        worker="research-sights",
        task="sights",
        sources=[
            Source(id="sights-s3", title="A page that disagrees", status="conflicting"),
            Source(id="sights-s4", title="A page nobody cites", status="used"),
        ],
    )
    open_run(run).write_document(
        WORKER_RESULT,
        result.model_dump(mode="json"),
        directory="workers",
        discriminator=result.worker,
    )

    _, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert envelope["data"]["sources_filled"] == ["sights-s3"]


def test_a_saved_plan_names_its_candidates_and_validate_reads_them_back(
    capsys, tmp_path, single_day_gpx
):
    run, plan, castle = _resolved_run(capsys, tmp_path, single_day_gpx)
    plan["days"][0]["stops"] = [{"name": "Zamek Grodno", "at_km": 38.0, "candidate_id": castle}]

    code, saved = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)
    assert code == EXIT_OK
    row = open_run(run).latest_document("plan")
    assert row["derived_from"] == ["input/request-record-v1.json", "stops/stop-candidates-v1.json"]

    _, envelope = _run(capsys, "validate-plan", saved["data"]["path"], "--run", run)
    checks = {check["check"]: check["outcome"] for check in envelope["data"]["checks"]}
    assert checks["request_reaches_the_plan"] == "pass"
    assert checks["plan_inputs_are_current"] == "pass"


def test_validate_plan_fails_a_dropped_stop_and_warns_on_a_newer_request(
    capsys, tmp_path, single_day_gpx
):
    run, plan, _ = _resolved_run(capsys, tmp_path, single_day_gpx)
    _, saved = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)
    _record_request(run, plan, source="a correction")  # the rider corrected it since

    _, envelope = _run(capsys, "validate-plan", saved["data"]["path"], "--run", run)

    assert envelope["status"] == "error"
    dropped = _issue(envelope, "request_reaches_the_plan")
    assert dropped["detail"]["candidates_dropped"][0]["line"] == "Zamek Grodno"
    current = _issue(envelope, "plan_inputs_are_current")
    assert current["detail"]["superseded"] == [
        {
            "document": "input/request-record-v1.json",
            "superseded_by": "input/request-record-v2.json",
        }
    ]


def test_save_plan_refuses_candidates_resolved_against_another_request(
    capsys, tmp_path, single_day_gpx
):
    run, plan, _ = _resolved_run(capsys, tmp_path, single_day_gpx)
    _record_request(run, plan, source="a correction")  # v2; the candidates answer v1

    code, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"plan_inputs_disagree"}


def _sights_answered(capsys, tmp_path, run: str) -> None:
    """The sights topic of the run's newest plan answered by its worker."""
    result = _worker_result(
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[
            Source(
                id="s1", title="Operator's own site", tier="official", candidate_refs=["node/11"]
            )
        ],
    )
    code, envelope = _save_result(capsys, tmp_path, run, result)
    assert code == EXIT_OK, envelope["issues"]


def test_a_second_research_plan_gets_what_the_first_left_of_the_cap(capsys, tmp_path):
    """A recorded run: plan 2 got a fresh test cap, and the run spent 11 of 10."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())  # 17 of 40
    _sights_answered(capsys, tmp_path, run)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code == EXIT_OK
    assert envelope["data"]["cap"] == 40 - 17
    assert "earlier research plans allocated" in envelope["data"]["cap_reason"]


def test_a_topic_briefed_again_before_any_result_leaves_its_quota_to_the_cap(capsys, tmp_path):
    """Recorded runs: plan 1 was saved again as plan 2 before any worker ran, and
    plan 2's cap fell from 40 to 23 with nothing spent. Only services, briefed
    once and unanswered, may still be in flight, so only its 5 count."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())  # 17 of 40, none answered
    again = _second_pass()
    again["topics"][0]["candidates"].append({"osm_type": "node", "osm_id": 11})

    code, envelope = _save_research_plan(capsys, tmp_path, run, again)

    assert code == EXIT_OK
    assert envelope["data"]["cap"] == 40 - 5


def test_a_later_plan_adding_other_places_leaves_the_first_quota_counted(capsys, tmp_path):
    """D-71: a second sights plan of the day sharing no place adds to the day, so
    the first plan's sights brief stands and its 12 may still be spent."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())  # 17 of 40, none answered

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code == EXIT_OK
    assert envelope["data"]["cap"] == 40 - 17


def test_a_result_answers_its_own_plan_after_another_topic_was_planned(capsys, tmp_path):
    """A smoke run: sights delegated under plan 1, services planned as plan 2
    while the sights worker ran, and the sights result was checked against plan
    2 and refused; the planner saved plan 3 and edited the result (D-79a)."""
    run = _discovery_run(capsys, tmp_path)
    sights, services = _research_plan()["topics"]
    _save_research_plan(capsys, tmp_path, run, _research_plan(topics=[sights]))
    _save_research_plan(capsys, tmp_path, run, _research_plan(topics=[services]))

    _sights_answered(capsys, tmp_path, run)

    (row,) = open_run(run).documents("worker-result", discriminator="research-sights")
    assert "workers/research-plan-001.json" in row["derived_from"]


def test_a_topic_not_delegated_leaves_its_quota_to_the_cap(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _sights_answered(capsys, tmp_path, run)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code == EXIT_OK
    assert envelope["data"]["cap"] == 40 - 12


def test_a_second_plan_is_refused_when_the_first_used_the_whole_cap(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    first = _research_plan()
    first["topics"][0]["retrieval_quota"] = 35
    _save_research_plan(capsys, tmp_path, run, first)  # 40 of 40
    _sights_answered(capsys, tmp_path, run)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code != EXIT_OK
    assert _issue(envelope, "research_cap_exhausted")["severity"] == "error"
    assert not (Path(run) / "workers" / "research-plan-002.json").exists()


def test_a_budget_quota_is_cut_to_what_the_run_has_left(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    first = _research_plan()
    first["topics"][0]["retrieval_quota"] = 30
    _save_research_plan(capsys, tmp_path, run, first)  # 35 of 40
    _sights_answered(capsys, tmp_path, run)

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code == EXIT_OK
    assert envelope["data"]["topics"][0]["retrieval_quota"] == 5  # the budget's 12, cut
    assert _issue(envelope, "research_quota_cut_to_cap")["severity"] == "warning"


def test_a_research_plan_writes_the_worker_contract_into_the_run(capsys, tmp_path):
    """A recorded run: workers read models.py (90 KB) for an 8 KB contract."""
    run = _discovery_run(capsys, tmp_path)

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    contract = Path(envelope["data"]["worker_contract"])
    assert contract == Path(run) / "workers" / "contract" / "worker-result.schema.json"
    schema = json.loads(contract.read_text(encoding="utf-8"))
    assert schema == WorkerResult.model_json_schema()
    # What the tools fill is not the worker's to write.
    assert {"runtime_s", "elapsed_since_plan_s", "tokens"}.isdisjoint(schema["properties"])
    _, closed = _run(capsys, "close-run", "--run", run, "--status", "abandoned")
    assert "workers/contract/worker-result.schema.json" in closed["data"]["artifacts"]


def test_save_worker_result_stamps_the_plan_it_answers(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())

    # A worker's own figure is replaced, like the elapsed time.
    _, envelope = _save_result(
        capsys, tmp_path, run, _worker_result(research_plan_version=1), name="sights.json"
    )

    saved = WorkerResult.model_validate_json(
        Path(envelope["data"]["path"]).read_text(encoding="utf-8")
    )
    assert saved.research_plan_version == 2


def _two_day_run(capsys, tmp_path, single_day_gpx) -> str:
    """A run split over two days at km 32, one attraction on each, nothing ranked yet."""
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        65,
        {32: 1},
        extra=[
            _found("Zamek", 12.0, category="attraction", osm_id=11),
            _found("Wieza", 50.0, category="attraction", osm_id=44),
        ],
        pins={1: 32.0},
        days=2,
    )
    code, proposed = _run(capsys, "propose-stages", "--run", run)
    assert code == EXIT_OK, proposed
    draft = _write(
        tmp_path / "selection.json",
        {
            "variant_id": proposed["data"]["variants"][0]["variant_id"],
            "reason": "The pinned split.",
        },
    )
    code, selected = _run(capsys, "select-variant", draft, "--run", run)
    assert code == EXIT_OK, selected
    return run


def _sights_plan(day: int, osm_id: int) -> dict:
    span = {1: (0.0, 32.0), 2: (32.0, 65.0)}[day]
    return _research_plan(
        day=day,
        from_km=span[0],
        to_km=span[1],
        topics=[
            {
                "name": "sights",
                "worker": "research-sights",
                "depth": "deep",
                "claims": ["identity"],
                "candidates": [{"osm_type": "node", "osm_id": osm_id}],
            }
        ],
    )


def test_each_days_plan_reads_its_own_ranking_and_gets_its_own_cap(
    capsys, tmp_path, single_day_gpx
):
    """A recorded run: ranking day 2 made day 1's plan refused until day 1 was
    ranked again, and day 2's plans left day 1's last one nothing to spend."""
    run = _two_day_run(capsys, tmp_path, single_day_gpx)
    for day in ("1", "2"):
        code, ranked = _run(capsys, "rank-candidates", "--run", run, "--day", day)
        assert code == EXIT_OK, ranked

    for day, osm_id in ((1, 11), (2, 44)):
        code, envelope = _save_research_plan(capsys, tmp_path, run, _sights_plan(day, osm_id))

        assert code == EXIT_OK, envelope["issues"]
        assert envelope["data"]["cap"] == 40
        saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
        # Each day's rankings are their own series (D-44).
        assert saved["ranking"] == f"places/ranking-day-{day}-v1.json"


def test_a_plan_for_a_day_never_ranked_is_refused(capsys, tmp_path, single_day_gpx):
    run = _two_day_run(capsys, tmp_path, single_day_gpx)
    _run(capsys, "rank-candidates", "--run", run, "--day", "1")

    code, envelope = _save_research_plan(capsys, tmp_path, run, _sights_plan(2, 44))

    assert code == EXIT_CHECKS_FAILED
    assert "research_plan_without_ranking" in _issue_codes(envelope)


def _three_day_run(capsys, tmp_path, single_day_gpx) -> str:
    """A run split over three days at km 20 and 42, one attraction on each, nothing ranked."""
    run = _staged_run(
        capsys,
        tmp_path,
        single_day_gpx,
        65,
        {20: 1, 42: 1},
        extra=[
            _found("Zamek", 12.0, category="attraction", osm_id=11),
            _found("Kosciol", 30.0, category="attraction", osm_id=33),
            _found("Wieza", 50.0, category="attraction", osm_id=44),
        ],
        pins={1: 20.0, 2: 42.0},
        days=3,
    )
    code, proposed = _run(capsys, "propose-stages", "--run", run)
    assert code == EXIT_OK, proposed
    draft = _write(
        tmp_path / "selection.json",
        {"variant_id": proposed["data"]["variants"][0]["variant_id"], "reason": "Pinned."},
    )
    code, selected = _run(capsys, "select-variant", draft, "--run", run)
    assert code == EXIT_OK, selected
    return run


def test_one_call_ranks_three_days_each_its_own_ranking(capsys, tmp_path, single_day_gpx):
    """Four recorded runs ranked their days in bursts of one call per day (8, 6, 8
    and 9 calls); a repeated --day ranks them in one, each its own series (D-44)."""
    run = _three_day_run(capsys, tmp_path, single_day_gpx)

    code, ranked = _run(
        capsys, "rank-candidates", "--day", "3", "--day", "1", "--day", "2", "--run", run
    )

    assert code == EXIT_OK, ranked
    days = ranked["data"]["days"]
    assert [d["day"] for d in days] == [1, 2, 3]
    assert [Path(d["path"]).name for d in days] == [
        f"ranking-day-{day}-v1.json" for day in (1, 2, 3)
    ]
    sights = [next(t for t in d["topics"] if t["worker"] == "research-sights") for d in days]
    assert [[p["ref"] for p in t["places"]] for t in sights] == [
        ["node/11"],
        ["node/33"],
        ["node/44"],
    ]
    # Each day's row as one call per day writes it (D-44).
    rows = sorted(open_run(run).documents("ranking"), key=lambda row: row["parameters"]["day"])
    assert [row["parameters"]["day"] for row in rows] == [1, 2, 3]
    assert ranked["message"].startswith("Ranked day 1, ")

    # Again, unchanged: nothing written, each day said so.
    _, again = _run(capsys, "rank-candidates", "--day", "1", "--day", "2", "--run", run)
    assert [i["code"] for i in again["issues"]].count("revision_unchanged") == 2

    code, queried = _run(
        capsys, "query-ranking", "--day", "1", "--day", "2", "--day", "3", "--run", run
    )
    assert code == EXIT_OK, queried
    assert [d["day"] for d in queried["data"]["days"]] == [1, 2, 3]
    # The pass-by list beside each day's topics, as rank-candidates gives it.
    assert all("pass_by" in d and "pass_by_omitted" in d for d in queried["data"]["days"])

    code, named = _run(
        capsys,
        "query-ranking",
        "--day", "1", "--day", "3", "--name", "zamek", "--name", "WIEZA",
        "--run", run,
    )  # fmt: skip
    assert code == EXIT_OK, named
    found = [[p["ref"] for t in d["topics"] for p in t["places"]] for d in named["data"]["days"]]
    assert found == [["node/11"], ["node/44"]]
    assert named["data"]["filters"]["names"] == ["zamek", "WIEZA"]


def test_a_day_the_selection_lacks_refuses_the_whole_call(capsys, tmp_path, single_day_gpx):
    run = _three_day_run(capsys, tmp_path, single_day_gpx)

    _, ranked = _run(capsys, "rank-candidates", "--day", "1", "--day", "4", "--run", run)
    assert "ranking_day_not_selected" in _issue_codes(ranked)
    # Refused before any day was written.
    assert open_run(run).documents("ranking") == []

    _run(capsys, "rank-candidates", "--day", "1", "--run", run)
    _, queried = _run(capsys, "query-ranking", "--day", "1", "--day", "2", "--run", run)
    (missing,) = [i for i in queried["issues"] if i["code"] == "ranking_missing"]
    assert "--day 2" in missing["message"] and "--day 1" not in missing["message"]


def test_the_ranking_readers_read_their_own_days_whatever_was_ranked_since(
    capsys, tmp_path, single_day_gpx, offline_fetch
):
    """Review of 0.62.4: prefetch-references and query-ranking read the newest
    ranking of any day, so day 1's prefetch after day 2 was ranked read day 2's."""
    run = _two_day_run(capsys, tmp_path, single_day_gpx)
    for day in ("1", "2"):
        _run(capsys, "rank-candidates", "--run", run, "--day", day)

    for day, ref in (("1", "node/11"), ("2", "node/44")):
        code, envelope = _run(capsys, "query-ranking", "--day", day, "--run", run)
        assert code == EXIT_OK, envelope
        assert envelope["data"]["days"][0]["ranking_read"]["path"].endswith(
            f"/ranking-day-{day}-v1.json"
        )
        sights = next(
            t for t in envelope["data"]["days"][0]["topics"] if t["worker"] == "research-sights"
        )
        assert [e["ref"] for e in sights["places"]] == [ref]

        code, envelope = _run(capsys, "prefetch-references", "--day", day, "--run", run)
        assert code == EXIT_OK, envelope
        saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
        assert saved["ranking"] == f"places/ranking-day-{day}-v1.json"


def test_query_ranking_names_a_day_never_ranked(capsys, tmp_path, single_day_gpx):
    run = _two_day_run(capsys, tmp_path, single_day_gpx)
    _run(capsys, "rank-candidates", "--run", run, "--day", "1")

    code, envelope = _run(capsys, "query-ranking", "--day", "2", "--run", run)

    assert code != EXIT_OK
    assert "day 2" in envelope["issues"][0]["message"]


def test_query_research_reads_a_days_span(capsys, tmp_path, single_day_gpx):
    """D-109: one store for the trip, read by the day as the ranking reads a place's day."""
    run = _two_day_run(capsys, tmp_path, single_day_gpx)
    for day, osm_id, name, at_km in ((1, 11, "Zamek", 12.0), (2, 44, "Wieza", 50.0)):
        _run(capsys, "rank-candidates", "--run", run, "--day", str(day))
        code, envelope = _save_research_plan(capsys, tmp_path, run, _sights_plan(day, osm_id))
        assert code == EXIT_OK, envelope["issues"]
        found = Candidate(
            name=name,
            kind="attraction",
            osm_type="node",
            osm_id=osm_id,
            at_km=at_km,
            source_ids=["s1"],
            claims={"identity": ClaimFinding(status="confirmed", source_ids=["s1"], value=name)},
        )
        result = WorkerResult(
            worker="research-sights",
            task="sights",
            brief=f"workers/brief-research-sights-v{day}.json",
            candidates=[found],
            sources=[Source(id="s1", title=name, tier="official")],
        )
        code, envelope = _save_result(capsys, tmp_path, run, result, f"day-{day}.json")
        assert code == EXIT_OK, envelope["issues"]
    code, envelope = _run(capsys, "merge-research", "--run", run)
    assert code == EXIT_OK, envelope["issues"]

    for day, ref in (("1", "node/11"), ("2", "node/44")):
        code, envelope = _run(capsys, "query-research", "--day", day, "--run", run)

        assert code == EXIT_OK, envelope
        assert [c["ref"] for c in envelope["data"]["candidates"]] == [ref]
