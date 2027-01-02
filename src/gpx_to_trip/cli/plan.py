"""The subcommands that save a plan and check it."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.assemble import (
    checklist_issues,
    cite_research,
    earlier_settles,
    fill_sources,
    judged_days,
    saved_plan_issues,
    settles_not_carried,
)
from gpx_to_trip.cli.parsing import add_command
from gpx_to_trip.cli.support import call_parameters
from gpx_to_trip.constants.pacing import DEFAULT_ASCENT_PENALTY_H_PER_1000M, DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.models.plan import DayJudgement, Plan
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import MergedCandidates, WorkerResult
from gpx_to_trip.models.stages import BreakAdjustment, StageAdjustment, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidates
from gpx_to_trip.pacing import trip_pacing
from gpx_to_trip.report.content import day_contents, failed_searches
from gpx_to_trip.report.day_view import day_view
from gpx_to_trip.request.review import plan_input_issues, spare_time_issues
from gpx_to_trip.research.merge import researched, unanswered_topics
from gpx_to_trip.run_inputs import document_read, inputs_outside, superseded_inputs
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.reading import (
    current_variant,
    inside_the_run,
    outside_run_issues,
    plan_pass,
    plan_versions,
    read_model,
    read_selected,
    research_plans,
    revision_unchanged,
    run_sources,
    worker_result_paths,
)
from gpx_to_trip.types.check_result import ValidationReport
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.validate import validate_plan

__all__ = ["add_subcommands"]


def _add_save_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-plan",
        "Check a plan against the Plan model and save it as the next version in a run.",
        reads=(
            "the draft, the selection or its adjustment, the newest merged research, the day "
            "judgements, the request (--request), the stop candidates (--candidates), the "
            "source registers"
        ),
        writes="plans/plan-v<N>.json",
        decisions="R-06, D-13, D-56, D-59, D-60, D-64, D-68, D-89",
    )
    parser.add_argument("plan", help="Path to the plan JSON to save.")
    parser.add_argument(
        "--judgement",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A day-judgement document laid over the selected variant's day, repeatable, one "
            "per day in riding order: the overnight area named for the rider, the boundary's "
            "reason, assumptions and uncertainties. Only where the plan is built from the "
            "run's selection, which is when the plan lists no days of its own."
        ),
    )
    parser.add_argument(
        "--request",
        default=None,
        help="The request record the plan answers, in the run (default: the run's newest).",
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help=(
            "The stop candidates the plan's stops answer, in the run (default: the run's "
            "newest). They must have been resolved against the same request version."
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
    document, basis = _draft(run, args)

    # A judgement and the request documents are the run's, so one from
    # elsewhere would put text in the plan this run cannot show (D-43).
    outside = inputs_outside(
        run,
        [
            *(("judgement", name) for name in args.judgement or []),
            ("request", args.request),
            ("stop-candidates", args.candidates),
        ],
    )
    if outside:
        return Result.from_issues(
            "save-plan",
            "Nothing was saved.",
            None,
            outside_run_issues("save-plan", outside, str(run.path)),
        )

    answers = _read_answers(run, args, document)
    refused = plan_input_issues(
        answers.submitted.request,
        answers.record,
        answers.request_relative,
        answers.candidates_request,
    )
    refused += spare_time_issues(answers.record.request, answers.submitted.days)
    refused += checklist_issues(answers.submitted)
    if refused:
        return Result.from_issues(
            "save-plan", f"Refused: {refused[0].message} Nothing was saved.", None, refused
        )

    previous = plan_versions(run.path)
    plan, written = _write_plan(run, args, answers, basis, previous)
    issues = saved_plan_issues(answers.submitted.version, plan)
    if basis.variant_id and basis.selection_read is not None and basis.selection_read.row:
        issues += settles_not_carried(
            plan,
            _earlier_settles(run, str(basis.selection_read.row["path"]), basis.adjustment_path),
        )
    return Result.from_issues(
        "save-plan",
        _saved_message(plan, basis, written),
        _saved_data(plan, basis, answers, previous, written),
        [*issues, *revision_unchanged(written)],
    )


@dataclass(frozen=True)
class _Basis:
    """Where a plan's days came from: the run's selection, or the plan's own list."""

    selection_read: DocumentRead | None
    variant_id: str | None
    adjustment_path: str | None
    research_path: str | None
    research_cited: list[str]


