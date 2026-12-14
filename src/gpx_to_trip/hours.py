"""Reading an OpenStreetMap ``opening_hours`` value against one moment.

Deliberately small, and deliberately quick to give up. The syntax is large and
this reads the part of it that routinely appears on the places a cycling day
stops at: weekday and month selectors, dates of the year (``Dec 24``,
``Sep 23-Dec 01``), days from Easter (``easter -2 days``), time ranges,
``24/7``, ``off``, and ``PH`` where the day's holiday status is known (D-101).
Anything else -- school holidays, sunrise, week numbers, years, comments, fallback rules -- makes the whole
value unreadable, which is reported as unknown.

``read_place`` reads a place's value on a ride date where the route is: the
date's holiday status from the store of local facts, and a place a trading
ban may close read unknown on a day the ban closes it, a day shops close
early, or a day whose status the store cannot place, the reading naming why
(D-101). A chain's facts are added as leads, never as a verdict.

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

from gpx_to_trip.local_facts import LocalFacts, chain_leads, covered
from gpx_to_trip.models.base import Claim
from gpx_to_trip.models.research import ClaimFinding, MergedCandidate
from gpx_to_trip.models.sources import period_covers
from gpx_to_trip.models.stops import StopHours
from gpx_to_trip.types.places import Place
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.stops import Verdict
from gpx_to_trip.utils.clock import Moment

__all__ = ["claim_for", "evaluate", "read_place", "schedule_answers", "schedule_unreadable"]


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
    "sh",
    "sunrise",
    "sunset",
    "dawn",
    "dusk",
    "week",
    "||",
    '"',
    "[",
    "+",
)

# A date of the year, or a span of them: ``Dec 24``, ``Dec 24-26``,
# ``Sep 23-Dec 01``. Never a time's hour: ``Dec 10:00`` is a month and a time.
_MONTH_DAY = re.compile(
    r"\b([A-Za-z]{3}) (\d{1,2})(?![:\d])(?:-(?:([A-Za-z]{3}) )?(\d{1,2})(?![:\d]))?"
)
# Easter Sunday, or a day a number of days from it: ``easter``, ``easter -2
# days`` (Good Friday), ``easter +1 day`` (Easter Monday).
_EASTER = re.compile(r"\beaster(?:\s*([+-])\s*(\d{1,3})\s*days?\b)?", re.IGNORECASE)
_SPAN_MARK = "@days"
# Dates of the year from and to, or a number of days from Easter Sunday.
_DaySpan = tuple[tuple[int, int], tuple[int, int]] | int
_TIME_RANGE = re.compile(r"^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$")
_DAY_SELECTOR = re.compile(r"^[A-Za-z]{2}(-[A-Za-z]{2})?$")
_MONTH_SELECTOR = re.compile(r"^[A-Za-z]{3}(-[A-Za-z]{3})?$")


class _HolidayUnknown(Exception):
    """A ``PH`` rule decides the reading and whether the date is a holiday is unknown."""


def evaluate(value: str | None, when: Moment | None, holiday: bool | None = None) -> Verdict:
    """Read ``value`` against ``when``.

    ``when`` may be a full moment or a bare time. A bare time can only answer
    rules that name no weekday and no month, because a Tuesday rule says
    nothing about an unknown day; those rules are reported unknown rather than
    skipped, so a missing date never looks like a missing closure.

    ``holiday`` is whether the date is a public holiday, None unknown. A ``PH``
    selector selects the date where it is one; where that is unknown and the
    rule's other selectors do not select the date, the whole value is unknown
    (D-04, D-101).
    """
    if value is None or not value.strip():
        return Verdict("unknown", "No opening_hours is mapped for this place.")
    text = value.strip()
    lowered = text.lower()
    if any(token in _EASTER.sub(" ", lowered) for token in _UNREADABLE):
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
        try:
            read = _read_rule(rule, date, moment, holiday)
        except _HolidayUnknown:
            return Verdict(
                "unknown",
                f"{rule!r} in {text!r} applies on public holidays, and whether "
                f"{checked_at} falls on one is unknown, so the whole value is unknown.",
                checked_at=checked_at,
            )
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


def schedule_unreadable(value: str) -> str | None:
    """Why a research schedule is not one ``evaluate`` reads; None where it is (D-109).

    The same reading as a mapped value's: a schedule this cannot read is
    unknown on every date, never partly believed (D-04).
    """
    text = value.strip()
    lowered = text.lower()
    if not text:
        return "it is empty"
    found = [token for token in _UNREADABLE if token in _EASTER.sub(" ", lowered)]
    if found:
        return f"it uses {found[0]!r}, a part of the syntax this does not read"
    if lowered in ("24/7", "24/7 open"):
        return None
    probe = dt.date(2027, 1, 4)
    for rule in (part.strip() for part in text.split(";")):
        if rule and _read_rule(rule, probe, dt.time(12), holiday=False) is None:
            return f"{rule!r} is not a rule this reads"
    return None


def schedule_answers(value: str, day: dt.date) -> bool | None:
    """Whether a research schedule says anything for ``day`` (D-109); None unreadable.

    A rule naming no month and no date holds all year. Where every rule names
    months or dates of the year, a day in none of them is one the source gave
    no rule for: the map data reads
    such a month as shut, research may not, so the schedule does not answer it
    and the day's hours stay unknown.
    """
    if schedule_unreadable(value) is not None:
        return None
    covered = False
    for rule in (part.strip() for part in value.strip().split(";")):
        if not rule:
            continue
        period = _rule_period(rule, day)
        if period is None:
            return True
        covered = covered or period
    return covered


def _rule_period(rule: str, day: dt.date) -> bool | None:
    """Whether a readable rule's months or dates of the year hold ``day``; None naming none."""
    rule, spans = _month_days(rule)
    months: set[int] | None = None
    for token in rule.replace(",", " , ").split():
        lowered = token.lower()
        if _MONTH_SELECTOR.match(token) and lowered[:3] in _MONTHS:
            months = (months or set()) | {i + 1 for i in _span(_MONTHS, lowered, width=3) or ()}
    if months is None and not spans:
        return None
    return (months is None or day.month in months) and (
        not spans or any(_in_span(span, day) for span in spans)
    )


