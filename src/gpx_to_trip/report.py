"""The parts of the §9 report that code owns.

A report used to be the one document in a run that nothing wrote: the agent
produced `report.md` from prose in a skill, so its structure varied run to run
and its path and required contents were held in instructions rather than in a
tool. What is here is the part no run should restate -- the required notice,
the headings §9 asks for, and a header naming the plan version the report is
about and the documents that version was built from.

The prose is the agent's and is not taken on the command line: a body passed
as an argument would be the stdout redirect this slice removed, in another
form. The tool writes the template, the agent edits the file in place, and the
structure is identical across runs because code wrote it.

``REQUIRED_NOTICE`` is a verbatim copy of docs/trip-planning/procedure.md
§ Required notice, which is where that text is decided. The test suite reads
that document and compares, so the copy cannot drift from it.
"""

from __future__ import annotations

from collections.abc import Sequence

REQUIRED_NOTICE = (
    "GPX to Trip is an experimental project. Generated plans may contain\n"
    "errors, omissions, outdated information, and inaccurate estimates.\n"
    "All plan details must be independently verified before use, particularly\n"
    "route access and rideability, opening hours, resupply, overnight\n"
    "arrangements, and timing. Source citations and automated validation do\n"
    "not guarantee correctness, availability, or safety. A generated plan is\n"
    "a planning aid, not a confirmed itinerary."
)

# What the agent fills in, named so an unedited section is visible as one
# rather than reading as an empty answer.
MARKER = "<!-- TO WRITE: {} -->"

# Each section, and what the report has to carry in it. The requirement is
# written into the file rather than left in the instructions a run was given:
# a report's required contents held in prose somewhere upstream is how two runs
# come to carry different reports, and how one comes to be missing a part of it
# with nothing to show the part was expected.
SECTIONS: tuple[tuple[str, str], ...] = (
    (
        "The plan",
        (
            "the days and their figures, each statement labelled by where its value came from -- "
            "source-reported, calculated, estimated, model recommendation, unverified or "
            "user-supplied -- assigned where the value arose rather than here (procedure §9). "
            "Every time published for a point inside a day is buffer-free: take each stop's own "
            "arrival from the plan, never re-derive one, and state the day's buffer_h once beside "
            "finish_time and day_end_time, which include it"
        ),
    ),
    (
        "Assumptions and open questions",
        (
            "every assumption the plan rests on, every question left open, and anything research "
            "could not settle -- including what was skipped rather than answered"
        ),
    ),
    (
        "Source register",
        (
            "one row per retrieval whatever it returned (procedure § Source records): the "
            "discovery queries from the pass's own register as well as anything research "
            "established. A worker's fruitless search stays in its failed_research rather than "
            "being merged in here. Every §3 record is crowd_sourced by construction, and "
            "OpenStreetMap data carries its attribution (D-11)"
        ),
    ),
    (
        "Preparation and verification",
        (
            "one named task per thing to check before riding. Anything research could not settle "
            "is a task here, not a caveat in prose"
        ),
    ),
)


def report_template(
    run_id: str,
    version: int,
    plan_path: str | None,
    plan_version: int | None,
    derived_from: Sequence[str],
) -> str:
    """The report as the tool writes it, with the prose left to the agent.

    The header names the plan version this report is about and the documents
    that version was built from, so a figure in the report can be traced to the
    artifact it came from without the reader knowing the run's history.
    """
    lines = [
        f"# Trip report — version {version}",
        "",
        f"- Run: `{run_id}`",
        f"- Plan version: {plan_version if plan_version is not None else 'none saved'}"
        + (f" (`{plan_path}`)" if plan_path else ""),
    ]
    if derived_from:
        lines.append("- That plan was built from:")
        lines.extend(f"  - `{entry}`" for entry in derived_from)
    else:
        lines.append(
            "- That plan names no documents it was built from, so no figure in this "
            "report can be traced to one."
        )
    lines += [
        "",
        "## Notice",
        "",
        *(f"> {line}" for line in REQUIRED_NOTICE.split("\n")),
        "",
    ]
    for heading, intent in SECTIONS:
        lines += [f"## {heading}", "", MARKER.format(intent), ""]
    return "\n".join(lines)
