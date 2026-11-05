"""The subcommands that plan and save research, save and check a plan, and export days."""

from __future__ import annotations

import argparse
import itertools
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .cli_support import add_command, add_run_option
from .day import discovered_places
from .geo import path_length_m
from .gpx_io import load_track, slice_points, write_gpx
from .models import Plan, ResearchPlan, WorkerResult
from .research import assign, review_research_plan
from .result import Issue, Result
from .runs import open_run
from .schedule import DEFAULT_ASCENT_PENALTY_H_PER_1000M, DEFAULT_FLAT_SPEED_KMH, SpeedModel
from .validate import validate_plan

__all__ = ["add_subcommands"]


def _add_save_research_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-research-plan",
        "Distribute a run's retrieval cap across research topics and save the plan in a run.",
    )
    parser.add_argument(
        "plan", help="Path to the research plan JSON. See `schema --model research-plan`."
    )
    parser.add_argument(
        "--places",
        default=None,
        help=(
            "A places.json from find-places-along-route (default: the run's own), read for "
            "each candidate's name, categories and position. The candidate list is read "
            "from discovery rather than retyped beside it."
        ),
    )
    parser.add_argument(
        "--run",
        required=True,
        help=(
            "Path to a run directory created by new-run. The research plan is saved inside "
            "it and the call is recorded in its event log."
        ),
    )
    parser.set_defaults(handler=_handle_save_research_plan)


def _handle_save_research_plan(args: argparse.Namespace) -> Result:
    """Record what each worker was asked, and what it may spend, before it spends it.

    The brief used to exist only in the transcript, so nothing in a run
    recorded what a worker was asked, what it was allowed to spend, or what was
    deliberately left out. With two workers it is also the only place a shared
    cap can be enforced: neither can read a counter the other is writing, so
    the cap of A-17 is pre-allocated here and the sum is checked against it.

    The planner distributes and the worker researches. Nothing here retrieves
    anything.
    """
    run = open_run(args.run)
    submitted = ResearchPlan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))

    places_path = Path(args.places) if args.places else run.path / "places" / "places.json"
    try:
        discovered = discovered_places(places_path).places
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "save-research-plan",
            "places_unreadable",
            f"Could not read the discovered places from {places_path}: {exc}. A candidate "
            "list is resolved against what the run discovered, so there is nothing to "
            "resolve it against.",
        )

    review = review_research_plan(submitted, discovered)
    if review.refused:
        return Result.from_issues(
            "save-research-plan",
            f"Refused to save the research plan for day {submitted.day}. Nothing was written.",
            {
                "day": submitted.day,
                "allocated": submitted.allocated(),
                "cap": submitted.retrieval_cap,
                "places": str(places_path),
            },
            review.issues,
        )

    version = _research_plan_count(run.path) + 1
    plan = assign(review.plan, run.run_id, version)
    relative = f"workers/research-plan-{version}.json"
    path = run.write_json(relative, plan.model_dump(mode="json"))
    run.update_manifest()

    topics = [
        {
            "name": topic.name,
            "worker": topic.worker,
            "depth": topic.depth,
            "retrieval_quota": topic.retrieval_quota,
            "claims": topic.claims,
            "candidates": len(topic.candidates),
        }
        for topic in plan.topics
    ]
    message = (
        f"Saved research plan {version} for day {plan.day}: {len(plan.topics)} topics, "
        f"{plan.allocated()} of {plan.retrieval_cap} retrievals allocated, "
        f"{sum(len(topic.candidates) for topic in plan.topics)} candidates."
    )
    data = {
        "path": str(path),
        "version": version,
        "run_id": plan.run_id,
        "day": plan.day,
        "from_km": plan.from_km,
        "to_km": plan.to_km,
        "cap": plan.retrieval_cap,
        "cap_reason": plan.cap_reason,
        "allocated": plan.allocated(),
        "unallocated": plan.retrieval_cap - plan.allocated(),
        "places": str(places_path),
        "topics": topics,
        "note": (
            "Every candidate's name, categories and position were read from the places "
            "artifact above. Saving records the distribution; it retrieves nothing and "
            "establishes nothing about whether the quotas are enough."
        ),
    }
    return Result.from_issues("save-research-plan", message, data, review.issues)


