"""Tests for the shared clock arithmetic and the sun's times."""

from __future__ import annotations

from datetime import date, datetime, time

import pytest

from gpx_to_trip.utils.clock import (
    add_hours,
    clock_text,
    finish_window_h,
    read_clock,
    sun_times,
    zone,
)

WARSAW = zone("Europe/Warsaw")


def _minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def test_add_hours_reports_the_rollover():
    assert add_hours(time(22, 30), 2.0) == (time(0, 30), 1)
    assert add_hours(time(8, 0), 6.5) == (time(14, 30), 0)


def test_a_finish_window_counts_from_the_start_and_wraps_to_the_next_day():
    assert finish_window_h(time(15, 0), time(8, 0)) == 7.0
    assert finish_window_h(time(1, 0), time(23, 0)) == 2.0
    assert finish_window_h(None, time(8, 0)) is None


@pytest.mark.parametrize(
    ("lat", "lon", "on", "sunrise", "sunset"),
    [
        # Warsaw, summer solstice, CEST: 04:14 and 21:01 by published tables.
        (52.23, 21.01, date(2026, 6, 21), time(4, 14), time(21, 1)),
        # Żmigród, Route 2, CET: about 07:10 and 16:00.
        (51.47, 16.91, date(2026, 11, 16), time(7, 10), time(16, 1)),
    ],
)
def test_sun_times_agree_with_published_tables_within_a_few_minutes(lat, lon, on, sunrise, sunset):
    found = sun_times(lat, lon, on, WARSAW)

    assert abs(_minutes(found.sunrise) - _minutes(sunrise)) <= 3
    assert abs(_minutes(found.sunset) - _minutes(sunset)) <= 3
    assert _minutes(found.sunset) < _minutes(found.civil_dusk) <= _minutes(found.sunset) + 60


def test_daylight_saving_is_the_dates_own():
    """The same place, a day either side of the October change, sets an hour apart."""
    before = sun_times(52.23, 21.01, date(2026, 10, 24), WARSAW).sunset
    after = sun_times(52.23, 21.01, date(2026, 10, 25), WARSAW).sunset

    # An hour for the clock change, plus the day's own two minutes shorter.
    assert 60 <= _minutes(before) - _minutes(after) <= 64


def test_a_sun_that_never_sets_is_unknown_not_a_time():
    found = sun_times(78.2, 15.6, date(2026, 6, 21), zone("Arctic/Longyearbyen"))

    assert (found.sunrise, found.sunset, found.civil_dusk) == (None, None, None)


def test_a_zone_the_system_does_not_know_is_refused():
    with pytest.raises(ValueError, match="IANA"):
        zone("Poland/Lower Silesia")


def test_a_duration_is_written_out_as_it_is_quoted():
    from gpx_to_trip.utils.clock import duration_text

    assert [duration_text(m) for m in (0, 45, 120, 134)] == ["0 min", "45 min", "2 h", "2 h 14 min"]


@pytest.mark.parametrize(
    ("value", "text"),
    [(None, None), (time(7, 5), "07:05"), (datetime(2027, 6, 12, 23, 59, 59), "23:59")],
)
def test_a_clock_time_is_written_to_the_minute(value, text):
    assert clock_text(value) == text


def test_a_written_clock_time_reads_back():
    assert read_clock(clock_text(time(18, 40))) == time(18, 40)
    with pytest.raises(ValueError):
        read_clock("soon")
