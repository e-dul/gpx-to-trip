"""What the page shows at a moment: a function of what the run held then.

No server, no browser and no clock here, so it is tested on its own and would
serve a live run as it serves a recorded one. Figures come from the run's
documents and the package; nothing is computed here but which document is the
newest and where a drawing goes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace
from typing import Any, Literal

from pydantic import BaseModel
from recording import Document, Recording

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.report.content import stage_day_contents
from gpx_to_trip.report.map import report_maps, track_profile
from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.utils.geo import cumulative_distances_m, point_at_km

CLOSED = "close-run"
# What a command means to the rider; a command not named here is not shown.
STEPS = {
    "new-run": "Loaded your track",
    "find-places-along-route": "Searched for places along the route",
    "inspect-route": "Read the route",
    "save-request": "Saved your request",
    "resolve-stops": "Placed your stops on the route",
    "propose-stages": "Worked out the days",
    "select-variant": "Updated the days and nights",
    "rank-candidates": "Ranked places to stop",
    "prefetch-references": "Read about the places",
    "fit-stops": "Fitted stops into the day",
    "save-research-plan": "Prepared research",
    "merge-research": "Added research results",
    "save-plan": "Saved the plan",
    "validate-plan": "Checked the plan",
    "export-days": "Wrote the GPX files",
    "save-report": "Wrote the report",
    CLOSED: "Closed the run",
}
TOPICS = {"research-sights": "Sights", "research-services": "Food and shops"}


class Moment(BaseModel):
    """A point the playback stops at."""

    index: int
    at: datetime
    offset_s: float
    kind: Literal["rider", "planner", "work"]
    label: str


class ChatItem(BaseModel):
    """A message, or the work between two messages folded into one line."""

    kind: Literal["rider", "planner", "work"]
    at: datetime
    text: str = ""
    steps: list[str] = []
    notes: list[str] = []
    seconds: float = 0.0
    running: bool = False
    message: int | None = None  # the rider message this belongs to, for the debug view


class Worker(BaseModel):
    topic: str
    day: int | None
    started: datetime
    finished: datetime | None
    seconds: float


class Line(BaseModel):
    day: int
    points: list[tuple[float, float]]


class Stop(BaseModel):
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


class Night(BaseModel):
    name: str
    lat: float
    lon: float
    day: int


class Settlement(BaseModel):
    name: str
    rank: str
    lat: float
    lon: float


class MapView(BaseModel):
    """The route pane. ``key`` changes only when what is drawn does."""

    key: str
    stage: Literal["track", "proposed", "chosen", "planned"]
    lines: list[Line]
    stops: list[Stop] = []
    nights: list[Night] = []
    settlements: list[Settlement] = []
    days: list[int] = []
    profiles: dict[int, str] = {}  # day number to SVG, 0 the whole trip


class State(BaseModel):
    index: int
    chat: list[ChatItem]
    working: bool
    workers: list[Worker]
    map: MapView | None
    reports: list[int]


def moments(recording: Recording) -> list[Moment]:
    """Every message, and every command that means something to the rider, in time order."""
    found: list[tuple[datetime, str, str]] = [
        (m.at, m.role, _head(m.text)) for m in recording.messages if m.ends_turn
    ]
    last = None
    for command in recording.commands:
        step = STEPS.get(command.name)
        if step is not None and step != last:
            found.append((command.at, "work", step))
        last = step or last
    found += [
        (d.at, "work", f"{_topic(d)}: research done")
        for d in recording.documents
        if d.kind == "worker-result" and _brief(recording, d) is not None
    ]
    found.sort(key=lambda row: row[0])
    start = found[0][0] if found else recording.created_at
    return [
        Moment(index=i, at=at, offset_s=(at - start).total_seconds(), kind=kind, label=label)
        for i, (at, kind, label) in enumerate(found)
    ]


def state_at(recording: Recording, moment: Moment) -> State:
    at = moment.at
    items = chat(recording, at)
    held = [d for d in recording.documents if d.at <= at]
    return State(
        index=moment.index,
        chat=items,
        working=bool(items) and (items[-1].kind == "rider" or items[-1].running),
        workers=workers(recording, at),
        map=map_view(recording, held) if recording.created_at <= at else None,
        reports=[d.number for d in held if d.kind == "report"],
    )


def chat(recording: Recording, at: datetime) -> list[ChatItem]:
    """The conversation up to ``at``: what ends a turn is a message, the rest is folded.

    Work between two messages is one item, running where no message closed it.
    """
    items: list[ChatItem] = []
    said = [m for m in recording.messages if m.at <= at]
    done = [c for c in recording.commands if c.at <= at]
    rows: list[tuple[datetime, Any]] = [(m.at, m) for m in said] + [(c.at, c) for c in done]
    rows.sort(key=lambda row: row[0])
    work: ChatItem | None = None
    rider = -1
    previous = rows[0][0] if rows else at
    for when, row in rows:
        if hasattr(row, "role") and row.ends_turn:
            if work is not None:
                work.seconds = (when - work.at).total_seconds()
                work = None
            rider += row.role == "rider"
            items.append(ChatItem(kind=row.role, at=when, text=row.text, message=max(rider, 0)))
            previous = when
            continue
        if work is None:
            work = ChatItem(kind="work", at=previous, message=max(rider, 0))
            items.append(work)
        if hasattr(row, "role"):
            work.notes.append(row.text)
        else:
            step = STEPS.get(row.name)
            if step is not None and step not in work.steps[-1:]:
                work.steps.append(step)
    if work is not None:
        work.running = not any(c.name == CLOSED for c in done)
        work.seconds = (at - work.at).total_seconds()
    return [i for i in items if i.kind != "work" or i.steps or i.notes or i.running]


def workers(recording: Recording, at: datetime) -> list[Worker]:
    """The research workers: started with their brief, finished with their result."""
    results = {
        _job(d): d.at for d in recording.documents if d.kind == "worker-result" and d.at <= at
    }
    out = []
    for brief in recording.documents:
        if brief.kind != "brief" or brief.at > at:
            continue
        end = results.get(_job(brief))
        out.append(
            Worker(
                topic=TOPICS.get(brief.parameters["worker"], brief.parameters["worker"]),
                day=_day_of(recording, brief),
                started=brief.at,
                finished=end,
                seconds=((end or at) - brief.at).total_seconds(),
            )
        )
    return out


def map_view(recording: Recording, held: Sequence[Document]) -> MapView:
    """The route pane from the newest documents held.

    The track; the days proposed once there is a proposal; then the days and
    stops of the newer of the chosen variant and the saved plan. A proposal
    newer than the choice is not drawn: it is the planner's working copy until
    it is chosen.
    """
    newest = {d.kind: d for d in held}
    places = newest.get("places")
    base = newest.get("selection"), newest.get("plan")
    source = max((d for d in base if d is not None), key=lambda d: d.at, default=None)
    proposal = newest.get("stages") if source is None else None
    key = "|".join(d.path for d in (source or proposal, places) if d is not None) or "track"
    cache = recording._read
    if f"map:{key}" not in cache:
        cache[f"map:{key}"] = _draw(recording, key, source, proposal, places)
    return cache[f"map:{key}"]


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
    days: Sequence[Any] = ()
    contents = []
    if source is not None:
        days, request = _chosen_days(recording, source)
        contents = stage_day_contents(days, request)
    elif proposal is not None:
        days = _outline_days(recording.read(proposal.path))
    if not days:
        content = track_profile(track, discovery)
        return MapView(
            key=key,
            stage="track",
            lines=[Line(day=0, points=list(line)) for _, line in content.lines],
            settlements=settlements,
            profiles={0: profile_svg(content, "The whole track")},
        )
    # `report_maps` is written for a plan and reads only its days, which a
    # chosen variant holds in the same type.
    maps = report_maps(SimpleNamespace(days=days), contents, track, discovery)
    cumulative = cumulative_distances_m(track)
    return MapView(
        key=key,
        stage="proposed" if source is None else "planned" if source.kind == "plan" else "chosen",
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


def _outline_days(stages: dict[str, Any]) -> list[SimpleNamespace]:
    """The first split offered, as days: the nights are areas, not yet the rider's choice."""
    outline = (stages.get("outline") or [None])[0]
    if outline is None:
        return []
    last = outline["days"][-1]["day"]
    names = {area["area_id"]: area["name"] for area in stages["areas"]}
    return [
        SimpleNamespace(
            day=day["day"],
            start_km=day["from_km"],
            end_km=day["to_km"],
            stops=(),
            overnight=SimpleNamespace(area=names[day["night"]])
            if day.get("night") and day["day"] != last
            else None,
        )
        for day in outline["days"]
    ]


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


def _job(document: Document) -> tuple[str, int]:
    return document.parameters["worker"], document.parameters["research_plan"]


def _brief(recording: Recording, result: Document) -> Document | None:
    """The brief a result answers; none where the planner filed the result itself."""
    return next(
        (d for d in recording.documents if d.kind == "brief" and _job(d) == _job(result)), None
    )


def _day_of(recording: Recording, document: Document) -> int | None:
    number = document.parameters["research_plan"]
    plan = next(
        (d for d in recording.documents if d.kind == "research-plan" and d.number == number), None
    )
    return recording.read(plan.path).get("day") if plan is not None else None


def _topic(document: Document) -> str:
    return TOPICS.get(document.parameters["worker"], document.parameters["worker"])


def _head(text: str) -> str:
    line = text.strip().splitlines()[0]
    return line if len(line) <= 90 else line[:89] + "…"
