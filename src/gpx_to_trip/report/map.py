"""The report's maps as data: the track, the stops, the days' ends and the towns, no drawing.

A map of the whole trip, and on a plan of several days one per day beside
its day plan. Drawn offline on a blank ground from the run's own track, so
no tile or fetch is needed and the map holds only what the run established:
every stop is put on the track at its km (a stop's own place may lie off
it), numbered in its day's timeline order; each day's end is marked; towns
and cities from discovery's settlement query are named for orientation, and
each day's start and end is named whatever its kind (a night in a village).
A settlement mapped twice, as a point and an outline, is named once.

A day has a height profile where the track has heights for at least half
its km (``profiled``); the whole trip's, where every day has one.
"""

from __future__ import annotations

import bisect
from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.places import LABEL_CATEGORIES, SETTLEMENT_RADIUS_M
from gpx_to_trip.constants.route import MIN_FLAT_STRETCH_KM
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.settlements import majority_town
from gpx_to_trip.types.report import DayContent, MapContent, MapEnd, MapLabel, MapStop
from gpx_to_trip.utils.geo import (
    Point,
    cumulative_distances_m,
    haversine_m,
    point_at_km,
    unmeasured_stretches,
)

# The kinds of settlement a map names for orientation: about one a 20 km on
# the recorded runs, one to three on a day's map (owner, 2026-12-19).
_TOWN_KINDS = ("city", "town")

# How far from a day's start or end a settlement may be to name it, and how
# many vertices a map's line keeps across its width: about one a pixel.
_NAME_WITHIN_M = 3000.0
_VERTICES = 800


def report_maps(
    plan: Plan,
    days: Sequence[DayContent],
    points: Sequence[Point],
    discovery: Mapping[str, Any] | None,
) -> tuple[MapContent, ...]:
    """The whole trip's map, then one per day where the plan has several.

    ``points`` is the run's track, the one the plan's km are measured on;
    ``days`` the report's own day rows, whose order numbers the stops.
    ``discovery`` gives the settlements to name; without it the map names
    only the nights.
    """
    if len(points) < 2 or not plan.days:
        return ()
    cumulative = cumulative_distances_m(points)
    settlements = _settlements(discovery)
    addresses = _addresses(discovery)
    rows = {day.day: day for day in days}
    several = len(plan.days) > 1
    first = plan.days[0]
    start = _end_name(settlements, addresses, point_at_km(points, cumulative, first.start_km))
    # A day's start is the night before it, named as that night is.
    starts = [start] + [
        before.overnight.area
        if before.overnight is not None
        else _end_name(settlements, addresses, point_at_km(points, cumulative, before.end_km))
        for before in plan.days[:-1]
    ]
    maps = [
        _map(
            None,
            plan.days,
            start,
            rows,
            points,
            cumulative,
            settlements,
            addresses,
            numbered=not several,
        )
    ]
    if several:
        maps += [
            _map(
                day.day,
                [day],
                name,
                rows,
                points,
                cumulative,
                settlements,
                addresses,
                numbered=True,
            )
            for day, name in zip(plan.days, starts, strict=True)
        ]
    return tuple(maps)


def _map(
    scope: int | None,
    plan_days: Sequence[DayPlan],
    start: str | None,
    rows: Mapping[int, DayContent],
    points: Sequence[Point],
    cumulative: Sequence[float],
    settlements: Sequence[Mapping[str, Any]],
    addresses: Sequence[tuple[Point, str]],
    *,
    numbered: bool,
) -> MapContent:
    lines, heights, flat, stops, ends, named = [], [], [], [], [], []
    covered = 0

    def at(km: float) -> Point:
        return point_at_km(points, cumulative, km)

    if start is not None:
        begin = at(plan_days[0].start_km)
        named.append(MapLabel(start, begin.lat, begin.lon, True, plan_days[0].start_km))
    for day in plan_days:
        kept = thinned(cumulative, day.start_km, day.end_km)
        lines.append((day.day, tuple((points[i].lat, points[i].lon) for i in kept)))
        row = rows.get(day.day)
        if row is None or profiled(row):
            covered += 1
            runs = _height_runs(points, cumulative, kept)
            heights += [(day.day, run) for run in runs if len(run) > 1]
            if row is not None:
                flat += [(day.day, a, b) for a, b in row.flat_km or ()]
        for number, stop in enumerate(row.stops if row is not None else (), start=1):
            if stop.at_km is not None:
                place = at(stop.at_km)
                stops.append(
                    MapStop(number if numbered else None, place.lat, place.lon, stop.at_km)
                )
        end = at(day.end_km)
        ends.append(MapEnd(day.day, end.lat, end.lon, day.end_km))
        name = (
            day.overnight.area
            if day.overnight is not None
            else _end_name(settlements, addresses, end)
        )
        if name is not None:
            named.append(MapLabel(name, end.lat, end.lon, True, day.end_km))
    named += _towns(settlements, (plan_days[0].start_km, plan_days[-1].end_km), named)
    whole = covered == len(lines) and bool(heights)
    return MapContent(
        scope,
        tuple(lines),
        tuple(stops),
        tuple(ends),
        tuple(named),
        tuple(heights) if whole else (),
        tuple(flat) if whole else (),
    )


