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

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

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
            "An area stop is presented as what its stretch offers and its options, never as a "
            "place; a position says what was searched for there and not found. "
            "Every time published for a point inside a day is buffer-free: take each stop's own "
            "arrival from the plan, never re-derive one, and state the day's buffer_h once beside "
            "finish_time and day_end_time, which include it. Say what the buffer means against "
            "the deadline only on a day whose spare_time outcome is suggest, and say there what "
            "that room could go to (D-68)"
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
            "one row per retrieval whatever it returned (docs/trip-planning/source-records.md): the "
            "discovery queries from the pass's own register as well as anything research "
            "established, and each category the pass did not search, as not searched rather than "
            "none found (D-84). A worker's fruitless search stays in its failed_research rather "
            "than being merged in here. Every §3 record is crowd_sourced by construction, and "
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


# The section an area-level plan adds: its choices put to the rider rather
# than left out of a plan that reads as specific (procedure § Completion, L-10).
REFINE_SECTION = (
    "To refine with the rider",
    (
        "per area stop: the stretch, what it offers -- the count and the categories -- the "
        "options named, the rough time, and the choice the rider is asked to make. Worded as "
        "a proposition to sharpen, never as a place already chosen"
    ),
)


@dataclass(frozen=True)
class StopCounts:
    """What a plan's stops are, by granularity, as the report's header states it.

    The closest existing type is a plan's ``days``, and it cannot hold the
    invariant this exists for: **the plan's granularity as one statement** --
    a place names one, an area has a ``span``, a position is a break that found
    nothing or a rider's line §3.1 resolved to a position (``resolution``). A
    place the rider named (it carries a ``candidate_id``) is theirs, not the
    planner's commitment, which is what ``area_level`` reads.
    """

    places: int = 0
    rider_places: int = 0
    areas: int = 0
    positions: int = 0

    @property
    def area_level(self) -> bool:
        """Every stop the planner placed is an area or a position, and one is an area."""
        return self.areas > 0 and self.places == self.rider_places

    @classmethod
    def of(cls, plan: Mapping[str, Any]) -> StopCounts:
        places = rider = areas = positions = 0
        for day in plan.get("days") or []:
            for stop in day.get("stops") or []:
                if stop.get("span"):
                    areas += 1
                elif stop.get("derived") or stop.get("resolution") == "position":
                    positions += 1
                else:
                    places += 1
                    rider += 1 if stop.get("candidate_id") else 0
        return cls(places=places, rider_places=rider, areas=areas, positions=positions)


def report_template(
    run_id: str,
    version: int,
    plan_path: str | None,
    plan_version: int | None,
    derived_from: Sequence[str],
    stops: StopCounts | None = None,
) -> str:
    """The report as the tool writes it, with the prose left to the agent.

    The header names the plan version this report is about and the documents
    that version was built from, so a figure in the report can be traced to the
    artifact it came from without the reader knowing the run's history.

    ``stops`` puts the plan's granularity in the header, so an area-level plan
    is stated as one by code rather than left to the writer to remember, and
    adds the section that puts its choices to the rider (slice 7e task 18).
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
        sections.insert(1, REFINE_SECTION)
    for heading, intent in sections:
        lines += [f"## {heading}", "", MARKER.format(intent), ""]
    return "\n".join(lines)
