"""The subcommands that write what the rider takes away: the report and the daily GPX exports (§9)."""

from __future__ import annotations

import argparse
import itertools
import json
from dataclasses import dataclass
from typing import Any

from gpx_to_trip.assemble import check_boundaries, parse_boundaries, plan_boundaries
from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import call_parameters, plan_pass, plan_versions, research_plans
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.constants.stops import BACKUP_CATEGORIES
from gpx_to_trip.correction_reach import days_compared
from gpx_to_trip.gpx_io import load_track, slice_points, write_gpx
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.report import (
    backup_lines,
    claim_lines,
    failed_searches,
    not_searched,
    report_issues,
    report_sections,
    report_template,
    written_content,
)
from gpx_to_trip.report_trip import changed_lines, partial_lines, trip_lines
from gpx_to_trip.research.done_for import research_done_for
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.types.result import Result, StopCounts, WrittenContent
from gpx_to_trip.utils.geo import path_length_m

__all__ = ["add_subcommands"]


def _plan_boundaries(run: Run) -> tuple[list[float] | None, str | None]:
    """The day boundaries of the run's current plan version, and which version that is.

    The boundaries the days were decided at, rather than the ones a caller
    retypes at the last step of the run (D8). A day's ``end_km`` is the cut;
    the last day's is the end of the track and is not a boundary.
    """
    versions = plan_versions(run.path)
    if not versions:
        return None, None
    relative = f"plans/plan-v{versions[-1]}.json"
    try:
        plan = Plan.model_validate_json((run.path / relative).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    return plan_boundaries(plan), relative


def _plan_validation(run: Run, plan_relative: str) -> dict[str, Any] | None:
    """The newest recorded verdict on ``plan_relative``, or None where it has none."""
    rows = [
        row
        for row in run.documents("validation")
        if plan_relative in (row.get("derived_from") or [])
    ]
    if not rows:
        return None
    row = max(rows, key=lambda row: row.get("number") or 0)
    try:
        recorded = json.loads((run.path / row["path"]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        recorded = {}  # unreadable: reported as no usable verdict, never as a pass
    return {
        "path": row["path"],
        "status": recorded.get("status"),
        # §7's figures, as the checks read them (D-108); None in a verdict without them.
        "figures": {key: recorded.get(key) for key in ("days", "lines_on_no_day")}
        if recorded.get("days") is not None
        else None,
        # A partial result's gap: the hard limits the plan breaks (D-57).
        "over_limits": next(
            (
                list((check.get("detail") or {}).get("violations") or [])
                for check in recorded.get("checks") or []
                if check.get("check") == "hard_limits_respected" and check.get("outcome") == "fail"
            ),
            [],
        ),
    }


def _add_save_report(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-report",
        "Write the next version of the run's report: the notice, the headings, and the "
        "plan it is about.",
        reads="the newest plan, the one before it, its verdict, its discovery pass and the newest merge",
        writes="report-v<N>.md",
        decisions="D-16, D-35, D-66, D-84, D-109",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_save_report)


def _handle_save_report(args: argparse.Namespace) -> Result:
    """Assign the report a version and write the parts code owns (D-16).

    The report was the last unversioned document in the chain, and the only one
    whose path and required contents lived in a skill's prose rather than in a
    tool. The body stays the agent's: it edits the file in place. What this
    buys beyond a version is run-to-run comparability, because the structure
    is identical across runs.
    """
    run = open_run(args.run)
    versions = plan_versions(run.path)
    plan_version = versions[-1] if versions else None
    plan_relative = f"plans/plan-v{plan_version}.json" if plan_version is not None else None
    plan_row = next(
        (row for row in run.documents("plan") if row.get("path") == plan_relative),
        None,
    )
    built_from = list((plan_row or {}).get("derived_from") or [])
    validation = _plan_validation(run, plan_relative) if plan_relative is not None else None

    verdict = (
        None if validation is None else {"path": validation["path"], "status": validation["status"]}
    )
    issues = report_issues(str(run.path), plan_relative, plan_version, verdict)

    discovery = plan_pass(run, built_from)
    unsearched = None if discovery is None else not_searched(discovery)
    failed = [] if discovery is None else failed_searches(discovery)

    parts = _plan_parts(run, plan_relative, failed)
    changed = _changed_since(run, plan_version, parts.parsed)
    over_limits = (validation or {}).get("over_limits") or []

    version = len(run.documents("report")) + 1
    document = run.write_revision(
        "report",
        text=report_template(
            run.run_id,
            version,
            plan_relative,
            plan_version,
            built_from,
            parts.stops,
            unsearched,
            parts.backups,
            parts.claims,
            failed,
            parts.written,
            None if parts.written is None else trip_lines((validation or {}).get("figures")),
            [
                *(changed_lines(*changed) if changed else ()),
                *partial_lines(over_limits, _limit_words(run)),
            ],
        ),
        directory="",
        suffix=".md",
        derived_from=[
            plan_relative,
            *([validation["path"]] if validation else []),
            *([parts.merged] if parts.merged else []),
        ]
        if plan_relative
        else [],
    )
    sections, markers = report_sections(
        parts.stops,
        parts.backups,
        parts.claims,
        parts.written is not None,
        trip=parts.written is not None,
    )
    data = {
        "path": str(document.path),
        "version": document.number,
        "plan": plan_relative,
        "plan_version": plan_version,
        "validation": verdict,
        "plan_derived_from": built_from,
        "not_searched": None if unsearched is None else [name for name, _ in unsearched],
        "failed_searches": None if discovery is None else [name for name, _ in failed],
        "sections": sections,
        "markers": markers,
        "stops": _stop_counts(parts.stops),
        "changed_since": None
        if changed is None
        else {
            "plan_version": changed[0],
            "days_differ": None if changed[1] is None else changed[1][0],
            "days_kept": None if changed[1] is None else changed[1][1],
        },
        "research_done_for": parts.done_for,
        "over_hard_limits": [
            {key: v.get(key) for key in ("day", "code", "detail")} for v in over_limits
        ],
        "note": _report_note(parts.written is not None),
    }
    message = (
        f"Wrote version {document.number} of the report to {document.relative}, naming "
        + (
            f"plan version {plan_version} and the {len(built_from)} document(s) it was built from"
            if plan_version is not None
            else "no plan version"
        )
        + f". {markers} marker(s) are left for the prose."
    )
    return Result.from_issues("save-report", message, data, issues)


@dataclass(frozen=True)
class _PlanParts:
    """What the saved plan gives the report; None throughout where it cannot be read."""

    stops: StopCounts | None = None
    backups: Any = None
    claims: Any = None
    written: WrittenContent | None = None
    parsed: Plan | None = None
    merged: str | None = None
    done_for: dict[str, int] | None = None


def _plan_parts(run: Run, plan_relative: str | None, failed: list) -> _PlanParts:
    if plan_relative is None:
        return _PlanParts()
    try:
        plan_document = json.loads((run.path / plan_relative).read_text(encoding="utf-8"))
        stops = StopCounts.of(plan_document)
        backups = backup_lines(
            plan_document, [name for name, _ in failed if name in BACKUP_CATEGORIES]
        )
    except (OSError, ValueError):
        # The header then states no granularity rather than a wrong one.
        return _PlanParts()
    parsed = Plan.model_validate(plan_document)
    merged, merged_path = _merged(run)
    done = research_done_for(parsed, merged, research_plans(run))
    counts = {
        "this_date_and_plan": sum(d.current for d in done),
        "another_date_or_plan": sum(d.researched and not d.current for d in done),
        "none": sum(not d.researched for d in done),
    }
    return _PlanParts(
        stops,
        backups,
        claim_lines(parsed, done),
        written_content(parsed),
        parsed,
        merged_path,
        counts,
    )


def _limit_words(run: Run) -> str | None:
    """The rider's words keeping a split over a hard limit, from the newest selection (D-57)."""
    row = run.latest_document("selection")
    if row is None:
        return None
    try:
        selection = json.loads((run.path / row["path"]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return selection.get("over_limit_accepted")


def _merged(run: Run) -> tuple[MergedCandidates | None, str | None]:
    """The run's newest merge and its path; none where it has none or it cannot be read."""
    read = document_read(run, MERGED_CANDIDATES)
    if read.path is None or read.row is None:
        return None, None
    try:
        merged = MergedCandidates.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    return merged, str(read.row["path"])


def _changed_since(
    run: Run, plan_version: int | None, plan: Plan | None
) -> tuple[int, tuple[list[int], list[int]] | None] | None:
    """The previous plan version and the days compared with it; None without one to compare."""
    if plan is None or plan_version is None or plan_version < 2:
        return None
    previous = plan_version - 1
    try:
        before = Plan.model_validate_json(
            (run.path / f"plans/plan-v{previous}.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None
    return previous, days_compared(before.days, plan.days)


def _stop_counts(stops: StopCounts | None) -> dict[str, Any] | None:
    if stops is None:
        return None
    return {
        "places": stops.places,
        "rider_places": stops.rider_places,
        "areas": stops.areas,
        "positions": stops.positions,
        "area_level": stops.area_level,
    }


def _report_note(from_the_plan: bool) -> str:
    return (
        "The notice, the header, the plan's figures and stop table, its assumptions, "
        "the sources and the checklist are written from the plan. The prose is yours: "
        "edit the file in place and replace each TO WRITE marker, without retyping a "
        "figure. Nothing here establishes anything about the plan."
        if from_the_plan
        else "The notice, the headings and the header are written. The prose is yours: "
        "edit the file in place and replace each TO WRITE marker. Nothing here "
        "establishes anything about the plan."
    )


def _add_export_days(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "export-days",
        "Split a GPX track into one file per riding day at the given boundaries.",
        reads="the track, the run's current plan",
        writes="exports/day-<n>-<NNN>.gpx, exports/exports-<NNN>.json",
        decisions="D-07, D-93",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--boundaries-km",
        default=None,
        help=(
            "Comma-separated cumulative distances where days end, excluding the start and "
            "the end of the track. Example: 62,124. Omit it to take the boundaries from "
            "the run's current plan version, which is where the days were decided: "
            "retyping them at the last step of a run is how an export comes to disagree "
            "with the plan it is supposed to export. State them only for a track the run "
            "holds no plan for."
        ),
    )
    parser.add_argument("--name-prefix", default="day", help="Filename prefix (default: day).")
    # Required, and the destination is the run's own exports/: an unchecked
    # --out-dir could write a day's GPX anywhere while <run>/exports/ stayed
    # empty, which is what that directory exists for.
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_export_days)


def _handle_export_days(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    track = load_track(args.gpx)
    plan_boundaries, plan_relative = _plan_boundaries(run)
    if args.boundaries_km is not None:
        boundaries = parse_boundaries(args.boundaries_km)
        boundaries_from = "the --boundaries-km given"
    elif plan_boundaries is not None:
        boundaries = plan_boundaries
        boundaries_from = f"the run's current plan version, {plan_relative}"
    else:
        return Result.input_error(
            "export-days",
            "boundaries_unknown",
            "This run holds no plan version, so there is nothing to read the day "
            "boundaries from. Save the plan first, or state --boundaries-km for a track "
            "this run never planned.",
            detail={"run": str(run.path)},
        )

    total_km = path_length_m(track.points) / 1000.0
    cuts = check_boundaries(boundaries, total_km)
    # Numbered with the call, so a second export does not overwrite the files
    # the plan was handed over with (D-43).
    export = len(list(run.exports_dir.glob(f"{args.name_prefix}-1-*.gpx"))) + 1
    out_dir = run.exports_dir

    exports: list[dict[str, Any]] = []
    for index, (start_km, end_km) in enumerate(itertools.pairwise(cuts), start=1):
        points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
        path = write_gpx(
            points,
            out_dir / f"{args.name_prefix}-{index}-{export:03d}.gpx",
            name=f"{track.name or 'Route'} — day {index}",
            description=(
                f"Day {index}: {start_km:.1f}–{end_km:.1f} km of {track.source_path}. "
                "Boundaries snap to the nearest recorded track point."
            ),
        )
        exports.append(
            {
                "day": index,
                "path": str(path),
                "requested_start_km": start_km,
                "requested_end_km": end_km,
                "exported_distance_km": path_length_m(points) / 1000.0,
                "point_count": len(points),
            }
        )

    data = {
        "source_path": track.source_path,
        "track_length_km": total_km,
        # Which of the two the boundaries came from, said out loud: a silent
        # override would reintroduce the retyping this change removes.
        "boundaries_from": boundaries_from,
        "boundaries_km": list(boundaries),
        "plan": plan_relative,
        "export": export,
        "boundary_note": (
            "Day boundaries snap to the nearest recorded track point, so exported "
            "distances differ slightly from the requested boundaries."
        ),
        "days": exports,
    }
    record = run.write_document(
        "exports",
        data,
        directory="exports",
        parameters=call_parameters(args, "gpx", "boundaries_km", "name_prefix"),
        derived_from=[plan_relative] if plan_relative is not None else [],
    )
    data["artifact"] = str(record.path)
    message = (
        f"Wrote {len(exports)} day files to {out_dir} covering {total_km:.1f} km, with "
        f"boundaries from {boundaries_from}. "
        "Boundaries snap to the nearest recorded track point."
    )
    return Result.ok("export-days", message, data)


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_report(subparsers)
    _add_export_days(subparsers)