def _draft(run: Run, args: argparse.Namespace) -> tuple[dict[str, Any], _Basis]:
    """The plan the caller submitted, with its days built from the selection where it has none."""
    try:
        document = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    except ValueError as exc:
        # The code stays ``invalid_plan``: a file that is not JSON is a plan
        # that cannot be read, which is what the caller was told before the
        # plan was parsed in two steps rather than one.
        raise Refusal("invalid_plan", f"Could not read the plan: {exc}") from exc

    # Built from the run's selection where nothing else gives the days: the
    # variant the agent chose at the end of §4 (D-59).
    selection_read: DocumentRead | None = None
    variant_id: str | None = None
    adjustment_path: str | None = None
    research_path: str | None = None
    research_cited: list[str] = []
    if not document.get("days"):
        selection_read = document_read(run, "selection")
        if selection_read.path is not None:
            built = _selected_days(run, list(args.judgement or []))
            document["days"], document["pacing"] = built.days, built.pacing
            variant_id, adjustment_path = built.variant_id, built.adjustment
            research_path, research_cited = built.research, built.research_cited
    if args.judgement and variant_id is None:
        raise Refusal(
            "judgement_without_selection",
            "--judgement lays a judgement over a selected variant's day, and this call builds "
            "no plan from a selection: the plan lists its own days, or the run holds no "
            "selection. Run select-variant, and leave the days out of the plan.",
        )
    return document, _Basis(
        selection_read, variant_id, adjustment_path, research_path, research_cited
    )


@dataclass(frozen=True)
class _Answers:
    """The request version and stop candidates the plan answers, and the plan as submitted."""

    request_read: DocumentRead
    request_relative: str
    record: RequestRecord
    candidates_read: DocumentRead
    candidates_request: str | None
    submitted: Plan
    sources_filled: Any


def _read_answers(run: Run, args: argparse.Namespace, document: dict[str, Any]) -> _Answers:
    # The request version the plan answers and the candidates its stops answer,
    # named in the version's row (D-56): a plan is checked against what it
    # answered, and a later revision of either is visible as one.
    request_read = document_read(run, "request-record", args.request)
    if request_read.path is None or request_read.row is None:
        raise Refusal(
            "request_missing",
            "This run holds no request record, so there is nothing the plan answers. Run "
            "save-request first; it takes a rider's own request file as well as a drafted one.",
        )
    record = read_model(
        request_read.path,
        RequestRecord,
        "request_unreadable",
        f"the request record {request_read.path}",
    )
    # The request is the record's, copied by the tool rather than retyped by
    # the agent (every run before it copied it into the draft by hand).
    # A draft that carries one is still compared with the record.
    if "request" not in document:
        document["request"] = record.request.model_dump(mode="json")
    submitted = Plan.model_validate(document)
    held, conflicting = run_sources(run)
    submitted, sources_filled = fill_sources(submitted, held, conflicting)

    candidates_read = document_read(run, "stop-candidates", args.candidates)
    candidates_request = None
    if candidates_read.path is not None:
        candidates_request = read_model(
            candidates_read.path,
            StopCandidates,
            "stop_candidates_unreadable",
            f"the stop candidates {candidates_read.path}",
        ).request_record
    return _Answers(
        request_read,
        str(request_read.row["path"]),
        record,
        candidates_read,
        candidates_request,
        submitted,
        sources_filled,
    )


