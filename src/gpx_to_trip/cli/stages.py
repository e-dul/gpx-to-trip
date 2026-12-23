"""The subcommands that propose stage variants for the whole route and record the one chosen (procedure §4)."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import (
    call_parameters,
    outside_run_issues,
    read_discovered,
    read_model,
    revision_unchanged,
    track_locator,
)
from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H
from gpx_to_trip.correction_reach import inputs_changed, proposal_reach
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.stages import (
    AskedSplits,
    StageArea,
    StageProposal,
    StageSelection,
    StageVariant,
)
from gpx_to_trip.models.stop_candidates import StopCandidate, StopCandidates
from gpx_to_trip.replan import changes_from_plan
from gpx_to_trip.report.content import stage_day_contents
from gpx_to_trip.report.day_view import day_view
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.stage.outline import outline_summary
from gpx_to_trip.stage.selected import (
    check_selection,
)
from gpx_to_trip.types.correction import Reached
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.variants import (
    candidate_notes,
    check_buffer,
    check_overnight,
    proposal_pacing,
    propose,
    track_unreadable,
    variant_summary,
)

__all__ = ["add_subcommands"]

COMMAND = "propose-stages"


SELECT = "select-variant"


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
    one; the previous request is the one it names. None where the run holds no
    previous proposal, or either request cannot be read.
    """
    read = document_read(run, "stages")
    if read.path is None or read.row is None or request_path is None:
        return None
    try:
        previous = StageProposal.model_validate_json(read.path.read_text(encoding="utf-8"))
        before, after = (
            RequestRecord.model_validate_json((run.path / path).read_text(encoding="utf-8"))
            for path in (previous.request_record, request_path)
        )
    except (OSError, ValueError):
        return None
    return proposal_reach(
        str(read.row["path"]),
        previous,
        request_path,
        (before, after),
        areas,
        candidates,
        _candidates_of(run, read.row),
        variants,
        _selected_variant(run),
        other_inputs,
    )


def _other_inputs(run: Run, derived_from: list[str], parameters: dict[str, Any]) -> list[str]:
    row = run.latest_document("stages")
    if row is None:
        return []
    records = {r.get("path") for r in run.documents("request-record")}
    return inputs_changed(row, records, derived_from, parameters)


def _selected_variant(run: Run) -> str | None:
    """The variant the run's newest selection names; None where none reads."""
    row = run.latest_document("selection")
    if row is None:
        return None
    try:
        return json.loads((run.path / row["path"]).read_text(encoding="utf-8"))["variant_id"]
    except (OSError, ValueError, KeyError):
        return None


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
        # Each chosen day as the chat shows it and the report will: quoted as is.
        "day_view": _selected_view(run, proposal, chosen),
    }
    return Result.from_issues(SELECT, message, data, [*issues, *revision_unchanged(written)])


def _selected_view(run: Run, proposal: StageProposal, chosen: StageVariant) -> str | None:
    """The chosen variant's days as ``report.day_view`` lays them out; None where its request is unreadable."""
    try:
        request = RequestRecord.model_validate_json(
            (run.path / proposal.request_record).read_text(encoding="utf-8")
        ).request
    except (OSError, ValueError):
        return None
    return day_view(stage_day_contents(chosen.days, request), "variant")


QUERY = "query-stages"


def _add_query_stages(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY,
        "Read one variant of a stage proposal whole, or one of its days: its readings, spare "
        "time, clock times, issues and stop rows, which propose-stages' short view leaves out.",
        reads="the newest stage proposal (--version for another), its request and pass",
        writes="nothing",
        decisions="D-02c, D-02e, D-94",
    )
    parser.add_argument(
        "--variant", required=True, help="The variant's id, as propose-stages lists it."
    )
    parser.add_argument(
        "--day", type=int, default=None, help="One day of the variant (default: every day)."
    )
    parser.add_argument(
        "--version",
        type=int,
        default=None,
        help="The proposal stages/stages-v<N>.json to read (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_stages)


def _handle_query_stages(args: argparse.Namespace) -> Result:
    """One variant of a stored proposal as ``propose-stages`` summarises it, or one day (D-94).

    ``propose-stages`` prints a short view, a row per day; this reads the
    proposal back and gives the variant whole -- its readings, its spare time,
    each day's clock times, daylight, issues and stops. With ``--day`` the
    shape is the same, ``variant``, its ``days``, ``readings`` and
    ``spare_time`` cut to that day, so one ``--field`` path reads both calls. The figures are the proposal's,
    read at the pacing it was made at, against the request and the pass it
    names. Nothing is written.
    """
    run = open_run(args.run)
    read, path = _proposal_read(run, args.version)
    proposal = read_model(path, StageProposal, "stages_unreadable", f"the proposal {path}")
    variant = next((v for v in proposal.variants if v.variant_id == args.variant), None)
    if variant is None:
        held = ", ".join(v.variant_id for v in proposal.variants) or "none (no split pinned)"
        raise Refusal(
            "variant_unknown",
            f"{_relative(read)} holds no variant {args.variant!r}; its variants: {held}.",
        )
    request = read_model(
        run.path / proposal.request_record,
        RequestRecord,
        "request_unreadable",
        f"the request {proposal.request_record}",
    ).request
    try:
        discovered = read_discovered(run, run.path / proposal.places)
    except (OSError, ValueError, KeyError) as exc:
        raise Refusal(
            "places_unreadable", f"Could not read the pass {proposal.places}: {exc}"
        ) from exc
    summary = variant_summary(variant, request, proposal_pacing(proposal, request), discovered)
    if args.day is None:
        message = (
            f"Variant {variant.variant_id} of {_relative(read)}: {variant.day_count} day(s), "
            + ("meets" if variant.meets_hard_limits else "breaks")
            + " the hard limits."
        )
    else:
        day = next((row for row in summary["days"] if row["day"] == args.day), None)
        if day is None:
            raise Refusal(
                "variant_day_unknown",
                f"Variant {variant.variant_id} has {variant.day_count} day(s) "
                f"and no day {args.day}.",
            )
        # One shape with or without --day: the variant, its lists cut to the day,
        # so one --field path reads both calls.
        summary = {
            **summary,
            "days": [day],
            "readings": [r for r in summary["readings"] if r.get("day") == args.day],
            "spare_time": [e for e in summary["spare_time"] if e.get("day") == args.day],
        }
        message = (
            f"Day {args.day} of variant {variant.variant_id} ({_relative(read)}): "
            f"km {day['start_km']:g}-{day['end_km']:g}, {len(day['stops'])} stop(s)."
        )
    data: dict[str, Any] = {"stages_read": read.to_dict(), "variant": summary}
    return Result.from_issues(QUERY, message, data, [])


def _proposal_read(run: Run, version: int | None) -> tuple[DocumentRead, Path]:
    """The proposal asked for, the run's newest or the version named, and its path."""
    if version is None:
        read = document_read(run, "stages")
    else:
        row = next((r for r in run.documents("stages") if r.get("number") == version), None)
        if row is None:
            held = ", ".join(str(r.get("number")) for r in run.documents("stages")) or "none"
            raise Refusal(
                "stages_version_unknown",
                f"This run holds no stage proposal v{version}; its versions: {held}.",
            )
        read = document_read(run, "stages", run.path / str(row["path"]))
    if read.path is None:
        raise Refusal(
            "stages_missing", "This run holds no stage proposal. Run propose-stages first."
        )
    return read, read.path


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_propose_stages(subparsers)
    _add_select_variant(subparsers)
    _add_query_stages(subparsers)