def claim_for(
    candidate: MergedCandidate, claim: Claim, date: dt.date | None
) -> ClaimFinding | None:
    """The place's merged finding on ``claim`` for ``date``, its hours read from a schedule (D-109).

    The date's own findings first (``claim_on``); for ``hours`` with none,
    a finding's schedule that answers the date, its sources' stated periods
    not excluding it. Two such schedules that differ are a contradiction
    (D-76). None where nothing answers: the date's hours are unknown.
    """
    own = candidate.claim_on(claim, date)
    if own is not None or claim != "hours" or date is None:
        return own
    found = [
        hours
        for finding in candidate.findings
        if (hours := finding.claims.get("hours")) is not None
        and hours.schedule is not None
        and hours.status in ("lead", "confirmed")
        and schedule_answers(hours.schedule, date)
        and not _excluded(finding.schedule_applies_to, date)
    ]
    if not found:
        return None
    if len({" ".join((f.schedule or "").split()).lower() for f in found}) == 1:
        return found[0]
    cited = list(dict.fromkeys(i for f in found for i in f.source_ids))
    return ClaimFinding(status="contradicted", source_ids=cited)


def _excluded(periods: Sequence[str], date: dt.date) -> bool:
    """Whether the stated periods exclude ``date``: one says no and none says yes (D-29)."""
    read = [period_covers(p, date) for p in periods]
    return False in read and True not in read


def _read_rule(
    rule: str, date: dt.date | None, moment: dt.time, holiday: bool | None = None
) -> tuple[bool | None, bool] | None:
    """One ``;``-separated rule: whether it applies, and whether it is open.

    Returns None where the rule is not one this reads -- which makes the whole
    value unknown, because a value half understood is a value that can assert a
    closure it does not state. ``(None, _)`` is a rule whose selector needs a
    date the caller did not give.
    """
    rule, spans = _month_days(rule)
    if spans is None:
        return None
    tokens = rule.replace(",", " , ").split()
    months: set[int] | None = None
    days: set[int] | None = None
    public_holiday = False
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
        if lowered == "ph":
            public_holiday = True
            continue
        if lowered.startswith(_SPAN_MARK):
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
    if (months is not None or days is not None or public_holiday or spans) and date is None:
        return None, False
    if months is not None and date is not None and date.month not in months:
        return False, False
    if spans and date is not None and not any(_in_span(span, date) for span in spans):
        return False, False
    # A weekday and PH in one selector are either: "Su,PH off" is shut on a
    # Sunday and on a holiday.
    in_days = days is not None and date is not None and date.weekday() in days
    if date is not None and (days is not None or public_holiday) and not in_days:
        if not public_holiday:
            return False, False
        if holiday is None:
            raise _HolidayUnknown
        if not holiday:
            return False, False
    if closed and not ranges:
        return True, False
    return True, any(start <= moment < end for start, end in ranges)