def _write_plan(
    run: Run,
    args: argparse.Namespace,
    answers: _Answers,
    basis: _Basis,
    previous: list[int],
) -> tuple[Plan, Document]:
    """The plan as the next version, derived from every document it was built from."""
    answered = [answers.request_relative] + (
        [str(answers.candidates_read.row["path"])]
        if answers.candidates_read.row is not None
        else []
    )
    version = (previous[-1] if previous else 0) + 1
    plan = answers.submitted.model_copy(
        update={"version": version, "created_at": datetime.now(UTC)}
    )
    # The version in the document and the number the run assigns it are the
    # same count, by the same rule over the same files.

    # The plan version's row is what the manifest's mapping is read off: it
    # names the day documents this version was built from, each of which names
    # the documents behind it (D-45).
    selection_read = basis.selection_read
    document = run.write_revision(
        "plan",
        plan.model_dump(mode="json"),
        directory="plans",
        parameters=call_parameters(args, "plan", "judgement", "request", "candidates"),
        derived_from=[
            *answered,
            *(
                [str(selection_read.row["path"])]
                if basis.variant_id and selection_read and selection_read.row
                else []
            ),
            *([basis.adjustment_path] if basis.adjustment_path else []),
            *([basis.research_path] if basis.research_path else []),
            *inside_the_run(run, list(args.judgement or [])),
        ],
    )
    if not document.written:
        # The run already holds this plan: report the version it holds, not
        # the one this call would have written (D-44).
        plan = Plan.model_validate_json(document.path.read_text(encoding="utf-8"))
    return plan, document


def _saved_message(plan: Plan, basis: _Basis, document: Document) -> str:
    return (
        f"Saved version {plan.version} of {plan.title!r} with {len(plan.days)} days "
        f"to {document.path}."
        if document.written
        else f"Version {plan.version} of {plan.title!r}: {document.stated}."
    ) + (
        f" Built from {basis.variant_id}, as the run's selection chose it"
        + (f" and {basis.adjustment_path} adjusted it." if basis.adjustment_path else ".")
        if basis.variant_id
        else ""
    )


def _saved_data(
    plan: Plan, basis: _Basis, answers: _Answers, previous: list[int], document: Document
) -> dict[str, Any]:
    return {
        "path": str(document.path),
        "version": plan.version,
        "previous_versions": previous,
        "title": plan.title,
        "days": len(plan.days),
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "selection": basis.selection_read.to_dict()
        if basis.variant_id and basis.selection_read
        else None,
        "variant_id": basis.variant_id,
        "adjustment": basis.adjustment_path,
        "research": basis.research_path,
        "research_cited": basis.research_cited,
        "request_record": answers.request_read.to_dict(),
        "stop_candidates": answers.candidates_read.to_dict(),
        "sources_filled": answers.sources_filled,
        # Each day as the chat shows it and the report will: quoted as is.
        "day_view": day_view(day_contents(plan), "plan"),
        "note": (
            "Saving checks the plan's structure, not its truth. Run validate-plan for the "
            "constraint and consistency checks."
        ),
    }


def _earlier_settles(
    run: Run, selection_path: str, adjustment_path: str | None
) -> dict[str, tuple[str, BreakAdjustment]]:
    """The settles of every adjustment not made against this selection, newest per place.

    An unreadable adjustment is no settle anyone could carry, and is skipped.
    """
    read = []
    for row in sorted(run.documents("adjustment"), key=lambda r: r.get("number") or 0):
        path = str(row.get("path"))
        if path == adjustment_path or selection_path in (row.get("derived_from") or []):
            continue
        try:
            read.append(
                (path, StageAdjustment.model_validate_json((run.path / path).read_text("utf-8")))
            )
        except (OSError, ValueError):
            continue
    return earlier_settles(read)


def _selected_days(run: Run, judgements: list[str]) -> SelectedDays:
    """The selected variant's days with a judgement over each, and the trip's pacing.

    The proposal is the one the selection names in its row, not the run's
    newest: a newer proposal makes the selection stale, which
    ``plan_inputs_are_current`` reports, rather than silently swapping the days
    under it. The variant is the one the selection's newest adjustment leaves,
    applied again from its list (D-60), and the pacing is the proposal's, which
    the plan records once rather than per day. Each stop then cites what the
    run's newest merged research found about its place (D-64), adjusted or not.
    """
    selected = read_selected(run)
    variant, adjustment = current_variant(run, selected)
    merged_read = document_read(run, MERGED_CANDIDATES)
    merged_path: str | None = None
    cited: list[str] = []
    if merged_read.path is not None and merged_read.row is not None:
        try:
            merged = MergedCandidates.model_validate_json(
                merged_read.path.read_text(encoding="utf-8")
            )
        except (OSError, ValueError) as exc:
            raise Refusal(
                "research_unreadable",
                f"Could not read the run's research from {merged_read.path}: {exc}.",
            ) from exc
        by_ref = {f"{t}/{i}": ids for (t, i), ids in researched(merged).source_ids.items()}
        variant, cited = cite_research(variant, by_ref)
        merged_path = str(merged_read.row["path"])
    days, variant_id, adjustment = _judged(variant, judgements, adjustment)
    return SelectedDays(days, variant_id, adjustment, selected.proposal.pacing, merged_path, cited)


