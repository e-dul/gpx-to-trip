"""The whole report in Markdown: header, notice, headings and sections, from ``ReportContent``.

A report used to be the one document in a run that nothing wrote: its
structure varied run to run and its required contents were held in
instructions rather than in a tool. The notice and the headings §9 asks for
are ``constants.result``'s; the sections are laid out from the content core
(``report.markdown``, ``report.trip``), and only the prose no document holds
is left to a marker (``constants.result.WRITTEN_MARKERS``).
"""

from __future__ import annotations

from gpx_to_trip.constants.result import (
    BACKUPS_HEADING,
    CLAIMS_HEADING,
    MARKER,
    REGISTER_HEADING,
    REQUIRED_NOTICE,
    SECTIONS,
    TRIP_HEADING,
    TRIP_MARKER,
    WRITTEN_MARKERS,
)
from gpx_to_trip.report.markdown import (
    assumption_lines,
    backup_lines,
    checklist_lines,
    claim_lines,
    day_lines,
    source_lines,
    unanswered_lines,
)
from gpx_to_trip.report.trip import changed_lines, partial_lines, trip_lines
from gpx_to_trip.types.report import ReportContent

# The section an area-level plan adds: its choices put to the rider rather
# than left out of a plan that reads as specific (procedure § Completion, D-16).
_REFINE_SECTION = (
    "To refine with the rider",
    (
        "per area stop: the stretch, what it offers -- the count and the categories -- the "
        "options named, the rough time, and the choice the rider is asked to make. Worded as "
        "a proposition to sharpen, never as a place already chosen"
    ),
)


def report_template(content: ReportContent) -> str:
    """The report as the tool writes it, with the prose left to the agent.

    The header names the plan version this report is about and the documents
    that version was built from, so a figure can be traced to the artifact it
    came from; the plan's granularity, so an area-level plan is stated as one
    by code and gains the section that puts its choices to the rider (D-16);
    the days changed since the previous plan version and a partial result's
    gap. The register's first rows are what the discovery pass did not search
    and what failed (D-84). Where the plan could not be read, every section
    is a marker.
    """
    meta = content.metadata
    lines = [
        f"# Trip report — version {content.version}",
        "",
        f"- Run: `{meta.run_id}`",
        f"- Plan version: {meta.plan_version if meta.plan_version is not None else 'none saved'}"
        + (f" (`{meta.plan_path}`)" if meta.plan_path else ""),
    ]
    if meta.derived_from:
        lines.append("- That plan was built from:")
        lines.extend(f"  - `{entry}`" for entry in meta.derived_from)
    else:
        lines.append(
            "- That plan names no documents it was built from, so no figure in this "
            "report can be traced to one."
        )
    if content.changed is not None:
        lines += changed_lines(*content.changed)
    lines += partial_lines(content.over_limits, content.limit_words)
    stops = content.stops
    if stops is not None:
        lines.append(
            f"- Stops: {stops.places} place(s), {stops.areas} area(s), "
            f"{stops.positions} position(s)"
        )
        if stops.area_level:
            lines.append(
                "- An area-level recommendation, offered as a starting point to refine with "
                "the rider (procedure § Completion)"
            )
    lines += [
        "",
        "## Notice",
        "",
        *(f"> {line}" for line in REQUIRED_NOTICE.split("\n")),
        "",
    ]
    sections = list(SECTIONS)
    if stops is not None and stops.areas:
        sections.insert(1, _REFINE_SECTION)
    written = content.from_plan
    body = (
        {
            SECTIONS[0][0]: day_lines(content),
            SECTIONS[1][0]: assumption_lines(content.assumptions),
            REGISTER_HEADING: source_lines(content.register),
            SECTIONS[3][0]: checklist_lines(content.checklist or ()),
        }
        if written and content.assumptions is not None
        else {}
    )
    for heading, intent in sections:
        lines += [f"## {heading}", ""]
        if heading == REGISTER_HEADING:
            lines += unanswered_lines(content.register)
        if heading in body:
            lines += body[heading]
            if lines[-1] != "":
                lines.append("")
            if heading in WRITTEN_MARKERS:
                lines += [MARKER.format(WRITTEN_MARKERS[heading]), ""]
        else:
            lines += [MARKER.format(intent), ""]
        if heading == SECTIONS[0][0] and written:
            backups = backup_lines(content)
            lines += [f"## {BACKUPS_HEADING}", "", *(backups or ["- The plan has no days."]), ""]
            claims = claim_lines(content.researched or ())
            lines += [
                f"## {CLAIMS_HEADING}",
                "",
                *(claims or ["- The plan has no researched stops."]),
                "",
            ]
            lines += [
                f"## {TRIP_HEADING}",
                "",
                *trip_lines(content.trip_figures),
                "",
                MARKER.format(TRIP_MARKER),
                "",
            ]
    return "\n".join(lines)


def report_sections(content: ReportContent) -> tuple[list[str], int]:
    """The headings a report version is written with, and how many carry a TO WRITE marker."""
    areas = content.stops is not None and bool(content.stops.areas)
    written = content.from_plan
    markers = len(WRITTEN_MARKERS) if written else len(SECTIONS)
    sections = (
        [heading for heading, _ in SECTIONS]
        + (["To refine with the rider"] if areas else [])
        + ([BACKUPS_HEADING, CLAIMS_HEADING, TRIP_HEADING] if written else [])
    )
    return sections, markers + (1 if areas else 0) + (1 if written else 0)
