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
hard limit (D-03) -- and the limit and value in ``detail``; an ``ascent_m``
nobody defined is considered flat, with a ``no_elevation`` warning (D-09).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import time
from typing import Any

from .clock import add_hours, duration_text, finish_window_h
from .models.request import DailyLimits, RouteInterval
from .pacing import DEFAULT_MEAL_MINUTES, RestModel, TripPacing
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

# The purposes a rule mark serves, and the origins of a stated length (D-90).
_RULE_PURPOSES = ("rest", "meal", "resupply")
_STATED_ORIGINS = ("rider", "source")


@dataclass(frozen=True)
class Leg:
    """One stretch of a riding day, with the climbing recorded inside it.

    The rest rule excludes the final hour of riding, so it has to know where
    along the day that hour begins. Totals cannot say: a day that climbs early
    and descends to the finish and a day that climbs at the end have the same
    totals and different final hours. A sequence of legs can say, to whatever
    resolution the caller supplies them at.

    ``ascent_m`` is the profile's, which is flat where elevation is missing
    (D-09).
    """

    from_km: float
    to_km: float
    ascent_m: float

    def __post_init__(self) -> None:
        if self.to_km < self.from_km:
            raise ValueError("A leg cannot end before it starts")
        if self.ascent_m < 0:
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
    counted_ascent_m: float
    # What the rule produced before the stops were rounded to the minute, and
    # the difference. The day's budget is the rounded figure, because that is
    # what the stops tell the rider to take; this is kept so the derivation can
    # still be checked against the parameters that produced it.
    derived_total_minutes: float
    rounding_min: float
    break_budget_minutes: float
    # A-12's food for the day: its rate over the counted riding, the floor the
    # day's food time is read against (D-14) and what its meals share.
    food_floor_minutes: float
    assumptions: dict[str, Any]
    findings: list[Issue] = field(default_factory=list)
    # Minutes of the rule's marks that folded into a rider's own stop, whether
    # or not that stop is as long (D-85). The rule's stops take the rest, so
    # total = derived + rounding - absorbed.
    absorbed_minutes: float = 0.0
    resupply_minutes: float = 0.0
    # The day's rider stops after the merge: a rule mark folded into one adds
    # its purpose, and its length where D-85 has it win -- a line with no
    # minutes that names where a meal fell keeps the meal's, not the zero floor.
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
    falls at each hour mark, and the one at every second hour is the meal. Food
    is a second rate over the same riding, fifteen minutes an hour, beside the
    budget rather than out of it (A-12, D-14): a rider stating a rate per hour
    means breaks. The budget spreads evenly over the other breaks -- so a day
    with a lot of climbing takes longer breaks rather than more of them -- and
    the food over the meals with no length of their own, a meal line's figure
    or a meal rhythm's minutes standing. A day under one interval gets its one
    break and its one meal in the middle, one stop keeping both shares.

    A rider's rhythm places the breaks (``pacing.break_every``) or the meals
    (``pacing.meal_every``) instead, at its own minutes or at the share; a
    resupply rhythm with minutes places resupply stops; the rider's own stops
    (``additions``) are fixed. All of
    them go through one merge (D-85): a lower mark within
    ``AREA_STRETCH_H`` of riding of a higher one folds into it, adding its
    purpose. A rule mark keeps the longer length; a rider's stop keeps its own
    figure, and a line with no figure takes what the marks it holds are owed
    (D-90). The next break
    counts from the last stop placed, whatever it was, while the next meal
    counts from the last meal. The budget is computed before the merge, so a merge cannot
    hide a shortfall against it.
    """
    pacing = pacing or TripPacing()
    speed = pacing.speed
    rest = pacing.rest

    leg_times = [speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
    activity_h = sum(leg_times)
    counted_h = max(0.0, activity_h - rest.unbroken_tail_h)

    counted_ascent_m = _ascent_within(legs, leg_times, counted_h)

    findings: list[Issue] = []
    budget_minutes = rest.rest_minutes_per_hour * counted_h
    budget_minutes += rest.rest_minutes_per_ascent_step * (counted_ascent_m / rest.ascent_step_m)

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

    # Food is its own rate over the same counted riding, owed beside the
    # breaks' budget, as rest is (A-12, D-14).
    food_floor = rest.food_minutes_per_hour * counted_h

    def stated(mark: _Mark) -> bool:
        """A rider's stop whose length is the rider's or a source's (D-90)."""
        return (
            mark.addition is not None and additions[mark.addition].minutes_origin in _STATED_ORIGINS
        )

    def unsized_meal(mark: _Mark) -> bool:
        """A meal line the proposal left without a length, for the merge to size (D-90)."""
        if mark.addition is None:
            return False
        addition = additions[mark.addition]
        return addition.kind == "meal" and addition.minutes_origin == "effort"

    def keeps_length(mark: _Mark) -> bool:
        """A stop holding the meal whose own length is the meal's: a stated one,
        or a meal line with a figure of its own."""
        if mark.addition is None:
            return False
        addition = additions[mark.addition]
        return stated(mark) or (addition.kind == "meal" and not unsized_meal(mark))

    # The budget splits over the rest marks the merge left: a break standing as
    # its own stop, or one a rider's stop holds that holds no meal.
    rest_count = sum(
        1
        for mark in marks
        if mark.kind == "rest"
        or (mark.kind == "rider" and "rest" in mark.purposes and "meal" not in mark.purposes)
    )
    stated_rest = pacing.break_every.minutes if pacing.break_every is not None else None
    # A break folded into a meal gives its share to the day's other breaks.
    # Where none stands -- a day under one meal interval, whose only break and
    # only meal both fall in the middle -- the stop keeps the break's share
    # beside the meal's, each counted to its own floor (D-85).
    holders = (
        [
            mark
            for mark in marks
            if "rest" in mark.purposes and "meal" in mark.purposes and not keeps_length(mark)
        ]
        if stated_rest is None and rest_count == 0 and budget_minutes > 0
        else []
    )
    holder_ids = {id(mark) for mark in holders}
    rest_in_meal = budget_minutes / len(holders) if holders else 0.0
    unrounded = {
        "rest": (
            stated_rest
            if stated_rest is not None
            else (budget_minutes / rest_count if rest_count else 0.0)
        ),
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

    # Each meal's length (A-12, D-90): a meal whose length the rider gave keeps
    # it -- a stop's own figure, or their meal rhythm's minutes, each meal's as
    # a rhythm's are each stop's -- and the meals without one share what the
    # food owed leaves.
    rhythm_meal = pacing.meal_every.minutes if pacing.meal_every is not None else None
    meal_of: dict[int, tuple[float, str]] = {}
    sharers: list[_Mark] = []
    given = 0.0
    for mark in marks:
        if "meal" not in mark.purposes:
            continue
        if keeps_length(mark):
            given += additions[mark.addition].minutes
        elif rhythm_meal is not None:
            meal_of[id(mark)] = (rhythm_meal, "rider")
            given += rhythm_meal
        else:
            sharers.append(mark)
    share = max(0.0, food_floor - given) / len(sharers) if sharers else 0.0
    meal_count = sum(1 for mark in marks if "meal" in mark.purposes)
    model_meal = food_floor / meal_count if meal_count else 0.0
    for mark in sharers:
        meal_of[id(mark)] = (share, "effort")
    if sharers and food_floor > 0 and round(share) <= 0:
        findings.append(
            Issue(
                code="meal_stops_rounded_away",
                severity="warning",
                message=(
                    f"The meals given a length take {given:.0f} of the "
                    f"{food_floor:.0f} minutes of food the effort model owes this day, so each "
                    f"of the {len(sharers)} meal(s) after them comes to {share:.2f} minutes, "
                    "which rounds to none at all: no meal stop for it."
                ),
                detail={
                    "marks": len(sharers),
                    "minutes_each": round(share, 2),
                    "food_floor_minutes": round(food_floor, 1),
                    "given_minutes": round(given, 1),
                },
            )
        )

    def fit(minutes: float, exact: bool) -> float:
        return minutes if exact else float(round(minutes))

    def owed(mark: _Mark, purposes: Sequence[str], exact: bool = False) -> float:
        """What the rule purposes in ``purposes`` are owed at ``mark``.

        A rule mark keeps the longer length (D-85). A break folded into the
        rule's meal is the meal's, its share gone to the other breaks; where
        the stop keeps the break's share, it adds to the meal's rather than
        competing with it.
        """
        # A meal folded into a stop that keeps its own length still had a length
        # owed where it was due: the model's per-meal figure, which the fold
        # reports and the day's accounting absorbs (D-85).
        if "meal" not in purposes:
            meal = 0.0
        elif id(mark) in meal_of:
            meal = fit(meal_of[id(mark)][0], exact)
        else:
            meal = fit(model_meal, exact)
        others = [
            fit(unrounded[p], exact)
            for p in purposes
            if p in unrounded and not (p == "rest" and mark.kind == "meal")
        ]
        held = max([meal, *others], default=0.0)
        if id(mark) in holder_ids and "rest" in purposes:
            held += fit(rest_in_meal, exact)
        return held

    def origin_of(mark: _Mark, purposes: Sequence[str]) -> str:
        """Whose minutes the longest of ``purposes`` are (D-90), the meal's on a tie."""
        if "meal" in purposes and id(mark) in meal_of:
            meal = float(round(meal_of[id(mark)][0]))
            if all(meal >= rounded[p] for p in purposes if p in rounded and p != "rest"):
                return meal_of[id(mark)][1]
        timed_purposes = [
            p for p in purposes if p in rounded and not (p == "rest" and mark.kind == "meal")
        ]
        longest = max(timed_purposes, key=lambda p: rounded[p], default=None)
        if longest is None:
            return "none"
        return "rider" if longest == "resupply" or stated_rest is not None else "effort"

    stops: list[dict[str, Any]] = []
    # Minutes of a stop counted to the rest floor though the stop holds the
    # meal: the break share a meal keeps on a day with no other break.
    rest_part: dict[int, float] = {}
    derived_total = 0.0
    for mark in marks:
        if mark.kind == "rider":
            continue
        minutes = owed(mark, mark.purposes)
        # A mark the budget cannot pay for is not a stop. It would read as a
        # break of no length, which is not a break.
        if minutes <= 0:
            continue
        derived_total += owed(mark, mark.purposes, exact=True)
        held_rest = float(round(rest_in_meal)) if id(mark) in holder_ids else 0.0
        stop = _rule_stop(
            mark,
            minutes,
            legs,
            leg_times,
            pacing,
            rest_count,
            meal_origin=meal_of.get(id(mark), (0.0, "effort"))[1],
            rest_held=held_rest,
        )
        stop["minutes_origin"] = origin_of(mark, mark.purposes)
        if held_rest:
            rest_part[id(stop)] = held_rest
        stops.append(stop)
    stops.sort(key=lambda stop: stop["after_h"])
    _state_criteria(stops, legs)

    merged = list(additions)
    rider_rest_part: dict[int, float] = {}
    absorbed = 0.0
    on_ride_indexes = set()
    for mark in marks:
        if mark.kind != "rider" or mark.addition is None:
            continue
        on_ride_indexes.add(mark.addition)
        addition = additions[mark.addition]
        folded = [p for p in mark.purposes[1:] if p in _RULE_PURPOSES]
        # A meal line with no figure is sized here: the rider's meal length or
        # a share of the food owed (D-90).
        unsized = unsized_meal(mark)
        own = owed(mark, ["meal"]) if unsized else 0.0
        line = max(addition.minutes, own)
        held = owed(mark, folded) if folded else 0.0
        if not unsized and (not folded or held <= 0):
            merged[mark.addition] = replace(addition, purposes=_distinct(mark.purposes))
            continue
        if folded and held > 0:
            absorbed += held
            derived_total += owed(mark, folded, exact=True)
        # A stop's own figure stands over every rule's, a rhythm's minutes and
        # the rider's meal length included; a line with no figure takes what
        # the marks it holds are owed (D-85, D-90).
        is_stated = addition.minutes_origin in _STATED_ORIGINS
        competing = [] if is_stated else [*folded, *(["meal"] if unsized else [])]
        longest = owed(mark, competing) if competing else 0.0
        minutes = max(line, longest)
        mark_wins = longest > line
        if unsized and not mark_wins:
            origin = meal_of[id(mark)][1]
        elif mark_wins:
            origin = origin_of(mark, competing)
        else:
            origin = addition.minutes_origin
        if id(mark) in holder_ids and not is_stated:
            rider_rest_part[mark.addition] = float(round(rest_in_meal))
        placed_by = addition.placed_by
        if unsized:
            placed_by += f"; it takes {own:.0f} minutes, " + (
                "the rider's meal length"
                if meal_of[id(mark)][1] == "rider"
                else "its share of the food the effort model owes the day"
            )
        if folded and held > 0:
            placed_by += (
                f"; it also serves the {' and '.join(folded)} mark that "
                f"fell within {AREA_STRETCH_H * 60:.0f} riding minutes of it"
                + (
                    f", and keeps that mark's {longest:.0f} minutes, the longer"
                    if mark_wins
                    else ""
                )
            )
        merged[mark.addition] = replace(
            addition,
            minutes=minutes,
            minutes_origin=origin,
            purposes=_distinct(mark.purposes),
            placed_by=placed_by,
        )
        if not folded or held <= 0:
            continue
        findings.append(
            Issue(
                code="break_absorbed_by_rider_stop",
                severity="info",
                message=(
                    f"The {' and '.join(folded)} mark at {mark.h:.2f} h riding "
                    f"({held:.0f} min) folds into the rider's {addition.name} "
                    f"(km {addition.at_km:.2f}, {line:.0f} min), which takes "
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
                    "rider_stop_minutes": line,
                    "minutes": minutes,
                },
            )
        )
    for index, addition in enumerate(merged):
        if not addition.purposes:
            merged[index] = replace(addition, purposes=[addition.kind or "other"])
        # A meal line with no figure off the ride (D-39) is in no merge and no
        # share of the ride's food: it takes the rider's meal rhythm's
        # minutes, else A-12's meal, as a meal line always has.
        if (
            index not in on_ride_indexes
            and addition.kind == "meal"
            and addition.minutes_origin == "effort"
            and addition.minutes <= 0
        ):
            merged[index] = replace(
                merged[index],
                minutes=rhythm_meal if rhythm_meal is not None else DEFAULT_MEAL_MINUTES,
                minutes_origin="rider" if rhythm_meal is not None else "effort",
            )

    on_ride = [
        (merged[mark.addition], rider_rest_part.get(mark.addition, 0.0))
        for mark in marks
        if mark.addition is not None
    ]
    # The stops holding a rounded share of the budget: the rule's breaks, a
    # line with no figure that took a break's, and a meal keeping the only
    # break's share. A stated length holds none.
    shared_rest = (
        0
        if stated_rest is not None
        else sum(1 for s in stops if s["kind"] == "rest")
        + sum(
            1
            for a, _ in on_ride
            if a.minutes_origin == "effort" and "rest" in a.purposes and "meal" not in a.purposes
        )
        + len(holders)
    )
    findings.extend(
        _floors(
            budget_minutes,
            food_floor,
            counted_h,
            counted_ascent_m,
            rest,
            stops,
            rest_part,
            on_ride,
            shared_rest,
            len(sharers),
        )
    )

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
        food_floor_minutes=food_floor,
        absorbed_minutes=absorbed,
        stops=stops,
        activity_h=activity_h,
        counted_h=counted_h,
        counted_ascent_m=counted_ascent_m,
        assumptions=rest.assumptions(),
        findings=findings,
        additions=merged,
    )


