"""The stop records: unknown stays apart from shut, and from a room that is full."""

from __future__ import annotations

from gpx_to_trip.types.stops import PricedStop, Pricing, Verdict


def test_unknown_hours_are_not_shut():
    assert Verdict("shut", "stated").shut
    assert not Verdict("unknown", "no value").shut


def _pricing(room_minutes: float | None) -> Pricing:
    stops = [
        PricedStop(name="a", place=None, at_km=1.0, minutes=20.0, detour_min=5.0),
        PricedStop(name="b", place=None, at_km=2.0, minutes=20.0, detour_min=0.0),
    ]
    return Pricing(
        day=1,
        stops=stops,
        detour_speed_kmh=15.0,
        agreed_minutes=None,
        room_minutes=room_minutes,
        buffer_minutes=None,
    )


def test_stops_fit_the_room_in_order_each_costing_its_detour():
    assert _pricing(30.0).fit_count == 1
    assert _pricing(45.0).fit_count == 2


def test_an_unknown_room_has_no_count_and_nothing_left():
    data = _pricing(None).to_dict()

    assert data["total_min"] == 45.0
    assert data["fit_count"] is None
    assert data["room_left_min"] is None
