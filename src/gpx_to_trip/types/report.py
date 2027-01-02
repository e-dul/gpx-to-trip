"""The report's content core: what a report holds, with no markup (procedure §9).

``ReportContent`` is the whole of it, built by ``report.content`` from the
run's documents and laid out by ``report.markdown``; nothing here is worded
for the rider. Each value has one of §9's six provenance classes
(``Provenance``): the class of a kind of figure that has one is
``constants.result.FIELD_PROVENANCE``'s legend, and a value whose class
varies carries its own beside it (``StopRow.minutes_class``).
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from gpx_to_trip.models.base import StopVerdict
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.request import DailyLimits
from gpx_to_trip.models.research import ClaimFinding
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import DenseArea, LocalFactCited, StretchBackups
from gpx_to_trip.types.research import DoneFor
from gpx_to_trip.types.stops import EffortModelMinutes

# §9's six provenance classes: every figure and statement in a report has one.
Provenance = Literal[
    "user-provided",
    "calculated",
    "estimated",
    "source-reported",
    "model recommendation",
    "unverified",
]


@dataclass(frozen=True)
class AreaOffer:
    """What an area stop's stretch offers, put to the rider as a choice (D-16).

    The closest existing type is the plan's ``StopSpan`` with the stop's
    ``alternatives``, and it cannot hold the invariant this exists for: **the
    area stop whole, with no prose asked for it** -- the stretch, the count
    of its category and the options ranked, each by name and km, so a
    renderer writes the choice without the agent.
    """

    from_km: float
    to_km: float
    category: str
    count: int
    options: tuple[tuple[str, float | None], ...]


@dataclass(frozen=True)
class InsideRow:
    """A place to see during a stop, with what research found on it (D-83).

    The closest existing type is :class:`ResearchedStop`, and it cannot hold
    the invariant this exists for: **a place with no minutes, arrival or
    verdict of its own**, seen within its stop's. ``hours``, ``access`` and
    ``visit_minutes`` are the merged findings that say something for the
    day's date; ``identity`` a worker's words on what the place is and
    ``wikipedia_line`` its article's, each held only where nothing better
    is. ``research`` tells one searched for in vain from one never
    researched. ``source_ids`` are what the row's words rest on, which the
    register cites.
    """

    name: str | None
    called: str
    research: Literal["found", "nothing_found", "none"]
    hours: ClaimFinding | None
    access: ClaimFinding | None
    visit_minutes: ClaimFinding | None
    identity: ClaimFinding | None
    wikipedia_line: str | None
    source_ids: tuple[str, ...]


@dataclass(frozen=True)
class StopRow:
    """One stop of a day as the report lists it, every value read from the plan.

    The closest existing type is :class:`PlannedStop`, and it cannot hold the
    invariant this exists for: **a row that holds no figure the plan does not**
    -- the arrival and minutes as saved, the provenance of the minutes, and
    whether the stop falls before or after the riding, which the plan says
    only through the schedule's off-ride window.

    ``name`` is the plan's; ``kind`` and ``position`` (a stop §3.1 resolved
    to a position with no name of its own) are what a renderer words it
    with, and ``area`` what an area stop's stretch offers. Such a position is
    called by its kind and ``settlement``, the town the rider's line placed it
    in, else by its kind and km: never by the rider's line, whose text holds
    the minutes and the rider's notes (RP-6). A position the reading named by
    its subject («Window Rock») is called by that name, as a place is. ``owner`` is whose
    stop it is: the rider's where it answers a request line (its
    ``candidate_id``), else the planner's. ``what`` is what the stop's place
    is as its tags say (``PlannedStop.what``), worded beside the name.
    ``minutes_origin`` is the plan's
    (D-90) and ``minutes_class`` its class. ``verdict`` and ``tiers`` are a
    researched stop's D-29 verdict and the tiers of the sources it cites;
    None and empty for one not researched.
    """

    arrival: str | None
    at_km: float | None
    name: str
    kind: str
    position: bool
    what: str | None
    settlement: str | None
    area: AreaOffer | None
    owner: Literal["rider", "planner"]
    minutes: float
    minutes_origin: str | None
    minutes_class: Provenance
    detour_min: float | None
    riding: Literal["before", "during", "after"]
    verdict: StopVerdict | None
    tiers: tuple[str, ...]
    # The rider's word for the place, shown before its name, and how many
    # places the stop holds to see (D-83).
    called: str | None = None
    inside_count: int = 0


@dataclass(frozen=True)
class OvernightRow:
    """The night a day ends at, as its timeline's last row (D-103).

    The closest existing type is the plan's ``OvernightArea``, and it cannot
    hold the invariant this exists for: **the night with what the rider
    needs to judge it** -- the ride out to it and back (``offset_m``, the
    straight line from the track), the places to stay mapped and none
    booked, who published the sources it cites (a source's title where it
    names no publisher), each once, and its uncertainties.
    """

    area: str
    at_km: float | None
    offset_m: float | None
    candidates: int | None
    sources: tuple[str, ...]
    uncertainties: tuple[str, ...]


@dataclass(frozen=True)
class ServiceGap:
    """A day's longest stretch with no place of one category: no shop, or nowhere to eat.

    The closest existing type is ``types.places.Gap``, one stretch of the
    whole route, and it cannot hold the invariant this exists for: **a day's
    longest stretch read over the route at discovery's own distance**, not
    between its stops, with what the search did -- a category not searched
    or failed is unknown along the day, never none (D-04, D-84). ``from_km``
    and ``to_km`` are None unless it was searched; ``radius_m`` is how far
    off the route a place counts, the search's own; ``warning_km`` the
    length from which a stretch is one to consider, discovery's.
    """

    category: Literal["supplies", "food"]
    status: Literal["searched", "not_searched", "failed"]
    radius_m: float | None
    from_km: float | None
    to_km: float | None
    warning_km: float

    @property
    def consider(self) -> bool:
        """Whether the stretch is as long as discovery warns about."""
        return (
            self.from_km is not None
            and self.to_km is not None
            and self.to_km - self.from_km >= self.warning_km
        )


@dataclass(frozen=True)
class DayContent:
    """A day's figures as the report states them, read from the plan's day and schedule.

    The closest existing type is the plan's ``schedule``, and it cannot hold
    the invariant this exists for: **the figures a rider reads, each the
    schedule's own** -- a time is never derived here, only selected, so the
    report and the plan cannot disagree (D-13).

    The day ends once, at ``day_end_time``, its buffer included.
    ``riding_ends`` is the buffer-free arrival at the end of the ride, a row
    of the timeline with the after-ride stops after it; None where nothing
    follows the ride, so the riding's end is the day's. ``effort_model_minutes`` are the
    day's break and food minutes against the effort model's, as the plan's
    recorded validation holds them; None without one.
    """

    day: int
    date: str | None
    start_time: str | None
    riding_start_time: str | None
    distance_km: float
    ascent_m: float | None
    riding_time_h: float | None
    stop_time_h: float | None
    before_ride_min: float
    after_ride_min: float
    riding_ends: str | None
    buffer_min: float | None
    finish_time: str | None
    day_end_time: str | None
    daylight: Mapping[str, Any] | None
    boundary_reason: str | None
    overnight: OvernightRow | None
    effort_model_minutes: EffortModelMinutes | None
    limits: DailyLimits
    stops: tuple[StopRow, ...]
    # The day's longest stretches with no shop and with no food, None where
    # the discovery pass behind the plan was not found.
    service_gaps: tuple[ServiceGap, ...] | None = None
    # The ride out to the night and back, beside the route's distance, as the
    # recorded validation counts it in the day's (D-103); None without one.
    overnight_legs_km: float | None = None
    # The day's stretches with no height in the track, which the model counts
    # flat (D-09), as (from km, to km): empty where every point has a height,
    # None without a track.
    flat_km: tuple[tuple[float, float], ...] | None = None


@dataclass(frozen=True)
class StopCounts:
    """What a plan's stops are, by granularity and by whose they are.

    The closest existing type is a plan's ``days``, and it cannot hold the
    invariant this exists for: **the plan's granularity as one statement** --
    a place names one, an area has a ``span``, a position is a break that found
    nothing or a rider's line §3.1 resolved to a position (``resolution``). A
    stop that answers a rider's line (it carries a ``candidate_id``) is the
    rider's, any other the planner's: ``rider`` and ``planner`` count them in
    the rider's terms. A place the rider named is theirs, not the planner's
    commitment, which is what ``area_level`` reads.
    """

    places: int = 0
    rider_places: int = 0
    areas: int = 0
    positions: int = 0
    rider: int = 0
    planner: int = 0

    @property
    def area_level(self) -> bool:
        """Every stop the planner placed is an area or a position, and one is an area."""
        return self.areas > 0 and self.places == self.rider_places

    @classmethod
    def of(cls, plan: Mapping[str, Any]) -> StopCounts:
        places = rider_places = areas = positions = rider = planner = 0
        for day in plan.get("days") or []:
            for stop in day.get("stops") or []:
                theirs = bool(stop.get("candidate_id"))
                rider += theirs
                planner += not theirs
                if stop.get("span"):
                    areas += 1
                elif stop.get("derived") or stop.get("resolution") == "position":
                    positions += 1
                else:
                    places += 1
                    rider_places += theirs
        return cls(places, rider_places, areas, positions, rider, planner)

    def to_dict(self) -> dict[str, Any]:
        """The counts by granularity, as ``save-report``'s response states them."""
        return {
            "places": self.places,
            "rider_places": self.rider_places,
            "areas": self.areas,
            "positions": self.positions,
            "area_level": self.area_level,
        }


