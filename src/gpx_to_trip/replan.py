"""§10: what a re-plan changed against the last saved plan (D-89).

A new proposal is compared with every stop of the plan the rider last saw --
place, position and minutes -- so nothing they were shown goes without a word.
A stop is paired by what it is, never by ``break_id``, which carries the riding
time and changes with the speed: a rider's stop by its request line, a rule's
by the A-18 window that holds its old position, the window a settle may reach
(D-60). What is found goes into each day's issues, beside its other findings:

- ``planned_place_reapplicable`` (info): a place the plan held, no longer held,
  inside a break's window -- a settle can give it back. It names the break,
  what the break holds now and its options (A-18's best three).
- ``planned_place_out_of_reach`` (warning): such a place outside every
  break's window. Keeping it is the rider's line with its minutes.
- ``planned_stop_minutes_changed`` (warning): a rider's stop, its line
  unchanged, holding other minutes.
- ``planned_day_changed`` (info): the rest -- a rule break's minutes or
  position, a stop with none in its window now, the day's end -- told and
  never asked,
  since the day promises totals and placement promises no minutes (D-14, D-85).

The first three are what the rider is asked before a selection. A line the
rider changed has a new id and pairs with nothing: their change is not asked
back. Pure: the plan, the variant, the view and the pacing come in as values.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from typing import Any

from gpx_to_trip.legs import window_km
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.stages import StageVariant
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Leg, ViewBin

__all__ = ["changes_from_plan"]

# A stop this much along the route from where the plan had it has moved: the
# off-ride tolerance (D-39), below which a position is the same place.
_MOVED_KM = 0.1
# Minutes are whole (D-34); half a minute apart is a change.
_CHANGED_MIN = 0.5


def changes_from_plan(
    plan: Plan,
    variant: StageVariant,
    view: Sequence[ViewBin],
    pacing: TripPacing,
    candidate_ids: Collection[str],
) -> StageVariant:
    """``variant`` with what it changed against ``plan`` in each day's issues.

    ``candidate_ids`` are the request's lines as the proposal resolved them: a
    rider's stop of the plan whose line is not among them was changed or
    removed by the rider, and is not reported.
    """
    breaks = _breaks(variant, view, pacing)
    held = {
        s.placement.place_ref: (d.day, s)
        for d in variant.days
        for s in d.stops
        if s.placement and s.placement.place_ref
    }
    riders = {s.candidate_id: (d.day, s) for d in variant.days for s in d.stops if s.candidate_id}
    found: dict[int, list[Issue]] = {}
    told: dict[int, list[str]] = {}
    label = f"plan v{plan.version}"

    for old_day in plan.days:
        for old in old_day.stops:
            if old.at_km is None:
                continue
            if old.candidate_id is not None:
                if old.candidate_id not in candidate_ids or old.candidate_id not in riders:
                    continue
                number, new = riders[old.candidate_id]
                if abs(new.duration_min - old.duration_min) >= _CHANGED_MIN:
                    found.setdefault(number, []).append(_minutes_changed(label, old, new))
                elif new.at_km is not None and abs(new.at_km - old.at_km) > _MOVED_KM:
                    told.setdefault(number, []).append(_moved(old, new))
                continue
            if old.break_id is None:
                continue
            ref = old.placement.place_ref if old.placement else None
            # A stop holding the plan's place is its counterpart, whatever
            # placed it -- a rider's line now there included; else the break
            # whose window holds the old position.
            paired = held.get(ref) if ref is not None else None
            if paired is None:
                paired = next(
                    (b[:2] for b in breaks if b[2][0] - 1e-6 <= old.at_km <= b[2][1] + 1e-6), None
                )
            if ref is not None and ref not in held:
                target = next(
                    (b for b in breaks if b[2][0] - 1e-6 <= old.at_km <= b[2][1] + 1e-6), None
                )
                if target is not None:
                    found.setdefault(target[0], []).append(_reapplicable(label, old, ref, *target))
                else:
                    number = _day_at(variant, old.at_km)
                    found.setdefault(number, []).append(_out_of_reach(label, old, ref))
                continue
            if paired is None:
                told.setdefault(_day_at(variant, old.at_km), []).append(
                    f"{old.name} at km {old.at_km:.1f} has no stop within its window now"
                )
            else:
                number, new = paired
                if abs(new.duration_min - old.duration_min) >= _CHANGED_MIN:
                    told.setdefault(number, []).append(
                        f"{old.name} {old.duration_min:.0f} -> {new.duration_min:.0f} min"
                        f" ({new.name})"
                    )
                elif new.at_km is not None and abs(new.at_km - old.at_km) > _MOVED_KM:
                    told.setdefault(number, []).append(_moved(old, new))

    for old_day in plan.days:
        new_day = next((d for d in variant.days if d.day == old_day.day), None)
        before = (old_day.schedule or {}).get("day_end_time")
        after = ((new_day.schedule or {}) if new_day else {}).get("day_end_time")
        if new_day is not None and before and after and before != after:
            told.setdefault(new_day.day, []).insert(0, f"the day ends {after}, not {before}")

    for number, items in told.items():
        found.setdefault(number, []).append(
            Issue(
                code="planned_day_changed",
                severity="info",
                message=f"Against {label}: " + "; ".join(items) + ".",
                detail={"plan_version": plan.version, "day": number, "changes": items},
            )
        )
    if not found:
        return variant
    return variant.model_copy(
        update={"days": [_with_issues(day, found.get(day.day, [])) for day in variant.days]}
    )


def _breaks(
    variant: StageVariant, view: Sequence[ViewBin], pacing: TripPacing
) -> list[tuple[int, PlannedStop, tuple[float, float]]]:
    """Each rule break of ``variant``, its day and the window a settle may reach.

    An area's own span, else A-18's riding minutes either side of the mark.
    """
    speed = pacing.speed.detour_speed_kmh
    found = []
    for day in variant.days:
        legs = [
            Leg(b.from_km, b.to_km, b.ascent_m)
            for b in view
            if b.from_km >= day.start_km - 1e-6 and b.to_km <= day.end_km + 1e-6
        ]
        leg_times = [pacing.speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
        marks = {
            s.get("break_id"): s.get("after_h") for s in (day.schedule or {}).get("stops") or []
        }
        for stop in day.stops:
            if stop.break_id is None or stop.candidate_id is not None or stop.at_km is None:
                continue
            if stop.span is not None:
                low, high = stop.span.from_km, stop.span.to_km
            else:
                position = stop.placement.position_at_km if stop.placement else None
                mark = marks.get(stop.break_id)
                low, high = window_km(
                    position if position is not None else stop.at_km,
                    speed,
                    legs,
                    leg_times,
                    mark if isinstance(mark, int | float) else None,
                )
            found.append((day.day, stop, (low, high)))
    return found


def _day_at(variant: StageVariant, at_km: float) -> int:
    """The variant's day holding ``at_km``, the last where none does."""
    return next(
        (d.day for d in variant.days if d.start_km - 1e-6 <= at_km <= d.end_km + 1e-6),
        variant.days[-1].day,
    )


