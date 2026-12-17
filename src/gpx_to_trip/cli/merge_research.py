"""The subcommands that merge the workers' findings and query what research settled (§5)."""

from __future__ import annotations

import argparse
import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import (
    call_parameters,
    inside_the_run,
    outside_run_issues,
    read_discovered,
    read_selected,
    recorded_sources,
    research_plans,
    revision_unchanged,
    worker_result_paths,
)
from gpx_to_trip.constants.research import BRIEF, MERGED_CANDIDATES, PREFETCH, RESEARCH_PLAN
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.day.stops import day_areas, day_part_on
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.research import MergedCandidates, OpenPlan, WorkerBrief, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.ranking.selection import ranked_day
from gpx_to_trip.research.merge import (
    claim_counts,
    merge_counts,
    merge_worker_results,
    open_plans,
    prefetch_answers,
)
from gpx_to_trip.research.query import query_research
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.types.research import Merge, PrefetchAnswer
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.worker_review import results_missing_issue, spend_report

__all__ = ["add_subcommands"]


CLAIM_STATUSES = ("lead", "confirmed", "contradicted", "not_found", "not_applicable")


QUERY_RESEARCH = "query-research"


def _plans_prefetch_answers(run: Run) -> list[PrefetchAnswer]:
    """What the research plans' own prefetches settled (rule 4), with each plan's version."""
    versions = {str(row.get("path")): row.get("number") for row in run.documents(RESEARCH_PLAN)}
    read: list[tuple[Prefetch, int | None]] = []
    for row in run.documents(PREFETCH):
        try:
            document = Prefetch.model_validate_json(
                (run.path / str(row["path"])).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        if document.research_plan is not None:
            read.append((document, versions.get(document.research_plan)))
    return prefetch_answers(read)


def _brief_dates(run: Run) -> dict[tuple[str, int, str | None], list[dt.date]]:
    """The dates each brief asked, by its worker, plan version and candidate (D-109).

    The brief's ride date under no candidate, and a candidate's own dates
    where it names them (a place in the area of a night). A finding's dated
    claims hold for these; a brief that does not read names none, and the
    merge reports its findings' dated claims as undated.
    """
    dates: dict[tuple[str, int, str | None], list[dt.date]] = {}
    for row in run.documents(BRIEF):
        try:
            brief = WorkerBrief.model_validate_json(
                (run.path / str(row["path"])).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        if brief.ride_date is not None:
            dates[(brief.worker, brief.research_plan_version, None)] = [brief.ride_date]
        for candidate in brief.candidates:
            if candidate.dates:
                key = (brief.worker, brief.research_plan_version, candidate.ref)
                dates[key] = list(candidate.dates)
    return dates


def _open_issue(open_plans: list[OpenPlan]) -> list[Issue]:
    """The plans still being answered, named rather than holding the merge (D-109)."""
    if not open_plans:
        return []
    named = ", ".join(
        f"plan {plan.research_plan} (day {plan.day}: {', '.join(plan.topics)})"
        for plan in open_plans
    )
    return [
        Issue(
            code="research_plan_open",
            severity="warning",
            message=(
                f"Still being answered: {named}. Every saved result is merged; those days' "
                "research is open, so adjust-variant refuses to adjust them and validate-plan "
                "fails research_answered until each topic has a saved result that researched it."
            ),
            detail={"open": [plan.model_dump() for plan in open_plans]},
        )
    ]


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


def _add_merge_research(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "merge-research",
        "Join every worker result in a run into one candidate list, keyed by OSM reference.",
        reads="every worker result the run saved, the research plans, the briefs' dates",
        writes="workers/merged-candidates-v<N>.json",
        decisions="D-29, D-37, D-64, D-71, D-76, D-109",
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
    topic was given. A plan still being answered holds nothing back: the
    store joins what is saved and names the open plan (D-109).
    """
    run = open_run(args.run)
    paths, results = _saved_results(run)

    outside = inputs_outside(
        run,
        [("places", args.places)],
    )
    merge_containment = outside_run_issues("merge-research", outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues("merge-research", "Nothing was merged.", None, merge_containment)

    inputs = _read_merge_inputs(run, args)

    # A plan with a topic still owed and unanswered is named, never waited for:
    # adjust-variant refuses that day and validate-plan fails it (D-71, D-109).
    still_open = open_plans(results, inputs.plans)

    # A record carried in from the discovery register was no retrieval of the
    # worker's, so it counts for no candidate's spend.
    register = {
        source_id
        for row in run.documents("sources")
        for source_id in recorded_sources(run.path / str(row["path"]))
    } | _prefetched_source_ids(run)
    spend, spend_findings = spend_report(results, inputs.plans, register)
    merge = merge_worker_results(
        results, inputs.plans, inputs.discovered, _plans_prefetch_answers(run), _brief_dates(run)
    )
    if merge.refused:
        return Result.from_issues(
            "merge-research",
            "Refused to merge: a candidate names a place this run never discovered. "
            "Nothing was written.",
            {"results": [str(path) for path in paths], "places": str(inputs.places_path)},
            merge.issues,
        )

    document = _write_merge(run, args, merge, inputs, paths, still_open)
    return Result.from_issues(
        "merge-research",
        _merged_message(results, merge, document),
        {
            **_merged_data(merge, inputs, paths, document, spend),
            "open": [plan.model_dump() for plan in still_open],
        },
        [
            *merge.issues,
            *_open_issue(still_open),
            *spend_findings,
            *revision_unchanged(document),
        ],
    )


def _saved_results(run: Run) -> tuple[list[Path], list[WorkerResult]]:
    """Every result ``save-worker-result`` saved, as paths and as read."""
    # Only what save-worker-result saved: a result passed by path would be a
    # copy from anywhere, past the boundary that checked it (D-17).
    paths = worker_result_paths(run)
    if not paths:
        raise Refusal(
            "no_worker_results",
            f"No worker result is saved in {run.path / 'workers'}. There is nothing to merge.",
        )
    results = []
    for path in paths:
        try:
            results.append(WorkerResult.model_validate_json(path.read_text(encoding="utf-8")))
        except OSError as exc:
            raise Refusal("result_unreadable", f"Could not read {path}: {exc}") from exc
    return paths, results


@dataclass(frozen=True)
class _MergeInputs:
    """The discovery pass and the research plans the results are merged against."""

    places_read: DocumentRead
    places_path: Path | None
    discovered: list
    plan_path: Path | None
    plans: list[ResearchPlan]


def _read_merge_inputs(run: Run, args: argparse.Namespace) -> _MergeInputs:
    places_read = document_read(run, "places", args.places)
    places_path = places_read.path
    try:
        if places_path is None:
            raise ValueError("this run holds no discovery pass")
        discovered = read_discovered(run, places_path).places
    except (OSError, ValueError) as exc:
        raise Refusal(
            "places_unreadable",
            f"Could not read the discovered places from {places_path}: {exc}. A finding is "
            "joined to the place the run discovered, so there is nothing to join it to.",
        ) from exc

    plan_path = (
        Path(args.research_plan) if args.research_plan else document_read(run, RESEARCH_PLAN).path
    )
    try:
        # Every plan of the run: the results merged are every result, so the
        # topics they answer and the cap they spent against are the run's (D-64).
        plans = (
            [ResearchPlan.model_validate_json(plan_path.read_text(encoding="utf-8"))]
            if args.research_plan
            else research_plans(run, strict=True)
        )
    except OSError as exc:
        raise Refusal(
            "research_plan_unreadable", f"Could not read the research plan from {plan_path}: {exc}"
        ) from exc
    return _MergeInputs(places_read, places_path, discovered, plan_path, plans)


def _write_merge(
    run: Run,
    args: argparse.Namespace,
    merge: Merge,
    inputs: _MergeInputs,
    paths: list[Path],
    still_open: list[OpenPlan],
) -> Document:
    """Save the merge as a revision over the results and plans it read."""
    # A revision over the results it read: a later merge supersedes the
    # earlier one, and its row names every result and plan it was made from.
    version = run.next_number(MERGED_CANDIDATES, directory="workers", numbering="version")
    merged = MergedCandidates(
        version=version,
        run_id=run.run_id,
        created_at=datetime.now(UTC),
        research_plan=str(inputs.plan_path) if inputs.plan_path is not None else None,
        results=[str(path) for path in paths],
        open=still_open,
        candidates=merge.candidates,
    )
    return run.write_revision(
        MERGED_CANDIDATES,
        merged.model_dump(mode="json"),
        directory="workers",
        parameters=call_parameters(args, "research_plan", "places"),
        derived_from=inside_the_run(
            run,
            [
                *(str(path) for path in paths),
                *(
                    [str(inputs.plan_path)]
                    if args.research_plan
                    else [str(run.path / str(row["path"])) for row in run.documents(RESEARCH_PLAN)]
                ),
                str(inputs.places_path),
                # The briefs give each finding its dates (D-109).
                *(str(run.path / str(row["path"])) for row in run.documents(BRIEF)),
            ],
        ),
    )


def _merged_message(results: list[WorkerResult], merge: Merge, document: Document) -> str:
    counts = merge_counts(merge.candidates)
    return (
        f"Merged {len(results)} worker results into {counts['candidates']} candidates "
        f"carrying {counts['findings']} findings. {document.stated}."
    )


def _merged_data(
    merge: Merge,
    inputs: _MergeInputs,
    paths: list[Path],
    document: Document,
    spend: Any,
) -> dict[str, Any]:
    return {
        "path": str(document.path),
        "version": document.number,
        "results": [str(result_path) for result_path in paths],
        "research_plan": str(inputs.plan_path) if inputs.plan_path is not None else None,
        "places": str(inputs.places_path),
        "places_read": inputs.places_read.to_dict(),
        **merge_counts(merge.candidates),
        # Per claim, candidates at each status: a lead is reported as a lead.
        "claims": claim_counts(merge.candidates),
        "spend": spend,
        "note": (
            "Every merged candidate's name, categories and position were read from the "
            "places artifact above. A stop takes its name from here; a worker's spelling "
            "stays on the finding that returned it."
        ),
    }


def _add_query_research(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_RESEARCH,
        "List what the run's merged research returned per candidate: each claim, the "
        "retrievals spent, and the failures naming it.",
        reads=(
            "a merged research list (--merged), the worker results it names, the research "
            "plans, the run's source registers and prefetches"
        ),
        writes="nothing",
        decisions="D-02c, D-76, D-94",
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
    parser.add_argument(
        "--day",
        type=int,
        default=None,
        help=(
            "Only the places of the selected variant's day: its span, less the area of the "
            "night it starts from, and the area of the night it ends at (D-107, D-109)."
        ),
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
        plans = research_plans(run, strict=True)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            QUERY_RESEARCH,
            "research_unreadable",
            f"Could not read the research {read.path} rests on: {exc}",
        )
    issues = results_missing_issue(names, len(results))
    register = {
        source_id
        for row in run.documents("sources")
        for source_id in recorded_sources(run.path / str(row["path"]))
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
        on_day=_on_day(run, args.day) if args.day is not None else None,
    )
    message = (
        f"{found.matched} candidate(s) match, {len(found.candidates)} listed"
        + (f"; {len(found.unreached)} planned and not returned" if found.unreached else "")
        + "."
    )
    data = {
        "merged_read": read.to_dict(),
        "research_plan": merged.research_plan,
        "filters": {
            "name": args.name,
            "refs": list(args.ref or []),
            "status": args.status,
            "day": args.day,
        },
        **found.to_dict(),
    }
    return Result.from_issues(QUERY_RESEARCH, message, data, issues)


def _on_day(run: Run, day: int) -> Callable[[float | None], bool]:
    """Whether a kilometre is ``day``'s, as the ranking reads a place's day (D-107, D-109)."""
    selected = read_selected(run)
    found = ranked_day(selected.variant, day)
    last = day == len(selected.variant.days)
    start_area, end_area = day_areas(selected.proposal.areas, found.start_km, found.end_km, last)
    return lambda at_km: day_part_on(
        at_km, None, found.start_km, found.end_km, last, end_area, start_area
    )[0]


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_merge_research(subparsers)
    _add_query_research(subparsers)
