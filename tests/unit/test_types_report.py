"""The report's content records: the stop counts and every value's provenance class (§9)."""

from __future__ import annotations

import dataclasses
import typing

import pytest

from gpx_to_trip.constants.result import FIELD_PROVENANCE
from gpx_to_trip.types import report
from gpx_to_trip.types.report import Provenance, StopCounts


def _plan(*stops: dict) -> dict:
    return {"days": [{"stops": list(stops)}]}


PLACE = {"name": "Bar"}
AREA = {"name": "Meal break, km 35.0-45.0", "span": {"count": 3}}
POSITION = {"name": "Rest stop", "derived": True}
RIDERS = {"name": "Zamek Grodno", "candidate_id": "mandatory_stops:zamek"}


def test_the_counts_tell_places_areas_and_positions_apart():
    counts = StopCounts.of(_plan(PLACE, AREA, POSITION, RIDERS))

    assert (counts.places, counts.areas, counts.positions) == (2, 1, 1)
    assert counts.rider_places == 1


def test_the_counts_say_whose_each_stop_is():
    """Whose a stop is, in the rider's terms: the line it answers, else the planner's."""
    counts = StopCounts.of(_plan(PLACE, AREA, POSITION, RIDERS))

    assert (counts.rider, counts.planner) == (1, 3)


def test_a_riders_line_resolved_to_a_position_counts_as_a_position():
    """A recorded run: "1.5h to walk around Swidnica at the end" counted as a place."""
    walk = {"name": "Swidnica", "candidate_id": "stop-1", "resolution": "position"}
    shop = {"name": "Zabka", "candidate_id": "stop-2", "resolution": "place"}

    counts = StopCounts.of(_plan(walk, shop))

    assert (counts.places, counts.positions, counts.rider_places) == (1, 1, 1)
    assert counts.rider == 2


def test_a_plan_is_area_level_only_where_the_planner_committed_to_no_place():
    assert StopCounts.of(_plan(AREA, POSITION, RIDERS)).area_level
    assert not StopCounts.of(_plan(AREA, PLACE)).area_level
    assert not StopCounts.of(_plan(POSITION)).area_level  # nothing to refine


_RECORDS = [
    cls
    for cls in vars(report).values()
    if dataclasses.is_dataclass(cls) and cls.__module__ == report.__name__
]
_CONTENT = {cls.__name__ for cls in _RECORDS}


def _holds_content(annotation: str) -> bool:
    return any(name in annotation for name in _CONTENT)


@pytest.mark.parametrize("record", _RECORDS, ids=lambda cls: cls.__name__)
def test_every_value_has_one_of_the_six_classes(record):
    """A value's class is the legend's or its own field's beside it, never both or neither.

    Its own is ``<name>_class``, the unit dropped (``avg_speed_kmh``,
    ``avg_speed_class``); a field holding other records holds no value of its own.
    """
    names = {field.name for field in dataclasses.fields(record)}
    for field in dataclasses.fields(record):
        key = f"{record.__name__}.{field.name}"
        if field.name.endswith("_class"):
            continue
        if _holds_content(str(field.type)):
            assert key not in FIELD_PROVENANCE, key
            continue
        own = f"{field.name.removesuffix('_kmh')}_class" in names
        assert (key in FIELD_PROVENANCE) != own, key
        if key in FIELD_PROVENANCE:
            assert FIELD_PROVENANCE[key] in typing.get_args(Provenance), key


def test_the_legend_names_no_field_the_records_lack():
    fields = {
        f"{cls.__name__}.{field.name}" for cls in _RECORDS for field in dataclasses.fields(cls)
    }
    assert set(FIELD_PROVENANCE) <= fields
