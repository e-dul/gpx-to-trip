"""What a correction reached: the request compared by D-103's table, the days compared after.

A rider's change is compared, never typed by the planner (D-103). The newest
request version is compared with the one the previous proposal answered,
field by field, and each change is given the days it reaches by D-103's
table. Then each day of the chosen variant is compared with the same day of
the previous proposal: the days that differ, and those kept. A day that
differs outside the reach is a warning, because it means either the table
maps a field wrongly or something other than the request changed.

Both halves are reported, so a change the table maps wrongly still shows.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.stops import LOCKED_DECISIONS, MANDATORY_STOPS
from gpx_to_trip.day.figures import line_km
from gpx_to_trip.day.stops import day_areas, day_part_on
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import DayTerms, Stretch, TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.stages import StageArea, StageProposal, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.types.correction import Change, Reach, Reached

# The pace's fields: every day, under the pins.
_PACE_LIMITS = ("buffer_minutes",)

# D-103's table: each request field, and the row that gives its change days.
# A field missing here reaches every day as ``unnamed``; a repository test
# holds the keys to ``TripRequest``'s fields.
_TABLE: dict[str, str] = {
    "title": "none",
    "notes": "none",
    "days": "frame",
    "track": "frame",
    "start_date": "dates",
    "day_terms": "day",
    "default_start_time": "trip",
    "limits": "limits",
    "rider": "pace",
    "preferences": "ranking",
    "stretches": "stretch",
    MANDATORY_STOPS: "line",
    LOCKED_DECISIONS: "line",
}


def _holding(
    days: Sequence[DayPlan], areas: Sequence[StageArea], km: float | None, stated: str | None
) -> list[int]:
    """The day whose scope holds a place at ``km``: D-107's, through ``day_part_on``.

    A place in a night's area is the arriving day's evening, unless the
    rider's words put it before the next day's ride.
    """
    last = max((d.day for d in days), default=0)
    for day in sorted(days, key=lambda d: d.day):
        start_area, area = day_areas(areas, day.start_km, day.end_km, day.day == last)
        held, _ = day_part_on(
            km, stated, day.start_km, day.end_km, day.day == last, area, start_area
        )
        if held:
            return [day.day]
    return []


def request_reach(
    previous_record: RequestRecord,
    record: RequestRecord,
    days: Sequence[DayPlan],
    areas: Sequence[StageArea],
    candidates: Sequence[StopCandidate],
    previous_candidates: Sequence[StopCandidate],
) -> list[Change]:
    """Each field the two request versions differ in, with the days it reaches (D-103).

    ``candidates`` are the stop lines and pins resolved for ``current``, and
    ``previous_candidates`` those for ``previous``. A line added is placed by
    the current resolution, a line removed by the previous one: the request
    alone does not say which day a stop is on. A line the record says it
    replaces (``replaces``, D-55) is one change, reaching the days of both.
    """
    previous, current = previous_record.request, record.request
    every = sorted(d.day for d in days)
    changes: list[Change] = []
    before = previous.model_dump(mode="json")
    after = current.model_dump(mode="json")
    for name in after:
        if before.get(name) == after.get(name):
            continue
        row = _TABLE.get(name)
        if row == "none":
            changes.append(Change(name, "none", []))
        elif row == "frame":
            changes.append(
                Change(
                    name,
                    "frame",
                    every,
                    "the outline again; the pins released in the rider's words",
                )
            )
        elif row == "dates":
            changes.append(Change(name, "dates", every, "every day's date; the split kept"))
        elif row == "day":
            changes += _day_terms(previous, current, every)
        elif row == "trip":
            own = {d for d, terms in current.day_terms.items() if terms.start_time is not None}
            changes.append(Change(name, "trip", [d for d in every if d not in own]))
        elif row == "limits":
            changes += _limits(before[name], after[name], current, every)
        elif row == "pace":
            changes += [
                Change(f"rider.{key}", "pace", every)
                for key in _differing(before[name], after[name])
            ]
        elif row == "ranking":
            changes += [
                Change(
                    f"preferences.{key}",
                    "ranking",
                    every,
                    "every day's ranking and fill, not the split",
                )
                for key in _differing(before[name], after[name])
            ]
        elif row == "stretch":
            changes += _stretches(previous, current, days)
        elif row == "line":
            changes += _lines(
                name,
                before[name],
                after[name],
                record,
                (days, areas),
                candidates,
                previous_candidates,
            )
        else:
            changes.append(
                Change(name, "unnamed", every, "a field D-103's table does not name: every day")
            )
    return changes


def _differing(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    return sorted(key for key in {*before, *after} if before.get(key) != after.get(key))


def _day_terms(previous: TripRequest, current: TripRequest, every: list[int]) -> list[Change]:
    changes = []
    for day in sorted({*previous.day_terms, *current.day_terms}):
        old = previous.day_terms.get(day)
        new = current.day_terms.get(day)
        # An entry added or removed is compared with an empty one, so only what
        # it states is a change.
        old_dump = (old or DayTerms()).model_dump(mode="json")
        new_dump = (new or DayTerms()).model_dump(mode="json")
        for key in _differing(old_dump, new_dump):
            reached = [day] if day in every else []
            changes.append(
                Change(
                    f"day_terms.{day}.{key}",
                    "day",
                    reached,
                    None if reached else f"day {day} is not a day of this split",
                )
            )
    return changes


def _limits(
    before: dict[str, Any], after: dict[str, Any], current: TripRequest, every: list[int]
) -> list[Change]:
    changes = []
    for key in _differing(before, after):
        if key in _PACE_LIMITS:
            changes.append(Change(f"limits.{key}", "pace", every))
            continue
        own = {
            d
            for d, terms in current.day_terms.items()
            if getattr(terms.limits, key, None) is not None
        }
        changes.append(Change(f"limits.{key}", "trip", [d for d in every if d not in own]))
    return changes


def _stretches(
    previous: TripRequest, current: TripRequest, days: Sequence[DayPlan]
) -> list[Change]:
    """A stretch changed reaches the days it covers, in either version (``stretch_at``)."""
    changes = []
    for index in range(max(len(previous.stretches), len(current.stretches))):
        held = [
            r.stretches[index] if index < len(r.stretches) else None for r in (previous, current)
        ]
        if held[0] is not None and held[0] == held[1]:
            continue
        reached = sorted(
            day.day
            for day in days
            if any(
                stretch is not None and _covers(request, stretch, day)
                for request, stretch in zip((previous, current), held, strict=True)
            )
        )
        changes.append(Change(f"stretches.{index}", "stretch", reached))
    return changes


def _covers(request: TripRequest, stretch: Stretch, day: DayPlan) -> bool:
    """Whether ``stretch`` is the route's anywhere along ``day``: at its start, or where one begins."""
    points = [day.start_km] + [
        s.from_km
        for s in request.stretches
        if s.from_km is not None and day.start_km < s.from_km < day.end_km
    ]
    return any(request.stretch_at(km) is stretch for km in points)