@dataclass(frozen=True)
class SelectedDays:
    """What ``save-plan`` builds a plan's days from, and the documents it read for them."""

    days: list[dict[str, Any]]
    variant_id: str
    adjustment: str | None
    pacing: Any
    research: str | None
    research_cited: list[str]


def _judged(
    variant: StageVariant, judgements: list[str], adjustment: str | None
) -> tuple[list[dict[str, Any]], str, str | None]:
    """A variant's days with one judgement laid over each, in riding order."""
    read: list[DayJudgement] = []
    for name in judgements:
        read.append(
            read_model(Path(name), DayJudgement, "judgement_unreadable", f"the judgement {name}")
        )
    days = [day.model_dump(mode="json") for day in judged_days(variant, read)]
    return days, variant.variant_id, adjustment


def _plan_answers(
    args: argparse.Namespace,
) -> tuple[list | None, list[dict[str, str]] | None, list[str] | None]:
    """The candidates, the superseded inputs and the failed categories of a plan the run saved.

    All are None where there is no run or the plan is not one of its
    documents -- nobody can say what it answered. A saved plan that names no
    candidates version answered none, which is an empty list, not None; one
    with no discovery pass behind it leaves what failed None.
    """
    if not args.run:
        return None, None, None
    run = open_run(args.run)
    relative = inside_the_run(run, [args.plan])
    rows = {row.get("path"): row for row in run.documents()}
    row = rows.get(relative[0]) if relative else None
    if row is None:
        return None, None, None
    answered = list(row.get("derived_from") or [])
    named = [path for path in answered if (rows.get(path) or {}).get("kind") == "stop-candidates"]
    candidates: list = []
    for path in named:
        candidates = read_model(
            run.path / path,
            StopCandidates,
            "stop_candidates_unreadable",
            f"the stop candidates {path} the plan names",
        ).candidates
    document = plan_pass(run, answered)
    failed = None if document is None else [name for name, _ in failed_searches(document)]
    return candidates, superseded_inputs(run, relative[0]), failed


def _add_validate_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "validate-plan",
        "Check a saved plan against its own recorded data and constraints.",
        reads=(
            "the plan; with --run, its request, stop candidates, discovery pass, the worker "
            "results it saved and its research plans"
        ),
        writes="validation/validation-<NNN>.json with --run",
        decisions="D-14, D-15, D-28, D-29, D-56, D-66, D-71, D-74, D-84",
    )
    parser.add_argument("plan", help="Path to a plan JSON file.")
    parser.add_argument(
        "--avg-speed-kmh",
        type=float,
        default=None,
        help=(
            "Only for a plan that recorded no pacing: a plan built from a selection is "
            "rechecked at the pacing it records. Without this, such a plan is checked at the "
            "average its request states, else at the project's own parameters."
        ),
    )
    parser.add_argument(
        "--flat-speed-kmh",
        type=float,
        default=None,
        help=f"As --avg-speed-kmh, for the default model (default: {DEFAULT_FLAT_SPEED_KMH}).",
    )
    parser.add_argument(
        "--ascent-penalty-h-per-1000m",
        type=float,
        default=None,
        help=(
            "As --avg-speed-kmh, for the default model "
            f"(default: {DEFAULT_ASCENT_PENALTY_H_PER_1000M})."
        ),
    )
    parser.add_argument(
        "--run",
        default=None,
        help=(
            "Path to a run directory created by new-run. The call is recorded in the run's "
            "event log, the verdict is saved there, and the plan is checked against the "
            "research the run saved; without it nothing research recorded can be checked, "
            "and those checks report themselves unverifiable rather than passing."
        ),
    )
    parser.set_defaults(handler=_handle_validate_plan)


