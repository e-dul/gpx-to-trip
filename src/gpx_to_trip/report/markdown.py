"""The report's sections laid out in Markdown, from ``types.report.ReportContent``.

Every figure is the content core's, laid out and never computed here (D-13).
A figure's provenance class (procedure §9) is a legend for the kinds of
figure that have one class, and a mark only on a value whose class varies,
a stop's minutes. Text from the plan is escaped where a table cell would
break on it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from gpx_to_trip.models.request import DailyLimits
from gpx_to_trip.types.report import (
    Assumptions,
    DayContent,
    Pace,
    Register,
    ReportContent,
    ResearchedStop,
    StopRow,
)
from gpx_to_trip.types.research import DoneFor
from gpx_to_trip.utils.clock import clock_text, date_text, duration_text

# A stop's minutes by where they came from (``minutes_origin``): the rider's
# carry no mark, which the legend says.
_MINUTES_TEXT = {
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

_VERDICT_TEXT = {
    "verified": "verified for the day by an official source",
    "lead": "a lead, not verified for the day",
    "untestable": "an official source whose period cannot be tested against the day",
    "unsourced": "no source cited",
}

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

_OSM_ATTRIBUTION = (
    "Map data © OpenStreetMap contributors, available under the Open Database License "
    "(openstreetmap.org/copyright)."
)
_WIKIPEDIA_ATTRIBUTION = "Summaries from Wikipedia, under CC BY-SA 4.0."


def unanswered_lines(register: Register) -> list[str]:
    """The register's first rows: what the discovery pass did not search, and what failed."""
    if register.not_searched is None:
        return [
            (
                "- The discovery pass behind this plan was not found in the run, so which "
                "categories it did not search is not stated here."
            ),
            "",
        ]
    lines = [
        f"- Not searched: {name} ({what}). Unknown along the route, never none found (D-84)."
        for name, what in register.not_searched
    ] + [
        f"- Search failed: {name} ({what}). Unknown along the route, never none found (D-84)."
        for name, what in register.failed
    ]
    return lines + ([""] if lines else [])


def backup_lines(content: ReportContent) -> list[str]:
    """One line per stretch between a day's stops, with the backups it lists.

    A day whose backups nothing computed says so rather than reading as one
    without any, and a failed backup category is said so (D-04).
    """
    lines = []
    for number, stretches in content.backups or ():
        if stretches is None:
            lines.append(
                f"- Day {number}: not computed (placed without a discovery pass); "
                "unknown, not none."
            )
            continue
        for stretch in stretches:
            span = f"km {stretch.from_km:g}–{stretch.to_km:g}"
            listed = [
                f"{place.name or place.what or 'unnamed ' + place.category} "
                f"({place.category}, km {place.at_km:.1f}"
                + (
                    f", {place.detour_min:.0f} min out and back"
                    if place.detour_min is not None
                    else ""
                )
                + ")"
                for place in stretch.places
            ]
            if not stretch.found:
                lines.append(f"- Day {number}, {span}: no food or supplies discovered.")
                continue
            more = stretch.found - len(listed)
            lines.append(
                f"- Day {number}, {span}: {stretch.found} found — "
                + "; ".join(listed)
                + (f"; and {more} more" if more > 0 else "")
                + "."
            )
    if lines and content.backup_unknown:
        lines.append(
            f"- The search failed for {' and '.join(content.backup_unknown)}: a stretch listed "
            "without one is unknown, not known to have none (D-04)."
        )
    if lines:
        lines.append(
            "- Mapped in OpenStreetMap, not verified open (D-11); a backup takes no time in "
            "the day, and the detour is a straight-line lower bound (D-86)."
        )
    return lines


def claim_lines(researched: Sequence[ResearchedStop]) -> list[str]:
    """One line per researched stop, marked by D-29's verdict on its sources."""
    lines = []
    for stop in researched:
        at = f" (km {stop.at_km:.1f})" if stop.at_km is not None else ""
        lines.append(
            f"- Day {stop.day}, {stop.name}{at}: {_VERDICT_TEXT[stop.verdict]}"
            + (f"; cites {', '.join(stop.tiers)}" if stop.tiers else "")
            + "."
            + (f" {_done_for_text(stop.done_for, stop.date)}" if stop.done_for else "")
        )
    return lines


def _done_for_text(done: DoneFor, day: Any) -> str:
    """What the stop's research was done for, as one sentence (D-109)."""
    if not done.researched:
        return "No research was done for it."
    dates = ", ".join(str(date_text(d)) for d in done.dates)
    if done.on_the_date:
        when = "for this date"
    elif not done.dates:
        when = "for what the place is, not for a date"
    elif done.from_schedule:
        when = f"for {dates}, its hours read for this date from their schedule"
    elif day is None:
        when = f"for {dates}; the day has no date"
    else:
        when = f"for {dates}, not this date"
    plans = [
        f"{v}, briefed again in plan {done.briefed_again[v]}" if v in done.briefed_again else str(v)
        for v in done.plans
    ] + (["a result naming none"] if done.unnamed_plan else [])
    return f"Research done {when}; research plan {'; '.join(plans)}."


def _duration(hours: float | None) -> str:
    return "unknown" if hours is None else duration_text(round(hours * 60))


def _minutes(value: float) -> str:
    return f"{value:.0f}" if value == round(value) else f"{value:.1f}"