# A rider's stop of these kinds, or one holding the meal, is food time: the
# rest is rest (D-14). One purpose each; a stop serving several is V2.
_FOOD_KINDS = frozenset({"meal", "food", "water", "resupply"})


def _floors(
    budget_minutes: float,
    food_floor: float,
    counted_h: float,
    counted_ascent_m: float,
    rest: RestModel,
    stops: Sequence[dict[str, Any]],
    rest_part: dict[int, float],
    rider_stops: Sequence[tuple[StopAddition, float]],
    shared_rest: int,
    shared_food: int,
) -> list[Issue]:
    """The day's breaks and food against what the effort model owes each.

    D-14, D-85. Totals, read after the merge, so a fold costs nothing the
    day's other stops pay for. A stop's minutes count once, to one purpose:
    the rule's meal and resupply stops and a rider's stop of a food kind or
    holding the meal are food; the rule's breaks and every other rider's stop
    on the ride, a visit included -- a 40-minute fortress stop is rest -- are
    rest. The one split is a meal keeping the day's only break, whose share
    counts to rest (``rest_part``). ``shared_rest`` and ``shared_food`` are
    how many stops hold a rounded share, so a shortfall within half a minute
    each is the rounding and not a shortfall.

    Two readings, each carrying facts rather than sentences to the rider: the
    minutes held, the model's figure and what it comes from. Breaks below
    their floor are put to the rider (D-14); food below its floor is told at
    the day's end and never asked, since only what the rider stated or placed
    makes it short (D-14). Neither names a stop to change, and the day's
    stops stay as the merge left them.
    """
    break_minutes = 0.0
    food_minutes = 0.0
    meals: list[dict[str, Any]] = []
    for stop in stops:
        held = rest_part.get(id(stop), 0.0)
        if stop["kind"] == "rest":
            break_minutes += stop["duration_min"]
        else:
            food_minutes += stop["duration_min"] - held
            break_minutes += held
        if stop["kind"] == "meal":
            meals.append(
                {
                    "name": stop["name"],
                    "at_km": stop["at_km"],
                    "minutes": stop["duration_min"] - held,
                    "minutes_origin": stop.get("minutes_origin"),
                    "kind": "meal",
                }
            )
    for addition, held in rider_stops:
        if addition.kind in _FOOD_KINDS or "meal" in addition.purposes:
            food_minutes += addition.minutes - held
            break_minutes += held
            if "meal" in addition.purposes:
                meals.append(
                    {
                        "name": addition.name,
                        "at_km": addition.at_km,
                        "minutes": addition.minutes - held,
                        "minutes_origin": addition.minutes_origin,
                        "kind": addition.kind,
                    }
                )
        else:
            break_minutes += addition.minutes
    meals.sort(key=lambda meal: meal["at_km"] if meal["at_km"] is not None else 0.0)

    found: list[Issue] = []
    shortfall = budget_minutes - break_minutes
    if shortfall > 0.5 * shared_rest + _MARK_TOLERANCE_H:
        total = round(budget_minutes)
        riding_part = round(rest.rest_minutes_per_hour * counted_h)
        found.append(
            Issue(
                code="stop_time_below_effort_floor",
                severity="warning",
                message=(
                    f"The breaks total {break_minutes:.0f} min against the effort model's "
                    f"{total} for this day: {riding_part} for "
                    f"{duration_text(round(counted_h * 60))} of riding counted, "
                    f"{total - riding_part} for {counted_ascent_m:.0f} m of climbing."
                ),
                detail={
                    "floor_minutes": round(budget_minutes, 1),
                    "break_minutes": round(break_minutes, 1),
                    "shortfall_minutes": round(shortfall, 1),
                    # What the floor comes from, for the rider: its two parts
                    # add up to the rounded floor, the climbing's being the
                    # remainder.
                    "counted_riding_minutes": round(counted_h * 60),
                    "counted_ascent_m": round(counted_ascent_m),
                    "riding_part_minutes": riding_part,
                    "climbing_part_minutes": total - riding_part,
                    "rest_minutes_per_hour": rest.rest_minutes_per_hour,
                    "rest_minutes_per_climb_step": rest.rest_minutes_per_ascent_step,
                    "ascent_step_m": rest.ascent_step_m,
                    "unbroken_tail_h": rest.unbroken_tail_h,
                },
            )
        )
    food_short = food_floor - food_minutes
    if food_short > 0.5 * shared_food + _MARK_TOLERANCE_H:
        found.append(
            Issue(
                code="food_time_below_model",
                severity="warning",
                message=(
                    f"The day's food stops total {food_minutes:.0f} min against the effort "
                    f"model's {food_floor:.0f}: {rest.food_minutes_per_hour:g} min for each "
                    f"hour of the {duration_text(round(counted_h * 60))} of riding counted."
                ),
                detail={
                    "floor_minutes": round(food_floor, 1),
                    "food_minutes": round(food_minutes, 1),
                    "shortfall_minutes": round(food_short, 1),
                    "counted_riding_minutes": round(counted_h * 60),
                    "food_minutes_per_hour": rest.food_minutes_per_hour,
                    "unbroken_tail_h": rest.unbroken_tail_h,
                    # Each stop holding the meal, whose minutes and origin say
                    # whether the rider gave its length or a visit holds it.
                    "meals": meals,
                },
            )
        )
    return found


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
                at = at if at <= counted_h + _MARK_TOLERANCE_H else None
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
                    meal_at > counted_h + _MARK_TOLERANCE_H
                    and counted_h > _MARK_TOLERANCE_H
                    and not any("meal" in mark.purposes for mark in marks)
                ):
                    # Shorter than one meal interval of counted riding, so no
                    # meal mark falls inside it. The food is still owed; the
                    # meal goes in the middle, as a break does (A-12).
                    meal_at = counted_h / 2.0
                after = meal_at + meal_interval
                if meal_at > counted_h + _MARK_TOLERANCE_H:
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
            "rhythm"
            if (kind == "rest" and rhythm is not None)
            or (kind == "meal" and meal_rhythm is not None)
            or kind == "resupply"
            else "effort"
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
    *,
    meal_origin: str = "effort",
    rest_held: float = 0.0,
) -> dict[str, Any]:
    """One rule-placed stop at its mark, saying which rule placed it and what it serves."""
    purposes = _distinct(mark.purposes)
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


