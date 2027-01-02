"""The report's sections laid out in Markdown, from ``types.report.ReportContent``.

Every figure is the content core's, laid out and never computed here (D-13).
A figure's provenance class (procedure §9) is a legend for the kinds of
figure that have one class, and a mark only on a value whose class varies,
a stop's minutes. Text from the plan, the rider and sources is escaped
(``report.escaping``), so it reads as written.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.result import SOURCE_TIER_TEXT
from gpx_to_trip.models.request import DailyLimits
from gpx_to_trip.models.research import ClaimFinding
from gpx_to_trip.report.day_view import timeline_lines
from gpx_to_trip.report.escaping import inline
from gpx_to_trip.report.map import profiled
from gpx_to_trip.stops.names import both_names, place_kind
from gpx_to_trip.types.report import (
    Assumptions,
    ChecklistItem,
    CitedSource,
    DayContent,
    InsideRow,
    Pace,
    Register,
    ReportContent,
    ResearchedStop,
    UncitedSources,
)
from gpx_to_trip.types.research import DoneFor
from gpx_to_trip.utils.clock import clock_text, date_text, duration_text

_VERDICT_TEXT = {
    "verified": "verified for the day by an official source",
    "lead": "a lead, not verified for the day",
    "untestable": "an official source whose period cannot be tested against the day",
    "unsourced": "no source cited",
}


_OSM_ATTRIBUTION = (
    "Map data © OpenStreetMap contributors, available under the Open Database License "
    "(openstreetmap.org/copyright)."
)
_WIKIPEDIA_ATTRIBUTION = "Summaries from Wikipedia, under CC BY-SA 4.0."


def unanswered_lines(register: Register) -> list[str]:
    """The register's first rows: what the discovery pass did not search, and what failed (D-84)."""
    if register.not_searched is None:
        return [
            (
                "- The discovery pass behind this plan was not found in the run, so which "
                "categories it did not search is not stated here."
            ),
            "",
        ]
    lines = [
        f"- Not searched: {name} ({what}). Unknown along the route, never none found."
        for name, what in register.not_searched
    ] + [
        f"- Search failed: {name} ({what}). Unknown along the route, never none found."
        for name, what in register.failed
    ]
    return lines + ([""] if lines else [])


_BACKUP_CATEGORY = {"supplies": "shop", "food": "food"}


def _backup_name(name: str | None, what: str | None, category: str) -> str:
    """A backup's name, else what it is in words: «unnamed convenience shop», never ``shop=convenience``."""
    if name:
        return inline(name)
    return "unnamed " + (place_kind(what) or _BACKUP_CATEGORY.get(category, category))