def _research_plan_count(run_path: Path) -> int:
    """How many research plans this run already holds."""
    return len(list((run_path / "workers").glob("research-plan-*.json")))


def _add_save_worker_result(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-worker-result",
        "Check a research worker's output against the WorkerResult model and save it in a run.",
    )
    parser.add_argument("result", help="Path to the worker result JSON to save.")
    parser.add_argument(
        "--run",
        required=True,
        help=(
            "Path to a run directory created by new-run. The result is saved inside it and "
            "the call is recorded in its event log."
        ),
    )
    parser.set_defaults(handler=_handle_save_worker_result)


def _handle_save_worker_result(args: argparse.Namespace) -> Result:
    """Validate a worker's output against the model, then save it into the run.

    This is the only way a worker's output enters a run. A worker writing raw
    JSON into the run directory would bypass the model boundary the
    architecture requires, so the structure is checked here and a result that
    cites a source it does not carry is refused rather than stored: a dangling
    citation inside a worker result would reach the plan as evidence that
    resolves to nothing.
    """
    run = open_run(args.run)
    result = WorkerResult.model_validate_json(Path(args.result).read_text(encoding="utf-8"))

    issues = _worker_result_issues(result)
    if any(issue.severity == "error" for issue in issues):
        return Result.from_issues(
            "save-worker-result",
            (
                f"Refused to save {result.worker!r}'s result: its citations do not resolve "
                "within it. Nothing was written."
            ),
            None,
            issues,
        )

    previous = _worker_result_count(run.path, result.worker)
    relative = f"workers/{_slug(result.worker)}-{previous + 1}.json"
    path = run.write_json(relative, result.model_dump(mode="json"))
    run.update_manifest()

    message = (
        f"Saved {result.worker!r}'s result for {result.task!r}: "
        f"{len(result.candidates)} candidates, {len(result.sources)} sources, "
        f"{len(result.failed_research)} unsuccessful searches."
    )
    data = {
        "path": str(path),
        "worker": result.worker,
        "task": result.task,
        "candidates": len(result.candidates),
        "sources": len(result.sources),
        "uncertainties": len(result.uncertainties),
        "failed_research": len(result.failed_research),
        "budget_note": result.budget_note,
        "note": (
            "Saving checks the result's structure and that its citations resolve. It "
            "establishes nothing about whether the research was any good."
        ),
    }
    return Result.from_issues("save-worker-result", message, data, issues)


def _worker_result_issues(result: WorkerResult) -> list[Issue]:
    """What the saved result says about itself that a reader has to know."""
    issues: list[Issue] = []
    known = {source.id for source in result.sources}

    dangling = sorted(
        {
            source_id
            for candidate in result.candidates
            for source_id in candidate.source_ids
            if source_id not in known
        }
    )
    if dangling:
        issues.append(
            Issue(
                code="worker_source_ids_resolve",
                severity="error",
                message=(
                    f"{len(dangling)} cited source ids are not carried in this result: "
                    f"{', '.join(dangling)}. A citation pointing at nothing is worse than "
                    "no citation."
                ),
                detail={"source_ids": dangling},
            )
        )

    unsourced = [candidate.name for candidate in result.candidates if not candidate.source_ids]
    if unsourced:
        issues.append(
            Issue(
                code="worker_candidate_without_source",
                severity="warning",
                message=(
                    f"{len(unsourced)} candidates carry no source, so nothing supports them. "
                    "The coordinator cannot put an unsupported candidate in a plan as a "
                    "researched claim."
                ),
                detail={"candidates": unsourced[:20], "total": len(unsourced)},
            )
        )

    if not result.candidates:
        issues.append(
            Issue(
                code="worker_found_nothing",
                severity="info",
                message=(
                    "This result holds no candidate. That is what the research returned, not "
                    "evidence that nothing is there, and the plan has to say which."
                ),
                detail={
                    "failed_research": len(result.failed_research),
                    "uncertainties": len(result.uncertainties),
                },
            )
        )
        if not result.failed_research and not result.uncertainties:
            issues.append(
                Issue(
                    code="worker_silent_about_finding_nothing",
                    severity="warning",
                    message=(
                        "The result holds no candidate and says nothing about why. A reader "
                        "cannot tell a search that failed from a search that was never run."
                    ),
                    detail={},
                )
            )

    return issues


