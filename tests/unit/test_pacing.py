"""Tests for the trip's pacing: one value, each parameter saying where it came from."""

from __future__ import annotations

import pytest

from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H, DEFAULT_FLAT_SPEED_KMH, PACING_PARAMETERS
from gpx_to_trip.models.request import RiderFacts, RouteInterval, TripRequest
from gpx_to_trip.pacing import interval_km, trip_pacing
from gpx_to_trip.stops.plan import derive_stop_plan
from gpx_to_trip.types.pacing import RestModel, SpeedModel, TripPacing
from gpx_to_trip.types.route import Leg


def _request(avg_speed_kmh: float | None = None) -> TripRequest:
    return TripRequest(
        title="Bardo to Swidnica",
        track="example/single-day.gpx",
        default_start_time="09:00",
        rider=RiderFacts(avg_speed_kmh=avg_speed_kmh),
    )


_TRIP_BUFFER = "limits.buffer_minutes"
_DAY_2_BUFFER = "day_terms.2.limits.buffer_minutes"


def _buffers(trip: float | None, day_2: float | None) -> TripRequest:
    """A request holding a buffer for the trip, for day 2, for both or for neither."""
    return TripRequest(
        title="T",
        track="t.gpx",
        default_start_time="09:00",
        limits={"buffer_minutes": trip},
        day_terms={2: {"limits": {"buffer_minutes": day_2}}} if day_2 is not None else {},
    )


def test_no_request_and_no_flag_is_the_projects_default_and_says_so():
    pacing = trip_pacing(None)

    assert pacing.speed.model_name == "flat-speed-with-ascent-penalty"
    assert pacing.speed.flat_speed_kmh == DEFAULT_FLAT_SPEED_KMH
    assert pacing.buffer_h == DEFAULT_BUFFER_H
    assert {
        parameter: pacing.source(parameter) for parameter in PACING_PARAMETERS
    } == dict.fromkeys(PACING_PARAMETERS, "default")


def test_a_stated_average_in_the_request_paces_the_trip():
    """D-54: the rider's figure reaches the tool without being retyped as a flag."""
    pacing = trip_pacing(_request(avg_speed_kmh=20.0))

    assert pacing.speed.model_name == SpeedModel.STATED_AVERAGE_NAME
    assert pacing.speed.avg_speed_kmh == 20.0
    assert pacing.source("avg_speed_kmh") == "request"
    assert pacing.overridden == {}


def test_a_flag_overrides_the_request_and_keeps_what_it_replaced():
    pacing = trip_pacing(_request(avg_speed_kmh=20.0), avg_speed_kmh=18.0)

    assert pacing.speed.avg_speed_kmh == 18.0
    assert pacing.source("avg_speed_kmh") == "flag"
    assert pacing.overridden == {"avg_speed_kmh": 20.0}
    assert pacing.assumptions()["overridden"] == {"avg_speed_kmh": 20.0}


def test_a_flag_repeating_the_stated_figure_overrides_nothing():
    pacing = trip_pacing(_request(avg_speed_kmh=20.0), avg_speed_kmh=20.0)

    assert pacing.overridden == {}
    assert "overridden" not in pacing.assumptions()


def test_every_parameter_records_its_source():
    pacing = trip_pacing(_request(), flat_speed_kmh=18.0)
    sources = pacing.assumptions()["sources"]

    assert sources["flat_speed_kmh"] == "flag"
    assert sources["buffer_h"] == "default"
    assert sources["ascent_penalty_h_per_1000m"] == "default"
    assert sources["avg_speed_kmh"] == "default"
    assert sources["rest"] == "default"


def test_a_recorded_pacing_reads_back_as_the_same_pacing():
    """What re-derives a day -- a stop moved, a limit rechecked -- uses the pacing that built it."""
    for pacing in (
        trip_pacing(_request(avg_speed_kmh=20.0)),
        trip_pacing(None, flat_speed_kmh=18.0, ascent_penalty_h_per_1000m=0.5),
        trip_pacing(_request(avg_speed_kmh=20.0), avg_speed_kmh=17.0),
        trip_pacing(_buffers(30, 15), assumed=(_TRIP_BUFFER, _DAY_2_BUFFER)),
    ):
        assert TripPacing.from_assumptions(pacing.assumptions()) == pacing


@pytest.mark.parametrize(
    "recorded",
    [
        None,
        {},
        # The two separate model records a day carried before the pacing (D-48).
        {"model": "stated-average-speed", "avg_speed_kmh": 20.0},
        {"model": "trip-pacing", "speed": {"model": "stated-average-speed"}},
    ],
)
def test_a_record_that_is_not_a_pacing_reads_as_none_rather_than_a_default(recorded):
    """The caller then says which pacing it used; a default here would be a silent guess."""
    assert TripPacing.from_assumptions(recorded) is None