def backup_lines(content: ReportContent) -> list[str]:
    """One line per stretch between a day's stops, with the backups it lists.

    A day whose backups nothing computed says so rather than reading as one
    without any, and a failed backup category is said so (D-04). A backup
    is mapped, not verified open (D-11). Its detour is left out: nearly every
    backup is beside the track, so it read «0 min out and back» and helped
    no choice (X-12); an unnamed one is called by what it is, never by its
    tags.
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
            span = f"km {stretch.from_km:.1f}–{stretch.to_km:.1f}"
            listed = [
                f"{_backup_name(place.name, place.what, place.category)} "
                f"({_BACKUP_CATEGORY.get(place.category, place.category)}, km {place.at_km:.1f})"
                for place in stretch.places
            ]
            if not stretch.found:
                # Two stops at one kilometre, an after-ride stop placed at the
                # day's end, leave a stretch of no length: nothing to say of it.
                if f"{stretch.from_km:.1f}" != f"{stretch.to_km:.1f}":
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
            "without one is unknown, not known to have none."
        )
    if lines:
        lines.append(
            "- Mapped in OpenStreetMap, not verified open; a backup takes no time in the day."
        )
    return lines


def claim_lines(researched: Sequence[ResearchedStop]) -> list[str]:
    """One line per researched stop: D-29's verdict, its hours and access on the day's date.

    What the stop's research found for the ride date, beside the verdict on
    the sources that found it, and what the research was done for (D-109).
    The places to see during a stop are a list under it, and a dense area
    its figures (D-83).
    """
    lines = []
    for stop in researched:
        at = f" (km {stop.at_km:.1f})" if stop.at_km is not None else ""
        if stop.places or stop.dense_area is not None:
            lines += _stop_with_places(stop, at)
            continue
        lines.append(
            f"- {inline(stop.name)}{at}: {_verdict_text(stop)}. {_facts_text(stop)}"
            + (f" {_done_for_text(stop.done_for, stop.date)}" if stop.done_for else "")
        )
    return lines


def _verdict_text(stop: ResearchedStop) -> str:
    cites = ", ".join(SOURCE_TIER_TEXT[t] for t in stop.tiers)
    return _VERDICT_TEXT[stop.verdict or "unsourced"] + (f"; cites {cites}" if cites else "")


def _stop_with_places(stop: ResearchedStop, at: str) -> list[str]:
    """A stop with its time and minutes, then a line per place to see during it.

    Of the stop's own place only what was found is said: what was not is no
    news beside its places' findings, and read as if nothing were known there.
    """
    when = f"{stop.arrival} " if stop.arrival else ""
    minutes = f", {stop.minutes:.0f} min" if stop.minutes is not None else ""
    own = ""
    if stop.verdict is not None:
        found = _found_text(stop)
        own = f" {_verdict_text(stop)}." + (f" {found}" if found else "")
    if stop.dense_area is not None:
        own += f" {_dense_area_text(stop)}"
    return [
        f"- {when}{inline(stop.name)}{at}{minutes}:{own}",
        *(f"  - {_inside_text(place)}" for place in stop.places),
    ]


def _dense_area_text(stop: ResearchedStop) -> str:
    """How many sights the area holds and over what stretch, and whose the choice is (D-83)."""
    area = stop.dense_area
    assert area is not None
    where = (
        f"km {area.from_km:.1f}"
        if f"{area.from_km:.1f}" == f"{area.to_km:.1f}"
        else f"km {area.from_km:.1f}–{area.to_km:.1f}"
    )
    return f"{area.sights} named sights mapped close together, {where}; " + (
        "those you picked:"
        if stop.places and stop.picked
        else "which of them you see is yours to choose there."
        + (" The first on the map:" if stop.places else "")
    )


def _inside_text(place: InsideRow) -> str:
    """One place: its hours, else its access, else what it is; then a visit's length."""
    settled = place.hours or place.access
    parts = []
    if settled is not None:
        label = "hours" if place.hours is not None else "access"
        parts.append(
            f"the sources disagree on its {label}"
            if settled.status == "contradicted"
            else inline(str(settled.value).rstrip("."))
        )
    else:
        if place.identity is not None and place.identity.value is not None:
            parts.append(inline(str(place.identity.value).rstrip(".")))
        elif place.wikipedia_line:
            parts.append(f"{inline(place.wikipedia_line.rstrip('.'))} (Wikipedia)")
        parts.append(
            {
                "found": "no access or hours found",
                "nothing_found": "researched, nothing found",
                "none": "not researched",
            }[place.research]
        )
    visit = place.visit_minutes
    if visit is not None:
        parts.append(
            "the sources disagree on how long a visit takes"
            if visit.status == "contradicted"
            else f"a visit takes {float(visit.value):.0f} min"  # type: ignore[arg-type]
        )
    told = (settled or place.identity, visit)
    lead = any(claim is not None and claim.status == "lead" for claim in told)
    name = inline(both_names(place.name or "", place.called))
    return f"{name}: " + "; ".join(parts) + (" *(not verified)*" if lead else "")


def _facts_text(stop: ResearchedStop) -> str:
    """The stop's hours and access for the day's date, or that none were found."""
    return _found_text(stop) or f"No hours or access found {_on_text(stop)}."


def _on_text(stop: ResearchedStop) -> str:
    return f"on {date_text(stop.date)}" if stop.date is not None else "for an undated day"


