"""The subcommand that takes a rider's answer to a new proposal in one call (`apply-change`, D-122)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.change import COMMAND, apply_change
from gpx_to_trip.steps.reading import read_model
from gpx_to_trip.types.result import Result

__all__ = ["add_subcommands"]


def _add_apply_change(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        COMMAND,
        "Take a rider's answer to a new proposal: save the request, resolve and settle the stops, "
        "propose, repeat the choice, rank, each step only where it is due.",
        reads=(
            "the agent's request-change; what save-request --amend, resolve-stops, settle-stop, "
            "propose-stages, select-variant and rank-candidates read, each the run's newest"
        ),
        writes="what those commands write, each step run its own document",
        decisions="D-42, D-44, D-55, D-59, D-89, D-96, D-122",
    )
    parser.add_argument(
        "change",
        help=(
            "The agent's draft, every part optional: amendment, readings, settled, selection, "
            "rank_days; {} goes on from where a call stopped. See schema --model request-change "
            "--example."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_apply_change)


def _handle_apply_change(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    change = read_model(
        Path(args.change), RequestChange, "change_invalid", f"the change {args.change}"
    )
    return apply_change(run, change, draft=args.change)


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommand on the top-level parser."""
    _add_apply_change(subparsers)
