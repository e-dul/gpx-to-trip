"""The parts of the §9 report that code owns.

A report used to be the one document in a run that nothing wrote: the agent
produced `report.md` from prose in a skill, so its structure varied run to run
and its path and required contents were held in instructions rather than in a
tool. What is here is the part no run should restate -- the required notice,
the headings §9 asks for, and a header naming the plan version the report is
about and the documents that version was built from.

The prose is the agent's and is not taken on the command line: a body passed
as an argument would be the stdout redirect this slice removed, in another
form. The tool writes the template, the agent edits the file in place, and the
structure is identical across runs because code wrote it.

What a plan holds is written from it, never left to be retyped (D-13): each
day's figures and stop table (:func:`day_contents`, then :func:`day_lines`),
the assumptions, open questions and uncertainties, the sources the plan cites
and the checklist (:class:`WrittenContent`): a retyped figure is the error no
check catches, and reading the plan back for the report cost a run calls of
its own. Only the prose no document holds is left to a marker
(:data:`WRITTEN_MARKERS`).

``REQUIRED_NOTICE`` is a verbatim copy of docs/trip-planning/procedure/index.md
§ Required notice, which is where that text is decided. The test suite reads
that document and compares, so the copy cannot drift from it.

``report_issues`` says what the report cannot stand on -- no saved plan, or a
plan version with no verdict that passed (D-66) -- and ``report_sections``
lists the headings a version is written with.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.result import Issue

REQUIRED_NOTICE = (
    "GPX to Trip is an experimental project. Generated plans may contain\n"
    "errors, omissions, outdated information, and inaccurate estimates.\n"
    "All plan details must be independently verified before use, particularly\n"
    "route access and rideability, opening hours, resupply, overnight\n"
    "arrangements, and timing. Source citations and automated validation do\n"
    "not guarantee correctness, availability, or safety. A generated plan is\n"
    "a planning aid, not a confirmed itinerary."
)

# What the agent fills in, named so an unedited section is visible as one
# rather than reading as an empty answer.
MARKER = "<!-- TO WRITE: {} -->"

# The register's heading, which the rows code owns are written under.
REGISTER_HEADING = "Source register"

# The section code writes whole, after the plan's: the backups between stops
# (D-88, A-20). No marker, since no prose is asked for in it.
BACKUPS_HEADING = "Backups between stops"

# The section code writes whole after the backups: each researched stop marked
# verified or a lead by the verdict validate-plan reads (D-29). No marker.
CLAIMS_HEADING = "Verified and leads"

# Each section, and what the report has to carry in it. The requirement is
# written into the file rather than left in the instructions a run was given:
# a report's required contents held in prose somewhere upstream is how two runs
# come to carry different reports, and how one comes to be missing a part of it
# with nothing to show the part was expected.
SECTIONS: tuple[tuple[str, str], ...] = (
    (
        "The plan",
        (
            "the days and their figures, each statement labelled by where its value came from -- "
            "source-reported, calculated, estimated, model recommendation, unverified or "
            "user-supplied -- assigned where the value arose rather than here (procedure §9). "
            "An area stop is presented as what its stretch offers and its options, never as a "
            "place; a position says what was searched for there and not found. "
            "Every time published for a point inside a day is buffer-free: take each stop's own "
            "arrival from the plan, never re-derive one, and state the day's buffer_h once beside "
            "finish_time and day_end_time, which include it. Say what the buffer means against "
            "the deadline only on a day whose spare_time outcome is suggest, and say there what "
            "that room could go to (D-68)"
        ),
    ),
    (
        "Assumptions and open questions",
        (
            "every assumption the plan rests on, every question left open, and anything research "
            "could not settle -- including what was skipped rather than answered"
        ),
    ),
    (
        REGISTER_HEADING,
        (
            "one row per retrieval whatever it returned (docs/trip-planning/source-records.md): the "
            "discovery queries from the pass's own register as well as anything research "
            "established. The categories the pass did not search, and those whose query failed, "
            "are listed above this marker by the tool (D-84). A worker's fruitless search stays in its failed_research rather "
            "than being merged in here. Every §3 record is crowd_sourced by construction, and "
            "OpenStreetMap data carries its attribution (D-11)"
        ),
    ),
    (
        "Preparation and verification",
        (
            "one named task per thing to check before riding. Anything research could not settle "
            "is a task here, not a caveat in prose"
        ),
    ),
)


# The section an area-level plan adds: its choices put to the rider rather
# than left out of a plan that reads as specific (procedure § Completion, D-16).
REFINE_SECTION = (
    "To refine with the rider",
    (
        "per area stop: the stretch, what it offers -- the count and the categories -- the "
        "options named, the rough time, and the choice the rider is asked to make. Worded as "
        "a proposition to sharpen, never as a place already chosen"
    ),
)


def not_searched(places_document: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The categories a discovery pass did not search, with what each looks for.

    Read from the pass's own per-category status, the record of what it
    searched (D-84), in vocabulary order. A category not searched is unknown
    along the route, never none found (D-04), so the report names each one.
    """
    return _with_status(places_document, "not_searched")


