"""The subcommand that proposes stage variants for the whole route (procedure §4)."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gpx_to_trip import research_merge
from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import (
    apply_adjustments,
    call_parameters,
    current_variant,
    outside_run_issues,
    pick_minutes,
    read_discovered,
    read_model,
    read_selected,
    research_plans,
    revision_unchanged,
    rider_picks,
    track_locator,
    worker_result_paths,
)
from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.correction_reach import reach, request_reach
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import MergedCandidates, WorkerResult
from gpx_to_trip.models.stages import (
    AskedSplits,
    StageAdjustment,
    StageArea,
    StageProposal,
    StageSelection,
    StageVariant,
    StopFit,
)
from gpx_to_trip.models.stop_candidates import StopCandidate, StopCandidates
from gpx_to_trip.replan import changes_from_plan
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.stage_outline import outline_summary
from gpx_to_trip.stage_readings import spare_time
from gpx_to_trip.stop_fit import price_stops
from gpx_to_trip.types.correction import Reached
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.variants import (
    break_at,
    break_reach,
    candidate_notes,
    check_buffer,
    check_overnight,
    check_selection,
    day_rows,
    proposal_pacing,
    propose,
    research_not_merged,
    research_pick_readings,
    track_unreadable,
    unapplied,
    variant_readings,
    variant_summary,
)

__all__ = ["add_subcommands"]

COMMAND = "propose-stages"


SELECT = "select-variant"
ADJUST = "adjust-variant"
QUERY_BREAK = "query-break"
FIT_STOPS = "fit-stops"


def _add_propose_stages(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        COMMAND,
        "Propose stage variants for the whole route from the request, the pass and the route table.",
        reads=(
            "the request, the route bins (--bins), their pass (--places), the stop candidates "
            "(--candidates)"
        ),
        writes="stages/stages-v<N>.json",
        decisions="D-39, D-57, D-58, D-65, D-68, D-74, D-75, D-84–D-86, D-88–D-90",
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
    parser.add_argument(
        "--splits",
        default=None,
        help=(
            "The agent's draft of the splits the rider weighs and has not pinned, up to "
            "three: per split a day count and the nights the rider named, by place (their "
            "word, resolved to the area holding it, else the nearest) or by area_id, the rest "
            "the starting rule's, the rider's pins held. Each is weighed as an outline line "
            "in asked_splits (D-104). See schema --model asked-splits --example."
        ),
    )
    parser.add_argument(
        "--buffer-minutes",
        type=float,
        default=None,
        help=(
            "The buffer a day carries, in minutes, where the rider states none, for the "
            "trip or for that day: passed only for a reason of the planner's own, said with "
            "it (procedure §6). Recorded in the proposal's pacing as the call's own setting; "
            f"omitted, the project's default applies, {DEFAULT_BUFFER_H * 60:g} min. A day "
            "stating its own (day_terms.<day>.limits.buffer_minutes) keeps it; refused where "
            "the trip states one (limits.buffer_minutes) or every day of a stated count does "
            "(D-74, D-105)."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_propose_stages)


def _read_json(read: DocumentRead, code: str, what: str) -> Any:
    try:
        return json.loads(read.path.read_text(encoding="utf-8"))  # type: ignore[union-attr]
    except (OSError, ValueError) as exc:
        raise Refusal(code, f"Could not read {what} {read.path}: {exc}") from exc


def _relative(read: DocumentRead) -> str | None:
    return None if read.row is None else str(read.row.get("path"))


def _handle_propose_stages(args: argparse.Namespace) -> Result:
    check_buffer(args.buffer_minutes)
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

    inputs = _read_propose_inputs(run, args)
    request = inputs.request
    check_buffer(args.buffer_minutes, request)
    locate = track_locator(request)
    proposed = propose(
        request,
        inputs.table.get("bins") or [],
        inputs.discovered,
        inputs.candidates,
        pins=inputs.pins,
        asked=(
            read_model(
                Path(args.splits), AskedSplits, "splits_unreadable", f"the splits {args.splits}"
            )
            if args.splits
            else None
        ),
        buffer_minutes=args.buffer_minutes,
        locate=locate,
        bins_path=str(inputs.bins_read.path),
    )
    issues = [*proposed.issues, *inputs.notes, *containment]
    if locate is None:
        issues.append(track_unreadable(request.track))
    variants, plan_issues = _compared_with_plan(run, proposed, inputs.candidates)
    issues.extend(plan_issues)
    derived_from = [
        path
        for path in (
            _relative(inputs.request_read),
            _relative(inputs.places_read),
            _relative(inputs.bins_read),
            _relative(inputs.candidates_read),
        )
        if path
    ]
    parameters = call_parameters(
        args, "request", "bins", "places", "candidates", "splits", "buffer_minutes"
    )
    # What the rider's change reached, against the previous proposal (D-103):
    # read before this one is written, while that one is still the newest.
    reached = _proposal_reach(
        run,
        _relative(inputs.request_read),
        proposed.areas,
        [*inputs.candidates, *inputs.pins],
        variants,
        _other_inputs(run, derived_from, parameters),
    )
    issues.extend(reached.issues() if reached else [])

    proposal = _proposal(inputs, proposed, variants)
    written = run.write_revision(
        "stages",
        proposal.model_dump(mode="json"),
        directory="stages",
        parameters=parameters,
        derived_from=derived_from,
    )
    return Result.from_issues(
        COMMAND,
        _proposed_message(proposal, written),
        {
            **_proposed_data(inputs, proposed, variants, written),
            "reach": reached.to_dict() if reached else None,
        },
        [*issues, *revision_unchanged(written)],
    )


@dataclass(frozen=True)
class _ProposeInputs:
    """What the run holds that a proposal is made from, and each document's read."""

    request: TripRequest
    request_read: DocumentRead
    table: Any
    bins_read: DocumentRead
    discovered: Discovered
    places_read: DocumentRead
    candidates_read: DocumentRead
    candidates: list
    pins: list
    notes: list[Issue]


