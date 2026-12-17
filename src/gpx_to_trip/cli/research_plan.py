"""The subcommand that saves the research plan and writes what it delegates (§5): the briefs, the worker contract and the results of the topics not delegated."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.brief import BriefInputs, derive_brief, example_result
from gpx_to_trip.cli.parsing import add_command
from gpx_to_trip.cli.prefetching import switched_off, top_up_places, write_prefetch
from gpx_to_trip.cli.support import (
    call_parameters,
    day_ranking,
    inside_the_run,
    read_discovered,
    read_model,
    read_selected,
    research_plans,
    worker_results,
    worker_slug,
    write_worker_result,
)
from gpx_to_trip.constants.research import BRIEF, MERGED_CANDIDATES, RESEARCH_PLAN
from gpx_to_trip.day_stops import day_areas
from gpx_to_trip.local_facts import LocalFacts
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import BriefCandidate, MergedCandidates, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.ranking_selection import apply_ranking
from gpx_to_trip.research_plan_review import (
    assign,
    declined_issues,
    not_delegated_result,
    place_reference,
    review_research_plan,
)
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.research import ResearchPlanReview
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.worker_review import allocated_by

__all__ = ["add_subcommands"]


# Where a worker writes its raw result. Nothing reads a file here as a result:
# only save-worker-result takes one in, and the commands read what it saved
# (D-17). The worker's hook allows a write only at a path a brief names (D-91).
INBOX = "workers/inbox"


# Where a worker reads the shape of what it returns, written once per run and
# not a numbered document of it.
WORKER_CONTRACT = "workers/contract/worker-result.schema.json"


WORKER_EXAMPLE = "workers/contract/worker-result.example.json"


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


def _ride_date(run: Run, day: int) -> tuple[Any, LocalFacts | None]:
    """The date day ``day`` is ridden on, and the route's local facts, from the request.

    None for either where the run holds no request record, or it no start date.
    """
    record, _ = _read_model(run, "request-record", RequestRecord)
    if record is None:
        return None, None
    return record.request.date_of(day), LocalFacts(record.request)


def _evening(run: Run, day: int) -> tuple[tuple[float, float] | None, Any]:
    """The area of the night ``day`` ends at, by its kilometres, and the next day's date.

    Neither for the last day, a night the proposal holds no area for, or a run
    whose selection does not read: its places are then briefed for the ride
    date alone (D-109).
    """
    try:
        selected = read_selected(run)
    except Refusal:
        return None, None
    found = next((d for d in selected.variant.days if d.day == day), None)
    if found is None or day == len(selected.variant.days):
        return None, None
    _, area = day_areas(selected.proposal.areas, found.start_km, found.end_km, last=False)
    if area is None:
        return None, None
    return (area.from_km, area.to_km), selected.request.date_of(day + 1)


@dataclass(frozen=True)
class _TopUp:
    """The prefetch the plan's briefs read: its record and path, its state, its issues."""

    prefetch: Prefetch | None
    path: str | None
    state: str
    issues: list[Issue]
    summary: dict[str, Any] | None = None


def _top_up(
    run: Run, plan: ResearchPlan, plan_relative: str, discovered: Discovered, use_prefetch: bool
) -> _TopUp:
    """Fetch the references the plan's candidates still lack, carrying the rest (D-80, rule 3).

    A rider's addition at §4.1 or a candidate past the prefetch's scope
    reaches its brief with its page. Recorded as a prefetch always, one whose
    every page is carried where nothing is missing, so the briefs read one
    record. ``--no-prefetch`` switches it off with the briefs' summaries; a
    plan naming no ranking has none to read a language from, and no top-up.
    """
    if not use_prefetch:
        return _TopUp(None, None, "off", [])
    if not plan.ranking or not any(topic.candidates for topic in plan.topics):
        return _TopUp(None, None, "not_run", [])
    ranking = CandidateRanking.model_validate_json(
        (run.path / plan.ranking).read_text(encoding="utf-8")
    )
    places, geosearch, lang = top_up_places(plan, ranking, place_reference(discovered.places))
    written = write_prefetch(
        run,
        places,
        geosearch=geosearch,
        lang=lang,
        ranking=plan.ranking,
        ranking_version=plan.ranking_version,
        skipped=[],
        parameters={"research_plan": plan.version, "lang": lang},
        research_plan=plan_relative,
    )
    document = written.document
    return _TopUp(
        document,
        written.relative,
        "used",
        written.issues,
        {
            "path": str(written.path),
            "made": document.made,
            "carried": document.carried,
            "failed": document.failed,
            "refused": document.refused,
            "elapsed_s": document.elapsed_s,
        },
    )


