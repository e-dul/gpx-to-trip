"""One date as the store of local facts reads it."""

from __future__ import annotations

import datetime as dt

import pytest

from gpx_to_trip.types.local_facts import DayFacts


@pytest.mark.parametrize(
    ("holiday", "ban", "early_closing", "status", "restricts"),
    [
        (True, True, False, "ban", True),
        (False, False, True, "early_closing", True),
        (True, False, False, "holiday", False),
        (False, False, False, "ordinary", False),
        (False, None, False, "unknown", True),
        (None, False, False, "unknown", False),
    ],
)
def test_a_date_reads_as_one_status(holiday, ban, early_closing, status, restricts):
    day = DayFacts(
        date=dt.date(2026, 12, 6),
        country="PL",
        holiday=holiday,
        ban=ban,
        early_closing=early_closing,
        covers=(),
    )
    assert day.status == status
    assert day.restricts is restricts
