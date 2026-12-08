"""How one trip's time is paced: riding speed, rest, and the buffer.

Every pacing assumption lives here -- the speed model (A-05, A-05a), the rest
rule (A-12) and the buffer -- so a tool that turns distance into time reads one
value rather than three arguments it could assemble differently. Nothing here
calculates a day: ``day_load`` does, given a :class:`TripPacing`.

The example tracks carry no point timestamps, so riding time cannot be measured
from a track and is always modelled. Each model therefore reports its
parameters alongside every result: an estimated riding time is never a bare
number whose origin is unclear.

``trip_pacing(request, **flags)`` builds a ``TripPacing``: a figure the rider
stated in ``request.rider`` overrides the default, a flag overrides both, every
parameter records which of the three it is (``sources``), and a stated figure a
flag replaced is kept in ``overridden``. The stage proposal and the plan
record it whole, once per trip, as ``pacing``, and
``TripPacing.from_assumptions`` reads it back -- ``None`` for a record it
cannot read, never a default -- so a day is rechecked and adjusted by the
figures that built it.

``SpeedModel`` holds two models and ``model_name`` says which ran. With
``avg_speed_kmh`` set, a speed the rider stated, riding time is the distance at
that average and the ascent carries no penalty, because a rider's own average
over their own terrain contains it (A-05a); its ``assumptions()`` then carry
that speed and not the two parameters, so one model's figures cannot be read as
the other's. Under either model an ascent nobody gave is flat (D-09).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar, Literal

from gpx_to_trip.models.request import RouteInterval, StopRhythm, TripRequest

# A moderately loaded touring cyclist on mixed surfaces.
DEFAULT_FLAT_SPEED_KMH = 16.0


def interval_km(
    every: RouteInterval | None, speed_kmh: float | None
) -> tuple[float | None, float | None]:
    """An interval as a distance, and the speed minutes were turned at.

    Minutes are turned at the rider's own average speed where they gave one,
    else the project's flat speed: a figure for spacing stretches, not a
    schedule, and the caller records which speed it took.
    """
    if every is None:
        return None, None
    if every.km is not None:
        return every.km, None
    speed = speed_kmh or DEFAULT_FLAT_SPEED_KMH
    return round(speed * (every.minutes or 0) / 60.0, 3), speed


# Extra riding time per 1000 m of ascent. A starting figure to be calibrated
# against real rides, not a measured constant.
DEFAULT_ASCENT_PENALTY_H_PER_1000M = 1.0

# Unallocated time held back for navigation errors, mechanicals, and delays.
DEFAULT_BUFFER_H = 0.75

# The initial rest rule, in the same class as the speed model above: a starting
# figure to be calibrated against real rides, not a measured constant. Ten
# minutes off the bike for every hour ridden, and five more for every 200 m
# climbed, because a climb costs more than the time it adds.
DEFAULT_REST_MINUTES_PER_HOUR = 10.0
DEFAULT_REST_MINUTES_PER_ASCENT_STEP = 5.0
DEFAULT_REST_ASCENT_STEP_M = 200.0

# Nothing is budgeted for the final hour of riding: a rider within an hour of
# the finish rides on. The climbing inside that hour is excluded with it, which
# is why this is applied along the track rather than to the day's totals.
DEFAULT_UNBROKEN_TAIL_H = 1.0

# A meal at every second hour of riding, beside the breaks' budget rather than
# out of it (A-12). Food is a rate, as rest is: 30 minutes per two hours of
# riding counted is 15 per hour, owed over the day and shared between its meals.
# A rider's meal rhythm spaces the meals and leaves the rate alone (A-12).
DEFAULT_MEAL_INTERVAL_H = 2.0
DEFAULT_MEAL_MINUTES = 30.0
DEFAULT_FOOD_MINUTES_PER_HOUR = DEFAULT_MEAL_MINUTES / DEFAULT_MEAL_INTERVAL_H

# How far apart in riding time two marks may fall and still be one stop: a
# lower mark inside it folds into the higher one (D-85), and an
# area break offers what lies inside it either side of its mark (A-18).
AREA_STRETCH_H = 0.25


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
    unbroken_tail_h: float = DEFAULT_UNBROKEN_TAIL_H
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


PacingSource = Literal["request", "flag", "default"]

# The parameters a pacing records the origin of. Each figure of the rest rule a
# rider can state has its own entry; the rest of the rule is one entry rather
# than several that can only say "default".
PACING_PARAMETERS: tuple[str, ...] = (
    "avg_speed_kmh",
    "flat_speed_kmh",
    "ascent_penalty_h_per_1000m",
    "buffer_h",
    "rest_minutes_per_hour",
    "rest_minutes_per_climb_step",
    "food_minutes_per_hour",
    "rest",
    "break_every",
    "meal_every",
    "resupply_every",
)


@dataclass(frozen=True)
class TripPacing:
    """How this trip's time is paced, and where each figure came from.

    The closest existing types are :class:`SpeedModel` and :class:`RestModel`,
    and neither can hold the invariant this one exists for: **one pacing per
    trip, every parameter saying whether the rider stated it, a call's flag
    overrode it, or it is the project's default.** Built separately, a speed
    model and a rest model are two values a caller can take from different
    places, and neither says why it holds the figures it does -- so a day paced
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
                if name in PACING_PARAMETERS and value in ("request", "flag")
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
                break_every=_recorded_rhythm(recorded.get("break_every")),
                meal_every=_recorded_rhythm(recorded.get("meal_every")),
                resupply_every=_recorded_rhythm(recorded.get("resupply_every")),
            )
        except (KeyError, TypeError, ValueError):
            return None


