"""The subcommand that saves a research worker's result (§5)."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_places_option
from gpx_to_trip.cli.support import worker_slug, write_worker_result
from gpx_to_trip.constants.research import BRIEF, PREFETCH, RESEARCH_PLAN
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.research import WorkerBrief
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.research.plan_review import place_reference
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.reading import inside_the_run, read_discovered, recorded_sources
from gpx_to_trip.types.research import WorkerReview
from gpx_to_trip.types.result import Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.worker.intake import (
    IntakeRefusal,
    brief_named,
    read_worker_result,
    worker_named,
)
from gpx_to_trip.worker.review import review_worker_result, standing_brief, standing_briefs
from gpx_to_trip.worker.spend import candidate_spend

__all__ = ["add_subcommands"]


def _brief_prefetch_sources(
    run: Run, brief: WorkerBrief, brief_row: Mapping[str, Any] | None
) -> dict[str, Source]:
    """The prefetch records a brief's candidates cite, read from the prefetch it was built from.

    The prefetch is named by the brief's own row in the run (``derived_from``),
    not in the brief: a pointer in the brief is one its worker opened and the
    path hook refused (D-91), reported as a brief fault. Empty where the brief
    used no prefetch or the document cannot be read: a citation of one is then
    unresolved, as any other is.
    """
    prefetches = {str(row.get("path")) for row in run.documents(PREFETCH)}
    paths = [p for p in (brief_row or {}).get("derived_from") or [] if p in prefetches]
    if not paths:
        return {}
    cited = {p.source_id for c in brief.candidates for p in c.prefetched}
    try:
        document = Prefetch.model_validate_json((run.path / paths[0]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {source.id: source for source in document.sources if source.id in cited}


def _read_plans(run: Run) -> dict[int, tuple[Mapping[str, Any], ResearchPlan]]:
    """The run's research plans by version, each with its row; an unreadable one left out.

    Unreadable is treated as absent on purpose: the quota check is one more
    thing a result's response says, and a plan nobody can parse must not stop
    a worker's output entering the run.
    """
    plans: dict[int, tuple[Mapping[str, Any], ResearchPlan]] = {}
    for row in run.documents(RESEARCH_PLAN):
        try:
            plan = ResearchPlan.model_validate_json(
                (run.path / str(row["path"])).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        plans[plan.version] = (row, plan)
    return plans


def _worker_briefs(run: Run, worker: str) -> list[tuple[str, WorkerBrief]]:
    """The worker's briefs in the run, oldest first, with their paths; unreadable ones left out."""
    briefs = []
    for row in run.documents(BRIEF, discriminator=worker_slug(worker)):
        try:
            briefs.append(
                (
                    str(row["path"]),
                    WorkerBrief.model_validate_json(
                        (run.path / str(row["path"])).read_text(encoding="utf-8")
                    ),
                )
            )
        except (OSError, ValueError):
            continue
    return briefs


def _add_save_worker_result(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-worker-result",
        "Check a research worker's output against the WorkerResult model and save it in a run.",
        reads=(
            "a worker's raw result, from the run's inbox (workers/inbox/), read leniently and "
            "repaired from the brief and the pass before it is checked (the raw file kept), "
            "the research plan and its brief, the pass's sources"
        ),
        writes="workers/worker-result-<worker>-<NNN>.json, listing its repairs",
        decisions="D-17, D-41, D-71, D-76, D-77, D-79, D-96",
    )
    parser.add_argument("result", help="Path to the worker result JSON to save.")
    add_places_option(
        parser,
        "Read to check that every OSM reference a candidate carries is one this run discovered.",
    )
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

    The file is read leniently and repaired first from what the run determines
    (``worker.intake``): each repair is an issue, the saved result lists them,
    and the worker's file stays as written (D-96).

    A candidate's OSM reference is checked the same way and against the run's
    own discovery pass: null is the documented way to say "discovery did not
    have this", so a reference nothing in the run holds is either a
    fabrication or a transcription fault, and both are worse in a plan than in
    a refusal.
    """
    run = open_run(args.run)
    text = Path(args.result).read_text(encoding="utf-8")
    try:
        inputs = _read_review_inputs(run, worker_named(text) or "", brief_named(text), args.places)
        intake = read_worker_result(
            text, brief=inputs.brief, references=inputs.references, recorded=inputs.recorded
        )
    except IntakeRefusal as exc:
        raise Refusal("invalid_plan", str(exc)) from exc
    review = review_worker_result(
        intake.result,
        repaired=intake.issues,
        references=inputs.references,
        places_read=inputs.places_read,
        places_path=inputs.places_path,
        recorded=inputs.recorded,
        register_path=inputs.sources_read.path,
        plan=inputs.plan,
        brief=inputs.brief,
        brief_path=inputs.brief_relative,
        unnamed=inputs.unnamed,
    )
    if review.refused:
        return Result.from_issues(
            "save-worker-result",
            f"Refused to save {review.result.worker!r}'s result: {review.reason}. "
            "Nothing was written.",
            None,
            review.issues,
        )
    document = _write(run, review, inputs)
    return Result.from_issues(
        "save-worker-result",
        _saved_message(review),
        _saved_data(review, inputs, document),
        review.issues,
    )


@dataclass(frozen=True)
class _ReviewInputs:
    """What the run holds that a worker's result is reviewed against, and where each came from."""

    places_document: DocumentRead
    places_path: Path | None
    references: dict[tuple[str, int], list[Any]]
    places_read: bool
    plan_row: Mapping[str, Any] | None
    plan: ResearchPlan | None
    brief: WorkerBrief | None
    brief_relative: str | None
    sources_read: DocumentRead
    recorded: dict[str, Source]
    unnamed: list[tuple[str, int | None]]


