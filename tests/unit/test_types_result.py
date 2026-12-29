"""Tests for the shared response envelope."""

from __future__ import annotations

import json

import pytest

from gpx_to_trip.types.result import (
    EXIT_CHECKS_FAILED,
    EXIT_INPUT_ERROR,
    EXIT_OK,
    SEVERITIES,
    Issue,
    Result,
    count_phrase,
    status_for,
    worst_severity,
)


def _issue(severity: str, code: str = "c") -> Issue:
    return Issue(code=code, severity=severity, message="m")


def test_severities_are_derived_in_order_of_gravity():
    """Gravity ordering comes from the Severity type's declaration order.

    Everything else reads the order from here, so reordering the type would
    silently reorder comparisons.
    """
    assert SEVERITIES == ("info", "warning", "error")


def test_worst_severity_of_nothing_is_none():
    assert worst_severity([]) is None


def test_status_for_ignores_notes():
    assert status_for([]) == "ok"
    assert status_for([_issue("info")]) == "ok"
    assert status_for([_issue("info", "a"), _issue("warning", "b")]) == "warning"


@pytest.mark.parametrize(
    ("severities", "expected"),
    [
        (["info"], "info"),
        (["info", "warning"], "warning"),
        (["warning", "error", "info"], "error"),
        (["error", "error"], "error"),
    ],
)
def test_worst_severity_picks_the_gravest(severities, expected):
    assert worst_severity([_issue(s) for s in severities]) == expected


def test_status_is_derived_from_the_issues():
    assert Result.from_issues("c", "m", None, []).status == "ok"
    assert Result.from_issues("c", "m", None, [_issue("info")]).status == "ok"
    assert Result.from_issues("c", "m", None, [_issue("warning")]).status == "warning"
    assert Result.from_issues("c", "m", None, [_issue("error")]).status == "error"


def test_exit_code_follows_the_status():
    """A warning still succeeds; only an error fails the checks."""
    assert Result.from_issues("c", "m", None, []).exit_code == EXIT_OK
    assert Result.from_issues("c", "m", None, [_issue("info")]).exit_code == EXIT_OK
    assert Result.from_issues("c", "m", None, [_issue("warning")]).exit_code == EXIT_OK
    assert Result.from_issues("c", "m", None, [_issue("error")]).exit_code == EXIT_CHECKS_FAILED


def test_input_error_is_distinguished_from_failed_checks():
    """Both are status error; the exit code says which kind."""
    checks = Result.from_issues("c", "m", None, [_issue("error")])
    bad_call = Result.input_error("c", "invalid_input", "nope")

    assert checks.status == bad_call.status == "error"
    assert checks.exit_code == EXIT_CHECKS_FAILED
    assert bad_call.exit_code == EXIT_INPUT_ERROR


def test_input_error_carries_a_stable_code_and_no_data():
    result = Result.input_error("c", "io_error", "disk full", {"path": "/x"})
    assert result.data is None
    assert result.issues[0].code == "io_error"
    assert result.issues[0].detail == {"path": "/x"}


def test_ok_has_no_issues():
    result = Result.ok("c", "all good", {"n": 1})
    assert result.status == "ok"
    assert result.issues == []
    assert result.exit_code == EXIT_OK


def test_message_gains_a_count_of_what_needs_attention():
    result = Result.from_issues(
        "c", "Base message.", None, [_issue("error", "a"), _issue("warning", "b")]
    )
    assert result.message == "Base message. (1 error, 1 warning)"


def test_message_is_untouched_when_only_informational():
    result = Result.from_issues("c", "Base message.", None, [_issue("info")])
    assert result.message == "Base message."


def test_count_phrase_pluralises():
    assert count_phrase([]) == ""
    assert count_phrase([_issue("warning")]) == "1 warning"
    assert count_phrase([_issue("warning", "a"), _issue("warning", "b")]) == "2 warnings"
    assert count_phrase([_issue("error", "a"), _issue("error", "b")]) == "2 errors"


def test_envelope_keys_are_stable():
    body = Result.ok("c", "m", {"a": 1}).to_dict()
    assert list(body) == ["status", "command", "run_id", "message", "data", "issues"]
    json.dumps(body)


def test_empty_detail_is_omitted_from_an_issue():
    """Keeps the response readable when there is nothing extra to say."""
    assert "detail" not in _issue("info").to_dict()
    assert Issue("c", "info", "m", {"k": 1}).to_dict()["detail"] == {"k": 1}
