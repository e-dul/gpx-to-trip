"""Tests for save-research-plan, save-worker-result, save-plan, validate-plan, export-days."""

from __future__ import annotations

import json
from datetime import time
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _events,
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
    _write,
)
from helpers.paths import REPO_ROOT
from pydantic import ValidationError

from gpx_to_trip import research
from gpx_to_trip.models import (
    DEFAULT_RETRIEVAL_CAP,
    TEST_RETRIEVAL_CAP,
    TEST_WORKER_QUOTAS,
    Candidate,
    ClaimFinding,
    DayPlan,
    FailedResearch,
    MergedCandidates,
    Plan,
    RequestRecord,
    RiderPreferences,
    Source,
    TripRequest,
    WorkerResult,
    candidate_id,
)
from gpx_to_trip.report import REQUIRED_NOTICE
from gpx_to_trip.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK
from gpx_to_trip.runs import document_read, open_run

# --- export-days -------------------------------------------------------------


def test_export_days_writes_one_file_per_day_inside_the_run(capsys, tmp_path, multi_day_gpx):
    """The destination is <run>/exports/, which is what that directory is for."""
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "60,120",
        "--run",
        run,
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert len(envelope["data"]["days"]) == 3
    assert sorted(p.name for p in (Path(run) / "exports").glob("*.gpx")) == [
        "day-1-001.gpx",
        "day-2-001.gpx",
        "day-3-001.gpx",
    ]
    assert "3 day files" in envelope["message"]
    # Which of the two sources the boundaries came from, said out loud.
    assert envelope["data"]["boundaries_from"] == "the --boundaries-km given"
    assert "boundaries from the --boundaries-km given" in envelope["message"]


def test_export_days_takes_the_boundaries_from_the_runs_plan(capsys, tmp_path, multi_day_gpx):
    """D8: the days were decided in the plan; retyping them is how the two disagree."""
    run = _new_run(capsys, tmp_path)
    plan = _write(
        tmp_path / "plan.json",
        Plan(
            title="Three days",
            request=TripRequest(title="Three days", track="t.gpx", default_start_time=time(9, 0)),
            days=[
                DayPlan(day=1, start_km=0.0, end_km=60.0, distance_km=60.0, start_time=time(9, 0)),
                DayPlan(
                    day=2, start_km=60.0, end_km=120.0, distance_km=60.0, start_time=time(9, 0)
                ),
                DayPlan(
                    day=3, start_km=120.0, end_km=168.0, distance_km=48.0, start_time=time(9, 0)
                ),
            ],
        ).model_dump(mode="json"),
    )
    _record_request(run, plan)
    _run(capsys, "save-plan", plan, "--run", run)

    _, envelope = _run(capsys, "export-days", str(multi_day_gpx), "--run", run)

    assert [day["requested_end_km"] for day in envelope["data"]["days"]][:2] == [60.0, 120.0]
    assert envelope["data"]["boundaries_from"] == (
        "the run's current plan version, plans/plan-v1.json"
    )
    assert envelope["data"]["plan"] == "plans/plan-v1.json"
    # A second export does not overwrite the files the plan was handed over with.
    _, again = _run(capsys, "export-days", str(multi_day_gpx), "--run", run)
    assert again["data"]["export"] == 2
    assert (Path(run) / "exports" / "day-1-001.gpx").is_file()
    assert (Path(run) / "exports" / "day-1-002.gpx").is_file()


def test_export_days_without_a_plan_or_boundaries_is_refused(capsys, tmp_path, multi_day_gpx):
    """Neither source: an export cannot invent where the days end."""
    run = _new_run(capsys, tmp_path)

    code, envelope = _run(capsys, "export-days", str(multi_day_gpx), "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"boundaries_unknown"}


def test_exported_days_sum_to_the_track_length(capsys, tmp_path, multi_day_gpx):
    run = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "60,120",
        "--run",
        run,
    )
    data = envelope["data"]
    total = sum(day["exported_distance_km"] for day in data["days"])
    assert total == pytest.approx(data["track_length_km"], rel=0.001)


def test_export_days_rejects_a_boundary_past_the_track(capsys, tmp_path, single_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(single_day_gpx),
        "--boundaries-km",
        "5000",
        "--run",
        _new_run(capsys, tmp_path),
    )
    assert code == EXIT_INPUT_ERROR
    assert "past the track length" in envelope["message"]


def test_export_days_rejects_unsorted_boundaries(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "120,60",
        "--run",
        _new_run(capsys, tmp_path),
    )
    assert code == EXIT_INPUT_ERROR
    assert "strictly increasing" in envelope["message"]


