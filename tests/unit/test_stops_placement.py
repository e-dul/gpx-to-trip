"""Tests for the placement step: the position, the reach cost and the weight (D-40).

Offline throughout."""

from __future__ import annotations

import datetime as dt
from dataclasses import replace

import pytest
from helpers.place_helpers import _candidate
from helpers.stop_helpers import (
    _day,
    _decided,
    _derived,
    _discovered,
    _place_stops,
    _timed_day,
    _with_hours,
)

from gpx_to_trip.legs import ride_position
from gpx_to_trip.place_rules import discovered_places
from gpx_to_trip.stops.placement import place_day_stops
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.route import Leg
from gpx_to_trip.utils.clock import add_hours


def _sixty_km_day(*visits: tuple[str, float, float], stops=(), start="09:00"):
    """The day and the decided stops as ``day.stops`` hands them over, at 15 km/h."""
    legs = [Leg(float(km), float(km + 1), 0.0) for km in range(60)]
    times = [1 / 15.0] * 60
    additions = [
        {"name": name, "minutes": minutes, "at_km": km, "position": ride_position(km, 0.0, 60.0)}
        for name, km, minutes in visits
    ]
    before = sum(a["minutes"] for a in additions if a["position"] == "before_ride")
    day = {
        "start_time": start,
        "riding_start_time": add_hours(dt.time.fromisoformat(start), before / 60.0)[0].isoformat(
            timespec="minutes"
        ),
        "stops": list(stops),
        "stop_additions": additions,
    }
    entries = [{"name": n, "at_km": km, "minutes": m} for n, km, m in visits]
    return day, legs, times, [("stop-candidates", {"stops": entries})]


def _minutes_of(clock: str) -> int:
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


def test_every_stop_comes_out_of_one_call_ordered_along_the_route():
    """One call places every stop the day has, whatever placed it."""
    cafe = _candidate("Cafe Ratusz", 20.1, offset_m=100.0)
    fort = _candidate("Fort Ostrog", 10.5, offset_m=120.0, category="attraction")

    placed = _place_stops(
        _day(_derived(20.0)),
        _discovered(cafe, fort),
        {"meal": ["food"]},
        decided=[("plans/visit.json", {"stops": [_decided(10.5, fort.osm_id)]})],
    )

    assert [stop["name"] for stop in placed.stops] == ["Fort Ostrog", "Cafe Ratusz"]
    assert all(stop["placement"] for stop in placed.stops)


def test_an_open_candidate_outranks_one_mapped_shut_at_the_arrival():
    """A recorded fault: a midday meal given to a place mapped Mo-Th off.

    Half a weight, not a veto: it decides between candidates of comparable
    cost, which is where the fault happened, and a shut place much nearer than
    anything else still answers the stop.
    """
    shut = _with_hours(
        _candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off; Fr-Sa 16:00-24:00"
    )
    open_further = _candidate("Bar Mleczny", 20.0, offset_m=25.0)

    placed = _place_stops(
        _timed_day(),
        _discovered(shut, open_further),
        {"meal": ["food"]},
        date=dt.date(2026, 11, 5),
    )

    stop = placed.stops[0]
    assert stop["name"] == "Bar Mleczny"
    assert stop["placement"]["hours"]["reading"] == "unknown"
    # The nearer candidate to the track was the shut one: the weight ordered it
    # behind without touching its detour.
    assert shut.offset_m < open_further.offset_m


def test_a_mapped_closure_does_not_cost_a_candidate_its_reach():
    """A weight orders what is in the window and decides no admission, as for every other."""
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")

    placed = _place_stops(
        _timed_day(), _discovered(only), {"meal": ["food"]}, date=dt.date(2026, 11, 5)
    )

    stop = placed.stops[0]
    assert stop["name"] == "Restauracja"
    assert stop["placement"]["hours"]["reading"] == "shut"
    assert "shut_on_arrival" in stop["placement"]["weight"]["components"]
    # 1 + eats 1.0 + named 0.5 - shut 0.5, for a meal (A-19).
    assert stop["placement"]["weight"]["value"] == pytest.approx(2.0)
    assert [issue.code for issue in placed.issues] == ["stop_place_mapped_shut_on_arrival"]


