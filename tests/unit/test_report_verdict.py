"""What a report cannot stand on (D-66)."""

from __future__ import annotations

from gpx_to_trip.report.verdict import recorded_verdict, report_issues


def test_a_report_names_a_plan_without_a_passing_verdict_and_one_without_a_plan():
    (none,) = report_issues("runs/r", None, None, None)
    (unvalidated,) = report_issues("runs/r", "plans/plan-v2.json", 2, None)
    (failed,) = report_issues(
        "runs/r", "plans/plan-v2.json", 2, {"path": "validation/v-1.json", "status": "fail"}
    )

    assert none.code == "report_names_no_plan"
    assert unvalidated.code == failed.code == "report_plan_unvalidated"
    assert "status fail" in failed.message
    assert report_issues("runs/r", "plans/plan-v2.json", 2, {"path": "v", "status": "warn"}) == []


def test_an_unreadable_validation_is_no_verdict_and_never_a_pass():
    verdict = recorded_verdict("validation/v-1.json", {})

    assert (verdict["status"], verdict["figures"], verdict["over_limits"]) == (None, None, [])