def _found_text(stop: ResearchedStop) -> str | None:
    """The stop's hours and access as its research found them; None where it found neither."""
    found = [
        text
        for label, claim in (("Hours", stop.hours), ("Access", stop.access))
        if (text := _claim_text(label, claim)) is not None
    ]
    if not found:
        return None
    on = _on_text(stop)
    return f"{on[0].upper()}{on[1:]}: " + "; ".join(found) + "."


def _claim_text(label: str, claim: ClaimFinding | None) -> str | None:
    if claim is None or claim.status in ("not_found", "not_applicable"):
        return None
    if claim.status == "contradicted":
        return f"{label.lower()}: the sources disagree"
    value = claim.value if isinstance(claim.value, str) else str(claim.value)
    return f"{label.lower()}: {inline(value.rstrip('.'))}" + (
        " (a lead)" if claim.status == "lead" else ""
    )


def _done_for_text(done: DoneFor, day: Any) -> str:
    """What the stop's research was done for, as one sentence (D-109).

    The research plan that asked for it is the run's, not the rider's (§9):
    ``done.plans`` stays in the run's data and ``save-report``'s response.
    """
    if not done.researched:
        return "No research was done for it."
    dates = ", ".join(str(date_text(d)) for d in done.dates)
    if done.nothing_found:
        return (
            "Researched "
            + (
                "for this date"
                if done.on_the_date
                else f"for {dates}"
                if dates
                else "for the place"
            )
            + ": nothing found."
        )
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
    return f"Research done {when}."


def _duration(hours: float | None) -> str:
    return "unknown" if hours is None else duration_text(round(hours * 60))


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


def image_lines(images: Sequence[tuple[str, str]]) -> list[str]:
    """Drawings embedded by their (alt text, path), a blank line after each."""
    return [line for alt, path in images for line in (f"![{alt}]({path})", "")]


def _flat_text(day: DayContent) -> str:
    """Where the track has no height, which the climbing counts flat (D-09), and the profile's fate."""
    stretches = [f"km {a:.1f}–{b:.1f}" for a, b in day.flat_km or ()]
    if not stretches:
        return ""
    one = len(stretches) == 1
    spans = stretches[0] if one else ", ".join(stretches[:-1]) + " and " + stretches[-1]
    text = (
        f"; {spans} {'has' if one else 'have'} no height in the track and "
        f"{'is' if one else 'are'} counted flat"
    )
    return text + ("" if profiled(day) else ", so the day has no height profile")


def day_lines(
    content: ReportContent, images: Mapping[int, Sequence[tuple[str, str]]] | None = None
) -> list[str]:
    """Each day's map where it has one of its own (``images``, by day), figures and stop table."""
    lines = legend_lines(content.pace)
    researched = content.researched or ()
    for day in content.days or ():
        limit = _limit_text(day.limits)
        lines += [f"### Day {day.day}" + (f" — {day.date}" if day.date else ""), ""]
        lines += image_lines((images or {}).get(day.day, ()))
        climbing = f", {day.ascent_m:.0f} m of climbing" if day.ascent_m is not None else ""
        legs = day.overnight_legs_km
        out = (
            f" on the route and {legs:.1f} km to and from the night"
            if legs is not None and round(legs, 1) > 0
            else ""
        )
        lines.append(f"- **Distance:** {day.distance_km:.1f} km{out}{climbing}{_flat_text(day)}.")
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
        lines += _effort_model_lines(day)
        lines += service_gap_lines(day)
        if day.day_end_time:
            lines.append(
                f"- **The day ends:** {day.day_end_time}"
                + (f", its {round(day.buffer_min)}-min buffer included" if day.buffer_min else "")
                + "."
            )
        if limit:
            lines.append(f"- **Your limits:** {limit}.")
        lines.append(_daylight_line(day))
        if day.boundary_reason:
            lines.append(f"- **Why the day ends here:** {inline(day.boundary_reason)}")
        lines += ["", *timeline_lines(day.stops, day.riding_ends, day.overnight), ""]
        areas = _area_lines(day)
        if areas:
            lines += [*areas, ""]
        if day.overnight is not None and day.overnight.uncertainties:
            lines += [f"- The night: {inline(u)}" for u in day.overnight.uncertainties] + [""]
        facts = claim_lines([stop for stop in researched if stop.day == day.day])
        if facts:
            lines += ["What research found for the day's stops:", "", *facts, ""]
    return lines


