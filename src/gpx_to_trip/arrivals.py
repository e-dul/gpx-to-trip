"""When the rider reaches each stop of a day, from the day's own figures.

``arrival_times`` reads the riding start, the riding hours a stop falls after
and what the rider has already spent by then, the stop additions included
(D-38, D-39). ``decided_arrival`` reads the same for a stop a decision placed,
which is not in the day's own list, and ``day_start`` is the day's own start.
An arrival nothing derived is unknown (D-04), never placed at the start.

Pure: the day, the legs and their times come in as values.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from typing import Any

from .clock import add_hours
from .legs import Leg, riding_h_at_km

__all__ = [
    "arrival_times",
    "day_start",
    "decided_arrival",
    "order_mark",
]


def arrival_times(
    day: Mapping[str, Any],
    date: dt.date | None = None,
    legs: Sequence[Leg] = (),
    leg_times: Sequence[float] = (),
) -> dict[int, dt.datetime | dt.time]:
    """When the rider reaches each of the day's stops, by its index.

    From the day's own figures and nothing else: the riding start, the riding
    hours the stop falls after, and everything the rider has already spent by
    the time they get there. A stop the day gives no ``after_h`` is absent from
    the result rather than placed at the start -- an arrival nothing derived is
    unknown (D-04), and an unknown arrival reads every candidate's hours as
    unknown.

    What is spent before a stop is the day's earlier breaks **and its stop
    additions** (D-38): a researched visit taken at km 10 is an hour the rider
    has spent by km 30, and a day's additions are a separate list from its
    stops, so reading the stops alone reported an hour the rider passes well
    before. An addition counts where it is strictly earlier than the stop, so
    at one position the break comes first and the rider's lines after it
    (D-39); those follow each other by ``place_day_stops``' running total, and
    no stop counts its own minutes. Which is earlier is read from the position
    where the legs give one (``order_mark``), never from a rounded
    ``after_h``, which the clock alone reads. An addition done before or after
    the ride is already in ``riding_start_time`` or after every break, so
    neither is counted here.

    An addition whose riding mark cannot be derived -- no ``after_h``, and no
    ``at_km`` to read against ``legs`` -- makes **every** arrival unknown and
    the result empty. The day holds minutes spent at a position nothing
    recorded, and an arrival that cannot count them is not a figure.

    ``riding_start_time`` is preferred over ``start_time`` where the day has
    one, because a before-ride activity pushes every arrival after it back
    (D-39). With a ``date`` the result is a full moment, so a weekday or a
    month in a mapped value can be read; without one it is the hour alone.
    """
    started = day.get("riding_start_time") or day.get("start_time")
    if not isinstance(started, str):
        return {}
    try:
        start = dt.time.fromisoformat(started)
    except ValueError:
        return {}

    additions = _addition_marks(day, legs, leg_times)
    if additions is None:
        return {}

    stops = [stop for stop in (day.get("stops") or []) if isinstance(stop, dict)]
    order = sorted(
        (
            (position_h, index, stop)
            for index, stop in enumerate(stops)
            if isinstance(stop.get("after_h"), int | float)
            and (position_h := order_mark(stop, legs, leg_times)) is not None
        ),
        key=lambda entry: entry[:2],
    )
    arrivals: dict[int, dt.datetime | dt.time] = {}
    spent_min = 0.0
    for position_h, index, stop in order:
        mark = float(stop["after_h"])
        before_min = spent_min + sum(minutes for at_h, minutes in additions if at_h < position_h)
        clock, rollover = add_hours(start, mark + before_min / 60.0)
        arrivals[index] = (
            dt.datetime.combine(date + dt.timedelta(days=rollover), clock)
            if date is not None
            else clock
        )
        duration = stop.get("duration_min")
        spent_min += float(duration) if isinstance(duration, int | float) else 0.0
    return arrivals


def _addition_marks(
    day: Mapping[str, Any],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
) -> list[tuple[float, float]] | None:
    """The riding mark and minutes of each addition that breaks up the riding.

    ``None`` where one of them cannot be placed, which makes the day's arrivals
    unknown rather than optimistic: the minutes are spent either way.

    An addition carries ``at_km`` rather than a riding mark, because the day it
    is named beside is budgeted without the legs (D-38). Where the legs are at
    hand the mark is read from the position, the same inverse a matched stop
    uses; where they are not, an ``after_h`` the caller stated is taken as
    given.
    """
    marks: list[tuple[float, float]] = []
    for entry in day.get("stop_additions") or []:
        if not isinstance(entry, dict):
            continue
        # Before the ride it is already in riding_start_time, and after it no
        # break follows; the visits after it follow each other by the running
        # total of ``place_day_stops``.
        if entry.get("position") in ("before_ride", "after_ride"):
            continue
        minutes = entry.get("minutes")
        if not isinstance(minutes, int | float) or not minutes:
            continue
        mark = order_mark(entry, legs, leg_times)
        if mark is None:
            return None
        marks.append((mark, float(minutes)))
    return marks


def order_mark(
    entry: Mapping[str, Any], legs: Sequence[Leg], leg_times: Sequence[float]
) -> float | None:
    """The riding hour a stop's order along the day is read from.

    Its position's where the legs give one, so two stops at one position tie
    exactly whatever their ``after_h`` was rounded to, and the order is the
    rows'; else the ``after_h`` stated.
    """
    at_km = entry.get("at_km")
    if legs and isinstance(at_km, int | float):
        return riding_h_at_km(float(at_km), legs, leg_times)
    after_h = entry.get("after_h")
    return float(after_h) if isinstance(after_h, int | float) else None


def day_start(
    day: Mapping[str, Any], date: dt.date | None, after_min: float = 0.0
) -> dt.datetime | dt.time | None:
    """The day's own start, ``after_min`` later; None where the day states none."""
    started = day.get("start_time")
    if not isinstance(started, str):
        return None
    try:
        clock, rollover = add_hours(dt.time.fromisoformat(started), after_min / 60.0)
    except ValueError:
        return None
    return dt.datetime.combine(date + dt.timedelta(days=rollover), clock) if date else clock


def decided_arrival(
    mark: float | None,
    earlier_min: float,
    day: Mapping[str, Any],
    date: dt.date | None,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
) -> dt.datetime | dt.time | None:
    """When the rider reaches a decided stop, from the day's own figures.

    The stop is not in the day's own list, so it is read at ``mark``, the
    riding hour of its position (``order_mark``); None is unknown.
    ``earlier_min`` is what the rider's lines taken before it at that position
    take.
    """
    if mark is None:
        return None
    # Every stop earlier in the day counts, because the rider has already spent
    # those minutes by the time they get here. A probe holding this stop alone
    # reads the riding time as the arrival and so reports an hour the rider
    # passes well before: on a recorded run it put a stop at the end of a
    # 64 km day at 13:52 rather than 14:51, which is a different answer from
    # the same mapped opening hours.
    probe_stops = [
        *(entry for entry in (day.get("stops") or []) if isinstance(entry, dict)),
        # After the breaks at that position, and then after the lines before it.
        {"after_h": mark, "duration_min": earlier_min},
        {"after_h": mark, "duration_min": 0.0},
    ]
    probe = {**day, "stops": probe_stops}
    return arrival_times(probe, date, legs, leg_times).get(len(probe_stops) - 1)
