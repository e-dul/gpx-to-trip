"""The subcommands that write what the rider takes away: the report and the daily GPX exports (§9)."""

from __future__ import annotations

import argparse
import itertools
import json
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip import __version__
from gpx_to_trip.assemble import check_boundaries, parse_boundaries, plan_boundaries
from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import call_parameters
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.constants.stops import BACKUP_CATEGORIES
from gpx_to_trip.correction_reach import days_compared
from gpx_to_trip.gpx_io import gpx_text, load_track, slice_points
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.research import MergedCandidates
from gpx_to_trip.prefetch.records import wikipedia_pages
from gpx_to_trip.refusals import unread
from gpx_to_trip.report.content import report_content
from gpx_to_trip.report.document import report_sections, report_template
from gpx_to_trip.report.html import report_html
from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.report.prose import plain, plain_line
from gpx_to_trip.report.svg import map_svg
from gpx_to_trip.report.verdict import recorded_verdict, report_issues
from gpx_to_trip.research.done_for import done_counts, research_done_for
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.reading import (
    plan_pass,
    plan_versions,
    research_plans,
    run_brief_dates,
    run_prefetches,
    run_source_records,
    worker_results,
)
from gpx_to_trip.types.report import Metadata, ReportContent
from gpx_to_trip.types.research import DoneFor
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.geo import Point, path_length_m

__all__ = ["add_subcommands"]

# Where the report, its drawings and its prose live in a run.
REPORT_FOLDER = "report"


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
        recorded = {}
    return recorded_verdict(row["path"], recorded)