def test_a_stated_buffer_is_the_riders_and_reads_back():
    """Entry 17: the rider's buffer reaches the pacing from the request, 0 a known zero."""
    for minutes in (20.0, 0.0):
        request = _request().model_copy(
            update={"limits": _request().limits.model_copy(update={"buffer_minutes": minutes})}
        )
        pacing = trip_pacing(request)

        assert pacing.buffer_h == minutes / 60.0
        assert pacing.source("buffer_h") == "request"
        assert TripPacing.from_assumptions(pacing.assumptions()) == pacing


def test_a_negative_buffer_is_refused():
    with pytest.raises(ValueError, match="buffer_h"):
        TripPacing(buffer_h=-0.1)


def test_a_stated_rest_pattern_replaces_the_hourly_figure_and_keeps_the_rest_of_a12():
    """The rider's 'about fifteen minutes every hour' (D-61)."""
    request = _request().model_copy(update={"rider": RiderFacts(rest_minutes_per_hour=15.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.rest_minutes_per_hour == 15.0
    assert pacing.rest.rest_minutes_per_ascent_step == RestModel().rest_minutes_per_ascent_step
    assert pacing.rest.food_minutes_per_hour == RestModel().food_minutes_per_hour
    assert pacing.source("rest_minutes_per_hour") == "request"
    assert trip_pacing(_request()).source("rest_minutes_per_hour") == "default"
    restored = TripPacing.from_assumptions(pacing.assumptions())
    assert restored is not None and restored.rest.rest_minutes_per_hour == 15.0


def test_a_stated_climbing_figure_replaces_a12s_and_keeps_the_hourly_one():
    """Zero is a figure: the rider says climbing adds no rest (D-14)."""
    request = _request().model_copy(update={"rider": RiderFacts(rest_minutes_per_climb_step=0.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.rest_minutes_per_ascent_step == 0.0
    assert pacing.rest.rest_minutes_per_hour == RestModel().rest_minutes_per_hour
    assert pacing.source("rest_minutes_per_climb_step") == "request"
    assert pacing.source("rest_minutes_per_hour") == "default"
    restored = TripPacing.from_assumptions(pacing.assumptions())
    assert restored is not None and restored.rest.rest_minutes_per_ascent_step == 0.0


def test_a_stated_food_rate_replaces_a12s_fifteen_and_survives_a_reload():
    """Food follows the rest model: its rate is a figure the rider may state (A-12, D-54)."""
    request = _request().model_copy(update={"rider": RiderFacts(food_minutes_per_hour=20.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.food_minutes_per_hour == 20.0
    assert pacing.rest.rest_minutes_per_hour == RestModel().rest_minutes_per_hour
    assert pacing.source("food_minutes_per_hour") == "request"
    assert trip_pacing(None).source("food_minutes_per_hour") == "default"
    restored = TripPacing.from_assumptions(pacing.assumptions())
    assert restored is not None and restored.rest.food_minutes_per_hour == 20.0
    # 80 km at A-05's 16 km/h is five hours, four counted: eighty minutes of
    # food over the day's two meals.
    legs = [Leg(from_km=float(km), to_km=float(km + 1), ascent_m=0.0) for km in range(80)]
    meals = [s for s in derive_stop_plan(legs, pacing).stops if s["kind"] == "meal"]
    assert [(m["minutes"], m["minutes_origin"]) for m in meals] == [(40.0, "effort")] * 2


def test_a_meal_rhythm_reaches_the_pacing_and_survives_a_reload():
    """Read as the break rhythm is, from the request's preferences (D-81)."""
    request = TripRequest.model_validate(
        {
            **_request().model_dump(mode="json"),
            "preferences": {"meal_every": {"every": {"minutes": 180}, "minutes": 20}},
        }
    )
    pacing = trip_pacing(request)

    assert pacing.meal_every is not None and pacing.meal_every.minutes == 20.0
    assert pacing.source("meal_every") == "request"
    assert TripPacing.from_assumptions(pacing.assumptions()) == pacing


def test_a_record_from_before_the_food_rate_reads_back_at_a12s_rate():
    """0.35 recorded a meal length and no rate; no rule reads the length now."""
    recorded = trip_pacing(None).assumptions()
    recorded["rest"] = {
        key: value for key, value in recorded["rest"].items() if key != "food_minutes_per_hour"
    }
    recorded["rest"]["meal_minutes"] = 30.0
    restored = TripPacing.from_assumptions(recorded)
    assert restored is not None
    assert restored.rest.food_minutes_per_hour == RestModel().food_minutes_per_hour


def test_a_request_from_before_the_field_left_reads_and_a_stated_one_is_refused():
    """Every 0.35 record carries rider.meal_minutes, almost always unset (D-54)."""
    record = _request().model_dump(mode="json")
    record["rider"]["meal_minutes"] = None
    assert TripRequest.model_validate(record).rider == RiderFacts()
    record["rider"]["meal_minutes"] = 20.0
    with pytest.raises(ValueError, match="meal_minutes"):
        TripRequest.model_validate(record)


def test_an_unstated_climbing_figure_is_a12s_and_says_so():
    """A rider's hourly rate alone still pays A-12's surcharge (A-12)."""
    request = _request().model_copy(update={"rider": RiderFacts(rest_minutes_per_hour=5.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.rest_minutes_per_ascent_step == RestModel().rest_minutes_per_ascent_step
    assert pacing.source("rest_minutes_per_climb_step") == "default"


def test_riding_time_on_flat_terrain():
    model = SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=0.0)
    assert model.riding_time_h(60.0, 0) == pytest.approx(3.0)


def test_ascent_penalty_adds_time():
    model = SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=1.0)
    assert model.riding_time_h(60.0, 500) == pytest.approx(3.5)


def test_unknown_ascent_adds_no_penalty():
    model = SpeedModel(flat_speed_kmh=20.0, ascent_penalty_h_per_1000m=1.0)
    assert model.riding_time_h(60.0, None) == pytest.approx(3.0)


def test_zero_distance_takes_no_riding_time():
    assert SpeedModel().riding_time_h(0.0, 0) == 0.0


def test_speed_model_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="flat_speed_kmh"):
        SpeedModel(flat_speed_kmh=0.0)
    with pytest.raises(ValueError, match="ascent_penalty"):
        SpeedModel(ascent_penalty_h_per_1000m=-1.0)


def test_riding_time_rejects_negative_distance():
    with pytest.raises(ValueError, match="distance_km"):
        SpeedModel().riding_time_h(-1.0, 0)


def test_rest_model_rejects_invalid_parameters():
    with pytest.raises(ValueError, match="meal_interval_h"):
        RestModel(meal_interval_h=0.0)
    with pytest.raises(ValueError, match="ascent_step_m"):
        RestModel(ascent_step_m=0.0)
    with pytest.raises(ValueError, match="rest_minutes_per_hour"):
        RestModel(rest_minutes_per_hour=-1.0)


def test_a_stated_average_replaces_the_model_rather_than_tuning_it():
    """P4: the rider's own average already contains what their climbing costs."""
    stated = SpeedModel(avg_speed_kmh=20.0)

    assert stated.riding_time_h(60.0, 1000.0) == pytest.approx(3.0)
    # The same distance with no climbing is the same time: the ascent carries
    # no penalty on top of a figure that already contains it.
    assert stated.riding_time_h(60.0, None) == pytest.approx(3.0)
    assert stated.model_name == "stated-average-speed"

    assumptions = stated.assumptions()
    assert assumptions["model"] == "stated-average-speed"
    assert assumptions["avg_speed_kmh"] == 20.0
    assert "flat_speed_kmh" not in assumptions
    assert "no penalty" in assumptions["basis"]


def test_the_default_model_still_reads_distance_and_ascent():
    default = SpeedModel()

    assert default.riding_time_h(60.0, 1000.0) > default.riding_time_h(60.0, None)
    assert default.model_name == "flat-speed-with-ascent-penalty"
    assert default.assumptions()["flat_speed_kmh"] == DEFAULT_FLAT_SPEED_KMH


def test_a_stated_average_of_zero_is_refused():
    with pytest.raises(ValueError):
        SpeedModel(avg_speed_kmh=0.0)


def test_a_rhythm_in_minutes_is_turned_into_km_at_the_riders_speed():
    every, speed = interval_km(RouteInterval(minutes=30), 20.0)
    assert (every, speed) == (10.0, 20.0)
    every, speed = interval_km(RouteInterval(minutes=60), None)
    assert (every, speed) == (16.0, 16.0)
    assert interval_km(RouteInterval(km=25), 20.0) == (25, None)


@pytest.mark.parametrize("day_2", [None, "assumed", "request"])
@pytest.mark.parametrize("trip", [None, "assumed", "request"])
def test_a_buffer_says_whose_it_is_for_the_trip_and_for_a_day(trip, day_2):
    """D-74: the day's own, else the trip's, else the default; the same once read back."""
    request = _buffers(None if trip is None else 30, None if day_2 is None else 0)
    assumed = {
        path for path, whose in ((_TRIP_BUFFER, trip), (_DAY_2_BUFFER, day_2)) if whose == "assumed"
    }
    built = trip_pacing(request, assumed=assumed)
    the_trips = (DEFAULT_BUFFER_H, "default") if trip is None else (0.5, trip)

    for pacing in (built, TripPacing.from_assumptions(built.assumptions())):
        assert pacing is not None
        first, second = (pacing.on_day(request.for_day(day)) for day in (1, 2))
        assert (first.buffer_h, first.source("buffer_h")) == the_trips
        assert (second.buffer_h, second.source("buffer_h")) == (
            the_trips if day_2 is None else (0.0, day_2)
        )


def test_a_buffer_an_older_run_set_by_a_flag_reads_as_it_was():
    """D-48: a pacing recorded before the buffer was the request's alone."""
    recorded = trip_pacing(_buffers(None, None)).assumptions()
    recorded["buffer_h"] = 0.25
    recorded["sources"]["buffer_h"] = "flag"

    pacing = TripPacing.from_assumptions(recorded)

    assert pacing is not None
    assert (pacing.buffer_h, pacing.source("buffer_h")) == (0.25, "flag")
