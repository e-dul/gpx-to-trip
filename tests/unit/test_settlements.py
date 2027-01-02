"""Tests for the settlement as a label (D-83)."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.models.stops import NearbyPlaces, StopSpan
from gpx_to_trip.settlements import (
    empty_reading,
    group_windows,
    label_group,
    label_point,
    label_span,
    majority_town,
    near_point,
    near_span,
    nearest,
    town_sources,
)
from gpx_to_trip.utils.geo import Point, haversine_m


def _town(name: str, at_km: float, rank: str, osm_id: int, offset_m: float = 200.0):
    return _place(at_km, "settlement", osm_id, name=name, offset_m=offset_m, tags={"place": rank})


def test_a_span_is_called_by_every_node_in_it_by_rank_then_route_order():
    places = [
        _town("Pieszyce", 40.0, "town", 1),
        _town("Bielawa", 44.0, "town", 2),
        _town("Kamionki", 41.0, "village", 3),
        _town("Owiesno", 50.0, "village", 4),
        _place(42.0, "settlement", 5, name=None, tags={"place": "hamlet"}),
    ]

    assert label_span(places, 39.0, 45.0) == ["Pieszyce", "Bielawa", "Kamionki"]
    assert label_span(places, 46.0, 49.0) == []


def test_a_point_stop_takes_the_nearest_node_within_the_settlement_radius():
    places = [_town("Bielawa", 44.0, "town", 1), _town("Owiesno", 45.0, "village", 2)]

    assert label_point(places, 44.8) == ["Owiesno"]
    assert label_point(places, 44.2) == ["Bielawa"]
    # 1.5 km along and 200 m off is past the radius.
    assert label_point(places, 46.6) == []


def test_what_is_near_counts_every_place_and_names_three_nearest_first():
    places = [
        _place(10.0 + i * 0.1, "food", 10 + i, name=f"Bar {i}", offset_m=500.0 - i * 100)
        for i in range(5)
    ] + [_place(10.2, "supplies", 20, name=None), _town("Wieś", 10.1, "village", 30)]
    searched = {"food": 1200.0, "supplies": 1500.0, "water": 400.0, "settlement": 1500.0}

    near = near_span(places, searched, 9.0, 11.0)

    assert set(near) == {"food", "supplies", "water"}
    assert near["food"].count == 5
    assert near["food"].names == ["Bar 4", "Bar 3", "Bar 2"]
    assert near["supplies"].count == 1 and near["supplies"].names == []
    assert near["water"].count == 0
    # A category the pass did not search is not given a zero.
    assert "toilets" not in near

    # From the route at km 10: Bar 2 and Bar 3 are 361 m off, Bar 1 and Bar 4
    # 412 m; a tie goes along the route.
    around = near_point(places, searched, 10.0)
    assert around["food"].count == 5
    assert around["food"].names == ["Bar 2", "Bar 3", "Bar 1"]


def _window(category: str, from_km: float, to_km: float, settlements) -> StopSpan:
    return StopSpan(
        from_km=from_km, to_km=to_km, category=category, count=5, settlements=settlements
    )


def test_windows_carrying_one_label_are_grouped_under_one_name():
    """A city yields a window per category; the day reads it once."""
    windows = [
        _window("food", 62.0, 64.7, ["Świdnica"]),
        _window("supplies", 61.5, 64.7, ["Świdnica"]),
        _window("rest", 63.0, 64.7, ["Świdnica"]),
        _window("attraction", 30.0, 31.0, []),
        _window("food", 40.0, 45.0, ["Pieszyce", "Bielawa"]),
    ]

    groups = group_windows(windows)

    assert [g.settlements for g in groups] == [["Pieszyce", "Bielawa"], ["Świdnica"]]
    swidnica = groups[1]
    assert (swidnica.from_km, swidnica.to_km) == (61.5, 64.7)
    assert swidnica.categories == ["supplies", "food", "rest"]


def test_an_empty_settlement_reads_as_one_and_not_as_unmapped_road():
    """D-83: the one case the category adds what no density measure can."""
    nothing = {"food": NearbyPlaces(count=0), "supplies": NearbyPlaces(count=0)}
    something = {"food": NearbyPlaces(count=1, names=["Bar"]), "supplies": NearbyPlaces(count=0)}

    assert empty_reading(["Jemna"], nothing) == (
        "Jemna: a mapped settlement, nothing mapped in it."
    )
    assert empty_reading([], nothing) == "Nothing mapped here, not even a settlement."
    # Something mapped is said by the counts; nothing searched says nothing.
    assert empty_reading(["Jemna"], something) is None
    assert empty_reading(None, nothing) is None
    assert empty_reading(["Jemna"], {}) is None


# Route 1's day windows, as run 20261118T172107Z-single-day's stages-v4 read
# them: category, span and label (OpenStreetMap contributors, ODbL).
_ROUTE_1_WINDOWS = [
    ("attraction", 0.0, 1.0, ["Bardo"]),
    ("food", 0.0, 1.0, ["Bardo"]),
    ("natural", 0.0, 1.0, ["Bardo"]),
    ("rest", 0.0, 1.0, ["Bardo"]),
    ("natural", 3.0, 4.0, []),
    ("natural", 12.0, 13.0, ["Żdanów"]),
    ("attraction", 19.0, 20.0, []),
    ("natural", 26.0, 27.0, ["Jemna"]),
    ("natural", 28.0, 32.0, ["Rudnica", "Grodziszcze"]),
    ("natural", 36.0, 40.0, ["Bielawa"]),
    ("rest", 38.0, 40.0, ["Bielawa"]),
    ("rest_sheltered", 38.0, 39.0, ["Bielawa"]),
    ("supplies", 38.0, 39.0, ["Bielawa"]),
    ("rest_sheltered", 43.0, 45.0, ["Pieszyce"]),
    ("natural", 47.0, 48.0, ["Piskorzów", "Dorotka"]),
    ("natural", 50.0, 52.0, ["Lutomia Dolna", "Stachowiczki"]),
    ("attraction", 56.0, 57.0, ["Krzyżowa"]),
    ("natural", 56.0, 57.0, ["Krzyżowa"]),
    ("natural", 59.0, 60.0, ["Opoczka", "Makowice"]),
    ("rest", 59.0, 60.0, ["Opoczka", "Makowice"]),
    ("rest_sheltered", 61.0, 64.651, ["Świdnica"]),
    ("food", 63.0, 64.651, ["Świdnica"]),
    ("natural", 63.0, 64.651, ["Świdnica"]),
    ("supplies", 63.0, 64.651, ["Świdnica"]),
]


def test_a_group_with_nothing_to_stop_for_is_not_listed():
    """D-83: ponds around a village are no reason to name it in the day."""
    windows = [_window(*row) for row in _ROUTE_1_WINDOWS]

    listed = [", ".join(g.settlements) for g in group_windows(windows)]

    assert listed == [
        "Bardo",
        "Bielawa",
        "Pieszyce",
        "Krzyżowa",
        "Opoczka, Makowice",
        "Świdnica",
    ]
    # The windows keep their labels: only the day's list leaves them out.
    assert windows[5].settlements == ["Żdanów"]


def test_a_minor_kind_is_counted_beside_a_stop_and_never_named():
    """D-83: a memorial nearer than the castle does not lead the names."""
    places = [
        _place(10.0, "attraction", 1, name="Pomnik", offset_m=20.0, tags={"historic": "memorial"}),
        _place(
            10.1, "attraction", 2, name="Krzyż", offset_m=30.0, tags={"historic": "wayside_cross"}
        ),
        _place(10.3, "attraction", 3, name="Zamek", offset_m=200.0, tags={"historic": "castle"}),
    ]
    searched = {"attraction": 2500.0, "settlement": 1500.0}

    around = near_point(places, searched, 10.0)

    assert around["attraction"].count == 3
    assert around["attraction"].names == ["Zamek"]


def test_the_nearest_settlement_is_by_the_straight_line_with_no_radius():
    """D-79: a search term for a candidate, not a stop's label."""
    cafe = _place(17.2, "food", 9, lat=50.5723, lon=16.6481)
    places = [
        _place(
            14.0,
            "settlement",
            1,
            name="Nowa Wieś",
            lat=50.5600,
            lon=16.6200,
            tags={"place": "village"},
        ),
        _place(
            18.0,
            "settlement",
            2,
            name="Żdanów",
            lat=50.6100,
            lon=16.6900,
            tags={"place": "village"},
        ),
        _place(
            17.0, "settlement", 3, name=None, lat=50.5723, lon=16.6481, tags={"place": "hamlet"}
        ),
        cafe,
    ]

    settlement, distance = nearest(places, cafe)
    assert settlement.name == "Nowa Wieś"
    assert 2000 < distance < 3000
    assert nearest([cafe], cafe) is None


