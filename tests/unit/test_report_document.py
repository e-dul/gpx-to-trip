"""The whole report: header, notice, code's sections, the agent's where its prose holds them, metadata last (D-16)."""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import re
from pathlib import Path

import pytest
from helpers.report_helpers import content, written_plan

from gpx_to_trip.constants.result import (
    ABOUT_HEADING,
    ASSUMPTIONS_HEADING,
    BACKUPS_HEADING,
    CHECKLIST_HEADING,
    DECISIONS_HEADING,
    LEFT_OUT_HEADING,
    PLAN_HEADING,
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

    assert "- Stops: " not in text
    assert "An area-level recommendation, offered as a starting point" in text
    assert text.index("area-level") < text.index("## Notice")
    # Code writes an area stop whole under its day: no section asks the agent for it.
    assert "To refine with the rider" not in text


def test_a_plan_with_no_area_has_no_refine_section():
    text = report_template(_counted(StopCounts(places=1)))

    assert "## To refine with the rider" not in text
    assert "area-level" not in text
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## Notice",
        *(f"## {heading}" for heading in SECTIONS),
        f"## {ABOUT_HEADING}",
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
    TRIP_HEADING,
    PLAN_HEADING,
    CHECKLIST_HEADING,
    ASSUMPTIONS_HEADING,
    BACKUPS_HEADING,
    REGISTER_HEADING,
    ABOUT_HEADING,
]


def _headings(text: str) -> list[str]:
    return [line[3:] for line in text.splitlines() if line.startswith("## ")]


def test_without_prose_the_report_is_codes_sections_and_nothing_to_edit():
    built = content(written_plan())

    text = report_template(built)

    assert "TO WRITE" not in text and "<!--" not in text
    assert _headings(text) == ["Notice", *_CODES]
    assert report_sections(built) == _CODES
    assert text.rstrip().endswith("- The agent's content: none.")


def test_the_agents_sections_stand_where_its_prose_holds_them():
    prose = ReportProse(
        plan_version=1,
        intro="A day to the lake.",
        decisions=["The castle before lunch."],
        judgement="It arrives somewhere.",
        left_out=["The chapel: a steep climb."],
    )
    built = dataclasses.replace(
        content(written_plan(), prose=prose),
        metadata=Metadata("run", 1, "plans/plan-v1.json", (), "report-prose-v1.json"),
    )

    text = report_template(built)

    sections = [
        TRIP_HEADING,
        PLAN_HEADING,
        DECISIONS_HEADING,
        CHECKLIST_HEADING,
        ASSUMPTIONS_HEADING,
        LEFT_OUT_HEADING,
        BACKUPS_HEADING,
        REGISTER_HEADING,
        ABOUT_HEADING,
    ]
    assert _headings(text) == ["Notice", *sections]
    assert report_sections(built) == sections
    assert text.index("A day to the lake.") < text.index("## Notice")
    assert "- The agent's content: `report-prose-v1.json`." in text
    trip = text.split(f"## {TRIP_HEADING}", 1)[1].split("\n## ", 1)[0]
    assert trip.rstrip().endswith("It arrives somewhere.")
    assert "- The chapel: a steep climb." in text


def test_a_section_the_prose_leaves_out_has_no_heading():
    built = content(written_plan(), prose=ReportProse(plan_version=1, judgement="Fine."))

    assert report_sections(built) == _CODES


def test_a_report_on_no_plan_says_each_section_has_nothing_to_show():
    text = report_template(_UNREAD)

    assert report_sections(_UNREAD) == [*SECTIONS, ABOUT_HEADING]
    assert text.count("Nothing to show") == len(SECTIONS)


def test_the_metadata_closes_the_report_and_nothing_before_it_names_the_run():
    """§9: no run id, path or tool version where the rider reads."""
    built = dataclasses.replace(
        content(written_plan(), prose=ReportProse(plan_version=1, intro="A day out.")),
        metadata=Metadata(
            "20261221T100000Z-route",
            1,
            "plans/plan-v1.json",
            ("input/request-record-v1.json",),
            "report-prose-v2.json",
            tool_version="9.9.9",
            written_at=dt.datetime(2026, 12, 21, 15, 2, tzinfo=dt.UTC),
            validation_path="validation/validation-001.json",
            validation_status="pass",
        ),
    )

    text = report_template(built)

    rider, about = text.split(f"## {ABOUT_HEADING}")
    for internal in ("20261221T100000Z-route", "plans/", "validation/", "input/", "9.9.9", ".json"):
        assert internal not in rider, internal
    assert about.strip().splitlines() == [
        "- Run `20261221T100000Z-route`, written by gpx-to-trip 9.9.9 on 2026-12-21 15:02 UTC.",
        (
            "- Plan version 1 (`plans/plan-v1.json`), validated: pass "
            "(`validation/validation-001.json`)."
        ),
        "- Built from: `input/request-record-v1.json`.",
        (
            "- The agent's content: `report-prose-v2.json`; not written: the decisions and "
            "trade-offs, the judgement of the trip, what was considered and left out."
        ),
    ]


def test_the_agents_text_is_shown_as_written_and_its_lists_kept():
    """Markup left in the prose is taken out or escaped: no heading, tag or table cell opens."""
    prose = ReportProse(
        plan_version=1,
        intro="# Not a heading | <b>bold</b> *really*",
        judgement="Two reasons:\n1. First, the castle.\n- The lake: _later_.\n\nA second paragraph.",
        decisions=["- The castle: *first*.", "The lake | <i>last</i>."],
        left_out=["[a link](http://x) and `code`"],
    )

    text = report_template(content(written_plan(), prose=prose))

    assert "Not a heading \\| \\<b\\>bold\\</b\\> really" in text
    judgement = "Two reasons:\n\n1. First, the castle.\n\n- The lake: later.\n\nA second paragraph."
    assert judgement in text
    # A decision an item, its own marker and markup taken out.
    decisions = text.split(f"## {DECISIONS_HEADING}", 1)[1].split("\n## ", 1)[0]
    assert decisions.strip().splitlines() == [
        "- The castle: first.",
        "- The lake \\| \\<i\\>last\\</i\\>.",
    ]
    assert "- a link (http://x) and code" in text
    assert [line for line in text.splitlines() if line.startswith("#")] == [
        line for line in text.splitlines() if line.startswith(("# Trip", "## ", "### "))
    ]


def test_nothing_internal_reaches_the_riders_part_of_the_report():
    """§9: no decision id, tier code or research plan number before the metadata."""
    text = report_template(content(written_plan()))
    rider = text.split(f"## {ABOUT_HEADING}")[0]

    assert not re.findall(r"\b[DRAL]-\d+\b", rider)
    assert not re.findall(r"crowd_sourced|research plan \d|\.json\b", rider)


def test_a_decision_is_an_item_and_one_block_of_them_is_refused():
    """The 12-23 report's decisions (D-16): one 200-word block refused, its 8 topics accepted."""
    recorded = Path("tests/fixtures/scenarios/multi-day-alt/inputs/178-report-prose.json")
    items = json.loads(recorded.read_text(encoding="utf-8"))["decisions"]
    assert len(items) == 8

    with pytest.raises(ValueError, match=r"decisions\.0\n.*at most 650 characters"):
        ReportProse(plan_version=2, decisions=[" ".join(items)])
    assert ReportProse(plan_version=2, decisions=items).decisions == items
    with pytest.raises(ValueError, match="decisions\n.*valid list"):
        ReportProse.model_validate({"plan_version": 2, "decisions": " ".join(items)})
