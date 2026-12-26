"""The whole report in Markdown: header, notice, sections and its metadata, from ``ReportContent``.

A report used to be the one document in a run that nothing wrote: its
structure varied run to run and its required contents were held in
instructions rather than in a tool. The notice and the headings §9 asks for
are ``constants.result``'s; the sections are laid out from the content core
(``report.markdown``, ``report.trip``), and the agent's prose from its own
document (``models.report.ReportProse``), each section of it only where it
was written and escaped as plain text (``report.escaping``). Nothing is
left for the agent to edit in the file.

The order is the rider's: what
the trip is and what changed, the notice, the trip as a whole with the
agent's judgement, each day, the decisions, then everything else, the
register, and last what the report was written from, the one section that
names a run, a path or the code.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from gpx_to_trip.constants.result import (
    ABOUT_HEADING,
    ASSUMPTIONS_HEADING,
    BACKUPS_HEADING,
    CHECKLIST_HEADING,
    DECISIONS_HEADING,
    LEFT_OUT_HEADING,
    PLAN_HEADING,
    REGISTER_HEADING,
    REQUIRED_NOTICE,
    SECTIONS,
    TRIP_HEADING,
)
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.report.escaping import inline, prose
from gpx_to_trip.report.markdown import (
    assumption_lines,
    backup_lines,
    checklist_lines,
    day_lines,
    image_lines,
    source_lines,
    unanswered_lines,
)
from gpx_to_trip.report.prose import plain_line
from gpx_to_trip.report.trip import changed_lines, partial_lines, trip_lines
from gpx_to_trip.types.report import Metadata, ReportContent

# What a section of code's says where the plan could not be read.
_UNREAD = "Nothing to show: this report names no plan that could be read."

# The agent's sections as the metadata names one not written.
_PROSE_NAMES = {
    "intro": "the intro",
    "decisions": "the decisions and trade-offs",
    "judgement": "the judgement of the trip",
    "left_out": "what was considered and left out",
}


def report_template(
    content: ReportContent, images: Mapping[int | None, Sequence[tuple[str, str]]] | None = None
) -> str:
    """The report as the tool writes it: code's sections, and the agent's where it wrote them.

    The top holds what the rider reads first: the agent's intro, a partial
    result's gap (D-57), and an area-level plan stated as one (D-16). The
    register's first rows are what the discovery pass did not search and
    what failed (D-84). An agent's section not written is left out, with no
    empty heading, and the metadata names it. The metadata closes the
    report: the plan version, its verdict, the days changed since the
    previous version (D-109) and the documents it was built from, so a
    figure can be traced to the artifact it came from. ``images`` are the
    maps and height profiles written beside the report, (alt text, path) by
    day, None the whole trip's: each is embedded where its map belongs.
    """
    lines = [f"# Trip report — version {content.version}", ""]
    text = content.prose
    if text is not None and text.intro:
        lines += [*prose(text.intro), ""]
    top = partial_lines(content.over_limits, content.limit_words)
    if content.stops is not None and content.stops.area_level:
        top.append(
            "- An area-level recommendation, offered as a starting point to refine with you: "
            "each area stop names its options."
        )
    if top:
        lines += [*top, ""]
    lines += [
        "## Notice",
        "",
        *(f"> {line}" for line in REQUIRED_NOTICE.split("\n")),
        "",
    ]
    for heading, block in _sections(content, images or {}):
        lines += [f"## {heading}", "", *block]
        if lines[-1] != "":
            lines.append("")
    return "\n".join(lines)


def report_sections(content: ReportContent) -> list[str]:
    """The headings a report version is written with, in order, the agent's included."""
    return [heading for heading, _ in _sections(content, {})]


def _sections(
    content: ReportContent, images: Mapping[int | None, Sequence[tuple[str, str]]]
) -> list[tuple[str, list[str]]]:
    """Each section in the report's order with its lines: code's always, the agent's where written."""
    about = (ABOUT_HEADING, metadata_lines(content.metadata, content.prose, content.changed))
    if not content.from_plan or content.assumptions is None:
        return [
            *(
                (
                    heading,
                    [
                        *(
                            unanswered_lines(content.register)
                            if heading == REGISTER_HEADING
                            else []
                        ),
                        _UNREAD,
                    ],
                )
                for heading in SECTIONS
            ),
            about,
        ]
    text = content.prose or ReportProse(plan_version=1)
    sections = [
        (
            TRIP_HEADING,
            [
                *image_lines(images.get(None, ())),
                *trip_lines(
                    content.trip_figures,
                    {day.day: day.day_end_time for day in content.days or ()},
                ),
                *(["", *prose(text.judgement)] if text.judgement else []),
            ],
        ),
        (
            PLAN_HEADING,
            day_lines(content, {d: path for d, path in images.items() if d is not None}),
        ),
    ]
    if text.decisions:
        sections.append(
            (DECISIONS_HEADING, [f"- {inline(plain_line(line))}" for line in text.decisions])
        )
    sections += [
        (
            CHECKLIST_HEADING,
            checklist_lines(content.checklist or (), len(content.days or ()) > 1),
        ),
        (ASSUMPTIONS_HEADING, assumption_lines(content.assumptions)),
    ]
    if text.left_out:
        sections.append(
            (LEFT_OUT_HEADING, [f"- {inline(plain_line(line))}" for line in text.left_out])
        )
    sections += [
        (BACKUPS_HEADING, backup_lines(content) or ["- The plan has no days."]),
        (REGISTER_HEADING, [*unanswered_lines(content.register), *source_lines(content.register)]),
        about,
    ]
    return sections


def metadata_lines(
    meta: Metadata,
    text: ReportProse | None,
    changed: tuple[int, tuple[Sequence[int], Sequence[int]] | None] | None = None,
) -> list[str]:
    """What the report was written from, for a reader tracing a figure: run, code, plan, documents.

    ``changed`` is the previous plan version and the days compared with it,
    named under the plan version (D-109).
    """
    written = f"- Run `{meta.run_id}`"
    if meta.tool_version is not None:
        written += f", written by gpx-to-trip {meta.tool_version}"
    if meta.written_at is not None:
        written += f" on {meta.written_at.strftime('%Y-%m-%d %H:%M')} UTC"
    lines = [written + "."]
    if meta.plan_version is None:
        lines.append("- Plan version: none saved.")
    else:
        plan = f"- Plan version {meta.plan_version}" + (
            f" (`{meta.plan_path}`)" if meta.plan_path else ""
        )
        if meta.validation_status is not None:
            plan += f", validated: {meta.validation_status}" + (
                f" (`{meta.validation_path}`)" if meta.validation_path else ""
            )
        else:
            plan += ", with no recorded validation"
        lines.append(plan + ".")
    if changed is not None:
        lines += changed_lines(*changed)
    if meta.derived_from:
        lines.append(
            "- Built from: " + ", ".join(f"`{entry}`" for entry in meta.derived_from) + "."
        )
    else:
        lines.append(
            "- That plan names no documents it was built from, so no figure in this "
            "report can be traced to one."
        )
    lines.append("- The agent's content: " + _prose_text(meta.prose_path, text))
    return lines


def _prose_text(path: str | None, text: ReportProse | None) -> str:
    """The agent's prose document and the sections it left unwritten, or none."""
    if path is None or text is None:
        return "none."
    missing = [name for field, name in _PROSE_NAMES.items() if not getattr(text, field)]
    return f"`{path}`" + (f"; not written: {', '.join(missing)}." if missing else ".")