def _read_review_inputs(
    run: Run, worker: str, named: str | None, places_argument: str | None
) -> _ReviewInputs:
    """The discovery pass, the plan, the brief and the source register a result is checked with.

    The brief is the one the result names while it stands, and the plan is
    that brief's (``standing_brief``): a later brief that lists none of its
    candidates again leaves it standing (MD-3, D-71). Naming none, the
    worker's one standing brief; two standing, no plan, and the result is
    refused. A worker with no brief in the run, the run's newest plan.
    """
    places_document = document_read(run, "places", places_argument)
    places_path = places_document.path
    references: dict[tuple[str, int], list[Any]] = {}
    places_read = False
    try:
        if places_path is None:
            raise ValueError("this run holds no discovery pass")
        references = place_reference(read_discovered(run, places_path).places)
    except (OSError, ValueError):
        # A run that has not discovered anything yet can still save a result,
        # as long as no candidate claims to be a place it found.
        pass
    else:
        places_read = True

    plans = _read_plans(run)
    read = [plan for _, plan in plans.values()]
    briefs = _worker_briefs(run, worker)
    standing = standing_brief(named, briefs, read)
    # Naming no brief while two stand: refused, checked against no plan rather
    # than the run's newest, another day's perhaps (D-71).
    unnamed = (
        [
            (path, plans[brief.research_plan_version][1].day)
            if brief.research_plan_version in plans
            else (path, None)
            for path, brief in standing_briefs(briefs, read)
        ]
        if named is None and standing is None and briefs
        else []
    )
    brief_relative, brief = standing if standing else (None, None)
    version = (
        brief.research_plan_version if brief else None if unnamed else max(plans, default=None)
    )
    plan_row, plan = plans.get(version, (None, None)) if version is not None else (None, None)
    if brief is not None and plan is None:
        brief_relative, brief = None, None  # its plan is unreadable: nothing to check it against
    brief_row = next(
        (row for row in run.documents(BRIEF) if str(row["path"]) == brief_relative), None
    )

    # The register the same pass wrote, resolved by the run rather than
    # guessed at from a sibling filename (D-43), with the prefetched records
    # the brief's candidates cite: the run holds them, and no worker spent on them.
    sources_read = document_read(run, "sources")
    recorded = recorded_sources(sources_read.path) if sources_read.path else {}
    if brief is not None:
        recorded = {**recorded, **_brief_prefetch_sources(run, brief, brief_row)}
    return _ReviewInputs(
        places_document,
        places_path,
        references,
        places_read,
        plan_row,
        plan,
        brief,
        brief_relative,
        sources_read,
        recorded,
        unnamed,
    )


def _write(run: Run, review: WorkerReview, inputs: _ReviewInputs) -> Document:
    """Save the reviewed result, deriving it from the documents it was checked against."""
    return write_worker_result(
        run,
        review.saved,
        [
            # The plan this result answers when one could be read, its brief,
            # the pass its references were checked against, and the register.
            *(
                [str(inputs.plan_row["path"])]
                if inputs.plan is not None and inputs.plan_row
                else []
            ),
            *([inputs.brief_relative] if inputs.brief_relative else []),
            *inside_the_run(
                run,
                [
                    str(inputs.places_path) if inputs.places_read else None,
                    str(inputs.sources_read.path)
                    if review.carried and inputs.sources_read.path
                    else None,
                ],
            ),
        ],
    )


def _saved_message(review: WorkerReview) -> str:
    result, saved, carried = review.result, review.saved, review.carried
    return (
        f"Saved {result.worker!r}'s result for {result.task!r}: "
        f"{len(result.candidates)} candidates, {len(saved.sources)} sources"
        + (
            f" ({len(carried)} carried over from the run's own discovery register)"
            if carried
            else ""
        )
        + f", {len(result.failed_research)} unsuccessful searches."
    )


def _saved_data(review: WorkerReview, inputs: _ReviewInputs, document: Document) -> dict[str, Any]:
    result, saved, topic = review.result, review.saved, review.topic
    return {
        "path": str(document.path),
        "worker": result.worker,
        "task": result.task,
        "candidates": len(result.candidates),
        "sources": len(saved.sources),
        # Named rather than only counted: a reader has to be able to tell a
        # worker's own record from one the run already held.
        "carried_sources": [source.id for source in review.carried],
        "uncertainties": len(result.uncertainties),
        "failed_research": len(result.failed_research),
        # Which discovery pass the candidates' references were resolved
        # against, so a reference accepted here can be checked against the
        # document that held it (D-43).
        "places_read": inputs.places_document.to_dict(),
        "retrievals_spent": result.retrievals_spent,
        "topic": topic.name if topic else None,
        "retrieval_quota": topic.retrieval_quota if topic else None,
        # What this result cost, a null being the unknown it is. Only the
        # retrievals are bounded (A-17); the time is collected to be read.
        "cost": {
            "retrievals_spent": result.retrievals_spent,
            "elapsed_since_plan_s": result.elapsed_since_plan_s,
        },
        # Per candidate, from the records that name it: the worker's own, since
        # nothing carried in from the register was spent (D-64).
        "spend": candidate_spend(result, topic, planned=review.planned),
        "brief": inputs.brief_relative,
        "budget_note": result.budget_note,
        "note": (
            "Saving checks the result's structure and that its citations resolve, in the "
            "result or in the run's own discovery register (D-41). It establishes nothing "
            "about whether the research was any good."
        ),
    }


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_worker_result(subparsers)