def _read_propose_inputs(run: Run, args: argparse.Namespace) -> _ProposeInputs:
    request_read = document_read(run, "request-record", args.request)
    if request_read.path is None:
        raise Refusal(
            "request_missing",
            "This run holds no request record, so there are no limits to stage against. "
            "Run save-request first.",
        )
    record = _read_json(request_read, "request_unreadable", "the request record")
    request = RequestRecord.model_validate(record).request

    bins_read = document_read(run, "route-bins", args.bins)
    if bins_read.path is None:
        raise Refusal(
            "route_bins_missing",
            "This run holds no route-bins table. Run find-places-along-route first; a stage "
            "cannot end where nothing was searched.",
        )
    table = _read_json(bins_read, "route_bins_unreadable", "the route-bins table")

    places_read = _places_for(run, args.places, bins_read)
    if places_read.path is None:
        raise Refusal(
            "places_unreadable",
            "No discovery pass was found for the route-bins table. Name one with --places.",
        )
    try:
        discovered = read_discovered(run, places_read.path)
    except (OSError, ValueError, KeyError) as exc:
        raise Refusal("places_unreadable", f"Could not read {places_read.path}: {exc}") from exc
    check_overnight(request, discovered, str(places_read.path))

    candidates_read = document_read(run, "stop-candidates", args.candidates)
    candidates, pins, notes = _candidates(candidates_read, request_read, request)
    return _ProposeInputs(
        request,
        request_read,
        table,
        bins_read,
        discovered,
        places_read,
        candidates_read,
        candidates,
        pins,
        notes,
    )


