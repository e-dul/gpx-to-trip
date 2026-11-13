"""The subcommand that proposes stage variants for the whole route (procedure §4)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .cli_support import add_command, add_run_option, call_parameters, outside_run_issues
from .models import RequestRecord, StageProposal, StageSelection, StopCandidates
from .pacing import trip_pacing
from .result import Issue, Result
from .route_table import route_view
from .runs import DocumentRead, Run, document_read, inputs_outside, open_run
from .stages import (
    StopContext,
    day_counts,
    minimum_days,
    overnight_areas,
    propose_variants,
    summary_issues,
)
from .stops import discovered_places

__all__ = ["add_subcommands"]

COMMAND = "propose-stages"
SELECT = "select-variant"


def _add_propose_stages(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        COMMAND,
        "Propose stage variants for the whole route from the request, the pass and the route table.",
    )
    parser.add_argument(
        "--request", default=None, help="A request record in the run (default: the newest)."
    )
    parser.add_argument(
        "--bins",
        default=None,
        help="A route-bins table in the run (default: the newest).",
    )
    parser.add_argument(
        "--places",
        default=None,
        help="A discovery pass in the run (default: the pass the route-bins table was built from).",
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The stop candidates §3.1 resolved, in the run (default: the newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_propose_stages)


def _read_json(read: DocumentRead, code: str, what: str) -> Any | Result:
    try:
        return json.loads(read.path.read_text(encoding="utf-8"))  # type: ignore[union-attr]
    except (OSError, ValueError) as exc:
        return Result.input_error(COMMAND, code, f"Could not read {what} {read.path}: {exc}")


def _relative(read: DocumentRead) -> str | None:
    return None if read.row is None else str(read.row.get("path"))


def _handle_propose_stages(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    outside = inputs_outside(
        run,
        [
            ("request", args.request),
            ("bins", args.bins),
            ("places", args.places),
            ("stop-candidates", args.candidates),
        ],
    )
    containment = outside_run_issues(COMMAND, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(COMMAND, "Nothing was proposed.", None, containment)

    request_read = document_read(run, "request-record", args.request)
    if request_read.path is None:
        return Result.input_error(
            COMMAND,
            "request_missing",
            "This run holds no request record, so there are no limits to stage against. "
            "Run save-request first.",
        )
    record = _read_json(request_read, "request_unreadable", "the request record")
    if isinstance(record, Result):
        return record
    request = RequestRecord.model_validate(record).request

    bins_read = document_read(run, "route-bins", args.bins)
    if bins_read.path is None:
        return Result.input_error(
            COMMAND,
            "route_bins_missing",
            "This run holds no route-bins table. Run find-places-along-route first; a stage "
            "cannot end where nothing was searched.",
        )
    table = _read_json(bins_read, "route_bins_unreadable", "the route-bins table")
    if isinstance(table, Result):
        return table

    places_read = _places_for(run, args.places, bins_read)
    if places_read.path is None:
        return Result.input_error(
            COMMAND,
            "places_unreadable",
            "No discovery pass was found for the route-bins table. Name one with --places.",
        )
    try:
        discovered = discovered_places(places_read.path)
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            COMMAND, "places_unreadable", f"Could not read {places_read.path}: {exc}"
        )

    candidates_read = document_read(run, "stop-candidates", args.candidates)
    candidates, notes = _candidates(candidates_read, request_read, request)
    if isinstance(candidates, Result):
        return candidates

    places = discovered.places
    pacing = trip_pacing(request)
    view = route_view(
        table.get("bins") or [], pacing.speed, [p for p in places if p.category == "overnight"]
    )
    if not view:
        return Result.input_error(
            COMMAND,
            "route_bins_empty",
            f"{bins_read.path} holds no bins, so there is no route to stage.",
        )
    minimum = minimum_days(view, request.limits, pacing)
    counts = day_counts(view[-1].to_km - view[0].from_km, request, minimum)
    variants = propose_variants(view, request, pacing, counts, candidates, StopContext(discovered))
    issues = [*summary_issues(variants, request, counts, candidates), *notes, *containment]

    proposal = StageProposal(
        request_record=_relative(request_read) or str(request_read.path),
        places=_relative(places_read) or str(places_read.path),
        route_bins=_relative(bins_read) or str(bins_read.path),
        pacing=pacing.assumptions(),
        minimum_days=minimum,
        day_counts=counts,
        areas=overnight_areas(view),
        view=[bin_.to_dict() for bin_ in view],
        variants=variants,
    )
    written = run.write_revision(
        "stages",
        proposal.model_dump(mode="json"),
        directory="stages",
        parameters=call_parameters(args, "request", "bins", "places", "candidates"),
        derived_from=[
            path
            for path in (
                _relative(request_read),
                _relative(places_read),
                _relative(bins_read),
                _relative(candidates_read),
            )
            if path
        ],
    )

    compliant = sum(1 for v in variants if v.meets_hard_limits is True)
    message = (
        f"Proposed {len(variants)} variant(s) over {', '.join(map(str, counts))} day(s) "
        f"from {len(proposal.areas)} overnight area(s); {compliant} meet every hard limit. "
        f"Written to {written.relative}."
    )
    data = {
        "path": str(written.path),
        "version": written.number,
        "request_record": request_read.to_dict(),
        "route_bins": bins_read.to_dict(),
        "places_read": places_read.to_dict(),
        "stop_candidates": candidates_read.to_dict(),
        "pacing": pacing.assumptions(),
        "minimum_days": minimum,
        "day_counts": counts,
        # A summary per variant; every day's figures are in the document, which
        # is sized for the next step rather than for a model's context (D-02d).
        "variants": [
            {
                "variant_id": v.variant_id,
                "strategies": v.strategies,
                "area_based": v.area_based,
                "day_count": v.day_count,
                "meets_hard_limits": v.meets_hard_limits,
                "boundaries_km": [d.end_km for d in v.days[:-1]],
                "longest_day_km": v.longest_day_km,
                "longest_riding_day_h": v.longest_riding_day_h,
                "max_preferred_delta_km": v.max_preferred_delta_km,
                "preference_breaches": v.preference_breaches,
                "detour_m": v.detour_m,
            }
            for v in variants
        ],
    }
    return Result.from_issues(COMMAND, message, data, issues)


def _places_for(run: Run, given: str | None, bins_read: DocumentRead) -> DocumentRead:
    """The pass the route table was built from, unless the caller names another.

    The table's counts and the places it is read with have to be one pass's: a
    newer pass of one category would give a day ends no count supports.
    """
    if given is not None:
        return document_read(run, "places", given)
    built_from = [
        path
        for path in (bins_read.row or {}).get("derived_from") or []
        if any(row.get("path") == path for row in run.documents("places"))
    ]
    if built_from:
        return document_read(run, "places", run.path / built_from[0])
    return document_read(run, "places")


def _candidates(
    read: DocumentRead, request_read: DocumentRead, request: Any
) -> tuple[list | Result, list[Issue]]:
    """The candidates §3.1 resolved, and what is wrong with reading them here."""
    notes: list[Issue] = []
    if read.path is None:
        if request.mandatory_stops:
            notes.append(
                Issue(
                    code="stop_candidates_missing",
                    severity="warning",
                    message=(
                        "The request names mandatory stops and the run holds no stop "
                        "candidates, so no variant accounts for them. Run resolve-stops first."
                    ),
                )
            )
        return [], notes
    try:
        document = StopCandidates.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return (
            Result.input_error(
                COMMAND, "stop_candidates_unreadable", f"Could not read {read.path}: {exc}"
            ),
            notes,
        )
    if document.request_record != _relative(request_read):
        notes.append(
            Issue(
                code="stop_candidates_stale",
                severity="warning",
                message=(
                    f"The stop candidates were resolved against {document.request_record}, "
                    f"and these variants answer {_relative(request_read)}. Run resolve-stops "
                    "against the request staged here."
                ),
                detail={
                    "candidates_request_record": document.request_record,
                    "request_record": _relative(request_read),
                },
            )
        )
    return list(document.candidates), notes


def _add_select_variant(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        SELECT,
        "Record the stage variant planning continues with, from the agent's draft.",
    )
    parser.add_argument(
        "selection",
        help=(
            "The agent's draft: the variant_id, the reason, and what each other variant "
            "gives up. See `schema --model stage-selection`. The proposal is the run's newest."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_select_variant)


def _handle_select_variant(args: argparse.Namespace) -> Result:
    """Check the draft against the run's newest proposal and save it as the next selection.

    The choice is the agent's (procedure §4); what is checked is that it names a
    variant the newest proposal holds and one that meets the hard limits. A
    variant breaking one is never planned on here: the rider's decision about
    it is a new request version (D-57), which a new proposal is then made
    against, so the refusal names the violations to take to the rider.
    """
    run = open_run(args.run)
    try:
        selection = StageSelection.model_validate_json(
            Path(args.selection).read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as exc:
        return Result.input_error(
            SELECT, "selection_invalid", f"Could not read the selection draft: {exc}"
        )

    stages_read = document_read(run, "stages")
    if stages_read.path is None or stages_read.row is None:
        return Result.input_error(
            SELECT,
            "stages_missing",
            "This run holds no stage proposal to choose from. Run propose-stages first.",
        )
    try:
        proposal = StageProposal.model_validate_json(stages_read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            SELECT, "stages_unreadable", f"Could not read {stages_read.path}: {exc}"
        )
    stages_relative = str(stages_read.row["path"])
    held = {variant.variant_id: variant for variant in proposal.variants}
    chosen = held.get(selection.variant_id)
    if chosen is None:
        return Result.input_error(
            SELECT,
            "variant_not_found",
            f"{stages_relative} holds no variant {selection.variant_id!r}. An id from an "
            "earlier proposal names a split that proposal no longer stands behind; choose "
            "from the newest. Nothing was saved.",
            {"stages": stages_relative, "variant_ids": list(held)},
        )
    if chosen.meets_hard_limits is False:
        violations = [
            {"day": day.day, **violation}
            for day in chosen.days
            for violation in (day.schedule or {}).get("violations", [])
            if violation.get("severity") == "error"
        ]
        return Result.input_error(
            SELECT,
            "variant_breaks_hard_limits",
            f"{selection.variant_id} breaks a hard limit, and a plan is built on one only on "
            "the rider's decision. Take the violations to the rider; a changed limit or day "
            "count is a new request version, and propose-stages is run again against it "
            "(D-57). Nothing was saved.",
            {"variant_id": selection.variant_id, "violations": violations},
        )

    issues: list[Issue] = []
    unknown = sorted(set(selection.alternatives) - set(held))
    if unknown:
        issues.append(
            Issue(
                code="alternative_not_in_proposal",
                severity="warning",
                message=(
                    f"The selection describes {', '.join(unknown)}, which {stages_relative} "
                    "does not hold. Each alternative is keyed by a variant_id of the proposal."
                ),
                detail={"unknown": unknown, "variant_ids": list(held)},
            )
        )
    if chosen.meets_hard_limits is None:
        issues.append(
            Issue(
                code="selected_variant_unverifiable",
                severity="warning",
                message=(
                    f"{selection.variant_id} breaks no hard limit it could be checked against, "
                    "and one could not be checked: part of its climbing is unmeasured. Say "
                    "so where the plan's days rest on it."
                ),
                detail={"variant_id": selection.variant_id},
            )
        )
    newest_request = run.latest_document("request-record")
    answered = proposal.request_record
    if newest_request is not None and newest_request.get("path") != answered:
        issues.append(
            Issue(
                code="stages_stale",
                severity="warning",
                message=(
                    f"The proposal answers {answered}, and the run's newest request is "
                    f"{newest_request.get('path')}. Run propose-stages against it before "
                    "choosing."
                ),
                detail={"stages_request": answered, "request": newest_request.get("path")},
            )
        )

    written = run.write_revision(
        "selection",
        selection.model_dump(mode="json"),
        directory="stages",
        parameters=call_parameters(args, "selection"),
        derived_from=[stages_relative],
    )
    message = (
        f"Selected {selection.variant_id} from {stages_relative}, "
        f"{chosen.day_count} day(s). Written to {written.relative}."
    )
    data = {
        "path": str(written.path),
        "version": written.number,
        "variant_id": selection.variant_id,
        "stages": stages_read.to_dict(),
        "day_count": chosen.day_count,
        "meets_hard_limits": chosen.meets_hard_limits,
        "area_based": chosen.area_based,
    }
    return Result.from_issues(SELECT, message, data, issues)


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_propose_stages(subparsers)
    _add_select_variant(subparsers)
