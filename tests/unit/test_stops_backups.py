"""Tests for the backups and service gaps between a day's stops (D-88)."""

from __future__ import annotations

from gpx_to_trip.constants.stops import BACKUPS_PER_STRETCH
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.stops.backups import day_backups, rest_at_stop, supplies_gaps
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


# The Przełęcz Wilcza case, as route 1's pass of 2026-12-07 held it: the rider's
# rest matched the saddle by name; an unnamed picnic site and shelter stand
# beside it, and the "Wilcza" bus stop is 1.7 km back down the road.
_SADDLE = Place(
    "node",
    7298057791,
    "natural",
    "Przełęcz Wilcza",
    50.5437495,
    16.6645896,
    10.536,
    31.3,
    {"natural": "saddle"},
)
_PICNIC = Place(
    "node",
    1394271217,
    "rest",
    None,
    50.5438616,
    16.6648064,
    10.536,
    43.2,
    {"tourism": "picnic_site"},
)
_SHELTER = Place(
    "way", 447307259, "rest", None, 50.5438614, 16.6649924, 10.536, 47.1, {"amenity": "shelter"}
)
_BUS_STOP = Place(
    "node",
    6835794543,
    "rest",
    "Wilcza",
    50.5299272,
    16.6618589,
    8.765,
    5.4,
    {"highway": "bus_stop", "shelter": "yes", "bench": "yes"},
)


def _wilcza(**overrides) -> PlannedStop:
    fields = {
        "name": "Przełęcz Wilcza",
        "kind": "rest",
        "at_km": 10.536,
        "candidate_id": "stop-stop-at-przelecz-wilcza-4810a5",
        "placement": StopPlacement(placed_by="decision", place_ref="node/7298057791"),
    }
    return PlannedStop(**{**fields, **overrides})


def _pass(*places: Place, radius: dict[str, float] | None = None) -> Discovered:
    return Discovered(
        places=list(places),
        radius_m={"rest": 600.0, "natural": 2500.0} if radius is None else radius,
        source_ids={},
    )


def test_a_riders_rest_at_a_natural_place_reads_the_rest_places_beside_it():
    found = rest_at_stop(_wilcza(), _pass(_SADDLE, _PICNIC, _SHELTER, _BUS_STOP))

    assert found is not None
    assert [(f["kind"], f["name"], f["distance_m"]) for f in found["facilities"]] == [
        ("picnic site", None, 20),
        ("shelter", None, 31),
    ]
    # The bus stop down the road is not at the stop, and nothing is offered elsewhere.
    assert found["within_m"] == 100.0


def test_nothing_beside_the_stop_is_an_empty_reading_and_an_unsearched_pass_is_none():
    assert rest_at_stop(_wilcza(), _pass(_SADDLE, _BUS_STOP))["facilities"] == []
    assert rest_at_stop(_wilcza(), _pass(_SADDLE, _PICNIC, radius={"natural": 2500.0})) is None


def test_only_a_riders_rest_at_a_natural_place_is_read():
    places = _pass(_SADDLE, _PICNIC)
    # A rule-placed break, a rider's meal, and a rider's rest at a place not natural.
    assert rest_at_stop(_wilcza(candidate_id=None), places) is None
    assert rest_at_stop(_wilcza(kind="meal"), places) is None
    at_picnic = StopPlacement(placed_by="decision", place_ref="node/1394271217")
    assert rest_at_stop(_wilcza(placement=at_picnic), places) is None
    # A meal the rider's rest folded into still serves the rest.
    assert rest_at_stop(_wilcza(kind="meal", purposes=["meal", "rest"]), places) is not None
