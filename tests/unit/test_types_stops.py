"""The stop records: unknown stays apart from shut, and from a room that is full."""

from __future__ import annotations

from gpx_to_trip.models.stops import StopHours
from gpx_to_trip.types.stops import PricedStop, Pricing


def test_unknown_hours_are_not_shut():
    assert StopHours(reading="shut", reason="stated").shut
    assert not StopHours(reading="unknown", reason="no value").shut


def _pricing(rooms: list[float | None], totals_h: list[float]) -> Pricing:
    stops = [
        PricedStop(name="a", place=None, at_km=1.0, minutes=20.0, detour_min=5.0),
        PricedStop(name="b", place=None, at_km=2.0, minutes=20.0, detour_min=0.0),
    ]
    return Pricing(
        day=1,
        stops=stops,
        detour_speed_kmh=15.0,
        agreed_minutes=None,
        total_h=totals_h,
        room_minutes=rooms,
        placed={"day": 1, "day_end_time": "15:00", "room_minutes": rooms[-1]},
    )


def test_stops_fit_while_the_day_placed_with_them_keeps_its_room():
    assert _pricing([45, 20, -5], [5.0, 5.4, 5.75]).fit_count == 1
    assert _pricing([45, 20, 0], [5.0, 5.4, 5.75]).fit_count == 2
    assert _pricing([10, -15, 5], [5.0, 5.4, 5.25]).fit_count == 0


def test_an_unknown_room_has_no_count():
    assert _pricing([None, None, None], [5.0, 5.4, 5.75]).fit_count is None


def test_each_stop_adds_what_the_placed_day_moves_by_not_its_cost():
    """The second stop takes in a 15-min break (D-85): it costs 20 min and adds 5."""
    data = _pricing([45, 20, 15], [5.0, 5.0 + 25 / 60, 5.0 + 30 / 60]).to_dict()

    assert [row["cost_min"] for row in data["stops"]] == [25.0, 20.0]
    assert [row["adds_min"] for row in data["stops"]] == [25.0, 5.0]
    assert data["total_min"] == 45.0 and data["adds_min"] == 30.0
    assert data["spare_time"]["room_minutes"] == 15
