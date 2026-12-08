"""The report's granularity header and its refine section (D-16)."""

from __future__ import annotations

from datetime import date, datetime

from gpx_to_trip.constants.result import BACKUPS_HEADING, CLAIMS_HEADING, SECTIONS
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.report import (
    backup_lines,
    claim_lines,
    failed_searches,
    not_searched,
    report_template,
)
from gpx_to_trip.types.result import StopCounts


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
                                "osm_type": "node",
                                "osm_id": 1,
                            },
                            {
                                "category": "food",
                                "name": None,
                                "what": "amenity=cafe",
                                "at_km": 24.0,
                                "detour_min": None,
                                "osm_type": "node",
                                "osm_id": 2,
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


# --- the sections code writes from the plan -----------------------------------


def _written_plan() -> Plan:
    """A day as save-plan writes one: its schedule, a stop each side of the riding."""
    schedule = {
        "start_time": "09:00",
        "riding_start_time": "09:30",
        "riding_time_h": 3.5,
        "stop_time_h": 0.75,
        "buffer_h": 1 / 6,
        "end_arrival": "14:45",
        "finish_time": "14:55",
        "day_end_time": "16:30",
        "assumptions": {
            "off_ride": {
                "before_ride_minutes": 30,
                "after_ride_minutes": 40,
                "ride_from_km": 0.0,
                "ride_to_km": 64.7,
                "tolerance_km": 0.1,
            }
        },
        "daylight": {
            "known": True,
            "sunrise": "07:27",
            "sunset": "15:53",
            "civil_dusk": "16:31",
        },
    }
    return Plan.model_validate(
        {
            "title": "Example Town to Example Lake",
            "request": {
                "title": "t",
                "track": "t.gpx",
                "default_start_time": "09:00:00",
                "limits": {"max_distance_km": 80, "max_finish_time": "16:40:00"},
            },
            "pacing": {"speed": {"avg_speed_kmh": 19.0}, "sources": {"avg_speed_kmh": "request"}},
            "days": [
                {
                    "day": 1,
                    "date": "2026-11-28",
                    "start_km": 0.0,
                    "end_km": 64.7,
                    "distance_km": 64.7,
                    "ascent_m": 838,
                    "schedule": schedule,
                    "boundary_reason": "The route ends in Example Town.",
                    "assumptions": ["The average includes the climbs."],
                    "uncertainties": ["Whether the café opens on 28 November."],
                    "stops": [
                        {
                            "name": "Example Town walk",
                            "at_km": 0.0,
                            "arrival": "09:00",
                            "duration_min": 30,
                            "minutes_origin": "rider",
                        },
                        {
                            "name": "Example | Castle",
                            "at_km": 19.6,
                            "arrival": "10:46",
                            "duration_min": 25,
                            "minutes_origin": "source",
                            "detour_min": 0.3,
                            "source_ids": ["castle-official"],
                        },
                        {
                            "name": "Rest stop",
                            "at_km": 40.0,
                            "arrival": "12:30",
                            "duration_min": 20,
                            "minutes_origin": "effort",
                            "derived": True,
                        },
                        {
                            "name": "Example Lake meal",
                            "at_km": 64.7,
                            "arrival": "14:45",
                            "duration_min": 40,
                            "minutes_origin": "rider",
                        },
                    ],
                }
            ],
            "sources": [
                {
                    "id": "castle-official",
                    "title": "Example Castle - visiting",
                    "publisher": "example.org",
                    "url": "https://example.org/castle",
                    "retrieved_at": "2026-11-23T10:00:00Z",
                    "tier": "official",
                },
            ],
            "assumptions": ["Time zone Europe/Warsaw."],
            "verification_tasks": ["Check the forecast for Saturday 28 November 2026."],
        }
    )


def test_each_stop_is_one_row_with_the_plans_own_arrival_and_minutes():
    from gpx_to_trip.report import day_contents

    (day,) = day_contents(_written_plan())

    assert [(r.arrival, r.minutes) for r in day.stops] == [
        ("09:00", 30),
        ("10:46", 25),
        ("12:30", 20),
        ("14:45", 40),
    ]
    # Before and after the riding is the schedule's off-ride window, read.
    assert [r.riding for r in day.stops] == ["before", "during", "during", "after"]
    # A rider's minutes carry no mark; the legend says so.
    assert [r.minutes_class for r in day.stops] == [None, "source-reported", "estimated", None]
    # An official page with no period cannot verify the day (D-29).
    assert day.stops[1].research == "period not stated (official)"
    assert day.stops[2].research is None  # a rule-placed stop makes no claim
    assert (day.end_arrival, day.finish_time, day.day_end_time) == ("14:45", "14:55", "16:30")


def test_a_position_stop_is_named_by_what_it_is_for():
    """Run 20261207T162340Z: a meal and a walk both read "Świdnica" in the table."""
    from gpx_to_trip.report import day_contents

    plan = _written_plan()
    stops = plan.days[0].stops
    town = {"name": "Świdnica", "at_km": 64.7, "resolution": "position", "duration_min": 30}
    stops[3] = stops[3].model_copy(update={**town, "kind": "meal"})
    stops.append(stops[3].model_copy(update={**town, "kind": "attraction", "arrival": "15:15"}))

    (day,) = day_contents(plan)

    assert [r.name for r in day.stops[3:]] == ["Meal in Świdnica", "Time in Świdnica"]
    assert day.stops[1].name == "Example | Castle"  # a place keeps its name


def test_the_written_plan_section_quotes_the_figures_and_escapes_a_cell():
    from gpx_to_trip.report import day_lines

    text = "\n".join(day_lines(_written_plan()))

    assert "### Day 1 — Saturday 28 November 2026" in text
    assert "your stated 19 km/h average" in text
    assert "riding done by 14:55, the day done by 16:30" in text
    assert "With the 10-min buffer" in text
    assert "at most 80 km; done by 16:40" in text
    assert "civil dusk 16:31" in text and "after civil dusk" not in text
    assert "| 10:46 | 19.6 | Example \\| Castle | 25 *(source-reported)* |" in text
    assert "Example Lake meal *(after the ride)*" in text


def test_the_written_sections_carry_nothing_internal():
    """Procedure §9: no check code, requirement or decision id, or path in the report."""
    import re

    from gpx_to_trip.report import WrittenContent

    written = WrittenContent.of(_written_plan())
    text = "\n".join([*written.plan, *written.assumptions, *written.sources, *written.checklist])

    assert not re.search(r"\b[DRA]-\d", text)
    assert "castle-official" not in text and "runs/" not in text
    assert "- [ ] Check the forecast for Saturday 28 November 2026." in written.checklist
    assert "- Whether the café opens on 28 November." in written.assumptions
    assert any(
        "Example Castle - visiting; example.org; official" in line for line in written.sources
    )


def test_with_written_content_only_the_two_prose_markers_are_left():
    from gpx_to_trip.constants.result import MARKER, WRITTEN_MARKERS
    from gpx_to_trip.report import WrittenContent, report_sections

    plan = _written_plan()
    text = report_template(
        "r",
        1,
        "plans/plan-v1.json",
        1,
        [],
        backups=[],
        claims=[],
        written=WrittenContent.of(plan),
    )

    assert text.count("TO WRITE") == len(WRITTEN_MARKERS) == 2
    for intent in WRITTEN_MARKERS.values():
        assert MARKER.format(intent) in text
    # The headings and their order are the template's whatever writes them.
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Notice",
        f"## {SECTIONS[0][0]}",
        f"## {BACKUPS_HEADING}",
        f"## {CLAIMS_HEADING}",
        *(f"## {heading}" for heading, _ in SECTIONS[1:]),
    ]
    assert report_sections(None, [], [], True)[1] == 2


def test_a_day_whose_riding_ends_after_dusk_says_so():
    from gpx_to_trip.report import day_lines

    plan = _written_plan()
    plan.days[0].schedule["finish_time"] = "16:45"

    assert "Riding ends after civil dusk" in "\n".join(day_lines(plan))