def _shop(at_km: float, osm_id: int, city: str, category: str = "food", offset_m: float = 200.0):
    return _place(at_km, category, osm_id, offset_m=offset_m, contact={"addr:city": city})


@pytest.mark.parametrize(
    ("cities", "town"),
    [
        ([], None),
        (["Kraków"], None),
        (["Kraków", "Rząska"], None),
        (["Kraków", "Kraków", "Rząska", "Rząska"], None),
        (["Kraków", "Kraków", "Rząska"], "Kraków"),
        # One town under two spellings, the commonest shown.
        (["Krakow", "Kraków", "Kraków", "Rząska", "Rząska"], "Kraków"),
        (["Krakow", "Kraków", "  "], "Krakow"),
    ],
)
def test_a_town_is_named_by_two_addresses_or_more_and_never_by_a_tie(cities, town):
    assert majority_town(cities) == town


def test_a_stop_and_a_stretch_with_no_node_are_called_by_their_addresses_town():
    places = [_shop(189.0, 1, "Kraków"), _shop(189.4, 2, "Kraków"), _shop(150.0, 3, "Krzeszowice")]

    assert label_point(places, 189.5) == ["Kraków"]
    assert label_span(places, 188.0, 190.0) == ["Kraków"]
    assert label_point(places, 150.0) == []
    # Past the radius from the stop, and past it from the track.
    assert label_point(places, 192.0) == []
    far = [_shop(10.0, n, "Kraków", offset_m=1600.0) for n in (1, 2)]
    assert label_point(far, 10.0) == [] and label_span(far, 9.0, 11.0) == []


