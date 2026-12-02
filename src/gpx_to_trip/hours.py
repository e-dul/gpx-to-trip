"""Reading an OpenStreetMap ``opening_hours`` value against one moment.

Deliberately small, and deliberately quick to give up. The syntax is large and
this reads the part of it that routinely appears on the places a cycling day
stops at: weekday and month selectors with time ranges, ``24/7``, and ``off``.
Anything else -- public holidays, sunrise, week numbers, comments, fallback
rules -- makes the whole value unreadable, which is reported as unknown.

That asymmetry is the point. A value this cannot parse is a value this says
nothing about: an absent or unreadable ``opening_hours`` leaves a candidate
admissible and reported as unknown, never shut (D-04). Only a value it does
read, saying the place is shut at the moment asked about, is a statement worth
acting on -- and even then it is a crowd-sourced *lead* rather than
verification (D-11, D-29). A run on route 1 met a mapped ``Apr-Oct`` that was
wrong about November; a reader has to be able to see which value was read and
how.

Nothing here touches the network or the filesystem, and nothing here reads a
clock: the moment is always passed in.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from .clock import Moment
from .models.stops import StopHours
from .places import Place
from .result import Issue

__all__ = ["Verdict", "evaluate"]

Reading = Literal["open", "shut", "unknown"]

# Weekdays and months as the syntax writes them, in order, so a range reads as
# a slice rather than as a lookup per name.
_DAYS: tuple[str, ...] = ("mo", "tu", "we", "th", "fr", "sa", "su")
_MONTHS: tuple[str, ...] = (
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
)

# Tokens that put a value outside what this reads. Each one carries a meaning
# this module has no rule for, and guessing at any of them is how a plan comes
# to assert an opening time nobody established.
_UNREADABLE = (
    "ph",
    "sh",
    "sunrise",
    "sunset",
    "dawn",
    "dusk",
    "week",
    "easter",
    "||",
    '"',
    "[",
    "+",
)

_TIME_RANGE = re.compile(r"^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$")
_DAY_SELECTOR = re.compile(r"^[A-Za-z]{2}(-[A-Za-z]{2})?$")
_MONTH_SELECTOR = re.compile(r"^[A-Za-z]{3}(-[A-Za-z]{3})?$")


@dataclass(frozen=True)
class Verdict:
    """What one ``opening_hours`` value says about one moment, and why.

    ``reading`` is the answer and ``reason`` is how it was reached, because a
    verdict a reader cannot check against the value is a figure to be taken on
    trust. ``rule`` names the part of the value that decided it, where one did.
    """

    reading: Reading
    reason: str
    rule: str | None = None
    # The moment the value was read against, as a reader has to be able to
    # check it: the date and the hour, or the hour alone where no date was
    # given, or None where there was no moment to read it at.
    checked_at: str | None = None

    @property
    def shut(self) -> bool:
        """Whether the value *says* the place is shut. Unknown is not shut."""
        return self.reading == "shut"

    def to_dict(self) -> dict[str, str | None]:
        return {
            "reading": self.reading,
            "reason": self.reason,
            "rule": self.rule,
            "checked_at": self.checked_at,
        }


def evaluate(value: str | None, when: Moment | None) -> Verdict:
    """Read ``value`` against ``when``.

    ``when`` may be a full moment or a bare time. A bare time can only answer
    rules that name no weekday and no month, because a Tuesday rule says
    nothing about an unknown day; those rules are reported unknown rather than
    skipped, so a missing date never looks like a missing closure.
    """
    if value is None or not value.strip():
        return Verdict("unknown", "No opening_hours is mapped for this place.")
    text = value.strip()
    lowered = text.lower()
    if any(token in lowered for token in _UNREADABLE):
        return Verdict(
            "unknown",
            f"{text!r} uses part of the opening_hours syntax this does not read, so it is "
            "unknown rather than read as a closure.",
        )
    if when is None:
        return Verdict("unknown", f"{text!r} is mapped, and no moment was given to read it at.")
    date = when.date() if isinstance(when, dt.datetime) else None
    moment = when.time() if isinstance(when, dt.datetime) else when
    checked_at = _moment_text(date, moment)
    if lowered in ("24/7", "24/7 open"):
        return Verdict("open", f"{text!r} is open at every hour.", rule=text, checked_at=checked_at)

    verdict: Verdict | None = None
    unmatched_selectors = False
    for rule in (part.strip() for part in text.split(";")):
        if not rule:
            continue
        read = _read_rule(rule, date, moment)
        if read is None:
            return Verdict(
                "unknown",
                f"{rule!r} in {text!r} is not a rule this reads, so the whole value is "
                "unknown rather than partly believed.",
                checked_at=checked_at,
            )
        matches, open_now = read
        if matches is None:
            # The rule is readable and its selector needs a date this call was
            # not given. It cannot be applied and it cannot be ignored.
            unmatched_selectors = True
            continue
        if matches:
            # Later rules override earlier ones, which is what lets
            # "Mo-Th off; Fr-Sa 16:00-24:00" mean what it says.
            verdict = Verdict(
                "open" if open_now else "shut",
                (
                    f"{rule!r} covers {checked_at}"
                    if open_now
                    else f"{rule!r} has it shut at {checked_at}"
                ),
                rule=rule,
                checked_at=checked_at,
            )
    if verdict is not None:
        return verdict
    if unmatched_selectors:
        return Verdict(
            "unknown",
            f"{text!r} selects by weekday or month and no date was given, so what it says "
            f"at {checked_at} is unknown.",
            checked_at=checked_at,
        )
    if date is None:
        return Verdict(
            "unknown",
            f"No rule in {text!r} applies without a date, so it is unknown at {checked_at}.",
            checked_at=checked_at,
        )
    return Verdict(
        "shut",
        f"No rule in {text!r} covers {_moment_text(date, moment)}, which the syntax reads as shut.",
        rule=text,
    )


def _read_rule(rule: str, date: dt.date | None, moment: dt.time) -> tuple[bool | None, bool] | None:
    """One ``;``-separated rule: whether it applies, and whether it is open.

    Returns None where the rule is not one this reads -- which makes the whole
    value unknown, because a value half understood is a value that can assert a
    closure it does not state. ``(None, _)`` is a rule whose selector needs a
    date the caller did not give.
    """
    tokens = rule.replace(",", " , ").split()
    months: set[int] | None = None
    days: set[int] | None = None
    ranges: list[tuple[dt.time, dt.time]] = []
    closed = False

    index = 0
    while index < len(tokens):
        token = tokens[index]
        index += 1
        if token == ",":
            continue
        lowered = token.lower()
        if lowered in ("off", "closed"):
            closed = True
            continue
        if lowered == "open":
            continue
        if _TIME_RANGE.match(token):
            span = _time_range(token)
            if span is None:
                return None
            ranges.append(span)
            continue
        if _MONTH_SELECTOR.match(token) and lowered[:3] in _MONTHS:
            selected = _span(_MONTHS, lowered, width=3)
            if selected is None:
                return None
            months = (months or set()) | {value + 1 for value in selected}
            continue
        if _DAY_SELECTOR.match(token) and lowered[:2] in _DAYS:
            selected = _span(_DAYS, lowered, width=2)
            if selected is None:
                return None
            days = (days or set()) | selected
            continue
        return None

    if not ranges and not closed:
        return None
    if (months is not None or days is not None) and date is None:
        return None, False
    if months is not None and date is not None and date.month not in months:
        return False, False
    if days is not None and date is not None and date.weekday() not in days:
        return False, False
    if closed and not ranges:
        return True, False
    return True, any(start <= moment < end for start, end in ranges)


def _span(names: tuple[str, ...], token: str, *, width: int) -> set[int] | None:
    """The indices a selector covers, wrapping where the range does (``Sa-Mo``)."""
    first = token[:width]
    if first not in names:
        return None
    start = names.index(first)
    if len(token) == width:
        return {start}
    last = token[width + 1 :]
    if last not in names:
        return None
    end = names.index(last)
    if start <= end:
        return set(range(start, end + 1))
    return set(range(start, len(names))) | set(range(end + 1))


def _time_range(token: str) -> tuple[dt.time, dt.time] | None:
    """One ``HH:MM-HH:MM`` span. ``24:00`` is the end of the day, not hour 24."""
    match = _TIME_RANGE.match(token)
    if match is None:
        return None
    from_h, from_m, to_h, to_m = (int(group) for group in match.groups())
    if from_h > 24 or to_h > 24 or from_m > 59 or to_m > 59:
        return None
    start = dt.time(from_h % 24, from_m)
    end = dt.time(23, 59, 59) if (to_h, to_m) == (24, 0) else dt.time(to_h % 24, to_m)
    if end <= start:
        # A span over midnight. The part after midnight belongs to the next
        # day, which this does not model, so only the evening part is read.
        end = dt.time(23, 59, 59)
    return start, end


def _moment_text(date: dt.date | None, moment: dt.time) -> str:
    """The moment a verdict was read at, as a reader has to be able to check it."""
    clock = moment.strftime("%H:%M")
    if date is None:
        return clock
    return f"{date.strftime('%a %Y-%m-%d')} {clock}"


def stop_hours(place: Place, reading: Verdict | None) -> StopHours | None:
    """The hours reading as it is recorded on a stop, or None where none was made."""
    if reading is None:
        return None
    return StopHours(
        opening_hours=place.tags.get("opening_hours"),
        checked_at=reading.checked_at,
        reading=reading.reading,
        reason=reading.reason,
        rule=reading.rule,
    )


def hours_sentence(reading: Verdict | None, research_ids: Sequence[str] = ()) -> str:
    """What a stop's note says about its place's mapped hours.

    Said on every reading, including unknown. A note that mentions the hours
    only when they are inconvenient leaves a reader unable to tell a place
    checked and open from one never checked at all.

    The reading is of the mapped ``opening_hours`` alone. Where research
    sources stand behind the stop, the note names them, so an unknown mapped
    value does not read as the run knowing nothing (a recorded run: a verified
    opening sat beside "Its opening hours are unknown here").
    """
    if reading is None:
        return ""
    research = (
        f" Research sources for this stop, which this reading does not read: "
        f"{', '.join(research_ids)}."
        if research_ids
        else ""
    )
    if reading.reading == "unknown":
        return (
            f" Its mapped opening hours are unknown: {reading.reason} That is the normal "
            "case and not a sign the place is shut." + research
        )
    if reading.reading == "open":
        return (
            f" Its mapped hours have it open when the rider arrives: "
            f"{reading.reason}. Mapped, not verified -- a crowd-sourced time is a lead." + research
        )
    return (
        f" Its mapped hours say it is shut when the rider arrives: "
        f"{reading.reason}. Mapped, not verified: the value may be wrong, and it is a lead "
        "to settle rather than a closure established." + research
    )


def shut_issue(name: str | None, place: Place, reading: Verdict, document: str = "") -> Issue:
    """One finding per stop whose place the run's own data says is shut then."""
    return Issue(
        code="stop_place_mapped_shut_on_arrival",
        severity="warning",
        message=(
            f"{name or place.name or 'A stop'} is mapped "
            f"{place.tags.get('opening_hours')!r} and that says it is shut when the rider "
            f"arrives: {reading.reason}. The value is crowd-sourced and may be wrong, so "
            "this is a lead to settle rather than an established closure -- but the run "
            "holds it, and a plan that contradicts its own data without saying so is the "
            "fault this reports."
        ),
        detail={
            "name": name or place.name,
            "at_km": round(place.at_km, 3),
            "opening_hours": place.tags.get("opening_hours"),
            "checked_at": reading.checked_at,
            "rule": reading.rule,
            "document": document or None,
        },
    )
