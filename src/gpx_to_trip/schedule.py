"""Daily schedule calculations.

How the trip's time is paced -- the speed model, the rest rule, the buffer -- is
``pacing``'s; this module turns a :class:`~gpx_to_trip.pacing.TripPacing` and a
day's distance and climbing into a time budget, and checks it against limits.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import time
from typing import Any

from .clock import add_hours, finish_window_h
from .models import DailyLimits
from .pacing import TripPacing
from .result import Issue

# How close to the ride's own end a stop may sit and still break up riding.
# The boundary is whether any riding follows, not a distance; this is the
# metre-level slack that makes the question answerable from a plan's own
# figures, since day boundaries snap to recorded track points (D-07).
OFF_RIDE_TOLERANCE_KM = 0.1

# Two time marks are the same mark within this tolerance, in hours.
_MARK_TOLERANCE_H = 1e-9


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

    ``total_minutes`` is the whole budget the rule produced. ``meal_minutes``
    and ``rest_minutes`` are the two parts it was split into, and they sum to
    it: a meal is time off the bike like any other break, so it comes out of
    the budget rather than being added after it.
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
    assumptions: dict[str, Any]
    findings: list[Issue] = field(default_factory=list)
    # Minutes of the rule's breaks a rider's own longer stop took the place of
    # (D-63). The budget the day carries is what its stops still take, so
    # total = derived + rounding - absorbed.
    absorbed_minutes: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["findings"] = [finding.to_dict() for finding in self.findings]
        return data


def derive_stop_plan(
    legs: Sequence[Leg],
    pacing: TripPacing | None = None,
) -> StopPlan:
    """Place rest and meal stops along a day, and budget their time.

    Ten minutes per hour ridden plus five per 200 m climbed, both measured over
    everything but the final hour of riding. That is the day's whole stop
    budget. A stop falls at each hour mark, and the one at every second hour is
    the meal: eating is resting, so the meal takes its share of the budget
    rather than adding to it. A meal takes between the floor and the ceiling the
    rest model sets; its share is reserved first, and what remains spreads
    evenly over the other breaks — so a day with a lot of climbing takes longer
    breaks rather than more of them. A budget that cannot give every meal stop
    its floor keeps fewer meal stops instead of shortening them past it, and the
    marks it gives up become ordinary breaks.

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

    meal_marks = _meal_marks(counted_h, rest.meal_interval_h)
    rest_marks = _rest_marks(counted_h, meal_marks)
    if not meal_marks and not rest_marks and budget_minutes > 0 and counted_h > 0:
        # Shorter than an hour of counted riding, so no hour mark falls inside
        # it. The break is still owed; it goes in the middle.
        rest_marks = [counted_h / 2.0]

    # The meal is served out of the budget first, and never more than there is.
    # A budget too small to give every meal its floor keeps fewer meal stops,
    # earliest first: a stop too short to eat at is not a meal, and a rider is
    # better served by one proper meal than by two inadequate ones.
    meal_marks, rest_marks = _afford_meals(
        meal_marks, rest_marks, budget_minutes, rest.min_meal_minutes
    )

    per_meal = min(rest.meal_minutes, budget_minutes / len(meal_marks)) if meal_marks else 0.0
    meal_total = per_meal * len(meal_marks)
    rest_total = budget_minutes - meal_total
    per_rest = rest_total / len(rest_marks) if rest_marks else 0.0

    # Rounded to the minute, because the unrounded figure reads as advice. A
    # break of 13.785585942258145 minutes is a remainder -- a budget divided
    # between the breaks that share it -- and the precision asserts a care
    # about the length that nothing in the rule has.
    unrounded_rest, unrounded_meal = per_rest, per_meal
    per_rest = round(per_rest)
    per_meal = round(per_meal)
    if per_rest <= 0 < unrounded_rest and rest_marks:
        findings.append(
            Issue(
                code="rest_stops_rounded_away",
                severity="warning",
                message=(
                    f"Each of this day's {len(rest_marks)} break(s) came to "
                    f"{unrounded_rest:.2f} minutes, which rounds to none at all, so the day "
                    "carries no rest stop. The budget is too small to divide this many ways, "
                    "not zero."
                ),
                detail={"marks": len(rest_marks), "minutes_each": unrounded_rest},
            )
        )
    if per_meal <= 0 < unrounded_meal and meal_marks:
        findings.append(
            Issue(
                code="meal_stops_rounded_away",
                severity="warning",
                message=(
                    f"Each of this day's {len(meal_marks)} meal(s) came to "
                    f"{unrounded_meal:.2f} minutes, which rounds to none at all."
                ),
                detail={"marks": len(meal_marks), "minutes_each": unrounded_meal},
            )
        )

    stops = [
        _stop_at(
            mark,
            legs,
            leg_times,
            kind="rest",
            name="Rest stop",
            duration_min=per_rest,
            note=(
                f"Its {per_rest:.0f} minutes is this day's "
                f"{per_rest * len(rest_marks):.0f}-minute rest budget divided between "
                f"{len(rest_marks)} break(s) and rounded to the minute: a share of a "
                "budget, not a recommended length for a break here. "
                "Derived from the stop rule, not from a place. Nothing has been looked up "
                "here yet; resolve it against discovered places, or find somewhere to "
                "stop before relying on it."
            ),
            interval_h=rest.meal_interval_h,
        )
        for mark in rest_marks
        # A mark the budget cannot pay for is not a stop. It would read as a
        # break of no length, which is not a break.
        if per_rest > 0
    ] + [
        _stop_at(
            mark,
            legs,
            leg_times,
            kind="meal",
            name="Meal stop",
            duration_min=per_meal,
            note=(
                f"Its {per_meal:.0f} minutes is "
                + (
                    f"the meal ceiling of {rest.meal_minutes:.0f}"
                    if per_meal >= rest.meal_minutes
                    else f"this day's budget divided between {len(meal_marks)} meal(s), "
                    "rounded to the minute"
                )
                + ", taken out of the same stop budget as the other breaks rather than "
                "added to it. Derived from the meal interval, not from a place: no food "
                "source was looked up here, and none is known to exist."
            ),
            interval_h=rest.meal_interval_h,
        )
        for mark in meal_marks
        if per_meal > 0
    ]
    stops.sort(key=lambda stop: stop["after_h"])
    _state_criteria(stops, legs)

    # The day's figures are what the stops add up to, not what the rule
    # produced before rounding. Two figures that differ by seconds would put a
    # day's own stop time at odds with the breaks inside it, and every check
    # recomputes the budget from the stops (hard_limits_respected).
    rest_total = sum(stop["duration_min"] for stop in stops if stop["kind"] == "rest")
    meal_total = sum(stop["duration_min"] for stop in stops if stop["kind"] == "meal")

    return StopPlan(
        rest_minutes=rest_total,
        meal_minutes=meal_total,
        total_minutes=rest_total + meal_total,
        derived_total_minutes=budget_minutes,
        rounding_min=(rest_total + meal_total) - budget_minutes,
        stops=stops,
        activity_h=activity_h,
        counted_h=counted_h,
        counted_ascent_m=counted_ascent_m if ascent_measured else None,
        assumptions=rest.assumptions(),
        findings=findings,
    )


