"""A day's stop plan: the rest, meal and resupply stops derived, merged and budgeted.

``derive_stop_plan`` places the rest, meal and resupply stops through one
merge with the rider's own (``stop_marks``, D-85) and budgets them. A stop's
``duration_min`` is rounded to the minute and its ``at_km`` to the metre
(D-34), and ``total_minutes`` is recomputed from the rounded stops so a day's
stop time is what its stops take; ``derived_total_minutes`` and ``rounding_min``
keep the rule's figure, and a break that rounds to nothing raises
``rest_stops_rounded_away``. ``break_budget_minutes`` is A-12's budget and the
effort floor a day's breaks and food are read against (D-14).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from typing import Any

from gpx_to_trip.constants.pacing import AREA_STRETCH_H, DEFAULT_MEAL_MINUTES
from gpx_to_trip.constants.stops import (
    FLOOR_TOLD_PAST_MIN,
    MARK_TOLERANCE_H,
    RULE_PURPOSES,
    STATED_ORIGINS,
)
from gpx_to_trip.legs import ascent_within, km_at_riding_h
from gpx_to_trip.pacing import RestModel, TripPacing
from gpx_to_trip.stop_marks import (
    StopAddition,
    fold_or_place,
    merge_marks,
    rule_stop,
    state_criteria,
)
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Leg
from gpx_to_trip.types.stops import Mark
from gpx_to_trip.utils.clock import duration_text
from gpx_to_trip.utils.text import extend_distinct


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

    counted_ascent_m = ascent_within(legs, leg_times, counted_h)

    findings: list[Issue] = []
    budget_minutes = rest.rest_minutes_per_hour * counted_h
    budget_minutes += rest.rest_minutes_per_ascent_step * (counted_ascent_m / rest.ascent_step_m)

    marks = merge_marks(legs, leg_times, activity_h, counted_h, pacing, additions)
    if (
        pacing.break_every is None
        and budget_minutes > 0
        and counted_h > 0
        and not any("rest" in mark.purposes for mark in marks)
    ):
        # Shorter than an hour of counted riding, so no hour mark falls inside
        # it. The break is still owed; it goes in the middle.
        fold_or_place(marks, Mark(counted_h / 2.0, "rest", "effort", ["rest"]))

    # Food is its own rate over the same counted riding, owed beside the
    # breaks' budget, as rest is (A-12, D-14).
    food_floor = rest.food_minutes_per_hour * counted_h

    def stated(mark: Mark) -> bool:
        """A rider's stop whose length is the rider's or a source's (D-90)."""
        return (
            mark.addition is not None and additions[mark.addition].minutes_origin in STATED_ORIGINS
        )

    def unsized_meal(mark: Mark) -> bool:
        """A meal line the proposal left without a length, for the merge to size (D-90)."""
        if mark.addition is None:
            return False
        addition = additions[mark.addition]
        return addition.kind == "meal" and addition.minutes_origin == "effort"

    def keeps_length(mark: Mark) -> bool:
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
    sharers: list[Mark] = []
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

    def owed(mark: Mark, purposes: Sequence[str], exact: bool = False) -> float:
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

    def origin_of(mark: Mark, purposes: Sequence[str]) -> str:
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
        stop = rule_stop(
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
    state_criteria(stops, legs)

    merged = list(additions)
    rider_rest_part: dict[int, float] = {}
    absorbed = 0.0
    on_ride_indexes = set()
    for mark in marks:
        if mark.kind != "rider" or mark.addition is None:
            continue
        on_ride_indexes.add(mark.addition)
        addition = additions[mark.addition]
        folded = [p for p in mark.purposes[1:] if p in RULE_PURPOSES]
        # A meal line with no figure is sized here: the rider's meal length or
        # a share of the food owed (D-90).
        unsized = unsized_meal(mark)
        own = owed(mark, ["meal"]) if unsized else 0.0
        line = max(addition.minutes, own)
        held = owed(mark, folded) if folded else 0.0
        if not unsized and (not folded or held <= 0):
            merged[mark.addition] = replace(addition, purposes=extend_distinct([], mark.purposes))
            continue
        if folded and held > 0:
            absorbed += held
            derived_total += owed(mark, folded, exact=True)
        # A stop's own figure stands over every rule's, a rhythm's minutes and
        # the rider's meal length included; a line with no figure takes what
        # the marks it holds are owed (D-85, D-90).
        is_stated = addition.minutes_origin in STATED_ORIGINS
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
            purposes=extend_distinct([], mark.purposes),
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
    riding_text = duration_text(round(counted_h * 60))
    tail_text = duration_text(round(rest.unbroken_tail_h * 60))
    shortfall = budget_minutes - break_minutes
    if shortfall > max(0.5 * shared_rest + MARK_TOLERANCE_H, FLOOR_TOLD_PAST_MIN):
        total = round(budget_minutes)
        riding_part = round(rest.rest_minutes_per_hour * counted_h)
        found.append(
            Issue(
                code="stop_time_below_effort_floor",
                severity="warning",
                message=(
                    f"The breaks total {break_minutes:.0f} min. The model suggests about "
                    f"{total} for this day: {rest.rest_minutes_per_hour:g} min for each of "
                    f"the {riding_text} of riding it counts ({riding_part}), plus "
                    f"{rest.rest_minutes_per_ascent_step:g} min per "
                    f"{rest.ascent_step_m:g} m over {counted_ascent_m:.0f} m of climbing "
                    f"({total - riding_part}). It doesn't count the last {tail_text} of riding."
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
    if food_short > max(0.5 * shared_food + MARK_TOLERANCE_H, FLOOR_TOLD_PAST_MIN):
        found.append(
            Issue(
                code="food_time_below_model",
                severity="warning",
                message=(
                    f"The day's food stops total {food_minutes:.0f} min. For a day like this "
                    f"the model plans about {food_floor:.0f} min of food stops: "
                    f"{rest.food_minutes_per_hour:g} min for each of the {riding_text} of "
                    f"riding it counts, leaving out the last {tail_text}."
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
