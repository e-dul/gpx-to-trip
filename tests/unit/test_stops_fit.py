"""Tests for pricing a draft of stops against a day's room (D-68, rules 10 and 11)."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stages import StopFit
from gpx_to_trip.reach import detour_min
from gpx_to_trip.stops.fit import price_stops
from gpx_to_trip.types.result import Refusal

SPEED = 20.0
DAY = DayPlan(day=1, start_km=0.0, end_km=60.0, distance_km=60.0)
PALACE = _place(20.0, "attraction", osm_id=11, name="Palace A", offset_m=1050.0)
CHURCH = _place(30.0, "attraction", osm_id=12, name="Church B", offset_m=200.0)
ROOM = {"day": 1, "room_minutes": 39, "buffer_minutes": 30}


def _fit(*stops, agreed=None) -> StopFit:
    return StopFit(day=1, agreed_minutes=agreed, stops=list(stops))


def test_each_stop_costs_its_minutes_and_its_detour():
    """The slice's worked example, in shape: a draft over the agreed figure, then shortened."""
    pricing = price_stops(
        _fit(
            {"place": "node/11", "minutes": 10},
            {"place": "node/12", "minutes": 5},
            {"at_km": 40.0, "minutes": 10, "name": "Viewpoint C"},
            agreed=30,
        ),
        DAY,
        [PALACE, CHURCH],
        SPEED,
        ROOM,
    ).to_dict()

    palace, _church, viewpoint = pricing["stops"]
    assert palace["name"] == "Palace A"
    assert palace["detour_min"] == round(detour_min(PALACE, SPEED), 1) == 6.3
    assert viewpoint["detour_min"] == 0
    assert pricing["total_min"] == round(
        25 + detour_min(PALACE, SPEED) + detour_min(CHURCH, SPEED), 1
    )
    assert pricing["over_agreed_min"] == round(pricing["total_min"] - 30, 1)
    assert pricing["room_left_min"] == round(39 - pricing["total_min"], 1)
    assert [row["running_min"] for row in pricing["stops"]][-1] == pricing["total_min"]


def test_the_fill_counts_the_stops_that_fit_the_room_in_their_order():
    stops = [{"at_km": 10.0 + i, "minutes": 15} for i in range(4)]

    pricing = price_stops(_fit(*stops), DAY, [], SPEED, ROOM)

    assert pricing.fit_count == 2


def test_no_room_entry_leaves_the_fit_unknown_not_zero():
    pricing = price_stops(_fit({"at_km": 10.0, "minutes": 5}), DAY, [], SPEED, None)

    assert pricing.fit_count is None
    assert pricing.to_dict()["room_left_min"] is None


def test_a_place_off_the_pass_and_a_stop_outside_the_day_are_refused():
    with pytest.raises(Refusal) as unknown:
        price_stops(_fit({"place": "node/99", "minutes": 5}), DAY, [PALACE], SPEED, ROOM)
    assert unknown.value.code == "fit_stop_place_unknown"
    with pytest.raises(Refusal) as outside:
        price_stops(_fit({"at_km": 61.0, "minutes": 5}), DAY, [], SPEED, ROOM)
    assert outside.value.code == "fit_stop_outside_the_day"


def test_a_stop_names_a_place_or_a_kilometre_never_both():
    with pytest.raises(ValueError, match="exactly one"):
        StopFit(day=1, stops=[{"place": "node/11", "at_km": 3.0, "minutes": 5}])