def _worker_result_count(run_path: Path, worker: str) -> int:
    """How many results this worker has already saved in the run."""
    return len(list((run_path / "workers").glob(f"{_slug(worker)}-*.json")))


def _slug(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "worker"


def _add_save_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-plan",
        "Check a plan against the Plan model and save it as the next version in a run.",
    )
    parser.add_argument("plan", help="Path to the plan JSON to save.")
    parser.add_argument(
        "--day",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A day built by assemble-day, repeatable, in riding order. The days are read "
            "from these files rather than from the plan, so a day's figures reach the plan "
            "without passing through anyone's hands. A plan that also lists days of its own "
            "is refused: two sources for one field is how they come to disagree."
        ),
    )
    parser.add_argument(
        "--run",
        required=True,
        help=(
            "Path to a run directory created by new-run. The plan is saved inside it and "
            "the call is recorded in its event log."
        ),
    )
    parser.set_defaults(handler=_handle_save_plan)


def _handle_save_plan(args: argparse.Namespace) -> Result:
    """Validate a plan against the model, then save it as a new version.

    This is the only way a plan enters a run, so the structure is enforced
    where the plan is written rather than only where it is later checked. A
    misspelled field is rejected here instead of becoming a plan with a limit
    nobody applied, and a version is assigned rather than taken on trust (R-06).
    """
    run = open_run(args.run)
    try:
        document = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    except ValueError as exc:
        # The code stays ``invalid_plan``: a file that is not JSON is a plan
        # that cannot be read, which is what the caller was told before the
        # plan was parsed in two steps rather than one.
        return Result.input_error("save-plan", "invalid_plan", f"Could not read the plan: {exc}")

    if args.day:
        if document.get("days"):
            return Result.input_error(
                "save-plan",
                "plan_days_given_twice",
                "The plan file already lists days and --day was given as well. Remove the "
                "days from the plan: a day belongs to the file assemble-day wrote, and two "
                "sources for one field is how they come to disagree.",
            )
        days = []
        for name in args.day:
            try:
                days.append(json.loads(Path(name).read_text(encoding="utf-8")))
            except (OSError, ValueError) as exc:
                return Result.input_error(
                    "save-plan", "day_unreadable", f"Could not read the day from {name}: {exc}"
                )
        document["days"] = days

    submitted = Plan.model_validate(document)

    previous = _plan_versions(run.path)
    version = (previous[-1] if previous else 0) + 1
    plan = submitted.model_copy(update={"version": version, "created_at": datetime.now(UTC)})

    relative = f"plans/plan-v{version}.json"
    path = run.write_json(relative, plan.model_dump(mode="json"))
    run.update_manifest()

    issues: list[Issue] = []
    if submitted.version != version:
        issues.append(
            Issue(
                code="plan_version_assigned",
                severity="info",
                message=(
                    f"The submitted plan said version {submitted.version}; it was saved as "
                    f"version {version}, the next one in this run. Versions are assigned "
                    "here so a revision cannot overwrite the plan it revises."
                ),
                detail={"submitted": submitted.version, "assigned": version},
            )
        )
    if not plan.days:
        issues.append(
            Issue(
                code="plan_has_no_days",
                severity="warning",
                message=(
                    "The plan holds no riding day. It is saved as given, and validate-plan "
                    "will report it: a plan with no day is a record of work in progress, "
                    "not a trip."
                ),
                detail={},
            )
        )

    message = f"Saved version {version} of {plan.title!r} with {len(plan.days)} days to {path}."
    data = {
        "path": str(path),
        "version": version,
        "previous_versions": previous,
        "title": plan.title,
        "days": len(plan.days),
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "day_files": list(args.day or []),
        "note": (
            "Saving checks the plan's structure, not its truth. Run validate-plan for the "
            "constraint and consistency checks."
        ),
    }
    return Result.from_issues("save-plan", message, data, issues)


