"""Reading an OpenStreetMap ``opening_hours`` value against one moment.

The rule under test is asymmetric on purpose: a value this cannot read says
nothing, and only a value it does read can say a place is shut.
"""

from __future__ import annotations

import datetime as dt

import pytest

from gpx_to_trip import hours
from gpx_to_trip.utils.clock import easter_sunday

# The value a run on route 1's own places.json carried for the restaurant it
# gave a midday meal to, verbatim. It is the case this whole rule exists for.
MEASURED = "Mo-Th off; Fr-Sa 16:00-24:00; Su 16:00-22:00"


def test_the_measured_case_is_read_as_shut():
    """A Thursday before midday, against hours that say Mo-Th off."""
    verdict = hours.evaluate(MEASURED, dt.datetime(2026, 11, 5, 11, 30))

    assert verdict.reading == "shut"
    assert verdict.shut is True
    assert verdict.rule == "Mo-Th off"
    assert "Thu 2026-11-05 11:30" in verdict.reason


def test_a_later_rule_overrides_an_earlier_one():
    """Friday at 17:00 is open, by the second rule of the same value."""
    verdict = hours.evaluate(MEASURED, dt.datetime(2026, 11, 6, 17, 0))

    assert verdict.reading == "open"
    assert verdict.rule == "Fr-Sa 16:00-24:00"


def test_an_hour_outside_every_range_is_shut():
    verdict = hours.evaluate(MEASURED, dt.datetime(2026, 11, 6, 9, 0))

    assert verdict.reading == "shut"


def test_a_month_range_outside_the_ride_month_is_shut():
    """The route's headline sight: mapped Apr-Oct, ridden in November."""
    verdict = hours.evaluate("Apr-Oct 09:00-17:00", dt.datetime(2026, 11, 5, 11, 30))

    assert verdict.reading == "shut"
    assert "No rule" in verdict.reason


def test_a_month_range_inside_it_is_read_normally():
    assert hours.evaluate("Apr-Oct 09:00-17:00", dt.datetime(2026, 6, 5, 11, 0)).reading == "open"
    assert hours.evaluate("Apr-Oct 09:00-17:00", dt.datetime(2026, 6, 5, 18, 0)).reading == "shut"


def test_no_mapped_value_is_unknown_and_not_shut():
    """The normal case for most of what a route offers (D-04)."""
    verdict = hours.evaluate(None, dt.datetime(2026, 11, 5, 11, 30))

    assert verdict.reading == "unknown"
    assert verdict.shut is False
    assert "No opening_hours is mapped" in verdict.reason


def test_an_empty_value_is_unknown():
    assert hours.evaluate("   ", dt.datetime(2026, 11, 5, 11, 30)).reading == "unknown"


def test_a_value_using_syntax_this_does_not_read_is_unknown():
    """Half-understood is not understood: a partial read could assert a closure."""
    for value in ("Mo-Su 09:00-17:00; PH off", "sunrise-sunset", 'Mo-Fr 08:00-16:00 "ring bell"'):
        verdict = hours.evaluate(value, dt.datetime(2026, 11, 5, 11, 30))
        assert verdict.reading == "unknown", value
        assert verdict.shut is False


def test_a_rule_this_cannot_parse_makes_the_whole_value_unknown():
    for value in ("Mo-Fr 09:00-17:00; Jan 1st off", "Mo-Fr 09:00-17:00; Feb 30 off"):
        verdict = hours.evaluate(value, dt.datetime(2026, 11, 5, 11, 0))
        assert verdict.reading == "unknown", value


