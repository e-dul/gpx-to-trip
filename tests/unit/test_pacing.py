"""Tests for the trip's pacing: one value, each parameter saying where it came from."""

from __future__ import annotations

import pytest

from gpx_to_trip.models import RiderFacts, TripRequest
from gpx_to_trip.pacing import (
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    PACING_PARAMETERS,
    RestModel,
    SpeedModel,
    TripPacing,
    trip_pacing,
)
from gpx_to_trip.schedule import Leg, derive_stop_plan


def _request(avg_speed_kmh: float | None = None) -> TripRequest:
    return TripRequest(
        title="Bardo to Swidnica",
        track="example/single-day.gpx",
        default_start_time="09:00",
        rider=RiderFacts(avg_speed_kmh=avg_speed_kmh),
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
    pacing = trip_pacing(_request(), flat_speed_kmh=18.0, buffer_h=0.5)
    sources = pacing.assumptions()["sources"]

    assert sources["flat_speed_kmh"] == "flag"
    assert sources["buffer_h"] == "flag"
    assert sources["ascent_penalty_h_per_1000m"] == "default"
    assert sources["avg_speed_kmh"] == "default"
    assert sources["rest"] == "default"


def test_a_recorded_pacing_reads_back_as_the_same_pacing():
    """What re-derives a day -- a stop moved, a limit rechecked -- uses the pacing that built it."""
    for pacing in (
        trip_pacing(_request(avg_speed_kmh=20.0)),
        trip_pacing(None, flat_speed_kmh=18.0, ascent_penalty_h_per_1000m=0.5, buffer_h=0.25),
        trip_pacing(_request(avg_speed_kmh=20.0), avg_speed_kmh=17.0),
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


def test_a_negative_buffer_is_refused():
    with pytest.raises(ValueError, match="buffer_h"):
        TripPacing(buffer_h=-0.1)


def test_a_stated_rest_pattern_replaces_the_hourly_figure_and_keeps_the_rest_of_a12():
    """The rider's 'about fifteen minutes every hour' (slice 7e task 11)."""
    request = _request().model_copy(update={"rider": RiderFacts(rest_minutes_per_hour=15.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.rest_minutes_per_hour == 15.0
    assert pacing.rest.rest_minutes_per_ascent_step == RestModel().rest_minutes_per_ascent_step
    assert pacing.rest.meal_minutes == RestModel().meal_minutes
    assert pacing.source("rest_minutes_per_hour") == "request"
    assert trip_pacing(_request()).source("rest_minutes_per_hour") == "default"
    restored = TripPacing.from_assumptions(pacing.assumptions())
    assert restored is not None and restored.rest.rest_minutes_per_hour == 15.0


def test_a_stated_climbing_figure_replaces_a12s_and_keeps_the_hourly_one():
    """Zero is a figure: the rider says climbing adds no rest (slice 8d decision 1)."""
    request = _request().model_copy(update={"rider": RiderFacts(rest_minutes_per_climb_step=0.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.rest_minutes_per_ascent_step == 0.0
    assert pacing.rest.rest_minutes_per_hour == RestModel().rest_minutes_per_hour
    assert pacing.source("rest_minutes_per_climb_step") == "request"
    assert pacing.source("rest_minutes_per_hour") == "default"
    restored = TripPacing.from_assumptions(pacing.assumptions())
    assert restored is not None and restored.rest.rest_minutes_per_ascent_step == 0.0


def test_a_stated_meal_length_replaces_a12s_thirty_and_survives_a_reload():
    """Slice 8d closing run 1: "a major meal ~30min" named no place and had no field."""
    request = _request().model_copy(update={"rider": RiderFacts(meal_minutes=45.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.meal_minutes == 45.0
    assert pacing.rest.min_meal_minutes == RestModel().min_meal_minutes
    assert pacing.source("meal_minutes") == "request"
    assert trip_pacing(None).source("meal_minutes") == "default"
    restored = TripPacing.from_assumptions(pacing.assumptions())
    assert restored is not None and restored.rest.meal_minutes == 45.0
    # The rule's meal then holds the rider's minutes, and says whose they are (D-90).
    legs = [Leg(from_km=float(km), to_km=float(km + 1), ascent_m=0.0) for km in range(80)]
    meals = [s for s in derive_stop_plan(legs, pacing).stops if s["kind"] == "meal"]
    assert meals and {(m["duration_min"], m["minutes_origin"]) for m in meals} == {(45.0, "rider")}


def test_an_unstated_climbing_figure_is_a12s_and_says_so():
    """A rider's hourly rate alone still pays A-12's surcharge (slice 8d P13)."""
    request = _request().model_copy(update={"rider": RiderFacts(rest_minutes_per_hour=5.0)})
    pacing = trip_pacing(request)

    assert pacing.rest.rest_minutes_per_ascent_step == RestModel().rest_minutes_per_ascent_step
    assert pacing.source("rest_minutes_per_climb_step") == "default"
