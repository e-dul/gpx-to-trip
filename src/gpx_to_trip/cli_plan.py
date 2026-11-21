"""The subcommands that plan and save research, save and check a plan, and export days."""

from __future__ import annotations

import argparse
import itertools
import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from .assemble import judge_variant_day
from .brief import BriefInputs, derive_brief, example_result
from .cli_support import (
    add_command,
    add_run_option,
    call_parameters,
    current_variant,
    outside_run_issues,
    read_selected,
    run_sources,
    worker_result_paths,
)
from .geo import path_length_m
from .gpx_io import load_track, slice_points, write_gpx
from .models import (
    DEFAULT_BUDGET_NAME,
    RESEARCH_BUDGETS,
    BreakAdjustment,
    DayJudgement,
    MergedCandidates,
    Plan,
    Prefetch,
    RequestRecord,
    ResearchPlan,
    Source,
    StageAdjustment,
    StageVariant,
    StopCandidates,
    WorkerBrief,
    WorkerResult,
)
from .pacing import DEFAULT_ASCENT_PENALTY_H_PER_1000M, DEFAULT_FLAT_SPEED_KMH, trip_pacing
from .ranking import apply_ranking, read_ranking
from .report import (
    BACKUPS_HEADING,
    CLAIMS_HEADING,
    SECTIONS,
    StopCounts,
    backup_lines,
    claim_lines,
    not_searched,
    report_template,
)
from .request import plan_input_issues, spare_time_issues
from .research import (
    BRIEF,
    MERGED_CANDIDATES,
    PREFETCH,
    RANKING,
    RESEARCH_PLAN,
    WORKER_RESULT,
    assign,
    candidate_ref_issues,
    candidate_spend,
    claim_counts,
    claim_issues,
    declined_issues,
    floor_issues,
    merge_worker_results,
    not_delegated_result,
    place_reference,
    query_research,
    review_research_plan,
    spend_issues,
    spend_report,
    unanswered_topics,
    unknown_references,
)
from .result import Issue, Result
from .route import MAX_REPORTED_ITEMS
from .runs import (
    Document,
    DocumentRead,
    Run,
    RunClosedError,
    document_read,
    inputs_outside,
    open_run,
    superseded_inputs,
)
from .stops import Discovered, discovered_places
from .text import slug
from .validate import ValidationReport, validate_plan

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
    parser.add_argument(
        "--budget",
        choices=sorted(RESEARCH_BUDGETS),
        default=DEFAULT_BUDGET_NAME,
        help=(
            "Which set of research figures to fill this plan's cap and quotas from "
            "(default: %(default)s). This is the one place the research budget is set: "
            "`test` is the small budget for a responsive development run, and the name is "
            "saved with the plan so a run planned on it is never read as a full one."
        ),
    )
    parser.add_argument(
        "--prefetch",
        action=argparse.BooleanOptionalAction,
        default=True,
        help=(
            "Hand the run's prefetched summaries to the workers in their briefs (default). "
            "--no-prefetch switches the prefetch off for comparison: the workers get the same "
            "references as starting points and open them within their quotas. Each brief "
            "records which."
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

    places_read = document_read(run, "places", args.places)
    places_path = places_read.path
    try:
        if not places_path:
            raise ValueError("this run holds no discovery pass")
        pass_read = discovered_places(places_path)
        discovered = pass_read.places
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "save-research-plan",
            "places_unreadable",
            f"Could not read the discovered places from {places_path}: {exc}. A candidate "
            "list is resolved against what the run discovered, so there is nothing to "
            "resolve it against.",
        )

    budget = RESEARCH_BUDGETS[args.budget]
    earlier_rows = run.documents(RESEARCH_PLAN)
    earlier = _research_plans(run)
    review = review_research_plan(
        submitted,
        discovered,
        budget=budget,
        allocated_before=sum(plan.allocated() for plan in earlier if plan.budgeted()),
    )
    # The cut and the order are the deep pass's precondition: the plan names
    # the ranking it selected from and states each departure (D-78).
    ranking_read = document_read(run, RANKING)
    try:
        ranking = read_ranking(ranking_read.path) if ranking_read.path else None
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "save-research-plan",
            "ranking_unreadable",
            f"Could not read the ranking {ranking_read.path}: {exc}",
        )
    ranked_plan, ranking_issues = apply_ranking(
        review.plan, ranking, str(ranking_read.row["path"]) if ranking_read.row else None
    )
    # The rider's preferences: a declined place refuses the plan, and the prose
    # is echoed for the planner to read beside it -- no tool matches it (D-62).
    record, request_path = _read_model(run, "request-record", RequestRecord)
    preferences = record.request.preferences if record is not None else None
    declined = declined_issues(
        review.plan, preferences.declined_places if preferences else [], request_path
    )
    issues = [*review.issues, *ranking_issues, *declined]
    if review.refused or any(issue.severity == "error" for issue in [*ranking_issues, *declined]):
        refused = review.plan
        return Result.from_issues(
            "save-research-plan",
            f"Refused to save the research plan for day {submitted.day}. Nothing was written.",
            {
                "day": submitted.day,
                "budget": budget.name,
                # Unknown rather than zero when a quota is unfilled: the
                # refusal may be the unbudgeted topic itself.
                "allocated": refused.allocated() if refused.budgeted() else None,
                "cap": refused.retrieval_cap,
                "places": str(places_path),
            },
            issues,
        )

    # A numbered call, not a revision: a later plan spends what the earlier
    # left rather than replacing it (D-64, D-71). The version inside the plan
    # is the number the run assigns its name.
    version = run.next_number(RESEARCH_PLAN, directory="workers")
    plan = assign(ranked_plan, run.run_id, version)
    document = run.write_document(
        RESEARCH_PLAN,
        plan.model_dump(mode="json"),
        directory="workers",
        parameters=call_parameters(args, "budget", "places"),
        # The pass the candidates were resolved against, and the plans whose
        # allocation this one's cap was checked beside.
        derived_from=[
            *_inside_the_run(run, [str(places_path)]),
            *([plan.ranking] if plan.ranking else []),
            *(str(row["path"]) for row in earlier_rows),
        ],
    )
    path = document.path
    contract = _write_worker_contract(run)
    not_delegated = _write_not_delegated(run, plan, places_path, document.relative)
    briefs, brief_issues = _write_briefs(run, plan, document.relative, pass_read, args.prefetch)
    issues.extend(brief_issues)
    run.update_manifest()

    topics = [
        {
            "name": topic.name,
            "worker": topic.worker,
            "depth": topic.depth,
            "retrieval_quota": topic.retrieval_quota,
            "claims": topic.claims,
            "candidates": len(topic.candidates),
            "candidate_cap": topic.candidate_cap,
        }
        for topic in plan.topics
    ]
    message = (
        f"Saved research plan {version} for day {plan.day} on the {budget.name} budget: "
        f"{len(plan.topics)} topics, "
        f"{plan.allocated()} of {plan.retrieval_cap} retrievals allocated, "
        f"{sum(len(topic.candidates) for topic in plan.topics)} candidates."
        + (
            f" {len(not_delegated)} topic(s) with no candidates recorded as not delegated: "
            + ", ".join(entry["worker"] for entry in not_delegated)
            + "; brief only the others."
            if not_delegated
            else ""
        )
        + (
            f" {len(briefs)} brief(s) written: delegate each worker its brief's path."
            if briefs
            else ""
        )
    )
    data = {
        "path": str(path),
        "version": version,
        "run_id": plan.run_id,
        "day": plan.day,
        "from_km": plan.from_km,
        "to_km": plan.to_km,
        "budget": budget.name,
        "cap": plan.retrieval_cap,
        "cap_reason": plan.cap_reason,
        "allocated": plan.allocated(),
        "unallocated": plan.retrieval_cap - plan.allocated(),
        "places": str(places_path),
        "places_read": places_read.to_dict(),
        "topics": topics,
        # A topic with no candidates gets no worker: its outcome is written
        # here, with the figures it rests on, and only the rest are briefed.
        "not_delegated": not_delegated,
        # One per delegated topic, derived from this plan (D-79). The delegation names the worker and the path.
        "briefs": briefs,
        "ranking": plan.ranking,
        "preferences": _echoed_preferences(preferences, request_path),
        "worker_contract": str(contract),
        "note": (
            "Every candidate's name, categories and position were read from the places "
            "artifact above. Saving records the distribution; it retrieves nothing and "
            "establishes nothing about whether the quotas are enough."
        ),
    }
    return Result.from_issues("save-research-plan", message, data, issues)