@dataclass(frozen=True)
class ResearchedStop:
    """One stop research is told of: D-29's verdict on its sources and what its research was for.

    The closest existing type is ``Plan.researched_stops``' triple, and it
    cannot hold the invariant this exists for: **the verdict a check reads
    beside the tiers and the dates a reader is shown**, so the report marks a
    lead exactly where ``claims_verified_or_leads`` finds one (D-109).
    ``done_for`` is None where it was not worked out. ``hours`` and
    ``access`` are the merged research's findings for the day's date, the
    hours read from a schedule where no finding was for it
    (``hours.claim_for``); None where nothing answered them. ``places``
    are those to see during the stop. A position with some is told too,
    its ``verdict`` None: it makes no claim of its own (D-83).
    So is one in a dense area, by the area's ``dense_area`` figures, and
    sightseeing time in a town, by those of its group of sights. ``picked``
    is False where the rider picked none of the group and ``places`` are its
    first ones.
    """

    day: int
    date: dt.date | None
    name: str
    at_km: float | None
    verdict: StopVerdict | None
    tiers: tuple[str, ...]
    done_for: DoneFor | None
    hours: ClaimFinding | None = None
    access: ClaimFinding | None = None
    arrival: str | None = None
    minutes: float | None = None
    places: tuple[InsideRow, ...] = ()
    dense_area: DenseArea | None = None
    picked: bool = True