# The kinds of stop a rider can name that are a meal. Only one of these takes
# the place of a meal break: a visit is not a meal (D-63).
MEAL_STOP_KINDS = frozenset({"meal", "food"})


def absorb_breaks(
    plan: StopPlan,
    additions: Sequence[StopAddition],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    stretch_h: float,
) -> StopPlan:
    """Drop each rule break a rider's own longer stop takes the place of (D-63).

    ``additions`` are the day's decided stops (D-38); one with no position or
    no minutes takes no break's place, since nobody said it is a break.

    A rest break goes where a rider stop at least as long sits within
    ``stretch_h`` of riding time of the break's mark, so the rider is not sent
    to stop again a few hundred metres on. A meal break goes to a rider meal at
    least as long anywhere in the day, because the rider eats once whenever
    they chose to; a visit is not a meal. Meal breaks are matched first, so a
    rider meal is not spent on a rest break beside it. A rider stop takes at
    most one break, the nearest. The break's minutes leave the day's budget --
    the rider's stop already holds them -- and each absorption is reported.
    """
    rider_stops = [a for a in additions if a.at_km is not None and a.minutes > 0]
    if not rider_stops or not plan.stops:
        return plan
    marks = [(riding_h_at_km(stop.at_km, legs, leg_times), stop) for stop in rider_stops]
    kept: list[dict[str, Any]] = list(plan.stops)
    findings = list(plan.findings)
    absorbed = 0.0
    used: set[int] = set()
    order = sorted(
        enumerate(plan.stops), key=lambda pair: (pair[1]["kind"] != "meal", pair[1]["after_h"])
    )
    for index, rule_stop in order:
        best: tuple[float, int, StopAddition] | None = None
        for rider_index, (rider_h, rider_stop) in enumerate(marks):
            if rider_h is None or rider_index in used:
                continue
            if rule_stop["kind"] == "meal" and rider_stop.kind not in MEAL_STOP_KINDS:
                continue
            if rider_stop.minutes < rule_stop["duration_min"]:
                continue
            gap = abs(rider_h - rule_stop["after_h"])
            in_reach = rule_stop["kind"] == "meal" or gap <= stretch_h + _MARK_TOLERANCE_H
            if in_reach and (best is None or gap < best[0]):
                best = (gap, rider_index, rider_stop)
        if best is None:
            continue
        _, rider_index, rider_stop = best
        used.add(rider_index)
        kept.remove(plan.stops[index])
        absorbed += rule_stop["duration_min"]
        findings.append(
            Issue(
                code="break_absorbed_by_rider_stop",
                severity="info",
                message=(
                    f"The {rule_stop['duration_min']:.0f}-minute {rule_stop['kind']} break at "
                    f"km {rule_stop['at_km']:.2f} is taken by the rider's "
                    f"{rider_stop.minutes:.0f} minutes at {rider_stop.name} "
                    f"(km {rider_stop.at_km:.2f}), so the day holds the rider's stop once "
                    "rather than both."
                ),
                detail={
                    "break_kind": rule_stop["kind"],
                    "break_at_km": rule_stop["at_km"],
                    "break_minutes": rule_stop["duration_min"],
                    "rider_stop": rider_stop.name,
                    "rider_stop_at_km": rider_stop.at_km,
                    "rider_stop_minutes": rider_stop.minutes,
                },
            )
        )
    if not absorbed:
        return plan
    rest_total = sum(stop["duration_min"] for stop in kept if stop["kind"] == "rest")
    meal_total = sum(stop["duration_min"] for stop in kept if stop["kind"] == "meal")
    return replace(
        plan,
        stops=kept,
        rest_minutes=rest_total,
        meal_minutes=meal_total,
        total_minutes=rest_total + meal_total,
        absorbed_minutes=absorbed,
        findings=findings,
    )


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


