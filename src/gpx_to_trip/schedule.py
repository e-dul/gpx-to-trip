"""Daily schedule calculations.

How the trip's time is paced -- the speed model, the rest rule, the buffer -- is
``pacing``'s; this module turns a :class:`~gpx_to_trip.pacing.TripPacing` and a
day's distance and climbing into a time budget, and checks it against limits.

``evaluate_day`` builds the budget as riding time plus stops plus buffer and
returns ``finish_time`` with ``finish_date_offset_days`` for a finish past
midnight. ``derive_stop_plan`` places the rest, meal and resupply stops through
one merge with the rider's own (D-85) and budgets them; each stop carries a
``criterion`` -- the riding-time mark that placed it, the stretch since the
previous stop, and that stretch's climbing with its steepest leg (D-33) -- and
``criterion_sentence`` is that criterion as prose, used here and by placement.
The terrain is stated and never used: ``_ascent_between`` counts only legs
wholly inside the stretch, because prorating a straddling leg would assume its
climbing evenly spread.

A stop's ``duration_min`` is rounded to the minute and its ``at_km`` to the
metre (D-34), and ``total_minutes`` is recomputed from the rounded stops so a
day's stop time is what its stops take; ``derived_total_minutes`` and
``rounding_min`` keep the rule's figure, and a break that rounds to nothing
raises ``rest_stops_rounded_away``. ``check_limits`` returns ``Issue``s with
the severity that is the point -- ``warning`` for a preference, ``error`` for a
hard limit (D-03) -- and the limit and value in ``detail``; ``ascent_m=None``
against a hard ascent limit is ``max_ascent_unverifiable`` rather than a pass.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import time
from typing import Any

from .clock import add_hours, finish_window_h
from .models import DailyLimits, RouteInterval
from .pacing import TripPacing
from .result import Issue

# How close to the ride's own end a stop may sit and still break up riding.
# The boundary is whether any riding follows, not a distance; this is the
# metre-level slack that makes the question answerable from a plan's own
# figures, since day boundaries snap to recorded track points (D-07).
OFF_RIDE_TOLERANCE_KM = 0.1

# Two time marks are the same mark within this tolerance, in hours.
_MARK_TOLERANCE_H = 1e-9

# How far apart in riding time two marks may fall and still be one stop: a
# lower mark inside it folds into the higher one (D-85), and an
# area break offers what lies inside it either side of its mark (A-18).
AREA_STRETCH_H = 0.25

# Which mark a stop is when two fold together: the rider's own stop, then the
# meal, then a break, then a resupply (D-85).
_PRECEDENCE = {"rider": 0, "meal": 1, "rest": 2, "resupply": 3}


@dataclass(frozen=True)
class Leg:
    """One stretch of a riding day, with the climbing recorded inside it.

    The rest rule excludes the final hour of riding, so it has to know where
    along the day that hour begins. Totals cannot say: a day that climbs early
    and descends to the finish and a day that climbs at the end have the same
    totals and different final hours. A sequence of legs can say, to whatever
    resolution the caller supplies them at.

    ``ascent_m`` of None means the climbing in this stretch is unmeasured. It is
    never read as flat ground (D-04).
    """

    from_km: float
    to_km: float
    ascent_m: float | None

    def __post_init__(self) -> None:
        if self.to_km < self.from_km:
            raise ValueError("A leg cannot end before it starts")
        if self.ascent_m is not None and self.ascent_m < 0:
            raise ValueError("ascent_m must not be negative")

    @property
    def distance_km(self) -> float:
        return self.to_km - self.from_km


@dataclass(frozen=True)
class StopPlan:
    """Rest and meal stops derived for one day, and what produced them.

    ``total_minutes`` is what the day's rule-placed stops take:
    ``rest_minutes``, ``meal_minutes`` and ``resupply_minutes`` sum to it. ``break_budget_minutes`` is A-12's budget,
    computed from riding and climbing alone and split over the rest marks; the
    meal takes its own minutes beside it (D-14), so the budget
    is also the effort floor a day's breaks are checked against.
    """

    rest_minutes: float
    meal_minutes: float
    total_minutes: float
    stops: list[dict[str, Any]]
    activity_h: float
    counted_h: float
    counted_ascent_m: float | None
    # What the rule produced before the stops were rounded to the minute, and
    # the difference. The day's budget is the rounded figure, because that is
    # what the stops tell the rider to take; this is kept so the derivation can
    # still be checked against the parameters that produced it.
    derived_total_minutes: float
    rounding_min: float
    break_budget_minutes: float
    assumptions: dict[str, Any]
    findings: list[Issue] = field(default_factory=list)
    # Minutes of the rule's marks that folded into a rider's own stop, which
    # holds them (D-85). The rule's stops take the rest, so
    # total = derived + rounding - absorbed.
    absorbed_minutes: float = 0.0
    resupply_minutes: float = 0.0
    # The day's rider stops after the merge: a rule mark folded into one adds
    # its purpose and, where longer, its length -- a line with no minutes that
    # names where a meal fell keeps the meal's minutes, not the zero floor.
    additions: list[StopAddition] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["findings"] = [finding.to_dict() for finding in self.findings]
        data["additions"] = [addition.to_dict() for addition in self.additions]
        return data


def derive_stop_plan(
    legs: Sequence[Leg],
    pacing: TripPacing | None = None,
    additions: Sequence[StopAddition] = (),
) -> StopPlan:
    """Place a day's rest, meal and resupply stops, merged with the rider's own.

    Ten minutes per hour ridden plus five per 200 m climbed, both measured over
    everything but the final hour of riding. That is the breaks' budget. A stop
    falls at each hour mark, and the one at every second hour is the meal, which
    takes the rest model's meal minutes beside the budget rather than out of it
    (A-12, D-14): a rider stating a rate per hour means breaks,
    and one rule holds for the stated and the default day. The budget spreads
    evenly over the other breaks — so a day with a lot of climbing takes longer
    breaks rather than more of them.

    A rider's rhythm (``pacing.break_every``) places the breaks instead, at its
    own minutes or at the budget's share; a resupply rhythm with minutes places
    resupply stops; the rider's own stops (``additions``) are fixed. All of
    them go through one merge (D-85): a lower mark within
    ``AREA_STRETCH_H`` of riding of a higher one folds into it, keeping the
    longer length and adding its purpose, and the next break counts from the
    last stop placed, whatever it was, while the next meal counts from the
    last meal. The budget is computed before the merge, so a merge cannot
    hide a shortfall against it.

    Where the climbing inside the counted stretch is unmeasured, the surcharge
    cannot be computed. It is reported as unknown and the budget holds only the
    hourly component, which understates the day (D-04).
    """
    pacing = pacing or TripPacing()
    speed = pacing.speed
    rest = pacing.rest

    leg_times = [speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
    activity_h = sum(leg_times)
    counted_h = max(0.0, activity_h - rest.unbroken_tail_h)

    counted_ascent_m, ascent_measured = _ascent_within(legs, leg_times, counted_h)

    findings: list[Issue] = []
    if not ascent_measured:
        findings.append(
            Issue(
                code="rest_time_ascent_unverifiable",
                severity="warning",
                message=(
                    "The climbing in this day's stretch is partly or wholly unmeasured, so "
                    "the rest budget holds only its hourly component and understates the "
                    "day. It is not treated as flat."
                ),
                detail={"counted_time_h": counted_h, "counted_ascent_m": None},
            )
        )

    budget_minutes = rest.rest_minutes_per_hour * counted_h
    if ascent_measured and counted_ascent_m is not None:
        budget_minutes += rest.rest_minutes_per_ascent_step * (
            counted_ascent_m / rest.ascent_step_m
        )

    marks = _merge_marks(legs, leg_times, activity_h, counted_h, pacing, additions)
    if (
        pacing.break_every is None
        and budget_minutes > 0
        and counted_h > 0
        and not any("rest" in mark.purposes for mark in marks)
    ):
        # Shorter than an hour of counted riding, so no hour mark falls inside
        # it. The break is still owed; it goes in the middle.
        _fold_or_place(marks, _Mark(counted_h / 2.0, "rest", "effort", ["rest"]))

    # The budget splits over the rest marks the merge left: a break standing as
    # its own stop, or one a rider's stop holds. A break folded into the meal
    # is the meal's, which takes its own minutes beside the budget -- counting
    # it would lose its share inside the meal, the "5 min per hour became
    # 3-minute breaks" fault again.
    rest_count = sum(
        1
        for mark in marks
        if mark.kind == "rest" or (mark.kind == "rider" and "rest" in mark.purposes)
    )
    stated_rest = pacing.break_every.minutes if pacing.break_every is not None else None
    unrounded = {
        "rest": (
            stated_rest
            if stated_rest is not None
            else (budget_minutes / rest_count if rest_count else 0.0)
        ),
        "meal": rest.meal_minutes,
        "resupply": (
            pacing.resupply_every.minutes or 0.0 if pacing.resupply_every is not None else 0.0
        ),
    }
    # Rounded to the minute, because the unrounded figure reads as advice. A
    # break of 13.785585942258145 minutes is a remainder -- a budget divided
    # between the breaks that share it -- and the precision asserts a care
    # about the length that nothing in the rule has.
    rounded = {purpose: float(round(minutes)) for purpose, minutes in unrounded.items()}
    if rounded["rest"] <= 0 < unrounded["rest"] and rest_count:
        findings.append(
            Issue(
                code="rest_stops_rounded_away",
                severity="warning",
                message=(
                    f"Each of this day's {rest_count} break(s) came to "
                    f"{unrounded['rest']:.2f} minutes, which rounds to none at all, so the day "
                    "carries no rest stop. The budget is too small to divide this many ways, "
                    "not zero."
                ),
                detail={"marks": rest_count, "minutes_each": unrounded["rest"]},
            )
        )
    meal_count = sum(1 for mark in marks if "meal" in mark.purposes)
    if rounded["meal"] <= 0 < unrounded["meal"] and meal_count:
        findings.append(
            Issue(
                code="meal_stops_rounded_away",
                severity="warning",
                message=(
                    f"Each of this day's {meal_count} meal(s) came to "
                    f"{unrounded['meal']:.2f} minutes, which rounds to none at all."
                ),
                detail={"marks": meal_count, "minutes_each": unrounded["meal"]},
            )
        )

    def rule_minutes(purposes: Sequence[str], table: dict[str, float]) -> float:
        return max((table[p] for p in purposes if p in table), default=0.0)

    # Where each rule purpose's minutes come from (D-90): the rider's rhythms
    # and stated meal length are theirs; the effort model's breaks and A-12's
    # meal are the model's.
    origins = {
        "rest": "rider" if stated_rest is not None else "effort",
        "meal": "rider" if pacing.source("meal_minutes") == "request" else "effort",
        "resupply": "rider",
    }

    def origin_of(purposes: Sequence[str]) -> str:
        """The origin of the longest of ``purposes``' minutes, the first on a tie."""
        timed_purposes = [p for p in purposes if p in rounded]
        longest = max(timed_purposes, key=lambda p: rounded[p], default=None)
        return origins[longest] if longest is not None else "none"

    def timed(mark: _Mark) -> list[str]:
        # A break folded into the meal is the meal's: the meal keeps its own
        # minutes, and the break's share went to the breaks the merge left.
        return [p for p in mark.purposes if not (mark.kind == "meal" and p == "rest")]

    stops: list[dict[str, Any]] = []
    derived_total = 0.0
    for mark in marks:
        if mark.kind == "rider":
            continue
        minutes = rule_minutes(timed(mark), rounded)
        # A mark the budget cannot pay for is not a stop. It would read as a
        # break of no length, which is not a break.
        if minutes <= 0:
            continue
        derived_total += rule_minutes(timed(mark), unrounded)
        stop = _rule_stop(mark, minutes, legs, leg_times, pacing, rest_count)
        stop["minutes_origin"] = origin_of(timed(mark))
        stops.append(stop)
    stops.sort(key=lambda stop: stop["after_h"])
    _state_criteria(stops, legs)

    merged = list(additions)
    absorbed = 0.0
    for mark in marks:
        if mark.kind != "rider" or mark.addition is None:
            continue
        addition = additions[mark.addition]
        folded = [p for p in mark.purposes[1:] if p in rounded]
        held = rule_minutes(folded, rounded)
        if not folded or held <= 0:
            merged[mark.addition] = replace(addition, purposes=_distinct(mark.purposes))
            continue
        absorbed += held
        derived_total += rule_minutes(folded, unrounded)
        minutes = max(addition.minutes, held)
        merged[mark.addition] = replace(
            addition,
            minutes=minutes,
            # The longer length's origin: the folded mark's where it won (D-90).
            minutes_origin=(
                origin_of(folded) if held > addition.minutes else addition.minutes_origin
            ),
            purposes=_distinct(mark.purposes),
            placed_by=(
                f"{addition.placed_by}; it also serves the {' and '.join(folded)} mark that "
                f"fell within {AREA_STRETCH_H * 60:.0f} riding minutes of it"
                + (
                    f", and keeps that mark's {held:.0f} minutes, the longer"
                    if held > addition.minutes
                    else ""
                )
            ),
        )
        findings.append(
            Issue(
                code="break_absorbed_by_rider_stop",
                severity="info",
                message=(
                    f"The {' and '.join(folded)} mark at {mark.h:.2f} h riding folds into the "
                    f"rider's {addition.name} (km {addition.at_km:.2f}), which takes "
                    f"{minutes:.0f} minutes, so the day holds one stop rather than two."
                ),
                detail={
                    "folded": folded,
                    "mark_h": round(mark.h, 4),
                    # Where each folded mark was due: what the fold took away
                    # is read there (only_service_removed, D-89).
                    "folded_at_km": [
                        round(km, 3)
                        for km in (km_at_riding_h(h, legs, leg_times) for h in mark.folded_h)
                        if km is not None
                    ],
                    "folded_minutes": held,
                    "rider_stop": addition.name,
                    "rider_stop_at_km": addition.at_km,
                    "rider_stop_minutes": addition.minutes,
                    "minutes": minutes,
                },
            )
        )
    for index, addition in enumerate(merged):
        if not addition.purposes:
            merged[index] = replace(addition, purposes=[addition.kind or "other"])

    on_ride = [merged[mark.addition] for mark in marks if mark.addition is not None]
    shared = 0 if stated_rest is not None else rest_count  # each holds a rounded share
    floor = _effort_floor(
        budget_minutes, stops, on_ride, rest.min_meal_minutes, shared, rounded["rest"]
    )
    if floor is not None:
        findings.append(floor)

    # The day's figures are what the stops add up to, not what the rule
    # produced before rounding. Two figures that differ by seconds would put a
    # day's own stop time at odds with the breaks inside it, and every check
    # recomputes the budget from the stops (hard_limits_respected).
    by_kind = {
        kind: sum(stop["duration_min"] for stop in stops if stop["kind"] == kind)
        for kind in ("rest", "meal", "resupply")
    }
    total = sum(by_kind.values())

    return StopPlan(
        rest_minutes=by_kind["rest"],
        meal_minutes=by_kind["meal"],
        resupply_minutes=by_kind["resupply"],
        total_minutes=total,
        derived_total_minutes=derived_total,
        rounding_min=(total + absorbed) - derived_total,
        break_budget_minutes=budget_minutes,
        absorbed_minutes=absorbed,
        stops=stops,
        activity_h=activity_h,
        counted_h=counted_h,
        counted_ascent_m=counted_ascent_m if ascent_measured else None,
        assumptions=rest.assumptions(),
        findings=findings,
        additions=merged,
    )