def _lines(
    name: str,
    before: list[str],
    after: list[str],
    record: RequestRecord,
    split: tuple[Sequence[DayPlan], Sequence[StageArea]],
    candidates: Sequence[StopCandidate],
    previous_candidates: Sequence[StopCandidate],
) -> list[Change]:
    """A stop line reaches the day it resolved on; a pin the two days beside its night.

    A line added is read in the current resolution, one removed in the
    previous one, and an edit (the record's ``replaces``) is one change
    reaching the days of both its lines.
    """
    edited = {e.replaces: e.line for e in record.replaces if e.field == name}
    changes = []
    for line in before:
        if line in after:
            continue
        old_days, old_note = _line_days(name, line, previous_candidates, split)
        if line in edited and edited[line] not in before:
            new_line = edited[line]
            new_days, note = _line_days(name, new_line, candidates, split)
            changes.append(
                Change(
                    f"{name}: {line!r} edited to {new_line!r}",
                    "stop",
                    sorted({*old_days, *new_days}),
                    note or old_note,
                )
            )
        else:
            changes.append(
                Change(
                    f"{name}: {line!r} removed",
                    _kind(name, line, previous_candidates),
                    old_days,
                    old_note,
                )
            )
    for line in after:
        if line in before or line in edited.values():
            continue
        days, note = _line_days(name, line, candidates, split)
        changes.append(Change(f"{name}: {line!r} added", _kind(name, line, candidates), days, note))
    return changes


def _resolved(name: str, line: str, resolved: Sequence[StopCandidate]) -> StopCandidate | None:
    return next((c for c in resolved if c.candidate_id == candidate_id(name, line)), None)


def _kind(name: str, line: str, resolved: Sequence[StopCandidate]) -> Reach:
    found = _resolved(name, line, resolved)
    return "pin" if found is not None and found.day_end else "stop"