def failed_searches(places_document: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The categories whose query failed in a discovery pass, with what each looks for.

    Asked and not answered: unknown along the route as one not searched is, and
    said apart from it (D-84).
    """
    return _with_status(places_document, "failed")


def _with_status(places_document: Mapping[str, Any], status: str) -> list[tuple[str, str]]:
    rows = []
    for name, entry in (places_document.get("categories") or {}).items():
        if entry.get("status") == status:
            known = CATEGORIES.get(name)
            rows.append((name, known.description if known is not None else name))
    return rows


def _unanswered_lines(
    rows: Sequence[tuple[str, str]] | None, failed: Sequence[tuple[str, str]]
) -> list[str]:
    if rows is None:
        return [
            (
                "- The discovery pass behind this plan was not found in the run, so which "
                "categories it did not search is not stated here."
            ),
            "",
        ]
    lines = [
        f"- Not searched: {name} ({what}). Unknown along the route, never none found (D-84)."
        for name, what in rows
    ] + [
        f"- Search failed: {name} ({what}). Unknown along the route, never none found (D-84)."
        for name, what in failed
    ]
    return lines + ([""] if lines else [])


def backup_lines(plan: Mapping[str, Any], unknown: Sequence[str] = ()) -> list[str]:
    """One line per stretch between a day's stops, with the backups it lists.

    Read from each day's ``backups`` as the plan holds them; a day whose
    backups nothing computed says so rather than reading as one without any,
    and ``unknown``, the backup categories whose query failed, are said so
    (D-04).
    """
    lines = []
    for day in plan.get("days") or []:
        number = day.get("day")
        stretches = day.get("backups")
        if stretches is None:
            lines.append(
                f"- Day {number}: not computed (placed without a discovery pass); "
                "unknown, not none."
            )
            continue
        for stretch in stretches:
            span = f"km {stretch['from_km']:g}–{stretch['to_km']:g}"
            listed = [
                f"{place.get('name') or place.get('what') or 'unnamed ' + place['category']} "
                f"({place['category']}, km {place['at_km']:.1f}"
                + (
                    f", {place['detour_min']:.0f} min out and back"
                    if place.get("detour_min") is not None
                    else ""
                )
                + ")"
                for place in stretch.get("places") or []
            ]
            found = stretch.get("found", 0)
            if not found:
                lines.append(f"- Day {number}, {span}: no food or supplies discovered.")
                continue
            more = found - len(listed)
            lines.append(
                f"- Day {number}, {span}: {found} found — "
                + "; ".join(listed)
                + (f"; and {more} more" if more > 0 else "")
                + "."
            )
    if lines and unknown:
        lines.append(
            f"- The search failed for {' and '.join(unknown)}: a stretch listed without one "
            "is unknown, not known to have none (D-04)."
        )
    if lines:
        lines.append(
            "- Mapped in OpenStreetMap, not verified open (D-11); a backup takes no time in "
            "the day, and the detour is a straight-line lower bound (D-86)."
        )
    return lines


_VERDICT_TEXT = {
    "verified": "verified for the day by an official source",
    "lead": "a lead, not verified for the day",
    "untestable": "an official source whose period cannot be tested against the day",
    "unsourced": "no source cited",
}


def claim_lines(plan: Plan) -> list[str]:
    """One line per researched stop, marked by D-29's verdict on its sources.

    The verdict is ``Plan.researched_stops``', the one ``claims_verified_or_leads``
    reads, so the report marks a lead exactly where the check finds one rather
    than leaving the marking to the prose.
    """
    tiers = {source.id: source.tier for source in plan.sources}
    lines = []
    for day, stop, verdict in plan.researched_stops():
        cited = sorted({tiers[i] for i in stop.source_ids if i in tiers})
        at = f" (km {stop.at_km:.1f})" if stop.at_km is not None else ""
        lines.append(
            f"- Day {day.day}, {stop.name}{at}: {_VERDICT_TEXT[verdict]}"
            + (f"; cites {', '.join(cited)}" if cited else "")
            + "."
        )
    return lines


# The plan's figures, written by code (D-16) so none is retyped: the data a
# day holds first, then its layout. A figure's provenance class (procedure §9)
# is a legend for the kinds of figure that have one class, and a mark only on
# a value whose class varies, a stop's minutes.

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

# A stop's minutes by where they came from (``minutes_origin``): the rider's
# carry no mark, which the legend says.
_MINUTES_CLASS = {
    "rider": None,
    "source": "source-reported",
    "effort": "estimated",
    "none": "no minutes of its own",
}

_TIER_TEXT = {
    "official": "official",
    "crowd_sourced": "crowd-sourced",
    "editorial": "editorial",
    "derived": "derived",
    "unknown": "unknown tier",
}

_RESEARCH_TEXT = {
    "verified": "verified",
    "lead": "lead, not verified",
    "untestable": "period not stated",
    "unsourced": "no source",
}


@dataclass(frozen=True)
class StopRow:
    """One stop of a day as the report lists it, every value read from the plan.

    The closest existing type is :class:`PlannedStop`, and it cannot hold the
    invariant this exists for: **a row that holds no figure the plan does not**
    -- the arrival and minutes as saved, the provenance of the minutes, and
    whether the stop falls before or after the riding, which the plan says
    only through the schedule's off-ride window.
    """

    arrival: str | None
    at_km: float | None
    name: str
    minutes: float
    minutes_class: str | None
    detour_min: float | None
    riding: Literal["before", "during", "after"]
    research: str | None


# A position stop is named by its settlement, which says where and not what:
# run 20261207T162340Z's table held "Świdnica" twice, a meal and a walk.
_POSITION_PURPOSE = {
    "meal": "Meal",
    "food": "Food",
    "rest": "Break",
    "water": "Water",
    "resupply": "Shopping",
    "attraction": "Time",
    "other": "Stop",
}


@dataclass(frozen=True)
class DayContent:
    """A day's figures as the report states them, read from the plan's day and schedule.

    The closest existing type is the plan's ``schedule``, and it cannot hold
    the invariant this exists for: **the figures a rider reads, each the
    schedule's own** -- a time is never derived here, only selected, so the
    report and the plan cannot disagree (D-13).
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
    end_arrival: str | None
    buffer_min: float | None
    finish_time: str | None
    day_end_time: str | None
    daylight: Mapping[str, Any] | None
    boundary_reason: str | None
    overnight: str | None
    stops: tuple[StopRow, ...]


def _date_text(date: Any) -> str | None:
    if date is None:
        return None
    return f"{_WEEKDAYS[date.weekday()]} {date.day} {_MONTHS[date.month - 1]} {date.year}"


def _off_ride(schedule: Mapping[str, Any]) -> Mapping[str, Any]:
    assumptions = schedule.get("assumptions")
    off = assumptions.get("off_ride") if isinstance(assumptions, Mapping) else None
    return off if isinstance(off, Mapping) else {}


def day_contents(plan: Plan) -> list[DayContent]:
    """Each day's figures and stop rows, read from the plan and never computed."""
    research = {
        id(stop): _research_text(plan, stop, verdict)
        for _, stop, verdict in plan.researched_stops()
    }
    days = []
    for day in plan.days:
        schedule: Mapping[str, Any] = day.schedule or {}
        off = _off_ride(schedule)
        before = float(off.get("before_ride_minutes") or 0)
        after = float(off.get("after_ride_minutes") or 0)
        tolerance = float(off.get("tolerance_km") or 0.1)
        ride_from = float(off.get("ride_from_km", day.start_km))
        ride_to = float(off.get("ride_to_km", day.end_km))
        rows = []
        for stop in day.stops:
            riding: Literal["before", "during", "after"] = "during"
            if stop.at_km is not None and before and stop.at_km <= ride_from + tolerance:
                riding = "before"
            elif stop.at_km is not None and after and stop.at_km >= ride_to - tolerance:
                riding = "after"
            name = stop.name
            if stop.resolution == "position":
                name = f"{_POSITION_PURPOSE.get(stop.kind, 'Stop')} in {name}"
            if stop.span is not None:
                name = f"{name} (area, km {stop.span.from_km:.1f}–{stop.span.to_km:.1f})"
            rows.append(
                StopRow(
                    arrival=stop.arrival,
                    at_km=stop.at_km,
                    name=name,
                    minutes=stop.duration_min,
                    minutes_class=_MINUTES_CLASS.get(stop.minutes_origin or "", "origin unknown"),
                    detour_min=stop.detour_min,
                    riding=riding,
                    research=research.get(id(stop)),
                )
            )
        buffer_h = schedule.get("buffer_h")
        daylight = schedule.get("daylight")
        days.append(
            DayContent(
                day=day.day,
                date=_date_text(day.date),
                start_time=_text(schedule.get("start_time")),
                riding_start_time=_text(schedule.get("riding_start_time")),
                distance_km=day.distance_km,
                ascent_m=day.ascent_m,
                riding_time_h=_number(schedule.get("riding_time_h")),
                stop_time_h=_number(schedule.get("stop_time_h")),
                before_ride_min=before,
                after_ride_min=after,
                end_arrival=_text(schedule.get("end_arrival")),
                buffer_min=None if not isinstance(buffer_h, (int, float)) else buffer_h * 60,
                finish_time=_text(schedule.get("finish_time")),
                day_end_time=_text(schedule.get("day_end_time")),
                daylight=daylight if isinstance(daylight, Mapping) else None,
                boundary_reason=day.boundary_reason,
                overnight=day.overnight.area if day.overnight is not None else None,
                stops=tuple(rows),
            )
        )
    return days


def _research_text(plan: Plan, stop: Any, verdict: str) -> str:
    tiers = {source.id: source.tier for source in plan.sources}
    cited = sorted({_TIER_TEXT[tiers[i]] for i in stop.source_ids if i in tiers})
    return _RESEARCH_TEXT[verdict] + (f" ({', '.join(cited)})" if cited else "")


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def _duration(hours: float | None) -> str:
    if hours is None:
        return "unknown"
    minutes = round(hours * 60)
    whole, rest = divmod(minutes, 60)
    if not whole:
        return f"{rest} min"
    return f"{whole} h" + (f" {rest} min" if rest else "")


def _minutes(value: float) -> str:
    return f"{value:.0f}" if value == round(value) else f"{value:.1f}"


def legend_lines(plan: Plan) -> list[str]:
    """The provenance of each kind of figure that has one class, stated once."""
    pacing = plan.pacing or {}
    speed = pacing.get("speed") or {}
    sources = pacing.get("sources") or {}
    avg = speed.get("avg_speed_kmh")
    if avg is not None:
        pace = (
            f"your stated {avg:g} km/h average"
            if sources.get("avg_speed_kmh") == "request"
            else f"an assumed {avg:g} km/h average"
        )
    elif speed.get("flat_speed_kmh") is not None:
        pace = f"a {speed['flat_speed_kmh']:g} km/h flat speed with time added for climbing"
    else:
        pace = "the plan's pace"
    return [
        (
            f"*How to read the figures:* riding time and every time of day are estimated "
            f"from {pace}; distance and climbing are calculated from the track; sun times are "
            "calculated for open ground (a valley or a forest darkens earlier). A stop's "
            "minutes are yours unless marked. Research is marked per stop."
        ),
        "",
    ]


def _limit_text(plan: Plan) -> str | None:
    limits = plan.request.limits
    parts = []
    if limits.max_distance_km is not None:
        parts.append(f"at most {limits.max_distance_km:g} km")
    if limits.preferred_distance_km is not None:
        parts.append(f"about {limits.preferred_distance_km:g} km preferred")
    if limits.max_ascent_m is not None:
        parts.append(f"at most {limits.max_ascent_m:g} m of climbing")
    if limits.max_day_duration_h is not None:
        parts.append(f"a day of at most {_duration(limits.max_day_duration_h)}")
    if limits.max_finish_time is not None:
        parts.append(f"done by {limits.max_finish_time.strftime('%H:%M')}")
    if limits.preferred_finish_time is not None:
        parts.append(f"done by {limits.preferred_finish_time.strftime('%H:%M')} preferred")
    return "; ".join(parts) or None


def day_lines(plan: Plan) -> list[str]:
    """Each day's figures and its stop table, laid out from :func:`day_contents`."""
    lines = legend_lines(plan)
    limit = _limit_text(plan)
    for day in day_contents(plan):
        lines += [f"### Day {day.day}" + (f" — {day.date}" if day.date else ""), ""]
        climbing = f", {day.ascent_m:.0f} m of climbing" if day.ascent_m is not None else ""
        lines.append(f"- **Distance:** {day.distance_km:.1f} km{climbing}.")
        if day.start_time:
            start = f"- **Start:** {day.start_time}"
            if day.riding_start_time and day.riding_start_time != day.start_time:
                start += f"; riding from {day.riding_start_time}"
            lines.append(start + ".")
        lines.append(
            f"- **Riding:** {_duration(day.riding_time_h)}; stops on the way "
            f"{_duration(day.stop_time_h)}"
            + (
                f"; before the ride {_duration(day.before_ride_min / 60)}"
                if day.before_ride_min
                else ""
            )
            + (
                f"; after the ride {_duration(day.after_ride_min / 60)}"
                if day.after_ride_min
                else ""
            )
            + "."
        )
        if day.end_arrival:
            end = f"- **Arrival at the day's end:** {day.end_arrival}"
            if day.buffer_min is not None:
                end += (
                    f". With the {round(day.buffer_min)}-min buffer: riding done by "
                    f"{day.finish_time or 'unknown'}, the day done by "
                    f"{day.day_end_time or 'unknown'}"
                )
            lines.append(end + ".")
        if limit:
            lines.append(f"- **Your limits:** {limit}.")
        lines.append(_daylight_line(day))
        if day.boundary_reason:
            lines.append(f"- **Why the day ends here:** {day.boundary_reason}")
        if day.overnight:
            lines.append(f"- **Overnight area:** {day.overnight}.")
        lines += ["", *_stop_table(day), ""]
    return lines


def _daylight_line(day: DayContent) -> str:
    light = day.daylight or {}
    if not light.get("known"):
        return "- **Daylight:** not known for this day; check sunset before riding."
    line = (
        f"- **Daylight:** sunrise {light.get('sunrise')}, sunset {light.get('sunset')}, "
        f"civil dusk {light.get('civil_dusk')}."
    )
    dusk, finish = light.get("civil_dusk"), day.finish_time
    if isinstance(dusk, str) and isinstance(finish, str) and finish > dusk:
        line += " Riding ends after civil dusk: carry lights."
    return line


def _stop_table(day: DayContent) -> list[str]:
    if not day.stops:
        return ["No stops are planned on this day."]
    lines = [
        "| Arrive | km | Stop | Minutes | Detour | Research |",
        "|---|---|---|---|---|---|",
    ]
    for row in day.stops:
        name = (
            _cell(row.name)
            + {
                "before": " *(before the ride)*",
                "during": "",
                "after": " *(after the ride)*",
            }[row.riding]
        )
        minutes = _minutes(row.minutes) + (f" *({row.minutes_class})*" if row.minutes_class else "")
        detour = "—" if row.detour_min is None else f"{row.detour_min:.1f} min"
        lines.append(
            f"| {row.arrival or '—'} | {'—' if row.at_km is None else f'{row.at_km:.1f}'} "
            f"| {name} | {minutes} | {detour} | {row.research or '—'} |"
        )
    return lines


def _cell(text: str) -> str:
    """Text inside a table cell: a pipe or a line break would end the row."""
    return text.replace("|", "\\|").replace("\n", " ")


def assumption_lines(plan: Plan) -> list[str]:
    """The plan's assumptions, open questions and uncertainties, as the plan holds them."""
    several = len(plan.days) > 1

    def dayed(day: int, text: str) -> str:
        return f"- Day {day}: {text}" if several else f"- {text}"

    assumptions = (
        [f"- {a}" for a in plan.assumptions]
        + [dayed(d.day, a) for d in plan.days for a in d.assumptions]
        # A local fact the day's hours readings rest on: package data, cited
        # with its page and the day it was read (D-101).
        + [
            dayed(
                d.day,
                f"{f.statement} (local facts: {f.title}, {f.url}, read {f.retrieved}).",
            )
            for d in plan.days
            for f in d.local_facts
        ]
    )
    uncertainties = [dayed(d.day, u) for d in plan.days for u in d.uncertainties]
    unresolved = [f"- {stop.reason}" for stop in plan.unresolved_stops]
    return [
        "**Assumptions**",
        "",
        *(assumptions or ["- None recorded in the plan."]),
        "",
        "**Open questions**",
        "",
        *([f"- {q}" for q in plan.open_questions] or ["- None left open."]),
        "",
        "**What research could not settle**",
        "",
        *(uncertainties or ["- Nothing recorded as unsettled."]),
        "",
        *(["**Stops not placed**", "", *unresolved, ""] if unresolved else []),
    ]


OSM_ATTRIBUTION = (
    "Map data © OpenStreetMap contributors, available under the Open Database License "
    "(openstreetmap.org/copyright)."
)
WIKIPEDIA_ATTRIBUTION = "Summaries from Wikipedia, under CC BY-SA 4.0."


def source_lines(plan: Plan) -> list[str]:
    """The attribution, then each source the plan cites, one line each as the plan holds it."""
    wikipedia = any("wikipedia" in (s.publisher or "").lower() for s in plan.sources)
    lines = [f"- {OSM_ATTRIBUTION}", *([f"- {WIKIPEDIA_ATTRIBUTION}"] if wikipedia else []), ""]
    if not plan.sources:
        return [*lines, "The plan cites no source.", ""]
    lines += ["The sources this plan cites:", ""]
    for source in plan.sources:
        parts = [source.title]
        if source.publisher:
            parts.append(source.publisher)
        parts.append(_TIER_TEXT[source.tier])
        if source.retrieved_at is not None:
            parts.append(f"retrieved {source.retrieved_at.date().isoformat()}")
        if source.status != "used":
            parts.append(source.status)
        line = "- " + "; ".join(parts)
        if source.url:
            line += f" — <{source.url}>"
        lines.append(line)
    return [*lines, ""]


def checklist_lines(plan: Plan) -> list[str]:
    """The plan's verification tasks, one checkbox each."""
    return [f"- [ ] {task}" for task in plan.verification_tasks] or [
        (
            "- [ ] The plan records no verification task: check hours, access and the "
            "forecast before riding."
        )
    ]


@dataclass(frozen=True)
class StopCounts:
    """What a plan's stops are, by granularity, as the report's header states it.

    The closest existing type is a plan's ``days``, and it cannot hold the
    invariant this exists for: **the plan's granularity as one statement** --
    a place names one, an area has a ``span``, a position is a break that found
    nothing or a rider's line §3.1 resolved to a position (``resolution``). A
    place the rider named (it carries a ``candidate_id``) is theirs, not the
    planner's commitment, which is what ``area_level`` reads.
    """

    places: int = 0
    rider_places: int = 0
    areas: int = 0
    positions: int = 0

    @property
    def area_level(self) -> bool:
        """Every stop the planner placed is an area or a position, and one is an area."""
        return self.areas > 0 and self.places == self.rider_places

    @classmethod
    def of(cls, plan: Mapping[str, Any]) -> StopCounts:
        places = rider = areas = positions = 0
        for day in plan.get("days") or []:
            for stop in day.get("stops") or []:
                if stop.get("span"):
                    areas += 1
                elif stop.get("derived") or stop.get("resolution") == "position":
                    positions += 1
                else:
                    places += 1
                    rider += 1 if stop.get("candidate_id") else 0
        return cls(places=places, rider_places=rider, areas=areas, positions=positions)


# The two markers left where code writes a section's content: the prose no
# document holds. A section whose content is code's carries no marker.
WRITTEN_MARKERS = {
    SECTIONS[0][0]: (
        "why the plan is what it is, in the rider's terms: what the day turns on, what the "
        "rider decided and why, what each stop is for where the table does not say. Every "
        "figure is above, taken from the plan: refer to it, never retype or recompute one"
    ),
    SECTIONS[1][0]: (
        "places considered and left out, and why; anything the rider should know that the "
        "plan does not record. A check before riding belongs in the plan's verification "
        "tasks, saved again, not here"
    ),
}


@dataclass(frozen=True)
class WrittenContent:
    """The sections code writes from the plan: :func:`day_lines` and the three after it.

    The closest existing type is the template's ``SECTIONS``, and it cannot
    hold the invariant this exists for: **a section's content as code wrote
    it**, so its marker asks only for the prose no document holds.
    """

    plan: Sequence[str]
    assumptions: Sequence[str]
    sources: Sequence[str]
    checklist: Sequence[str]

    @classmethod
    def of(cls, plan: Plan) -> WrittenContent:
        return cls(
            plan=day_lines(plan),
            assumptions=assumption_lines(plan),
            sources=source_lines(plan),
            checklist=checklist_lines(plan),
        )


def report_template(
    run_id: str,
    version: int,
    plan_path: str | None,
    plan_version: int | None,
    derived_from: Sequence[str],
    stops: StopCounts | None = None,
    unsearched: Sequence[tuple[str, str]] | None = None,
    backups: Sequence[str] | None = None,
    claims: Sequence[str] | None = None,
    failed: Sequence[tuple[str, str]] = (),
    written: WrittenContent | None = None,
) -> str:
    """The report as the tool writes it, with the prose left to the agent.

    The header names the plan version this report is about and the documents
    that version was built from, so a figure in the report can be traced to the
    artifact it came from without the reader knowing the run's history.

    ``stops`` puts the plan's granularity in the header, so an area-level plan
    is stated as one by code rather than left to the writer to remember, and
    adds the section that puts its choices to the rider (D-16).

    ``unsearched`` is what the plan's discovery pass did not search
    (:func:`not_searched`) and ``failed`` what it asked and got no answer for
    (:func:`failed_searches`), written as the register's first rows the way
    the notice is written: by code, not left to the prose. ``unsearched`` is
    None where the pass was not found, which the register says.

    ``backups`` are :func:`backup_lines`, written whole under their own heading
    after the plan's section. None where the plan could not be read.

    ``claims`` are :func:`claim_lines`, written whole after the backups. None
    where the plan could not be read as a plan.

    ``written`` is the content code writes from the plan (:class:`WrittenContent`):
    with it, the plan's section, the assumptions, the register and the checklist
    are the plan's own, and only :data:`WRITTEN_MARKERS` ask for prose. None
    where the plan could not be read as a plan: every section is a marker.
    """
    lines = [
        f"# Trip report — version {version}",
        "",
        f"- Run: `{run_id}`",
        f"- Plan version: {plan_version if plan_version is not None else 'none saved'}"
        + (f" (`{plan_path}`)" if plan_path else ""),
    ]
    if derived_from:
        lines.append("- That plan was built from:")
        lines.extend(f"  - `{entry}`" for entry in derived_from)
    else:
        lines.append(
            "- That plan names no documents it was built from, so no figure in this "
            "report can be traced to one."
        )
    if stops is not None:
        lines.append(
            f"- Stops: {stops.places} place(s), {stops.areas} area(s), "
            f"{stops.positions} position(s)"
        )
        if stops.area_level:
            lines.append(
                "- An area-level recommendation, offered as a starting point to refine with "
                "the rider (procedure § Completion)"
            )
    lines += [
        "",
        "## Notice",
        "",
        *(f"> {line}" for line in REQUIRED_NOTICE.split("\n")),
        "",
    ]
    sections = list(SECTIONS)
    if stops is not None and stops.areas:
        sections.insert(1, REFINE_SECTION)
    content = (
        {}
        if written is None
        else {
            SECTIONS[0][0]: written.plan,
            SECTIONS[1][0]: written.assumptions,
            REGISTER_HEADING: written.sources,
            SECTIONS[3][0]: written.checklist,
        }
    )
    for heading, intent in sections:
        lines += [f"## {heading}", ""]
        if heading == REGISTER_HEADING:
            lines += _unanswered_lines(unsearched, failed)
        if heading in content:
            lines += list(content[heading])
            if lines[-1] != "":
                lines.append("")
            if heading in WRITTEN_MARKERS:
                lines += [MARKER.format(WRITTEN_MARKERS[heading]), ""]
        else:
            lines += [MARKER.format(intent), ""]
        if heading == SECTIONS[0][0] and backups is not None:
            lines += [f"## {BACKUPS_HEADING}", "", *(backups or ["- The plan has no days."]), ""]
        if heading == SECTIONS[0][0] and claims is not None:
            lines += [
                f"## {CLAIMS_HEADING}",
                "",
                *(claims or ["- The plan has no researched stops."]),
                "",
            ]
    return "\n".join(lines)


def report_issues(
    run_path: str,
    plan_relative: str | None,
    plan_version: int | None,
    validation: Mapping[str, Any] | None,
) -> list[Issue]:
    """No saved plan to name, or a plan version whose checks are not behind the report (D-66).

    ``validation`` is the newest recorded verdict on the plan, its ``status``
    None where it could not be read: read as no usable verdict, never a pass.
    """
    if plan_version is None or plan_relative is None:
        return [
            Issue(
                code="report_names_no_plan",
                severity="warning",
                message=(
                    "This run holds no saved plan, so the report's header names no plan "
                    "version and no document any figure in it could be traced to. Save "
                    "the plan first where there is one to save."
                ),
                detail={"run": run_path},
            )
        ]
    if validation is not None and validation["status"] in ("pass", "warn"):
        return []
    found = (
        "no recorded validation"
        if validation is None
        else f"a validation that did not pass ({validation['path']}, "
        f"status {validation['status'] or 'unreadable'})"
    )
    return [
        Issue(
            code="report_plan_unvalidated",
            severity="warning",
            message=(
                f"The report names plan version {plan_version}, which has {found}. Its checks "
                f"are not behind this report. Run validate-plan on {plan_relative} with --run, "
                "and save the report again."
            ),
            detail={"plan": plan_relative, "validation": dict(validation) if validation else None},
        )
    ]


def report_sections(
    stops: StopCounts | None,
    backups: Sequence[str] | None,
    claims: Sequence[str] | None,
    written: bool = False,
) -> tuple[list[str], int]:
    """The headings a report version is written with, and how many carry a TO WRITE marker."""
    areas = stops is not None and bool(stops.areas)
    markers = len(WRITTEN_MARKERS) if written else len(SECTIONS)
    sections = (
        [heading for heading, _ in SECTIONS]
        + (["To refine with the rider"] if areas else [])
        + ([BACKUPS_HEADING] if backups is not None else [])
        + ([CLAIMS_HEADING] if claims is not None else [])
    )
    return sections, markers + (1 if areas else 0)