def _effort_floor(
    budget_minutes: float,
    stops: Sequence[dict[str, Any]],
    rider_stops: Sequence[StopAddition],
    min_meal_minutes: float,
    shared: int,
    rest_minutes: float,
) -> Issue | None:
    """The day's breaks against the effort model's budget, which is their floor.

    D-14, L-11. The budget is computed from riding and climbing
    alone, before the merge; the breaks are the rule's rest and resupply stops
    and the rider's own on the ride, a visit included -- a 40-minute fortress
    stop is rest. The meal is not a break: a rider's meal is checked against
    the meal floor instead, and the rule's always holds its own minutes. Totals
    only; a gap between breaks is not checked. ``shared`` is how many breaks
    took a share of the budget, each rounded to the minute, so a shortfall
    within half a minute each is the rounding and not a shortfall. A rider's
    meal that a break folded into holds that break, ``rest_minutes`` of it.

    It proposes and never places: the shortfall is put to the rider at §4.1,
    and the day's stops stay as the merge left them.
    """
    breaks = [s for s in stops if s["kind"] in ("rest", "resupply")]
    riders = [a for a in rider_stops if (a.kind or "other") not in MEAL_STOP_KINDS]
    held = sum(
        min(a.minutes, rest_minutes)
        for a in rider_stops
        if (a.kind or "other") in MEAL_STOP_KINDS and "rest" in a.purposes
    )
    break_minutes = sum(s["duration_min"] for s in breaks) + sum(a.minutes for a in riders) + held
    shortfall = budget_minutes - break_minutes
    # A rider's meal under the floor: a stop line's minutes, or their stated
    # meal length on the effort model's own meal (RiderFacts.meal_minutes).
    short_meals = [
        {"name": a.name, "at_km": a.at_km, "minutes": a.minutes}
        for a in rider_stops
        if (a.kind or "other") in MEAL_STOP_KINDS and a.minutes < min_meal_minutes
    ] + [
        {"name": s.get("name"), "at_km": s.get("at_km"), "minutes": s["duration_min"]}
        for s in stops
        if s["kind"] == "meal" and s["duration_min"] < min_meal_minutes
    ]
    if shortfall <= 0.5 * shared + _MARK_TOLERANCE_H and not short_meals:
        return None
    at_km = sorted(
        [s["at_km"] for s in breaks if s.get("at_km") is not None]
        + [a.at_km for a in riders if a.at_km is not None]
    )
    short = shortfall > 0.5 * shared + _MARK_TOLERANCE_H
    parts = []
    if short:
        where = (
            "lengthen the breaks at km " + ", ".join(f"{km:.1f}" for km in at_km)
            if at_km
            else "add a break"
        )
        parts.append(
            f"This day's riding and climbing suggest about {shortfall:.0f} more minutes of "
            f"breaks than it holds ({break_minutes:.0f} against the effort model's "
            f"{budget_minutes:.0f}); {where}?"
        )
    for meal in short_meals:
        parts.append(
            f"The rider's meal at {meal['name']} takes {meal['minutes']:.0f} minutes, under "
            f"the {min_meal_minutes:.0f}-minute meal floor; is that enough to eat?"
        )
    return Issue(
        code="stop_time_below_effort_floor",
        severity="warning",
        message=" ".join(parts)
        + " A proposal for the rider at §4.1, not a change: the day's stops are as placed.",
        detail={
            "floor_minutes": round(budget_minutes, 1),
            "break_minutes": round(break_minutes, 1),
            "shortfall_minutes": round(shortfall, 1) if short else 0.0,
            "breaks_at_km": [round(km, 3) for km in at_km],
            "meals": [{**meal, "floor_minutes": min_meal_minutes} for meal in short_meals],
        },
    )