def test_a_place_with_no_mapped_hours_is_unknown_and_weighs_nothing_either_way():
    """The normal case, and never read as a closure (D-04)."""
    plain = _candidate("Bar Mleczny", 20.1, offset_m=60.0)

    placed = _place_stops(
        _timed_day(), _discovered(plain), {"meal": ["food"]}, date=dt.date(2026, 11, 5)
    )

    hours_record = placed.stops[0]["placement"]["hours"]
    assert hours_record["reading"] == "unknown"
    assert hours_record["opening_hours"] is None
    assert "shut_on_arrival" not in placed.stops[0]["placement"]["weight"]["components"]
    assert placed.issues == []


def test_without_a_date_a_weekday_value_is_unknown_rather_than_guessed():
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")

    placed = _place_stops(_timed_day(), _discovered(only), {"meal": ["food"]})

    assert placed.stops[0]["placement"]["hours"]["reading"] == "unknown"
    assert placed.issues == []


def test_a_day_with_no_start_time_reads_every_candidate_s_hours_as_unknown():
    """An arrival nothing derived is unknown, and so is what the hours say at it."""
    only = _with_hours(_candidate("Restauracja", 20.0, offset_m=20.0), "Mo-Th off")
    day = _timed_day()
    del day["start_time"]
    del day["riding_start_time"]

    placed = _place_stops(day, _discovered(only), {"meal": ["food"]}, date=dt.date(2026, 11, 5))

    assert placed.stops[0]["placement"]["hours"]["reading"] == "unknown"
    assert placed.stops[0]["placement"]["hours"]["checked_at"] is None


def test_a_placed_break_is_counted_where_it_was_placed_before_a_stop_just_past_it():
    """A recorded run, `stages-v2`: the rule meal matched at km 39.904 for its 2.00 h mark
    and the rider's lunch at km 39.94 both read 12:14; the lunch is after the meal's 30 min.

    The mark now sits before the lunch: a break's window ends at the stop after
    it (D-25), so a mark past the lunch could not take a place before it."""
    from gpx_to_trip.types.route import Leg

    legs = [Leg(from_km=float(i), to_km=float(i + 1), ascent_m=0.0) for i in range(80)]
    leg_times = [0.05] * len(legs)  # 20 km/h
    bar = _candidate(None, 39.904, offset_m=30.0)
    lake = _candidate("Przystań. Tu", 39.94, offset_m=38.0)
    day = {
        "day": 1,
        "start_time": "09:00",
        "riding_start_time": "09:00",
        "stops": [{**_derived(39.9), "after_h": 1.995}],
    }
    lunch = {
        "kind": "meal",
        "name": "Przystań. Tu",
        "minutes": 20,
        "at_km": 39.94,
        "osm_type": lake.osm_type,
        "osm_id": lake.osm_id,
        "derived": False,
        "notes": "The rider's line.",
    }

    placed = place_day_stops(
        day,
        legs,
        leg_times,
        Discovered(places=[bar], radius_m={"food": 1200.0}, source_ids={}),
        {"meal": ["food"]},
        decided=[("stop-candidates", {"stops": [lunch]})],
    )

    meal = next(stop for stop in placed.stops if stop.get("at_km") == pytest.approx(39.904))
    rider = placed.decided[0].stop
    # 39.904 km at 20 km/h is 1.995 h of riding, 10:59.7 rounded up (D-74);
    # 39.94 km 1.997 h.
    assert meal["arrival"] == "11:00"
    # 30 minutes later, and the ride out to the bar and half the one to the
    # lake, rounded up (D-74).
    assert rider["arrival"] == "11:31"


@pytest.mark.parametrize("how", ["matched", "settled"])
@pytest.mark.parametrize("km", [10.0, 20.0, 30.0, 40.0])
def test_a_break_on_a_riders_stop_comes_first_whatever_its_mark_rounds_to(km, how):
    """They shared an arrival where ``after_h`` rounded up, at km 10 and 40."""
    shelter = _candidate("Wiata", km, offset_m=0.0, category="rest")
    mark_km = km - 1.0
    rule = {
        "kind": "rest",
        "name": "Rest stop",
        "minutes": 10.0,
        "at_km": mark_km,
        "after_h": mark_km / 15.0,
    }
    day, legs, times, decided = _sixty_km_day(("Fort", km, 20.0), stops=[rule])

    placed = place_day_stops(
        day,
        legs,
        times,
        _discovered(shelter),
        {"rest": ["rest"]},
        decided,
        speed_kmh=15.0,
        settle={0: shelter} if how == "settled" else None,
    )

    rest, fort = placed.stops
    assert (rest["name"], fort["name"]) == ("Wiata", "Fort")
    assert _minutes_of(fort["arrival"]) - _minutes_of(rest["arrival"]) == pytest.approx(10, abs=1)
    # No stop counts its own minutes: the break is there when the riding is.
    assert _minutes_of(rest["arrival"]) == pytest.approx(9 * 60 + km * 4, abs=1)