def _line_days(
    name: str,
    line: str,
    resolved: Sequence[StopCandidate],
    split: tuple[Sequence[DayPlan], Sequence[StageArea]],
) -> tuple[list[int], str | None]:
    """The days a line reaches, and why none where it reaches none."""
    found = _resolved(name, line, resolved)
    if found is None:
        return [], "not resolved, so it reaches no day; resolve-stops places it"
    if found.day_end:
        night = found.reading.day
        return [d.day for d in split[0] if d.day in (night, night + 1)], None
    km = line_km(found)
    if km is None:
        return [], f"resolved to no place ({found.outcome.resolution}), so it reaches no day"
    days = _holding(*split, km, getattr(found.reading, "day_part", None))
    return days, None if days else "placed on no day of this split"


def reach(
    compared_with: str,
    request_from: str | None,
    request_to: str | None,
    changes: list[Change],
    previous_days: Sequence[DayPlan] | None,
    current_days: Sequence[DayPlan] | None,
    variant_id: str | None,
    other_inputs: Sequence[str] = (),
) -> Reached:
    """Combine the request's changes with each day compared: differs or kept.

    The days are compared only where the same variant holds the same days in
    both proposals; a frame change returns to the outline, and nothing is
    compared day by day.
    """
    frame = any(c.reach == "frame" for c in changes)
    reached = sorted({day for c in changes for day in c.days})
    differ = kept = None
    if previous_days is not None and current_days is not None and not frame:
        compared = days_compared(previous_days, current_days)
        if compared is None:
            frame = True
        else:
            differ, kept = compared
    return Reached(
        compared_with,
        request_from,
        request_to,
        variant_id,
        changes,
        frame,
        reached,
        differ,
        kept,
        list(other_inputs),
    )


def days_compared(
    previous: Sequence[DayPlan], current: Sequence[DayPlan]
) -> tuple[list[int], list[int]] | None:
    """The days that differ and those kept, each compared whole with the same day before.

    None where the two hold different days: no day is the same day of both.
    """
    old = {d.day: d.model_dump(mode="json") for d in previous}
    new = {d.day: d.model_dump(mode="json") for d in current}
    if set(old) != set(new):
        return None
    return sorted(d for d in new if new[d] != old[d]), sorted(d for d in new if new[d] == old[d])


def proposal_reach(
    previous_path: str,
    previous: StageProposal,
    request_path: str,
    requests: tuple[RequestRecord, RequestRecord],
    areas: Sequence[StageArea],
    candidates: Sequence[StopCandidate],
    previous_candidates: Sequence[StopCandidate],
    variants: Sequence[StageVariant],
    selected: str | None,
    other_inputs: list[str],
) -> Reached:
    """The reach of a new proposal against the previous one.

    ``requests`` are the record ``previous`` answered and the one the new
    proposal answers, at ``request_path``; ``areas``, ``candidates`` and
    ``variants`` are the new proposal's, ``previous_candidates`` the stops and
    pins the previous one was derived from. The days are compared on
    ``selected``, the variant the run last selected, where both proposals hold
    it, else on the first variant both hold. ``other_inputs`` are
    ``inputs_changed``'s.
    """
    held = {v.variant_id for v in previous.variants}
    both = [v.variant_id for v in variants if v.variant_id in held]
    variant_id = selected if selected in both else (both[0] if both else None)
    old_days = next((v.days for v in previous.variants if v.variant_id == variant_id), None)
    new_days = next((v.days for v in variants if v.variant_id == variant_id), None)
    changes = request_reach(
        requests[0],
        requests[1],
        new_days or old_days or [],
        areas,
        candidates,
        previous_candidates,
    )
    return reach(
        previous_path,
        previous.request_record,
        request_path,
        changes,
        old_days,
        new_days,
        variant_id,
        other_inputs,
    )


def inputs_changed(
    previous: Mapping[str, Any],
    request_records: Collection[Any],
    derived_from: Sequence[str],
    parameters: Mapping[str, Any],
) -> list[str]:
    """The inputs besides the request that differ from a previous proposal's: a day's change explained.

    ``previous`` is that proposal's manifest row. Compared: the documents it was
    derived from, ``request_records`` aside, and the settings a call gives (the
    buffer, the splits asked).
    """
    before = [p for p in previous.get("derived_from") or [] if p not in request_records]
    now = [p for p in derived_from if p not in request_records]
    changed = sorted(set(before) ^ set(now))
    held = previous.get("parameters") or {}
    changed += [key for key in ("buffer_minutes", "splits") if held.get(key) != parameters.get(key)]
    return changed
