"""The pacing records: ``DaySchedule``, one riding day's computed time budget.

Its violations are ``Issue``s, so a day over a limit reaches a caller in the
envelope's own vocabulary.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, replace
from datetime import time
from typing import Any, ClassVar, Literal

from gpx_to_trip.constants.pacing import (
    AREA_STRETCH_H,
    DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    DEFAULT_FOOD_MINUTES_PER_HOUR,
    DEFAULT_MEAL_INTERVAL_H,
    DEFAULT_REST_ASCENT_STEP_M,
    DEFAULT_REST_MINUTES_PER_ASCENT_STEP,
    DEFAULT_REST_MINUTES_PER_HOUR,
    PACING_PARAMETERS,
)
from gpx_to_trip.models.request import StopRhythm, TripDay
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.stops import StopAddition
from gpx_to_trip.utils.clock import add_hours_up, clock_text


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
    # The day's break and food minutes against what the effort model owes, met
    # or short (``types.stops.EffortModelMinutes``); None where the stop time was stated.
    effort_model_minutes: dict[str, Any] | None = None
    violations: list[Issue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """JSON-serialisable form, including the violations.

        The command line interface moves the violations into the response's
        issue list, so they do not appear twice there.
        """
        data = asdict(self)
        data["violations"] = [v.to_dict() for v in self.violations]
        return data


# Nothing is budgeted for the final hour of riding: a rider within an hour of
# the finish rides on. The climbing inside that hour is excluded with it, which
# is why this is applied along the track rather than to the day's totals.
_DEFAULT_UNBROKEN_TAIL_H = 1.0


@dataclass(frozen=True)
class SpeedModel:
    """Converts distance and ascent into an estimated riding time.

    Two models, and the caller chooses by what the rider said. The default
    reads distance and ascent against uncalibrated parameters (A-05). Where the
    rider states an average they ride at, that average **replaces** the model:
    the figure is theirs, over their own terrain, and it already contains
    whatever the climbing costs them. Calibrating the flat speed against the
    route's ascent instead was tried in both human-driven passes and produced
    figures a rider did not recognise -- and worse, it moves every stop, because
    a stop's position is a riding-time mark: pass 1's 20 km/h slid the meal mark
    from km 23.26 to km 27.08, out of the only restaurant cluster on the route.

    So a stated average is a different model rather than a tuned one, and a day
    says which of the two produced its figures.
    """

    flat_speed_kmh: float = DEFAULT_FLAT_SPEED_KMH
    ascent_penalty_h_per_1000m: float = DEFAULT_ASCENT_PENALTY_H_PER_1000M
    avg_speed_kmh: float | None = None
    name: str = "flat-speed-with-ascent-penalty"

    STATED_AVERAGE_NAME: ClassVar[str] = "stated-average-speed"

    def __post_init__(self) -> None:
        if self.flat_speed_kmh <= 0:
            raise ValueError("flat_speed_kmh must be greater than zero")
        if self.ascent_penalty_h_per_1000m < 0:
            raise ValueError("ascent_penalty_h_per_1000m must not be negative")
        if self.avg_speed_kmh is not None and self.avg_speed_kmh <= 0:
            raise ValueError("avg_speed_kmh must be greater than zero")

    @property
    def model_name(self) -> str:
        """Which of the two models this is, named the same way everywhere."""
        return self.STATED_AVERAGE_NAME if self.avg_speed_kmh is not None else self.name

    @property
    def detour_speed_kmh(self) -> float:
        """The speed a stop's detour is timed at: the rider's own, else the flat speed (D-86)."""
        return self.avg_speed_kmh or self.flat_speed_kmh

    def riding_time_h(self, distance_km: float, ascent_m: float | None) -> float:
        """Estimated riding time in hours, excluding stops and buffer."""
        if distance_km < 0:
            raise ValueError("distance_km must not be negative")
        if self.avg_speed_kmh is not None:
            # The rider's own average over their own terrain. Adding a climbing
            # penalty on top would charge them twice for the same hills.
            return distance_km / self.avg_speed_kmh
        hours = distance_km / self.flat_speed_kmh
        if ascent_m:
            hours += (ascent_m / 1000.0) * self.ascent_penalty_h_per_1000m
        return hours

    def assumptions(self) -> dict[str, Any]:
        """The parameters behind an estimate, for inclusion in output."""
        if self.avg_speed_kmh is not None:
            return {
                "model": self.model_name,
                "avg_speed_kmh": self.avg_speed_kmh,
                "basis": (
                    "Estimated from distance at the average speed the rider stated. The "
                    "climbing carries no penalty on top of it: a rider's own average over "
                    "their own terrain already contains it, and charging the ascent again "
                    "would count the same hills twice. Not calibrated against this route."
                ),
            }
        return {
            "model": self.model_name,
            "flat_speed_kmh": self.flat_speed_kmh,
            "ascent_penalty_h_per_1000m": self.ascent_penalty_h_per_1000m,
            "basis": (
                "Estimated from distance and ascent. Track point timestamps were not "
                "used and may be absent. Not calibrated against this rider."
            ),
        }


@dataclass(frozen=True)
class RestModel:
    """Turns a day's riding into rest and meal stops.

    Every parameter is a starting figure. None of them is calibrated against a
    rider, a bike, or a surface, and the model reports them with every result
    for the same reason :class:`SpeedModel` does.

    Two rates over the same counted riding (A-12): the breaks' budget, and the
    food the day owes (``food_minutes_per_hour``), each a floor read on the
    day's totals (D-14) and each a figure the rider may state (D-54).
    ``meal_interval_h`` spaces the effort model's meals; a rider's meal
    rhythm replaces it, as a break rhythm replaces the hourly marks (D-81).
    """

    rest_minutes_per_hour: float = DEFAULT_REST_MINUTES_PER_HOUR
    rest_minutes_per_ascent_step: float = DEFAULT_REST_MINUTES_PER_ASCENT_STEP
    ascent_step_m: float = DEFAULT_REST_ASCENT_STEP_M
    unbroken_tail_h: float = _DEFAULT_UNBROKEN_TAIL_H
    meal_interval_h: float = DEFAULT_MEAL_INTERVAL_H
    food_minutes_per_hour: float = DEFAULT_FOOD_MINUTES_PER_HOUR
    name: str = "hourly-rest-with-ascent-surcharge"

    def __post_init__(self) -> None:
        for field_name in (
            "rest_minutes_per_hour",
            "rest_minutes_per_ascent_step",
            "unbroken_tail_h",
            "food_minutes_per_hour",
        ):
            if getattr(self, field_name) < 0:
                raise ValueError(f"{field_name} must not be negative")
        if self.ascent_step_m <= 0:
            raise ValueError("ascent_step_m must be greater than zero")
        if self.meal_interval_h <= 0:
            raise ValueError("meal_interval_h must be greater than zero")

    def assumptions(self) -> dict[str, Any]:
        """The parameters behind a derived stop budget."""
        return {
            "model": self.name,
            "rest_minutes_per_hour": self.rest_minutes_per_hour,
            "rest_minutes_per_ascent_step": self.rest_minutes_per_ascent_step,
            "ascent_step_m": self.ascent_step_m,
            "unbroken_tail_h": self.unbroken_tail_h,
            "meal_interval_h": self.meal_interval_h,
            "food_minutes_per_hour": self.food_minutes_per_hour,
            "basis": (
                "Derived from riding time and climbing, both themselves estimated. The "
                "budget is the breaks'; food is its own rate over the same riding, shared "
                "between the day's meals, a meal whose length the rider gave keeping it. "
                "The final hour of riding and the climbing inside it carry no stop. These "
                "parameters are a starting rule, not calibrated against this rider, and no "
                "stop is placed at a real place: discovery and research do that."
            ),
        }


# ``assumed`` is a buffer the request holds as the planner's own figure (D-74).
PacingSource = Literal["request", "assumed", "flag", "default"]


@dataclass(frozen=True)
class TripPacing:
    """How this trip's time is paced, and where each figure came from.

    The closest existing types are :class:`SpeedModel` and :class:`RestModel`,
    and neither can hold the invariant this one exists for: **one pacing per
    trip, every parameter saying whether the rider stated it, the planner
    assumed it, a call's flag overrode it, or it is the project's default.**
    Built separately, a speed model and a rest model are two values a caller
    can take from different places, and neither says why it holds the figures it does -- so a day paced
    at the rider's stated average and a re-evaluation at the default would both
    look like a day.

    Trip-scoped, not rider-scoped: the same rider paces a loaded tour
    differently from a day ride, and nothing persists across trips.
    """

    speed: SpeedModel = field(default_factory=SpeedModel)
    rest: RestModel = field(default_factory=RestModel)
    buffer_h: float = DEFAULT_BUFFER_H
    sources: Mapping[str, PacingSource] = field(default_factory=dict)
    # A figure the request stated that a flag replaced, by parameter. Kept so
    # the call can say it ran at a pace other than the rider's.
    overridden: Mapping[str, float] = field(default_factory=dict)
    # The days whose own buffer the request holds as the planner's; any other
    # day's own buffer is the rider's.
    assumed_buffer_days: frozenset[int] = frozenset()
    # The rider's own rhythms (D-81): a break rhythm places the
    # breaks in place of the effort model's hourly marks, a meal rhythm the
    # meals in place of its two-hourly ones, and a resupply rhythm
    # with minutes places resupply stops. Carried here, not beside the pacing,
    # so every caller that derives a day's stops -- the split, the adjustment
    # replaying a proposal, the validation -- places by the same rhythm.
    break_every: StopRhythm | None = None
    meal_every: StopRhythm | None = None
    resupply_every: StopRhythm | None = None

    NAME: ClassVar[str] = "trip-pacing"

    def __post_init__(self) -> None:
        if self.buffer_h < 0:
            raise ValueError("buffer_h must not be negative")
        unknown = set(self.sources) - set(PACING_PARAMETERS)
        if unknown:
            raise ValueError(f"No such pacing parameter: {', '.join(sorted(unknown))}")

    @property
    def merge_window_km(self) -> float:
        """``AREA_STRETCH_H`` of riding at the detour speed: the merge of marks' window (A-18, D-85)."""
        return AREA_STRETCH_H * self.speed.detour_speed_kmh

    def on_day(self, day: TripDay) -> TripPacing:
        """This pacing on ``day``: the buffer the request holds for that day, else the trip's (D-105)."""
        own = day.own.limits.buffer_minutes
        if own is None:
            return self
        source: PacingSource = "assumed" if day.day in self.assumed_buffer_days else "request"
        sources = {**self.sources, "buffer_h": source}
        return replace(self, buffer_h=own / 60.0, sources=sources)

    def source(self, parameter: str) -> PacingSource:
        """Where ``parameter`` came from; unrecorded means the project's default."""
        return self.sources.get(parameter, "default")

    def assumptions(self) -> dict[str, Any]:
        """The record a day carries in place of the two model records."""
        record: dict[str, Any] = {
            "model": self.NAME,
            "speed": self.speed.assumptions(),
            "rest": self.rest.assumptions(),
            "buffer_h": self.buffer_h,
            "sources": {parameter: self.source(parameter) for parameter in PACING_PARAMETERS},
            "basis": (
                "One pacing for the trip. Each parameter says whether the rider stated it in "
                "the request, the call's own flag set it, or it is the project's default."
            ),
        }
        if self.assumed_buffer_days or "assumed" in self.sources.values():
            record["basis"] += " An assumed buffer is the planner's, its reason in the request."
        if self.assumed_buffer_days:
            record["assumed_buffer_days"] = sorted(self.assumed_buffer_days)
        if self.overridden:
            record["overridden"] = dict(self.overridden)
        for name in ("break_every", "meal_every", "resupply_every"):
            rhythm = getattr(self, name)
            if rhythm is not None:
                record[name] = rhythm.model_dump(mode="json", exclude_none=True)
        return record

    @classmethod
    def from_assumptions(cls, recorded: Any) -> TripPacing | None:
        """The pacing a day recorded, or None where it recorded none.

        Read back by whatever must re-derive a day's figures -- a stop moved, a
        limit rechecked -- so it uses the pacing that produced them rather than
        one decided again. A record this cannot read is None, not a default:
        the caller then says which pacing it used instead.
        """
        if not isinstance(recorded, Mapping) or recorded.get("model") != cls.NAME:
            return None
        speed = recorded.get("speed") or {}
        rest = recorded.get("rest") or {}
        try:
            if speed.get("model") == SpeedModel.STATED_AVERAGE_NAME:
                speed_model = SpeedModel(avg_speed_kmh=float(speed["avg_speed_kmh"]))
            else:
                speed_model = SpeedModel(
                    flat_speed_kmh=float(speed["flat_speed_kmh"]),
                    ascent_penalty_h_per_1000m=float(speed["ascent_penalty_h_per_1000m"]),
                )
            # Only what is not the default, which is how a pacing holds them:
            # an unrecorded parameter already reads as the default.
            sources = {
                name: value
                for name, value in (recorded.get("sources") or {}).items()
                if name in PACING_PARAMETERS and value in ("request", "assumed", "flag")
            }
            # A record before the food rate (0.36.0) has none and a meal length
            # instead, which no rule reads now: A-12's rate stands for it.
            rest_model = RestModel(
                **{
                    name: float(rest[name])
                    for name in (
                        "rest_minutes_per_hour",
                        "rest_minutes_per_ascent_step",
                        "ascent_step_m",
                        "unbroken_tail_h",
                        "meal_interval_h",
                    )
                },
                food_minutes_per_hour=float(
                    rest.get("food_minutes_per_hour", DEFAULT_FOOD_MINUTES_PER_HOUR)
                ),
            )
            return cls(
                speed=speed_model,
                rest=rest_model,
                buffer_h=float(recorded["buffer_h"]),
                sources=sources,
                overridden=dict(recorded.get("overridden") or {}),
                assumed_buffer_days=frozenset(recorded.get("assumed_buffer_days") or ()),
                break_every=_recorded_rhythm(recorded.get("break_every")),
                meal_every=_recorded_rhythm(recorded.get("meal_every")),
                resupply_every=_recorded_rhythm(recorded.get("resupply_every")),
            )
        except (KeyError, TypeError, ValueError):
            return None


def _recorded_rhythm(recorded: Any) -> StopRhythm | None:
    """A rhythm a pacing recorded; None where the request stated none."""
    return None if recorded is None else StopRhythm.model_validate(recorded)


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
        when the after-ride activities are (D-39). Each is rounded up to the
        minute, as the day's end is checked against a finish (D-74).
        """
        riding_start, _ = add_hours_up(start_time, self.before_ride_minutes / 60.0)
        finish, finish_offset = add_hours_up(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h
        )
        arrival, arrival_offset = add_hours_up(
            start_time, self.before_ride_minutes / 60.0 + self.riding_day_h - self.buffer_h
        )
        day_end, day_end_offset = add_hours_up(start_time, self.total_h)
        return {
            "start_time": clock_text(start_time),
            "riding_start_time": clock_text(riding_start),
            "finish_time": clock_text(finish),
            "finish_date_offset_days": finish_offset,
            "day_end_time": clock_text(day_end),
            "day_end_date_offset_days": day_end_offset,
            "end_arrival": clock_text(arrival),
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
