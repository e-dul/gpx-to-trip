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

``REQUIRED_NOTICE`` is a verbatim copy of docs/trip-planning/procedure/index.md
§ Required notice, which is where that text is decided. The test suite reads
that document and compares, so the copy cannot drift from it.

``report_issues`` says what the report cannot stand on -- no saved plan, or a
plan version with no verdict that passed (D-66) -- and ``report_sections``
lists the headings a version is written with.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .models import Plan
from .places import CATEGORIES
from .result import Issue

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

# The register's heading, which the rows code owns are written under.
REGISTER_HEADING = "Source register"

# The section code writes whole, after the plan's: the backups between stops
# (D-88, A-20). No marker, since no prose is asked for in it.
BACKUPS_HEADING = "Backups between stops"

# The section code writes whole after the backups: each researched stop marked
# verified or a lead by the verdict validate-plan reads (D-29). No marker.
CLAIMS_HEADING = "Verified and leads"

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
        REGISTER_HEADING,
        (
            "one row per retrieval whatever it returned (docs/trip-planning/source-records.md): the "
            "discovery queries from the pass's own register as well as anything research "
            "established. The categories the pass did not search, and those whose query failed, "
            "are listed above this marker by the tool (D-84). A worker's fruitless search stays in its failed_research rather "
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
# than left out of a plan that reads as specific (procedure § Completion, D-16).
REFINE_SECTION = (
    "To refine with the rider",
    (
        "per area stop: the stretch, what it offers -- the count and the categories -- the "
        "options named, the rough time, and the choice the rider is asked to make. Worded as "
        "a proposition to sharpen, never as a place already chosen"
    ),
)


def not_searched(places_document: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The categories a discovery pass did not search, with what each looks for.

    Read from the pass's own per-category status, the record of what it
    searched (D-84), in vocabulary order. A category not searched is unknown
    along the route, never none found (D-04), so the report names each one.
    """
    return _with_status(places_document, "not_searched")


def failed_searches(places_document: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The categories whose query failed in a discovery pass, with what each looks for.

    Asked and not answered: unknown along the route as one not searched is, and
    said apart from it (D-84).
    """
    return _with_status(places_document, "failed")


def _with_status(places_document: Mapping[str, Any], status: str) -> list[tuple[str, str]]:
    rows = []
    for name, entry in (places_document.get("categories") or {}).items():
        if entry.get("status") == status:
            known = CATEGORIES.get(name)
            rows.append((name, known.description if known is not None else name))
    return rows


def _unanswered_lines(
    rows: Sequence[tuple[str, str]] | None, failed: Sequence[tuple[str, str]]
) -> list[str]:
    if rows is None:
        return [
            (
                "- The discovery pass behind this plan was not found in the run, so which "
                "categories it did not search is not stated here."
            ),
            "",
        ]
    lines = [
        f"- Not searched: {name} ({what}). Unknown along the route, never none found (D-84)."
        for name, what in rows
    ] + [
        f"- Search failed: {name} ({what}). Unknown along the route, never none found (D-84)."
        for name, what in failed
    ]
    return lines + ([""] if lines else [])


def backup_lines(plan: Mapping[str, Any], unknown: Sequence[str] = ()) -> list[str]:
    """One line per stretch between a day's stops, with the backups it lists.

    Read from each day's ``backups`` as the plan holds them; a day whose
    backups nothing computed says so rather than reading as one without any,
    and ``unknown``, the backup categories whose query failed, are said so
    (D-04).
    """
    lines = []
    for day in plan.get("days") or []:
        number = day.get("day")
        stretches = day.get("backups")
        if stretches is None:
            lines.append(
                f"- Day {number}: not computed (placed without a discovery pass); "
                "unknown, not none."
            )
            continue
        for stretch in stretches:
            span = f"km {stretch['from_km']:g}–{stretch['to_km']:g}"
            listed = [
                f"{place.get('name') or place.get('what') or 'unnamed ' + place['category']} "
                f"({place['category']}, km {place['at_km']:.1f}"
                + (
                    f", {place['detour_min']:.0f} min out and back"
                    if place.get("detour_min") is not None
                    else ""
                )
                + ")"
                for place in stretch.get("places") or []
            ]
            found = stretch.get("found", 0)
            if not found:
                lines.append(f"- Day {number}, {span}: no food or supplies discovered.")
                continue
            more = found - len(listed)
            lines.append(
                f"- Day {number}, {span}: {found} found — "
                + "; ".join(listed)
                + (f"; and {more} more" if more > 0 else "")
                + "."
            )
    if lines and unknown:
        lines.append(
            f"- The search failed for {' and '.join(unknown)}: a stretch listed without one "
            "is unknown, not known to have none (D-04)."
        )
    if lines:
        lines.append(
            "- Mapped in OpenStreetMap, not verified open (D-11); a backup takes no time in "
            "the day, and the detour is a straight-line lower bound (D-86)."
        )
    return lines


_VERDICT_TEXT = {
    "verified": "verified for the day by an official source",
    "lead": "a lead, not verified for the day",
    "untestable": "an official source whose period cannot be tested against the day",
    "unsourced": "no source cited",
}


def claim_lines(plan: Plan) -> list[str]:
    """One line per researched stop, marked by D-29's verdict on its sources.

    The verdict is ``Plan.researched_stops``', the one ``claims_verified_or_leads``
    reads, so the report marks a lead exactly where the check finds one rather
    than leaving the marking to the prose.
    """
    tiers = {source.id: source.tier for source in plan.sources}
    lines = []
    for day, stop, verdict in plan.researched_stops():
        cited = sorted({tiers[i] for i in stop.source_ids if i in tiers})
        at = f" (km {stop.at_km:.1f})" if stop.at_km is not None else ""
        lines.append(
            f"- Day {day.day}, {stop.name}{at}: {_VERDICT_TEXT[verdict]}"
            + (f"; cites {', '.join(cited)}" if cited else "")
            + "."
        )
    return lines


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
    unsearched: Sequence[tuple[str, str]] | None = None,
    backups: Sequence[str] | None = None,
    claims: Sequence[str] | None = None,
    failed: Sequence[tuple[str, str]] = (),
) -> str:
    """The report as the tool writes it, with the prose left to the agent.

    The header names the plan version this report is about and the documents
    that version was built from, so a figure in the report can be traced to the
    artifact it came from without the reader knowing the run's history.

    ``stops`` puts the plan's granularity in the header, so an area-level plan
    is stated as one by code rather than left to the writer to remember, and
    adds the section that puts its choices to the rider (D-16).

    ``unsearched`` is what the plan's discovery pass did not search
    (:func:`not_searched`) and ``failed`` what it asked and got no answer for
    (:func:`failed_searches`), written as the register's first rows the way
    the notice is written: by code, not left to the prose. ``unsearched`` is
    None where the pass was not found, which the register says.

    ``backups`` are :func:`backup_lines`, written whole under their own heading
    after the plan's section. None where the plan could not be read.

    ``claims`` are :func:`claim_lines`, written whole after the backups. None
    where the plan could not be read as a plan.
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
        lines += [f"## {heading}", ""]
        if heading == REGISTER_HEADING:
            lines += _unanswered_lines(unsearched, failed)
        lines += [MARKER.format(intent), ""]
        if heading == SECTIONS[0][0] and backups is not None:
            lines += [f"## {BACKUPS_HEADING}", "", *(backups or ["- The plan has no days."]), ""]
        if heading == SECTIONS[0][0] and claims is not None:
            lines += [
                f"## {CLAIMS_HEADING}",
                "",
                *(claims or ["- The plan has no researched stops."]),
                "",
            ]
    return "\n".join(lines)


def report_issues(
    run_path: str,
    plan_relative: str | None,
    plan_version: int | None,
    validation: Mapping[str, Any] | None,
) -> list[Issue]:
    """No saved plan to name, or a plan version whose checks are not behind the report (D-66).

    ``validation`` is the newest recorded verdict on the plan, its ``status``
    None where it could not be read: read as no usable verdict, never a pass.
    """
    if plan_version is None or plan_relative is None:
        return [
            Issue(
                code="report_names_no_plan",
                severity="warning",
                message=(
                    "This run holds no saved plan, so the report's header names no plan "
                    "version and no document any figure in it could be traced to. Save "
                    "the plan first where there is one to save."
                ),
                detail={"run": run_path},
            )
        ]
    if validation is not None and validation["status"] in ("pass", "warn"):
        return []
    found = (
        "no recorded validation"
        if validation is None
        else f"a validation that did not pass ({validation['path']}, "
        f"status {validation['status'] or 'unreadable'})"
    )
    return [
        Issue(
            code="report_plan_unvalidated",
            severity="warning",
            message=(
                f"The report names plan version {plan_version}, which has {found}. Its checks "
                f"are not behind this report. Run validate-plan on {plan_relative} with --run, "
                "and save the report again."
            ),
            detail={"plan": plan_relative, "validation": dict(validation) if validation else None},
        )
    ]


def report_sections(
    stops: StopCounts | None, backups: Sequence[str] | None, claims: Sequence[str] | None
) -> tuple[list[str], int]:
    """The headings a report version is written with, and how many carry a TO WRITE marker."""
    areas = stops is not None and bool(stops.areas)
    sections = (
        [heading for heading, _ in SECTIONS]
        + (["To refine with the rider"] if areas else [])
        + ([BACKUPS_HEADING] if backups is not None else [])
        + ([CLAIMS_HEADING] if claims is not None else [])
    )
    return sections, len(SECTIONS) + (1 if areas else 0)
