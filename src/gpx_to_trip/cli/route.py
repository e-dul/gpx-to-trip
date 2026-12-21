"""The subcommands that describe the interface and summarise a track."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Any

from gpx_to_trip.brief import example_result
from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.constants.route import DEFAULT_GAP_THRESHOLD_M, SUMMARY_PROFILE_BINS
from gpx_to_trip.examples import (
    example_asked_splits,
    example_country_facts,
    example_day_judgement,
    example_plan,
    example_report_prose,
    example_request_amendment,
    example_research_plan,
    example_stage_adjustment,
    example_stage_selection,
    example_stop_fit,
    example_stop_readings,
)
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.models import MODELS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.request.draft import example_record
from gpx_to_trip.resolve import stop_lines
from gpx_to_trip.route import inspect_route
from gpx_to_trip.runs import open_run, slug_for_track
from gpx_to_trip.types.result import Issue, Result
from gpx_to_trip.types.route import RouteSummary
from gpx_to_trip.utils.geo import DEFAULT_ASCENT_THRESHOLD_M, DEFAULT_PROFILE_BIN_KM
from gpx_to_trip.utils.output import dumps

__all__ = ["add_subcommands"]

# The models with a worked example, each built from the models and held by a
# test to the command that saves it. An example is the shape a writer copies;
# the schema is for a field the example does not show.
EXAMPLES: dict[str, Callable[[], dict[str, Any]]] = {
    "asked-splits": example_asked_splits,
    "country-facts": example_country_facts,
    "day-judgement": example_day_judgement,
    "plan": example_plan,
    "request-amendment": example_request_amendment,
    "report-prose": example_report_prose,
    "request-record": example_record,
    "research-plan": example_research_plan,
    "stage-adjustment": example_stage_adjustment,
    "stage-selection": example_stage_selection,
    "stop-fit": example_stop_fit,
    "stop-readings": example_stop_readings,
    "worker-result": example_result,
}

# Where an example is not the whole model: the draft a command completes.
EXAMPLE_VALIDITY = {
    "plan": (
        "the draft save-plan takes: it fills the days, the request and the run's sources, "
        "so the draft carries none of them"
    ),
    "stop-readings": (
        "valid against a request holding its lines: each reading names its line by the "
        "candidate_id save-request's stop_lines gives it, never by the line's words"
    ),
}


def _request_stop_lines(example: dict[str, Any]) -> dict[str, Any]:
    """The ids save-request's response gives the example's lines, as it gives them."""
    return {"stop_lines": stop_lines(TripRequest.model_validate(example["request"]))}


# What a command's response adds to the example, shown beside it.
EXAMPLE_RESPONSE = {"request-record": _request_stop_lines}


def _add_schema(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "schema",
        "Print the JSON Schema of one of the models a caller writes or reads.",
        reads="nothing",
        writes="nothing; it takes no --run",
        decisions="D-02, D-92",
    )
    parser.add_argument(
        "--model",
        required=True,
        choices=sorted(MODELS),
        help="Which model to describe.",
    )
    parser.add_argument(
        "--example",
        action="store_true",
        help=(
            "Print a small valid document of the model instead of its schema, built from "
            f"the models: {', '.join(sorted(EXAMPLES))}. Copy its shape, never its "
            "places, which are placeholders."
        ),
    )
    parser.set_defaults(handler=_handle_schema)


def _handle_schema(args: argparse.Namespace) -> Result:
    model = MODELS[args.model]
    if args.example:
        build = EXAMPLES.get(args.model)
        if build is None:
            return Result.input_error(
                "schema",
                "no_example",
                f"{args.model} has no example; read its schema instead. Models with one: "
                f"{', '.join(sorted(EXAMPLES))}.",
                detail={"models_with_example": sorted(EXAMPLES)},
            )
        validity = EXAMPLE_VALIDITY.get(args.model, "valid as it stands")
        example = build()
        response = EXAMPLE_RESPONSE.get(args.model)
        return Result.ok(
            "schema",
            f"An example {model.__name__}, {validity}. Copy its shape, never its "
            "places: they are placeholders."
            + (
                " Beside it, response: part of what save-request answers for it."
                if response
                else ""
            ),
            {
                "model": args.model,
                "class": model.__name__,
                "example": example,
                **({"response": response(example)} if response else {}),
            },
        )
    schema = model.model_json_schema()

    data = {
        "model": args.model,
        "class": model.__name__,
        "schema": schema,
    }
    required = ", ".join(schema.get("required", ())) or "nothing"
    message = (
        f"JSON Schema for {model.__name__}. Required: {required}. "
        "Unknown fields are rejected, so a misspelled field fails rather than being dropped."
    )
    return Result.ok("schema", message, data)


def _add_inspect_route(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "inspect-route",
        "Summarise a GPX track and report input data-quality findings.",
        reads="the GPX track",
        writes="route/profile-<slug>.json with --run or --profile-out",
        decisions="D-02d, D-04, D-09",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--ascent-threshold-m",
        type=float,
        default=DEFAULT_ASCENT_THRESHOLD_M,
        help=(
            "Elevation change below this is treated as noise and not counted as ascent "
            f"(default: {DEFAULT_ASCENT_THRESHOLD_M})."
        ),
    )
    parser.add_argument(
        "--gap-threshold-m",
        type=float,
        default=DEFAULT_GAP_THRESHOLD_M,
        help=(
            "Consecutive points further apart than this are reported as route gaps "
            f"(default: {DEFAULT_GAP_THRESHOLD_M})."
        ),
    )
    parser.add_argument(
        "--bin-km",
        type=float,
        default=DEFAULT_PROFILE_BIN_KM,
        help=(
            "Width of one elevation-profile bin in the saved profile "
            f"(default: {DEFAULT_PROFILE_BIN_KM}). The response always carries a coarser "
            "summary of it."
        ),
    )
    parser.add_argument(
        "--profile-out",
        default=None,
        help=(
            "Where to write the full-resolution elevation profile. Defaults to "
            "route/profile-<track>.json inside the run when --run is given."
        ),
    )
    add_run_option(parser)
    parser.set_defaults(handler=_handle_inspect_route)


def _handle_inspect_route(args: argparse.Namespace) -> Result:
    track = load_track(args.gpx)
    summary = inspect_route(
        track,
        ascent_threshold_m=args.ascent_threshold_m,
        gap_threshold_m=args.gap_threshold_m,
        profile_bin_km=args.bin_km,
    )

    # The findings are the issues; carrying them in data as well would mean
    # maintaining two copies of the same list.
    data = summary.to_dict()
    data.pop("findings")

    issues = list(summary.findings)
    detail, detail_issue = _write_profile(summary, args)
    data["profile"]["detail"] = detail
    if detail_issue is not None:
        issues.append(detail_issue)

    ascent = f"{summary.ascent_m:.0f} m ascent"
    if summary.elevation_coverage < 1.0:
        missing = "partial" if summary.elevation_coverage else "no"
        ascent += f" ({missing} elevation data, considered flat where missing)"
    profile = summary.profile
    shape = f" {profile.ascent_per_km:.0f} m/km" if profile.ascent_per_km is not None else ""
    message = (
        f"{summary.name or 'Route'}: {summary.distance_km:.1f} km, {ascent},"
        f"{shape}, {summary.point_count} points."
    )
    return Result.from_issues("inspect-route", message, data, issues)


def _write_profile(
    summary: RouteSummary,
    args: argparse.Namespace,
) -> tuple[dict[str, Any] | None, Issue | None]:
    """Write the full-resolution profile, and say where it went.

    The response carries a coarse summary of the profile; this is the file the
    next tool reads when it needs every bin (D-02d). ``--profile-out`` wins over
    the run default, so an exploratory call can put it anywhere.

    Returning no file is a reported outcome, not silence: a caller that passed
    neither destination should know that finer data existed and was discarded.
    A destination that cannot be written is a warning on an otherwise usable
    summary, for the same reason a lost run-log entry is (D-06a).
    """
    profile = summary.profile
    document = {
        "source_path": summary.source_path,
        "name": summary.name,
        **profile.to_dict(),
    }
    relative = f"route/profile-{slug_for_track(summary.source_path)}.json"

    try:
        if args.profile_out is not None:
            path = Path(args.profile_out)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dumps(document) + "\n", encoding="utf-8")
        elif args.run is not None:
            path = open_run(args.run).write_json(relative, document)
        else:
            return None, Issue(
                code="profile_detail_not_persisted",
                severity="info",
                message=(
                    f"The response carries {len(profile.coarsen(SUMMARY_PROFILE_BINS).bins)} "
                    f"coarse profile bins; the {len(profile.bins)} measured bins were not "
                    "saved. Pass --run or --profile-out to keep them."
                ),
                detail={"bin_km": profile.bin_km, "bin_count": len(profile.bins)},
            )
    except OSError as exc:
        return None, Issue(
            code="profile_detail_unwritable",
            severity="warning",
            message=f"The route was summarised but the full profile could not be written: {exc}",
            detail={"target": args.profile_out or args.run},
        )

    return {
        "path": str(path),
        "bin_km": profile.bin_km,
        "bin_count": len(profile.bins),
    }, None


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_schema(subparsers)
    _add_inspect_route(subparsers)