def legend_lines(pace: Pace | None) -> list[str]:
    """The provenance of each kind of figure that has one class, stated once."""
    if pace is not None and pace.avg_speed_kmh is not None:
        stated = pace.avg_speed_class == "user-provided"
        text = (
            f"your stated {pace.avg_speed_kmh:g} km/h average"
            if stated
            else f"an assumed {pace.avg_speed_kmh:g} km/h average"
        )
    elif pace is not None and pace.flat_speed_kmh is not None:
        text = f"a {pace.flat_speed_kmh:g} km/h flat speed with time added for climbing"
    else:
        text = "the plan's pace"
    return [
        (
            f"*How to read the figures:* riding time and every time of day are estimated "
            f"from {text}; distance and climbing are calculated from the track; sun times are "
            "calculated for open ground (a valley or a forest darkens earlier). A stop's "
            "minutes are yours unless marked. Research is marked per stop."
        ),
        "",
    ]


def _limit_text(limits: DailyLimits) -> str | None:
    """A day's limits in words: its own where it states them, else the trip's (D-105)."""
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
        parts.append(f"done by {clock_text(limits.max_finish_time)}")
    if limits.preferred_finish_time is not None:
        parts.append(f"done by {clock_text(limits.preferred_finish_time)} preferred")
    return "; ".join(parts) or None


def day_lines(content: ReportContent) -> list[str]:
    """Each day's figures and its stop table."""
    lines = legend_lines(content.pace)
    for day in content.days or ():
        limit = _limit_text(day.limits)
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


def _stop_name(row: StopRow) -> str:
    name = row.name
    if row.position:
        name = f"{_POSITION_PURPOSE.get(row.kind, 'Stop')} in {name}"
    if row.span is not None:
        name = f"{name} (area, km {row.span[0]:.1f}–{row.span[1]:.1f})"
    return name


def _research(row: StopRow) -> str | None:
    if row.verdict is None:
        return None
    cited = sorted({_TIER_TEXT[tier] for tier in row.tiers})
    return _RESEARCH_TEXT[row.verdict] + (f" ({', '.join(cited)})" if cited else "")


def _stop_table(day: DayContent) -> list[str]:
    if not day.stops:
        return ["No stops are planned on this day."]
    lines = [
        "| Arrive | km | Stop | Minutes | Detour | Research |",
        "|---|---|---|---|---|---|",
    ]
    for row in day.stops:
        name = (
            _cell(_stop_name(row))
            + {
                "before": " *(before the ride)*",
                "during": "",
                "after": " *(after the ride)*",
            }[row.riding]
        )
        mark = _MINUTES_TEXT.get(row.minutes_origin or "", "origin unknown")
        minutes = _minutes(row.minutes) + (f" *({mark})*" if mark else "")
        detour = "—" if row.detour_min is None else f"{row.detour_min:.1f} min"
        lines.append(
            f"| {row.arrival or '—'} | {'—' if row.at_km is None else f'{row.at_km:.1f}'} "
            f"| {name} | {minutes} | {detour} | {_research(row) or '—'} |"
        )
    return lines


def _cell(text: str) -> str:
    """Text inside a table cell: a pipe or a line break would end the row."""
    return text.replace("|", "\\|").replace("\n", " ")


def assumption_lines(held: Assumptions) -> list[str]:
    """The plan's assumptions, open questions and uncertainties, as the plan holds them."""

    def dayed(day: int, text: str) -> str:
        return f"- Day {day}: {text}" if held.several_days else f"- {text}"

    assumptions = (
        [f"- {a}" for a in held.plan]
        + [dayed(d, a) for d, a in held.days]
        # A local fact the day's hours readings rest on: package data, cited
        # with its page and the day it was read (D-101).
        + [
            dayed(d, f"{f.statement} (local facts: {f.title}, {f.url}, read {f.retrieved}).")
            for d, f in held.local_facts
        ]
    )
    uncertainties = [dayed(d, u) for d, u in held.uncertainties]
    unresolved = [f"- {reason}" for reason in held.unresolved]
    return [
        "**Assumptions**",
        "",
        *(assumptions or ["- None recorded in the plan."]),
        "",
        "**Open questions**",
        "",
        *([f"- {q}" for q in held.open_questions] or ["- None left open."]),
        "",
        "**What research could not settle**",
        "",
        *(uncertainties or ["- Nothing recorded as unsettled."]),
        "",
        *(["**Stops not placed**", "", *unresolved, ""] if unresolved else []),
    ]


def source_lines(register: Register) -> list[str]:
    """The attribution, then each source the plan cites, one line each as the plan holds it."""
    lines = [
        f"- {_OSM_ATTRIBUTION}",
        *([f"- {_WIKIPEDIA_ATTRIBUTION}"] if register.wikipedia else []),
        "",
    ]
    if not register.sources:
        return [*lines, "The plan cites no source.", ""]
    lines += ["The sources this plan cites:", ""]
    for source in register.sources:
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


def checklist_lines(checklist: Sequence[str]) -> list[str]:
    """The plan's verification tasks, one checkbox each."""
    return [f"- [ ] {task}" for task in checklist] or [
        (
            "- [ ] The plan records no verification task: check hours, access and the "
            "forecast before riding."
        )
    ]