# Where the run read a source: discovery's map queries, the prefetch's pages
# for ranked places, a research worker's pages, or the plan alone (a record
# the planner copied in that no document of the run holds).
SourceOrigin = Literal["discovery", "prefetch", "research", "plan"]


@dataclass(frozen=True)
class CitedSource:
    """One source a place in the plan rests on, with every retrieval of it the run holds.

    The closest existing type is the plan's ``Source``, one record per
    retrieval, and it cannot hold the invariant this exists for: **one row
    per distinct source** (the same address and title) with its retrieval
    times, so a page fetched again by a re-rank is one row read twice, not
    two sources.
    """

    source: Source
    retrieved: tuple[dt.datetime, ...]


@dataclass(frozen=True)
class UncitedSources:
    """The distinct sources of one origin the run read and no place cites, counted by tier.

    The closest existing type is the run's records themselves, and it cannot
    hold the invariant this exists for: **every retrieval accounted for in a
    line**, so a report states how much was read beside what it cites
    without listing it; the run's data holds each record.
    """

    origin: SourceOrigin
    count: int
    tiers: tuple[tuple[str, int], ...]
    conflicting: int


@dataclass(frozen=True)
class Register:
    """The sources a report rests on, what else was read, and what the discovery pass did not answer.

    The closest existing type is the plan's ``sources``, and it cannot hold
    the invariant this exists for: **what was not searched beside what was
    cited** (R-05, D-04, D-84) -- a category not searched or failed is
    unknown along the route, never none found. ``not_searched`` is None where
    the pass behind the plan was not found in the run.

    ``cited`` are the distinct sources a place the report shows rests on (a
    stop, an area's options, a backup, the night: ``DayPlan.cited_source_ids``);
    ``uncited`` every other distinct source the run read, by origin, None
    where the run's records were not read; ``inconclusive`` the searches
    among them with no conclusive result, counted apart. ``wikipedia`` is
    whether a source the plan records is Wikipedia's, so its licence is
    attributed (D-11).
    """

    cited: tuple[CitedSource, ...]
    not_searched: tuple[tuple[str, str], ...] | None
    failed: tuple[tuple[str, str], ...]
    uncited: tuple[UncitedSources, ...] | None = None
    inconclusive: int = 0
    wikipedia: bool = False

    def to_dict(self) -> dict[str, int]:
        """The register in figures: its rows, what else was read, the searches with no result."""
        return {
            "rows": len(self.cited),
            "read_not_cited": sum(group.count for group in self.uncited or ()),
            "inconclusive": self.inconclusive,
        }


