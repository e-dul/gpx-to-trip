"""The route at a moment, as the planner's last message left it (D-117)."""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace
from typing import Any, Literal

from pydantic import Field, ValidationError

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.report.content import stage_day_contents
from gpx_to_trip.report.map import report_maps, track_profile
from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.utils.geo import cumulative_distances_m, point_at_km
from gpx_to_trip_web.library.recording import Document, Recording
from gpx_to_trip_web.shown import Shown

# The line a day opens with in the chat, its length in it: `report.day_view`
# writes it, and the planner quotes it, at times in brackets of its own.
DAY_LINE = re.compile(r"^[#* ]*Day (\d+)\b.*\d km\b", re.MULTILINE)


class Line(Shown):
    day: int
    points: list[tuple[float, float]]


class Stop(Shown):
    day: int
    number: int
    name: str
    kind: str
    lat: float
    lon: float
    at_km: float
    arrival: str | None
    minutes: float | None
    yours: bool


class Night(Shown):
    name: str
    lat: float
    lon: float
    day: int


class Area(Shown):
    """An overnight area the rider may choose; ``Night`` is one they chose."""

    name: str
    lat: float
    lon: float


class Settlement(Shown):
    name: str
    rank: str
    lat: float
    lon: float


class MapView(Shown):
    """The route pane. ``key`` changes only when what is drawn does.

    ``drafts``: the days drawn that no message has put to the rider yet.
    """

    key: str
    stage: Literal["track", "offered", "chosen", "planned", "unreadable"]
    lines: list[Line]
    stops: list[Stop] = Field(default_factory=list)
    nights: list[Night] = Field(default_factory=list)
    offered: list[Area] = Field(default_factory=list)
    settlements: list[Settlement] = Field(default_factory=list)
    days: list[int] = Field(default_factory=list)
    drafts: list[int] = Field(default_factory=list)
    profiles: dict[int, str] = Field(default_factory=dict)  # day number to SVG, 0 the whole trip


def map_view(recording: Recording, at: datetime) -> MapView:
    """The route pane from what the run held at the planner's last message before ``at``.

    The track; the areas offered for the nights once there is a proposal; then
    the days and stops of the newer of the chosen variant and the saved plan.
    A proposal newer than the choice is not drawn: it is the planner's working
    copy until it is chosen.
    """
    said = [m for m in recording.messages if m.role == "planner" and m.ends_turn and m.at <= at]
    held = [d for d in recording.documents if said and d.at <= said[-1].at]
    newest = {d.kind: d for d in held}
    places = newest.get("places")
    base = newest.get("selection"), newest.get("plan")
    source = max((d for d in base if d is not None), key=lambda d: d.at, default=None)
    proposal = newest.get("stages") if source is None else None
    key = "|".join(d.path for d in (source or proposal, places) if d is not None) or "track"
    view = recording.keep(f"map:{key}", lambda: _drawn(recording, key, source, proposal, places))
    if view.stage != "chosen":
        return view
    shown = {int(day) for message in said for day in DAY_LINE.findall(message.text)}
    drafts = [day for day in view.days if day not in shown]
    if not drafts:
        return view
    return view.model_copy(update={"key": f"{key}|drafts {drafts}", "drafts": drafts})


def _drawn(
    recording: Recording,
    key: str,
    source: Document | None,
    proposal: Document | None,
    places: Document | None,
) -> MapView:
    """The route, or the track alone where another version's documents no longer read."""
    try:
        return _draw(recording, key, source, proposal, places)
    except (KeyError, TypeError, ValidationError):
        if source is None and proposal is None:
            raise
        track = _draw(recording, key, None, None, None)
        return track.model_copy(update={"stage": "unreadable"})


