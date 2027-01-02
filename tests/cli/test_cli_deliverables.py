"""Tests for save-report and export-days."""

from __future__ import annotations

import json
from datetime import time
from pathlib import Path

import pytest
from helpers.cli_helpers import (
    _issue,
    _issue_codes,
    _new_run,
    _record_request,
    _run,
    _write,
)

from gpx_to_trip.constants.result import REQUIRED_NOTICE
from gpx_to_trip.constants.runs import REQUIRED_FOR_COMPLETE
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK


def _three_day_plan(tmp_path, title: str = "Two days") -> str:
    return _write(
        tmp_path / "plan.json",
        Plan(
            title=title,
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


def test_an_unchanged_day_is_named_by_its_earlier_file_not_copied(capsys, tmp_path, multi_day_gpx):
    """D-93: 12-21's second export wrote three files byte-identical to the first's."""
    run = _new_run(capsys, tmp_path)

    def export(boundaries: str) -> dict:
        _, envelope = _run(
            capsys, "export-days", str(multi_day_gpx), "--boundaries-km", boundaries, "--run", run
        )
        return envelope

    export("60,120")
    moved = export("60,130")
    again = export("60,130")

    exports = Path(run) / "exports"
    assert sorted(p.name for p in exports.glob("*.gpx")) == [
        "day-1-001.gpx",
        "day-2-001.gpx",
        "day-2-002.gpx",
        "day-3-001.gpx",
        "day-3-002.gpx",
    ]
    assert [(Path(d["path"]).name, d["written"]) for d in moved["data"]["days"]] == [
        ("day-1-001.gpx", False),
        ("day-2-002.gpx", True),
        ("day-3-002.gpx", True),
    ]
    assert all(not d["written"] for d in again["data"]["days"])
    assert "Wrote 0 day files" in again["message"]
    assert "days 1, 2, 3 unchanged" in again["message"]
    # Numbered past every earlier export: the third wrote nothing, still its own.
    assert again["data"]["export"] == 3
    assert export("70,130")["data"]["days"][0]["path"].endswith("day-1-004.gpx")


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
    # A second export overwrites nothing: unchanged, it names the files the
    # plan was handed over with (D-93).
    _, again = _run(capsys, "export-days", str(multi_day_gpx), "--run", run)
    assert again["data"]["export"] == 2
    assert again["data"]["days"][0]["path"].endswith("day-1-001.gpx")
    assert not (Path(run) / "exports" / "day-1-002.gpx").exists()


def test_a_run_whose_export_is_of_an_older_plan_does_not_close_complete(
    capsys, tmp_path, multi_day_gpx
):
    """D-06b: refused while the run is open, since a closed one takes no export (D-47)."""
    run, _ = _validated_run(capsys, tmp_path)
    for command in REQUIRED_FOR_COMPLETE:
        open_run(run).append_event("tool_call", command=command, status="ok", exit_code=0)
    close = ("close-run", "--run", run, "--status", "complete")
    _run(capsys, "export-days", str(multi_day_gpx), "--run", run)
    _run(capsys, "save-plan", _three_day_plan(tmp_path, "Again"), "--run", run)

    code, refused = _run(capsys, *close)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(refused) == {"export_of_another_plan"}
    assert refused["issues"][0]["detail"] == {
        "plan": "plans/plan-v2.json",
        "export": "exports/exports-001.json",
        "exported": ["plans/plan-v1.json"],
    }
    assert open_run(run).read_json("manifest.json")["status"] == "in_progress"

    _run(capsys, "export-days", str(multi_day_gpx), "--run", run)
    code, closed = _run(capsys, *close)

    assert code == EXIT_OK, closed


def test_an_export_of_an_older_plan_does_not_keep_a_run_from_being_abandoned(
    capsys, tmp_path, multi_day_gpx
):
    run, _ = _validated_run(capsys, tmp_path)
    _run(capsys, "export-days", str(multi_day_gpx), "--run", run)
    _run(capsys, "save-plan", _three_day_plan(tmp_path, "Again"), "--run", run)

    code, _ = _run(capsys, "close-run", "--run", run, "--status", "abandoned")

    assert code == EXIT_OK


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
    written = (Path(run) / "report/report-v1.md").read_text(encoding="utf-8")
    assert "Plan version 1 (`plans/plan-v1.json`)" in written
    assert REQUIRED_NOTICE.splitlines()[0] in written
    # Written whole: nothing is left in the file for the agent to edit.
    assert "TO WRITE" not in written
    assert envelope["data"]["prose"] is None
    assert "report_prose_absent" in _issue_codes(envelope)
    assert set(envelope["data"]["register"]) == {"rows", "read_not_cited", "inconclusive"}
    assert "## The trip as a whole" in written
    assert "No recorded validation of this plan version gives its figures" in written
    assert "### Day 1" in written and "### Day 2" in written
    assert "Map data © OpenStreetMap contributors" in written
    # A path is the metadata's alone, the report's last section (§9).
    body, about = written.split("## Notice", 1)[1].split("## About this report")
    assert "docs/" not in body and "plans/" not in body
    assert "docs/" not in about and "`plans/plan-v1.json`" in about
    # A second report is a revision, and says what it supersedes.
    _, second = _run(capsys, "save-report", "--run", run)
    assert second["data"]["version"] == 2
    assert (Path(run) / "report/report-v1.md").is_file()
    rows = open_run(run).documents("report")
    assert rows[1]["supersedes"] == "report/report-v1.md"
    assert rows[1]["derived_from"] == ["plans/plan-v1.json", "report/report-v2.html"]


def test_the_reports_drawings_share_its_version_in_its_own_folder(capsys, tmp_path, multi_day_gpx):
    """The report, its prose and its drawings live in report/; the drawings in
    report-v<N>/ under the report's version, named by the report's row."""
    run = _new_run(capsys, tmp_path, "--track", str(multi_day_gpx))
    plan = _three_day_plan(tmp_path)
    _record_request(run, plan)
    _run(capsys, "save-plan", plan, "--run", run)
    _run(capsys, "save-report", "--run", run)

    _, second = _run(capsys, "save-report", "--run", run)

    assert second["data"]["path"].endswith("report/report-v2.md")
    maps = second["data"]["maps"]
    assert maps[:2] == ["report/report-v2/map.svg", "report/report-v2/profile.svg"]
    assert "report/report-v2/map-day-2.svg" in maps
    assert all((Path(run) / path).is_file() for path in maps)
    assert (Path(run) / "report/report-v1/map.svg").is_file()
    written = (Path(run) / "report/report-v2.md").read_text(encoding="utf-8")
    assert "![Map of the trip](report-v2/map.svg)" in written
    rows = open_run(run).documents()
    assert not [row for row in rows if row["path"].endswith(".svg")]
    report = next(row for row in rows if row["path"] == "report/report-v2.md")
    # The maps, then the rider page: the report's parts, named by its row.
    assert report["derived_from"][-len(maps) - 1 :] == [*maps, "report/report-v2.html"]


def test_a_report_on_a_validated_plan_names_its_verdict(capsys, tmp_path):
    run, envelope = _validated_run(capsys, tmp_path)
    assert envelope["status"] != "error", envelope["issues"]

    _, report = _run(capsys, "save-report", "--run", run)

    assert "report_plan_unvalidated" not in _issue_codes(report)
    assert report["data"]["validation"]["path"] == "validation/validation-001.json"
    (row,) = open_run(run).documents("report")
    assert row["derived_from"] == [
        "plans/plan-v1.json",
        "validation/validation-001.json",
        "report/report-v1.html",
    ]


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
    # A changed plan: an unchanged one is no new version (D-44).
    _run(capsys, "save-plan", _three_day_plan(tmp_path, "Two days, revised"), "--run", run)

    _, report = _run(capsys, "save-report", "--run", run)

    assert report["data"]["plan"] == "plans/plan-v2.json"
    assert _issue(report, "report_plan_unvalidated")["detail"]["validation"] is None


def test_a_revised_plan_names_the_days_it_changed(capsys, tmp_path):
    """D-109: a day compared whole with the same day of the previous plan version."""
    run, _ = _validated_run(capsys, tmp_path)
    revised = json.loads(Path(_three_day_plan(tmp_path)).read_text("utf-8"))
    revised["days"][1]["start_time"] = "10:30:00"
    _run(capsys, "save-plan", _write(tmp_path / "revised.json", revised), "--run", run)

    _, report = _run(capsys, "save-report", "--run", run)

    assert report["data"]["changed_since"] == {
        "plan_version": 1,
        "days_differ": [2],
        "days_kept": [1],
    }
    assert report["data"]["research_done_for"] == {
        "this_date_and_plan": 0,
        "another_date_or_plan": 0,
        "none": 0,
    }
    written = (Path(run) / "report/report-v1.md").read_text(encoding="utf-8")
    # The metadata names it, under the plan version, not the report's top.
    head, about = written.split("## About this report")
    assert "Changed since" not in head
    assert "- Changed since plan version 1: day 2; day 1 as it was." in about


def test_the_report_lays_out_the_figures_its_validation_recorded(capsys, tmp_path):
    """D-108: §7's figures are the verdict's, recorded with it and written from it."""
    run, validated = _validated_run(capsys, tmp_path)
    recorded = json.loads((Path(run) / validated["data"]["recorded_as"]).read_text("utf-8"))
    assert [day["day"] for day in validated["data"]["days"]] == [1, 2]
    assert recorded["days"] == validated["data"]["days"]

    _, report = _run(capsys, "save-report", "--run", run)

    written = (Path(run) / "report/report-v1.md").read_text(encoding="utf-8")
    section = written.split("## The trip as a whole", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith(("| 1 ", "| 2 "))]
    assert len(rows) == 2
    assert "09:00 to unknown (no buffer recorded)" in rows[0]
    assert "arrival, km 120.0" in rows[1]
    assert report["data"]["validation"] == {
        "path": "validation/validation-001.json",
        "status": recorded["status"],
    }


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


# --- save-report --prose -----------------------------------------------------


def _prose(tmp_path, **fields) -> str:
    return _write(tmp_path / "report-prose.json", {"plan_version": 1, **fields})


def test_the_prose_is_stored_beside_the_report_and_rendered(capsys, tmp_path):
    """D-16: the agent's part arrives as a document, checked and stored before the report."""
    run, _ = _validated_run(capsys, tmp_path)
    prose = _prose(tmp_path, intro="Two days to the lake.", judgement="It arrives somewhere.")

    code, envelope = _run(capsys, "save-report", "--prose", prose, "--run", run)

    assert code == EXIT_OK
    assert "report_prose_absent" not in _issue_codes(envelope)
    assert envelope["data"]["prose"] == {
        "path": "report/report-prose-v1.json",
        "written": ["intro", "judgement"],
    }
    stored = json.loads((Path(run) / "report/report-prose-v1.json").read_text("utf-8"))
    assert stored == {
        "plan_version": 1,
        "intro": "Two days to the lake.",
        "decisions": [],
        "judgement": "It arrives somewhere.",
        "left_out": [],
    }
    written = (Path(run) / "report/report-v1.md").read_text(encoding="utf-8")
    assert "Two days to the lake." in written and "It arrives somewhere." in written
    assert "- The agent's content: `report/report-prose-v1.json`" in written
    (row,) = open_run(run).documents("report")
    assert row["derived_from"][-2:] == ["report/report-prose-v1.json", "report/report-v1.html"]


def test_prose_for_another_plan_version_is_refused_and_nothing_written(capsys, tmp_path):
    run, _ = _validated_run(capsys, tmp_path)

    code, envelope = _run(
        capsys, "save-report", "--prose", _prose(tmp_path, plan_version=2), "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert _issue(envelope, "report_prose_other_plan")["detail"] == {
        "prose_plan_version": 2,
        "plan_version": 1,
    }
    assert not (Path(run) / "report/report-v1.md").exists()
    assert not (Path(run) / "report/report-prose-v1.json").exists()


def test_markup_is_taken_out_on_ingest_and_the_stored_prose_is_what_the_report_shows(
    capsys, tmp_path
):
    """Only markup goes: every word stays, the cap counts the plain text, an info issue says so."""
    run, _ = _validated_run(capsys, tmp_path)
    decisions = ["## **Three days**, not two", "* the castle", "the  lake"]
    prose = _prose(
        tmp_path,
        intro="*" * 2 + "x" * 399 + "*" * 2,
        decisions=decisions,
        judgement="Plain, as asked.",
        left_out=["- `Frydman manor`: private."],
    )

    code, envelope = _run(capsys, "save-report", "--prose", prose, "--run", run)

    assert code == EXIT_OK
    assert _issue(envelope, "report_prose_unmarked")["detail"] == {
        "sections": ["intro", "decisions", "left_out"]
    }
    stored = json.loads((Path(run) / "report/report-prose-v1.json").read_text("utf-8"))
    assert stored["intro"] == "x" * 399
    assert stored["decisions"] == ["Three days, not two", "the castle", "the lake"]
    assert stored["left_out"] == ["Frydman manor: private."]
    written = (Path(run) / "report/report-v1.md").read_text(encoding="utf-8")
    assert "- Three days, not two\n- the castle\n- the lake" in written
    assert "**" not in written.split("## Notice")[0]


def test_plain_prose_is_stored_as_written_with_no_issue(capsys, tmp_path):
    run, _ = _validated_run(capsys, tmp_path)
    prose = _prose(tmp_path, decisions=["Three days.", "Day 2: the castle, then the lake."])

    _, envelope = _run(capsys, "save-report", "--prose", prose, "--run", run)

    assert "report_prose_unmarked" not in _issue_codes(envelope)


@pytest.mark.parametrize(
    ("fields", "named"),
    [
        ({"why": "Because."}, "why"),
        ({"intro": "x" * 401}, "intro"),
        ({"left_out": ["a line"] * 9}, "left_out"),
        ({"decisions": ["x" * 651]}, "decisions.0"),
        ({"decisions": ["a decision"] * 11}, "decisions"),
        ({"decisions": "One decision."}, "decisions"),
    ],
    ids=[
        "unknown section",
        "over its cap",
        "too many lines",
        "a decision over its cap",
        "too many decisions",
        "decisions as one string",
    ],
)
def test_an_unknown_section_or_one_over_its_cap_is_refused_naming_it(
    capsys, tmp_path, fields, named
):
    """Code never cuts the agent's text: the agent shortens it."""
    run, _ = _validated_run(capsys, tmp_path)

    code, envelope = _run(
        capsys, "save-report", "--prose", _prose(tmp_path, **fields), "--run", run
    )

    assert code == EXIT_INPUT_ERROR
    assert named in _issue(envelope, "report_prose_unreadable")["message"]


def test_a_plan_saved_with_its_checklist_as_sentences_still_reports(capsys, tmp_path):
    """D-16: a plan saved before checklist items named a day and stop reads as trip-wide items."""
    run = _new_run(capsys, tmp_path)
    three_day = _three_day_plan(tmp_path)
    _record_request(run, three_day)
    _run(capsys, "save-plan", three_day, "--run", run)
    saved = Path(run) / "plans/plan-v1.json"
    document = json.loads(saved.read_text(encoding="utf-8"))
    document["verification_tasks"] = ["Phone the hostel the day before."]
    saved.write_text(json.dumps(document), encoding="utf-8")

    code, _ = _run(capsys, "save-report", "--run", run)

    assert code == EXIT_OK
    written = (Path(run) / "report/report-v1.md").read_text(encoding="utf-8")
    assert "- [ ] Phone the hostel the day before.\n" in written