def test_a_node_names_a_stop_before_any_address():
    places = [
        _town("Podzamcze", 87.0, "village", 9),
        *(_shop(87.0, n, "Zawiercie") for n in (1, 2)),
    ]

    assert label_point(places, 87.0) == ["Podzamcze"]
    assert label_span(places, 86.0, 88.0) == ["Podzamcze"]


def test_one_object_in_two_categories_is_one_address():
    places = [_shop(5.0, 1, "Kraków"), _shop(5.0, 1, "Kraków", category="overnight")]

    assert label_point(places, 5.0) == []


def test_a_towns_name_cites_its_node_else_the_places_whose_addresses_give_it():
    sources = {"settlement": ["s1"], "food": ["f1"], "supplies": ["u1"], "rest": ["r1"]}
    shops = [_shop(5.0, 1, "Krakow"), _shop(5.1, 2, "Kraków", category="supplies")]

    assert town_sources(shops, sources, "Kraków") == ["f1", "u1"]
    assert town_sources([*shops, _town("Kraków", 5.0, "city", 9)], sources, "Kraków") == ["s1"]


def test_a_group_is_called_by_the_town_enough_of_it_stands_in():
    """D-83: 14 km of caves were called by twenty hamlets, one beside each end of them."""
    points = [Point(49.0 + (30.0 + i * 0.1) / 111.195, 20.0) for i in range(8)]
    hamlet = _town("Hamlet", 29.5, "hamlet", 1)  # two of them within reach
    village = _town("Village", 30.3, "village", 2)
    town = _town("Town", 30.4, "town", 3)

    assert label_group([hamlet, village, town], points, 700.0, 6) == "Town"
    assert label_group([hamlet, village], points, 700.0, 6) == "Village"
    assert label_group([hamlet], points, 700.0, 6) is None
    shops = [_shop(30.3, 10, "City"), _shop(30.4, 11, "City")]
    assert label_group([hamlet, *shops], points, 700.0, 6) == "City"


@pytest.mark.parametrize("side", [-1, 1], ids=["south", "north"])
@pytest.mark.parametrize("by", ["node", "address"])
@pytest.mark.parametrize(
    ("lat_off_m", "east_deg"),
    [(0.0, 0.0), (699.0, 0.0), (700.0, 0.0), (701.0, 0.0), (5000.0, 0.0), (0.0, 0.02)],
    ids=["inside", "near-the-reach", "at-the-reach", "beyond", "far", "beyond-to-the-east"],
)
def test_a_group_has_the_town_its_distances_alone_give(side, by, lat_off_m, east_deg):
    """The latitude band leaves out only what no distance would have kept."""
    group = Point(49.5, 20.0)
    # The reach is the measured distance itself, so "at the reach" is exactly at it.
    at_reach = Point(49.5 + side * 700.0 / 111_195.0, 20.0)
    reach_m = haversine_m(at_reach, group)
    here = {"lat": 49.5 + side * lat_off_m / 111_195.0, "lon": 20.0 + east_deg}
    places = (
        [_place(1.0, "settlement", 1, name="Town", tags={"place": "town"}, **here)]
        if by == "node"
        else [_place(1.0, "food", n, contact={"addr:city": "Town"}, **here) for n in (1, 2)]
    )

    held = haversine_m(Point(**here), group) <= reach_m

    assert held == (lat_off_m <= 700.0 and not east_deg)
    assert label_group(places, [group] * 6, reach_m, 6) == ("Town" if held else None)
