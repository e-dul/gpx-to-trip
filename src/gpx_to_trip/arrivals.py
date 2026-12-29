"""When the rider reaches each stop of a day, from the day's own figures.

``DayClock`` is the day's clock as a pass over its stops in the order they are
reached (D-86): an arrival is the riding time to the stop's own position, the
ride back from the night the day starts at included (D-49), plus
what the rider has spent at every stop before it -- its minutes and its detour
-- plus half its own detour, the ride out to it. The day's stop additions are
the rider's lines' minutes, counted where strictly earlier (D-38, D-39). An
arrival nothing derived is unknown (D-04), never placed at the start.

Pure: the day, the legs and their times come in as values.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.legs import riding_h_at_km
from gpx_to_trip.types.route import Leg
from gpx_to_trip.utils.clock import Moment, add_hours_up, read_clock

__all__ = ["DayClock", "order_mark"]


class DayClock:
    """The day's clock, advanced by the placement pass as it passes each stop.

    ``spent_min`` is what the stops already passed took beyond the stop
    additions: a break's minutes, and every stop's detour. The pass reads an
    arrival with ``at`` before it passes a stop and calls ``passed`` after,
    so no stop counts its own minutes and each counts half its own detour,
    given as ``extra_min``.

    ``riding_start_time`` is preferred over ``start_time`` where the day has
    one, because a before-ride activity pushes every arrival after it back
    (D-39). With a ``date`` an arrival is a full moment, so a weekday or a
    month in a mapped value can be read; without one it is the hour alone.

    ``start_leg_h`` is the ride back to the route from the night the day
    starts at (D-49): ridden after any before-ride activity, which is at the
    night's town, and before the first kilometre the legs measure, so every
    arrival on the ride and after it comes that much later.

    The closest existing type is the day's schedule mapping itself, which
    holds marks and minutes but not the order the stops are passed in nor
    what each one's place cost: the total here is only right when it is
    advanced in that order, one stop at a time.

    An addition whose riding mark cannot be derived -- no ``after_h``, and no
    ``at_km`` to read against the legs -- makes **every** arrival on the ride
    unknown: the day holds minutes spent at a position nothing recorded, and an
    arrival that cannot count them is not a figure.
    """

    def __init__(
        self,
        day: Mapping[str, Any],
        date: dt.date | None = None,
        legs: Sequence[Leg] = (),
        leg_times: Sequence[float] = (),
        start_leg_h: float = 0.0,
    ) -> None:
        self.date = date
        self.start_leg_h = start_leg_h
        self.legs = legs
        self.leg_times = leg_times
        self.ride_start = _clock(day.get("riding_start_time") or day.get("start_time"))
        self.day_start = _clock(day.get("start_time"))
        self.additions = _addition_marks(day, legs, leg_times)
        self.spent_min = 0.0

    def riding_h(self, at_km: float | None, after_h: float | None = None) -> float | None:
        """The riding hour of a position: read off the legs, else ``after_h`` as given."""
        if self.legs and at_km is not None:
            reached = riding_h_at_km(at_km, self.legs, self.leg_times)
            if reached is not None:
                return reached
        return after_h

    def at(self, riding_h: float | None, extra_min: float = 0.0) -> Moment | None:
        """When a stop at ``riding_h`` of riding is reached, ``extra_min`` past the pass's total.

        The additions count where strictly earlier: at one position the break
        comes first and the rider's lines after it (D-39), which follow each
        other by the minutes the caller gives in ``extra_min``.
        """
        if self.ride_start is None or self.additions is None or riding_h is None:
            return None
        before_min = (
            self.spent_min
            + sum(minutes for at_h, minutes in self.additions if at_h < riding_h)
            + extra_min
        )
        return self._moment(self.ride_start, self.start_leg_h + riding_h + before_min / 60.0)

    def at_start(self, extra_min: float = 0.0) -> Moment | None:
        """A stop before the ride, reached when the day starts (D-39), ``extra_min`` on.

        Their minutes are already in ``riding_start_time``; what the pass has
        spent by then is the detours of the visits before it.
        """
        if self.day_start is None:
            return None
        return self._moment(self.day_start, (self.spent_min + extra_min) / 60.0)

    def passed(self, minutes: float = 0.0, detour_min: float = 0.0) -> None:
        """Count a stop the rider has left: its minutes where no addition holds them, its detour."""
        self.spent_min += minutes + detour_min

    def _moment(self, start: dt.time, hours: float) -> Moment:
        # Rounded up as the schedule's own times are (D-74): an after-ride stop
        # written a minute before the riding ends would read as reached on it.
        clock, rollover = add_hours_up(start, hours)
        if self.date is None:
            return clock
        return dt.datetime.combine(self.date + dt.timedelta(days=rollover), clock)


def _clock(value: Any) -> dt.time | None:
    if not isinstance(value, str):
        return None
    try:
        return read_clock(value)
    except ValueError:
        return None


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
        # break follows; the visits after it follow each other by the minutes
        # the pass gives.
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
