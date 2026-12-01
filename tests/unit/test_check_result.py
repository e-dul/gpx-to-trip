"""Tests for the outcome of a check and of the report."""

from __future__ import annotations

from helpers.validate_helpers import (
    _day,
    _plan,
)

from gpx_to_trip.models import (
    Source,
)
from gpx_to_trip.validate import validate_plan


def test_report_is_json_serialisable():
    import json

    plan = _plan([_day()], sources=[Source(id="s1", title="x")])
    data = validate_plan(plan).to_dict()
    json.dumps(data)
    assert "checks" in data


def test_report_issues_exclude_passing_checks():
    """Passing checks belong in the report, not in what needs attention."""
    plan = _plan([_day(start_time=None)], sources=[Source(id="s1", title="x")])
    report = validate_plan(plan)

    issue_codes = {issue.code for issue in report.issues()}
    assert "explicit_start_times" in issue_codes
    assert "has_days" not in issue_codes
    assert len(report.issues()) < len(report.checks)


def test_report_issue_severities_map_from_check_status():
    plan = _plan([_day(start_time=None)], sources=[Source(id="s1", title="x")])
    by_code = {issue.code: issue for issue in validate_plan(plan).issues()}
    assert by_code["explicit_start_times"].severity == "error"