def trip_pacing(
    request: TripRequest | None,
    *,
    avg_speed_kmh: float | None = None,
    flat_speed_kmh: float | None = None,
    ascent_penalty_h_per_1000m: float | None = None,
    buffer_minutes: float | None = None,
) -> TripPacing:
    """This trip's pacing: the request's figures, a call's flags, the defaults.

    A value the rider stated in ``request.rider`` overrides the project's
    default (D-54), and a flag overrides both -- it stays an override, and a
    stated figure it replaced is kept in ``overridden`` so the call can say so.
    ``request`` of None is a trip with no saved request: every figure is then
    a flag's or the default, and says which.
    """
    sources: dict[str, PacingSource] = {}
    overridden: dict[str, float] = {}

    stated_avg = request.rider.avg_speed_kmh if request is not None else None
    average = stated_avg
    if avg_speed_kmh is not None:
        sources["avg_speed_kmh"] = "flag"
        if stated_avg is not None and stated_avg != avg_speed_kmh:
            overridden["avg_speed_kmh"] = stated_avg
        average = avg_speed_kmh
    elif stated_avg is not None:
        sources["avg_speed_kmh"] = "request"

    stated_rest = request.rider.rest_minutes_per_hour if request is not None else None
    if stated_rest is not None:
        sources["rest_minutes_per_hour"] = "request"
    stated_climb = request.rider.rest_minutes_per_climb_step if request is not None else None
    if stated_climb is not None:
        sources["rest_minutes_per_climb_step"] = "request"
    stated_food = request.rider.food_minutes_per_hour if request is not None else None
    if stated_food is not None:
        sources["food_minutes_per_hour"] = "request"

    if flat_speed_kmh is not None:
        sources["flat_speed_kmh"] = "flag"
    if ascent_penalty_h_per_1000m is not None:
        sources["ascent_penalty_h_per_1000m"] = "flag"
    # A buffer the rider stated is theirs (D-74); a flag replacing it is kept
    # in overridden, though propose-stages refuses the flag where it is set.
    # Both are minutes, as the rider says them; the pacing holds hours.
    stated_buffer = request.limits.buffer_minutes if request is not None else None
    if buffer_minutes is not None:
        sources["buffer_h"] = "flag"
        if stated_buffer is not None and stated_buffer != buffer_minutes:
            overridden["buffer_h"] = stated_buffer / 60.0
    elif stated_buffer is not None:
        sources["buffer_h"] = "request"
        buffer_minutes = stated_buffer
    preferences = request.preferences if request is not None else None
    break_every = preferences.break_every if preferences is not None else None
    meal_every = preferences.meal_every if preferences is not None else None
    resupply_every = preferences.resupply_every if preferences is not None else None
    if break_every is not None:
        sources["break_every"] = "request"
    if meal_every is not None:
        sources["meal_every"] = "request"
    if resupply_every is not None:
        sources["resupply_every"] = "request"

    return TripPacing(
        speed=SpeedModel(
            flat_speed_kmh=DEFAULT_FLAT_SPEED_KMH if flat_speed_kmh is None else flat_speed_kmh,
            ascent_penalty_h_per_1000m=(
                DEFAULT_ASCENT_PENALTY_H_PER_1000M
                if ascent_penalty_h_per_1000m is None
                else ascent_penalty_h_per_1000m
            ),
            avg_speed_kmh=average,
        ),
        rest=_rest_model(stated_rest, stated_climb, stated_food),
        buffer_h=DEFAULT_BUFFER_H if buffer_minutes is None else buffer_minutes / 60.0,
        sources=sources,
        overridden=overridden,
        break_every=break_every,
        meal_every=meal_every,
        resupply_every=resupply_every,
    )


def _rest_model(
    per_hour: float | None, per_climb_step: float | None, food_per_hour: float | None = None
) -> RestModel:
    """A-12's rest model with the figures the rider stated in place of its own.

    Each figure the rider left unstated stays A-12's (A-12); which were
    stated is the pacing's ``sources``, so the name says only that the rider
    tuned it.
    """
    if per_hour is None and per_climb_step is None and food_per_hour is None:
        return RestModel()
    stated: dict[str, float] = {}
    if food_per_hour is not None:
        stated["food_minutes_per_hour"] = food_per_hour
    if per_hour is not None:
        stated["rest_minutes_per_hour"] = per_hour
    if per_climb_step is not None:
        stated["rest_minutes_per_ascent_step"] = per_climb_step
    return RestModel(**stated, name="rider-tuned-rest")


def _recorded_rhythm(recorded: Any) -> StopRhythm | None:
    """A rhythm a pacing recorded; None where the request stated none."""
    return None if recorded is None else StopRhythm.model_validate(recorded)