def _afford_meals(
    meal_marks: list[float],
    rest_marks: list[float],
    budget_minutes: float,
    min_meal_minutes: float,
) -> tuple[list[float], list[float]]:
    """Keep only the meal stops the budget can give their floor.

    A dropped meal mark does not vanish: the rider still passes that point, so
    it becomes an ordinary break and takes its share of what is left.
    """
    kept = list(meal_marks)
    while kept and budget_minutes < min_meal_minutes * len(kept):
        rest_marks = sorted([*rest_marks, kept.pop()])
    return kept, rest_marks


def _meal_marks(counted_h: float, interval_h: float) -> list[float]:
    """Riding-time marks where a meal stop falls."""
    marks: list[float] = []
    mark = interval_h
    while mark <= counted_h + _MARK_TOLERANCE_H:
        marks.append(mark)
        mark += interval_h
    return marks


def _rest_marks(counted_h: float, meal_marks: Sequence[float]) -> list[float]:
    """Hourly marks that are not already a meal stop."""
    marks: list[float] = []
    hour = 1.0
    while hour <= counted_h + _MARK_TOLERANCE_H:
        if not any(abs(hour - meal) <= _MARK_TOLERANCE_H for meal in meal_marks):
            marks.append(hour)
        hour += 1.0
    return marks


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
    reader cannot tell that from the stop. On the slice-4 route a break landed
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
    # stop takes the place of a meal break (D-63). None reads as no meal.
    kind: str | None = None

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
            "absorbed_minutes": stop_plan.absorbed_minutes,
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
    runs it for every candidate day without either (slice 7e task 8). The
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

        Three times from one start: what is done first pushes the ride back,
        the riding day ends when the riding and its breaks are done, and the
        rider is free when the after-ride activities are (D-39).
        """
        riding_start, _ = add_hours(start_time, self.before_ride_minutes / 60.0)
        finish, finish_offset = add_hours(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h
        )
        day_end, day_end_offset = add_hours(start_time, self.total_h)
        return {
            "start_time": start_time.isoformat(timespec="minutes"),
            "riding_start_time": riding_start.isoformat(timespec="minutes"),
            "finish_time": finish.isoformat(timespec="minutes"),
            "finish_date_offset_days": finish_offset,
            "day_end_time": day_end.isoformat(timespec="minutes"),
            "day_end_date_offset_days": day_end_offset,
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
) -> DayLoad:
    """One day's riding, stops, buffer and limit verdict (D-38, D-39).

    The stop time is one budget plus the additions beside it: the stop plan's
    where one is given, ``stop_minutes`` otherwise. An addition with no riding
    on one side of it is time off the bike at that end of the day, outside the
    riding day a duration limit bounds; without the ride's bounds it cannot be
    placed and stays in the budget, reported as unplaced.
    """
    if distance_km < 0:
        raise ValueError("distance_km must not be negative")
    if stop_minutes < 0:
        raise ValueError("stop_minutes must not be negative")

    pacing = pacing or TripPacing()
    limits = limits or DailyLimits()

    riding_h = pacing.speed.riding_time_h(distance_km, ascent_m)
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
