"""The subcommands that propose stage variants for the whole route and record the one chosen (procedure §4)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_places_option, add_run_option
from gpx_to_trip.constants.pacing import DEFAULT_BUFFER_H
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.stages import (
    AskedSplits,
    StageProposal,
    StageSelection,
)
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.reading import (
    read_discovered,
    read_model,
    relative_path,
)
from gpx_to_trip.steps.stages import propose_stages, select_variant
from gpx_to_trip.types.result import Refusal, Result
from gpx_to_trip.types.runs import DocumentRead
from gpx_to_trip.variants import (
    proposal_pacing,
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
    add_places_option(parser, default="the pass the route-bins table was built from")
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
            f"{relative_path(read)} holds no variant {args.variant!r}; its variants: {held}.",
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
            f"Variant {variant.variant_id} of {relative_path(read)}: {variant.day_count} day(s), "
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
            f"Day {args.day} of variant {variant.variant_id} ({relative_path(read)}): "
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


def _handle_propose_stages(args: argparse.Namespace) -> Result:
    asked = (
        read_model(Path(args.splits), AskedSplits, "splits_unreadable", f"the splits {args.splits}")
        if args.splits
        else None
    )
    return propose_stages(
        open_run(args.run),
        request=args.request,
        bins=args.bins,
        places=args.places,
        candidates=args.candidates,
        asked=asked,
        splits=args.splits,
        buffer_minutes=args.buffer_minutes,
    )


def _handle_select_variant(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    selection = read_model(
        Path(args.selection), StageSelection, "selection_invalid", "the selection draft"
    )
    return select_variant(run, selection, draft=args.selection)


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_propose_stages(subparsers)
    _add_select_variant(subparsers)
    _add_query_stages(subparsers)