@dataclass(frozen=True)
class ChecklistItem:
    """One item of the rider's checklist, with the arrival at the stop it is about.

    The closest existing type is ``models.plan.VerificationTask``, the item as
    the agent wrote it, and it cannot hold the invariant this exists for:
    **the stop's arrival is the schedule's, read when the report is
    written**, so a revised plan's checklist never carries an arrival of a
    version before (D-16). ``arrival`` is None for an item about no stop, and
    for a stop with no arrival of its own.
    """

    day: int | None
    stop: str | None
    arrival: str | None
    text: str


@dataclass(frozen=True)
class Assumptions:
    """The plan's assumptions, open questions and what research could not settle.

    The closest existing type is the plan itself, which holds them on the
    plan and on each day; this gathers them per day (``several_days`` says
    whether a reader needs the day named), with the local facts a day's hours
    readings rest on (D-101).
    """

    several_days: bool
    plan: tuple[str, ...]
    days: tuple[tuple[int, str], ...]
    local_facts: tuple[tuple[int, LocalFactCited], ...]
    uncertainties: tuple[tuple[int, str], ...]
    open_questions: tuple[str, ...]
    unresolved: tuple[str, ...]


@dataclass(frozen=True)
class Metadata:
    """What a report was written from: the run, the plan version and its documents.

    The closest existing type is the report's old header, which put these
    first. They are for a reader tracing a figure, never the rider's: no
    other part of ``ReportContent`` holds a run id or a path (§9), and a
    renderer lays them out last.

    ``tool_version`` is the code that wrote the report and ``written_at``
    when, as its row records it. ``validation_path`` and
    ``validation_status`` are the plan's newest recorded verdict, None
    where it has none.
    """

    run_id: str
    plan_version: int | None
    plan_path: str | None
    derived_from: tuple[str, ...]
    # The agent's prose document this version renders, None where it has none.
    prose_path: str | None = None
    tool_version: str | None = None
    written_at: dt.datetime | None = None
    validation_path: str | None = None
    validation_status: str | None = None


@dataclass(frozen=True)
class ProseBlock:
    """One block of the agent's prose: a paragraph, or a list of either kind.

    The closest existing type is the prose's own text, and it cannot hold
    the invariant this exists for: **the prose's structure read once, for
    every renderer** -- a paragraph's lines kept apart as the agent broke
    them, a list's items without their markers, a numbered list's first
    number -- so no renderer parses text the agent wrote
    (``report.prose.prose_blocks``).
    """

    kind: Literal["paragraph", "bullets", "numbered"]
    lines: tuple[str, ...]
    start: int = 1


@dataclass(frozen=True)
class Pace:
    """The pace the plan's times are estimated from, as the legend states it."""

    avg_speed_kmh: float | None
    # user-provided where the request states it, else the planner's assumption.
    avg_speed_class: Provenance
    flat_speed_kmh: float | None


