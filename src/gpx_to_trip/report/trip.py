"""The report's section *The trip as a whole*: §7's figures, laid out, with no verdict.

Also the header's lines naming the days a plan version changed (D-109) and
a partial result's gap, the hard limits it breaks (D-57).

The figures are those the plan's recorded validation carries
(``day.figures.trip_figures``), never recomputed here. So the report states
what the checks read, and a figure in it is the verdict's own (D-13, D-108).
The judgement is the agent's, from its prose (``models.report.ReportProse``).
Text the rider or a source wrote is escaped (``report.escaping``).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.result import STOP_KIND_WORDS
from gpx_to_trip.report.escaping import inline
from gpx_to_trip.utils.clock import duration_text


def trip_lines(
    figures: Mapping[str, Any] | None, day_ends: Mapping[int, str | None] | None = None
) -> list[str]:
    """One table row per day, then the rider's lines not kept and on no day; a line saying so without figures.

    ``figures`` is the recorded validation's ``days`` and ``lines_on_no_day``.
    None, or a validation recorded before it carried them, is no figures.
    ``day_ends`` is each day's ``day_end_time`` from its schedule, the time
    the day's own line states: the validation's ``ends_at`` is rounded up
    for the limit it checks (D-74), and would read a minute later.
    """
    days: Sequence[Mapping[str, Any]] = (figures or {}).get("days") or []
    if not days:
        return [
            (
                "- No recorded validation of this plan version gives its figures. Validate "
                "the plan with the run, then save the report again."
            )
        ]
    lines = [
        "| Day | Day's time | Distance | Climbing | Riding | Stops | Your stops | Ends |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for day in days:
        load = day["load"]
        lines.append(
            "| "
            + " | ".join(
                inline(cell)
                for cell in (
                    str(day["day"]),
                    _clock(load, (day_ends or {}).get(day["day"])),
                    _distance(load),
                    "unknown" if load["ascent_m"] is None else f"{load['ascent_m']:.0f} m",
                    _hours(load["riding_h"]),
                    _stops(day["stops"]),
                    _lines(day["lines"]),
                    _ends(day["ends"]),
                )
            )
            + " |"
        )
    missed = [
        f"day {day['day']}: {_unanswered(row)}"
        for day in days
        for row in (day["lines"] or {}).get("not_answered") or []
    ]
    if missed:
        lines += ["", "Your stops not kept: " + inline("; ".join(missed)) + "."]
    unplaced = (figures or {}).get("lines_on_no_day") or []
    if unplaced:
        lines += [
            "",
            "Your stops on no day: "
            + inline("; ".join(_unanswered(row) for row in unplaced))
            + ".",
        ]
    return lines


def changed_lines(previous: int, compared: tuple[Sequence[int], Sequence[int]] | None) -> list[str]:
    """The metadata's line naming the days changed since plan version ``previous`` (D-109).

    ``compared`` is ``correction_reach.days_compared``'s, each day compared
    whole; None where the two versions hold different days.
    """
    if compared is None:
        return [f"- Changed since plan version {previous}: the days themselves, every day."]
    differ, kept = compared
    if not differ:
        return [f"- Changed since plan version {previous}: no day."]
    return [
        f"- Changed since plan version {previous}: {_days(differ)}"
        + (f"; {_days(kept)} as {'it was' if len(kept) == 1 else 'they were'}." if kept else ".")
    ]


def partial_lines(violations: Sequence[Mapping[str, Any]], words: str | None) -> list[str]:
    """The header's lines for a plan over a hard limit: a partial result, each day's gap (D-57).

    ``violations`` are the recorded validation's hard limits broken, each with
    its day; ``words`` the rider's, keeping the split, where the selection
    quotes them.
    """
    if not violations:
        return []
    kept = f", kept on your word: «{inline(words)}»" if words else ""
    return [
        f"- A partial result: the plan breaks a hard limit{kept}.",
        *(f"  - Day {v.get('day')}: {v.get('message')}" for v in violations),
    ]


def _days(days: Sequence[int]) -> str:
    """``day 2``, ``days 1 and 3``, ``days 1, 2 and 3``."""
    if len(days) == 1:
        return f"day {days[0]}"
    return "days " + ", ".join(str(d) for d in days[:-1]) + f" and {days[-1]}"


def _clock(load: Mapping[str, Any], day_end: str | None) -> str:
    if load["start"] is None:
        return "start unknown"
    if day_end is not None and ":" in day_end and "+" not in day_end:
        # The span between the two times the cell states, so it reads as one.
        start_h, start_m = (int(part) for part in str(load["start"]).split(":")[:2])
        end_h, end_m = (int(part) for part in day_end.split(":")[:2])
        span = (end_h * 60 + end_m) - (start_h * 60 + start_m)
        return f"{load['start']} to {day_end} ({duration_text(span)})"
    if load["ends_at"] is None:
        return f"{load['start']} to unknown (no buffer recorded)"
    return f"{load['start']} to {load['ends_at']} ({_hours(load['day_h'])})"


def _distance(load: Mapping[str, Any]) -> str:
    text = f"{load['distance_km']:.1f} km"
    legs = load["overnight_legs_km"]
    # Legs that round to nothing are not said: «0.0 of it» reads as a figure.
    return text + (f", {legs:.1f} of it to or from a night" if legs and round(legs, 1) > 0 else "")


def _hours(hours: float) -> str:
    return duration_text(round(hours * 60))


def _stops(stops: Sequence[Mapping[str, Any]]) -> str:
    return (
        ", ".join(
            f"{s['count']} {_kind_words(s['kind'], s['count'])} ({s['minutes']:.0f} min)"
            for s in stops
        )
        or "none"
    )


def _kind_words(kind: str, count: int) -> str:
    one, many = STOP_KIND_WORDS.get(kind, (kind, kind))
    return one if count == 1 else many


def _lines(lines: Mapping[str, Any] | None) -> str:
    """The day's rider lines as counts: those kept are the timeline's «yours» rows.

    The lines themselves hold commas, so a cell joining them could not be
    split (run 20261221T143734Z: ten lines in one cell); those not kept are
    listed under the table with their reasons.
    """
    if lines is None:
        return "not read"
    kept, missed = len(lines["answered"]), len(lines["not_answered"])
    parts = [f"{kept} kept"] if kept else []
    if missed:
        parts.append(f"{missed} not kept")
    return ", ".join(parts) or "none"


def _unanswered(row: Mapping[str, Any]) -> str:
    return row["line"] + (f" ({row['reason']})" if row.get("reason") else "")


def _ends(ends: Mapping[str, Any]) -> str:
    if "arrival_km" in ends:
        return f"arrival, km {ends['arrival_km']:.1f}"
    night = ends["night"] or "no overnight area named"
    offset = ends["offset_m"]
    return f"{night}, km {ends['at_km']:.1f}" + (
        "" if offset is None else f", {offset / 1000:.1f} km off the track"
    )