def _compared_with_plan(
    run: Run, proposed: Any, candidates: list
) -> tuple[list[StageVariant], list[Issue]]:
    """The variants against the plan the rider last saw, where there is one, and what that found."""
    # What each variant moved, shrank or took away is in its days' issues
    # before a selection (D-89).
    variants = proposed.variants
    plan_read = document_read(run, "plan")
    if plan_read.path is None:
        return variants, []
    try:
        saved = Plan.model_validate_json(plan_read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return variants, [
            Issue(
                code="plan_unreadable",
                severity="warning",
                message=(
                    f"The last saved plan {_relative(plan_read)} could not be read, so no "
                    f"variant is compared with it: {str(exc).splitlines()[0]}"
                ),
                detail={"plan": _relative(plan_read)},
            )
        ]
    lines = {c.candidate_id for c in candidates}
    return [
        changes_from_plan(saved, v, proposed.view, proposed.pacing, lines) for v in variants
    ], []


def _proposal_reach(
    run: Run,
    request_path: str | None,
    areas: Sequence[StageArea],
    candidates: Sequence[StopCandidate],
    variants: Sequence[StageVariant],
    other_inputs: list[str],
) -> Reached | None:
    """The reach of the proposal about to be written, against the run's newest one.

    Called before the new proposal is written, so the newest is the previous
    one. ``request_path`` is the request record the new proposal answers,
    ``areas`` its overnight areas, and ``candidates`` the stops and pins it
    reads. The previous request is the one the previous proposal names, and
    its candidates are those it was derived from. The days are compared on
    the variant the run last selected, where both proposals hold it, else on
    the first variant both hold. None where the run holds no previous
    proposal, or either request cannot be read. ``other_inputs`` are the
    inputs besides the request that differ from the previous proposal's.
    """
    read = document_read(run, "stages")
    if read.path is None or read.row is None or request_path is None:
        return None
    try:
        previous = StageProposal.model_validate_json(read.path.read_text(encoding="utf-8"))
        records = [
            RequestRecord.model_validate_json((run.path / path).read_text(encoding="utf-8"))
            for path in (previous.request_record, request_path)
        ]
    except (OSError, ValueError):
        return None
    variant_id = _compared_variant(run, previous.variants, variants)
    old_days = next((v.days for v in previous.variants if v.variant_id == variant_id), None)
    new_days = next((v.days for v in variants if v.variant_id == variant_id), None)
    changes = request_reach(
        records[0],
        records[1],
        new_days or old_days or [],
        areas,
        candidates,
        _candidates_of(run, read.row),
    )
    return reach(
        str(read.row["path"]),
        previous.request_record,
        request_path,
        changes,
        old_days,
        new_days,
        variant_id,
        other_inputs,
    )


def _other_inputs(run: Run, derived_from: list[str], parameters: dict[str, Any]) -> list[str]:
    """The inputs besides the request that differ from the newest proposal's: a day's change explained.

    The documents it was derived from, the request record aside, and the
    settings a call gives (the buffer, the splits asked).
    """
    row = run.latest_document("stages")
    if row is None:
        return []
    records = {r.get("path") for r in run.documents("request-record")}
    before = [p for p in row.get("derived_from") or [] if p not in records]
    now = [p for p in derived_from if p not in records]
    changed = sorted(set(before) ^ set(now))
    held = row.get("parameters") or {}
    changed += [key for key in ("buffer_minutes", "splits") if held.get(key) != parameters.get(key)]
    return changed


def _compared_variant(
    run: Run, previous: Sequence[StageVariant], current: Sequence[StageVariant]
) -> str | None:
    both = [v.variant_id for v in current if any(p.variant_id == v.variant_id for p in previous)]
    row = run.latest_document("selection")
    if row is not None:
        try:
            chosen = json.loads((run.path / row["path"]).read_text(encoding="utf-8"))["variant_id"]
        except (OSError, ValueError, KeyError):
            chosen = None
        if chosen in both:
            return chosen
    return both[0] if both else None


def _candidates_of(run: Run, row: dict[str, Any]) -> list[StopCandidate]:
    """The stops and pins the proposal of ``row`` was derived from; none where it names none."""
    named = {r.get("path") for r in run.documents("stop-candidates")}
    for path in row.get("derived_from") or []:
        if path in named:
            try:
                document = StopCandidates.model_validate_json(
                    (run.path / path).read_text(encoding="utf-8")
                )
            except (OSError, ValueError):
                return []
            return [*document.stops, *document.day_ends]
    return []


def _proposal(inputs: _ProposeInputs, proposed: Any, variants: list[StageVariant]) -> StageProposal:
    return StageProposal(
        request_record=_relative(inputs.request_read) or str(inputs.request_read.path),
        places=_relative(inputs.places_read) or str(inputs.places_read.path),
        route_bins=_relative(inputs.bins_read) or str(inputs.bins_read.path),
        pacing=proposed.pacing.assumptions(),
        day_counts=proposed.counts,
        counts_ruled_out=proposed.ruled_out,
        areas=proposed.areas,
        outline=proposed.outline,
        asked_splits=proposed.asked,
        view=[bin_.to_dict() for bin_ in proposed.view],
        windows=proposed.windows,
        variants=variants,
    )


def _proposed_message(proposal: StageProposal, written: Document) -> str:
    compliant = sum(1 for v in proposal.variants if v.meets_hard_limits is True)
    return (
        f"Proposed {len(proposal.variants)} variant(s) over "
        f"{', '.join(map(str, proposal.day_counts))} day(s) "
        f"from {len(proposal.areas)} overnight area(s); {compliant} meet every hard limit. "
        f"{written.stated}."
    )


def _proposed_data(
    inputs: _ProposeInputs, proposed: Any, variants: list[StageVariant], written: Document
) -> dict[str, Any]:
    return {
        "path": str(written.path),
        "version": written.number,
        "request_record": inputs.request_read.to_dict(),
        "route_bins": inputs.bins_read.to_dict(),
        "places_read": inputs.places_read.to_dict(),
        "stop_candidates": inputs.candidates_read.to_dict(),
        "pacing": proposed.pacing.assumptions(),
        "day_counts": proposed.counts,
        "counts_ruled_out": [r.model_dump() for r in proposed.ruled_out],
        # The split to pin before any day is filled (D-103, D-104): each
        # count's starting split and each night's other areas.
        **outline_summary(proposed.outline, proposed.areas, proposed.asked),
        # A summary per variant with its days as compact rows; every other
        # figure is in the document, which is sized for the next step rather
        # than for a model's context (D-02d).
        "variants": [
            variant_summary(v, inputs.request, proposed.pacing, inputs.discovered) for v in variants
        ],
    }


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
    read: DocumentRead, request_read: DocumentRead, request: TripRequest
) -> tuple[list, list, list[Issue]]:
    """The stops and the pins §3.1 resolved, and what is wrong with reading them here."""
    if read.path is None:
        return [], [], candidate_notes(None, request, _relative(request_read))
    document = read_model(read.path, StopCandidates, "stop_candidates_unreadable", str(read.path))
    return (
        document.stops,
        document.day_ends,
        candidate_notes(document, request, _relative(request_read)),
    )