# A day's gaps by category: what is missing, what counts, and what to consider.
_GAP_TEXT = {
    "supplies": ("a shop", "shops", "stocking up before km {km}"),
    "food": ("food", "places to eat", "carrying food from before km {km}"),
}


def service_gap_lines(day: DayContent) -> list[str]:
    """The day's longest stretch with no shop and with no food: a figure, else why it is unknown."""
    lines = []
    for gap in day.service_gaps or ():
        missing, plural, advice = _GAP_TEXT[gap.category]
        label = f"- **Longest without {missing}:** "
        if gap.status == "not_searched":
            lines.append(label + f"unknown: {plural} were not searched along the route.")
            continue
        if gap.status == "failed":
            lines.append(label + f"unknown: the search for {plural} failed.")
            continue
        if gap.from_km is None or gap.to_km is None:
            continue
        one = "a shop" if gap.category == "supplies" else "a place to eat"
        line = (
            label + f"{gap.to_km - gap.from_km:.1f} km, km {gap.from_km:.1f}–{gap.to_km:.1f} "
            f"({one} within {(gap.radius_m or 0) / 1000:g} km of the route counts)"
        )
        if gap.consider:
            line += " — consider " + advice.format(km=f"{gap.from_km:.1f}")
        lines.append(line + ".")
    return lines


def _effort_model_lines(day: DayContent) -> list[str]:
    """The day's breaks and food against what the effort model owes (D-14a).

    *met* where the minutes reach it, *short* with what to consider where the
    warning fires, and within its 5 minutes the two figures alone: nothing is
    said of a shortfall the rule keeps quiet, and nothing false either.
    """
    figures = day.effort_model_minutes
    if figures is None:
        return []
    lines = []
    for label, held, owed, short in (
        ("Breaks", figures.break_minutes, figures.break_owed_minutes, figures.breaks_short),
        ("Food", figures.food_minutes, figures.food_owed_minutes, figures.food_short),
    ):
        line = f"- **{label}:** {held:.0f} min, the effort model owes {owed:.0f} min"
        if short:
            line += f" — {owed - held:.0f} min short; consider " + (
                "a longer break or another one." if label == "Breaks" else "a longer food stop."
            )
        elif round(held) >= round(owed):
            line += ": met."
        else:
            line += "."
        lines.append(line)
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


def _area_lines(day: DayContent) -> list[str]:
    """Each area stop whole: its stretch, what it offers and the choice put to the rider (D-16)."""
    lines = []
    for row in day.stops:
        area = row.area
        if area is None:
            continue
        options = ", ".join(
            inline(name) if at_km is None else f"{inline(name)} (km {at_km:.1f})"
            for name, at_km in area.options
        )
        lines.append(
            f"- {inline(row.name)}: {area.count} {area.category.replace('_', ' ')} place(s) between "
            f"km {area.from_km:.1f} and {area.to_km:.1f}"
            + (f"; the options: {options}" if options else "")
            + ". Your choice: one of these, or another in the stretch."
        )
    return lines


def assumption_lines(held: Assumptions) -> list[str]:
    """The plan's assumptions, open questions and uncertainties, as the plan holds them."""

    def dayed(day: int, text: str) -> str:
        return f"- Day {day}: {inline(text)}" if held.several_days else f"- {inline(text)}"

    # The plan's own, then each day's with the local facts its hours readings
    # rest on beside them: package data, cited with its page and the day it
    # was read (D-101).
    days = sorted({d for d, _ in held.days} | {d for d, _ in held.local_facts})
    assumptions = [f"- {inline(a)}" for a in held.plan] + [
        line
        for day in days
        for line in (
            *(dayed(d, a) for d, a in held.days if d == day),
            *(
                dayed(d, f"{f.statement} (local facts: {f.title}, {f.url}, read {f.retrieved}).")
                for d, f in held.local_facts
                if d == day
            ),
        )
    ]
    uncertainties = [dayed(d, u) for d, u in held.uncertainties]
    unresolved = [f"- {inline(reason)}" for reason in held.unresolved]
    return [
        "**Assumptions**",
        "",
        *(assumptions or ["- None recorded in the plan."]),
        "",
        "**Open questions**",
        "",
        *([f"- {inline(q)}" for q in held.open_questions] or ["- None left open."]),
        "",
        "**What research could not settle**",
        "",
        *(uncertainties or ["- Nothing recorded as unsettled."]),
        "",
        *(["**Stops not placed**", "", *unresolved, ""] if unresolved else []),
    ]


