"""The report's granularity header and its refine section (slice 7e task 18)."""

from __future__ import annotations

from gpx_to_trip.report import SECTIONS, StopCounts, report_template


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


def test_a_riders_line_resolved_to_a_position_counts_as_a_position():
    """Slice 7e run 2: "1.5h to walk around Swidnica at the end" counted as a place."""
    walk = {"name": "Swidnica", "candidate_id": "stop-1", "resolution": "position"}
    shop = {"name": "Zabka", "candidate_id": "stop-2", "resolution": "place"}

    counts = StopCounts.of(_plan(walk, shop))

    assert (counts.places, counts.positions, counts.rider_places) == (1, 1, 1)


def test_a_plan_is_area_level_only_where_the_planner_committed_to_no_place():
    assert StopCounts.of(_plan(AREA, POSITION, RIDERS)).area_level
    assert not StopCounts.of(_plan(AREA, PLACE)).area_level
    assert not StopCounts.of(_plan(POSITION)).area_level  # nothing to refine


def test_the_header_states_the_granularity_and_an_area_plan_says_what_it_is():
    text = report_template("run", 1, "plans/plan-v1.json", 1, [], StopCounts.of(_plan(AREA)))

    assert "- Stops: 0 place(s), 1 area(s), 0 position(s)" in text
    assert "An area-level recommendation, offered as a starting point" in text
    assert "## To refine with the rider" in text


def test_a_plan_with_no_area_has_no_refine_section():
    text = report_template("run", 1, "plans/plan-v1.json", 1, [], StopCounts.of(_plan(PLACE)))

    assert "## To refine with the rider" not in text
    assert "area-level" not in text
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Notice",
        *(f"## {heading}" for heading, _ in SECTIONS),
    ]
