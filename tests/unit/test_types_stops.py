"""The stop records: unknown stays apart from shut, and from a room that is full."""

from __future__ import annotations

from gpx_to_trip.types.stops import PricedStop, Pricing, Verdict


def test_unknown_hours_are_not_shut():
    assert Verdict("shut", "stated").shut
    assert not Verdict("unknown", "no value").shut


def _pricing(room_minutes: float | None, day_end_time: str | None = None) -> Pricing:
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
        day_end_time=day_end_time,
    )


def test_stops_fit_the_room_in_order_each_costing_its_detour():
    assert _pricing(30.0).fit_count == 1
    assert _pricing(45.0).fit_count == 2


def test_an_unknown_room_has_no_count_and_nothing_left():
    data = _pricing(None).to_dict()

    assert data["total_min"] == 45.0
    assert data["fit_count"] is None
    assert data["room_left_min"] is None


def test_the_day_end_with_the_stops_is_read_not_summed_by_hand():
    """Run 20261223T082700Z-multi-day-alt: day 2 ended at 14:49 with 131 min of room,
    and the planner summed 28.8 min of stops into «about 15:18 … about 100 min of room»."""
    stops = [
        PricedStop(name="Góra Zborów", place=None, at_km=68.2, minutes=15.0, detour_min=2.6),
        PricedStop(name="Okiennik", place=None, at_km=87.1, minutes=10.0, detour_min=1.2),
    ]
    pricing = Pricing(
        day=2,
        stops=stops,
        detour_speed_kmh=19.0,
        agreed_minutes=None,
        room_minutes=131,
        buffer_minutes=25,
        day_end_time="14:49",
    )

    data = pricing.to_dict()

    assert data["day_end_time"] == "15:18"
    assert data["room_left_min"] == 102.2


def test_a_day_with_no_known_end_gives_none():
    assert _pricing(30.0).to_dict()["day_end_time"] is None