def source_lines(register: Register) -> list[str]:
    """The attribution, a row per distinct source a place rests on, then what else was read.

    A row is the plan's record with every day the run read it; what was read
    and not cited is counted by where it was read and by tier, the searches
    with no conclusive result apart (R-05).
    """
    lines = [
        f"- {_OSM_ATTRIBUTION}",
        *([f"- {_WIKIPEDIA_ATTRIBUTION}"] if register.wikipedia else []),
        "",
    ]
    if register.cited:
        lines += ["The sources the plan's places rest on:", ""]
        lines += [_cited_line(row) for row in register.cited]
    else:
        lines.append("No place in the plan rests on a source.")
    lines.append("")
    read = [_uncited_line(group) for group in register.uncited or ()]
    if register.inconclusive:
        n = register.inconclusive
        read.append(f"- {n} search{'es' if n > 1 else ''} with no conclusive result")
    if read:
        lines += ["Also read and not cited (details in the run's data):", "", *read, ""]
    return lines


def _cited_line(row: CitedSource) -> str:
    source = row.source
    parts = [inline(source.title)]
    if source.publisher:
        parts.append(inline(source.publisher))
    parts.append(SOURCE_TIER_TEXT[source.tier])
    days = sorted({at.date().isoformat() for at in row.retrieved})
    if days:
        parts.append("retrieved " + ", ".join(days))
    if source.status != "used":
        parts.append(source.status)
    line = "- " + "; ".join(parts)
    if source.url:
        line += f" — {_link(source.url)}"
    return line


# What each origin's sources are, as the register counts them.
_ORIGIN_TEXT = {
    "discovery": ("map query", "map queries"),
    "prefetch": ("page fetched for ranked places", "pages fetched for ranked places"),
    "research": ("page read by research", "pages read by research"),
    "plan": ("source the plan records", "sources the plan records"),
}

_TIER_COUNTED = {
    "official": "official",
    "editorial": "editorial",
    "crowd_sourced": "crowd-sourced",
    "derived": "derived",
    "unknown": "of unknown standing",
}


def _uncited_line(group: UncitedSources) -> str:
    one, many = _ORIGIN_TEXT[group.origin]
    tiers = ", ".join(f"{n} {_TIER_COUNTED[tier]}" for tier, n in group.tiers)
    conflicting = f" ({group.conflicting} conflicting)" if group.conflicting else ""
    return f"- {group.count} {one if group.count == 1 else many}: {tiers}{conflicting}"


def _link(url: str) -> str:
    """A source's address as a link where it is one, else as escaped text."""
    if re.fullmatch(r"https?://[^\s<>]+", url):
        return f"<{url}>"
    return inline(url)


def checklist_lines(checklist: Sequence[ChecklistItem], several_days: bool = True) -> list[str]:
    """The plan's verification tasks, one checkbox each, led by the day and stop it is about.

    The stop's arrival is the schedule's, written beside the agent's text
    (D-16); a plan of one day names no day.
    """
    return [f"- [ ] {_checklist_text(item, several_days)}" for item in checklist] or [
        (
            "- [ ] The plan records no verification task: check hours, access and the "
            "forecast before riding."
        )
    ]


def _checklist_text(item: ChecklistItem, several_days: bool) -> str:
    lead = [f"Day {item.day}"] if item.day is not None and several_days else []
    if item.stop is not None:
        lead.append(item.stop + (f" (arrives {item.arrival})" if item.arrival else ""))
    return (inline(", ".join(lead)) + ": " if lead else "") + inline(item.text)