def _ascent_within(legs: Sequence[Leg], leg_times: Sequence[float], counted_h: float) -> float:
    """Climbing inside the first ``counted_h`` of riding.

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
        total += leg.ascent_m * share
        remaining -= leg_time
    return total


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

    None where the legs cannot describe the stretch at all.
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
    steepest = max(inside, key=lambda leg: leg.ascent_m)
    return {
        "from_km": inside[0].from_km,
        "to_km": inside[-1].to_km,
        "ascent_m": sum(leg.ascent_m for leg in inside),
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
    means no ascent was defined: the day is considered flat, warned of (D-09).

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
    additions = list(stop_additions)
    placed = load.placed
    riding_h, stop_h, buffer_h = load.riding_h, load.stop_h, load.buffer_h
    riding_day_h, off_ride_h, total_h = load.riding_day_h, load.off_ride_h, load.total_h
    budget_minutes, addition_minutes = load.stop_budget_minutes, load.stop_addition_minutes
    before_minutes, after_minutes = load.before_ride_minutes, load.after_ride_minutes
    off_ride_minutes = before_minutes + after_minutes

    clock = load.clock(start_time)
    load.violations.extend(check_finish(start_time, total_h, limits))

    # The pacing is the trip's, recorded once by the document holding the day
    # (the stage proposal, the plan) rather than in every day (D-94).
    assumptions: dict[str, Any] = {}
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
            # A-12's food for the day beside it: the floor the day's food time
            # is read against, and what its meals share.
            "food_floor_minutes": stop_plan.food_floor_minutes,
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
            "basis": (
                "The day's stop time is the budget above plus the schedule's stop_additions, "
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

        It carries ``buffer_h``, which ``validate`` reads back; the pacing is
        the trip's, recorded once by the document holding the day.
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

    The end is quoted rounded **up** to the minute, with the overrun in whole
    minutes: a day seconds past 16:40 read "ends at 16:40, after the hard
    finish of 16:40". ``window_h`` is the hours the finish allows from the
    start, so a caller measures a miss without parsing a clock time.
    """
    if limits is None:
        return []
    ends_at, offset = add_hours(start_time, _ceil_minutes(whole_day_h * 60) / 60)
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
        over_min = _ceil_minutes((whole_day_h - window) * 60)
        issues.append(
            Issue(
                code=code,
                severity=severity,
                message=(
                    f"The day ends at {end}, {over_min} min after the {kind} finish of "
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
                    "over_min": over_min,
                    "whole_day_h": round(whole_day_h, 4),
                    "window_h": round(window, 4),
                },
            )
        )
    return issues


def _ceil_minutes(minutes: float) -> int:
    """Whole minutes, rounded up; float noise below a microminute is not a minute."""
    return math.ceil(round(minutes, 6))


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

    if ascent_m is None:
        violations.append(
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No ascent is defined for this day: its elevation profile is missing and "
                    "is considered flat."
                ),
            )
        )
    if limits.max_ascent_m is not None and (ascent_m or 0.0) > limits.max_ascent_m:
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
