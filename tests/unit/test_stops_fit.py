"""Tests for pricing a draft of stops: each stop's cost, and the day built with each prefix (D-68)."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _place

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.stages import StopFit
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
)
from gpx_to_trip.models.stops import DenseArea, candidate_id
from gpx_to_trip.reach import detour_min
from gpx_to_trip.stops.fit import drafted_candidates, price_stops
from gpx_to_trip.types.result import Refusal

SPEED = 20.0
DAY = DayPlan(day=1, start_km=0.0, end_km=60.0, distance_km=60.0)
PALACE = _place(20.0, "attraction", osm_id=11, name="Palace A", offset_m=1050.0)
CHURCH = _place(30.0, "attraction", osm_id=12, name="Church B", offset_m=200.0)


def _fit(*stops, agreed=None) -> StopFit:
    return StopFit(day=1, agreed_minutes=agreed, stops=list(stops))


def test_each_stop_costs_its_minutes_and_its_detour():
    palace, church, viewpoint = price_stops(
        _fit(
            {"place": "node/11", "minutes": 10},
            {"place": "node/12", "minutes": 5},
            {"at_km": 40.0, "minutes": 10, "name": "Viewpoint C"},
            agreed=30,
        ),
        DAY,
        True,
        [PALACE, CHURCH],
        SPEED,
    )

    assert palace.name == "Palace A"
    assert palace.detour_min == detour_min(PALACE, SPEED) and round(palace.detour_min, 1) == 6.3
    assert church.cost_min == 5 + detour_min(CHURCH, SPEED)
    assert viewpoint.detour_min == 0 and viewpoint.cost_min == 10


def _line(osm_id: int) -> StopCandidate:
    line = f"Stop at place {osm_id}, 10 min"
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(field="mandatory_stops", line=line, kind="attraction", minutes=10),
        outcome=PlaceResolution(
            osm_type="node", osm_id=osm_id, category="attraction", at_km=20.0, offset_m=1050.0
        ),
    )


def test_each_prefix_of_the_draft_joins_the_days_stops_and_a_held_place_is_one_stop():
    """A draft stop at a place a line already resolved to stands in for that line."""
    held, other = _line(11), _line(13)
    stops = price_stops(
        _fit({"place": "node/11", "minutes": 15}, {"at_km": 40.0, "minutes": 5}),
        DAY,
        True,
        [PALACE, CHURCH],
        SPEED,
    )

    none, first, both = drafted_candidates(stops, [held, other], [PALACE, CHURCH])

    assert none == [held, other]
    assert [c.candidate_id for c in first[:1]] == [other.candidate_id]
    assert first[-1].reading.minutes == 15 and first[-1].outcome.osm_id == 11
    assert len(both) == 3 and both[-1].outcome.at_km == 40.0
    assert len({c.candidate_id for c in both}) == 3


def test_a_place_off_the_pass_and_a_stop_outside_the_day_are_refused():
    with pytest.raises(Refusal) as unknown:
        price_stops(_fit({"place": "node/99", "minutes": 5}), DAY, True, [PALACE], SPEED)
    assert unknown.value.code == "fit_stop_place_unknown"
    with pytest.raises(Refusal) as outside:
        price_stops(_fit({"at_km": 61.0, "minutes": 5}), DAY, True, [], SPEED)
    assert outside.value.code == "fit_stop_outside_the_day"


def test_a_stop_names_a_place_or_a_kilometre_never_both():
    with pytest.raises(ValueError, match="exactly one"):
        StopFit(day=1, stops=[{"place": "node/11", "at_km": 3.0, "minutes": 5}])


def test_a_stop_at_a_days_end_km_is_the_days_only_on_the_last_day():
    """The end km is the next day's start: priced there, it would be placed on the next."""
    with pytest.raises(Refusal) as next_days:
        price_stops(_fit({"at_km": 60.0, "minutes": 5}), DAY, False, [], SPEED)
    assert next_days.value.code == "fit_stop_outside_the_day"
    assert "the next day's start" in next_days.value.message

    (last,) = price_stops(_fit({"at_km": 60.0, "minutes": 5}), DAY, True, [], SPEED)
    (start,) = price_stops(_fit({"at_km": 0.0, "minutes": 5}), DAY, False, [], SPEED)
    assert (last.at_km, start.at_km) == (60.0, 0.0)


def test_a_dense_area_drafted_again_stands_in_for_the_line_the_rider_took():
    """Priced by the ref of its nearest sight, the id its figures give (D-83)."""
    line = "1 h in the old town"
    area = DenseArea(ref="node/11", from_km=20.0, to_km=20.4, sights=7, offset_m=1050.0)
    taken = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, kind="attraction", minutes=60, dense_area="node/11"
        ),
        outcome=PositionResolution(at_km=20.0, area=area),
    )
    stops = price_stops(
        _fit({"place": "node/11", "minutes": 45}), DAY, True, [PALACE, CHURCH], SPEED
    )

    _, drafted = drafted_candidates(stops, [taken], [PALACE, CHURCH])
    assert [c.reading.minutes for c in drafted] == [45]