@dataclass(frozen=True)
class MapStop:
    """A stop on a map, at its km on the track, numbered as the day's timeline numbers it.

    ``number`` is None on a map of several days, where each day numbers its
    own stops and a number would name two.
    """

    number: int | None
    lat: float
    lon: float
    at_km: float


@dataclass(frozen=True)
class MapEnd:
    """Where a day's riding ends on the track: its night, or the trip's arrival."""

    day: int
    lat: float
    lon: float
    at_km: float


@dataclass(frozen=True)
class MapLabel:
    """A place named on a map for orientation: a town, or a day's start or end (``emphasis``)."""

    name: str
    lat: float
    lon: float
    emphasis: bool
    # Where it is along the route: the day's km for a start or an end, the
    # settlement's nearest point for a town (discovery's ``at_km``).
    at_km: float


@dataclass(frozen=True)
class MapContent:
    """One map of the report: the whole trip (``day`` None) or one day, with no drawing.

    The closest existing type is the input ``Track``, and it cannot hold the
    invariant this exists for: **every stop of the map's days drawn where its
    km falls on the track**, beside each day's end and the towns that orient
    a rider on a blank ground, so a renderer lays out the same map in SVG or
    HTML and computes no position. ``lines`` is the track per day, thinned
    for drawing, as (day, ((lat, lon), ...)); ``profile`` the same points'
    height along the route, as (day, ((km, metres), ...)), a day split into
    several entries where a stretch records no heights, and empty where the
    track records too few; ``flat`` those stretches the report names, as
    (day, from km, to km), which the profile draws at the level the model
    holds (D-09). Each stop, end and label carries its km too, so the height
    profile is drawn from the same content as the map.
    """

    day: int | None
    lines: tuple[tuple[int, tuple[tuple[float, float], ...]], ...]
    stops: tuple[MapStop, ...]
    ends: tuple[MapEnd, ...]
    labels: tuple[MapLabel, ...]
    profile: tuple[tuple[int, tuple[tuple[float, float], ...]], ...] = ()
    flat: tuple[tuple[int, float, float], ...] = ()


@dataclass(frozen=True)
class ReportContent:
    """Everything a report version holds, read from the run's documents, with no markup.

    The closest existing type is the report's Markdown itself, and it cannot
    hold the invariant this exists for: **content separated from its layout**,
    so a second renderer (an HTML view) lays out the same values and words
    none of them. Each part is None where the plan could not be read as one:
    the renderer then says the section has nothing to show.

    ``changed`` is the previous plan version and the days that differ and
    that were kept, ``(previous, None)`` where they could not be compared.
    ``over_limits`` are the hard limits a partial result breaks, with the
    rider's words keeping them (D-57). ``trip_figures`` are §7's figures as
    the plan's recorded validation holds them (D-108). ``backups`` are each
    day's stretches, None for a day placed without a discovery pass;
    ``backup_unknown`` the backup categories whose query failed (D-04).
    ``prose`` is the agent's part, checked against the plan version; None
    where none was given, and then the agent's sections are left out.
    """

    version: int
    metadata: Metadata
    register: Register
    stops: StopCounts | None = None
    changed: tuple[int, tuple[Sequence[int], Sequence[int]] | None] | None = None
    over_limits: tuple[Mapping[str, Any], ...] = ()
    limit_words: str | None = None
    pace: Pace | None = None
    days: tuple[DayContent, ...] | None = None
    backups: tuple[tuple[int, tuple[StretchBackups, ...] | None], ...] | None = None
    backup_unknown: tuple[str, ...] = ()
    researched: tuple[ResearchedStop, ...] | None = None
    trip_figures: Mapping[str, Any] | None = None
    assumptions: Assumptions | None = None
    checklist: tuple[ChecklistItem, ...] | None = None
    prose: ReportProse | None = None
    # The whole trip's map, then one per day on a plan of several days; empty
    # where the run's track could not be read.
    maps: tuple[MapContent, ...] = ()

    @property
    def from_plan(self) -> bool:
        """Whether the plan was read: the sections code writes are written, not marked."""
        return self.days is not None