def _write_briefs(
    run: Run, plan: ResearchPlan, plan_relative: str, discovered: Discovered, top_up: _TopUp
) -> tuple[list[dict[str, Any]], list[Issue]]:
    """Emit one brief per delegated topic, derived from the plan and stored beside it.

    Nothing edits a brief: a wrong one is fixed in the plan and emitted again
    (D-79). A candidate whose every claim the
    run's merged research already settled is left out of it, and named.

    The briefs read the plan's own top-up (``_top_up``), which holds every
    candidate's page, carried or fetched for it (D-80).
    """
    topics = [topic for topic in plan.topics if topic.candidates]
    if not topics:
        return [], []
    prefetch, prefetch_path, state = top_up.prefetch, top_up.path, top_up.state
    merged, merged_path = _read_model(run, MERGED_CANDIDATES, MergedCandidates)
    ride_date, local_facts = _ride_date(run, plan.day)
    evening, next_date = _evening(run, plan.day)
    inputs = BriefInputs(
        plan=plan,
        plan_path=plan_relative,
        discovered=place_reference(discovered.places),
        source_ids=discovered.source_ids,
        ranking=(
            CandidateRanking.model_validate_json(
                (run.path / plan.ranking).read_text(encoding="utf-8")
            )
            if plan.ranking
            else None
        ),
        prefetch=prefetch,
        prefetch_state=state,
        prefetch_path=prefetch_path,
        merged=merged,
        ride_date=ride_date,
        example=_in_run(run, WORKER_EXAMPLE),
        contract=_in_run(run, WORKER_CONTRACT),
        local_facts=local_facts,
        evening=evening,
        next_date=next_date,
    )
    # The worker's Write needs the directory; it holds nothing until one writes.
    (run.path / INBOX).mkdir(parents=True, exist_ok=True)
    written = []
    for topic in topics:
        worker = worker_slug(topic.worker)
        brief, settled = derive_brief(
            topic, inputs, brief_output_path(run, worker, plan.version or 1)
        )
        number = run.next_number(
            BRIEF, directory="workers", discriminator=worker, numbering="version"
        )
        brief = brief.model_copy(
            update={
                "version": number,
                "run_id": run.run_id,
                "created_at": datetime.now(UTC),
                "candidates": [_with_text_paths(run, c) for c in brief.candidates],
            }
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
    return written, []


def _in_run(run: Run, relative: str) -> str:
    """A file of the run as a brief names it: absolute, as ``output_path`` is.

    A worker reads a relative path against the project, where its hook refuses it.
    """
    return str((run.path / relative).resolve())


def _with_text_paths(run: Run, candidate: BriefCandidate) -> BriefCandidate:
    pages = [
        page.model_copy(update={"text": _in_run(run, page.text)}) if page.text else page
        for page in candidate.prefetched
    ]
    return candidate.model_copy(update={"prefetched": pages})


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
        saved = write_worker_result(
            run, result, [plan_relative, *inside_the_run(run, [str(places_path)])]
        )
        written.append({"worker": result.worker, "topic": topic.name, "path": str(saved.path)})
    return written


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


def brief_output_path(run: Run, worker: str, plan_version: int) -> str:
    """Where a worker writes its result: the run's inbox, as an absolute path.

    Absolute, so the worker and its hook read one path whatever directory the
    run was named from.
    """
    return str((run.path / INBOX / f"{worker}-plan-{plan_version}.json").resolve())


def _add_save_research_plan(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-research-plan",
        "Distribute a day's retrieval cap across research topics and save the plan in a run.",
        reads=(
            "the agent's research-plan, the ranking, the pass, the run's prefetches and merged"
            " candidates"
        ),
        writes=(
            "workers/research-plan-<NNN>.json, its top-up workers/prefetch-<NNN>.json with "
            "workers/prefetch/*, workers/brief-<worker>-v<N>.json"
        ),
        decisions="D-36, D-64, D-67, D-70, D-76–D-80",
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
        "--prefetch",
        action=argparse.BooleanOptionalAction,
        default=True,
        help=(
            "Fetch the references the plan's candidates still lack, carrying what the run's "
            "prefetches hold, and hand the pages to the workers in their briefs (default; "
            "the one other command beside prefetch-references that goes online). "
            "--no-prefetch switches both off for comparison: the workers get the same "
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

    The planner distributes and the worker researches. The one retrieval here
    is code's: the candidates' own references the run's prefetches do not hold
    yet (D-80), so a brief never names a tag nobody fetched.
    """
    run = open_run(args.run)
    submitted = ResearchPlan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))
    places_read, pass_read = _read_places(run, args.places)
    places_path = places_read.path
    earlier_rows = run.documents(RESEARCH_PLAN)

    checked = _check_plan(run, submitted, pass_read.places, research_plans(run))
    if checked.refused:
        return _refusal(submitted, checked, places_path)

    saved = _save_plan(run, args, checked, pass_read, places_path, earlier_rows)
    return Result.from_issues(
        "save-research-plan",
        _saved_message(saved),
        _saved_data(saved, checked, places_read, places_path),
        [*checked.issues, *saved.issues],
    )


def _read_places(run: Run, given: str | None) -> tuple[DocumentRead, Discovered]:
    """The discovery pass a plan's candidate lists are resolved against."""
    places_read = document_read(run, "places", given)
    places_path = places_read.path
    try:
        if not places_path:
            raise ValueError("this run holds no discovery pass")
        return places_read, read_discovered(run, places_path)
    except (OSError, ValueError) as exc:
        raise Refusal(
            "places_unreadable",
            f"Could not read the discovered places from {places_path}: {exc}. A candidate "
            "list is resolved against what the run discovered, so there is nothing to "
            "resolve it against.",
        ) from exc


@dataclass(frozen=True)
class _CheckedPlan:
    """The submitted plan after the budget, the ranking and the rider's declined places."""

    review: ResearchPlanReview
    ranked_plan: ResearchPlan
    issues: list[Issue]
    refused: bool
    preferences: Any
    request_path: str | None


def _check_plan(
    run: Run,
    submitted: ResearchPlan,
    discovered: list,
    earlier: list[ResearchPlan],
) -> _CheckedPlan:
    # The cap is the day's: another day's plans spend none of it (D-64).
    allocated = allocated_by(
        [plan for plan in earlier if plan.day == submitted.day],
        worker_results(run),
        frozenset(topic.worker for topic in submitted.topics),
        submitted.day,
    )
    review = review_research_plan(submitted, discovered, allocated_before=allocated)
    # The cut and the order are the deep pass's precondition: the plan names
    # the ranking it selected from and states each departure (D-78).
    ranking_read = day_ranking(run, submitted.day)
    ranking = (
        read_model(
            ranking_read.path,
            CandidateRanking,
            "ranking_unreadable",
            f"the ranking {ranking_read.path}",
        )
        if ranking_read.path is not None
        else None
    )
    ranking_path = str(ranking_read.row["path"]) if ranking_read.row else None
    ranked_plan, ranking_issues = apply_ranking(review.plan, ranking, ranking_path)
    # The rider's preferences: a declined place refuses the plan, and the prose
    # is echoed for the planner to read beside it -- no tool matches it (D-62).
    record, request_path = _read_model(run, "request-record", RequestRecord)
    preferences = record.request.preferences if record is not None else None
    declined = declined_issues(
        review.plan, preferences.declined_places if preferences else [], request_path
    )
    refused = review.refused or any(
        issue.severity == "error" for issue in [*ranking_issues, *declined]
    )
    return _CheckedPlan(
        review,
        ranked_plan,
        [*review.issues, *ranking_issues, *declined],
        refused,
        preferences,
        request_path,
    )


def _refusal(
    submitted: ResearchPlan,
    checked: _CheckedPlan,
    places_path: Path | None,
) -> Result:
    refused = checked.review.plan
    return Result.from_issues(
        "save-research-plan",
        f"Refused to save the research plan for day {submitted.day}. Nothing was written.",
        {
            "day": submitted.day,
            # Unknown rather than zero when a quota is unfilled: the
            # refusal may be the unbudgeted topic itself.
            "allocated": refused.allocated() if refused.budgeted() else None,
            "cap": refused.retrieval_cap,
            "places": str(places_path),
        },
        checked.issues,
    )


@dataclass(frozen=True)
class _SavedPlan:
    """The plan as written, and the documents written beside it."""

    plan: ResearchPlan
    document: Document
    contract: Path
    not_delegated: list[dict[str, Any]]
    briefs: list[dict[str, Any]]
    issues: list[Issue]
    # The top-up's figures (D-80): what the plan's candidates still lacked.
    prefetch: dict[str, Any] | None = None


def _save_plan(
    run: Run,
    args: argparse.Namespace,
    checked: _CheckedPlan,
    pass_read: Discovered,
    places_path: Path | None,
    earlier_rows: list[dict],
) -> _SavedPlan:
    # A numbered call, not a revision: a later plan spends what the earlier
    # left rather than replacing it (D-64, D-71). The version inside the plan
    # is the number the run assigns its name.
    version = run.next_number(RESEARCH_PLAN, directory="workers")
    plan = assign(checked.ranked_plan, run.run_id, version)
    document = run.write_document(
        RESEARCH_PLAN,
        plan.model_dump(mode="json"),
        directory="workers",
        parameters=call_parameters(args, "places"),
        # The pass the candidates were resolved against, and the run's earlier
        # plans, the day's among which this one's cap was checked beside.
        derived_from=[
            *inside_the_run(run, [str(places_path)]),
            *([plan.ranking] if plan.ranking else []),
            *(str(row["path"]) for row in earlier_rows),
        ],
    )
    contract = _write_worker_contract(run)
    not_delegated = _write_not_delegated(run, plan, places_path, document.relative)
    top_up = _top_up(run, plan, document.relative, pass_read, args.prefetch and not switched_off())
    briefs, brief_issues = _write_briefs(run, plan, document.relative, pass_read, top_up)
    run.update_manifest()
    return _SavedPlan(
        plan,
        document,
        contract,
        not_delegated,
        briefs,
        [*top_up.issues, *brief_issues],
        top_up.summary,
    )


def _saved_message(saved: _SavedPlan) -> str:
    plan, not_delegated, briefs = saved.plan, saved.not_delegated, saved.briefs
    return (
        f"Saved research plan {plan.version} for day {plan.day}: "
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


def _saved_data(
    saved: _SavedPlan,
    checked: _CheckedPlan,
    places_read: DocumentRead,
    places_path: Path | None,
) -> dict[str, Any]:
    plan = saved.plan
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
    return {
        "path": str(saved.document.path),
        "version": plan.version,
        "run_id": plan.run_id,
        "day": plan.day,
        "from_km": plan.from_km,
        "to_km": plan.to_km,
        "cap": plan.retrieval_cap,
        "cap_reason": plan.cap_reason,
        "allocated": plan.allocated(),
        "unallocated": plan.retrieval_cap - plan.allocated(),
        "places": str(places_path),
        "places_read": places_read.to_dict(),
        "topics": topics,
        # A topic with no candidates gets no worker: its outcome is written
        # here, with the figures it rests on, and only the rest are briefed.
        "not_delegated": saved.not_delegated,
        # One per delegated topic, derived from this plan (D-79). The delegation names the worker and the path.
        "briefs": saved.briefs,
        "prefetch": saved.prefetch,
        "ranking": plan.ranking,
        "preferences": _echoed_preferences(checked.preferences, checked.request_path),
        "worker_contract": str(saved.contract),
        "note": (
            "Every candidate's name, categories and position were read from the places "
            "artifact above. Saving records the distribution and fetches the candidates' own "
            "references the run did not hold yet (prefetch); it establishes nothing about "
            "whether the quotas are enough."
        ),
    }


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_save_research_plan(subparsers)
