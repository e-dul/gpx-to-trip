"""A day's stops as one timeline, in the report and in the chat.

One row type (``types.report.StopRow``) and one text layout, built from
whichever document a call makes: a proposal (``fit-stops``), an adjusted
variant (``adjust-variant``), a plan (``save-plan``, then the report). The
layout keeps the columns the stage holds; nothing is computed here.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from gpx_to_trip.constants.result import SOURCE_TIER_TEXT, STOP_KIND_WORDS
from gpx_to_trip.report.escaping import inline
from gpx_to_trip.types.report import DayContent, OvernightRow, StopRow

Stage = Literal["proposal", "variant", "plan"]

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

# A position stop is called by what it is for and where: its settlement says
# where and not what (run 20261207T162340Z's table held "Świdnica" twice, a
# meal and a walk), and the rider's line says both with the minutes in it
# («Meal in 40 min meal in Świdnica old town after the church», RP-6).
_POSITION_PURPOSE = {
    "meal": "Meal",
    "food": "Food",
    "rest": "Break",
    "water": "Water",
    "resupply": "Shopping",
    "attraction": "Sightseeing",
    "other": "Stop",
}

_OWNER_TEXT = {"rider": "yours", "planner": "planner's"}

# What a place is, by the tag value its category matched on
# (``constants.places.CATEGORIES``); another value is written as its words,
# and a ``yes`` as its key's (``historic=yes``, «historic place»).
_PLACE_KIND = {
    "fast_food": "fast-food place",
    "cafe": "café",
    "convenience": "convenience shop",
    "marketplace": "market",
}


def _tag_words(what: str | None) -> str:
    """The first identifying tag's value as words: ``fast_food`` «fast food»."""
    return (what or "").split(",")[0].partition("=")[2].strip().replace("_", " ")


def place_kind(what: str | None) -> str | None:
    """What a place is in words, from its ``what`` (D-88): «convenience shop», never its tags."""
    key, _, value = (what or "").split(",")[0].partition("=")
    key, value = key.strip(), value.strip()
    if not value:
        return None
    if value == "yes":
        return f"{key.replace('_', ' ')} place"
    return _PLACE_KIND.get(value, value.replace("_", " "))


def _minutes(value: float) -> str:
    return f"{value:.0f}" if value == round(value) else f"{value:.1f}"


def _stop_name(row: StopRow) -> str:
    name = row.name
    if row.position:
        purpose = _POSITION_PURPOSE.get(row.kind, "Stop")
        if row.settlement:
            name = f"{purpose} in {row.settlement}"
        elif row.at_km is not None:
            name = f"{purpose} at km {row.at_km:.1f}"
    # What the place is, unless the name says it already: an unnamed place is
    # named by its tag's words («Fast food (unnamed, OSM …)»).
    kind = place_kind(row.what)
    said = {kind, _tag_words(row.what)} if kind else set()
    if kind and not row.position and not any(w and w.lower() in name.lower() for w in said):
        name = f"{name} ({kind})"
    if row.area is not None:
        name = f"{name} (area, km {row.area.from_km:.1f}–{row.area.to_km:.1f})"
    return name


def _research(row: StopRow) -> str | None:
    if row.verdict is None:
        return None
    cited = sorted({SOURCE_TIER_TEXT[tier] for tier in row.tiers})
    return _RESEARCH_TEXT[row.verdict] + (f" ({', '.join(cited)})" if cited else "")


# The timeline's columns, and those a stage holds (owner, 2026-12-19): a
# proposal is priced, not scheduled, so it has no arrival, and it is no one's
# yet; research is held from the plan on. A cell a stage holds and a row does
# not reads "—".
_COLUMNS = ("#", "Arrive", "km", "Stop", "Whose", "Minutes", "Detour", "Research")
_STAGE_COLUMNS: dict[Stage, tuple[str, ...]] = {
    "proposal": ("#", "km", "Stop", "Minutes", "Detour"),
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
    name = inline(_stop_name(stop)) + _RIDING_TEXT[stop.riding]
    mark = _MINUTES_TEXT.get(stop.minutes_origin or "", "origin unknown")
    return {
        "#": str(number),
        "Arrive": stop.arrival or "—",
        "km": "—" if stop.at_km is None else f"{stop.at_km:.1f}",
        "Stop": name,
        "Whose": _whose(stop),
        "Minutes": _minutes(stop.minutes) + (f" *({mark})*" if mark else ""),
        "Detour": "—" if stop.detour_min is None else f"{stop.detour_min:.1f} min",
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


def proposal_view(day: int, stops: Sequence[StopRow]) -> str:
    """The stops a proposal puts to the rider for one day, priced and not yet scheduled."""
    return (
        "\n".join(
            [f"**Day {day}: the stops proposed**", "", *timeline_lines(stops, stage="proposal")]
        )
        + "\n"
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
        parts.append(f"{night.candidates} places to stay mapped, none booked")
    return ", ".join(parts)