def _echoed_preferences(preferences: Any, request_path: str | None) -> dict[str, Any] | None:
    """The rider's prose verbatim, beside the plan it is read against (D-62 amended).

    One tool shows the prose and none matches it: whether a candidate answers
    "castles and nice viewpoints" is the planner's reading, and the echo puts
    the words in front of it at the step that spends on them.
    """
    if preferences is None:
        return None
    return {
        "request_record": request_path,
        "interests": list(preferences.interests),
        "stop_preferences": list(preferences.stop_preferences),
        "declined_places": list(preferences.declined_places),
    }


# Where a worker reads the shape of what it returns, written once per run and
# not a numbered document of it.
WORKER_CONTRACT = "workers/contract/worker-result.schema.json"
WORKER_EXAMPLE = "workers/contract/worker-result.example.json"


def _write_worker_contract(run: Any) -> Path:
    """Write the WorkerResult schema into the run, once, for the briefs to name.

    A worker has no shell to run `schema`, and reading models.py for three
    models cost it 90 KB in a recorded run. The schema comes from the code, so it
    cannot drift from what save-worker-result checks, and one run is one tool
    version, so the first plan's copy holds for every later one. The brief's
    own schema is not written: its fields are named plainly, and no worker
    opened it (D-79).
    """
    # The shape to copy, beside the schema to consult (D-79): the 8a run's
    # workers read the 16 KB schema before any search.
    if not (run.path / WORKER_EXAMPLE).exists():
        run.write_json(WORKER_EXAMPLE, example_result())
    target = run.path / WORKER_CONTRACT
    if target.exists():
        return target
    return run.write_json(WORKER_CONTRACT, WorkerResult.model_json_schema())


def _write_not_delegated(
    run: Run, plan: ResearchPlan, places_path: Path, plan_relative: str
) -> list[dict[str, Any]]:
    """Save the outcome of each topic the plan gave no candidates, without a worker.

    Delegating such a brief cost a worker run to return a verdict the planner
    had already reached from the run's own figures, in a recorded run. The figures are the discovery pass's per-category gaps, so what the
    saved result says is read rather than retyped (D-70).
    """
    empty = [topic for topic in plan.topics if not topic.candidates]
    if not empty:
        return []
    document = json.loads(places_path.read_text(encoding="utf-8"))
    categories = document.get("categories") or {}
    written = []
    for topic in empty:
        result = not_delegated_result(topic, plan, categories, document.get("water"))
        document = _write_worker_result(
            run, result, [plan_relative, *_inside_the_run(run, [str(places_path)])]
        )
        written.append({"worker": result.worker, "topic": topic.name, "path": str(document.path)})
    return written


def _read_model(run: Run, kind: str, model: Any) -> tuple[Any, str | None]:
    """The run's newest document of ``kind`` as ``model``, and its path; None where none reads."""
    row = run.latest_document(kind)
    if row is None:
        return None, None
    try:
        return model.model_validate_json((run.path / str(row["path"])).read_text("utf-8")), str(
            row["path"]
        )
    except (OSError, ValueError):
        return None, None


def _ride_date(run: Run, day: int) -> Any:
    """The date day ``day`` is ridden on, from the request; None where it has none."""
    record, _ = _read_model(run, "request-record", RequestRecord)
    start = record.request.start_date if record is not None else None
    return start + timedelta(days=day - 1) if start is not None else None


def brief_output_path(run: Run, worker: str, plan_version: int) -> str:
    """Where a worker writes its result: beside the run, never inside it (D-17)."""
    return str(run.path.parent / f"{run.path.name}-results" / f"{worker}-plan-{plan_version}.json")


def _write_briefs(
    run: Run, plan: ResearchPlan, plan_relative: str, discovered: Discovered, use_prefetch: bool
) -> tuple[list[dict[str, Any]], list[Issue]]:
    """Emit one brief per delegated topic, derived from the plan and stored beside it.

    Nothing edits a brief: a wrong one is fixed in the plan and emitted again
    (D-79). A candidate whose every claim the
    run's merged research already settled is left out of it, and named.

    The newest prefetch is used only when it was made from the ranking the
    plan selected from: a re-rank after it would otherwise hand over
    summaries of another candidate set. A prefetch still running in the
    background is not in the run yet, and the brief says ``not_run``.
    """
    topics = [topic for topic in plan.topics if topic.candidates]
    if not topics:
        return [], []
    prefetch, prefetch_path = _read_model(run, PREFETCH, Prefetch)
    merged, merged_path = _read_model(run, MERGED_CANDIDATES, MergedCandidates)
    issues: list[Issue] = []
    if not use_prefetch:
        state = "off"
    elif prefetch is None:
        state = "not_run"
    elif (prefetch.ranking, prefetch.ranking_version) != (plan.ranking, plan.ranking_version):
        state = "other_ranking"
        issues.append(
            Issue(
                code="research_prefetch_other_ranking",
                severity="warning",
                message=(
                    f"The run's newest prefetch ({prefetch_path}) was made from "
                    f"{prefetch.ranking}, and this plan selected from {plan.ranking}, so its "
                    "summaries were left out of the briefs. Run prefetch-references on the "
                    "newest ranking and save the plan again to hand them over."
                ),
                detail={"prefetch": prefetch_path, "prefetch_ranking": prefetch.ranking},
            )
        )
    else:
        state = "used"
    inputs = BriefInputs(
        plan=plan,
        plan_path=plan_relative,
        discovered=place_reference(discovered.places),
        source_ids=discovered.source_ids,
        ranking=read_ranking(run.path / plan.ranking) if plan.ranking else None,
        prefetch=prefetch,
        prefetch_state=state,
        prefetch_path=prefetch_path,
        merged=merged,
        ride_date=_ride_date(run, plan.day),
        example=WORKER_EXAMPLE,
        contract=WORKER_CONTRACT,
    )
    written = []
    for topic in topics:
        worker = _slug(topic.worker)
        brief, settled = derive_brief(
            topic, inputs, brief_output_path(run, worker, plan.version or 1)
        )
        number = run.next_number(
            BRIEF, directory="workers", discriminator=worker, numbering="version"
        )
        brief = brief.model_copy(
            update={"version": number, "run_id": run.run_id, "created_at": datetime.now(UTC)}
        )
        document = run.write_revision(
            BRIEF,
            brief.model_dump(mode="json"),
            directory="workers",
            discriminator=worker,
            parameters={"worker": topic.worker, "research_plan": plan.version, "prefetch": state},
            derived_from=[
                plan_relative,
                *([plan.ranking] if plan.ranking else []),
                *([prefetch_path] if state == "used" and prefetch_path else []),
                *([merged_path] if merged_path else []),
            ],
        )
        size = len(json.dumps(brief.model_dump(mode="json"), ensure_ascii=False))
        written.append(
            {
                "worker": topic.worker,
                "path": str(document.path),
                "candidates": len(brief.candidates),
                "settled": settled,
                "prefetch": state,
                "prefetched": sum(1 for c in brief.candidates if c.prefetched),
                "output_path": brief.output_path,
                # Measured against the 65k and 41k worker tokens of a recorded run.
                "bytes": size,
            }
        )
    return written, issues


