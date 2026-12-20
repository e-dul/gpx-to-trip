"""The report's sections laid out from the content core, each figure the plan's (D-13)."""

from __future__ import annotations

from helpers.report_helpers import content, written_plan

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.report.markdown import (
    assumption_lines,
    backup_lines,
    checklist_lines,
    day_lines,
    source_lines,
)

_STRETCHES = [
    {
        "from_km": 0.0,
        "to_km": 31.5,
        "found": 4,
        "places": [
            {
                "category": "supplies",
                "name": "Dino",
                "at_km": 22.3,
                "delta_km": 22.3,
                "offset_m": 10.0,
                "detour_min": 1.2,
                "osm_type": "node",
                "osm_id": 1,
            },
            {
                "category": "food",
                "name": None,
                "what": "amenity=cafe",
                "at_km": 24.0,
                "delta_km": 24.0,
                "offset_m": 10.0,
                "detour_min": None,
                "osm_type": "node",
                "osm_id": 2,
            },
        ],
    },
    {"from_km": 31.5, "to_km": 64.7, "found": 0, "places": []},
]


def _with_backups(first, second=None) -> Plan:
    """The written plan as two days, the first with ``first`` as its backups."""
    plan = written_plan().model_dump(mode="json")
    day = plan["days"][0]
    plan["days"] = [
        {**day, "backups": first},
        {**day, "day": 2, "backups": second, "stops": []},
    ]
    return Plan.model_validate(plan)


def test_the_backups_are_written_per_stretch_and_unknown_stays_unknown():
    """D-88: the report lists the backups; the agent does not type them."""
    lines = backup_lines(content(_with_backups(_STRETCHES)))

    assert lines[0] == (
        "- Day 1, km 0–31.5: 4 found — Dino (supplies, km 22.3, 1 min out and back); "
        "amenity=cafe (food, km 24.0); and 2 more."
    )
    assert lines[1] == "- Day 1, km 31.5–64.7: no food or supplies discovered."
    assert lines[2].startswith("- Day 2: not computed") and "unknown, not none" in lines[2]


def test_the_backups_say_a_failed_category_is_unknown_not_none():
    plan = _with_backups([{"from_km": 0, "to_km": 9, "found": 0}], [])
    failed = {"categories": {"food": {"status": "failed"}}}

    unknown = backup_lines(content(plan, failed, backup_categories=("food",)))

    assert any("food" in line and "unknown" in line for line in unknown)
    assert not any("unknown" in line for line in backup_lines(content(plan)))


def test_the_plan_section_quotes_the_figures_and_escapes_a_cell():
    text = "\n".join(day_lines(content(written_plan())))

    assert "### Day 1 — Saturday 28 November 2026" in text
    assert "your stated 19 km/h average" in text
    assert "riding done by 14:55, the day done by 16:30" in text
    assert "With the 10-min buffer" in text
    assert "at most 80 km; done by 16:40" in text
    assert "civil dusk 16:31" in text and "after civil dusk" not in text
    assert "| 10:46 | 19.6 | Example \\| Castle | 25 *(source-reported)* |" in text
    assert "| period not stated (official) |" in text
    assert "Example Lake meal *(after the ride)*" in text


def test_a_position_stop_is_named_by_what_it_is_for():
    """Run 20261207T162340Z: a meal and a walk both read "Świdnica" in the table."""
    plan = written_plan()
    stops = plan.days[0].stops
    town = {"name": "Świdnica", "at_km": 64.7, "resolution": "position", "minutes": 30}
    stops[3] = stops[3].model_copy(update={**town, "kind": "meal"})
    stops.append(stops[3].model_copy(update={**town, "kind": "attraction", "arrival": "15:15"}))

    text = "\n".join(day_lines(content(plan)))

    assert "| Meal in Świdnica *(after the ride)* |" in text
    assert "| Time in Świdnica *(after the ride)* |" in text


def test_a_day_whose_riding_ends_after_dusk_says_so():
    plan = written_plan()
    plan.days[0].schedule["finish_time"] = "16:45"

    assert "Riding ends after civil dusk" in "\n".join(day_lines(content(plan)))


def test_the_other_sections_are_the_plans_own():
    built = content(written_plan())

    assert "- [ ] Check the forecast for Saturday 28 November 2026." in checklist_lines(
        built.checklist
    )
    assert "- Whether the café opens on 28 November." in assumption_lines(built.assumptions)
    assert any(
        "Example Castle - visiting; example.org; official" in line
        for line in source_lines(built.register)
    )
