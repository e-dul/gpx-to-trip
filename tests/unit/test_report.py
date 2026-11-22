"""The report's granularity header and its refine section (D-16)."""

from __future__ import annotations

from datetime import date, datetime

from gpx_to_trip.models import DayPlan, Plan, PlannedStop, Source
from gpx_to_trip.report import (
    BACKUPS_HEADING,
    CLAIMS_HEADING,
    SECTIONS,
    StopCounts,
    backup_lines,
    claim_lines,
    failed_searches,
    not_searched,
    report_template,
)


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
    """A recorded run: "1.5h to walk around Swidnica at the end" counted as a place."""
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


def test_the_register_names_each_category_a_single_day_pass_did_not_search():
    """D-35: the row was the agent's prose; code writes it, as the notice."""
    statuses = {
        "overnight": "not_searched",
        "water": "not_searched",
        "food": "ok",
        "supplies": "ok",
        "attraction": "ok",
        "rest": "ok",
        "toilets": "not_searched",
        "natural": "ok",
        "settlement": "empty",
    }
    rows = not_searched({"categories": {name: {"status": s} for name, s in statuses.items()}})

    text = report_template("run", 1, "plans/plan-v1.json", 1, [], None, rows)

    register = text.split("## Source register", 1)[1].split("## ", 1)[0]
    assert [name for name, _ in rows] == ["overnight", "water", "toilets"]
    for name in ("overnight", "water", "toilets"):
        assert f"- Not searched: {name} (" in register
    for name in ("food", "supplies", "attraction", "rest", "natural", "settlement"):
        assert f"Not searched: {name} " not in register
    # The marker no longer asks the prose for them.
    assert "as not searched rather than none found" not in register


def test_a_register_whose_pass_is_not_found_says_so_rather_than_naming_none():
    text = report_template("run", 1, None, None, [], None, None)

    assert "which categories it did not search is not stated here" in text


def test_the_backups_are_written_per_stretch_by_code_and_unknown_stays_unknown():
    """D-88: the report lists the backups; the agent does not type them."""
    plan = {
        "days": [
            {
                "day": 1,
                "backups": [
                    {
                        "from_km": 0.0,
                        "to_km": 31.5,
                        "found": 4,
                        "places": [
                            {
                                "category": "supplies",
                                "name": "Dino",
                                "at_km": 22.3,
                                "detour_min": 1.2,
                                "source_id": "osm-node-1",
                            },
                            {
                                "category": "food",
                                "name": None,
                                "what": "amenity=cafe",
                                "at_km": 24.0,
                                "detour_min": None,
                                "source_id": "osm-node-2",
                            },
                        ],
                    },
                    {"from_km": 31.5, "to_km": 64.7, "found": 0, "places": []},
                ],
            },
            {"day": 2},
        ]
    }

    lines = backup_lines(plan)

    assert lines[0] == (
        "- Day 1, km 0–31.5: 4 found — Dino (supplies, km 22.3, 1 min out and back); "
        "amenity=cafe (food, km 24.0); and 2 more."
    )
    assert lines[1] == "- Day 1, km 31.5–64.7: no food or supplies discovered."
    assert lines[2].startswith("- Day 2: not computed") and "unknown, not none" in lines[2]
    report = report_template("r", 1, "plans/plan-v1.json", 1, [], backups=lines)
    assert f"## {BACKUPS_HEADING}" in report
    assert report.index(f"## {SECTIONS[0][0]}") < report.index(f"## {BACKUPS_HEADING}")
    assert report.index(f"## {BACKUPS_HEADING}") < report.index(f"## {SECTIONS[1][0]}")


def test_each_researched_stop_is_marked_by_the_checks_verdict():
    """D-29: a lead reaches the report marked as one, by code, not by the prose."""
    official = Source(
        id="op",
        title="Operator",
        tier="official",
        retrieved_at=datetime(2026, 11, 1, 12, 0),
        applies_to="2026-11-05",
    )
    osm = Source(id="osm-1", title="Overpass query", tier="crowd_sourced")
    stops = [
        PlannedStop(name="Zamek", kind="attraction", at_km=12.0, source_ids=["op"]),
        PlannedStop(name="Sklep", kind="resupply", at_km=30.0, source_ids=["osm-1"]),
        PlannedStop(name="Bar", kind="meal", at_km=40.0),
        PlannedStop(name="Rest stop", kind="rest", at_km=20.0, derived=True),
        PlannedStop(name="Bardo", kind="attraction", candidate_id="c", resolution="position"),
    ]
    plan = Plan.model_validate(
        {
            "title": "t",
            "request": {"title": "t", "track": "t.gpx", "default_start_time": "09:00"},
            "days": [
                DayPlan(
                    day=1,
                    date=date(2026, 11, 5),
                    start_km=0.0,
                    end_km=60.0,
                    distance_km=60.0,
                    stops=stops,
                ).model_dump()
            ],
            "sources": [official.model_dump(), osm.model_dump()],
        }
    )

    lines = claim_lines(plan)

    assert lines == [
        "- Day 1, Zamek (km 12.0): verified for the day by an official source; cites official.",
        "- Day 1, Sklep (km 30.0): a lead, not verified for the day; cites crowd_sourced.",
        "- Day 1, Bar (km 40.0): no source cited.",
    ]
    report = report_template("r", 1, "plans/plan-v1.json", 1, [], backups=[], claims=lines)
    assert report.index(f"## {BACKUPS_HEADING}") < report.index(f"## {CLAIMS_HEADING}")
    assert report.index(f"## {CLAIMS_HEADING}") < report.index(f"## {SECTIONS[1][0]}")


def test_a_report_names_a_plan_without_a_passing_verdict_and_one_without_a_plan():
    from gpx_to_trip.report import report_issues

    (none,) = report_issues("runs/r", None, None, None)
    (unvalidated,) = report_issues("runs/r", "plans/plan-v2.json", 2, None)
    (failed,) = report_issues(
        "runs/r", "plans/plan-v2.json", 2, {"path": "validation/v-1.json", "status": "fail"}
    )

    assert none.code == "report_names_no_plan"
    assert unvalidated.code == failed.code == "report_plan_unvalidated"
    assert "status fail" in failed.message
    assert report_issues("runs/r", "plans/plan-v2.json", 2, {"path": "v", "status": "warn"}) == []


def test_a_report_version_lists_its_sections_and_markers():
    from gpx_to_trip.report import report_sections

    sections, markers = report_sections(StopCounts(areas=1), ["b"], None)

    assert sections == [
        *(heading for heading, _ in SECTIONS),
        "To refine with the rider",
        BACKUPS_HEADING,
    ]
    assert markers == len(SECTIONS) + 1
    assert report_sections(None, None, None) == ([h for h, _ in SECTIONS], len(SECTIONS))


def test_the_register_names_a_failed_category_apart_from_one_not_searched():
    document = {"categories": {"rest": {"status": "failed"}, "water": {"status": "not_searched"}}}

    text = report_template(
        "run",
        1,
        None,
        None,
        [],
        unsearched=not_searched(document),
        failed=failed_searches(document),
    )

    assert "- Not searched: water (" in text
    assert "- Search failed: rest (" in text
    assert "Not searched: rest" not in text


def test_the_backups_say_a_failed_category_is_unknown_not_none():
    plan = {"days": [{"day": 1, "backups": [{"from_km": 0, "to_km": 9, "found": 0}]}]}

    assert any("food" in line and "unknown" in line for line in backup_lines(plan, ["food"]))
    assert not any("unknown" in line for line in backup_lines(plan))
