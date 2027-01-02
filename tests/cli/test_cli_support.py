"""`cli.support` directly: what the command groups share that reads no document of a run."""

from __future__ import annotations

import argparse

from gpx_to_trip.cli.support import asked_days, call_parameters, contact_issues
from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT, ENVIRONMENT
from gpx_to_trip.runs import create_run


def test_call_parameters_records_an_absent_option_as_none():
    args = argparse.Namespace(day=2)

    assert call_parameters(args, "day", "variant") == {"day": 2, "variant": None}


def test_the_days_asked_are_each_once_in_day_order_and_day_1_where_none_is():
    assert asked_days([3, 1, 3]) == [1, 3]
    assert asked_days(None) == [1]


def _warned(run, sent=True) -> bool:
    issues = contact_issues(run, sent=sent)
    return [i.code for i in issues] == ["contact_missing"]


def test_a_missing_contact_is_warned_of_once_a_run_and_only_where_a_server_was_asked(
    tmp_path, monkeypatch
):
    monkeypatch.delenv(ENVIRONMENT, raising=False)
    monkeypatch.setenv(CONTACT_ENVIRONMENT, " ")
    run = create_run("test", tmp_path)
    assert not _warned(run, sent=False)
    assert _warned(run)
    run.append_event("tool_call", issue_codes=["contact_missing"])
    assert not _warned(run)

    other = create_run("other", tmp_path)
    monkeypatch.setenv(ENVIRONMENT, str(tmp_path))
    assert not _warned(other)  # a replay asks no server
    monkeypatch.delenv(ENVIRONMENT)
    monkeypatch.setenv(CONTACT_ENVIRONMENT, "someone@example.org")
    assert not _warned(other)