# The kinds of stop a rider can name that are a meal: a stated meal is the
# day's meal (D-14), and a visit is not one.
MEAL_STOP_KINDS = frozenset({"meal", "food"})


@dataclass
class _Mark:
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


def _distinct(values: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(values))


def _fold_or_place(marks: list[_Mark], mark: _Mark) -> None:
    """Fold ``mark`` into a higher stop within the window, or place it."""
    near = [
        other
        for other in marks
        if abs(other.h - mark.h) <= AREA_STRETCH_H + _MARK_TOLERANCE_H
        and _PRECEDENCE[other.kind] <= _PRECEDENCE[mark.kind]
    ]
    if near:
        target = min(near, key=lambda other: abs(other.h - mark.h))
        target.purposes.append(mark.kind)
        target.folded_h += [mark.h, *mark.folded_h]
        return
    marks.append(mark)
    marks.sort(key=lambda other: other.h)


def _merge_marks(
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    activity_h: float,
    counted_h: float,
    pacing: TripPacing,
    additions: Sequence[StopAddition],
) -> list[_Mark]:
    """The day's stops in riding order, each the mark that won and what folded into it.

    One pass along the day's riding time (D-85). The next break
    is due one interval after the last stop placed, whatever its kind -- the
    rider's rhythm, or an hour under the effort model -- and the next meal one
    meal interval after the last meal, so frequent breaks never push the meal
    back. The effort model's marks stay out of the final hour (A-12); a
    rider's rhythm places into it (D-85). A rider's meal is the day's
    meal: the effort model's meal mark gives way to one falling before the
    mark after it. A rule mark due at or up to ``AREA_STRETCH_H`` before a
    higher one folds into it, as does one due just after a stop of at least
    its precedence that its own interval did not reset (a resupply after a
    meal); a stop placed before a mark is due resets its clock instead, unless
    it is a rider's line with no minutes that nothing folded into. The rider's stops off the ride
    -- before it starts or after it ends (D-39) -- take part in none of this.
    """
    rhythm, resupply = pacing.break_every, pacing.resupply_every
    if resupply is not None and resupply.minutes is None:
        resupply = None  # backups: no stop in the day
    meal_interval = pacing.rest.meal_interval_h
    end = activity_h - _MARK_TOLERANCE_H
    window = AREA_STRETCH_H + _MARK_TOLERANCE_H

    riders: list[_Mark] = []
    for index, addition in enumerate(additions):
        if addition.at_km is None:
            continue
        h = riding_h_at_km(addition.at_km, legs, leg_times)
        if h is None or h <= _MARK_TOLERANCE_H or h >= end:
            continue
        riders.append(_Mark(h, "rider", None, [addition.kind or "other"], index))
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

    marks: list[_Mark] = []
    pending: dict[str, list[str]] = {}
    # The riding hour each pending mark was due at, beside its kind.
    pending_h: dict[str, list[float]] = {}
    waiting: set[str] = set()
    clock = {"any": 0.0, "meal": 0.0, "resupply": 0.0}
    next_rider = 0

    def place(mark: _Mark) -> None:
        marks.append(mark)
        # A rider's line with no minutes that nothing folded into is a stop of
        # none: nobody rests there, so it resets no clock -- a mark due just
        # after it folds back into it instead (the lock case).
        idle = (
            mark.addition is not None
            and additions[mark.addition].minutes <= 0
            and len(mark.purposes) == 1
        )
        if idle:
            return
        clock["any"] = mark.h
        if mark.kind == "meal" or any(p in MEAL_STOP_KINDS for p in mark.purposes):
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
                at = at if at <= counted_h + _MARK_TOLERANCE_H else None
            if at is not None:
                due.append((at, "rest"))
        if "meal" not in waiting:
            at = clock["meal"] + meal_interval
            rider_meal = next(
                (m for m in riders[next_rider:] if m.purposes[0] in MEAL_STOP_KINDS), None
            )
            stated = rider_meal is not None and rider_meal.h < at + meal_interval
            if at <= counted_h + _MARK_TOLERANCE_H and not stated:
                due.append((at, "meal"))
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
            and -_MARK_TOLERANCE_H <= entry[0] - h <= window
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
            "rhythm" if (kind == "rest" and rhythm is not None) or kind == "resupply" else "effort"
        )
        place(_Mark(h, kind, rule, [kind, *pending.pop(kind, [])], None, pending_h.pop(kind, [])))
    return marks


