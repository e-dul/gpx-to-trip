"""The whole report: header, notice, headings, and a marker only where prose must answer (D-16)."""

from __future__ import annotations

import dataclasses

from helpers.report_helpers import content, written_plan

from gpx_to_trip.constants.result import (
    BACKUPS_HEADING,
    CLAIMS_HEADING,
    MARKER,
    SECTIONS,
    TRIP_HEADING,
    WRITTEN_MARKERS,
)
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
    assert "## To refine with the rider" in text


def test_a_plan_with_no_area_has_no_refine_section():
    text = report_template(_counted(StopCounts(places=1)))

    assert "## To refine with the rider" not in text
    assert "area-level" not in text
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Notice",
        *(f"## {heading}" for heading, _ in SECTIONS),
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


def test_with_the_plan_read_only_the_prose_markers_are_left_in_the_template_order():
    built = content(written_plan())

    text = report_template(built)

    assert text.count("TO WRITE") == len(WRITTEN_MARKERS) + 1
    for intent in WRITTEN_MARKERS.values():
        assert MARKER.format(intent) in text
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Notice",
        f"## {SECTIONS[0][0]}",
        f"## {BACKUPS_HEADING}",
        f"## {CLAIMS_HEADING}",
        f"## {TRIP_HEADING}",
        *(f"## {heading}" for heading, _ in SECTIONS[1:]),
    ]
    sections, markers = report_sections(built)
    assert sections == [
        *(heading for heading, _ in SECTIONS),
        BACKUPS_HEADING,
        CLAIMS_HEADING,
        TRIP_HEADING,
    ]
    assert markers == len(WRITTEN_MARKERS) + 1


def test_a_report_on_no_plan_marks_every_section():
    assert report_sections(_UNREAD) == ([h for h, _ in SECTIONS], len(SECTIONS))