def _add_save_report(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-report",
        "Write the next version of the run's report: the notice, the headings, and the "
        "plan it is about.",
        reads=(
            "the newest plan, the one before it, its verdict, its discovery pass, the newest "
            "merge, and the agent's prose (--prose)"
        ),
        writes="report/report-v<N>.md, its drawings in report/report-v<N>/, the rider page "
        "report/report-v<N>.html (the MD as HTML), report/report-prose-v<N>.json",
        decisions="D-16, D-35, D-66, D-84, D-109",
    )
    parser.add_argument(
        "--prose",
        default=None,
        help=(
            "The agent's prose for the report, a report-prose document (schema --model "
            "report-prose --example), written to report/report-prose.json, naming the "
            "newest saved plan version: an intro, the "
            "decisions and trade-offs, the trip's judgement and what was left out, each "
            "optional and capped. Refused for another plan version, an unknown section or a "
            "section over its cap; stored as report/report-prose-v<N>.json and rendered. Omit "
            "it and "
            "the report is written without the agent's sections."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_save_report)


def _handle_save_report(args: argparse.Namespace) -> Result:
    """Assign the report a version and write it whole: code's sections and the agent's prose (D-16).

    The report was the last unversioned document in the chain, and the only one
    whose path and required contents lived in a skill's prose rather than in a
    tool. The agent's prose arrives as its own document, checked against the
    plan version and stored before the report is written, so the file is never
    edited after: what this buys beyond a version is run-to-run comparability,
    because the structure is identical across runs.
    """
    run = open_run(args.run)
    plan = _plan_parts(run)
    prose, unmarked = _read_prose(args.prose, plan.version)
    issues = report_issues(str(run.path), plan.relative, plan.version, plan.verdict)
    stored = _store_prose(run, prose, unmarked, plan.relative, issues)

    # The drawings share the report's version, so it is assigned first: the
    # report's text names its own version and time, so it never equals the
    # last and is always written under this number (D-44).
    version = run.next_number("report", directory=REPORT_FOLDER, numbering="version", suffix=".md")
    now = datetime.now(UTC)
    content = report_content(
        version,
        _metadata(run, plan, stored, now),
        plan.parsed,
        discovery=plan.discovery,
        backup_categories=tuple(BACKUP_CATEGORIES),
        done_for=plan.done_for,
        merged=plan.merged_candidates,
        changed=plan.changed,
        over_limits=plan.over_limits,
        limit_words=_limit_words(run),
        trip_figures=(plan.validation or {}).get("figures"),
        prose=prose,
        retrievals=run_source_records(run),
        track=_run_track(run),
        searched=plan.searched,
        pages=wikipedia_pages(run_prefetches(run)),
    )
    images = _write_maps(run, content, version)
    maps = [path for pairs in images.values() for _, path in pairs]
    links = {
        day: [(alt, path.removeprefix(f"{REPORT_FOLDER}/")) for alt, path in pairs]
        for day, pairs in images.items()
    }
    text = report_template(content, links)
    page = _write_page(run, text, version)
    # What the report answers, where it is about a plan; then its own parts.
    inputs = [
        plan.relative,
        (plan.validation or {}).get("path"),
        plan.merged,
        stored and stored.relative,
    ]
    document = run.write_revision(
        "report",
        text=text,
        directory=REPORT_FOLDER,
        suffix=".md",
        now=now,
        derived_from=[*filter(None, inputs if plan.relative else []), *maps, page],
    )
    register = content.register
    data = {
        "path": str(document.path),
        "version": document.number,
        "plan": plan.relative,
        "plan_version": plan.version,
        "validation": plan.verdict,
        "plan_derived_from": plan.built_from,
        "not_searched": None
        if register.not_searched is None
        else [name for name, _ in register.not_searched],
        "failed_searches": None
        if plan.discovery is None
        else [name for name, _ in register.failed],
        "register": register.to_dict(),
        "sections": report_sections(content),
        "maps": maps,
        "page": page,
        "prose": None
        if stored is None or prose is None
        else {
            "path": stored.relative,
            "written": [
                name
                for name in ("intro", "decisions", "judgement", "left_out")
                if getattr(prose, name)
            ],
        },
        "stops": None if content.stops is None else content.stops.to_dict(),
        "changed_since": None
        if plan.changed is None
        else {
            "plan_version": plan.changed[0],
            "days_differ": None if plan.changed[1] is None else plan.changed[1][0],
            "days_kept": None if plan.changed[1] is None else plan.changed[1][1],
        },
        "research_done_for": None if plan.done_for is None else done_counts(plan.done_for),
        "over_hard_limits": [
            {key: v.get(key) for key in ("day", "code", "detail")} for v in plan.over_limits
        ],
    }
    message = (
        f"Wrote version {document.number} of the report to {document.relative}, its rider "
        f"page to {page}, naming "
        + (
            f"plan version {plan.version} and the {len(plan.built_from)} document(s) it was "
            "built from"
            if plan.version is not None
            else "no plan version"
        )
        + (
            f", with the agent's prose from {stored.relative}."
            if stored is not None
            else ", without the agent's prose."
        )
    )
    return Result.from_issues("save-report", message, data, issues)


def _run_track(run: Run) -> list[Point] | None:
    """The run's own copy of its track, which the plan's km are measured on; None if unreadable."""
    try:
        manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
        return load_track(run.path / manifest["inputs"]["track"]).points
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _write_maps(
    run: Run, content: ReportContent, version: int
) -> dict[int | None, list[tuple[str, str]]]:
    """Each map of the report and its height profile as SVGs: alt texts and run paths.

    The whole trip's first, then each day's; a profile only where the track
    records heights. They are the report's own parts, in ``report-v<N>/``
    beside it under its version, so they have no rows of their own: the
    report's row names them.
    """
    written: dict[int | None, list[tuple[str, str]]] = {}
    for view in content.maps:
        scope = "the trip" if view.day is None else f"day {view.day}"
        for kind, alt, text in (
            ("map", f"Map of {scope}", map_svg(view, f"Map of {scope}")),
            ("profile", f"Height profile of {scope}", profile_svg(view, f"Height of {scope}")),
        ):
            if not text:
                continue
            name = kind if view.day is None else f"{kind}-day-{view.day}"
            relative = f"{REPORT_FOLDER}/report-v{version}/{name}.svg"
            run.write_text(relative, text)
            written.setdefault(view.day, []).append((alt, relative))
    return written


def _write_page(run: Run, text: str, version: int) -> str:
    """The rider page: the report's MD converted to HTML beside it, its run path (D-16).

    Like the maps, a part of the report with no row of its own: the report's
    row names it. Written before the MD's row, which names it.
    """
    relative = f"{REPORT_FOLDER}/report-v{version}.html"
    run.write_text(relative, report_html(text))
    return relative


def _metadata(run: Run, plan: _PlanParts, stored: Document | None, now: datetime) -> Metadata:
    """What the report closes on: the run, this code, the plan, its verdict and documents."""
    verdict = plan.verdict
    return Metadata(
        run.run_id,
        plan.version,
        plan.relative,
        tuple(plan.built_from),
        None if stored is None else stored.relative,
        tool_version=__version__,
        written_at=now,
        validation_path=None if verdict is None else verdict["path"],
        validation_status=None if verdict is None else verdict["status"],
    )


@dataclass(frozen=True)
class _PlanParts:
    """What the report reads of the run about its plan: the newest version, the
    documents it was built from, its newest verdict and discovery pass, the plan
    itself with its research and the version before it. None throughout where
    there is no plan; the plan's own parts None where it cannot be read."""

    version: int | None = None
    relative: str | None = None
    built_from: list[str] = field(default_factory=list)
    validation: dict[str, Any] | None = None
    discovery: dict[str, Any] | None = None
    parsed: Plan | None = None
    merged: str | None = None
    done_for: list[DoneFor] | None = None
    merged_candidates: MergedCandidates | None = None
    # The places a worker's unsuccessful searches name, by reference.
    searched: frozenset[str] = frozenset()
    # The previous plan version and the days compared with it (D-103).
    changed: tuple[int, tuple[list[int], list[int]] | None] | None = None

    @property
    def verdict(self) -> dict[str, Any] | None:
        """The verdict's path and status, as the report and its response name it."""
        if self.validation is None:
            return None
        return {"path": self.validation["path"], "status": self.validation["status"]}

    @property
    def over_limits(self) -> list[dict[str, Any]]:
        return (self.validation or {}).get("over_limits") or []


def _plan_parts(run: Run) -> _PlanParts:
    versions = plan_versions(run.path)
    version = versions[-1] if versions else None
    relative = f"plans/plan-v{version}.json" if version is not None else None
    row = next((row for row in run.documents("plan") if row.get("path") == relative), None)
    built_from = list((row or {}).get("derived_from") or [])
    read = _PlanParts(
        version,
        relative,
        built_from,
        validation=None if relative is None else _plan_validation(run, relative),
        discovery=plan_pass(run, built_from),
    )
    if relative is None:
        return read
    try:
        plan_document = json.loads((run.path / relative).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # The header then states no granularity rather than a wrong one.
        return read
    parsed = Plan.model_validate(plan_document)
    merged, merged_path = _merged(run)
    results = worker_results(run)
    return replace(
        read,
        parsed=parsed,
        merged=merged_path,
        done_for=research_done_for(
            parsed, merged, research_plans(run), results, run_brief_dates(run)
        ),
        merged_candidates=merged,
        searched=frozenset(
            ref for r in results for entry in r.failed_research for ref in entry.candidate_refs
        ),
        changed=_changed_since(run, version, parsed),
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


def _store_prose(
    run: Run,
    prose: ReportProse | None,
    unmarked: list[str],
    plan_relative: str | None,
    issues: list[Issue],
) -> Document | None:
    """The prose kept as ``report-prose-v<N>.json``, as the report shows it; an info issue
    names the sections whose markup was taken out, or says there is no prose."""
    if unmarked:
        issues.append(
            Issue(
                code="report_prose_unmarked",
                severity="info",
                message=(
                    f"Markup was taken out of the prose's {', '.join(unmarked)}: the report "
                    "shows plain text, its paragraphs, line breaks and lists kept, and the "
                    "stored prose is what it shows. Write the prose as plain text."
                ),
                detail={"sections": unmarked},
            )
        )
    if prose is not None:
        return run.write_revision(
            "report-prose",
            prose.model_dump(mode="json", exclude_none=True),
            directory=REPORT_FOLDER,
            derived_from=[plan_relative] if plan_relative else [],
        )
    issues.append(
        Issue(
            code="report_prose_absent",
            severity="info",
            message=(
                "No prose was given, so the report has no intro, no decisions and "
                "trade-offs, no judgement of the trip and nothing on what was left out. "
                "Write a report-prose document and save the report again with --prose."
            ),
            detail={},
        )
    )
    return None


def _read_prose(path: str | None, plan_version: int | None) -> tuple[ReportProse | None, list[str]]:
    """The agent's prose at ``path`` as plain text, refused unless it names the newest saved plan.

    Ingest takes the markup out of each section (``report.prose``), then the
    model checks it: so a cap counts what the report shows. Prose written
    about another version would sit beside figures it never saw; a section
    the model does not know, or one over its cap, is refused by the model
    itself, naming it. Code never cuts the agent's text. Also returns the
    sections whose markup was taken out.
    """
    if path is None:
        return None, []
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refusal("report_prose_unreadable", f"Could not read the prose {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise Refusal("report_prose_unreadable", f"The prose {path} is not a JSON object.")
    unmarked = []
    for section in ("intro", "judgement"):
        if isinstance(raw.get(section), str):
            text = plain(raw[section])
            unmarked += [section] if text != raw[section].strip() else []
            raw[section] = text
    for section in ("decisions", "left_out"):
        given = raw.get(section)
        if isinstance(given, list) and all(isinstance(x, str) for x in given):
            lines = [plain_line(line) for line in given]
            unmarked += [section] if lines != [" ".join(x.split()) for x in given] else []
            raw[section] = lines
    try:
        prose = ReportProse.model_validate(raw)
    except ValueError as exc:
        raise Refusal(
            "report_prose_unreadable", f"Could not read the prose {path}: {unread(exc)}"
        ) from exc
    if prose.plan_version != plan_version:
        raise Refusal(
            "report_prose_other_plan",
            f"The prose names plan version {prose.plan_version}, and "
            + (
                f"the run's newest saved plan is version {plan_version}"
                if plan_version is not None
                else "the run holds no saved plan"
            )
            + ". Write it for the newest plan version, and save the report again.",
            detail={"prose_plan_version": prose.plan_version, "plan_version": plan_version},
        )
    return prose, unmarked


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
    # the plan was handed over with (D-43): past the highest number any day's
    # file holds, since an unchanged day writes none.
    out_dir = run.exports_dir
    export = _next_export(out_dir, args.name_prefix)

    exports: list[dict[str, Any]] = []
    for index, (start_km, end_km) in enumerate(itertools.pairwise(cuts), start=1):
        points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
        text = gpx_text(
            points,
            name=f"{track.name or 'Route'} — day {index}",
            description=(
                f"Day {index}: {start_km:.1f}–{end_km:.1f} km of {track.source_path}. "
                "Boundaries snap to the nearest recorded track point."
            ),
        )
        # A day whose track and boundaries are unchanged is the file it was:
        # named again, not written again (12-21: three byte-identical copies).
        previous = _newest_day_file(out_dir, args.name_prefix, index)
        written = previous is None or previous.read_text(encoding="utf-8") != text
        if written:
            path = out_dir / f"{args.name_prefix}-{index}-{export:03d}.gpx"
            path.write_text(text, encoding="utf-8")
        else:
            path = previous
        exports.append(
            {
                "day": index,
                "path": str(path),
                "written": written,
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
    kept = [day["day"] for day in exports if not day["written"]]
    message = (
        f"Wrote {len(exports) - len(kept)} day files to {out_dir} covering {total_km:.1f} km, "
        f"with boundaries from {boundaries_from}"
        + (
            f"; {'day' if len(kept) == 1 else 'days'} {', '.join(map(str, kept))} "
            "unchanged, named by the earlier file"
            if kept
            else ""
        )
        + ". Boundaries snap to the nearest recorded track point."
    )
    return Result.ok("export-days", message, data)


def _day_number(path: Path) -> int:
    """The export number a day file's name ends in: ``day-2-003.gpx`` is 3."""
    return int(path.stem.rsplit("-", 1)[1])


def _next_export(out_dir: Path, prefix: str) -> int:
    """One past every earlier export: its record's number, and any day file's of ``prefix``.

    A call that wrote no day file still has its record, so the two can part.
    """
    numbers = [
        _day_number(path)
        for path in out_dir.glob(f"{prefix}-*-*.gpx")
        if path.stem.rsplit("-", 1)[1].isdigit()
    ]
    return max(numbers + [len(list(out_dir.glob("exports-*.json")))], default=0) + 1


def _newest_day_file(out_dir: Path, prefix: str, day: int) -> Path | None:
    """The highest-numbered file of ``day``, or None where none was written."""
    files = [
        path
        for path in out_dir.glob(f"{prefix}-{day}-*.gpx")
        if path.stem[len(f"{prefix}-{day}-") :].isdigit()
    ]
    return max(files, key=_day_number, default=None)


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_report(subparsers)
    _add_export_days(subparsers)