def _plan_versions(run_path: Path) -> list[int]:
    """Versions already saved in this run, ascending."""
    versions = []
    for path in (run_path / "plans").glob("plan-v*.json"):
        try:
            versions.append(int(path.stem.removeprefix("plan-v")))
        except ValueError:
            # A file someone else dropped in the directory is not a version.
            continue
    return sorted(versions)


def _add_validate_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "validate-plan",
        "Check a saved plan against its own recorded data and constraints.",
    )
    parser.add_argument("plan", help="Path to a plan JSON file.")
    parser.add_argument("--flat-speed-kmh", type=float, default=DEFAULT_FLAT_SPEED_KMH)
    parser.add_argument(
        "--ascent-penalty-h-per-1000m",
        type=float,
        default=DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    )
    add_run_option(parser)
    parser.set_defaults(handler=_handle_validate_plan)


def _handle_validate_plan(args: argparse.Namespace) -> Result:
    plan = Plan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))
    report = validate_plan(
        plan,
        speed_model=SpeedModel(
            flat_speed_kmh=args.flat_speed_kmh,
            ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
        ),
    )

    passed = sum(1 for check in report.checks if check.status == "pass")
    message = (
        f"Validated {len(plan.days)} days of {plan.title!r}: "
        f"{passed} of {len(report.checks)} checks passed."
    )
    return Result.from_issues("validate-plan", message, report.to_dict(), report.issues())


def _add_export_days(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "export-days",
        "Split a GPX track into one file per riding day at the given boundaries.",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--boundaries-km",
        required=True,
        help=(
            "Comma-separated cumulative distances where days end, excluding the start and "
            "the end of the track. Example: 62,124"
        ),
    )
    parser.add_argument("--out-dir", required=True, help="Directory to write the day files into.")
    parser.add_argument("--name-prefix", default="day", help="Filename prefix (default: day).")
    add_run_option(parser)
    parser.set_defaults(handler=_handle_export_days)


def _handle_export_days(args: argparse.Namespace) -> Result:
    track = load_track(args.gpx)
    boundaries = _parse_boundaries(args.boundaries_km)

    total_km = path_length_m(track.points) / 1000.0
    beyond = [km for km in boundaries if km >= total_km]
    if beyond:
        raise ValueError(
            f"Boundaries {beyond} are at or past the track length of {total_km:.1f} km."
        )

    cuts = [0.0, *boundaries, total_km]
    out_dir = Path(args.out_dir)

    exports: list[dict[str, Any]] = []
    for index, (start_km, end_km) in enumerate(itertools.pairwise(cuts), start=1):
        points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
        path = write_gpx(
            points,
            out_dir / f"{args.name_prefix}-{index}.gpx",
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
        "boundary_note": (
            "Day boundaries snap to the nearest recorded track point, so exported "
            "distances differ slightly from the requested boundaries."
        ),
        "days": exports,
    }
    message = (
        f"Wrote {len(exports)} day files to {out_dir} covering {total_km:.1f} km. "
        "Boundaries snap to the nearest recorded track point."
    )
    return Result.ok("export-days", message, data)


def _parse_boundaries(value: str) -> list[float]:
    """Parse and validate a comma-separated list of day boundaries in kilometres."""
    parts = [part.strip() for part in value.split(",") if part.strip()]
    try:
        boundaries = [float(part) for part in parts]
    except ValueError:
        raise ValueError(f"Could not parse boundaries {value!r}; expected numbers.") from None

    if any(km <= 0 for km in boundaries):
        raise ValueError("Boundaries must be greater than zero.")
    if boundaries != sorted(boundaries) or len(set(boundaries)) != len(boundaries):
        raise ValueError("Boundaries must be strictly increasing.")
    return boundaries


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_research_plan(subparsers)
    _add_save_worker_result(subparsers)
    _add_save_plan(subparsers)
    _add_validate_plan(subparsers)
    _add_export_days(subparsers)