def _write_worker_result(run: Run, result: WorkerResult, derived_from: Sequence[str]) -> Document:
    """Save one worker's result as the next call of that worker's series.

    A numbered call per worker: a result answers its own plan's topic and
    stands beside the worker's earlier ones rather than revising them (D-71).
    The worker is the discriminator, so the name still says who answered.
    """
    return run.write_document(
        WORKER_RESULT,
        result.model_dump(mode="json"),
        directory="workers",
        discriminator=_slug(result.worker),
        parameters={"worker": result.worker, "research_plan": result.research_plan_version},
        derived_from=derived_from,
    )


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
        references = place_reference(discovered_places(places_path).places)
    except (OSError, ValueError):
        # A run that has not discovered anything yet can still save a result,
        # as long as no candidate claims to be a place it found.
        pass
    else:
        places_read = True

    plan_row = run.latest_document(RESEARCH_PLAN)
    plan = _read_research_plan(run)
    topic = next(
        (topic for topic in (plan.topics if plan else []) if topic.worker == result.worker),
        None,
    )
    # The brief this result answers: the worker's newest, when it was emitted
    # by the plan the result is saved against (D-79).
    brief_row = run.latest_document(BRIEF, discriminator=_slug(result.worker))
    brief: WorkerBrief | None = None
    try:
        if brief_row is not None and plan is not None:
            read = WorkerBrief.model_validate_json(
                (run.path / str(brief_row["path"])).read_text(encoding="utf-8")
            )
            brief = read if read.research_plan_version == plan.version else None
    except (OSError, ValueError):
        brief = None
    brief_relative = str(brief_row["path"]) if brief is not None and brief_row else None
    brief_mismatch = (
        result.brief is not None
        and brief_relative is not None
        and Path(result.brief).name != Path(brief_relative).name
    )

    # The register the same pass wrote, resolved by the run rather than
    # guessed at from a sibling filename (D-43).
    sources_read = document_read(run, "sources")
    recorded = _recorded_sources(sources_read.path) if sources_read.path else {}
    if brief is not None:
        # The prefetched records the brief's candidates cite resolve like the
        # discovery register's: the run holds them in the prefetch the brief
        # names, and no worker spent on them.
        recorded = {**recorded, **_brief_prefetch_sources(run, brief)}
    carried = _carried_sources(result, recorded)
    # The one duration a result carries: the gap between the research plan and
    # this result. The research plan is when the briefs went out, so this
    # bounds the worker's own time from above. Always the tool's figure: a
    # value the worker wrote is replaced, and with no plan it is unknown.
    elapsed: float | None = None
    # From the brief's write where there is one, so the figure stops counting
    # the coordinator composing the delegation.
    began = brief.created_at if brief is not None else plan.created_at if plan else None
    if began is not None:
        gap = (datetime.now(UTC) - began).total_seconds()
        elapsed = gap if gap >= 0 else None
    result = result.model_copy(
        update={
            "elapsed_since_plan_s": elapsed,
            # Which plan this answers, the tool's figure like the elapsed time:
            # merge-research refuses a newest plan left unanswered (D-71).
            "research_plan_version": plan.version if plan is not None else None,
            "brief": brief_relative,
        }
    )
    planned = [c.ref for c in brief.candidates] if brief is not None else None
    prefetched = {c.ref for c in brief.candidates if c.prefetched} if brief is not None else set()
    asked = {c.ref: list(c.claims) for c in brief.candidates} if brief is not None else None

    issues = [
        *_worker_result_issues(
            result, references, places_read, places_path, recorded, sources_read.path
        ),
        *spend_issues(result, topic),
        *candidate_ref_issues(result, topic),
        *floor_issues(result, topic, planned, prefetched),
        *claim_issues(
            result,
            topic,
            {**recorded, **{source.id: source for source in result.sources}},
            asked,
        ),
        *_brief_issues(result, brief, brief_relative, brief_mismatch),
    ]
    if not result.delegated:
        issues.append(
            Issue(
                code="worker_result_claims_not_delegated",
                severity="error",
                message=(
                    "The result says no worker produced it. Only save-research-plan writes "
                    "that outcome, for a topic it gave no candidates (D-70); a result "
                    "arriving here came from a worker."
                ),
                detail={"worker": result.worker},
            )
        )
    if any(issue.severity == "error" for issue in issues):
        return Result.from_issues(
            "save-worker-result",
            (
                f"Refused to save {result.worker!r}'s result: "
                f"{_refusal_reason(issues)}. Nothing was written."
            ),
            None,
            issues,
        )

    # The record the run already holds is copied into what is saved, verbatim
    # and without being rewritten, so the stored result is self-contained the
    # way D-17 requires while the worker is not asked to retype a register it
    # was handed a pointer to.
    saved = (
        result.model_copy(update={"sources": [*result.sources, *carried]}) if carried else result
    )
    document = _write_worker_result(
        run,
        saved,
        [
            # The plan this result answers when one could be read, its brief,
            # the pass its references were checked against, and the register.
            *([str(plan_row["path"])] if plan is not None and plan_row else []),
            *([brief_relative] if brief_relative else []),
            *_inside_the_run(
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
        "spend": candidate_spend(result, topic, planned=planned),
        "brief": brief_relative,
        "budget_note": result.budget_note,
        "note": (
            "Saving checks the result's structure and that its citations resolve, in the "
            "result or in the run's own discovery register (D-41). It establishes nothing "
            "about whether the research was any good."
        ),
    }
    return Result.from_issues("save-worker-result", message, data, issues)


def _brief_issues(
    result: WorkerResult,
    brief: WorkerBrief | None,
    brief_relative: str | None,
    mismatch: bool,
) -> list[Issue]:
    """A result naming another brief is refused; a candidate the brief lacks is an addition."""
    if brief is None:
        return []
    issues: list[Issue] = []
    if mismatch:
        issues.append(
            Issue(
                code="worker_brief_mismatch",
                severity="error",
                message=(
                    f"The result names the brief {result.brief}, and {result.worker}'s brief "
                    f"for this research plan is {brief_relative}. A result answers the brief "
                    "it was given."
                ),
                detail={"named": result.brief, "brief": brief_relative},
            )
        )
    briefed = {c.ref for c in brief.candidates}
    added = sorted({c.ref() for c in result.candidates} - briefed)
    if added:
        issues.append(
            Issue(
                code="worker_candidate_not_in_brief",
                severity="warning",
                message=(
                    f"{len(added)} candidates are not the brief's, so they are additions the "
                    f"worker made: {', '.join(added[:10])}. Whether to keep one is the "
                    "planner's call."
                ),
                detail={"candidates": added[:20], "total": len(added)},
            )
        )
    return issues


REFUSAL_REASONS = {
    "worker_candidate_ref_unknown": "a record names a candidate that is in neither the brief nor the result",
    "worker_source_ids_resolve": (
        "its citations resolve neither within it nor in the run's own discovery register"
    ),
    "worker_candidate_not_discovered": "a candidate names a place this run never discovered",
    "worker_candidate_positioned_without_identity": (
        "a candidate carries a position without the reference it would have come from"
    ),
    "worker_candidate_unverifiable_reference": (
        "its candidates name discovered places and there is nothing to check them against"
    ),
}


def _refusal_reason(issues: list[Issue]) -> str:
    """Why the result was refused, in the terms of the check that refused it."""
    reasons = [
        REFUSAL_REASONS.get(issue.code, issue.code) for issue in issues if issue.severity == "error"
    ]
    return "; ".join(dict.fromkeys(reasons))


def _recorded_sources(path: Path) -> dict[str, Source]:
    """The sources this run's own discovery pass recorded, by id.

    Read rather than required of the worker, which is what settles the
    disagreement between procedure §5 and D-17 (D-41). A row this cannot
    validate is skipped: an unreadable register resolves nothing, which leaves
    the citation dangling and the result refused, rather than resolving it
    against something no model recognises.
    """
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    recorded: dict[str, Source] = {}
    for row in rows if isinstance(rows, list) else []:
        try:
            source = Source.model_validate(row)
        except ValueError:
            continue
        recorded[source.id] = source
    return recorded


def _carried_sources(result: WorkerResult, recorded: Mapping[str, Source]) -> list[Source]:
    """The run's own records a citation in ``result`` resolves against.

    Only ids the result does not carry itself: a worker that recorded the
    query on its own terms keeps its own record, because its status is a
    statement about its own research -- ``conflicting`` where the mapped value
    lost to the operator -- and overwriting it with the register's would
    destroy exactly that.
    """
    known = {source.id for source in result.sources}
    cited = {
        source_id
        for candidate in result.candidates
        for source_id in candidate.cited()
        if source_id not in known
    }
    return [recorded[source_id] for source_id in sorted(cited) if source_id in recorded]


def _worker_result_issues(
    result: WorkerResult,
    references: dict[tuple[str, int], list[Any]],
    places_read: bool,
    places_path: Path | None,
    recorded: Mapping[str, Source] | None = None,
    register_path: Path | None = None,
) -> list[Issue]:
    """What the saved result says about itself that a reader has to know."""
    issues: list[Issue] = []
    register = recorded or {}
    known = {source.id for source in result.sources}
    issues.extend(_candidate_reference_issues(result, references, places_read, places_path))

    carried = sorted(
        {
            source_id
            for candidate in result.candidates
            for source_id in candidate.cited()
            if source_id not in known and source_id in register
        }
    )
    if carried:
        issues.append(
            Issue(
                code="worker_citation_resolved_from_the_run",
                severity="info",
                message=(
                    f"{len(carried)} cited source ids resolve against this run's own "
                    f"discovery register rather than the result itself: {', '.join(carried)}. "
                    "Each record is copied into the saved result verbatim, so the result "
                    "stays self-contained and the worker did not retype a register it was "
                    "handed a pointer to (D-41). A lead handed over is still a lead."
                ),
                detail={
                    "source_ids": carried,
                    "register": str(register_path),
                },
            )
        )

    dangling = sorted(
        {
            source_id
            for candidate in result.candidates
            for source_id in candidate.cited()
            if source_id not in known and source_id not in register
        }
    )
    if dangling:
        issues.append(
            Issue(
                code="worker_source_ids_resolve",
                severity="error",
                message=(
                    f"{len(dangling)} cited source ids resolve neither in this result nor "
                    f"in this run's own discovery register: {', '.join(dangling)}. A "
                    "citation pointing at nothing is worse than no citation."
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


def _candidate_reference_issues(
    result: WorkerResult,
    references: dict[tuple[str, int], list[Any]],
    places_read: bool,
    places_path: Path,
) -> list[Issue]:
    """Whether each candidate's reference is one the run holds, or none at all."""
    issues: list[Issue] = []
    identified = [candidate for candidate in result.candidates if candidate.osm_type is not None]

    if identified and not places_read:
        issues.append(
            Issue(
                code="worker_candidate_unverifiable_reference",
                severity="error",
                message=(
                    f"{len(identified)} candidates name a discovered place, and the places "
                    f"artifact at {places_path} could not be read. An unchecked reference is "
                    "not a reference: the merge would join these findings to nothing."
                ),
                detail={"places": str(places_path), "candidates": len(identified)},
            )
        )
    elif places_read:
        unknown = unknown_references(result, references)
        if unknown:
            issues.append(
                Issue(
                    code="worker_candidate_not_discovered",
                    severity="error",
                    message=(
                        f"{len(unknown)} candidates carry an OSM reference this run never "
                        f"discovered: {', '.join(unknown[:10])}. Null is how a worker says "
                        "discovery did not have a place, so a reference nothing holds is a "
                        "fabrication or a transcription fault."
                    ),
                    detail={"references": unknown[:20], "total": len(unknown)},
                )
            )

    positioned = [
        candidate.name
        for candidate in result.candidates
        if candidate.osm_type is None and candidate.at_km is not None
    ]
    if positioned:
        issues.append(
            Issue(
                code="worker_candidate_positioned_without_identity",
                severity="error",
                message=(
                    f"{len(positioned)} candidates carry a position along the route without "
                    f"an OSM reference: {', '.join(positioned[:10])}. The position would be a "
                    "figure the run never measured, and a candidate discovery did not "
                    "position comes back with at_km null."
                ),
                detail={"candidates": positioned[:20], "total": len(positioned)},
            )
        )

    unidentified = [candidate.name for candidate in result.candidates if candidate.osm_type is None]
    if unidentified:
        issues.append(
            Issue(
                code="worker_candidate_unpositioned",
                severity="warning",
                message=(
                    f"{len(unidentified)} candidates carry no OSM reference, so each is named "
                    "by this worker and has no position. That is the documented way to return "
                    "something discovery did not have; it is not a stop a day can be built on."
                ),
                detail={"candidates": unidentified[:20], "total": len(unidentified)},
            )
        )
    return issues


def _slug(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    return slug(value, "worker")


def _add_merge_research(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "merge-research",
        "Join every worker result in a run into one candidate list, keyed by OSM reference.",
    )
    parser.add_argument(
        "--result",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A worker result to merge, repeatable. Without any, every result "
            "save-worker-result wrote into the run is merged."
        ),
    )
    parser.add_argument(
        "--research-plan",
        default=None,
        help=(
            "The research plan the claims are attributed from (default: the latest in the "
            "run). Without one, a finding says who answered it and not what it answers."
        ),
    )
    parser.add_argument(
        "--places",
        default=None,
        help="A places.json from find-places-along-route (default: the run's own).",
    )
    parser.add_argument(
        "--run",
        required=True,
        help=(
            "Path to a run directory created by new-run. The merged list is saved inside it "
            "and the call is recorded in its event log."
        ),
    )
    parser.set_defaults(handler=_handle_merge_research)


def _handle_merge_research(args: argparse.Namespace) -> Result:
    """Join the run's research on the OSM reference, not on a name.

    Two workers researching one place is the normal case -- one asking whether
    it is worth the detour, the other whether it is open for resupply -- and
    joining their findings by name string is how a folded or retyped name
    becomes a fault. Here the name, the categories and the position come off
    the run's own places artifact, so a worker's spelling cannot reach the plan
    at all, and each worker's findings stay attributable to the claims its
    topic was given.
    """
    run = open_run(args.run)

    paths = [Path(name) for name in args.result] if args.result else worker_result_paths(run)
    if not paths:
        return Result.input_error(
            "merge-research",
            "no_worker_results",
            f"No worker result was given and none is saved in {run.path / 'workers'}. "
            "There is nothing to merge.",
        )

    results = []
    for path in paths:
        try:
            results.append(WorkerResult.model_validate_json(path.read_text(encoding="utf-8")))
        except OSError as exc:
            return Result.input_error(
                "merge-research", "result_unreadable", f"Could not read {path}: {exc}"
            )

    outside = inputs_outside(
        run,
        [("places", args.places), *(("result", str(path)) for path in paths)],
    )
    merge_containment = outside_run_issues("merge-research", outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues("merge-research", "Nothing was merged.", None, merge_containment)

    places_read = document_read(run, "places", args.places)
    places_path = places_read.path
    try:
        if places_path is None:
            raise ValueError("this run holds no discovery pass")
        discovered = discovered_places(places_path).places
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "merge-research",
            "places_unreadable",
            f"Could not read the discovered places from {places_path}: {exc}. A finding is "
            "joined to the place the run discovered, so there is nothing to join it to.",
        )

    plan_path = (
        Path(args.research_plan) if args.research_plan else document_read(run, RESEARCH_PLAN).path
    )
    try:
        # Every plan of the run: the results merged are every result, so the
        # topics they answer and the cap they spent against are the run's (D-64).
        plans = (
            [ResearchPlan.model_validate_json(plan_path.read_text(encoding="utf-8"))]
            if args.research_plan
            else _research_plans(run, strict=True)
        )
    except OSError as exc:
        return Result.input_error(
            "merge-research",
            "research_plan_unreadable",
            f"Could not read the research plan from {plan_path}: {exc}",
        )

    # The newest plan must be answered in full before anything is merged: a
    # refused result left on disk otherwise merges as whatever an earlier pass
    # saved (D-71). Checked on results passed by hand as well.
    unanswered = unanswered_topics(results, plans[-1]) if plans else []
    if unanswered:
        return Result.from_issues(
            "merge-research",
            f"Refused to merge: research plan {plans[-1].version} has a topic no saved "
            "result answers. Nothing was written.",
            {"results": [str(path) for path in paths], "research_plan": str(plan_path)},
            unanswered,
        )

    # A record carried in from the discovery register was no retrieval of the
    # worker's, so it counts for no candidate's spend.
    register = {
        source_id
        for row in run.documents("sources")
        for source_id in _recorded_sources(run.path / str(row["path"]))
    } | _prefetched_source_ids(run)
    spend, spend_findings = spend_report(results, plans, register)
    merge = merge_worker_results(results, plans, discovered)
    if merge.refused:
        return Result.from_issues(
            "merge-research",
            "Refused to merge: a candidate names a place this run never discovered. "
            "Nothing was written.",
            {"results": [str(path) for path in paths], "places": str(places_path)},
            merge.issues,
        )

    # A revision over the results it read: a later merge supersedes the
    # earlier one, and its row names every result and plan it was made from.
    version = run.next_number(MERGED_CANDIDATES, directory="workers", numbering="version")
    merged = MergedCandidates(
        version=version,
        run_id=run.run_id,
        created_at=datetime.now(UTC),
        research_plan=str(plan_path) if plan_path is not None else None,
        results=[str(path) for path in paths],
        candidates=merge.candidates,
    )
    document = run.write_revision(
        MERGED_CANDIDATES,
        merged.model_dump(mode="json"),
        directory="workers",
        parameters=call_parameters(args, "result", "research_plan", "places"),
        derived_from=_inside_the_run(
            run,
            [
                *(str(path) for path in paths),
                *(
                    [str(plan_path)]
                    if args.research_plan
                    else [str(run.path / str(row["path"])) for row in run.documents(RESEARCH_PLAN)]
                ),
                str(places_path),
            ],
        ),
    )
    path = document.path

    findings = sum(len(candidate.findings) for candidate in merge.candidates)
    message = (
        f"Merged {len(results)} worker results into {len(merge.candidates)} candidates "
        f"carrying {findings} findings, to {path}."
    )
    data = {
        "path": str(path),
        "version": version,
        "results": [str(result_path) for result_path in paths],
        "research_plan": str(plan_path) if plan_path is not None else None,
        "places": str(places_path),
        "places_read": places_read.to_dict(),
        "candidates": len(merge.candidates),
        "findings": findings,
        "researched_by_two_topics": sum(
            1 for candidate in merge.candidates if len(candidate.findings) > 1
        ),
        "unpositioned": sum(1 for candidate in merge.candidates if candidate.osm_type is None),
        # Per claim, candidates at each status: a lead is reported as a lead.
        "claims": claim_counts(merge.candidates),
        "spend": spend,
        "note": (
            "Every merged candidate's name, categories and position were read from the "
            "places artifact above. A stop takes its name from here; a worker's spelling "
            "stays on the finding that returned it."
        ),
    }
    return Result.from_issues("merge-research", message, data, [*merge.issues, *spend_findings])


def _brief_prefetch_sources(run: Run, brief: WorkerBrief) -> dict[str, Source]:
    """The prefetch records a brief's candidates cite, read from the prefetch it names.

    Empty where the brief used no prefetch or the document cannot be read: a
    citation of one is then unresolved, as any other is.
    """
    if brief.prefetch_document is None:
        return {}
    cited = {p.source_id for c in brief.candidates for p in c.prefetched}
    try:
        document = Prefetch.model_validate_json(
            (run.path / brief.prefetch_document).read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return {}
    return {source.id: source for source in document.sources if source.id in cited}


QUERY_RESEARCH = "query-research"
CLAIM_STATUSES = ("lead", "confirmed", "contradicted", "not_found", "not_applicable")


def _add_query_research(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_RESEARCH,
        "List what the run's merged research returned per candidate: each claim, the "
        "retrievals spent, and the failures naming it.",
    )
    parser.add_argument(
        "--merged",
        default=None,
        help="A merged research list in the run (default: the run's newest).",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="Words a candidate's name contains, folded for case and diacritics.",
    )
    parser.add_argument(
        "--ref",
        action="append",
        default=None,
        help="A candidate by its OSM reference, as node/123 (repeatable).",
    )
    parser.add_argument(
        "--status",
        choices=CLAIM_STATUSES,
        default=None,
        help="Only candidates holding at least one claim at this status.",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_research)


def _handle_query_research(args: argparse.Namespace) -> Result:
    """Per candidate, what research settled, spent and failed on (D-02c, D-76, D-94).

    ``merge-research`` returns counts; the per-candidate view is derived from
    the merge and the worker results it names, with the spend figured as the
    merge figures it (``spend_report``). Nothing is written.
    """
    run = open_run(args.run)
    read = document_read(run, MERGED_CANDIDATES, args.merged)
    if read.path is None:
        return Result.input_error(
            QUERY_RESEARCH,
            "research_missing",
            "This run holds no merged research. Run merge-research first.",
        )
    try:
        merged = MergedCandidates.model_validate_json(read.path.read_text(encoding="utf-8"))
        names = {Path(path).name for path in merged.results}
        results = [
            WorkerResult.model_validate_json(path.read_text(encoding="utf-8"))
            for path in worker_result_paths(run)
            if path.name in names
        ]
        plans = _research_plans(run, strict=True)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            QUERY_RESEARCH,
            "research_unreadable",
            f"Could not read the research {read.path} rests on: {exc}",
        )
    issues: list[Issue] = []
    if len(results) < len(names):
        issues.append(
            Issue(
                code="research_results_missing",
                severity="warning",
                message=(
                    f"{len(names) - len(results)} of the {len(names)} results the merge names "
                    "are not saved in the run, so their spend and failures are not listed."
                ),
                detail={"merged": sorted(names), "read": len(results)},
            )
        )
    register = {
        source_id
        for row in run.documents("sources")
        for source_id in _recorded_sources(run.path / str(row["path"]))
    } | _prefetched_source_ids(run)
    spend, _ = spend_report(results, plans, register)
    found = query_research(
        merged,
        results,
        spend,
        name=args.name,
        refs=list(args.ref or []),
        status=args.status,
        names={c.ref(): c.name for plan in plans for t in plan.topics for c in t.candidates},
        limit=MAX_REPORTED_ITEMS,
    )
    message = (
        f"{found.matched} candidate(s) match, {len(found.candidates)} listed"
        + (f"; {len(found.unreached)} planned and not returned" if found.unreached else "")
        + "."
    )
    data = {
        "merged_read": read.to_dict(),
        "research_plan": merged.research_plan,
        "filters": {"name": args.name, "refs": list(args.ref or []), "status": args.status},
        **found.to_dict(),
    }
    return Result.from_issues(QUERY_RESEARCH, message, data, issues)


def _prefetched_source_ids(run: Run) -> set[str]:
    """The ids of every record the prefetch wrote: code's fetches, no worker's spend."""
    ids: set[str] = set()
    for row in run.documents(PREFETCH):
        try:
            document = Prefetch.model_validate_json(
                (run.path / str(row["path"])).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        ids |= {source.id for source in document.sources}
    return ids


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


def _research_plans(run: Run, strict: bool = False) -> list[ResearchPlan]:
    """Every research plan in the run, oldest first, off the manifest rows.

    ``strict`` raises on an unreadable plan; otherwise it is skipped, as
    :func:`_read_research_plan` treats one.
    """
    plans = []
    for row in run.documents(RESEARCH_PLAN):
        path = run.path / str(row["path"])
        try:
            plans.append(ResearchPlan.model_validate_json(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            if strict:
                raise
    return plans


def _add_save_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-plan",
        "Check a plan against the Plan model and save it as the next version in a run.",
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


def _fill_sources(run: Run, plan: Plan) -> tuple[Plan, list[str]]:
    """The plan with the sources it owes and its register lacks, from the run.

    It owes every source its days cite, and every source a worker marked
    ``conflicting``, cited or not: a conflict is a fact the plan may not drop
    (D-28, ``worker_findings_reach_the_plan``). A run on 0.5.0
    copied a conflicting `sights-s3` in by hand because only cited ones came.

    Three recorded runs failed
    ``source_ids_resolve`` on the discovery records the stops carry, and every
    run merged them, and the workers' sources, into the draft by a script. An
    id the run does not hold is left out, so the check still fails on it: a
    source is never made up to close a reference.
    """
    cited = {
        source_id
        for day in plan.days
        for source_id in (
            *(sid for stop in day.stops for sid in stop.source_ids),
            *(day.overnight.source_ids if day.overnight is not None else ()),
        )
    }
    held, conflicting = run_sources(run)
    missing = sorted((cited | conflicting) - plan.source_ids())
    filled = [held[source_id] for source_id in missing if source_id in held]
    if not filled:
        return plan, []
    return (
        plan.model_copy(update={"sources": [*plan.sources, *filled]}),
        [source.id for source in filled],
    )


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

    # Built from the run's selection where nothing else gives the days: the
    # variant the agent chose at the end of §4 (D-59).
    selection_read: DocumentRead | None = None
    variant_id: str | None = None
    adjustment_path: str | None = None
    if not document.get("days"):
        selection_read = document_read(run, "selection")
        if selection_read.path is not None:
            built = _selected_days(run, list(args.judgement or []))
            if isinstance(built, Result):
                return built
            document["days"], variant_id, adjustment_path, document["pacing"] = built
    if args.judgement and variant_id is None:
        return Result.input_error(
            "save-plan",
            "judgement_without_selection",
            "--judgement lays a judgement over a selected variant's day, and this call builds "
            "no plan from a selection: the plan lists its own days, or the run holds no "
            "selection. Run select-variant, and leave the days out of the plan.",
        )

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

    # The request version the plan answers and the candidates its stops answer,
    # named in the version's row (D-56): a plan is checked against what it
    # answered, and a later revision of either is visible as one.
    request_read = document_read(run, "request-record", args.request)
    if request_read.path is None or request_read.row is None:
        return Result.input_error(
            "save-plan",
            "request_missing",
            "This run holds no request record, so there is nothing the plan answers. Run "
            "save-request first; it takes a rider's own request file as well as a drafted one.",
        )
    try:
        record = RequestRecord.model_validate_json(request_read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "save-plan",
            "request_unreadable",
            f"Could not read the request record {request_read.path}: {exc}",
        )
    # The request is the record's, copied by the tool rather than retyped by
    # the agent (every run before it copied it into the draft by hand).
    # A draft that carries one is still compared with the record.
    if "request" not in document:
        document["request"] = record.request.model_dump(mode="json")
    submitted = Plan.model_validate(document)
    submitted, sources_filled = _fill_sources(run, submitted)

    candidates_read = document_read(run, "stop-candidates", args.candidates)
    candidates_request = None
    if candidates_read.path is not None:
        try:
            candidates_request = StopCandidates.model_validate_json(
                candidates_read.path.read_text(encoding="utf-8")
            ).request_record
        except (OSError, ValueError) as exc:
            return Result.input_error(
                "save-plan",
                "stop_candidates_unreadable",
                f"Could not read the stop candidates {candidates_read.path}: {exc}",
            )
    request_relative = str(request_read.row["path"])
    refused = plan_input_issues(submitted.request, record, request_relative, candidates_request)
    refused += spare_time_issues(record.request, submitted.days)
    if refused:
        return Result.from_issues(
            "save-plan", f"Refused: {refused[0].message} Nothing was saved.", None, refused
        )
    answered = [request_relative] + (
        [str(candidates_read.row["path"])] if candidates_read.row is not None else []
    )

    previous = _plan_versions(run.path)
    version = (previous[-1] if previous else 0) + 1
    plan = submitted.model_copy(update={"version": version, "created_at": datetime.now(UTC)})
    # The version in the document and the number the run assigns it are the
    # same count, by the same rule over the same files.

    # The plan version's row is what the manifest's mapping is read off: it
    # names the day documents this version was built from, each of which names
    # the documents behind it (D-45).
    document = run.write_revision(
        "plan",
        plan.model_dump(mode="json"),
        directory="plans",
        parameters=call_parameters(args, "plan", "judgement", "request", "candidates"),
        derived_from=[
            *answered,
            *([str(selection_read.row["path"])] if variant_id and selection_read.row else []),
            *([adjustment_path] if adjustment_path else []),
            *_inside_the_run(run, list(args.judgement or [])),
        ],
    )
    path = document.path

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
    if variant_id and selection_read is not None and selection_read.row is not None:
        issues += _settles_not_carried(run, str(selection_read.row["path"]), adjustment_path, plan)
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

    message = f"Saved version {version} of {plan.title!r} with {len(plan.days)} days to {path}." + (
        f" Built from {variant_id}, as the run's selection chose it"
        + (f" and {adjustment_path} adjusted it." if adjustment_path else ".")
        if variant_id
        else ""
    )
    data = {
        "path": str(path),
        "version": version,
        "previous_versions": previous,
        "title": plan.title,
        "days": len(plan.days),
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "selection": selection_read.to_dict() if variant_id and selection_read else None,
        "variant_id": variant_id,
        "adjustment": adjustment_path,
        "request_record": request_read.to_dict(),
        "stop_candidates": candidates_read.to_dict(),
        "sources_filled": sources_filled,
        "note": (
            "Saving checks the plan's structure, not its truth. Run validate-plan for the "
            "constraint and consistency checks."
        ),
    }
    return Result.from_issues("save-plan", message, data, issues)


def _settles_not_carried(
    run: Run, selection_path: str, adjustment_path: str | None, plan: Plan
) -> list[Issue]:
    """Each settle of an earlier selection's adjustment the plan does not carry (D-89).

    An adjustment is read only with the selection it was made against, so a
    new proposal and selection leave the earlier settles behind. A run on route
    2 settled ``d1-rest-3.00h`` on Dino km 64.7; the rider's
    later Dino line absorbed that break, and plan v2 was built without the
    adjustment and without a word. A settled place a rider's stop now holds is
    ``info`` -- the place is in the plan, by the rider's line; one no stop holds
    is a ``warning``: the settle is gone, and an adjustment of the current
    selection is what carries it. The newest settle of each place is read.
    """
    held: dict[str, Any] = {
        stop.placement.place_ref: stop
        for day in plan.days
        for stop in day.stops
        if stop.placement is not None and stop.placement.place_ref
    }
    settles: dict[str, tuple[str, BreakAdjustment]] = {}
    for row in sorted(run.documents("adjustment"), key=lambda r: r.get("number") or 0):
        path = str(row.get("path"))
        if path == adjustment_path or selection_path in (row.get("derived_from") or []):
            continue
        try:
            earlier = StageAdjustment.model_validate_json(
                (run.path / path).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue  # an unreadable adjustment is no settle anyone could carry
        for adjustment in earlier.adjustments:
            if adjustment.action == "settle":
                settles[f"{adjustment.osm_type}/{adjustment.osm_id}"] = (path, adjustment)
    issues = []
    for ref, (path, adjustment) in settles.items():
        stop = held.get(ref)
        if stop is None or stop.candidate_id is not None:
            issues.append(_settle_not_carried(path, adjustment, ref, stop))
        # A break of this selection holding the place has carried it.
    return issues


def _settle_not_carried(
    path: str, adjustment: BreakAdjustment, ref: str, stop: Any | None
) -> Issue:
    """The finding for one settle the plan does not carry: info held, warning gone (D-89)."""
    detail = {
        "adjustment": path,
        "break_id": adjustment.break_id,
        "place_ref": ref,
        "held_by": None if stop is None else {"name": stop.name, "at_km": stop.at_km},
    }
    settled = f"{path} settled break {adjustment.break_id} on {ref}"
    if stop is not None:
        return Issue(
            code="settle_not_carried",
            severity="info",
            message=(
                f"{settled}, and the rider's stop {stop.name!r} (km {stop.at_km}) now holds "
                "that place, so the settle is not carried: the place is in the plan by the "
                "rider's line."
            ),
            detail=detail,
        )
    return Issue(
        code="settle_not_carried",
        severity="warning",
        message=(
            f"{settled}, an adjustment of an earlier selection, and no stop of this plan "
            "holds that place. The settle is gone; adjust-variant against the current "
            "selection carries it, or tell the rider it was dropped."
        ),
        detail=detail,
    )


def _selected_days(
    run: Run, judgements: list[str]
) -> tuple[list[dict[str, Any]], str, str | None, dict[str, Any]] | Result:
    """The selected variant's days with a judgement over each, and the trip's pacing.

    The proposal is the one the selection names in its row, not the run's
    newest: a newer proposal makes the selection stale, which
    ``plan_inputs_are_current`` reports, rather than silently swapping the days
    under it. The variant is the one the selection's newest adjustment leaves,
    applied again from its list (D-60), and the pacing is the proposal's, which
    the plan records once rather than per day.
    """
    selected = read_selected(run, "save-plan")
    if isinstance(selected, Result):
        return selected
    current = current_variant(run, selected, "save-plan")
    if isinstance(current, Result):
        return current
    variant, adjustment = current
    judged = _judged(variant, judgements, adjustment)
    if isinstance(judged, Result):
        return judged
    return (*judged, selected.proposal.pacing)


def _judged(
    variant: StageVariant, judgements: list[str], adjustment: str | None
) -> tuple[list[dict[str, Any]], str, str | None] | Result:
    """A variant's days with one judgement laid over each, in riding order."""
    if judgements and len(judgements) != len(variant.days):
        return Result.input_error(
            "save-plan",
            "judgement_count_mismatch",
            f"{len(judgements)} judgement(s) were given for {variant.variant_id}'s "
            f"{len(variant.days)} day(s). Give one per day, in riding order, or none.",
        )
    read: list[DayJudgement | None] = []
    for name in judgements:
        try:
            read.append(DayJudgement.model_validate_json(Path(name).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            return Result.input_error(
                "save-plan", "judgement_unreadable", f"Could not read the judgement {name}: {exc}"
            )
    read = read or [None] * len(variant.days)
    days = [
        judge_variant_day(day, judgement).model_dump(mode="json")
        for day, judgement in zip(variant.days, read, strict=True)
    ]
    return days, variant.variant_id, adjustment


def _plan_answers(args: argparse.Namespace) -> tuple[Any, list[dict[str, str]] | None]:
    """The candidates and the superseded inputs of a plan the run saved.

    Both are None where there is no run or the plan is not one of its
    documents -- nobody can say what it answered. A saved plan that names no
    candidates version answered none, which is an empty list, not None.
    """
    if not args.run:
        return None, None
    run = open_run(args.run)
    relative = _inside_the_run(run, [args.plan])
    rows = {row.get("path"): row for row in run.documents()}
    row = rows.get(relative[0]) if relative else None
    if row is None:
        return None, None
    answered = list(row.get("derived_from") or [])
    named = [path for path in answered if (rows.get(path) or {}).get("kind") == "stop-candidates"]
    candidates: list = []
    for path in named:
        try:
            candidates = StopCandidates.model_validate_json(
                (run.path / path).read_text(encoding="utf-8")
            ).candidates
        except (OSError, ValueError) as exc:
            return (
                Result.input_error(
                    "validate-plan",
                    "stop_candidates_unreadable",
                    f"Could not read the stop candidates {path} the plan names: {exc}",
                ),
                None,
            )
    return candidates, superseded_inputs(run, relative[0])


def _inside_the_run(run: Run, given: Sequence[str | None]) -> list[str]:
    """The paths among ``given`` that are documents of this run (D-06d)."""
    inside = []
    for name in given:
        if not name:
            continue
        try:
            inside.append(str(Path(name).resolve().relative_to(run.path.resolve())))
        except ValueError:
            continue
    return inside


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
        "--worker-result",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A saved worker result to check the plan against, repeatable. With --run and "
            "without this, the run's own results are read. The check that nothing research "
            "recorded went missing needs them; with none it reports itself unverifiable "
            "rather than passing."
        ),
    )
    add_run_option(parser)
    parser.set_defaults(handler=_handle_validate_plan)


def _handle_validate_plan(args: argparse.Namespace) -> Result:
    """Validate a plan, and where the run has research, against that too.

    This is the first check wanting a run artifact rather than only the plan.
    The seam is decided here: the cli loads the worker results and passes
    models in, so `validate` keeps off the filesystem and still gets to compare
    the plan with what the workers recorded.
    """
    plan = Plan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))

    paths: list[Path] | None = None
    if args.worker_result:
        paths = [Path(name) for name in args.worker_result]
    elif args.run:
        paths = worker_result_paths(open_run(args.run))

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

    # What the plan answered, read off its own row rather than the run's newest
    # (D-56): a plan is checked against the request version and candidates it
    # names, and a revision of either since is reported as one.
    stop_candidates, superseded = _plan_answers(args)
    if isinstance(stop_candidates, Result):
        return stop_candidates

    report = validate_plan(
        plan,
        pacing=trip_pacing(
            plan.request,
            avg_speed_kmh=args.avg_speed_kmh,
            flat_speed_kmh=args.flat_speed_kmh,
            ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
        ),
        worker_results=worker_results,
        stop_candidates=stop_candidates,
        superseded=superseded,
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
    recorded -- the plan is not one of the run's documents, or the run is
    closed -- is reported rather than lost: a report saved later would
    otherwise read the plan as never validated with no word of why.
    """
    if not args.run:
        return None, None
    run = open_run(args.run)
    relative = _inside_the_run(run, [args.plan])
    plan_relative = relative[0] if relative else None
    is_document = any(row.get("path") == plan_relative for row in run.documents("plan"))
    reason = None
    if not is_document:
        reason = (
            f"{args.plan} is not a plan version this run saved, so there is no version to "
            "bind the verdict to. Validate the run's own plans/plan-v<N>.json."
        )
    else:
        try:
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
        except RunClosedError as exc:
            reason = str(exc)
    return None, Issue(
        code="validation_not_recorded",
        severity="warning",
        message=f"The verdict is in this response only. {reason}",
        detail={"plan": args.plan, "run": args.run},
    )


def _unvalidated(plan_relative: str, plan_version: int, validation: dict | None) -> Issue:
    """The report's plan version has no verdict that passed (D-66)."""
    found = (
        "no recorded validation"
        if validation is None
        else f"a validation that did not pass ({validation['path']}, "
        f"status {validation['status'] or 'unreadable'})"
    )
    return Issue(
        code="report_plan_unvalidated",
        severity="warning",
        message=(
            f"The report names plan version {plan_version}, which has {found}. Its checks "
            f"are not behind this report. Run validate-plan on {plan_relative} with --run, "
            "and save the report again."
        ),
        detail={"plan": plan_relative, "validation": validation},
    )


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
        status = json.loads((run.path / row["path"]).read_text(encoding="utf-8")).get("status")
    except (OSError, ValueError):
        status = None  # unreadable: reported as no usable verdict, never as a pass
    return {"path": row["path"], "status": status}


def _add_save_report(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-report",
        "Write the next version of the run's report: the notice, the headings, and the "
        "plan it is about.",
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
    versions = _plan_versions(run.path)
    plan_version = versions[-1] if versions else None
    plan_relative = f"plans/plan-v{plan_version}.json" if plan_version is not None else None
    plan_row = next(
        (row for row in run.documents("plan") if row.get("path") == plan_relative),
        None,
    )
    built_from = list((plan_row or {}).get("derived_from") or [])
    validation = _plan_validation(run, plan_relative) if plan_relative is not None else None

    issues: list[Issue] = []
    if plan_version is None:
        issues.append(
            Issue(
                code="report_names_no_plan",
                severity="warning",
                message=(
                    "This run holds no saved plan, so the report's header names no plan "
                    "version and no document any figure in it could be traced to. Save "
                    "the plan first where there is one to save."
                ),
                detail={"run": str(run.path)},
            )
        )
    elif validation is None or validation["status"] not in ("pass", "warn"):
        issues.append(_unvalidated(plan_relative, plan_version, validation))

    stops = None
    backups = None
    claims = None
    if plan_relative is not None:
        try:
            plan_document = json.loads((run.path / plan_relative).read_text(encoding="utf-8"))
            stops = StopCounts.of(plan_document)
            backups = backup_lines(plan_document)
        except (OSError, ValueError):
            # The header then states no granularity rather than a wrong one.
            stops = backups = None
        else:
            try:
                claims = claim_lines(Plan.model_validate(plan_document))
            except ValueError:
                # A plan an older package saved: the section is left out, not guessed.
                claims = None

    unsearched = _plan_pass_unsearched(run, built_from)

    version = len(run.documents("report")) + 1
    document = run.write_revision(
        "report",
        text=report_template(
            run.run_id,
            version,
            plan_relative,
            plan_version,
            built_from,
            stops,
            unsearched,
            backups,
            claims,
        ),
        directory="",
        suffix=".md",
        derived_from=[plan_relative, *([validation["path"]] if validation else [])]
        if plan_relative
        else [],
    )
    data = {
        "path": str(document.path),
        "version": document.number,
        "plan": plan_relative,
        "plan_version": plan_version,
        "validation": validation,
        "plan_derived_from": built_from,
        "not_searched": None if unsearched is None else [name for name, _ in unsearched],
        "sections": [heading for heading, _ in SECTIONS]
        + (["To refine with the rider"] if stops is not None and stops.areas else [])
        + ([BACKUPS_HEADING] if backups is not None else [])
        + ([CLAIMS_HEADING] if claims is not None else []),
        "markers": len(SECTIONS) + (1 if stops is not None and stops.areas else 0),
        "stops": None
        if stops is None
        else {
            "places": stops.places,
            "rider_places": stops.rider_places,
            "areas": stops.areas,
            "positions": stops.positions,
            "area_level": stops.area_level,
        },
        "note": (
            "The notice, the headings and the header are written. The prose is yours: "
            "edit the file in place and replace each TO WRITE marker. Nothing here "
            "establishes anything about the plan."
        ),
    }
    message = (
        f"Wrote version {document.number} of the report to {document.relative}, naming "
        + (
            f"plan version {plan_version} and the {len(built_from)} document(s) it was built from"
            if plan_version is not None
            else "no plan version"
        )
        + f". {len(SECTIONS)} section(s) are left for the prose."
    )
    return Result.from_issues("save-report", message, data, issues)


def _plan_pass_unsearched(run: Run, built_from: Sequence[str]) -> list[tuple[str, str]] | None:
    """What the discovery pass behind the plan did not search, or None where none is found.

    The pass is the one the plan's documents were derived from, followed back
    through the manifest's ``derived_from`` -- the plan from the selection, the
    selection from the stages, the stages from the pass -- never the run's
    newest, which a later fetch may have written after the plan.
    """
    rows = {row.get("path"): row for row in run.documents()}
    queue, seen = list(built_from), set()
    while queue:
        path = queue.pop(0)
        if path in seen:
            continue
        seen.add(path)
        row = rows.get(path)
        if row is None:
            continue
        if row.get("kind") == "places":
            try:
                return not_searched(json.loads((run.path / path).read_text(encoding="utf-8")))
            except (OSError, ValueError):
                return None
        queue.extend(row.get("derived_from") or [])
    return None


def _add_export_days(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "export-days",
        "Split a GPX track into one file per riding day at the given boundaries.",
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
        boundaries = _parse_boundaries(args.boundaries_km)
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
    beyond = [km for km in boundaries if km >= total_km]
    if beyond:
        raise ValueError(
            f"Boundaries {beyond} are at or past the track length of {total_km:.1f} km."
        )

    cuts = [0.0, *boundaries, total_km]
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


def _plan_boundaries(run: Run) -> tuple[list[float] | None, str | None]:
    """The day boundaries of the run's current plan version, and which version that is.

    The boundaries the days were decided at, rather than the ones a caller
    retypes at the last step of the run (D8). A day's ``end_km`` is the cut;
    the last day's is the end of the track and is not a boundary.
    """
    versions = _plan_versions(run.path)
    if not versions:
        return None, None
    relative = f"plans/plan-v{versions[-1]}.json"
    try:
        plan = Plan.model_validate_json((run.path / relative).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    days = sorted(plan.days, key=lambda day: day.day)
    if len(days) < 2:
        return [], relative
    return [day.end_km for day in days[:-1]], relative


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
    _add_merge_research(subparsers)
    _add_query_research(subparsers)
    _add_save_plan(subparsers)
    _add_validate_plan(subparsers)
    _add_save_report(subparsers)
    _add_export_days(subparsers)