def _add_select_variant(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        SELECT,
        "Record the stage variant planning continues with, from the agent's draft.",
        reads="the agent's stage-selection, the newest proposal",
        writes="stages/selection-v<N>.json",
        decisions="D-57, D-59",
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
    selection = read_model(
        Path(args.selection), StageSelection, "selection_invalid", "the selection draft"
    )

    stages_read = document_read(run, "stages")
    if stages_read.path is None or stages_read.row is None:
        return Result.input_error(
            SELECT,
            "stages_missing",
            "This run holds no stage proposal to choose from. Run propose-stages first.",
        )
    proposal = read_model(
        stages_read.path, StageProposal, "stages_unreadable", str(stages_read.path)
    )
    stages_relative = str(stages_read.row["path"])
    newest_request = run.latest_document("request-record")
    chosen, issues = check_selection(
        proposal,
        selection,
        stages_relative,
        str(newest_request.get("path")) if newest_request is not None else None,
    )

    written = run.write_revision(
        "selection",
        # The rider's words only where a split over a hard limit is kept (D-57).
        selection.model_dump(mode="json", exclude_none=True),
        directory="stages",
        parameters=call_parameters(args, "selection"),
        derived_from=[stages_relative],
    )
    message = (
        f"Selected {selection.variant_id} from {stages_relative}, "
        f"{chosen.day_count} day(s). {written.stated}."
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
    return Result.from_issues(SELECT, message, data, [*issues, *revision_unchanged(written)])


def _add_adjust_variant(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        ADJUST,
        "Apply §6's adjustments to the selected variant: a place declined, a break settled.",
        reads="the agent's stage-adjustment, the selection, the newest merged research",
        writes="stages/adjustment-v<N>.json",
        decisions="D-39, D-60, D-68, D-75, D-89",
    )
    parser.add_argument(
        "adjustment",
        help=(
            "The agent's draft: every adjustment to the selected variant, the whole set "
            "each time. See `schema --model stage-adjustment`."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_adjust_variant)


def _research_unmerged(
    run: Run, research_path: Path | None, variant: StageVariant, draft: StageAdjustment
) -> Issue | None:
    """The refusal where the adjustment would read research not merged for it (D-71, D-109).

    A saved result the newest merge does not join refuses any adjustment; a
    plan still being answered refuses only a day the draft adjusts. An
    unreadable merge or result is left to the reads that follow, which refuse
    it by name.
    """
    try:
        merged = (
            MergedCandidates.model_validate_json(research_path.read_text(encoding="utf-8"))
            if research_path is not None
            else None
        )
        results = {
            path.name: WorkerResult.model_validate_json(path.read_text(encoding="utf-8"))
            for path in worker_result_paths(run)
        }
    except (OSError, ValueError):
        return None
    adjusted_days = {
        day.day
        for adjustment in draft.adjustments
        for day in variant.days
        if any(stop.break_id == adjustment.break_id for stop in day.stops)
    }
    return research_not_merged(
        research_merge.results_not_merged(results, merged),
        research_merge.open_plans(list(results.values()), research_plans(run)),
        adjusted_days,
        str(research_path) if research_path is not None else None,
    )


def _handle_adjust_variant(args: argparse.Namespace) -> Result:
    """Recompute the run's selected variant with the draft's adjustments, and save it.

    Everything is read from what the selection names: its proposal, and through
    the proposal the request, the pass and the candidates the variant was built
    from, so the adjusted days are the proposed days with only the adjustments
    differing. The run's newest research merge weighs the candidates (D-87).
    """
    run = open_run(args.run)
    draft = read_model(
        Path(args.adjustment), StageAdjustment, "adjustment_invalid", "the adjustment draft"
    )
    selected = read_selected(run)
    selection_read, proposal, request = (
        selected.selection_read,
        selected.proposal,
        selected.request,
    )
    discovered, variant = selected.discovered, selected.variant

    research_path = document_read(run, MERGED_CANDIDATES).path
    unmerged = _research_unmerged(run, research_path, variant, draft)
    if unmerged is not None:
        return Result.from_issues(
            ADJUST,
            "Refused to adjust: research it would read is not merged.",
            None,
            [unmerged],
        )
    adjusted, issues = apply_adjustments(run, selected, draft.adjustments, research_path)
    if adjusted is None:
        raise unapplied(issues)
    pacing = proposal_pacing(proposal, request)

    research_relative = (
        research_path.relative_to(run.path).as_posix()
        if research_path is not None and research_path.is_relative_to(run.path)
        else None
    )
    written = run.write_revision(
        "adjustment",
        StageAdjustment(adjustments=draft.adjustments).model_dump(mode="json"),
        directory="stages",
        parameters=call_parameters(args, "adjustment"),
        derived_from=[str(selection_read.row["path"]), *filter(None, [research_relative])],
    )
    message = (
        f"Applied {len(draft.adjustments)} adjustment(s) to {variant.variant_id}. {written.stated}."
    )
    data = {
        "path": str(written.path),
        "version": written.number,
        "variant_id": variant.variant_id,
        "selection": selection_read.to_dict(),
        "request_record": proposal.request_record,
        "research": research_relative,
        "adjustments": len(draft.adjustments),
        "meets_hard_limits": adjusted.meets_hard_limits,
        "readings": variant_readings(
            adjusted, request, pacing, discovered, pick_minutes(run, research_path)
        ),
        "spare_time": spare_time(adjusted, request),
        "days": day_rows(adjusted),
    }
    return Result.from_issues(
        ADJUST,
        message,
        data,
        [*issues, *_request_issues(run, proposal.request_record), *revision_unchanged(written)],
    )


def _add_query_break(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_BREAK,
        "List the places one break of the selected variant could take, with cost, weight and hours.",
        reads="the newest adjustment of the selection, or the selection; its pass",
        writes="nothing",
        decisions="D-40, D-60, D-86, D-87",
    )
    parser.add_argument(
        "--break",
        dest="break_id",
        required=True,
        help="The break's break_id, as the stage responses' days rows give it (d1-meal-2.00h).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_break)


def _handle_query_break(args: argparse.Namespace) -> Result:
    """The candidates in reach of one break, read off the selected variant (D-60, D-02c).

    The break is read from the run's newest adjustment of the selection, or the
    selected variant itself where nothing adjusted it yet, so a moved break is
    asked about where it now stands. Nothing is written: which place the break
    takes is the adjust step's, through ``adjust-variant``.
    """
    run = open_run(args.run)
    selected = read_selected(run)
    variant, adjustment = current_variant(run, selected)
    source = adjustment or str(selected.selection_read.row["path"])
    day, stop, kind, at_km, placement = break_at(variant, args.break_id)
    researched = _researched(run)
    # The places the rider picked for research weigh as their interest (D-67).
    held = [*(placement.get("priority") or ()), *rider_picks(run)]
    placement = {**placement, "priority": list(dict.fromkeys(held))}
    arrival = stop.arrival if stop is not None else None
    found = break_reach(
        selected.discovered,
        day,
        stop,
        kind,
        at_km,
        placement,
        researched,
        args.break_id,
        LocalFacts(selected.request),
    )
    reach, taken, minutes, speed, window, categories = (
        found.reach,
        found.taken,
        found.minutes,
        found.speed_kmh,
        found.window,
        found.categories,
    )
    listed = reach[:MAX_REPORTED_ITEMS]
    message = (
        f"{len(reach)} place(s) in the window around break {args.break_id} "
        f"({kind}, km {at_km:.2f})"
        + (f", the best {len(listed)} listed" if len(listed) < len(reach) else "")
        + (f"; it takes {stop.name} now" if stop is not None else "")
        + "."
    )
    data = {
        "variant_id": variant.variant_id,
        "read_from": source,
        "day": day.day,
        "break_id": args.break_id,
        "kind": kind,
        "at_km": at_km,
        "arrival": arrival,
        "categories": categories,
        "window_km": [round(window[0], 3), round(window[1], 3)],
        "detour_speed_kmh": speed,
        "duration_min": minutes,
        "current": stop.name if stop is not None else None,
        "in_reach": len(reach),
        "listed": len(listed),
        "places": [_in_reach_row(entry, taken, minutes) for entry in listed],
    }
    return Result.from_issues(QUERY_BREAK, message, data, [])


def _researched(run: Run) -> set[tuple[str, int]]:
    """The OSM references the run's newest research merge settled something about (D-87)."""
    path = document_read(run, MERGED_CANDIDATES).path
    if path is None:
        return set()
    try:
        merged = MergedCandidates.model_validate_json(path.read_text(encoding="utf-8"))
        return set(research_merge.researched(merged).source_ids)
    except (OSError, ValueError) as exc:
        raise Refusal(
            "research_unreadable", f"Could not read the run's research from {path}: {exc}."
        ) from exc


def _in_reach_row(
    entry: Any, taken: tuple[str | None, float] | None, minutes: float
) -> dict[str, Any]:
    place = entry.place
    return {
        "name": place.name,
        "category": place.category,
        "osm_type": place.osm_type,
        "osm_id": place.osm_id,
        "at_km": place.at_km,
        "offset_m": place.offset_m,
        "detour_min": round(entry.detour_min, 1),
        # Whether a rule break would settle here on its own (D-86).
        "within_stop_time": entry.detour_min <= minutes + 1e-9,
        "weight": entry.weight.to_dict(),
        "hours": entry.hours.reading,
        "opening_hours": place.tags.get("opening_hours"),
        "current": (place.name, round(place.at_km, 3)) == taken,
    }


def _add_fit_stops(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        FIT_STOPS,
        "Price the stops the agent means to propose for a day: each stop's minutes and "
        "detour, the total, and how they fit the day's room and the rider's figure.",
        reads=(
            "the agent's draft (schema --model stop-fit --example); the newest adjustment of "
            "the selection, or the selection; its pass"
        ),
        writes="nothing",
        decisions="D-68, D-86",
    )
    parser.add_argument(
        "draft",
        help=(
            "The day, the minutes the rider agreed where they gave a figure, and the stops in "
            "the order proposed, each a place of the pass or a kilometre. See `schema --model "
            "stop-fit --example`."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_fit_stops)


def _handle_fit_stops(args: argparse.Namespace) -> Result:
    """The draft's stops priced against the selected variant's day (D-68).

    Read-only. The day is the selection's as its newest adjustment leaves it,
    its room recomputed from it as ``adjust-variant`` reports it, and each
    detour at the proposal's detour speed, so the figures are the ones the
    plan will hold.
    """
    run = open_run(args.run)
    draft = read_model(Path(args.draft), StopFit, "fit_draft_invalid", "the fit-stops draft")
    selected = read_selected(run)
    variant, adjustment = current_variant(run, selected)
    day = next((d for d in variant.days if d.day == draft.day), None)
    if day is None:
        raise Refusal(
            "fit_stop_day_unknown",
            f"The selected variant {variant.variant_id} has no day {draft.day}.",
            detail={"day": draft.day, "days": [d.day for d in variant.days]},
        )
    room = next((e for e in spare_time(variant, selected.request) if e["day"] == day.day), None)
    pacing = proposal_pacing(selected.proposal, selected.request)
    speed = pacing.speed.detour_speed_kmh
    # A set-aside place is priced too: a stop line naming one asks for it, and
    # resolve-stops places it there (D-84).
    pricing = price_stops(draft, day, selected.discovered.named, speed, room)
    data = {
        "variant_id": variant.variant_id,
        "read_from": adjustment or str(selected.selection_read.row["path"]),
        "request_record": selected.proposal.request_record,
        **pricing.to_dict(),
        # The message that carries the fill proposal also carries the places the
        # rider picked for research that no stop of the day takes (D-67).
        "readings": [
            r
            for r in research_pick_readings(
                variant,
                pacing,
                selected.discovered,
                pick_minutes(run, document_read(run, MERGED_CANDIDATES).path),
            )
            if r["day"] == day.day
        ],
    }
    fits = pricing.fit_count
    message = (
        f"Day {day.day}: {len(pricing.stops)} stop(s), {data['minutes']:g} min and "
        f"{data['detour_min']:g} min of detours, {data['total_min']:g} min in all"
        + (
            f"; {data['over_agreed_min']:+g} min against the agreed {draft.agreed_minutes:g}"
            if draft.agreed_minutes is not None
            else ""
        )
        + (
            ""
            if fits is None or pricing.room_minutes is None
            else f"; none fit: the day has no room ({pricing.room_minutes:g} min)"
            if pricing.room_minutes <= 0
            else f"; {fits} of them fit the {pricing.room_minutes:g} min of room"
        )
        + "."
    )
    issues = [*_request_issues(run, selected.proposal.request_record)]
    if room is None or room.get("outcome") == "no_deadline":
        issues.append(
            Issue(
                code="fit_room_unknown",
                severity="info",
                message=(
                    f"Day {day.day} has no deadline: the rider stated no finish or duration "
                    "for it, so its room is unknown, not zero. Ask for the day's time frame "
                    "(D-105); what fits is not counted."
                ),
                detail={"day": day.day},
            )
        )
    return Result.from_issues(FIT_STOPS, message, data, issues)


def _request_issues(run: Run, answered: str) -> list[Issue]:
    """Where the run holds a request newer than the one ``answered``, the figures read the older.

    The spare time and the room are read from the proposal's request (D-68):
    an agreement saved since is not in them until propose-stages runs again.
    """
    newest = run.latest_document("request-record")
    newest_path = str(newest.get("path")) if newest is not None else None
    if newest_path is None or newest_path == answered:
        return []
    return [
        Issue(
            code="stages_stale",
            severity="warning",
            message=(
                f"The proposal answers {answered}, and the run's newest request is "
                f"{newest_path}: the spare time and limits here are {answered}'s. Run "
                "propose-stages against the newest before relying on them."
            ),
            detail={"stages_request": answered, "request": newest_path},
        )
    ]


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_propose_stages(subparsers)
    _add_select_variant(subparsers)
    _add_adjust_variant(subparsers)
    _add_query_break(subparsers)
    _add_fit_stops(subparsers)