def test_two_rider_stops_at_one_position_follow_each_other_in_their_order():
    day, legs, times, decided = _sixty_km_day(("Fort", 30.0, 25.0), ("Cafe", 30.0, 15.0))

    placed = place_day_stops(day, legs, times, _discovered(), {}, decided)

    assert [(s["name"], s["arrival"]) for s in placed.stops] == [
        ("Fort", "11:00"),
        ("Cafe", "11:25"),
    ]


def test_visits_before_the_ride_keep_the_lines_order_with_rising_arrivals():
    """Listed at km 0.08 then 0.0, they printed 09:30 above 09:00."""
    day, legs, times, decided = _sixty_km_day(("Rynek", 0.08, 30.0), ("Bakery", 0.0, 10.0))

    placed = place_day_stops(day, legs, times, _discovered(), {}, decided)

    assert [(s["name"], s["arrival"]) for s in placed.stops] == [
        ("Rynek", "09:00"),
        ("Bakery", "09:30"),
    ]


@pytest.mark.parametrize("kms", [(59.92, 59.99), (59.99, 59.92)])
def test_visits_after_the_ride_follow_each_other_in_the_lines_order(kms):
    day, legs, times, decided = _sixty_km_day(
        ("Fort", 30.0, 20.0), ("Walk", kms[0], 90.0), ("Shop", kms[1], 10.0)
    )

    placed = place_day_stops(day, legs, times, _discovered(), {}, decided)

    fort, walk, shop = placed.stops
    assert (fort["name"], walk["name"], shop["name"]) == ("Fort", "Walk", "Shop")
    # Four hours of riding and the fort's 20 minutes; then the walk's 90.
    assert _minutes_of(walk["arrival"]) == pytest.approx(13 * 60 + 20, abs=1)
    assert _minutes_of(shop["arrival"]) - _minutes_of(walk["arrival"]) == pytest.approx(90, abs=1)


def test_a_shop_after_a_walk_reads_its_hours_after_the_walk():
    """A recorded run: both at 14:09, and a shop closing at 15:00 read open."""
    shop = _with_hours(_candidate("Zabka", 59.99, category="supplies"), "Mo-Su 06:00-13:30")
    day, legs, times, decided = _sixty_km_day(("Walk", 59.95, 90.0), ("Zabka", 59.99, 5.0))
    decided[0][1]["stops"][1].update(osm_type=shop.osm_type, osm_id=shop.osm_id)

    placed = place_day_stops(
        day, legs, times, _discovered(shop), {}, decided, date=dt.date(2026, 11, 20)
    )

    assert placed.stops[-1]["placement"]["hours"]["reading"] == "shut"
    assert "stop_place_mapped_shut_on_arrival" in {issue.code for issue in placed.issues}


def test_after_ride_items_arrive_when_the_riding_ends_in_line_order_with_no_detour():
    """D-39, D-86: off the bike after the ride, no detour and no riding time.

    The 2026-12-21 run's report put the Kraków old town, 17.1 min off, before
    *Riding ends*: its detour was counted as riding.
    """
    far = _candidate("Muzeum", 59.99, offset_m=1600.0, category="attraction")
    day, legs, times, decided = _sixty_km_day(("Muzeum", 59.99, 30.0), ("Rynek", 59.92, 10.0))
    decided[0][1]["stops"][0].update(osm_type=far.osm_type, osm_id=far.osm_id)

    placed = place_day_stops(day, legs, times, _discovered(far), {}, decided, speed_kmh=16.0)

    museum, square = placed.stops
    assert (museum["name"], square["name"]) == ("Muzeum", "Rynek")
    # 60 km at 15 km/h from 09:00: the riding ends at 13:00.
    assert museum["arrival"] == "13:00"
    assert museum["detour_min"] == 0.0
    assert "no detour counted" in museum["notes"]
    # The square after the museum's 30 minutes, nothing for a ride out to it.
    assert _minutes_of(square["arrival"]) - _minutes_of(museum["arrival"]) == 30


