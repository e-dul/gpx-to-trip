"""The subcommand that saves a research worker's result (§5)."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ..models.ranking import Prefetch
from ..models.research import (
    ResearchPlan,
    WorkerBrief,
    WorkerResult,
)
from ..models.sources import Source
from ..research_constants import BRIEF, PREFETCH, RESEARCH_PLAN
from ..research_plan_review import place_reference
from ..result import Result
from ..runs import (
    Run,
    document_read,
    open_run,
)
from ..worker_review import answered_brief, candidate_spend, review_worker_result
from .support import (
    add_command,
    inside_the_run,
    read_discovered,
    recorded_sources,
    worker_slug,
    write_worker_result,
)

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


def _read_research_plan(run: Run) -> ResearchPlan | None:
    """The run's latest research plan, or None when it holds none or it is unreadable.

    Unreadable is treated as absent on purpose: the quota check is one more
    thing a result's response says, and a plan nobody can parse must not stop
    a worker's output entering the run.
    """
    path = document_read(run, RESEARCH_PLAN).path
    if path is None:
        return None
    try:
        return ResearchPlan.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _add_save_worker_result(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-worker-result",
        "Check a research worker's output against the WorkerResult model and save it in a run.",
    )
    parser.add_argument("result", help="Path to the worker result JSON to save.")
    parser.add_argument(
        "--places",
        default=None,
        help=(
            "A places.json from find-places-along-route (default: the run's own), read to "
            "check that every OSM reference a candidate carries is one this run discovered."
        ),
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

    A candidate's OSM reference is checked the same way and against the run's
    own discovery pass: null is the documented way to say "discovery did not
    have this", so a reference nothing in the run holds is either a
    fabrication or a transcription fault, and both are worse in a plan than in
    a refusal.
    """
    run = open_run(args.run)
    result = WorkerResult.model_validate_json(Path(args.result).read_text(encoding="utf-8"))

    places_document = document_read(run, "places", args.places)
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

    plan_row = run.latest_document(RESEARCH_PLAN)
    plan = _read_research_plan(run)
    brief_row = run.latest_document(BRIEF, discriminator=worker_slug(result.worker))
    try:
        brief = answered_brief(
            WorkerBrief.model_validate_json(
                (run.path / str(brief_row["path"])).read_text(encoding="utf-8")
            )
            if brief_row is not None
            else None,
            plan,
        )
    except (OSError, ValueError):
        brief = None
    brief_relative = str(brief_row["path"]) if brief is not None and brief_row else None

    # The register the same pass wrote, resolved by the run rather than
    # guessed at from a sibling filename (D-43), with the prefetched records
    # the brief's candidates cite: the run holds them, and no worker spent on them.
    sources_read = document_read(run, "sources")
    recorded = recorded_sources(sources_read.path) if sources_read.path else {}
    if brief is not None:
        recorded = {**recorded, **_brief_prefetch_sources(run, brief, brief_row)}
    review = review_worker_result(
        result,
        references=references,
        places_read=places_read,
        places_path=places_path,
        recorded=recorded,
        register_path=sources_read.path,
        plan=plan,
        brief=brief,
        brief_path=brief_relative,
    )
    result, saved, carried, topic, issues = (
        review.result,
        review.saved,
        review.carried,
        review.topic,
        review.issues,
    )
    if review.refused:
        return Result.from_issues(
            "save-worker-result",
            f"Refused to save {result.worker!r}'s result: {review.reason}. Nothing was written.",
            None,
            issues,
        )

    document = write_worker_result(
        run,
        saved,
        [
            # The plan this result answers when one could be read, its brief,
            # the pass its references were checked against, and the register.
            *([str(plan_row["path"])] if plan is not None and plan_row else []),
            *([brief_relative] if brief_relative else []),
            *inside_the_run(
                run,
                [
                    str(places_path) if places_read else None,
                    str(sources_read.path) if carried and sources_read.path else None,
                ],
            ),
        ],
    )
    path = document.path

    message = (
        f"Saved {result.worker!r}'s result for {result.task!r}: "
        f"{len(result.candidates)} candidates, {len(saved.sources)} sources"
        + (
            f" ({len(carried)} carried over from the run's own discovery register)"
            if carried
            else ""
        )
        + f", {len(result.failed_research)} unsuccessful searches."
    )
    data = {
        "path": str(path),
        "worker": result.worker,
        "task": result.task,
        "candidates": len(result.candidates),
        "sources": len(saved.sources),
        # Named rather than only counted: a reader has to be able to tell a
        # worker's own record from one the run already held.
        "carried_sources": [source.id for source in carried],
        "uncertainties": len(result.uncertainties),
        "failed_research": len(result.failed_research),
        # Which discovery pass the candidates' references were resolved
        # against, so a reference accepted here can be checked against the
        # document that held it (D-43).
        "places_read": places_document.to_dict(),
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
        "brief": brief_relative,
        "budget_note": result.budget_note,
        "note": (
            "Saving checks the result's structure and that its citations resolve, in the "
            "result or in the run's own discovery register (D-41). It establishes nothing "
            "about whether the research was any good."
        ),
    }
    return Result.from_issues("save-worker-result", message, data, issues)


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_worker_result(subparsers)