def _with_issues(day: DayPlan, issues: list[Issue]) -> DayPlan:
    if not issues:
        return day
    schedule: dict[str, Any] = dict(day.schedule or {})
    schedule["violations"] = [
        *(schedule.get("violations") or []),
        *(issue.to_dict() for issue in issues),
    ]
    return day.model_copy(update={"schedule": schedule})


def _moved(old: PlannedStop, new: PlannedStop) -> str:
    return f"{old.name} km {old.at_km:.1f} -> km {new.at_km:.1f}"


def _minutes_changed(label: str, old: PlannedStop, new: PlannedStop) -> Issue:
    return Issue(
        code="planned_stop_minutes_changed",
        severity="warning",
        message=(
            f"{label} gave {old.name} (km {old.at_km:.1f}) {old.duration_min:.0f} min; this "
            f"variant gives it {new.duration_min:.0f} ({new.minutes_origin}). Its line is "
            "unchanged, so the rider is asked before a selection."
        ),
        detail={
            "candidate_id": old.candidate_id,
            "name": old.name,
            "at_km": new.at_km,
            "minutes_before": old.duration_min,
            "minutes_after": new.duration_min,
            "minutes_origin": new.minutes_origin,
        },
    )


def _reapplicable(
    label: str,
    old: PlannedStop,
    ref: str,
    _day: int,
    now: PlannedStop,
    window: tuple[float, float],
) -> Issue:
    holds = now.placement.place_ref if now.placement and now.placement.place_ref else None
    options = [{"name": a.name, "at_km": a.at_km} for a in now.alternatives[:3]]
    named = ", ".join(
        f"{o['name']} (km {o['at_km']:.1f})" if o["at_km"] is not None else o["name"]
        for o in options
    )
    return Issue(
        code="planned_place_reapplicable",
        severity="info",
        message=(
            f"{label} held {old.name} ({ref}, km {old.at_km:.1f}), which this variant does not. "
            f"It is inside break {now.break_id}'s window (km {window[0]:.1f}-"
            f"{window[1]:.1f}), which now holds {now.name}"
            + (f" ({holds})" if holds else "")
            + (f"; its options: {named}" if named else "")
            + ". A settle gives it back; the rider is asked which they keep."
        ),
        detail={
            "place_ref": ref,
            "name": old.name,
            "at_km": old.at_km,
            "break_id": now.break_id,
            "window_km": [round(window[0], 3), round(window[1], 3)],
            "holds": {"name": now.name, "place_ref": holds, "minutes": now.duration_min},
            "options": options,
        },
    )


def _out_of_reach(label: str, old: PlannedStop, ref: str) -> Issue:
    return Issue(
        code="planned_place_out_of_reach",
        severity="warning",
        message=(
            f"{label} held {old.name} ({ref}, km {old.at_km:.1f}), and no break of this "
            "variant reaches it: it is outside every break's window (A-18). Keeping it is the "
            "rider's line with its minutes, after their yes."
        ),
        detail={"place_ref": ref, "name": old.name, "at_km": old.at_km},
    )
