"""Clock arithmetic and what the clock means at a place: shared by every module.

Times in this project are the route's local time (A-03), so a time is a
``datetime.time`` with no zone, and the request names the zone it is in
(each ``Stretch.time_zone`` of the request). What lives here is what more than one module needs
and none of them owns: a clock time as text and back, adding hours to it, the hours to a clock-time
deadline, a duration as it is quoted, and the sun's times at a position on a
date.

Nothing here reads a file, a run or the network.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

__all__ = [
    "SUN_TIMES_METHOD",
    "Moment",
    "SunTimes",
    "add_hours",
    "clock_text",
    "duration_text",
    "easter_sunday",
    "finish_window_h",
    "read_clock",
    "sun_times",
    "zone",
]

# When something happens on a day: a full moment where the day's date is
# known, so a weekday or a month in a mapped value can be read, else the
# clock time alone.
Moment = datetime | time

# The zenith angles of the two events, in degrees: the sun's upper limb on the
# horizon after refraction for sunrise and sunset, and 6 degrees below it for
# the end of civil twilight, when riding without lights stops being reasonable.
_SUNRISE_SUNSET_ZENITH = 90.833
_CIVIL_DUSK_ZENITH = 96.0

# What a reader of the figures is told about them, kept beside the arithmetic
# so the two cannot drift apart.
SUN_TIMES_METHOD = (
    "Computed from the position and the date (NOAA's sunrise algorithm, within a few "
    "minutes at mid latitudes), for open ground: a valley or a forest darkens earlier."
)


def clock_text(value: Moment | None) -> str | None:
    """A day's clock time as the documents write it, ``HH:MM``; None for None."""
    return None if value is None else value.strftime("%H:%M")


def read_clock(text: str) -> time:
    """The clock time ``clock_text`` wrote; ValueError where ``text`` is none."""
    return time.fromisoformat(text)


def add_hours(start: time, hours: float) -> tuple[time, int]:
    """Add ``hours`` to ``start``, returning the time and any day rollover."""
    base = datetime.combine(date(2000, 1, 1), start)
    finished = base + timedelta(hours=hours)
    return finished.time(), (finished.date() - base.date()).days


def ceil_minutes(minutes: float) -> int:
    """Whole minutes, rounded up; float noise below a microminute is not a minute."""
    return math.ceil(round(minutes, 6))


def add_hours_up(start: time, hours: float) -> tuple[time, int]:
    """``add_hours`` to the whole minute at or after it (D-74).

    A time a day reaches is written rounded up, as its end is checked against
    a limit: one written down could read inside a finish the day misses.
    """
    return add_hours(start, ceil_minutes(hours * 60) / 60)


_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def date_text(day: date | None) -> str | None:
    """A date as a rider reads it: ``Saturday 12 June 2027``; None for None."""
    if day is None:
        return None
    return f"{_WEEKDAYS[day.weekday()]} {day.day} {_MONTHS[day.month - 1]} {day.year}"


def duration_text(minutes: int) -> str:
    """Whole minutes as they are quoted to a rider: ``4 h 22 min`` (D-34)."""
    whole, rest = divmod(minutes, 60)
    text = " ".join(
        part for part in (f"{whole} h" if whole else "", f"{rest} min" if rest else "") if part
    )
    return text or "0 min"


def quoted_duration(hours: Any) -> dict[str, Any] | None:
    """A duration in whole minutes and as the agent quotes it, or None where it is unknown.

    The text is the code's so the agent never converts a figure itself: recorded
    runs put "4 h 22 min" in front of the rider by hand (D-34).
    """
    if not isinstance(hours, int | float):
        return None
    minutes = round(hours * 60)
    return {"minutes": minutes, "text": duration_text(minutes)}


def finish_window_h(finish: time | None, start: time) -> float | None:
    """Hours from ``start`` to the clock time ``finish``; None where there is none.

    A finish at or before the start is the next day's, which is the only
    reading of a clock time a day can still reach (D-74).
    """
    if finish is None:
        return None
    minutes = (finish.hour * 60 + finish.minute) - (start.hour * 60 + start.minute)
    return (minutes % (24 * 60) or 24 * 60) / 60.0


def zone(name: str) -> ZoneInfo:
    """The IANA zone ``name`` names; ValueError where the system knows none by it."""
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"{name!r} is not an IANA time zone, e.g. 'Europe/Warsaw'") from exc


@dataclass(frozen=True)
class SunTimes:
    """The sun's times at one position on one date, in the route's local time.

    None for an event the sun does not have that day -- a polar day or night --
    which is unknown to a rider's plan rather than a time to guess at.
    """

    sunrise: time | None
    sunset: time | None
    civil_dusk: time | None


def sun_times(lat: float, lon: float, on: date, local: ZoneInfo) -> SunTimes:
    """Sunrise, sunset and the end of civil twilight at ``lat``/``lon`` on ``on``.

    The general sunrise algorithm the US Naval Observatory published in the
    *Almanac for Computers* (1990), as NOAA uses it: within a few minutes
    between the polar circles, which is the resolution a riding day is planned
    at. Each event is converted from UTC to ``local`` on the date itself, so
    daylight saving is the date's own.
    """
    return SunTimes(
        sunrise=_event(lat, lon, on, local, _SUNRISE_SUNSET_ZENITH, rising=True),
        sunset=_event(lat, lon, on, local, _SUNRISE_SUNSET_ZENITH, rising=False),
        civil_dusk=_event(lat, lon, on, local, _CIVIL_DUSK_ZENITH, rising=False),
    )


def _event(
    lat: float, lon: float, on: date, local: ZoneInfo, zenith: float, *, rising: bool
) -> time | None:
    def sin(deg: float) -> float:
        return math.sin(math.radians(deg))

    def cos(deg: float) -> float:
        return math.cos(math.radians(deg))

    day_of_year = on.timetuple().tm_yday
    lng_hour = lon / 15.0
    t = day_of_year + ((6.0 if rising else 18.0) - lng_hour) / 24.0
    mean_anomaly = 0.9856 * t - 3.289
    true_longitude = (
        mean_anomaly + 1.916 * sin(mean_anomaly) + 0.020 * sin(2 * mean_anomaly) + 282.634
    ) % 360.0
    right_ascension = math.degrees(math.atan(0.91764 * math.tan(math.radians(true_longitude))))
    right_ascension %= 360.0
    # Into the same quadrant as the true longitude, then into hours.
    right_ascension += (true_longitude // 90.0) * 90.0 - (right_ascension // 90.0) * 90.0
    right_ascension /= 15.0
    sin_dec = 0.39782 * sin(true_longitude)
    cos_dec = math.cos(math.asin(sin_dec))
    cos_hour = (cos(zenith) - sin_dec * sin(lat)) / (cos_dec * cos(lat))
    if not -1.0 <= cos_hour <= 1.0:
        return None  # the sun does not cross this zenith on this date here
    hour_angle = math.degrees(math.acos(cos_hour))
    if rising:
        hour_angle = 360.0 - hour_angle
    local_mean = hour_angle / 15.0 + right_ascension - 0.06571 * t - 6.622
    utc_hours = (local_mean - lng_hour) % 24.0
    moment = datetime.combine(on, time(0, 0), tzinfo=UTC) + timedelta(hours=utc_hours)
    return moment.astimezone(local).time().replace(second=0, microsecond=0)


def easter_sunday(year: int) -> dt.date:
    """Easter Sunday in the Gregorian calendar (the anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    weekday = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * weekday) // 433
    month = (h + weekday - 7 * m + 90) // 25
    return dt.date(year, month, (h + weekday - 7 * m + 33 * month + 19) % 32)