def _month_days(rule: str) -> tuple[str, list[_DaySpan] | None]:
    """The rule with each date of the year (``Dec 24``, ``Dec 24-26``, ``Sep 23-Dec 01``)
    and each day from Easter put by a mark, and the spans they cover; None where
    one names no real date."""
    spans: list[_DaySpan] = []

    def easter(match: re.Match[str]) -> str:
        sign, days = match.groups()
        spans.append(0 if days is None else int(days) * (-1 if sign == "-" else 1))
        return f" {_SPAN_MARK}{len(spans)} "

    def mark(match: re.Match[str]) -> str:
        first_month, first_day, last_month, last_day = match.groups()
        start = _month_day(first_month, first_day)
        end = start if last_day is None else _month_day(last_month or first_month, last_day)
        if start is None or end is None:
            raise ValueError
        spans.append((start, end))
        return f" {_SPAN_MARK}{len(spans)} "

    try:
        return _MONTH_DAY.sub(mark, _EASTER.sub(easter, rule)), spans
    except ValueError:
        return rule, None


def _month_day(month: str, day: str) -> tuple[int, int] | None:
    """A month and a day of it, as numbers; None where the pair names no date."""
    if month.lower() not in _MONTHS:
        return None
    number = _MONTHS.index(month.lower()) + 1
    try:
        dt.date(2000, number, int(day))  # a leap year, so Feb 29 is a date
    except ValueError:
        return None
    return number, int(day)


def _in_span(span: _DaySpan, date: dt.date) -> bool:
    """Whether ``date`` falls in a span of dates of the year, wrapping its end (``Dec 24-Jan 02``),
    or is the day that many days from its year's Easter Sunday."""
    if isinstance(span, int):
        return date == easter_sunday(date.year) + dt.timedelta(days=span)
    start, end, today = span[0], span[1], (date.month, date.day)
    return start <= today <= end if start <= end else today >= start or today <= end


def easter_sunday(year: int) -> dt.date:
    """Easter Sunday in the Gregorian calendar (the anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    weekday = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * weekday) // 433
    month = (h + weekday - 7 * m + 90) // 25
    return dt.date(year, month, (h + weekday - 7 * m + 33 * month + 19) % 32)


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


def read_place(place: Place, when: Moment | None, local_facts: LocalFacts | None = None) -> Verdict:
    """``place``'s mapped hours at ``when``, on the date where the route is (D-101).

    Without local facts or a date, the value alone, as ``evaluate`` reads it.
    With both, the date's holiday status reads a ``PH`` rule; a place the
    day's trading rule may close (``covered``) reads unknown on a ban day, an
    early-closing day, or a day whose status is unknown, the reason naming
    why and the mapped value's own reading beside it, never shut. A chain's
    facts are added as leads where the place maps no hours or its mapped
    hours do not hold that day: a lead, weighing nothing, never verified.
    """
    value = place.tags.get("opening_hours")
    on = when.date() if isinstance(when, dt.datetime) else None
    if local_facts is None or on is None:
        return evaluate(value, when)
    day = local_facts.day(place.at_km, on)
    verdict = evaluate(value, when, day.holiday)
    holiday_read = (
        day.holiday is not None and bool(value) and "ph" in value.lower().replace(",", " ").split()
    )
    restricted = covered(place, day) and day.restricts
    leads = tuple(chain_leads(place, day.country)) if restricted or not value else ()
    lead_words = "".join(
        f" A lead about its chain, not verified: {lead.statement} ({lead.title}, "
        f"retrieved {lead.retrieved})."
        for lead in leads
    )
    for fact in (*day.facts, *leads):
        local_facts.cited.setdefault(fact.id, fact)
    if restricted:
        return Verdict(
            "unknown",
            f"{day.restriction()}: the mapped value read alone says {verdict.reading} "
            f"({verdict.reason}).{lead_words}",
            checked_at=verdict.checked_at,
            facts=(*day.facts, *leads),
        )
    if not holiday_read and not leads:
        return verdict
    return Verdict(
        verdict.reading,
        verdict.reason + lead_words,
        rule=verdict.rule,
        checked_at=verdict.checked_at,
        facts=(*(day.facts if holiday_read else ()), *leads),
    )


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
        local_facts=[fact.id for fact in reading.facts],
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