def test_export_days_rejects_nonnumeric_boundaries(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "export-days",
        str(multi_day_gpx),
        "--boundaries-km",
        "sixty",
        "--run",
        _new_run(capsys, tmp_path),
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


def test_export_days_reports_an_unwritable_target_as_json(capsys, tmp_path, single_day_gpx):
    """An I/O failure must not escape as a traceback and print no JSON."""
    run = _new_run(capsys, tmp_path)
    exports = Path(run) / "exports"
    exports.chmod(0o500)
    try:
        code, envelope = _run(
            capsys,
            "export-days",
            str(single_day_gpx),
            "--boundaries-km",
            "10",
            "--run",
            run,
        )
        assert code == EXIT_INPUT_ERROR
        assert _issue_codes(envelope) == {"io_error"}
    finally:
        exports.chmod(0o700)


# --- save-report and the manifest's mapping ----------------------------------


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


def test_the_report_is_versioned_and_names_the_plan_it_is_about(capsys, tmp_path):
    """D-16: the tool writes the template and the structure, the agent the prose."""
    run = _new_run(capsys, tmp_path)
    three_day = _three_day_plan(tmp_path)
    _record_request(run, three_day)
    _run(capsys, "save-plan", three_day, "--run", run)

    code, envelope = _run(capsys, "save-report", "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["version"] == 1
    assert envelope["data"]["plan"] == "plans/plan-v1.json"
    assert envelope["data"]["plan_version"] == 1
    written = (Path(run) / "report-v1.md").read_text(encoding="utf-8")
    assert "Plan version: 1 (`plans/plan-v1.json`)" in written
    assert REQUIRED_NOTICE.splitlines()[0] in written
    assert written.count("TO WRITE") == envelope["data"]["markers"]
    # The plan's sections are written from it: only the prose no document
    # holds is left, two markers, each asking for it.
    assert envelope["data"]["markers"] == 2
    assert "### Day 1" in written and "### Day 2" in written
    assert "never retype or recompute" in written
    assert "Map data © OpenStreetMap contributors" in written
    body = written.split("## Notice", 1)[1]
    assert "docs/" not in body and "plans/" not in body
    # A second report is a revision, and says what it supersedes.
    _, second = _run(capsys, "save-report", "--run", run)
    assert second["data"]["version"] == 2
    assert (Path(run) / "report-v1.md").is_file()
    rows = [
        row
        for row in json.loads((Path(run) / "manifest.json").read_text(encoding="utf-8"))[
            "documents"
        ]
        if row["kind"] == "report"
    ]
    assert rows[1]["supersedes"] == "report-v1.md"
    assert rows[1]["derived_from"] == ["plans/plan-v1.json"]


def _validated_run(capsys, tmp_path) -> tuple[str, dict]:
    run = _new_run(capsys, tmp_path)
    three_day = _three_day_plan(tmp_path)
    _record_request(run, three_day)
    _run(capsys, "save-plan", three_day, "--run", run)
    _, envelope = _run(capsys, "validate-plan", f"{run}/plans/plan-v1.json", "--run", run)
    return run, envelope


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
    row = next(
        row
        for row in json.loads((Path(run) / "manifest.json").read_text("utf-8"))["documents"]
        if row["kind"] == "validation"
    )
    assert row["derived_from"] == ["plans/plan-v1.json"]


def test_a_report_on_a_validated_plan_names_its_verdict(capsys, tmp_path):
    run, envelope = _validated_run(capsys, tmp_path)
    assert envelope["status"] != "error", envelope["issues"]

    _, report = _run(capsys, "save-report", "--run", run)

    assert "report_plan_unvalidated" not in _issue_codes(report)
    assert report["data"]["validation"]["path"] == "validation/validation-001.json"
    row = next(
        row
        for row in json.loads((Path(run) / "manifest.json").read_text("utf-8"))["documents"]
        if row["kind"] == "report"
    )
    assert row["derived_from"] == ["plans/plan-v1.json", "validation/validation-001.json"]


def test_a_report_on_a_plan_never_validated_says_so(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    three_day = _three_day_plan(tmp_path)
    _record_request(run, three_day)
    _run(capsys, "save-plan", three_day, "--run", run)

    code, report = _run(capsys, "save-report", "--run", run)

    # Reported, not refused: an unvalidated report still serves the rider.
    assert code == EXIT_OK
    issue = _issue(report, "report_plan_unvalidated")
    assert issue["severity"] == "warning"
    assert issue["detail"] == {"plan": "plans/plan-v1.json", "validation": None}
    assert report["data"]["validation"] is None


def test_a_verdict_on_an_earlier_version_does_not_cover_the_newest(capsys, tmp_path):
    run, _ = _validated_run(capsys, tmp_path)
    _run(capsys, "save-plan", _three_day_plan(tmp_path), "--run", run)

    _, report = _run(capsys, "save-report", "--run", run)

    assert report["data"]["plan"] == "plans/plan-v2.json"
    assert _issue(report, "report_plan_unvalidated")["detail"]["validation"] is None


def test_a_failed_verdict_does_not_cover_the_plan(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    three_day = _three_day_plan(tmp_path)
    _record_request(run, three_day)
    _run(capsys, "save-plan", three_day, "--run", run)
    recorded = Path(run) / "validation" / "validation-001.json"
    _run(capsys, "validate-plan", f"{run}/plans/plan-v1.json", "--run", run)
    verdict = json.loads(recorded.read_text("utf-8"))
    recorded.write_text(json.dumps({**verdict, "status": "fail"}), encoding="utf-8")

    _, report = _run(capsys, "save-report", "--run", run)

    issue = _issue(report, "report_plan_unvalidated")
    assert issue["detail"]["validation"] == {
        "path": "validation/validation-001.json",
        "status": "fail",
    }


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


# --- validate-plan -----------------------------------------------------------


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


def _research_check(capsys, tmp_path, run: str) -> dict:
    path = tmp_path / "plan.json"
    path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")
    _, envelope = _run(capsys, "validate-plan", str(path), "--run", run)
    return next(c for c in envelope["data"]["checks"] if c["check"] == "research_answered")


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
    """A result, an empty result saying why, and a topic not delegated (D-70)."""
    run = _researched_run(capsys, tmp_path)
    assert _research_check(capsys, tmp_path, run)["outcome"] == "pass"

    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    assert _research_check(capsys, tmp_path, run)["outcome"] == "fail"
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(uncertainties=["Nothing on the castle could be confirmed."]),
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


# --- merge-research ----------------------------------------------------------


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


def test_merge_research_joins_two_results_on_the_osm_reference(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    data = envelope["data"]
    assert data["candidates"] == 2
    assert data["findings"] == 2
    merged = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert [candidate["osm_id"] for candidate in merged["candidates"]] == [11, 22]
    assert merged["run_id"] == Path(run).name
    assert Path(data["path"]).name == "merged-candidates-v1.json"


def test_every_research_document_has_a_manifest_row_naming_what_it_came_from(capsys, tmp_path):
    """D-45: result -> plan -> places is read off the rows."""
    run = _researched_run(capsys, tmp_path)
    _run(capsys, "merge-research", "--run", run)
    opened = open_run(run)

    (plan,) = opened.documents(research.RESEARCH_PLAN)
    results = opened.documents(research.WORKER_RESULT)
    (merged,) = opened.documents(research.MERGED_CANDIDATES)

    places = opened.latest_document("places")["path"]
    assert places in plan["derived_from"]
    assert {row["discriminator"] for row in results} == {"research-sights", "research-services"}
    assert all(plan["path"] in row["derived_from"] for row in results)
    assert merged["numbering"] == "version"
    assert {row["path"] for row in results} | {plan["path"], places} <= set(merged["derived_from"])


def test_a_draft_in_workers_is_not_a_research_plan(capsys, tmp_path):
    """Recorded runs: an agent's research-plan-draft.json was counted as a version."""
    run = _discovery_run(capsys, tmp_path)
    _write(Path(run) / "workers" / "research-plan-draft.json", _research_plan())

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert envelope["data"]["version"] == 1
    assert Path(envelope["data"]["path"]).name == "research-plan-001.json"


def _researched_at(path: Path) -> research.Researched:
    return research.researched(MergedCandidates.model_validate_json(path.read_text("utf-8")))


def test_the_merged_file_is_what_a_weight_reads_research_from(capsys, tmp_path):
    """Task 3's join: the references a candidate weight counts (D-32, D-37)."""
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    path = Path(envelope["data"]["path"])
    assert document_read(open_run(run), research.MERGED_CANDIDATES).path == path
    weighed = _researched_at(path)
    assert weighed.references == frozenset({("node", 11), ("node", 22)})
    assert weighed.without_a_source == []
    assert weighed.to_dict(path)["counted"] == ["node/11", "node/22"]


def test_a_finding_citing_no_source_is_not_counted_as_research(capsys, tmp_path):
    """A claim with no record behind it established nothing checkable (D-17)."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched(name="Zamek Ksiaz", source_ids=[], notes="Looks closed.")],
            sources=[],
        ),
        name="sights.json",
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    weighed = _researched_at(Path(envelope["data"]["path"]))
    assert weighed.references == frozenset()
    assert weighed.without_a_source == ["Zamek"]


def test_a_merged_candidate_is_named_by_discovery_not_by_the_worker(capsys, tmp_path):
    """The worker's spelling stays on its finding and never names a stop."""
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    sight = merged["candidates"][0]
    assert sight["name"] == "Zamek"
    assert sight["name_from"] == "discovery"
    assert sight["at_km"] == 12.0
    assert sight["categories"] == ["attraction"]
    assert sight["findings"][0]["name_as_returned"] == "Zamek Ksiaz"


def test_a_finding_carries_the_claims_its_topic_was_given(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    finding = merged["candidates"][0]["findings"][0]
    assert finding["topic"] == "sights"
    assert finding["asked"] == ["identity", "access"]
    assert merged["research_plan"].endswith("research-plan-001.json")


def test_two_workers_on_one_place_become_one_candidate_citing_both(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    for worker, source in (("research-sights", "s1"), ("research-services", "s2")):
        _save_result(
            capsys,
            tmp_path,
            run,
            _worker_result(
                worker=worker,
                task=f"{worker}'s brief",
                candidates=[_researched(source_ids=[source])],
                sources=[Source(id=source, title=f"{worker}'s source", tier="official")],
            ),
            name=f"{worker}.json",
        )

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == 1
    assert envelope["data"]["researched_by_two_topics"] == 1
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = merged["candidates"][0]
    # Both cited, in the order the results were read.
    assert sorted(candidate["source_ids"]) == ["s1", "s2"]
    assert sorted(finding["topic"] for finding in candidate["findings"]) == [
        "services",
        "sights",
    ]
    assert "merged_candidate_researched_twice" in _issue_codes(envelope)


def test_an_unpositioned_candidate_keeps_the_workers_name_and_is_reported(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[Candidate(name="Museum the operator mentions", source_ids=["s1"])],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    assert envelope["data"]["unpositioned"] == 1
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = merged["candidates"][0]
    assert candidate["name_from"] == "worker"
    assert candidate["at_km"] is None
    assert _issue(envelope, "merged_candidate_unpositioned")["severity"] == "warning"


def test_merging_without_a_research_plan_says_the_claims_are_unknown(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    assert "merged_without_research_plan" in _issue_codes(envelope)
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert merged["candidates"][0]["findings"][0]["asked"] == []


def test_a_worker_owning_no_topic_is_reported(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(capsys, tmp_path, run, _worker_result(), name="sights.json")
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-elsewhere",
            task="Something nobody planned",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    issue = _issue(envelope, "merged_worker_without_topic")
    assert issue["detail"]["workers"] == ["research-elsewhere"]


def test_the_merge_reports_what_each_topic_spent_against_its_quota(capsys, tmp_path):
    """Neither worker borrowing from the other is two figures, not a sentence."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
            retrievals_spent=10,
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
            failed_research=[FailedResearch(what="The shop has no page of its own.")],
            retrievals_spent=3,
        ),
        name="services.json",
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    spend = {row["worker"]: row for row in envelope["data"]["spend"]}
    assert spend["research-sights"]["spent"] == 10
    assert spend["research-sights"]["quota"] == 12
    assert spend["research-services"]["spent"] == 3
    assert spend["research-services"]["quota"] == 5
    assert "research_cap_reached" not in _issue_codes(envelope)


def test_reaching_the_cap_is_reported_as_a_declared_limit(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    document = _plan_without_services_candidates()
    document["retrieval_cap"] = 12
    document["topics"][0]["retrieval_quota"] = 7
    _save_research_plan(capsys, tmp_path, run, document)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="Sights worth the detour",
            candidates=[_researched()],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
            retrievals_spent=12,
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    issue = _issue(envelope, "research_cap_reached")
    assert issue["severity"] == "warning"
    assert issue["detail"]["spent"] == 12
    assert issue["detail"]["cap"] == 12
    assert "stays a lead" in issue["message"]


def test_an_unreported_spend_leaves_the_runs_cost_unknown(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    issue = _issue(envelope, "research_spend_partly_unreported")
    assert issue["detail"]["workers"] == ["research-services", "research-sights"]
    assert "research_cap_reached" not in _issue_codes(envelope)


def test_merge_research_with_no_results_is_an_input_error(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert envelope["issues"][0]["code"] == "no_worker_results"


def test_merge_research_does_not_merge_its_own_artifacts(capsys, tmp_path):
    """The research plan and an earlier merged list are not worker results."""
    run = _researched_run(capsys, tmp_path)
    _run(capsys, "merge-research", "--run", run)

    _, envelope = _run(capsys, "merge-research", "--run", run)

    assert len(envelope["data"]["results"]) == 2
    assert envelope["data"]["version"] == 2
    assert Path(envelope["data"]["path"]).name == "merged-candidates-v2.json"


def test_merge_research_records_the_call_in_the_run(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    _run(capsys, "merge-research", "--run", run)

    assert "merge-research" in (Path(run) / "events.jsonl").read_text(encoding="utf-8")


# --- save-plan ---------------------------------------------------------------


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


# --- save-research-plan ------------------------------------------------------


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
    assert data["budget"] == "default"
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


def test_the_test_budget_lowers_the_cap_and_every_quota_from_one_flag(capsys, tmp_path):
    """One flag is the whole knob: a development run reaches the end of the step."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan()
    for topic in document["topics"]:
        del topic["retrieval_quota"]
    path = _write(tmp_path / "research-plan.json", document)

    code, envelope = _run(capsys, "save-research-plan", path, "--run", run, "--budget", "test")

    assert code == EXIT_OK
    data = envelope["data"]
    assert data["budget"] == "test"
    # The figures are the budget's, read from it rather than restated: what
    # this test pins is that one flag replaces every one of them.
    assert data["cap"] == TEST_RETRIEVAL_CAP
    assert data["cap"] < DEFAULT_RETRIEVAL_CAP
    assert data["allocated"] == sum(TEST_WORKER_QUOTAS.values())
    assert data["cap_reason"].startswith("The test budget")
    saved = json.loads(Path(data["path"]).read_text(encoding="utf-8"))
    assert [topic["retrieval_quota"] for topic in saved["topics"]] == [
        TEST_WORKER_QUOTAS["research-sights"],
        TEST_WORKER_QUOTAS["research-services"],
    ]
    assert "test" in envelope["message"]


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


def _plan_without_services_candidates() -> dict:
    document = _research_plan(notes="Food plentiful along the route; no service is a dependency.")
    document["topics"][1]["candidates"] = []
    return document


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


def test_a_not_delegated_outcome_merges_beside_a_worker_s_result(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
        retrievals_spent=3,
    )
    _run(capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope["message"]
    assert "2 worker results" in envelope["message"]


def test_a_topic_with_candidates_is_left_for_its_worker(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _, envelope = _save_research_plan(capsys, tmp_path, run, _research_plan())

    assert envelope["data"]["not_delegated"] == []
    assert not list((Path(run) / "workers").glob("research-services-*.json"))


def test_a_worker_cannot_claim_it_was_not_delegated(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(delegated=False, retrievals_spent=0)

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code != EXIT_OK
    assert "worker_result_claims_not_delegated" in [i["code"] for i in envelope["issues"]]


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


def test_the_research_plan_call_is_recorded_in_the_event_log(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)

    _save_research_plan(capsys, tmp_path, run, _research_plan())

    commands = [event.get("command") for event in _events(run)]
    assert "save-research-plan" in commands


# --- save-worker-result ------------------------------------------------------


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


def _write_payload(tmp_path: Path, payload: dict) -> Path:
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _write_result(tmp_path, result: WorkerResult):
    path = tmp_path / "worker.json"
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return path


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


def test_save_worker_result_writes_it_into_the_run(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["data"]["candidates"] == 1
    assert envelope["data"]["sources"] == 1
    assert Path(envelope["data"]["path"]).is_file()
    assert Path(envelope["data"]["path"]).name == "worker-result-research-sights-001.json"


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


def test_a_candidate_naming_a_place_the_run_never_discovered_is_refused(capsys, tmp_path):
    """Null is how a worker says discovery did not have a place; a wrong id is a fault."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(osm_id=999)],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "worker_candidate_not_discovered")
    assert issue["detail"]["references"] == ["node/999"]
    assert "never discovered" in envelope["message"]
    assert not list((Path(run) / "workers").glob("*.json"))


def test_a_position_without_an_osm_reference_is_refused(capsys, tmp_path):
    """The position would be a figure the run never measured."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[Candidate(name="Roadside chapel", at_km=18.0, source_ids=["s1"])],
        sources=[Source(id="s1", title="Parish site", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert "worker_candidate_positioned_without_identity" in _issue_codes(envelope)
    assert not list((Path(run) / "workers").glob("*.json"))


def test_a_candidate_discovery_never_positioned_is_saved_with_a_warning(capsys, tmp_path):
    """A worker may return something the discovery pass did not have."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[Candidate(name="Museum the operator mentions", source_ids=["s1"])],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    issue = _issue(envelope, "worker_candidate_unpositioned")
    assert issue["severity"] == "warning"
    assert Path(envelope["data"]["path"]).is_file()


def test_a_reference_is_refused_when_there_is_nothing_to_check_it_against(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched()],
        sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert "worker_candidate_unverifiable_reference" in _issue_codes(envelope)


def test_half_an_osm_reference_is_rejected_by_the_model(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload["candidates"] = [{"name": "Castle", "osm_type": "node"}]
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    code, envelope = _run(capsys, "save-worker-result", str(path), "--run", run)

    assert code == EXIT_INPUT_ERROR
    assert "osm_type and osm_id are given together" in envelope["issues"][0]["message"]


def test_save_worker_result_refuses_a_dangling_citation(capsys, tmp_path):
    """A citation pointing at nothing must not reach the run as evidence."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["missing"])],
        sources=[Source(id="s1", title="x")],
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_CHECKS_FAILED
    assert envelope["data"] is None
    assert _issue(envelope, "worker_source_ids_resolve")["severity"] == "error"
    assert not list((Path(run) / "workers").glob("*.json"))


def test_save_worker_result_warns_about_an_unsupported_candidate(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(candidates=[_researched(source_ids=[])])
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "worker_candidate_without_source" in _issue_codes(envelope)
    # Stored anyway: it is a record of what the worker said.
    assert Path(envelope["data"]["path"]).is_file()


def test_an_empty_result_is_saved_and_says_so(capsys, tmp_path):
    """Finding nothing is a legitimate outcome, and the run must record it."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        failed_research=[
            FailedResearch(what="No candidate list was supplied, so nothing could be researched.")
        ],
        uncertainties=["Whether any historic site is near the route is unknown."],
        retrievals_spent=0,
        budget_note="None of the budget was spent.",
    )
    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )
    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    found_nothing = _issue(envelope, "worker_found_nothing")
    assert found_nothing["severity"] == "info"
    assert "not evidence that nothing is there" in found_nothing["message"]
    assert envelope["data"]["failed_research"] == 1


def test_an_empty_result_that_explains_nothing_is_a_warning(capsys, tmp_path):
    """A silent empty result cannot be told from research that never ran."""
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "save-worker-result",
        str(_write_result(tmp_path, _worker_result())),
        "--run",
        run,
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "worker_silent_about_finding_nothing" in _issue_codes(envelope)


def test_a_result_is_checked_against_its_topics_quota(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[
            Source(
                id="s1", title="Operator's own site", tier="official", candidate_refs=["node/11"]
            )
        ],
        retrievals_spent=9,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["status"] == "ok"
    assert envelope["data"]["retrievals_spent"] == 9
    assert envelope["data"]["topic"] == "sights"
    assert envelope["data"]["retrieval_quota"] == 12


def test_a_worker_over_its_quota_is_saved_and_reported(capsys, tmp_path):
    """The retrievals are already spent; refusing would lose the record of them."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched()],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
        retrievals_spent=14,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    issue = _issue(envelope, "worker_over_its_quota")
    assert issue["severity"] == "warning"
    assert issue["detail"] == {
        "worker": "research-sights",
        "topic": "sights",
        "spent": 14,
        "quota": 12,
    }
    assert Path(envelope["data"]["path"]).is_file()


def test_an_unreported_spend_is_unknown_not_zero(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched()],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert "worker_spend_unreported" in _issue_codes(envelope)
    assert envelope["data"]["retrievals_spent"] is None


def test_save_worker_result_numbers_repeated_results(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write_result(
        tmp_path, _worker_result(failed_research=[FailedResearch(what="nothing found")])
    )

    _run(capsys, "save-worker-result", str(path), "--run", run)
    _, second = _run(capsys, "save-worker-result", str(path), "--run", run)

    assert Path(second["data"]["path"]).name == "worker-result-research-sights-002.json"
    assert (Path(run) / "workers" / "worker-result-research-sights-001.json").is_file()


def test_save_worker_result_rejects_an_unknown_field(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload["confidence"] = 0.9
    path = tmp_path / "worker.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    code, envelope = _run(capsys, "save-worker-result", str(path), "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}
    # A recorded run: the shared refusal called every input "the plan file".
    assert "plan file" not in envelope["issues"][0]["message"]


def test_save_worker_result_records_the_call_in_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write_result(
        tmp_path, _worker_result(failed_research=[FailedResearch(what="nothing found")])
    )
    _run(capsys, "save-worker-result", str(path), "--run", run)
    assert "save-worker-result" in (Path(run) / "events.jsonl").read_text(encoding="utf-8")


def test_save_worker_result_requires_a_run(capsys, tmp_path):
    path = _write_result(tmp_path, _worker_result(failed_research=[FailedResearch(what="x")]))
    code, envelope = _run_exiting(capsys, "save-worker-result", str(path))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


# --- a brief may hand over a discovery source id (D-41) ----------------------


def test_a_citation_resolves_against_the_run_s_own_discovery_register(capsys, tmp_path):
    """A recorded refusal: a brief handed over the discovery query's source id."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["osm-attraction-1", "s1"])],
        sources=[Source(id="s1", title="Operator's own site", tier="official")],
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert "worker_citation_resolved_from_the_run" in _issue_codes(envelope)
    assert envelope["data"]["carried_sources"] == ["osm-attraction-1"]


def test_the_carried_record_is_copied_into_the_saved_result(capsys, tmp_path):
    """Self-contained is what D-17 was written for, and the worker did not retype it."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["osm-attraction-1"])],
        failed_research=[FailedResearch(what="Nothing found for the fort")],
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    carried = next(source for source in saved["sources"] if source["id"] == "osm-attraction-1")
    # Verbatim from the register: this step does not rewrite another's record.
    assert carried["tier"] == "crowd_sourced"
    assert carried["title"] == "OpenStreetMap attraction data near the route"
    assert envelope["data"]["sources"] == 1


def test_a_worker_s_own_record_of_the_query_is_not_overwritten(capsys, tmp_path):
    """Its status is a statement about its own research, and it keeps it."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[_researched(source_ids=["osm-attraction-1"])],
        sources=[
            Source(
                id="osm-attraction-1",
                title="OpenStreetMap, handed over by the brief",
                tier="crowd_sourced",
                status="conflicting",
            )
        ],
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert [source["status"] for source in saved["sources"]] == ["conflicting"]
    assert envelope["data"]["carried_sources"] == []
    assert "worker_citation_resolved_from_the_run" not in _issue_codes(envelope)


def test_an_id_in_neither_the_result_nor_the_register_is_still_refused(capsys, tmp_path):
    """Resolving against the run widens where a citation may resolve, not whether."""
    run = _discovery_run(capsys, tmp_path)
    result = _worker_result(candidates=[_researched(source_ids=["osm-attraction-9"])])

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert envelope["data"] is None
    assert _issue(envelope, "worker_source_ids_resolve")["severity"] == "error"
    assert (
        "nor in this run's own discovery register"
        in _issue(envelope, "worker_source_ids_resolve")["message"]
    )


# --- what a visit costs in time ----------------------------------------------


def test_a_sourced_visit_time_reaches_the_merged_candidate(capsys, tmp_path):
    """P8: the worker's own figure has somewhere to live, with the source that gave it."""
    run = _discovery_run(capsys, tmp_path)
    minutes = ClaimFinding(status="confirmed", source_ids=["s1"], value=90.0)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            candidates=[
                _researched(
                    claims={"visit_minutes": minutes},
                    notes="The operator's own page says allow 90 minutes.",
                )
            ],
            sources=[Source(id="s1", title="Operator's own site", tier="official")],
        ),
    )

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    candidate = merged["candidates"][0]
    assert candidate["claims"]["visit_minutes"] == minutes.model_dump(mode="json")
    assert envelope["data"]["claims"] == {"visit_minutes": {"confirmed": 1}}
    assert candidate["findings"][0]["claims"]["visit_minutes"]["value"] == 90.0


def test_a_visit_time_nobody_established_says_so(capsys, tmp_path):
    """Looked and found no figure is an answer; it is not a visit of no length."""
    run = _discovery_run(capsys, tmp_path)
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            candidates=[
                _researched(
                    claims={"visit_minutes": ClaimFinding(status="not_found")},
                    notes="No source gives a duration.",
                )
            ],
            sources=[Source(id="s1", title="Municipal heritage register", tier="official")],
        ),
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    candidate = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))[
        "candidates"
    ][0]
    assert candidate["claims"]["visit_minutes"]["status"] == "not_found"
    assert candidate["claims"]["visit_minutes"]["value"] is None


def test_a_figure_with_no_source_is_refused():
    """A duration nobody stated is not an estimate but an invention (§6)."""
    with pytest.raises(ValidationError):
        _researched(claims={"visit_minutes": {"status": "confirmed", "value": 45.0}})


def test_two_workers_disagreeing_on_a_visit_time_contradict_it(capsys, tmp_path):
    """The merge does not pick between workers; each figure stays on its finding."""
    run = _discovery_run(capsys, tmp_path)
    for worker, minutes, name in (
        ("research-sights", 90.0, "sights.json"),
        ("research-services", 20.0, "services.json"),
    ):
        _save_result(
            capsys,
            tmp_path,
            run,
            _worker_result(
                worker=worker,
                candidates=[
                    _researched(
                        claims={
                            "visit_minutes": ClaimFinding(
                                status="confirmed", source_ids=["s1"], value=minutes
                            )
                        }
                    )
                ],
                sources=[Source(id="s1", title="Operator's own site", tier="official")],
            ),
            name=name,
        )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    candidate = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))[
        "candidates"
    ][0]
    assert candidate["claims"]["visit_minutes"] == {
        "status": "contradicted",
        "source_ids": ["s1"],
        "value": None,
    }
    assert envelope["data"]["claims"] == {"visit_minutes": {"contradicted": 1}}
    assert _issue(envelope, "merged_claim_contradicted")["detail"]["total"] == 1
    assert sorted(f["claims"]["visit_minutes"]["value"] for f in candidate["findings"]) == [
        20.0,
        90.0,
    ]


def test_a_claim_confirmed_below_its_bar_is_saved_and_reported(capsys, tmp_path):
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
    assert _issue(envelope, "worker_claim_below_bar")["detail"]["claims"][0]["claim"] == "hours"


def test_a_result_reports_its_cost(capsys, tmp_path):
    """P7: what a result cost is recorded, not only the quota it had."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[],
        failed_research=[FailedResearch(what="Nothing was found near the route.")],
        retrievals_spent=3,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["data"]["cost"] == {
        "retrievals_spent": 3,
        # No research plan in this run, so nothing bounds the duration.
        "elapsed_since_plan_s": None,
    }
    assert "worker_cost_unreported" not in _issue_codes(envelope)


@pytest.mark.parametrize("field", ["runtime_s", "tokens"])
def test_a_result_stating_a_retired_cost_field_is_refused(capsys, tmp_path, field):
    """A recorded run: a dispatcher's clock and the plan gap agreed within 3 s.

    So one duration stays, the tool's, and nothing fills tokens; neither is a
    field a worker can write.
    """
    run = _new_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload[field] = 1.0

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_payload(tmp_path, payload)), "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_plan"}


def test_the_run_bounds_the_duration_from_its_own_artifacts(capsys, tmp_path):
    """The gap between the brief and the result, from timestamps already in the run.

    An upper bound: it covers the briefs too, and with two workers in flight it
    covers the other one.
    """
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())
    result = _worker_result(
        worker="research-sights",
        task="Sights worth the detour",
        candidates=[_researched(claims=_SIGHTS_ANSWERED)],
        sources=[
            Source(
                id="s1", title="Operator's own site", tier="official", candidate_refs=["node/11"]
            )
        ],
        retrievals_spent=9,
    )

    code, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["data"]["cost"]["elapsed_since_plan_s"] == pytest.approx(0.0, abs=30.0)
    assert envelope["status"] == "ok"
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["elapsed_since_plan_s"] is not None


def test_a_duration_the_worker_wrote_is_replaced_by_the_tools(capsys, tmp_path):
    """The worker has no clock; a figure it wrote is not one anything measured."""
    run = _new_run(capsys, tmp_path)
    payload = json.loads(
        _worker_result(failed_research=[FailedResearch(what="x")]).model_dump_json()
    )
    payload["elapsed_since_plan_s"] = 999.0

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_payload(tmp_path, payload)), "--run", run
    )

    assert envelope["data"]["cost"]["elapsed_since_plan_s"] is None


def test_a_cost_of_zero_is_not_an_unreported_one(capsys, tmp_path):
    """Zero reported and nothing reported are different answers (D-04)."""
    run = _new_run(capsys, tmp_path)
    result = _worker_result(
        candidates=[],
        failed_research=[FailedResearch(what="No candidate list was supplied.")],
        retrievals_spent=0,
    )

    _, envelope = _run(
        capsys, "save-worker-result", str(_write_result(tmp_path, result)), "--run", run
    )

    assert "worker_spend_unreported" not in _issue_codes(envelope)
    assert envelope["data"]["cost"]["retrievals_spent"] == 0


# --- save-plan names what it answers; validate-plan reads it back (D-56) -------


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
        research.WORKER_RESULT,
        result.model_dump(mode="json"),
        directory="workers",
        discriminator=result.worker,
    )

    _, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert envelope["data"]["sources_filled"] == ["sights-s3"]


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
    _record_request(run, plan)  # the rider corrected the request since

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
    _record_request(run, plan)  # v2; the candidates answer v1

    code, envelope = _run(capsys, "save-plan", _write(tmp_path / "plan.json", plan), "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"plan_inputs_disagree"}


# --- the research cap is the run's, over every research plan (D-64) ----------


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


def test_a_second_research_plan_gets_what_the_first_left_of_the_cap(capsys, tmp_path):
    """A recorded run: plan 2 got a fresh test cap, and the run spent 11 of 10."""
    run = _discovery_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _research_plan())  # 17 of 40

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code == EXIT_OK
    assert envelope["data"]["cap"] == 40 - 17
    assert "earlier research plans allocated" in envelope["data"]["cap_reason"]


def test_a_second_plan_is_refused_when_the_first_used_the_whole_cap(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    first = _research_plan()
    first["topics"][0]["retrieval_quota"] = 35
    _save_research_plan(capsys, tmp_path, run, first)  # 40 of 40

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code != EXIT_OK
    assert _issue(envelope, "research_cap_exhausted")["severity"] == "error"
    assert not (Path(run) / "workers" / "research-plan-002.json").exists()


def test_a_budget_quota_is_cut_to_what_the_run_has_left(capsys, tmp_path):
    run = _discovery_run(capsys, tmp_path)
    first = _research_plan()
    first["topics"][0]["retrieval_quota"] = 30
    _save_research_plan(capsys, tmp_path, run, first)  # 35 of 40

    code, envelope = _save_research_plan(capsys, tmp_path, run, _second_pass())

    assert code == EXIT_OK
    assert envelope["data"]["topics"][0]["retrieval_quota"] == 5  # the budget's 12, cut
    assert _issue(envelope, "research_quota_cut_to_cap")["severity"] == "warning"


def test_the_merge_joins_each_result_to_its_own_plans_topic(capsys, tmp_path):
    """A recorded run: after plan 2, plan 1's services result read as owning no topic."""
    run = _researched_run(capsys, tmp_path)  # plan 1: sights on 11, services on 22
    _save_research_plan(capsys, tmp_path, run, _second_pass())
    _save_result(
        capsys,
        tmp_path,
        run,
        _worker_result(
            worker="research-sights",
            task="The shop in the afternoon",
            candidates=[_researched(name="Sklep", osm_id=22, at_km=30.0, source_ids=["s3"])],
            sources=[Source(id="s3", title="Shop's own page", tier="official")],
            retrievals_spent=2,
        ),
        name="sights-2.json",
    )

    _, envelope = _run(capsys, "merge-research", "--run", run)

    assert "merged_worker_without_topic" not in _issue_codes(envelope)
    merged = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    claims = {
        (c["osm_id"], f["worker"]): f["asked"] for c in merged["candidates"] for f in c["findings"]
    }
    assert claims[(11, "research-sights")] == _research_plan()["topics"][0]["claims"]
    assert claims[(22, "research-sights")] == ["hours"]
    assert claims[(22, "research-services")] == ["hours"]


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
    manifest = json.loads((Path(run) / "manifest.json").read_text(encoding="utf-8"))
    assert "workers/contract/worker-result.schema.json" in manifest["artifacts"]


def test_the_worker_contract_is_not_merged_as_a_result(capsys, tmp_path):
    run = _researched_run(capsys, tmp_path)

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK
    assert len(envelope["data"]["results"]) == 2


# --- D-71: the newest research plan is answered before it is merged -------------------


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


def test_a_refused_result_left_out_of_a_second_pass_stops_the_merge(capsys, tmp_path):
    """A recorded run: pass 2's sights result was refused, and the merge took pass 1's."""
    run = _researched_run(capsys, tmp_path)
    _run(capsys, "merge-research", "--run", run)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_CHECKS_FAILED
    issue = _issue(envelope, "research_topic_unanswered")
    assert issue["detail"] == {
        "topic": "sights",
        "worker": "research-sights",
        "research_plan": 2,
        "day": 1,
    }
    assert len(list((Path(run) / "workers").glob("merged-candidates-*.json"))) == 1


def test_a_second_pass_answered_in_full_merges_with_the_first(capsys, tmp_path):
    """Research across passes is still one register (D-64); only the gate is new."""
    run = _researched_run(capsys, tmp_path)
    _save_research_plan(capsys, tmp_path, run, _plan_without_services_candidates())
    _save_result(capsys, tmp_path, run, _worker_result(), name="sights-2.json")

    code, envelope = _run(capsys, "merge-research", "--run", run)

    assert code == EXIT_OK, envelope["message"]
    assert len(envelope["data"]["results"]) == 4  # two from pass 1, two from pass 2


def test_two_topics_with_no_candidates_both_save_and_merge(capsys, tmp_path):
    """The second topic crashed after the plan was saved."""
    run = _discovery_run(capsys, tmp_path)
    document = _research_plan(notes="Nothing on this route turns on research.")
    for topic in document["topics"]:
        topic["candidates"] = []

    code, envelope = _save_research_plan(capsys, tmp_path, run, document)

    assert code == EXIT_OK, envelope["message"]
    saved = envelope["data"]["not_delegated"]
    assert [entry["worker"] for entry in saved] == ["research-sights", "research-services"]
    assert all(Path(entry["path"]).is_file() for entry in saved)
    code, merged = _run(capsys, "merge-research", "--run", run)
    assert code == EXIT_OK, merged["message"]
    assert "2 worker results" in merged["message"]
