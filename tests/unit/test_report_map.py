"""The report's maps as data: every stop on the track at its km, each day's end, towns named once."""

from __future__ import annotations

import dataclasses

from helpers.report_helpers import written_plan

from gpx_to_trip.report.content import day_contents
from gpx_to_trip.report.map import profiled, report_maps, track_profile
from gpx_to_trip.utils.geo import Point, cumulative_distances_m, point_at_km

# A straight track east along 50° N, about 72 km, a point every 72 m.
TRACK = [Point(lat=50.0, lon=16.0 + i * 0.001) for i in range(1001)]


def _settlement(name, lon, kind, at_km):
    return {
        "category": "settlement",
        "name": name,
        "lat": 50.001,
        "lon": lon,
        "at_km": at_km,
        "tags": {"place": kind},
    }


DISCOVERY = {
    "places": [
        _settlement("Example Town", 16.0005, "town", 0.0),
        _settlement("Midway", 16.3, "town", 21.5),
        _settlement("Midway", 16.301, "town", 21.6),  # a point and an outline
        _settlement("Hamlet", 16.5, "hamlet", 35.8),
        _settlement("Example Lake", 16.9, "village", 64.5),
        {"category": "food", "name": "Café", "lat": 50.0, "lon": 16.2, "at_km": 14.0},
    ]
}


def test_a_single_day_plan_has_one_map_its_stops_numbered_at_their_km():
    plan = written_plan()
    days = day_contents(plan)

    (view,) = report_maps(plan, days, TRACK, DISCOVERY)

    assert view.day is None
    cumulative = cumulative_distances_m(TRACK)
    expected = [point_at_km(TRACK, cumulative, row.at_km) for row in days[0].stops]
    assert [(s.number, s.lat, s.lon) for s in view.stops] == [
        (n, p.lat, p.lon) for n, p in enumerate(expected, start=1)
    ]
    assert [end.day for end in view.ends] == [1]


def test_towns_are_named_once_and_a_days_start_and_end_whatever_their_kind():
    plan = written_plan()

    (view,) = report_maps(plan, day_contents(plan), TRACK, DISCOVERY)

    names = [(label.name, label.emphasis) for label in view.labels]
    assert names == [("Example Town", True), ("Example Lake", True), ("Midway", False)]


def test_the_track_before_a_plan_names_its_ends_and_the_towns_as_a_trip_map_does():
    """Its end at km 72 has no settlement within 3 km, so only its start and Midway are named."""
    view = track_profile(TRACK, DISCOVERY)

    names = [(label.name, label.emphasis) for label in view.labels]
    assert names == [("Example Town", True), ("Midway", False)]
    assert (view.stops, view.ends, [day for day, _ in view.lines]) == ((), (), [1])


def test_the_track_without_a_discovery_pass_names_nothing():
    assert track_profile(TRACK).labels == ()


def test_several_days_give_the_trip_map_unnumbered_and_one_numbered_map_a_day():
    plan = written_plan()
    first = plan.days[0].model_copy(update={"end_km": 35.8, "distance_km": 35.8})
    second = plan.days[0].model_copy(
        update={"day": 2, "start_km": 35.8, "distance_km": 28.9, "date": None}
    )
    plan = plan.model_copy(update={"days": [first, second]})

    trip, one, two = report_maps(plan, day_contents(plan), TRACK, DISCOVERY)

    assert (trip.day, one.day, two.day) == (None, 1, 2)
    assert {s.number for s in trip.stops} == {None}
    assert [s.number for s in two.stops] == list(range(1, len(two.stops) + 1))
    assert [line[0] for line in trip.lines] == [1, 2] and [e.day for e in trip.ends] == [1, 2]
    # Day 1 ends at a hamlet, named though no town is; day 2 starts there.
    assert ("Hamlet", True) in [(label.name, label.emphasis) for label in one.labels]
    assert (two.labels[0].name, two.labels[0].emphasis) == ("Hamlet", True)


def test_without_a_track_there_is_no_map():
    plan = written_plan()

    assert report_maps(plan, day_contents(plan), [], DISCOVERY) == ()


def test_a_stretch_without_heights_breaks_the_profile_and_too_few_heights_give_none():
    plan = written_plan()
    gap = [Point(p.lat, p.lon, ele=None if 300 <= i < 500 else 200.0) for i, p in enumerate(TRACK)]
    sparse = [Point(p.lat, p.lon, ele=200.0 if i < 300 else None) for i, p in enumerate(TRACK)]

    (view,) = report_maps(plan, day_contents(plan, track=gap), gap, DISCOVERY)
    (bare,) = report_maps(plan, day_contents(plan, track=sparse), sparse, DISCOVERY)

    first, second = (line for _, line in view.profile)
    assert first[-1][0] < 21.5 and second[0][0] > 35.7
    # The stretch the profile breaks at is carried to be drawn at the held level.
    ((day, from_km, to_km),) = view.flat
    assert day == 1 and from_km == first[-1][0] and to_km == second[0][0]
    assert bare.profile == () and bare.flat == ()


def test_a_day_has_a_profile_where_the_track_has_heights_for_half_its_km():
    """The text and the drawing read one rule, by km, from the day's flat stretches."""
    (day,) = day_contents(written_plan())

    assert profiled(dataclasses.replace(day, flat_km=((0.0, 32.3),)))
    assert not profiled(dataclasses.replace(day, flat_km=((0.0, 20.0), (40.0, 52.4))))
    assert profiled(dataclasses.replace(day, flat_km=None))


def test_an_end_with_no_settlement_near_is_called_by_its_addresses_town():
    """The track ends at 17.0° E, 7 km past the last settlement, as one ends inside a city."""
    shops = [
        {
            "osm_type": "node",
            "osm_id": n,
            "category": "food",
            "lat": 50.001,
            "lon": lon,
            "at_km": 71.6,
            "contact": {"addr:city": "Example City"},
        }
        for n, lon in enumerate((16.995, 16.999, 16.97), 1)
    ]

    view = track_profile(TRACK, {"places": [*DISCOVERY["places"], *shops[:2]]})
    one_near = track_profile(TRACK, {"places": [*DISCOVERY["places"], *shops[1:]]})

    assert [n.name for n in view.labels] == ["Example Town", "Example City", "Midway"]
    assert [n.name for n in one_near.labels] == ["Example Town", "Midway"]