@pytest.mark.parametrize(
    ("value", "when", "reading"),
    [
        # A closure on one date of the year, after the season's rule (D-109).
        ("Nov-Mar 10:00-17:00; Nov 01 off; Dec 24-25 off", (2026, 12, 24, 11), "shut"),
        ("Nov-Mar 10:00-17:00; Nov 01 off; Dec 24-25 off", (2026, 12, 23, 11), "open"),
        # A season bounded by days within months.
        ("Sep 23-Dec 01 We-Su 11:00-15:00", (2026, 11, 19, 12), "open"),
        ("Sep 23-Dec 01 We-Su 11:00-15:00", (2026, 12, 3, 12), "shut"),
        # Over the year's end.
        ("Dec 24-Jan 02 off", (2027, 1, 1, 11), "shut"),
        # A month before a time is a month, never a date.
        ("Dec 10:00-15:00", (2026, 12, 24, 11), "open"),
        # Days from Easter: Good Friday, Easter Sunday, Easter Monday in 2027.
        ("Mo-Su 10:00-17:00; easter -2 days off", (2027, 3, 26, 11), "shut"),
        ("Mo-Su 10:00-17:00; easter -2 days off", (2027, 3, 25, 11), "open"),
        ("Mo-Su 10:00-17:00; easter off", (2027, 3, 28, 11), "shut"),
        ("Mo-Su 10:00-17:00; easter +1 day 12:00-15:00", (2027, 3, 29, 13), "open"),
        ("Mo-Su 10:00-17:00; easter +1 day 12:00-15:00", (2027, 3, 29, 11), "shut"),
    ],
)
def test_a_date_of_the_year_is_read(value, when, reading):
    assert hours.evaluate(value, dt.datetime(*when)).reading == reading


def test_24_7_is_open_at_any_hour():
    verdict = hours.evaluate("24/7", dt.datetime(2026, 11, 5, 3, 0))

    assert verdict.reading == "open"
    assert verdict.checked_at == "Thu 2026-11-05 03:00"


def test_a_weekday_rule_without_a_date_is_unknown():
    """A Tuesday rule says nothing about an unknown day."""
    verdict = hours.evaluate("Mo-Su 10:00-18:00", dt.time(10, 0))

    assert verdict.reading == "unknown"
    assert "no date was given" in verdict.reason
    assert verdict.checked_at == "10:00"


def test_a_rule_with_no_selector_is_read_from_the_hour_alone():
    assert hours.evaluate("09:00-17:00", dt.time(10, 0)).reading == "open"
    assert hours.evaluate("09:00-17:00", dt.time(18, 0)).reading == "shut"


def test_no_moment_at_all_is_unknown():
    assert hours.evaluate("09:00-17:00", None).reading == "unknown"


def test_two_ranges_in_one_rule_leave_the_gap_shut():
    """A lunch break is a closure the value does state."""
    value = "Mo-Sa 08:00-12:00,14:00-18:00"

    assert hours.evaluate(value, dt.datetime(2026, 11, 5, 9, 0)).reading == "open"
    assert hours.evaluate(value, dt.datetime(2026, 11, 5, 13, 0)).reading == "shut"
    assert hours.evaluate(value, dt.datetime(2026, 11, 5, 15, 0)).reading == "open"


def test_a_range_ending_at_midnight_covers_the_evening():
    assert hours.evaluate("Mo-Su 16:00-24:00", dt.datetime(2026, 11, 5, 23, 30)).reading == "open"


def test_a_wrapping_weekday_range_covers_both_ends():
    value = "Sa-Mo 10:00-16:00"

    assert hours.evaluate(value, dt.datetime(2026, 11, 7, 11, 0)).reading == "open"  # Saturday
    assert hours.evaluate(value, dt.datetime(2026, 11, 9, 11, 0)).reading == "open"  # Monday
    assert hours.evaluate(value, dt.datetime(2026, 11, 10, 11, 0)).reading == "shut"  # Tuesday


def test_a_verdict_says_what_it_read_and_when():
    """A reading a reader cannot check against the value is taken on trust."""
    verdict = hours.evaluate(MEASURED, dt.datetime(2026, 11, 5, 11, 30))

    assert verdict.model_dump() == {
        "opening_hours": MEASURED,
        "reading": "shut",
        "reason": verdict.reason,
        "rule": "Mo-Th off",
        "checked_at": "Thu 2026-11-05 11:30",
        "local_facts": [],
    }


@pytest.mark.parametrize(
    ("year", "sunday"),
    [
        (2000, (4, 23)),
        (2024, (3, 31)),
        (2025, (4, 20)),
        (2026, (4, 5)),
        (2027, (3, 28)),
        (2038, (4, 25)),
    ],
)
def test_easter_sunday(year, sunday):
    assert easter_sunday(year) == dt.date(year, *sunday)
