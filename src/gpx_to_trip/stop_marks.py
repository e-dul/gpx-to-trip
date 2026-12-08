"""The merge of marks: where a day's rule stops fall once the rider's own are in.

The rest, meal and resupply marks the rule derives are merged with the rider's
own stops (D-85): a lower mark within ``AREA_STRETCH_H`` of a higher one folds
into it, adding its purpose, and the precedence between them is the rider's
stop, then the meal, then a break, then a resupply. ``StopAddition`` is a stop
added beside a day's budget -- a decision, not a rule's output -- and carries
what placed it (D-90). ``rule_stop`` makes a mark a stop, and each stop carries
a ``criterion`` -- the riding-time mark that placed it, the stretch since the
previous stop, and that stretch's climbing with its steepest leg (D-33);
``criterion_sentence`` is that criterion as prose, used here and by placement.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Any

from gpx_to_trip.constants.pacing import AREA_STRETCH_H
from gpx_to_trip.legs import Leg, ascent_between, km_at_riding_h, riding_h_at_km
from gpx_to_trip.models.request import RouteInterval
from gpx_to_trip.pacing import TripPacing

# Two time marks are the same mark within this tolerance, in hours.
MARK_TOLERANCE_H = 1e-9


# Which mark a stop is when two fold together: the rider's own stop, then the
# meal, then a break, then a resupply (D-85).
_PRECEDENCE = {"rider": 0, "meal": 1, "rest": 2, "resupply": 3}


# The purposes a rule mark serves, and the origins of a stated length (D-90).
RULE_PURPOSES = ("rest", "meal", "resupply")


STATED_ORIGINS = ("rider", "source")


@dataclass(frozen=True)
class StopAddition:
    """Stop time added to a day beside its budget, and what placed it.

    An addition is a decision rather than a rule's output -- a researched
    visit, a stop the rider asked for -- so it carries ``placed_by``: the
    account of what put it in the day. The budget it sits beside keeps its own
    assumptions, which is the whole point. Before this there was no third mode,
    so a day that gained a visit had to restate its whole stop time as stated
    and lost A-12's derivation of the minutes the rule produced.
    """

    name: str
    minutes: float
    placed_by: str
    at_km: float | None = None
    source_ids: list[str] = field(default_factory=list)
    # What kind of stop it is, where the rider's line said: only a meal or food
    # stop is the day's meal (D-14). None reads as no meal.
    kind: str | None = None
    # What the stop serves after the merge: its own kind and each rule mark
    # that folded into it (D-85). Empty before the merge.
    purposes: list[str] = field(default_factory=list)
    # The stop candidate the addition was resolved from, where there is one,
    # so the placement step finds its merged minutes without matching names.
    ref: str | None = None
    # Where ``minutes`` came from (D-90): rider, source, effort or none. A
    # merge that gives the stop a folded mark's length gives it that mark's
    # origin. rider and source are stated: no effort mark competes with one
    # (D-85). None for a caller that does not say, so it is not stated.
    minutes_origin: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("a stop addition must be named")
        if self.minutes < 0:
            raise ValueError("minutes must not be negative")
        if not self.placed_by.strip():
            raise ValueError(
                "a stop addition must say what placed it: minutes added to a day with no "
                "account of their own are the provenance D-05 requires an estimate to carry"
            )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Mark:
    """One stop of the merge: a rule's mark or a rider's stop, and what it serves.

    Internal to the merge. ``purposes`` starts with the mark's own and gains
    each lower mark that folded into it; ``rule`` says which rule placed a rule
    mark (``rhythm`` or ``effort``), None for the rider's. ``folded_h`` is the
    riding hour each folded mark was due at, so what a fold took away can be
    read where the mark would have stood (D-89).
    """

    h: float
    kind: str
    rule: str | None
    purposes: list[str]
    addition: int | None = None
    folded_h: list[float] = field(default_factory=list)


def distinct(values: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(values))


def fold_or_place(marks: list[Mark], mark: Mark) -> None:
    """Fold ``mark`` into a higher stop within the window, or place it."""
    near = [
        other
        for other in marks
        if abs(other.h - mark.h) <= AREA_STRETCH_H + MARK_TOLERANCE_H
        and _PRECEDENCE[other.kind] <= _PRECEDENCE[mark.kind]
    ]
    if near:
        target = min(near, key=lambda other: abs(other.h - mark.h))
        target.purposes.append(mark.kind)
        target.folded_h += [mark.h, *mark.folded_h]
        return
    marks.append(mark)
    marks.sort(key=lambda other: other.h)


def merge_marks(
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    activity_h: float,
    counted_h: float,
    pacing: TripPacing,
    additions: Sequence[StopAddition],
) -> list[Mark]:
    """The day's stops in riding order, each the mark that won and what folded into it.

    One pass along the day's riding time (D-85). The next break
    is due one interval after the last stop placed, whatever its kind -- the
    rider's rhythm, or an hour under the effort model -- and the next meal one
    meal interval after the last meal, so frequent breaks never push the meal
    back. The effort model's marks stay out of the final hour (A-12); a
    rider's rhythm places into it (D-85), a meal rhythm as a break rhythm. A rider's meal is the day's
    meal: the effort model's meal mark gives way to one falling before the
    mark after it. A rule mark due at or up to ``AREA_STRETCH_H`` before a
    higher one folds into it, as does one due just after a stop of at least
    its precedence that its own interval did not reset (a resupply after a
    meal); a stop placed before a mark is due resets its clock instead, unless
    it is a rider's stop of no minutes that nothing folded into. The rider's stops off the ride
    -- before it starts or after it ends (D-39) -- take part in none of this.
    """
    rhythm, resupply = pacing.break_every, pacing.resupply_every
    if resupply is not None and resupply.minutes is None:
        resupply = None  # backups: no stop in the day
    meal_interval = pacing.rest.meal_interval_h
    meal_rhythm = pacing.meal_every
    end = activity_h - MARK_TOLERANCE_H
    window = AREA_STRETCH_H + MARK_TOLERANCE_H

    riders: list[Mark] = []
    for index, addition in enumerate(additions):
        if addition.at_km is None:
            continue
        h = riding_h_at_km(addition.at_km, legs, leg_times)
        if h is None or h <= MARK_TOLERANCE_H or h >= end:
            continue
        riders.append(Mark(h, "rider", None, [addition.kind or "other"], index))
    riders.sort(key=lambda mark: mark.h)

    def due_after(start_h: float, every: RouteInterval) -> float | None:
        if every.minutes is not None:
            due = start_h + every.minutes / 60.0
        else:
            start_km = km_at_riding_h(start_h, legs, leg_times)
            if start_km is None or every.km is None:
                return None
            if start_km + every.km >= legs[-1].to_km:
                return None
            due = riding_h_at_km(start_km + every.km, legs, leg_times)
        return due if due is not None and due < end else None

    marks: list[Mark] = []
    pending: dict[str, list[str]] = {}
    # The riding hour each pending mark was due at, beside its kind.
    pending_h: dict[str, list[float]] = {}
    waiting: set[str] = set()
    clock = {"any": 0.0, "meal": 0.0, "resupply": 0.0}
    next_rider = 0

    def place(mark: Mark) -> None:
        marks.append(mark)
        # A rider's stop of no minutes, a stated 0 or no figure, that nothing
        # folded into is one nobody rests at, so it resets no clock -- a mark
        # due just after it folds back into it instead (the lock case).
        # A meal line still to be sized is no such stop: it is the day's meal.
        idle = (
            mark.addition is not None
            and additions[mark.addition].minutes <= 0
            and len(mark.purposes) == 1
            and not (
                additions[mark.addition].kind == "meal"
                and additions[mark.addition].minutes_origin == "effort"
            )
        )
        if idle:
            return
        clock["any"] = mark.h
        if "meal" in mark.purposes:
            clock["meal"] = mark.h
        if "resupply" in mark.purposes:
            clock["resupply"] = mark.h
        waiting.clear()

    for _ in range(10_000):  # each pass places, folds or ends; this only bounds a bug
        due: list[tuple[float, str]] = []
        if "rest" not in waiting:
            if rhythm is not None:
                at = due_after(clock["any"], rhythm.every)
            else:
                at = clock["any"] + 1.0
                at = at if at <= counted_h + MARK_TOLERANCE_H else None
            if at is not None:
                due.append((at, "rest"))
        if "meal" not in waiting:
            # The rider's meal rhythm places the meals as their break rhythm
            # places the breaks: at its spacing, into the final hour, and no
            # middle meal on a short day (D-81, D-85).
            meal_at: float | None
            if meal_rhythm is not None:
                meal_at = due_after(clock["meal"], meal_rhythm.every)
                after = None if meal_at is None else due_after(meal_at, meal_rhythm.every)
            else:
                meal_at = clock["meal"] + meal_interval
                if (
                    meal_at > counted_h + MARK_TOLERANCE_H
                    and counted_h > MARK_TOLERANCE_H
                    and not any("meal" in mark.purposes for mark in marks)
                ):
                    # Shorter than one meal interval of counted riding, so no
                    # meal mark falls inside it. The food is still owed; the
                    # meal goes in the middle, as a break does (A-12).
                    meal_at = counted_h / 2.0
                after = meal_at + meal_interval
                if meal_at > counted_h + MARK_TOLERANCE_H:
                    meal_at = None
            rider_meal = next((m for m in riders[next_rider:] if m.purposes[0] == "meal"), None)
            # A rider's meal is the day's meal: the rule's mark gives way to
            # one falling before the mark after it.
            stated = rider_meal is not None and (after is None or rider_meal.h < after)
            if meal_at is not None and not stated:
                due.append((meal_at, "meal"))
        if resupply is not None and "resupply" not in waiting:
            at = due_after(clock["resupply"], resupply.every)
            if at is not None:
                due.append((at, "resupply"))
        if next_rider < len(riders):
            due.append((riders[next_rider].h, "rider"))
        if not due:
            break
        # At the same riding time the lower mark goes first, so it meets the
        # higher one ahead at no distance and folds into it: a mark folds when
        # due at or up to the window before a higher stop, and a stop placed
        # before it resets its clock instead -- continuous at the boundary,
        # never decided by the last bit of a float.
        h, kind = min(due, key=lambda entry: (round(entry[0], 9), -_PRECEDENCE[entry[1]]))

        if kind == "rider":
            mark = riders[next_rider]
            next_rider += 1
            mark.purposes += pending.pop(f"rider:{mark.addition}", [])
            mark.folded_h += pending_h.pop(f"rider:{mark.addition}", [])
            place(mark)
            continue

        ahead = [
            entry
            for entry in due
            if _PRECEDENCE[entry[1]] < _PRECEDENCE[kind]
            and -MARK_TOLERANCE_H <= entry[0] - h <= window
        ]
        behind = marks[-1] if marks and h - marks[-1].h <= window else None
        if behind is not None and _PRECEDENCE[behind.kind] > _PRECEDENCE[kind]:
            behind = None
        if ahead:
            _, target = min(ahead, key=lambda entry: (_PRECEDENCE[entry[1]], entry[0]))
            key = f"rider:{riders[next_rider].addition}" if target == "rider" else target
            pending.setdefault(key, []).extend([kind, *pending.pop(kind, [])])
            pending_h.setdefault(key, []).extend([h, *pending_h.pop(kind, [])])
            waiting.add(kind)
            continue
        if behind is not None:
            behind.purposes += [kind, *pending.pop(kind, [])]
            behind.folded_h += [h, *pending_h.pop(kind, [])]
            clock["any"] = max(clock["any"], h)
            if kind == "meal":
                clock["meal"] = behind.h
            if kind == "resupply":
                clock["resupply"] = h
            continue
        rule = (
            "rhythm"
            if (kind == "rest" and rhythm is not None)
            or (kind == "meal" and meal_rhythm is not None)
            or kind == "resupply"
            else "effort"
        )
        place(Mark(h, kind, rule, [kind, *pending.pop(kind, [])], None, pending_h.pop(kind, [])))
    return marks


_STOP_NAMES = {"rest": "Rest stop", "meal": "Meal stop", "resupply": "Resupply stop"}


def rule_stop(
    mark: Mark,
    minutes: float,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    pacing: TripPacing,
    rest_count: int,
    *,
    meal_origin: str = "effort",
    rest_held: float = 0.0,
) -> dict[str, Any]:
    """One rule-placed stop at its mark, saying which rule placed it and what it serves."""
    purposes = distinct(mark.purposes)
    if mark.kind == "meal":
        meal = minutes - rest_held
        if meal_origin == "rider":
            length = f"Its {meal:.0f} minutes are the rider's, from their meal rhythm (D-81)."
        else:
            length = (
                f"Its {meal:.0f} minutes are this day's share of the food the effort model "
                f"owes, {pacing.rest.food_minutes_per_hour:g} minutes per hour of riding "
                "counted, shared between the meals with no length of their own (A-12)."
            )
        spacing = "their meal rhythm" if mark.rule == "rhythm" else "the meal interval"
        note = (
            f"{length} Derived from {spacing}, not from a place: no food source was "
            "looked up here, and none is known to exist."
        )
        if rest_held:
            note += (
                f" It also keeps the day's only break, {rest_held:.0f} minutes counted as "
                "rest, so the day stops once in the middle (D-85)."
            )
    elif mark.kind == "resupply":
        note = (
            f"Its {minutes:.0f} minutes are the rider's, from their resupply rhythm. Derived "
            "from the rhythm, not from a place: no shop was looked up here yet."
        )
    elif mark.rule == "rhythm" and pacing.break_every is not None and pacing.break_every.minutes:
        note = (
            f"Its {minutes:.0f} minutes are the rider's, from their break rhythm. Derived from "
            "the rhythm, not from a place. Nothing has been looked up here yet; resolve it "
            "against discovered places, or find somewhere to stop before relying on it."
        )
    else:
        note = (
            f"Its {minutes:.0f} minutes is this day's "
            f"{minutes * rest_count:.0f}-minute rest budget divided between "
            f"{rest_count} break(s) and rounded to the minute: a share of a "
            "budget, not a recommended length for a break here. "
            "Derived from the stop rule, not from a place. Nothing has been looked up "
            "here yet; resolve it against discovered places, or find somewhere to "
            "stop before relying on it."
        )
    if len(purposes) > 1:
        note += (
            f" It also serves the {' and '.join(purposes[1:])} mark that fell within "
            f"{AREA_STRETCH_H * 60:.0f} riding minutes of it, so the day stops once."
        )
    stop = _stop_at(
        mark.h,
        legs,
        leg_times,
        kind=mark.kind,
        name=_STOP_NAMES[mark.kind],
        duration_min=minutes,
        note=note,
        interval_h=pacing.rest.meal_interval_h,
    )
    stop["purposes"] = purposes
    stop["rule"] = mark.rule
    # What the stop asks of a place beside its purpose (A-19): its rhythm's
    # ``prefer``, and supplies where the resupply folded into it.
    own = pacing.meal_every if mark.kind == "meal" else pacing.break_every
    prefer = list(own.prefer) if mark.rule == "rhythm" and own is not None else []
    if "resupply" in purposes[1:] and "supplies" not in prefer:
        prefer.append("supplies")
    stop["prefer"] = prefer
    return stop


def _stop_at(
    mark_h: float,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    *,
    kind: str,
    name: str,
    duration_min: float,
    note: str,
    interval_h: float,
) -> dict[str, Any]:
    """One derived stop, positioned along the track by riding time."""
    at_km = km_at_riding_h(mark_h, legs, leg_times)
    return {
        "kind": kind,
        "name": name,
        "duration_min": duration_min,
        # To the metre. The interpolation returns a float of the arithmetic's
        # own precision, and a stop at km 10.880017326017903 asserts a position
        # to the micrometre on a track recorded by GPS.
        "at_km": at_km if at_km is None else round(at_km, 3),
        "after_h": mark_h,
        "derived": True,
        "notes": note,
        "criterion": {
            "rule": "riding-time mark",
            "mark_h": mark_h,
            "meal_interval_h": interval_h,
        },
    }


def state_criteria(stops: list[dict[str, Any]], legs: Sequence[Leg]) -> None:
    """Say what placed each stop, and what terrain it happens to follow.

    A derived stop's criterion is a riding-time mark and nothing else, and a
    reader cannot tell that from the stop. On route 1 a break landed
    immediately after the route's steepest kilometres, and the rider read it as
    a response to the climb -- the reading the rule invites and does not
    support. So each stop states the mark that placed it and, separately, the
    terrain over the stretch it follows, with the stretch running from the
    previous stop rather than over a window nothing justifies.

    The terrain is stated, not used. Whether placement should consider terrain
    at all is a change to the rest rule and so to A-12, and this is not it.
    """
    previous_km = legs[0].from_km if legs else 0.0
    for stop in stops:
        at_km = stop["at_km"]
        criterion = stop["criterion"]
        criterion["since_km"] = previous_km
        terrain = ascent_between(previous_km, at_km, legs)
        criterion["terrain"] = terrain
        criterion["placement_reads_terrain"] = False
        stop["notes"] = f"{criterion_sentence(criterion, at_km)} {stop['notes']}"
        if at_km is not None:
            previous_km = at_km


def criterion_sentence(criterion: dict[str, Any], at_km: float | None) -> str:
    """The criterion as prose, because the note is what reaches a plan."""
    where = "" if at_km is None else f", which falls at km {at_km:.2f}"
    opening = f"Placed at the {criterion['mark_h']:.1f} h riding mark{where}."
    terrain = criterion["terrain"]
    if terrain is None:
        return (
            f"{opening} The terrain it follows is not resolved at this day's resolution, so "
            "nothing here says whether it comes after a climb."
        )
    steepest = terrain["steepest_leg"]
    detail = (
        f" steepest kilometre km {steepest['from_km']:.0f}-{steepest['to_km']:.0f} at "
        f"{steepest['ascent_m']:.0f} m,"
        if steepest is not None
        else ""
    )
    return (
        f"{opening} The km {terrain['from_km']:.1f}-{terrain['to_km']:.1f} before it climb "
        f"{terrain['ascent_m']:.0f} m,{detail} which the rule did not read: a riding-time "
        "mark is the whole of what placed this stop, so the terrain is context for it and "
        "never a reason for it."
    )
