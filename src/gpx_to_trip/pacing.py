"""How one trip's time is paced: riding speed, rest, and the buffer.

Every pacing assumption lives here -- the speed model (A-05, A-05a), the rest
rule (A-12) and the buffer -- so a tool that turns distance into time reads one
value rather than three arguments it could assemble differently. Nothing here
calculates a day: ``day.load`` does, given a :class:`TripPacing`.

The example tracks carry no point timestamps, so riding time cannot be measured
from a track and is always modelled. Each model therefore reports its
parameters alongside every result: an estimated riding time is never a bare
number whose origin is unclear.

``trip_pacing(request, **flags)`` builds a ``TripPacing``: a figure the rider
stated in ``request.rider`` overrides the default, a flag overrides both, every
parameter records which of the three it is (``sources``), a buffer the planner
assumed in the request apart from one the rider stated, and a stated figure a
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

from collections.abc import Collection

from gpx_to_trip.constants.pacing import (
    DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
)
from gpx_to_trip.models.request import RouteInterval, TripRequest
from gpx_to_trip.models.request_record import DAY_TERMS
from gpx_to_trip.types.pacing import PacingSource, RestModel, SpeedModel, TripPacing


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


def trip_pacing(
    request: TripRequest | None,
    *,
    avg_speed_kmh: float | None = None,
    flat_speed_kmh: float | None = None,
    ascent_penalty_h_per_1000m: float | None = None,
    assumed: Collection[str] = (),
) -> TripPacing:
    """This trip's pacing: the request's figures, a call's flags, the defaults.

    A value the rider stated in ``request.rider`` overrides the project's
    default (D-54), and a flag overrides both -- it stays an override, and a
    stated figure it replaced is kept in ``overridden`` so the call can say so.
    ``request`` of None is a trip with no saved request: every figure is then
    a flag's or the default, and says which. The buffer has no flag: it is the
    request's, the rider's or, where ``assumed`` holds its path (the record's
    ``assumed_values``), the planner's, and it is labelled as that (D-74).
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
    # Minutes, as the rider says them; the pacing holds hours.
    buffer_minutes = request.limits.buffer_minutes if request is not None else None
    if buffer_minutes is not None:
        sources["buffer_h"] = "assumed" if "limits.buffer_minutes" in assumed else "request"
    assumed_days = (
        frozenset(
            day
            for day in request.day_terms
            if f"{DAY_TERMS}.{day}.limits.buffer_minutes" in assumed
        )
        if request is not None
        else frozenset()
    )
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
        assumed_buffer_days=assumed_days,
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