def _handle_validate_plan(args: argparse.Namespace) -> Result:
    """Validate a plan, and where the run has research, against that too.

    This is the first check wanting a run artifact rather than only the plan.
    The seam is decided here: the cli loads the worker results and passes
    models in, so `validate` keeps off the filesystem and still gets to compare
    the plan with what the workers recorded.
    """
    plan = Plan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))

    # The run's saved results alone: a result passed by path would be a copy
    # from anywhere, past the boundary that checked it (D-17).
    paths = worker_result_paths(open_run(args.run)) if args.run else None

    worker_results = None
    if paths is not None:
        worker_results = []
        for path in paths:
            try:
                worker_results.append(
                    WorkerResult.model_validate_json(path.read_text(encoding="utf-8"))
                )
            except OSError as exc:
                return Result.input_error(
                    "validate-plan",
                    "worker_result_unreadable",
                    f"Could not read the worker result from {path}: {exc}",
                )

    # Each standing brief answered by a saved result, as the merge
    # requires (D-71); None without a run, where nobody looked.
    plans = research_plans(open_run(args.run)) if args.run else None
    unanswered = unanswered_topics(worker_results or [], plans) if plans is not None else None

    # What the plan answered, read off its own row rather than the run's newest
    # (D-56): a plan is checked against the request version and candidates it
    # names, and a revision of either since is reported as one.
    stop_candidates, superseded, failed_categories = _plan_answers(args)

    report = validate_plan(
        plan,
        pacing=trip_pacing(
            plan.request,
            avg_speed_kmh=args.avg_speed_kmh,
            flat_speed_kmh=args.flat_speed_kmh,
            ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
        ),
        worker_results=worker_results,
        unanswered_topics=unanswered,
        stop_candidates=stop_candidates,
        superseded=superseded,
        failed_categories=failed_categories,
        research_days=None if plans is None else {p.day for p in plans},
    )

    passed = sum(1 for check in report.checks if check.status == "pass")
    message = (
        f"Validated {len(plan.days)} days of {plan.title!r}: "
        f"{passed} of {len(report.checks)} checks passed."
    )
    data = report.to_dict()
    data["worker_results"] = [str(path) for path in paths] if paths is not None else None
    data["recorded_as"], not_recorded = _record_validation(args, report, data)
    if data["recorded_as"] is not None:
        message += f" Recorded as {data['recorded_as']}."
    issues = report.issues() + ([not_recorded] if not_recorded else [])
    return Result.from_issues("validate-plan", message, data, issues)


def _record_validation(
    args: argparse.Namespace, report: ValidationReport, data: dict[str, Any]
) -> tuple[str | None, Issue | None]:
    """Write the verdict into the run, bound to the plan version it checked.

    Without this a verdict lived only in the response, so ``save-report``
    could name a plan whose checks never ran, or ran on an earlier version
    (D-66). The binding is the row's ``derived_from``, the
    relation every document already uses, so a reader finds a plan's
    verdicts the way it finds anything else derived from it.

    A call without ``--run`` is exploratory and goes unrecorded, as every
    calculation tool's does. With ``--run``, a verdict that cannot be
    recorded -- the plan is not one of the run's documents -- is reported
    rather than lost: a report saved later would otherwise read the plan as
    never validated with no word of why. A closed run never gets here: the
    command line refuses the call first (D-47).
    """
    if not args.run:
        return None, None
    run = open_run(args.run)
    relative = inside_the_run(run, [args.plan])
    plan_relative = relative[0] if relative else None
    is_document = any(row.get("path") == plan_relative for row in run.documents("plan"))
    if is_document:
        document = run.write_document(
            "validation",
            # The overall status is in the document, unlike in ``data``: here
            # there is no envelope to carry it.
            {"plan": plan_relative, "status": report.status, **data},
            directory="validation",
            parameters=call_parameters(
                args, "avg_speed_kmh", "flat_speed_kmh", "ascent_penalty_h_per_1000m"
            ),
            derived_from=[plan_relative],
        )
        return document.relative, None
    reason = (
        f"{args.plan} is not a plan version this run saved, so there is no version to "
        "bind the verdict to. Validate the run's own plans/plan-v<N>.json."
    )
    return None, Issue(
        code="validation_not_recorded",
        severity="warning",
        message=f"The verdict is in this response only. {reason}",
        detail={"plan": args.plan, "run": args.run},
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_plan(subparsers)
    _add_validate_plan(subparsers)