def test_the_ride_back_from_last_nights_area_comes_before_every_arrival_on_the_ride():
    """D-49, D-86: the day's first leg is the ride back to the route from the night.

    The 2026-12-21 run's day 2 started 1.08 km off the route at Rzędkowice;
    its riding end counted that leg and its ride stops did not, so each read
    about 3 min early.
    """
    day, legs, times, decided = _sixty_km_day(
        ("Kościół", 0.05, 30.0), ("Fort", 30.0, 20.0), ("Rynek", 59.95, 10.0)
    )

    def arrivals(**legs_h: float) -> list[str]:
        placed = place_day_stops(day, legs, times, _discovered(), {}, decided, **legs_h)
        return [stop["arrival"] for stop in placed.stops]

    church, fort, square = arrivals(start_leg_h=0.25, end_leg_h=0.1)

    # At the night's town, before the ride back: the day's start.
    assert church == "09:00"
    # From 09:30, the 15 min back to the route, then 2 h of riding.
    assert fort == "11:45"
    assert _minutes_of(fort) - _minutes_of(arrivals()[1]) == 15
    # The riding ends with both legs: 09:30 + 15 min + 4 h + 6 min, and the
    # fort's 20 min.
    assert square == "14:11"


def test_a_failed_category_is_not_a_searched_one():
    """D-84: a failure read as searched with none found (D-04)."""
    document = {
        "places": [],
        "categories": {
            "rest": {"radius_m": 400.0, "status": "failed"},
            "food": {"radius_m": 1200.0, "status": "ok"},
            "water": {"radius_m": 400.0, "status": "not_searched"},
        },
    }
    discovered = discovered_places(document, [])
    day = _day(_derived(20.0, kind="rest"))

    placed = _place_stops(day, discovered, {"rest": ["rest", "food", "water"]})

    search = placed.stops[0]["search"]
    assert search["categories"] == ["food"]
    assert search["not_searched"] == ["rest", "water"]
    notes = placed.stops[0]["notes"]
    assert "Not searched in this run: water" in notes
    assert "failed in this run for rest" in notes


def test_a_place_set_aside_is_found_by_its_reference_and_nowhere_else():
    """D-84: a stop matched to a set-aside place is looked up; nothing lists it."""

    def entry(osm_id, name, tags):
        return {
            "osm_type": "node",
            "osm_id": osm_id,
            "category": "attraction",
            "name": name,
            "lat": 51.47,
            "lon": 16.90,
            "at_km": 0.1,
            "offset_m": 20.0,
            "tags": tags,
        }

    kept = entry(1, "Zamek", {"historic": "castle"})
    discovered = discovered_places(
        {
            "places": [kept],
            "set_aside": [entry(9, "Smok", {"tourism": "artwork"}), {**kept, "name": "again"}],
            "categories": {"attraction": {"radius_m": 2500.0, "status": "ok"}},
        },
        [],
    )

    assert [p.osm_id for p in discovered.places] == [1]
    assert [p.osm_id for p in discovered.set_aside] == [9, 1]
    found = discovered.by_reference()
    assert set(found) == {("node", 1), ("node", 9)}
    assert found[("node", 1)].name == "Zamek"  # a kept place wins


def test_a_break_with_only_a_failed_category_claims_no_search():
    discovered = discovered_places(
        {"places": [], "categories": {"rest": {"radius_m": 400.0, "status": "failed"}}}, []
    )

    placed = _place_stops(_day(_derived(20.0, kind="rest")), discovered, {"rest": ["rest"]})

    assert placed.stops[0]["search"]["categories"] == []
    assert "was answered in this run" in placed.stops[0]["notes"]
    assert "failed in this run for rest" in placed.stops[0]["notes"]


def test_a_decline_keeps_what_failed():
    bar = _candidate("Bar", 20.1)
    discovered = replace(_discovered(bar), failed=frozenset({"rest"}))

    placed = _place_stops(
        _day(_derived(20.0)),
        discovered,
        {"meal": ["food", "rest"]},
        exclude={(bar.osm_type, bar.osm_id)},
    )

    assert "failed in this run for rest" in placed.stops[0]["notes"]
