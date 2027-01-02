"""A day's stops as one timeline, in the report and in the chat.

One row type (``types.report.StopRow``) and one text layout, built from
whichever document a call makes: a variant (``adjust-variant``, and
``fit-stops``' day placed with its draft), a plan (``save-plan``, then the
report). The
layout keeps the columns the stage holds; nothing is computed here.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from gpx_to_trip.constants.result import SOURCE_TIER_TEXT, STOP_KIND_WORDS
from gpx_to_trip.report.escaping import inline
from gpx_to_trip.stops.names import shown_name
from gpx_to_trip.types.report import DayContent, OvernightRow, StopRow

Stage = Literal["variant", "plan"]

# A stop's minutes by where they came from (``minutes_origin``): the rider's
# carry no mark, which the legend says.
_MINUTES_TEXT = {
    "rider": None,
    "source": "source-reported",
    "effort": "estimated",
    "none": "no minutes of its own",
}

_RESEARCH_TEXT = {
    "verified": "verified",
    "lead": "lead, not verified",
    "untestable": "official, undated",
    "unsourced": "no source",
}

_OWNER_TEXT = {"rider": "yours", "planner": "planner's"}


def _minutes(value: float) -> str:
    return f"{value:.0f}" if value == round(value) else f"{value:.1f}"


def _stop_name(row: StopRow) -> str:
    area = None if row.area is None else (row.area.from_km, row.area.to_km)
    return shown_name(
        row.name,
        kind=row.kind,
        position=row.position,
        settlement=row.settlement,
        at_km=row.at_km,
        what=row.what,
        area_km=area,
        called=row.called,
    )


def _research(row: StopRow) -> str | None:
    if row.verdict is None:
        # A position makes no claim; what it holds is researched place by place.
        return "per place" if row.inside_count else None
    cited = sorted({SOURCE_TIER_TEXT[tier] for tier in row.tiers})
    return _RESEARCH_TEXT[row.verdict] + (f" ({', '.join(cited)})" if cited else "")


# The timeline's columns, and those a stage holds (owner, 2026-12-19):
# research is held from the plan on. A cell a stage holds and a row does not
# reads "—".
_COLUMNS = ("#", "Arrive", "km", "Stop", "Whose", "Minutes", "Detour", "Research")
_STAGE_COLUMNS: dict[Stage, tuple[str, ...]] = {
    "variant": ("#", "Arrive", "km", "Stop", "Whose", "Minutes", "Detour"),
    "plan": _COLUMNS,
}


def timeline_lines(
    stops: Sequence[StopRow],
    riding_ends: str | None = None,
    night: OvernightRow | None = None,
    stage: Stage = "plan",
) -> list[str]:
    """A day's timeline as a table: its stops, the riding's end before the after-ride ones, the night.

    One layout at every stage, with the columns the stage holds, so a day
    reads alike in the chat and in the report. Each stop numbered as the
    day's map numbers its markers (``report.map``).
    """
    if not stops and night is None:
        return ["No stops are planned on this day."]
    columns = _STAGE_COLUMNS[stage]

    def row(cells: dict[str, str]) -> str:
        return "|" + "".join(f" {cells[c]} |" if cells.get(c) else " |" for c in columns)

    lines = [row({c: c for c in columns}), "|" + "---|" * len(columns)]
    ends = riding_ends
    for number, stop in enumerate(stops, start=1):
        if ends is not None and stop.riding == "after":
            lines.append(row({"Arrive": ends, "km": "—", "Stop": "**Riding ends**"}))
            ends = None
        lines.append(row(_stop_cells(number, stop)))
    if ends is not None:
        lines.append(row({"Arrive": ends, "km": "—", "Stop": "**Riding ends**"}))
    if night is not None:
        lines.append(
            row(
                {
                    "Arrive": "—",
                    "km": "—" if night.at_km is None else f"{night.at_km:.1f}",
                    "Stop": inline(_night_text(night)),
                    "Whose": "planner's",
                    "Research": inline("; ".join(night.sources)) or "—",
                }
            )
        )
    return lines


def _stop_cells(number: int, stop: StopRow) -> dict[str, str]:
    count = stop.inside_count
    # A mark, as the part of the day is: no part of the name a checklist item gives.
    inside = f" *({count} place{'s' if count > 1 else ''})*" if count else ""
    name = inline(_stop_name(stop)) + inside + _RIDING_TEXT[stop.riding]
    mark = _MINUTES_TEXT.get(stop.minutes_origin or "", "origin unknown")
    return {
        "#": str(number),
        "Arrive": stop.arrival or "—",
        "km": "—" if stop.at_km is None else f"{stop.at_km:.1f}",
        "Stop": name,
        "Whose": _whose(stop),
        "Minutes": _minutes(stop.minutes) + (f" *({mark})*" if mark else ""),
        # Off the ride no detour applies (D-86): a dash, as for a row with no such value.
        "Detour": "—"
        if stop.detour_min is None or stop.riding != "during"
        else f"{stop.detour_min:.1f} min",
        "Research": _research(stop) or "—",
    }


def _whose(stop: StopRow) -> str:
    """«yours», or «planner's» with what the stop is for: the rider knows what they asked for.

    A rule's meal read as a bare place in each first draft, and the rider asked
    for every meal on their own (owner, 2026-12-21: «I didn't notice meal
    suggestions»).
    """
    if stop.owner == "rider":
        return _OWNER_TEXT["rider"]
    purpose = None if stop.kind == "other" else STOP_KIND_WORDS.get(stop.kind, (None,))[0]
    return _OWNER_TEXT["planner"] + (f" {purpose}" if purpose else "")


_RIDING_TEXT = {"before": " *(before the ride)*", "during": "", "after": " *(after the ride)*"}


def day_view(days: Sequence[DayContent], stage: Stage) -> str:
    """The days as the chat shows them: a line of each day's figures, then its timeline.

    What ``adjust-variant`` and ``save-plan`` return for the agent to quote as
    is whenever a day is shown, so a day reads alike in every message and in
    the report (owner, 2026-12-15: «it's very random right now»).
    """
    blocks = []
    for day in days:
        blocks.append(
            "\n".join(
                [
                    _day_line(day),
                    "",
                    *timeline_lines(day.stops, day.riding_ends, day.overnight, stage),
                ]
            )
        )
    return "\n\n".join(blocks) + "\n"


def _day_line(day: DayContent) -> str:
    figures = [f"{day.distance_km:.1f} km"]
    if day.ascent_m is not None:
        figures.append(f"{day.ascent_m:.0f} m of climbing")
    if day.start_time:
        figures.append(f"start {day.start_time}")
    if day.day_end_time:
        figures.append(
            f"the day ends {day.day_end_time}" + (", its buffer included" if day.buffer_min else "")
        )
    return (
        f"**Day {day.day}**"
        + (f" — {day.date}" if day.date else "")
        + ": "
        + ", ".join(figures)
        + "."
    )


def _night_text(night: OvernightRow) -> str:
    """The night as a row: the area, the ride out and back, the places to stay mapped (D-103)."""
    parts = [f"Night: {night.area}"]
    if night.offset_m is not None:
        parts.append(
            "on the route"
            if night.offset_m < 50
            else f"{night.offset_m / 1000:.1f} km off the route, ridden out and back"
        )
    if night.candidates is not None:
        places = "place" if night.candidates == 1 else "places"
        parts.append(f"{night.candidates} {places} to stay mapped, none booked")
    return ", ".join(parts)