def _settlements(discovery: Mapping[str, Any] | None) -> list[Mapping[str, Any]]:
    """A discovery pass's named settlements, the places a map may name."""
    return [
        place
        for place in (discovery or {}).get("places") or []
        if place.get("category") == "settlement" and place.get("name")
    ]


def _towns(
    settlements: Sequence[Mapping[str, Any]], span: tuple[float, float], named: Sequence[MapLabel]
) -> list[MapLabel]:
    """The cities and towns within ``span`` km a map names for orientation, none named twice."""
    taken = {label.name for label in named}
    out = []
    for place in settlements:
        name = place["name"]
        if (
            place.get("tags", {}).get("place") in _TOWN_KINDS
            and span[0] <= float(place.get("at_km", -1)) <= span[1]
            and name not in taken
        ):
            taken.add(name)
            out.append(
                MapLabel(
                    name, float(place["lat"]), float(place["lon"]), False, float(place["at_km"])
                )
            )
    return out


def track_profile(
    points: Sequence[Point], discovery: Mapping[str, Any] | None = None
) -> MapContent:
    """The whole track as one day, no stop: the dev page's §2, and the track before a plan.

    Its stretches with no height are the report's (D-09): those of
    ``MIN_FLAT_STRETCH_KM`` or more, drawn at the level held. With
    ``discovery`` it names the settlements nearest its start and end, and the
    cities and towns between, as the report's maps do; without, none.
    """
    if len(points) < 2:
        return MapContent(None, (), (), (), ())
    cumulative = cumulative_distances_m(points)
    kept = thinned(cumulative, 0.0, cumulative[-1] / 1000.0)
    runs = _height_runs(points, cumulative, kept)
    flat = tuple(
        (1, a, b)
        for a, b in unmeasured_stretches(points, cumulative)
        if round(b - a, 6) >= MIN_FLAT_STRETCH_KM
    )
    line = tuple((points[i].lat, points[i].lon) for i in kept)
    heights = tuple((1, run) for run in runs if len(run) > 1)
    named: list[MapLabel] = []
    if discovery is not None:
        settlements = _settlements(discovery)
        addresses = _addresses(discovery)
        length = cumulative[-1] / 1000.0
        for km, point in ((0.0, points[0]), (length, points[-1])):
            name = _end_name(settlements, addresses, point)
            if name is not None and name not in {label.name for label in named}:
                named.append(MapLabel(name, point.lat, point.lon, True, km))
        named += _towns(settlements, (0.0, length), named)
    return MapContent(None, ((1, line),), (), (), tuple(named), heights, flat if heights else ())


def profiled(day: DayContent) -> bool:
    """Whether the day's track has heights for at least half its km, so a profile is drawn."""
    return 2 * sum(b - a for a, b in day.flat_km or ()) <= day.distance_km


def _addresses(discovery: Mapping[str, Any] | None) -> list[tuple[Point, str]]:
    """Where each place with a town in its address is, and the town, an object once."""
    found = {
        (p.get("osm_type"), p.get("osm_id")): (
            Point(lat=float(p["lat"]), lon=float(p["lon"])),
            p["contact"]["addr:city"],
        )
        for p in (discovery or {}).get("places") or []
        if p.get("category") not in LABEL_CATEGORIES and (p.get("contact") or {}).get("addr:city")
    }
    return list(found.values())


def _end_name(
    settlements: Sequence[Mapping[str, Any]], addresses: Sequence[tuple[Point, str]], point: Point
) -> str | None:
    """What a day's start or end is called: the nearest settlement, else its addresses' town."""
    return _nearest(settlements, point) or majority_town(
        city for at, city in addresses if haversine_m(point, at) <= SETTLEMENT_RADIUS_M
    )


def _nearest(settlements: Sequence[Mapping[str, Any]], point: Point) -> str | None:
    """The settlement nearest ``point``, of any kind, if one is close enough to name it."""
    best, best_m = None, _NAME_WITHIN_M
    for place in settlements:
        metres = haversine_m(point, Point(lat=float(place["lat"]), lon=float(place["lon"])))
        if metres < best_m:
            best, best_m = place["name"], metres
    return best


def thinned(cumulative: Sequence[float], from_km: float, to_km: float) -> list[int]:
    """The track's points between two km, thinned to about one a pixel of the map's width."""
    lo = max(bisect.bisect_left(cumulative, from_km * 1000.0) - 1, 0)
    hi = min(bisect.bisect_right(cumulative, to_km * 1000.0) + 1, len(cumulative))
    step = max(1, (hi - lo) // _VERTICES)
    kept = list(range(lo, hi, step))
    if kept[-1] != hi - 1:
        kept.append(hi - 1)
    return kept


def _height_runs(
    points: Sequence[Point], cumulative: Sequence[float], kept: Sequence[int]
) -> list[tuple[tuple[float, float], ...]]:
    """The kept points' heights as (km, metres), split where the track records none.

    A stretch without heights is a break in the profile, never a line drawn
    straight across it.
    """
    runs: list[tuple[tuple[float, float], ...]] = []
    run: list[tuple[float, float]] = []
    for i in kept:
        if points[i].ele is None:
            if run:
                runs.append(tuple(run))
            run = []
        else:
            run.append((cumulative[i] / 1000.0, points[i].ele))
    if run:
        runs.append(tuple(run))
    return runs