def _draw(
    recording: Recording,
    key: str,
    source: Document | None,
    proposal: Document | None,
    places: Document | None,
) -> MapView:
    track = recording.track
    discovery = recording.read(places.path) if places is not None else None
    settlements = _settlements(discovery)
    cumulative = cumulative_distances_m(track)
    if source is None:
        areas = _offered(recording.read(proposal.path)) if proposal is not None else []
        content = track_profile(track, discovery)
        return MapView(
            key=key,
            stage="offered" if areas else "track",
            lines=[Line(day=0, points=list(line)) for _, line in content.lines],
            offered=[
                Area(
                    name=area["name"],
                    **_coordinates(point_at_km(track, cumulative, area["night_km"])),
                )
                for area in areas
            ],
            settlements=settlements,
            profiles={0: profile_svg(content, "The whole track")},
        )
    days, request = _chosen_days(recording, source)
    contents = stage_day_contents(days, request)
    # `report_maps` is written for a plan and reads only its days, which a
    # chosen variant holds in the same type.
    maps = report_maps(SimpleNamespace(days=days), contents, track, discovery)
    return MapView(
        key=key,
        stage="planned" if source.kind == "plan" else "chosen",
        lines=[Line(day=day, points=list(line)) for day, line in maps[0].lines],
        stops=_stops(contents, days, track, cumulative, discovery),
        nights=[
            Night(
                name=day.overnight.area,
                day=day.day,
                **_coordinates(point_at_km(track, cumulative, day.end_km)),
            )
            for day in days
            if day.overnight is not None
        ],
        settlements=settlements,
        days=[day.day for day in days],
        # Drawn as the whole trip's, so a day keeps its colour from the map.
        profiles={m.day or 0: profile_svg(replace(m, day=None), "Height profile") for m in maps},
    )


def _chosen_days(recording: Recording, source: Document) -> tuple[list[DayPlan], TripRequest]:
    if source.kind == "plan":
        document = recording.read(source.path)
        return (
            [DayPlan.model_validate(day) for day in document["days"]],
            TripRequest.model_validate(document["request"]),
        )
    chosen = recording.read(source.path)["variant_id"]
    stages = recording.read(next(p for p in source.derived_from if p.startswith("stages/stages")))
    variant = next(v for v in stages["variants"] if v["variant_id"] == chosen)
    request = recording.read(stages["request_record"])["request"]
    return (
        [DayPlan.model_validate(day) for day in variant["days"]],
        TripRequest.model_validate(request),
    )


def _offered(stages: dict[str, Any]) -> list[dict[str, Any]]:
    """The areas the outline and the splits the rider weighs put to them (D-104), in route order.

    Each night's own area and the ones before and after it: `stages` holds every
    area of the route, most of them in no split.
    """
    named: set[str] = set()
    for split in [*(stages.get("outline") or ()), *(stages.get("asked_splits") or ())]:
        named.update(split["nights"])
        for night in split["other_areas"]:
            named.update(o["area_id"] for o in (night["before"], night["after"]) if o)
    areas = [area for area in stages["areas"] if area["area_id"] in named]
    return sorted(areas, key=lambda area: area["night_km"])


def _stops(contents, days, track, cumulative, discovery) -> list[Stop]:
    """Every stop, numbered as the report numbers it, at the place itself where it is mapped."""
    register = {
        f"{p['osm_type']}/{p['osm_id']}": (p["lat"], p["lon"])
        for p in (discovery or {}).get("places") or ()
    }
    planned = {(day.day, stop.name, stop.at_km): stop for day in days for stop in day.stops}
    out = []
    for day in contents:
        for number, row in enumerate(day.stops, start=1):
            if row.at_km is None:
                continue
            stop = planned[(day.day, row.name, row.at_km)]
            place = register.get(stop.placement.place_ref) if stop.placement else None
            where = (
                {"lat": place[0], "lon": place[1]}
                if place
                else _coordinates(point_at_km(track, cumulative, row.at_km))
            )
            out.append(
                Stop(
                    day=day.day,
                    number=number,
                    name=row.name,
                    kind=str(row.kind),
                    at_km=row.at_km,
                    arrival=str(row.arrival) if row.arrival is not None else None,
                    minutes=row.minutes,
                    yours=stop.minutes_origin == "rider",
                    **where,
                )
            )
    return out


def _settlements(discovery: dict[str, Any] | None) -> list[Settlement]:
    return [
        Settlement(name=p["name"], rank=p["tags"]["place"], lat=p["lat"], lon=p["lon"])
        for p in (discovery or {}).get("places") or ()
        if p["category"] == "settlement"
        and p.get("name")
        and p["tags"].get("place") in ("city", "town", "village")
    ]


def _coordinates(point) -> dict[str, float]:
    return {"lat": point.lat, "lon": point.lon}
