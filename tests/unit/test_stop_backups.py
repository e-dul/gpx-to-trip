"""Tests for the backups and service gaps between a day's stops (D-88)."""

from __future__ import annotations

from gpx_to_trip.constants.stops import BACKUPS_PER_STRETCH
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.stop_backups import day_backups, supplies_gaps
from gpx_to_trip.types.places import Discovered, Place


def _shop(at_km: float, osm_id: int, offset_m: float = 100.0, category: str = "supplies") -> Place:
    return Place(
        osm_type="node",
        osm_id=osm_id,
        category=category,
        name=f"Shop {osm_id}",
        lat=0.0,
        lon=0.0,
        at_km=at_km,
        offset_m=offset_m,
        tags={"shop": "convenience"} if category == "supplies" else {"amenity": "cafe"},
    )


def _services(*places: Place) -> Discovered:
    return Discovered(
        places=list(places), radius_m={"supplies": 1500.0, "food": 1200.0}, source_ids={}
    )


def test_backups_cut_the_day_at_its_stops_and_leave_the_stops_own_places_out():
    meal = PlannedStop(
        name="Shop 2",
        kind="meal",
        at_km=30.0,
        placement=StopPlacement(placed_by="effort", place_ref="node/2"),
    )
    discovered = _services(
        _shop(10.0, 1),
        _shop(30.0, 2, category="food"),
        _shop(45.0, 3, offset_m=400.0),
        _shop(46.0, 4, offset_m=50.0, category="food"),
    )

    stretches = day_backups([meal], discovered, 0.0, 60.0, speed_kmh=20.0)

    assert [(s.from_km, s.to_km, s.found) for s in stretches] == [(0.0, 30.0, 1), (30.0, 60.0, 2)]
    # By detour: the café 50 m off before the shop 400 m off.
    assert [p.osm_id for p in stretches[1].places] == [4, 3]
    assert stretches[1].places[0].detour_min == 0.3
    assert stretches[1].places[0].delta_km == 16.0


def test_backups_are_capped_and_count_what_the_cap_left_out():
    discovered = _services(*(_shop(10.0 + i, i + 1, offset_m=100.0 + i) for i in range(5)))

    (stretch,) = day_backups([], discovered, 0.0, 60.0)

    assert stretch.found == 5
    assert len(stretch.places) == BACKUPS_PER_STRETCH
    assert [p.osm_id for p in stretch.places] == [1, 2, 3]


def test_one_object_in_both_categories_is_one_backup():
    shop, cafe = _shop(10.0, 7), _shop(10.0, 7, category="food")

    (stretch,) = day_backups([], _services(shop, cafe), 0.0, 60.0)

    assert stretch.found == 1


def test_a_stop_at_the_days_end_makes_no_empty_stretch():
    end = PlannedStop(name="Done", kind="rest", at_km=60.0)

    stretches = day_backups([end], _services(_shop(10.0, 1)), 0.0, 60.0)

    assert [(s.from_km, s.to_km) for s in stretches] == [(0.0, 60.0)]


def test_a_supplies_gap_is_read_between_shops_and_unknown_where_none_was_searched():
    discovered = _services(_shop(10.0, 1), _shop(45.0, 2), _shop(20.0, 3, category="food"))

    assert supplies_gaps(discovered, 0.0, 60.0, longer_than_km=20.0) == [(10.0, 45.0)]
    assert supplies_gaps(discovered, 0.0, 60.0, longer_than_km=35.0) == []
    unsearched = Discovered(places=[], radius_m={"food": 1200.0}, source_ids={})
    assert supplies_gaps(unsearched, 0.0, 60.0, longer_than_km=20.0) is None
