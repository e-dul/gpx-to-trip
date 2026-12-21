"""The whole report in Markdown: header, notice, headings and sections, from ``ReportContent``.

A report used to be the one document in a run that nothing wrote: its
structure varied run to run and its required contents were held in
instructions rather than in a tool. The notice and the headings §9 asks for
are ``constants.result``'s; the sections are laid out from the content core
(``report.markdown``, ``report.trip``), and the agent's prose from its own
document (``models.report.ReportProse``), each section of it only where it
was written. Nothing is left for the agent to edit in the file.
"""

from __future__ import annotations

from gpx_to_trip.constants.result import (
    BACKUPS_HEADING,
    DECISIONS_HEADING,
    LEFT_OUT_HEADING,
    REGISTER_HEADING,
    REQUIRED_NOTICE,
    SECTIONS,
    TRIP_HEADING,
)
from gpx_to_trip.report.markdown import (
    assumption_lines,
    backup_lines,
    checklist_lines,
    day_lines,
    source_lines,
    unanswered_lines,
)
from gpx_to_trip.report.trip import changed_lines, partial_lines, trip_lines
from gpx_to_trip.types.report import ReportContent

# What a section of code's says where the plan could not be read.
_UNREAD = "Nothing to show: this report names no plan that could be read."


def report_template(content: ReportContent) -> str:
    """The report as the tool writes it: code's sections, and the agent's where it wrote them.

    The header names the plan version this report is about, the documents
    that version was built from and the agent's prose document, so a figure
    or a passage can be traced to the artifact it came from; the plan's
    granularity, an area-level plan stated as one by code (D-16); the days
    changed since the previous plan version and a partial result's gap. The
    register's first rows are what the discovery pass did not search and
    what failed (D-84). An agent's section not written is left out, with no
    empty heading.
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
    lines.append(
        "- The agent's content: " + (f"`{meta.prose_path}`" if meta.prose_path else "none")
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
    prose = content.prose
    if prose is not None and prose.intro:
        lines += ["", prose.intro]
    lines += [
        "",
        "## Notice",
        "",
        *(f"> {line}" for line in REQUIRED_NOTICE.split("\n")),
        "",
    ]
    for heading, block in _sections(content):
        lines += [f"## {heading}", "", *block]
        if lines[-1] != "":
            lines.append("")
    return "\n".join(lines)


def report_sections(content: ReportContent) -> list[str]:
    """The headings a report version is written with, in order, the agent's included."""
    return [heading for heading, _ in _sections(content)]


def _sections(content: ReportContent) -> list[tuple[str, list[str]]]:
    """Each section in the report's order with its lines: code's always, the agent's where written."""
    prose = content.prose
    if not content.from_plan or content.assumptions is None:
        return [
            (
                heading,
                [
                    *(unanswered_lines(content.register) if heading == REGISTER_HEADING else []),
                    _UNREAD,
                ],
            )
            for heading in SECTIONS
        ]
    sections = [(SECTIONS[0], day_lines(content))]
    if prose is not None and prose.decisions:
        sections.append((DECISIONS_HEADING, [prose.decisions]))
    sections += [
        (BACKUPS_HEADING, backup_lines(content) or ["- The plan has no days."]),
        (
            TRIP_HEADING,
            [
                *trip_lines(content.trip_figures),
                *(["", prose.judgement] if prose is not None and prose.judgement else []),
            ],
        ),
        (SECTIONS[1], assumption_lines(content.assumptions)),
    ]
    if prose is not None and prose.left_out:
        sections.append((LEFT_OUT_HEADING, [f"- {line}" for line in prose.left_out]))
    sections += [
        (REGISTER_HEADING, [*unanswered_lines(content.register), *source_lines(content.register)]),
        (SECTIONS[3], checklist_lines(content.checklist or ())),
    ]
    return sections