_STOP_NAMES = {"rest": "Rest stop", "meal": "Meal stop", "resupply": "Resupply stop"}


def _rule_stop(
    mark: _Mark,
    minutes: float,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    pacing: TripPacing,
    rest_count: int,
) -> dict[str, Any]:
    """One rule-placed stop at its mark, saying which rule placed it and what it serves."""
    purposes = _distinct(mark.purposes)
    if mark.kind == "meal":
        note = (
            f"Its {minutes:.0f} minutes is the rest model's meal, beside the breaks' budget "
            "rather than out of it (A-12). Derived from the meal interval, not from a place: "
            "no food source was looked up here, and none is known to exist."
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
    # What the stop asks of a place beside its purpose (A-19): a break rhythm's
    # ``prefer``, and supplies where the resupply folded into it.
    prefer = list(pacing.break_every.prefer) if mark.rule == "rhythm" and pacing.break_every else []
    if "resupply" in purposes[1:] and "supplies" not in prefer:
        prefer.append("supplies")
    stop["prefer"] = prefer
    return stop


def _ascent_within(
    legs: Sequence[Leg], leg_times: Sequence[float], counted_h: float
) -> tuple[float | None, bool]:
    """Climbing inside the first ``counted_h`` of riding, and whether it is known.

    A leg only partly inside the counted stretch contributes that fraction of
    its climbing, which assumes the climb is spread evenly within the leg. The
    assumption is the caller's to control: it disappears as the legs get shorter.
    """
    remaining = counted_h
    total = 0.0
    for leg, leg_time in zip(legs, leg_times, strict=True):
        if remaining <= 0:
            break
        share = 1.0 if leg_time <= remaining else remaining / leg_time
        if leg.ascent_m is None:
            return None, False
        total += leg.ascent_m * share
        remaining -= leg_time
    return total, True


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


def _state_criteria(stops: list[dict[str, Any]], legs: Sequence[Leg]) -> None:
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
        terrain = _ascent_between(previous_km, at_km, legs)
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
    if terrain["ascent_m"] is None:
        return (
            f"{opening} The climbing over the km {terrain['from_km']:.1f}-"
            f"{terrain['to_km']:.1f} before it is unmeasured, so whether it follows a climb "
            "is unknown rather than no."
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


def _ascent_between(
    from_km: float, to_km: float | None, legs: Sequence[Leg]
) -> dict[str, Any] | None:
    """The climbing over a stretch, and the steepest leg inside it.

    None where the legs cannot describe the stretch at all. A leg with
    unmeasured climbing makes the total unknown rather than smaller (D-04),
    because a stretch summed over the measured legs alone would understate it
    and read as flatter ground.
    """
    if to_km is None or not legs or to_km <= from_km:
        return None
    # Only legs wholly inside the stretch. A leg that straddles the stop
    # carries climbing from past it, and counting it would describe route the
    # rider has not reached; prorating it would assume the climbing inside it
    # is spread evenly, which the leg does not say. So a day supplied as one
    # leg has no terrain to state rather than the whole day's climbing.
    inside = [leg for leg in legs if leg.from_km >= from_km and leg.to_km <= to_km]
    if not inside:
        return None
    measured = [leg for leg in inside if leg.ascent_m is not None]
    if len(measured) != len(inside):
        return {
            "from_km": inside[0].from_km,
            "to_km": inside[-1].to_km,
            "ascent_m": None,
            "steepest_leg": None,
            "legs": len(inside),
        }
    steepest = max(measured, key=lambda leg: leg.ascent_m or 0.0)
    return {
        "from_km": inside[0].from_km,
        "to_km": inside[-1].to_km,
        "ascent_m": sum(leg.ascent_m or 0.0 for leg in inside),
        "steepest_leg": {
            "from_km": steepest.from_km,
            "to_km": steepest.to_km,
            "ascent_m": steepest.ascent_m,
        },
        "legs": len(inside),
    }


def riding_h_at_km(at_km: float, legs: Sequence[Leg], leg_times: Sequence[float]) -> float | None:
    """How much riding time reaches ``at_km``: the inverse of the stop placement.

    A stop that takes a discovered place takes the place's position, so the
    riding time it falls after is no longer the hour mark the rule used. Within
    the match tolerance the two differ by a few minutes, which is small enough
    not to move the stop and too large to leave a day's narrative stating the
    wrong one.

    Interpolated within the leg the position falls in, so the resolution of the
    answer is the resolution of the legs supplied -- the same limit
    ``km_at_riding_h`` has, which is what makes the two consistent.
    """
    if not legs:
        return None
    elapsed = 0.0
    for leg, leg_time in zip(legs, leg_times, strict=True):
        if at_km <= leg.to_km:
            if leg.distance_km <= 0:
                return elapsed
            share = (at_km - leg.from_km) / leg.distance_km
            return elapsed + leg_time * max(0.0, min(1.0, share))
        elapsed += leg_time
    return elapsed


def km_at_riding_h(mark_h: float, legs: Sequence[Leg], leg_times: Sequence[float]) -> float | None:
    """Where ``mark_h`` of riding reaches along the track, in kilometres.

    Interpolated within the leg it falls in, so the resolution of the answer is
    the resolution of the legs supplied.
    """
    if not legs:
        return None
    elapsed = 0.0
    for leg, leg_time in zip(legs, leg_times, strict=True):
        if elapsed + leg_time >= mark_h:
            if leg_time <= 0:
                return leg.to_km
            share = (mark_h - elapsed) / leg_time
            return leg.from_km + leg.distance_km * share
        elapsed += leg_time
    return legs[-1].to_km


def ride_position(
    at_km: float | None,
    ride_from_km: float | None,
    ride_to_km: float | None,
    tolerance_km: float = OFF_RIDE_TOLERANCE_KM,
) -> str:
    """Where a stop sits relative to the riding it would break up (D-39).

    ``"in_ride"``, ``"before_ride"``, ``"after_ride"``, or ``"unknown"``.

    The boundary is whether any riding follows the stop rather than how far
    along the route it is: a stop beyond the last metre of riding is an
    after-ride activity whatever its kilometre, and one before the first metre
    is a before-ride activity. Both are done off the bike with the bike parked,
    at one end of the day rather than during it, so neither is a break in the
    day -- the rest budget exists to break up riding and there is no riding on
    one side of them to break up.

    It is the same thought A-12 already applies at the other scale, where the
    rest rule excludes the final hour of riding from the budget it derives. One
    rule read twice, which is why the two are stated together rather than one
    being bolted onto the other.

    ``"unknown"`` where the stop carries no position or the ride's own bounds
    were not given. A stop that cannot be placed is reported as unplaced, never
    assumed to be inside the riding day (D-04).
    """
    if at_km is None or ride_from_km is None or ride_to_km is None:
        return "unknown"
    if at_km >= ride_to_km - tolerance_km:
        return "after_ride"
    if at_km <= ride_from_km + tolerance_km:
        return "before_ride"
    return "in_ride"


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
    # merge that gives the stop a folded mark's longer length gives it that
    # mark's origin. None for a caller that does not say.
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


@dataclass(frozen=True)
class DaySchedule:
    """The computed time budget for one riding day."""

    day: int
    start_time: str
    # When the riding begins. The same as ``start_time`` unless something is
    # done off the bike first: a before-ride activity pushes the whole ride
    # back, and with it every arrival time an opening hour is checked against.
    riding_start_time: str
    distance_km: float
    ascent_m: float | None
    riding_time_h: float
    # Time off the bike *during* the ride: the breaks the budget pays for. A
    # before- or after-ride activity is not one of them (D-39).
    stop_time_h: float
    # The two parts of ``stop_time_h``: the day's budget, derived or stated,
    # and the named additions beside it. Kept apart because a reader of the
    # saved day has to be able to tell which minutes a rule produced.
    stop_budget_minutes: float
    stop_addition_minutes: float
    buffer_h: float
    # The day the rider rides -- riding, its breaks and the buffer -- which is
    # what ``max_day_duration_h`` bounds, and the time off the bike at either
    # end of it, which is time the rider spends and no limit was written for.
    riding_day_h: float
    off_ride_time_h: float
    total_time_h: float
    # The end of the riding day. Where there is an after-ride activity the
    # rider is not done yet, which is what ``day_end_time`` says.
    finish_time: str
    finish_date_offset_days: int
    day_end_time: str
    day_end_date_offset_days: int
    # When the rider reaches the end of the ride with the buffer unspent: the
    # buffer-free time, as each stop's ``arrival`` is. ``finish_time`` and
    # ``day_end_time`` include the buffer; quoting one beside a stop's arrival
    # without saying so published a finish 45 minutes late (D-86).
    end_arrival: str
    end_arrival_date_offset_days: int
    ascent_known: bool
    assumptions: dict[str, Any]
    stops: list[dict[str, Any]] = field(default_factory=list)
    stop_additions: list[dict[str, Any]] = field(default_factory=list)
    violations: list[Issue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, including the violations.

        The command line interface moves the violations into the response's
        issue list, so they do not appear twice there.
        """
        data = asdict(self)
        data["violations"] = [v.to_dict() for v in self.violations]
        return data


def evaluate_day(
    day: int,
    start_time: time,
    distance_km: float,
    ascent_m: float | None = None,
    stop_minutes: float = 0.0,
    pacing: TripPacing | None = None,
    limits: DailyLimits | None = None,
    stop_plan: StopPlan | None = None,
    stop_additions: Sequence[StopAddition] = (),
    ride_from_km: float | None = None,
    ride_to_km: float | None = None,
    detour_minutes: float = 0.0,
) -> DaySchedule:
    """Build the time budget for one riding day and check it against ``limits``.

    The day budget covers riding time, stops, and buffer. ``ascent_m`` of None
    means the ascent is unknown, which is recorded rather than treated as zero.

    The day's stop time is one budget plus the additions named beside it
    (D-38). The budget is ``stop_plan.total_minutes`` where a plan is given and
    ``stop_minutes`` otherwise: a caller who states a budget has decided, so a
    derived figure is never added on top of a stated one. ``stop_additions``
    are what the budget does not derive -- a researched visit, a stop the rider
    asked for -- and each one adds to whichever budget applies while the budget
    keeps its own assumptions. The three figures are reported separately, so a
    day that gained a visit still shows which of its minutes A-12 produced.

    ``ride_from_km`` and ``ride_to_km`` are the ride's own bounds, and with
    them an addition with no riding on one side of it is a before- or
    after-ride activity rather than a break in the day (D-39). Its minutes
    leave the stop budget for ``off_ride_time_h`` -- time the rider still
    spends, outside the riding day ``max_day_duration_h`` bounds -- and the
    ride is pushed back by whatever is done before it, so no arrival time is
    quietly lost. Without the bounds an addition cannot be placed and stays in
    the stop budget, reported as unplaced rather than assumed to be a break.

    ``detour_minutes`` is the riding out to the day's stops and back that the
    route itself does not hold (D-86), counted as riding: it is known once the
    stops have places, so placement passes it back for the day to be timed
    again.
    """
    load = day_load(
        distance_km,
        ascent_m,
        pacing=pacing,
        limits=limits,
        stop_plan=stop_plan,
        stop_minutes=stop_minutes,
        stop_additions=stop_additions,
        ride_from_km=ride_from_km,
        ride_to_km=ride_to_km,
        detour_minutes=detour_minutes,
    )
    pacing = load.pacing
    model = pacing.speed
    additions = list(stop_additions)
    placed = load.placed
    riding_h, stop_h, buffer_h = load.riding_h, load.stop_h, load.buffer_h
    riding_day_h, off_ride_h, total_h = load.riding_day_h, load.off_ride_h, load.total_h
    budget_minutes, addition_minutes = load.stop_budget_minutes, load.stop_addition_minutes
    before_minutes, after_minutes = load.before_ride_minutes, load.after_ride_minutes
    off_ride_minutes = before_minutes + after_minutes

    clock = load.clock(start_time)
    load.violations.extend(check_finish(start_time, total_h, limits))

    # One record of how the day was paced, in place of a speed model's and a
    # rest model's: what re-derives this day reads it back whole.
    assumptions: dict[str, Any] = {"pacing": pacing.assumptions()}
    if stop_plan is not None:
        assumptions["stops"] = stop_plan.assumptions
        assumptions["stop_budget"] = {
            "total_minutes": stop_plan.total_minutes,
            "rest_minutes": stop_plan.rest_minutes,
            "meal_minutes": stop_plan.meal_minutes,
            # What the rule produced before the stops were rounded to the
            # minute, so the derivation stays checkable against the parameters
            # above while the day's own figure is what its stops take.
            "derived_total_minutes": stop_plan.derived_total_minutes,
            "rounding_min": stop_plan.rounding_min,
            # A-12's budget for the breaks alone, the meal beside it: the
            # effort floor the day's breaks are checked against.
            "break_budget_minutes": stop_plan.break_budget_minutes,
            "absorbed_minutes": stop_plan.absorbed_minutes,
            "resupply_minutes": stop_plan.resupply_minutes,
            "counted_time_h": stop_plan.counted_h,
            "counted_ascent_m": stop_plan.counted_ascent_m,
            "excluded_tail_h": stop_plan.activity_h - stop_plan.counted_h,
        }
    else:
        assumptions["stops"] = (
            "Stop time was stated by the caller, not derived. No rest or meal stop is placed."
        )
    if additions:
        assumptions["stop_additions"] = {
            "budget_minutes": budget_minutes,
            "budget_from": "derived" if stop_plan is not None else "stated",
            "added_minutes": addition_minutes,
            "total_minutes": budget_minutes + addition_minutes,
            "additions": [
                {**addition.to_dict(), "position": position} for addition, position in placed
            ],
            "basis": (
                "The day's stop time is the budget above plus the additions listed here, "
                "each named and each saying what placed it. An addition sits beside the "
                "budget rather than replacing it, so the budget keeps its own derivation."
            ),
        }
    if detour_minutes:
        assumptions["stop_detours"] = {
            "minutes": round(detour_minutes, 1),
            "basis": (
                "Riding out to the day's stops and back, summed from each stop's detour_min "
                "and counted in riding_time_h: twice each place's straight-line offset at the "
                "detour speed, so a lower bound (D-86)."
            ),
        }
    if off_ride_minutes:
        assumptions["off_ride"] = {
            "before_ride_minutes": before_minutes,
            "after_ride_minutes": after_minutes,
            "total_minutes": off_ride_minutes,
            "riding_day_h": riding_day_h,
            "ride_from_km": ride_from_km,
            "ride_to_km": ride_to_km,
            "tolerance_km": OFF_RIDE_TOLERANCE_KM,
            "basis": (
                "A stop with no riding on one side of it is done off the bike at one end of "
                "the day rather than during it, so its time is not a break the rest budget "
                "pays for (D-39). It is still time the rider spends: it is outside "
                "riding_day_h, which is what a day limit bounds, and inside total_time_h. "
                "An activity before the ride pushes riding_start_time and every arrival "
                "after it back by its own length."
            ),
        }
    if ascent_m is None:
        assumptions["ascent"] = (
            "Unknown for this day, and the riding time does not depend on it: the rider's "
            "stated average already contains whatever their climbing costs them."
            if model.avg_speed_kmh is not None
            else "Unknown for this day. Riding time excludes any climbing penalty and is "
            "therefore optimistic."
        )

    return DaySchedule(
        day=day,
        start_time=clock["start_time"],
        riding_start_time=clock["riding_start_time"],
        distance_km=distance_km,
        ascent_m=ascent_m,
        riding_time_h=riding_h,
        stop_time_h=stop_h,
        stop_budget_minutes=budget_minutes,
        stop_addition_minutes=addition_minutes,
        buffer_h=buffer_h,
        riding_day_h=riding_day_h,
        off_ride_time_h=off_ride_h,
        total_time_h=total_h,
        finish_time=clock["finish_time"],
        finish_date_offset_days=clock["finish_date_offset_days"],
        day_end_time=clock["day_end_time"],
        day_end_date_offset_days=clock["day_end_date_offset_days"],
        end_arrival=clock["end_arrival"],
        end_arrival_date_offset_days=clock["end_arrival_date_offset_days"],
        ascent_known=ascent_m is not None,
        assumptions=assumptions,
        stops=list(stop_plan.stops) if stop_plan else [],
        stop_additions=[
            {**addition.to_dict(), "position": position} for addition, position in placed
        ],
        violations=list(load.violations),
    )


@dataclass(frozen=True)
class DayLoad:
    """What one riding day weighs, and its verdict against the limits.

    The arithmetic every day rests on, in one place: ``evaluate_day`` adds the
    clock times and the account of its assumptions to it, and stage proposal
    runs it for every candidate day without either (D-57). The
    closest existing type is :class:`DaySchedule`, and it cannot hold the
    invariant this exists for: **a day's load with no start time**, so a day
    can be weighed before anyone knows when it begins.
    """

    pacing: TripPacing
    distance_km: float
    ascent_m: float | None
    riding_h: float
    stop_budget_minutes: float
    stop_addition_minutes: float
    before_ride_minutes: float
    after_ride_minutes: float
    stop_h: float
    buffer_h: float
    riding_day_h: float
    off_ride_h: float
    total_h: float
    placed: list[tuple[StopAddition, str]]
    violations: list[Issue]

    def clock(self, start_time: time) -> dict[str, Any]:
        """The day's clock times from its start, as a day's ``schedule`` records them.

        Four times from one start: what is done first pushes the ride back,
        the rider reaches the end of the ride when the riding and its breaks
        are done, the riding day ends a buffer later, and the rider is free
        when the after-ride activities are (D-39).
        """
        riding_start, _ = add_hours(start_time, self.before_ride_minutes / 60.0)
        finish, finish_offset = add_hours(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h
        )
        arrival, arrival_offset = add_hours(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h - self.buffer_h
        )
        day_end, day_end_offset = add_hours(start_time, self.total_h)
        return {
            "start_time": start_time.isoformat(timespec="minutes"),
            "riding_start_time": riding_start.isoformat(timespec="minutes"),
            "finish_time": finish.isoformat(timespec="minutes"),
            "finish_date_offset_days": finish_offset,
            "day_end_time": day_end.isoformat(timespec="minutes"),
            "day_end_date_offset_days": day_end_offset,
            "end_arrival": arrival.isoformat(timespec="minutes"),
            "end_arrival_date_offset_days": arrival_offset,
        }

    def to_dict(self) -> dict[str, Any]:
        """The load as a day's ``schedule`` records it, with no clock times.

        It carries what ``validate`` reads back -- ``buffer_h`` and the pacing
        under ``assumptions`` -- so a day built from it is checked at the pace
        it was built with.
        """
        return {
            "distance_km": self.distance_km,
            "ascent_m": self.ascent_m,
            "riding_time_h": self.riding_h,
            "stop_budget_minutes": self.stop_budget_minutes,
            "stop_addition_minutes": self.stop_addition_minutes,
            "stop_time_h": self.stop_h,
            "buffer_h": self.buffer_h,
            "riding_day_h": self.riding_day_h,
            "off_ride_time_h": self.off_ride_h,
            "total_time_h": self.total_h,
            "stop_additions": [
                {**addition.to_dict(), "position": position} for addition, position in self.placed
            ],
            "assumptions": {"pacing": self.pacing.assumptions()},
            "violations": [v.to_dict() for v in self.violations],
        }


def day_load(
    distance_km: float,
    ascent_m: float | None = None,
    *,
    pacing: TripPacing | None = None,
    limits: DailyLimits | None = None,
    stop_plan: StopPlan | None = None,
    stop_minutes: float = 0.0,
    stop_additions: Sequence[StopAddition] = (),
    ride_from_km: float | None = None,
    ride_to_km: float | None = None,
    detour_minutes: float = 0.0,
) -> DayLoad:
    """One day's riding, stops, buffer and limit verdict (D-38, D-39).

    The stop time is one budget plus the additions beside it: the stop plan's
    where one is given, ``stop_minutes`` otherwise. An addition with no riding
    on one side of it is time off the bike at that end of the day, outside the
    riding day a duration limit bounds; without the ride's bounds it cannot be
    placed and stays in the budget, reported as unplaced. ``detour_minutes``,
    the ride out to the stops' places and back, is riding (D-86).
    """
    if distance_km < 0:
        raise ValueError("distance_km must not be negative")
    if stop_minutes < 0:
        raise ValueError("stop_minutes must not be negative")

    pacing = pacing or TripPacing()
    limits = limits or DailyLimits()

    if detour_minutes < 0:
        raise ValueError("detour_minutes must not be negative")
    riding_h = pacing.speed.riding_time_h(distance_km, ascent_m) + detour_minutes / 60.0
    budget_minutes = stop_plan.total_minutes if stop_plan else stop_minutes
    placed = [
        (addition, ride_position(addition.at_km, ride_from_km, ride_to_km))
        for addition in stop_additions
    ]
    addition_minutes = sum(addition.minutes for addition, _ in placed)
    before_minutes = sum(a.minutes for a, position in placed if position == "before_ride")
    after_minutes = sum(a.minutes for a, position in placed if position == "after_ride")
    off_ride_minutes = before_minutes + after_minutes

    # A break is time off the bike during the ride, so the off-ride activities
    # leave it. What stays is the budget plus the additions that do break up
    # riding, and the unplaced ones, which are not moved out on a guess.
    stop_h = (budget_minutes + addition_minutes - off_ride_minutes) / 60.0
    off_ride_h = off_ride_minutes / 60.0
    riding_day_h = riding_h + stop_h + pacing.buffer_h

    return DayLoad(
        pacing=pacing,
        distance_km=distance_km,
        ascent_m=ascent_m,
        riding_h=riding_h,
        stop_budget_minutes=budget_minutes,
        stop_addition_minutes=addition_minutes,
        before_ride_minutes=before_minutes,
        after_ride_minutes=after_minutes,
        stop_h=stop_h,
        buffer_h=pacing.buffer_h,
        riding_day_h=riding_day_h,
        off_ride_h=off_ride_h,
        total_h=riding_day_h + off_ride_h,
        placed=placed,
        violations=[
            *(stop_plan.findings if stop_plan else []),
            *_unplaced_addition_findings(placed),
            *_derived_stop_findings(stop_plan, ride_from_km, ride_to_km),
            *check_limits(distance_km, ascent_m, riding_day_h, limits, off_ride_h=off_ride_h),
        ],
    )


def _unplaced_addition_findings(placed: Sequence[tuple[StopAddition, str]]) -> list[Issue]:
    """Say which additions could not be tested against the ride's own ends.

    They stay in the stop budget, which is where an untested addition does
    least harm: a day that counts a break twice reads as a long day, while one
    that moved a visit out of its budget on a guess reads as a short one.
    """
    unplaced = [addition.name for addition, position in placed if position == "unknown"]
    if not unplaced:
        return []
    return [
        Issue(
            code="stop_addition_position_unknown",
            severity="warning",
            message=(
                f"{len(unplaced)} stop addition(s) carry no position, or the ride's own "
                "bounds were not given, so whether any riding follows them is unknown: "
                + ", ".join(unplaced)
                + ". Their time stays in the day's stop budget, as a break would. Give the "
                "stop an at_km, and the day a span, to have it placed."
            ),
            detail={"additions": unplaced},
        )
    ]


def _derived_stop_findings(
    stop_plan: StopPlan | None,
    ride_from_km: float | None,
    ride_to_km: float | None,
) -> list[Issue]:
    """Report a derived break that the off-ride rule would put outside the ride.

    It should be impossible: A-12 excludes the final hour of riding from the
    budget it derives, so the rule never places a mark with no riding after it.
    This is the two rules being made to agree out loud rather than by argument
    (D-39) -- if it ever fires, one of them has moved.
    """
    if stop_plan is None:
        return []
    outside = [
        {"stop": stop.get("name"), "at_km": stop.get("at_km")}
        for stop in stop_plan.stops
        if ride_position(stop.get("at_km"), ride_from_km, ride_to_km)
        in ("before_ride", "after_ride")
    ]
    if not outside:
        return []
    return [
        Issue(
            code="derived_stop_outside_the_ride",
            severity="warning",
            message=(
                f"{len(outside)} derived break(s) fall where no riding follows or precedes "
                "them, which A-12's exclusion of the final riding hour should have "
                "prevented. The rest rule and the off-ride rule disagree about the same "
                "edge; the break was left in the day's stop budget."
            ),
            detail={"stops": outside},
        )
    ]


def check_finish(start_time: time, whole_day_h: float, limits: DailyLimits | None) -> list[Issue]:
    """The day's end against the clock times the rider gave (D-74).

    ``whole_day_h`` is the whole day from ``start_time``: riding, breaks, the
    buffer and the time off the bike at either end, which is what a train at
    15:00 bounds. A breached preference is a warning, a breached hard limit an
    error, as :func:`check_limits` has them.
    """
    if limits is None:
        return []
    ends_at, offset = add_hours(start_time, whole_day_h)
    end = ends_at.isoformat(timespec="minutes") + (f" (+{offset}d)" if offset else "")
    issues = []
    for limit_field, code, severity, kind in (
        ("preferred_finish_time", "preferred_finish_exceeded", "warning", "preferred"),
        ("max_finish_time", "max_finish_exceeded", "error", "hard"),
    ):
        finish = getattr(limits, limit_field)
        window = finish_window_h(finish, start_time)
        if finish is None or window is None or whole_day_h <= window:
            continue
        issues.append(
            Issue(
                code=code,
                severity=severity,
                message=(
                    f"The day ends at {end}, after the {kind} finish of "
                    f"{finish.isoformat(timespec='minutes')}"
                    + (
                        ". This is a preference, not a hard limit, but it needs an explanation."
                        if severity == "warning"
                        else "."
                    )
                ),
                detail={
                    "limit": finish.isoformat(timespec="minutes"),
                    "actual": end,
                    "whole_day_h": round(whole_day_h, 4),
                },
            )
        )
    return issues


def check_limits(
    distance_km: float,
    ascent_m: float | None,
    total_time_h: float,
    limits: DailyLimits,
    off_ride_h: float = 0.0,
) -> list[Issue]:
    """Compare a day against its preferences and hard limits.

    A breached preference is a warning; a breached hard limit is an error. The
    limit and the actual value travel in the issue's detail so a caller can act
    on them without parsing the message.

    ``total_time_h`` is the day the rider rides, which is what
    ``max_day_duration_h`` bounds (D-39). ``off_ride_h`` is the time spent off
    the bike at either end of it: outside that limit, and never dropped from
    the answer, because a limit whose scope narrowed silently is a limit the
    reader thinks still holds.
    """
    violations: list[Issue] = []

    if limits.preferred_distance_km is not None and distance_km > limits.preferred_distance_km:
        violations.append(
            Issue(
                code="preferred_distance_exceeded",
                severity="warning",
                message=(
                    f"Distance {distance_km:.1f} km exceeds the preferred "
                    f"{limits.preferred_distance_km:.1f} km. This is a preference, not a "
                    "hard limit, but it needs an explanation."
                ),
                detail={"limit": limits.preferred_distance_km, "actual": distance_km},
            )
        )

    if limits.max_distance_km is not None and distance_km > limits.max_distance_km:
        violations.append(
            Issue(
                code="max_distance_exceeded",
                severity="error",
                message=(
                    f"Distance {distance_km:.1f} km exceeds the hard limit of "
                    f"{limits.max_distance_km:.1f} km."
                ),
                detail={"limit": limits.max_distance_km, "actual": distance_km},
            )
        )

    if limits.max_ascent_m is not None:
        if ascent_m is None:
            violations.append(
                Issue(
                    code="max_ascent_unverifiable",
                    severity="warning",
                    message=(
                        f"A hard ascent limit of {limits.max_ascent_m:.0f} m is set, but the "
                        "ascent for this day is unknown, so compliance cannot be checked."
                    ),
                    detail={"limit": limits.max_ascent_m, "actual": None},
                )
            )
        elif ascent_m > limits.max_ascent_m:
            violations.append(
                Issue(
                    code="max_ascent_exceeded",
                    severity="error",
                    message=(
                        f"Ascent {ascent_m:.0f} m exceeds the hard limit of "
                        f"{limits.max_ascent_m:.0f} m."
                    ),
                    detail={"limit": limits.max_ascent_m, "actual": ascent_m},
                )
            )

    if limits.max_day_duration_h is not None and total_time_h > limits.max_day_duration_h:
        violations.append(
            Issue(
                code="max_duration_exceeded",
                severity="error",
                message=(
                    f"Day budget {total_time_h:.1f} h exceeds the hard limit of "
                    f"{limits.max_day_duration_h:.1f} h."
                ),
                detail={
                    "limit": limits.max_day_duration_h,
                    "actual": total_time_h,
                    "off_ride_h": off_ride_h,
                },
            )
        )

    if off_ride_h > 0 and limits.max_day_duration_h is not None:
        whole_day_h = total_time_h + off_ride_h
        if whole_day_h > limits.max_day_duration_h >= total_time_h:
            violations.append(
                Issue(
                    code="off_ride_time_passes_the_day_limit",
                    severity="warning",
                    message=(
                        f"The riding day is {total_time_h:.1f} h, inside the "
                        f"{limits.max_day_duration_h:.1f} h limit, but {off_ride_h * 60:.0f} "
                        "minutes off the bike before or after it put the rider's whole day "
                        f"at {whole_day_h:.1f} h. The limit bounds the day the rider rides "
                        "(D-39), so this is not a breach -- and it is not what the rider "
                        "asked for either, which is why it is said rather than left out."
                    ),
                    detail={
                        "limit": limits.max_day_duration_h,
                        "riding_day_h": total_time_h,
                        "off_ride_h": off_ride_h,
                        "whole_day_h": whole_day_h,
                    },
                )
            )
        else:
            violations.append(
                Issue(
                    code="day_limit_excludes_off_ride_time",
                    severity="info",
                    message=(
                        f"{off_ride_h * 60:.0f} minutes off the bike before or after the ride "
                        f"are outside the {limits.max_day_duration_h:.1f} h day limit, which "
                        f"was checked against the riding day of {total_time_h:.1f} h (D-39)."
                    ),
                    detail={
                        "limit": limits.max_day_duration_h,
                        "riding_day_h": total_time_h,
                        "off_ride_h": off_ride_h,
                        "whole_day_h": whole_day_h,
                    },
                )
            )

    return violations
