"""The subcommands that match the stops the rider named to a discovery pass (§3.1, D-55): resolve them, save the agent's reading, settle one."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_places_option, add_run_option
from gpx_to_trip.models.stop_candidates import StopCandidates, StopReadings
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.stops import resolve_readings, save_candidates, settle_line
from gpx_to_trip.types.result import Refusal, Result

__all__ = ["add_subcommands"]


def _read_draft(path: str, model: Any) -> Any:
    """The agent's draft, or the refusal that says why it is not one."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refusal("draft_unreadable", f"Could not read {path}: {exc}") from exc
    payload = document.get("data", document) if isinstance(document, dict) else document
    return model.model_validate(payload)


def _add_resolve_stops(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "resolve-stops",
        "Resolve the stops the rider named against a discovery pass, from the agent's readings.",
        reads=(
            "the agent's stop-readings, the request (--request), a pass (--places), the newest"
            " stop candidates, the newest merged candidates (a place's name from its article, "
            "D-41)"
        ),
        writes="stops/stop-candidates-v<N>.json",
        decisions="D-41, D-55, D-72, D-90, D-99",
    )
    parser.add_argument(
        "readings",
        help=(
            "The agent's reading of every mandatory_stops line, and of each locked_decisions "
            "line it read as a stop, each line named by its candidate_id from save-request's "
            "stop_lines. See schema --model stop-readings --example."
        ),
    )
    parser.add_argument(
        "--request",
        default=None,
        help="A request record in the run (default: the run's newest).",
    )
    add_places_option(parser)
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_resolve_stops)


def _add_save_stop_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-stop-candidates",
        "Record the agent's or the rider's choice for stop candidates resolve-stops wrote.",
        reads=(
            "the edited draft, the version it revises (--candidates), the newest merged candidates"
        ),
        writes="stops/stop-candidates-v<N>.json",
        decisions="D-41, D-55",
    )
    parser.add_argument(
        "candidates_draft",
        metavar="draft",
        help=(
            "The stop-candidates version revised, edited: every candidate handed back, "
            "readings unchanged, outcomes as decided. A place is refilled from the pass by "
            "its OSM reference. See schema --model stop-candidates."
        ),
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The candidates version revised (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_save_stop_candidates)


def _add_settle_stop(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "settle-stop",
        "Settle one stop line to a discovered place or a position, revising the stop candidates.",
        reads="the stop candidates (--candidates) and their pass, the newest merged candidates",
        writes="stops/stop-candidates-v<N>.json",
        decisions="D-41, D-55",
    )
    parser.add_argument("candidate_id", help="The candidate resolve-stops assigned to the line.")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument(
        "--place",
        default=None,
        help="A place of the discovery pass, as TYPE/ID (node/123, way/45, relation/6).",
    )
    where.add_argument(
        "--position",
        type=float,
        default=None,
        help="A kilometre along the route, for a line no single place answers.",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="With --place: the category, where the pass holds the object under several.",
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The candidates version revised (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_settle_stop)


def _handle_resolve_stops(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    drafts = _read_draft(args.readings, StopReadings)
    return resolve_readings(
        run, drafts, draft=args.readings, request=args.request, places=args.places
    )


def _handle_save_stop_candidates(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    edited = _read_draft(args.candidates_draft, StopCandidates)
    return save_candidates(run, edited, draft=args.candidates_draft, candidates=args.candidates)


def _handle_settle_stop(args: argparse.Namespace) -> Result:
    return settle_line(
        open_run(args.run),
        args.candidate_id,
        place=args.place,
        position=args.position,
        category=args.category,
        candidates=args.candidates,
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_resolve_stops(subparsers)
    _add_save_stop_candidates(subparsers)
    _add_settle_stop(subparsers)
