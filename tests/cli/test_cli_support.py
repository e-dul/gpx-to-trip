"""`cli.support` directly: what the command groups share that reads no run."""

from __future__ import annotations

import argparse

from gpx_to_trip.cli.support import asked_days, call_parameters


def test_call_parameters_records_an_absent_option_as_none():
    args = argparse.Namespace(day=2)

    assert call_parameters(args, "day", "variant") == {"day": 2, "variant": None}


def test_the_days_asked_are_each_once_in_day_order_and_day_1_where_none_is():
    assert asked_days([3, 1, 3]) == [1, 3]
    assert asked_days(None) == [1]
