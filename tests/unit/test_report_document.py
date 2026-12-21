"""The whole report: header, notice, code's sections, and the agent's where its prose holds them (D-16)."""

from __future__ import annotations

import dataclasses

from helpers.report_helpers import content, written_plan

from gpx_to_trip.constants.result import (
    BACKUPS_HEADING,
    DECISIONS_HEADING,
    LEFT_OUT_HEADING,
    REGISTER_HEADING,
    SECTIONS,
    TRIP_HEADING,
)
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.report.document import report_sections, report_template
from gpx_to_trip.types.report import Metadata, StopCounts

_UNREAD = content(None)


def _counted(counts: StopCounts):
    """A report on a plan that could not be read, its stops counted as ``counts``."""
    return dataclasses.replace(_UNREAD, stops=counts)


def test_the_header_states_the_granularity_and_an_area_plan_says_what_it_is():
    text = report_template(_counted(StopCounts(areas=1)))

    assert "- Stops: 0 place(s), 1 area(s), 0 position(s)" in text
    assert "An area-level recommendation, offered as a starting point" in text
    # Code writes an area stop whole under its day: no section asks the agent for it.
    assert "To refine with the rider" not in text


def test_a_plan_with_no_area_has_no_refine_section():
    text = report_template(_counted(StopCounts(places=1)))

    assert "## To refine with the rider" not in text
    assert "area-level" not in text
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Notice",
        *(f"## {heading}" for heading in SECTIONS),
    ]


def test_the_register_names_each_category_not_searched_or_failed():
    """D-35: the row was the agent's prose; code writes it, as the notice."""
    document = {
        "categories": {
            "overnight": {"status": "not_searched"},
            "water": {"status": "not_searched"},
            "food": {"status": "ok"},
            "rest": {"status": "failed"},
        }
    }

    text = report_template(content(None, document))

    register = text.split("## Source register", 1)[1].split("## ", 1)[0]
    assert "- Not searched: overnight (" in register and "- Not searched: water (" in register
    assert "- Search failed: rest (" in register
    assert "Not searched: food" not in register and "Not searched: rest" not in register


def test_a_register_whose_pass_is_not_found_says_so_rather_than_naming_none():
    text = report_template(content(None, metadata=Metadata("run", None, None, ())))

    assert "which categories it did not search is not stated here" in text
    assert "- Plan version: none saved" in text


_CODES = [
    SECTIONS[0],
    BACKUPS_HEADING,
    TRIP_HEADING,
    SECTIONS[1],
    REGISTER_HEADING,
    SECTIONS[3],
]


def _headings(text: str) -> list[str]:
    return [line[3:] for line in text.splitlines() if line.startswith("## ")]


def test_without_prose_the_report_is_codes_sections_and_nothing_to_edit():
    built = content(written_plan())

    text = report_template(built)

    assert "TO WRITE" not in text and "<!--" not in text
    assert _headings(text) == ["Notice", *_CODES]
    assert report_sections(built) == _CODES
    assert "- The agent's content: none" in text


def test_the_agents_sections_stand_where_its_prose_holds_them():
    prose = ReportProse(
        plan_version=1,
        intro="A day to the lake.",
        decisions="The castle before lunch.",
        judgement="It arrives somewhere.",
        left_out=["The chapel: a steep climb."],
    )
    built = dataclasses.replace(
        content(written_plan(), prose=prose),
        metadata=Metadata("run", 1, "plans/plan-v1.json", (), "report-prose-v1.json"),
    )

    text = report_template(built)

    sections = [
        SECTIONS[0],
        DECISIONS_HEADING,
        BACKUPS_HEADING,
        TRIP_HEADING,
        SECTIONS[1],
        LEFT_OUT_HEADING,
        REGISTER_HEADING,
        SECTIONS[3],
    ]
    assert _headings(text) == ["Notice", *sections]
    assert report_sections(built) == sections
    assert text.index("A day to the lake.") < text.index("## Notice")
    assert "- The agent's content: `report-prose-v1.json`" in text
    trip = text.split(f"## {TRIP_HEADING}", 1)[1].split("\n## ", 1)[0]
    assert trip.rstrip().endswith("It arrives somewhere.")
    assert "- The chapel: a steep climb." in text


def test_a_section_the_prose_leaves_out_has_no_heading():
    built = content(written_plan(), prose=ReportProse(plan_version=1, judgement="Fine."))

    assert report_sections(built) == _CODES


def test_a_report_on_no_plan_says_each_section_has_nothing_to_show():
    text = report_template(_UNREAD)

    assert report_sections(_UNREAD) == list(SECTIONS)
    assert text.count("Nothing to show") == len(SECTIONS)
