"""Command line interface for the deterministic tools.

Every subcommand prints one JSON object to stdout, in the shape defined by
:class:`gpx_to_trip.result.Result`: a status, the command, a one-line message,
the command's data, and a list of issues. A caller reads the outcome from the
same place whatever it called, including when the call itself was wrong.

This is the interface an agent harness uses, which keeps the calculation and
validation logic free of any dependency on a harness or model provider.

Exit codes:
    0  status ok or warning
    1  the call could not be carried out: bad arguments, input, or I/O
    3  the checks ran and did not pass

Argparse failures are routed through the same envelope, so a usage error is
reported as JSON with exit 1 rather than as plain text with argparse's own
exit 2. ``--help`` and ``--version`` are the exception: those remain argparse's
own plain-text output, since they describe the tool rather than answer a call.
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import subprocess
import sys
import time as time_module
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, time
from math import ceil
from pathlib import Path
from typing import Any, NoReturn

from pydantic import ValidationError

from . import __version__, places
from .assemble import assemble_day, schedule_payload
from .geo import (
    DEFAULT_ASCENT_THRESHOLD_M,
    DEFAULT_PROFILE_BIN_KM,
    Point,
    cumulative_distances_m,
    decimate_indices,
    elevation_profile,
    elevation_stats,
    path_length_m,
)
from .gpx_io import GpxError, load_track, slice_points, write_gpx
from .models import (
    MODELS,
    DailyLimits,
    DayJudgement,
    NearestCandidate,
    Plan,
    Source,
    StopSearch,
    StopSpan,
    WorkerResult,
)
from .overpass import (
    DEFAULT_ENDPOINT,
    DEFAULT_QUERY_BUDGET,
    Chunk,
    FetchResult,
    OverpassError,
    build_query,
    chunk_track,
    fetch_cached,
    max_vertices_for,
)
from .overpass_cache import FileCache, cache_key
from .places import (
    ALONG_ROUTE_COST_WEIGHT,
    CANDIDATE_WEIGHTS,
    CATEGORIES,
    DEFAULT_DENSITY_CORE_FACTOR,
    DEFAULT_GAP_WARNING_KM,
    DEFAULT_REACH_BUDGET_M,
    OFFSET_COST_WEIGHT,
    VERTEX_SPACING_FRACTION,
    CategoryResult,
    PlaceSurvey,
    dedupe,
    place_from_element,
    route_bins,
    vertex_spacing_for,
    within_radius,
)
from .result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK, Issue, Result
from .route import DEFAULT_GAP_THRESHOLD_M, SUMMARY_PROFILE_BINS, RouteSummary, inspect_route
from .runs import DEFAULT_RUNS_DIR, Run, close_run, create_run, open_run, slug_for_track
from .schedule import (
    DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    Leg,
    RestModel,
    SpeedModel,
    StopPlan,
    criterion_sentence,
    derive_stop_plan,
    evaluate_day,
    riding_h_at_km,
)
from .validate import validate_plan

__all__ = ["EXIT_CHECKS_FAILED", "EXIT_INPUT_ERROR", "EXIT_OK", "main"]


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``gpx-to-trip`` console script."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    command = args.command

    started = time_module.perf_counter()
    try:
        result = args.handler(args)
    except GpxError as exc:
        result = Result.input_error(command, "invalid_gpx", str(exc))
    except ValidationError as exc:
        result = Result.input_error(
            command,
            "invalid_plan",
            f"The plan file does not match the expected structure: {exc}",
        )
    except FileNotFoundError as exc:
        result = Result.input_error(command, "not_found", str(exc))
    except FileExistsError as exc:
        result = Result.input_error(command, "target_exists", str(exc))
    except OSError as exc:
        # Unwritable directories, full disks, read-only filesystems. Without
        # this the process would exit on a traceback and print no JSON at all.
        result = Result.input_error(command, "io_error", str(exc))
    except ValueError as exc:
        result = Result.input_error(command, "invalid_input", str(exc))

    duration_ms = (time_module.perf_counter() - started) * 1000.0
    result = _record_call(args, result, duration_ms)

    _emit(result.to_dict())
    return result.exit_code


def _progress(message: str) -> None:
    """Say what a slow call is waiting on, without touching the response.

    Network calls take tens of seconds each, and a tool that prints nothing
    until it is finished is indistinguishable from one that has hung. This goes
    to stderr so the JSON envelope on stdout stays machine-readable.
    """
    print(f"... {message}", file=sys.stderr, flush=True)


def _record_call(args: argparse.Namespace, result: Result, duration_ms: float) -> Result:
    """Record this call in the run's event log, when the call named a run.

    Every subcommand is logged from here rather than by each handler, so the
    log also covers the calls that failed, which are the ones most worth seeing
    afterwards. Argparse failures are the exception: they are rejected before
    the arguments are parsed, so no run is known. The arguments are recorded as
    given -- paths, spans, and parameters -- never file contents.

    Returns the result to emit. A log that cannot be written, including a
    ``--run`` pointing at something that is not a run, is reported as a warning
    on an otherwise clean call: losing the record silently would make the log
    untrustworthy. It never turns a usable result into a failure.
    """
    run_path = _run_for_logging(args, result)
    if run_path is None:
        return result

    try:
        open_run(run_path).append_event(
            "tool_call",
            command=result.command,
            status=result.status,
            exit_code=result.exit_code,
            duration_ms=round(duration_ms, 1),
            response_bytes=len(json.dumps(result.to_dict(), ensure_ascii=False, default=str)),
            message=result.message,
            issue_codes=[issue.code for issue in result.issues],
            args=_logged_arguments(args),
        )
    except OSError as exc:
        if result.exit_code != EXIT_OK:
            return result
        return Result.from_issues(
            result.command,
            result.message,
            result.data,
            [
                *result.issues,
                Issue(
                    code="run_log_unwritable",
                    severity="warning",
                    message=f"The call succeeded but could not be recorded in the run log: {exc}",
                    detail={"run": str(run_path)},
                ),
            ],
        )

    return result


def _run_for_logging(args: argparse.Namespace, result: Result) -> Path | None:
    """The run directory this call should be logged into, if any.

    ``new-run`` has no run to be given: it logs its own creation into the run
    it just made. Every other subcommand logs only when ``--run`` says where.
    """
    if result.command == "new-run":
        path = (result.data or {}).get("path")
        return Path(path) if path else None

    run = getattr(args, "run", None)
    return Path(run) if run else None


# Arguments that say where to log or how to dispatch, rather than what the
# call did. Recording them would add noise to every event. ``text`` is a note's
# prose, which belongs in notes.md and in the note event, not in both.
_UNLOGGED_ARGUMENTS = frozenset({"command", "handler", "run", "text"})


def _logged_arguments(args: argparse.Namespace) -> dict[str, Any]:
    """The call's arguments, as the event log records them."""
    return {
        name: value
        for name, value in sorted(vars(args).items())
        if name not in _UNLOGGED_ARGUMENTS and value is not None
    }


class _JsonArgumentParser(argparse.ArgumentParser):
    """An argument parser that reports usage errors in the response envelope.

    Argparse writes plain text to stderr and exits 2, which would break the
    promise that every invocation prints one JSON object to stdout.
    """

    def __init__(self, *args: Any, command: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        # The subcommand this parser belongs to, so a usage error names the
        # command the same way a successful call does. Argparse's own ``prog``
        # would say "gpx-to-trip inspect-route" where a result says
        # "inspect-route". The top-level parser has no subcommand and falls
        # back to the program name, since a call naming no valid subcommand
        # has none to report.
        self.command_name = command

    def error(self, message: str) -> NoReturn:
        result = Result.input_error(self.command_name or self.prog, "invalid_arguments", message)
        _emit(result.to_dict())
        raise SystemExit(EXIT_INPUT_ERROR)


def _add_command(subparsers: Any, name: str, help_text: str) -> argparse.ArgumentParser:
    """Add a subcommand whose usage errors report ``name`` as the command."""
    return subparsers.add_parser(name, command=name, help=help_text)


def _add_run_option(parser: argparse.ArgumentParser, required: bool = False) -> None:
    """Add ``--run``, which says where to record the call.

    Optional for the calculation tools: an exploratory call outside a run is
    legitimate and simply goes unrecorded. Required where the run *is* the
    subject of the call.
    """
    parser.add_argument(
        "--run",
        required=required,
        default=None,
        help=(
            "Path to a run directory created by new-run. The call is recorded in the run's "
            "event log" + ("." if required else ", and goes unrecorded when omitted.")
        ),
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = _JsonArgumentParser(
        prog="gpx-to-trip",
        description="Deterministic route, schedule, validation, and export tools.",
    )
    parser.add_argument("--version", action="version", version=f"gpx-to-trip {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    _add_schema(subparsers)
    _add_inspect_route(subparsers)
    _add_find_places(subparsers)
    _add_evaluate_day(subparsers)
    _add_match_stops(subparsers)
    _add_assemble_day(subparsers)
    _add_propose_areas(subparsers)
    _add_save_worker_result(subparsers)
    _add_save_plan(subparsers)
    _add_validate_plan(subparsers)
    _add_export_days(subparsers)
    _add_new_run(subparsers)
    _add_append_note(subparsers)
    _add_close_run(subparsers)

    return parser


def _add_schema(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "schema",
        "Print the JSON Schema of one of the models a caller writes or reads.",
    )
    parser.add_argument(
        "--model",
        required=True,
        choices=sorted(MODELS),
        help="Which model to describe.",
    )
    parser.set_defaults(handler=_handle_schema)


def _handle_schema(args: argparse.Namespace) -> Result:
    model = MODELS[args.model]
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
    parser = _add_command(
        subparsers,
        "inspect-route",
        "Summarise a GPX track and report input data-quality findings.",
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
    _add_run_option(parser)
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
    if data["profile"] is not None:
        detail, detail_issue = _write_profile(summary, args)
        data["profile"]["detail"] = detail
        if detail_issue is not None:
            issues.append(detail_issue)

    ascent = (
        f"{summary.ascent_m:.0f} m ascent"
        if summary.ascent_m is not None
        else "ascent unknown (no elevation data)"
    )
    profile = summary.profile
    shape = (
        f" {profile.ascent_per_km:.0f} m/km"
        if profile is not None and profile.ascent_per_km is not None
        else ""
    )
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
    if profile is None:
        return None, None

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
            path.write_text(
                json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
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


# The discovery pass runs before stage boundaries are chosen, so a boundary can
# be placed where there is somewhere to stay (D-10). It is deliberately cheap:
# positions and names, not opening hours or judgement.
PROFILE_PLACES_BIN_KM = 15.0


def _add_find_places(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "find-places-along-route",
        "Find overnight, resupply, and sightseeing candidates near the track (OpenStreetMap).",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--categories",
        default=",".join(CATEGORIES),
        help=f"Comma-separated categories to search (default: all of {', '.join(CATEGORIES)}).",
    )
    parser.add_argument(
        "--radius",
        action="append",
        default=[],
        metavar="CATEGORY=METRES",
        help="Override one category's search radius. Repeatable.",
    )
    parser.add_argument(
        "--bin-km",
        type=float,
        default=PROFILE_PLACES_BIN_KM,
        help=f"Width of one bin in the per-bin counts (default: {PROFILE_PLACES_BIN_KM}).",
    )
    parser.add_argument(
        "--ascent-threshold-m",
        type=float,
        default=DEFAULT_ASCENT_THRESHOLD_M,
        help=(
            "Elevation change below this is treated as noise in the saved route table "
            f"(default: {DEFAULT_ASCENT_THRESHOLD_M}). Pass the figure the route step "
            "used, or the table's terrain will not match the profile."
        ),
    )
    parser.add_argument(
        "--route-bin-km",
        type=float,
        default=DEFAULT_PROFILE_BIN_KM,
        help=(
            "Width of one bin in the saved route table, which joins the terrain, the "
            f"candidate counts and the accrued stop time (default: {DEFAULT_PROFILE_BIN_KM}). "
            "The response keeps the coarser summary; a cluster is only visible at this "
            "width."
        ),
    )
    parser.add_argument(
        "--gap-warning-km",
        type=float,
        default=DEFAULT_GAP_WARNING_KM,
        help=(
            "A stretch longer than this with nothing found is reported as a warning "
            f"(default: {DEFAULT_GAP_WARNING_KM})."
        ),
    )
    parser.add_argument(
        "--vertex-spacing-m",
        type=float,
        default=None,
        help=(
            "Track points closer together than this are dropped from the query geometry. "
            f"Derived per category as {VERTEX_SPACING_FRACTION} of its search radius when "
            "not given, so a wide search sends fewer vertices than a narrow one. One value "
            "here applies to every category searched."
        ),
    )
    parser.add_argument(
        "--query-budget",
        type=int,
        default=DEFAULT_QUERY_BUDGET,
        help=(
            "Overpass statements per request, one per tag filter per vertex "
            f"(default: {DEFAULT_QUERY_BUDGET}). How much route a request covers is "
            "derived from this and the category's own spacing, so a category with "
            "more filters is split into more chunks over the same track."
        ),
    )
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="Overpass API endpoint.")
    parser.add_argument(
        "--cache-dir",
        default=None,
        help=(
            "Where Overpass responses are cached. Defaults to .cache/overpass beside the "
            "run directories, so repeated and replanned queries are served locally "
            "instead of from a free public service."
        ),
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Query the endpoint for every chunk, and write nothing to the cache.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Ignore any cached answer and replace it with a fresh one.",
    )
    parser.add_argument(
        "--replace-places",
        action="store_true",
        help=(
            "Overwrite the places/ artifacts this run already holds. Without it a run "
            "that has been searched once is refused, because the second answer would "
            "take the place of the record of the first with nothing to show it had "
            "existed (L-09)."
        ),
    )
    # Required here, unlike the calculation tools: every query is a source
    # record the plan needs (R-05), and the run is where evidence is kept.
    _add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_find_places)


def _existing_place_artifacts(run: Run) -> list[str]:
    """The places/ files this run already holds, relative to the run directory.

    Checked before the first query rather than before the first write: a refusal
    that still spent four corridor queries would have cost the caller the
    expensive part of the call to tell them it would not finish it.
    """
    places_dir = run.path / "places"
    if not places_dir.is_dir():
        return []
    return sorted(
        str(path.relative_to(run.path)) for path in places_dir.rglob("*") if path.is_file()
    )


def _handle_find_places(args: argparse.Namespace) -> Result:
    categories = _selected_categories(args)
    track = load_track(args.gpx)
    run = open_run(args.run)

    existing = _existing_place_artifacts(run)
    if existing and not args.replace_places:
        return Result.input_error(
            "find-places-along-route",
            "places_artifacts_exist",
            f"This run already holds {len(existing)} places/ artifact(s) from an earlier "
            "search, which this call would replace in place. Pass --replace-places to "
            "overwrite them deliberately, or search in a new run to keep both answers.",
            detail={"run": str(run.path), "artifacts": existing},
        )

    cache = _places_cache(args, run)
    route_distances_m = cumulative_distances_m(track.points)

    results: list[CategoryResult] = []
    sources: list[Source] = []
    discarded: dict[str, int] = {}
    for name, category in categories.items():
        # Each category is thinned and chunked for its own radius: a four-
        # hundred-metre water search needs the track followed closely, while a
        # four-kilometre overnight search does not, and sending it the close
        # geometry anyway buys nothing and costs the server a great deal.
        spacing_m = args.vertex_spacing_m or vertex_spacing_for(category.radius_m)
        kept = decimate_indices(track.points, min_spacing_m=spacing_m)
        # Each chunk reports where it is on the route, not how long the thinned
        # geometry it sent was: those differ by several kilometres, and by a
        # different amount per category, so the span is read from the original
        # track's distances.
        chunks = chunk_track(
            [track.points[index] for index in kept],
            max_vertices=max_vertices_for(category, args.query_budget),
            positions_m=[route_distances_m[index] for index in kept],
        )
        places = []
        failure: str | None = None
        for chunk in chunks:
            query = build_query(category, chunk.line)
            run.write_text(f"places/query-{name}-{chunk.index}.overpassql", query)
            _progress(
                f"{name}: querying km {chunk.from_km:.0f}-{chunk.to_km:.0f} "
                f"({chunk.index}/{len(chunks)}), {len(chunk.line)} points "
                f"within {category.radius_m:.0f} m"
            )
            started = time_module.perf_counter()
            try:
                answer = fetch_cached(
                    args.endpoint,
                    query,
                    cache=cache,
                    refresh=args.refresh,
                    meta={
                        "category": name,
                        "chunk": chunk.index,
                        "from_km": round(chunk.from_km, 3),
                        "to_km": round(chunk.to_km, 3),
                        "gpx": args.gpx,
                    },
                )
            except OverpassError as exc:
                # The whole category is given up on: a category answered for
                # part of the route would report gaps that are artefacts of the
                # missing chunk rather than of the route.
                elapsed = time_module.perf_counter() - started
                _progress(f"{name}: failed after {elapsed:.0f}s: {exc}")
                _log_query(run, args, name, category, chunk, query, elapsed, error=str(exc))
                failure = str(exc)
                break
            elapsed = time_module.perf_counter() - started
            _progress(
                f"{name}: {answer.elements} elements in {elapsed:.0f}s"
                + (f" (cached {_age_phrase(answer)})" if answer.cached else "")
            )
            _log_query(run, args, name, category, chunk, query, elapsed, answer=answer)
            run.write_text(f"places/raw-{name}-{chunk.index}.json", answer.body)
            sources.append(_overpass_source(args, name, chunk.index, answer))
            places.extend(
                place
                for element in answer.parsed["elements"]
                if (place := place_from_element(element, name, category.tags, track.points))
                is not None
            )

        inside, outside = within_radius(places, category.radius_m, spacing_m)
        if outside:
            discarded[name] = len(outside)

        results.append(
            CategoryResult(
                name=name,
                radius_m=category.radius_m,
                places=None if failure else dedupe(inside),
                error=failure,
                vertex_spacing_m=spacing_m,
            )
        )

    if all(result.places is None for result in results):
        return Result.input_error(
            "find-places-along-route",
            "overpass_unreachable",
            "No category could be retrieved, so nothing is known about places along this "
            f"route: {results[0].error}",
            detail={"endpoint": args.endpoint},
        )

    survey = PlaceSurvey(
        length_km=path_length_m(track.points) / 1000.0,
        bin_km=args.bin_km,
        endpoint=args.endpoint,
        results=results,
        gap_warning_km=args.gap_warning_km,
    )

    detail_path = run.write_json("places/places.json", survey.detail_dict())
    run.write_json(
        "places/sources.json",
        [source.model_dump(mode="json") for source in sources],
    )
    data = survey.to_dict()
    data["detail"] = {
        "path": str(detail_path),
        "count": len(survey.places),
        "sources": str(run.path / "places/sources.json"),
    }
    table, table_issue = _write_route_bins(args, run, track.points, results)
    data["route_bins"] = table

    return Result.from_issues(
        "find-places-along-route",
        _places_message(survey),
        data,
        [
            *_place_issues(survey),
            *_discarded_issues(discarded, categories),
            *([table_issue] if table_issue is not None else []),
        ],
    )


def _write_route_bins(
    args: argparse.Namespace,
    run: Run,
    points: Sequence[Point],
    results: Sequence[CategoryResult],
) -> tuple[dict[str, Any] | None, Issue | None]:
    """Write the joined per-bin table, and say where it went.

    The terrain is recomputed here from the same track with the same function
    the route step uses, rather than read out of ``route/profile-*.json`` or
    joined into it. Reading it would make this step depend on an earlier one
    having run; writing into it would be one step overwriting evidence it did
    not produce, which is L-09 one step out. Recomputing costs a pass over the
    points and cannot drift from the profile as long as the threshold matches,
    which is why the threshold is recorded in the table.
    """
    profile = elevation_profile(
        points, bin_km=args.route_bin_km, threshold_m=args.ascent_threshold_m
    )
    if profile is None:
        return None, Issue(
            code="route_bins_without_elevation",
            severity="info",
            message=(
                "No point on this track carries an elevation, so the per-bin table would "
                "hold candidate counts and no terrain or stop-time accrual. It was not "
                "written; places/places.json has every candidate with its position."
            ),
            detail={"bin_km": args.route_bin_km},
        )

    speed = SpeedModel(
        flat_speed_kmh=DEFAULT_FLAT_SPEED_KMH,
        ascent_penalty_h_per_1000m=DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    )
    rest = RestModel()

    def riding_minutes(distance_km: float, ascent_m: float | None) -> float | None:
        if ascent_m is None:
            # The bin's climbing is unmeasured, so its riding time is unknown
            # rather than its flat-ground time (D-04).
            return None
        return speed.riding_time_h(distance_km, ascent_m) * 60.0

    def rest_minutes(riding_min: float | None, ascent_m: float | None) -> float | None:
        if riding_min is None or ascent_m is None:
            return None
        return (riding_min / 60.0) * rest.rest_minutes_per_hour + (
            ascent_m / rest.ascent_step_m
        ) * rest.rest_minutes_per_ascent_step

    table = route_bins(
        profile.bins,
        results,
        bin_km=profile.bin_km,
        length_km=profile.length_km,
        ascent_threshold_m=profile.threshold_m,
        riding_minutes=riding_minutes,
        rest_minutes=rest_minutes,
        assumptions={**speed.assumptions(), **rest.assumptions()},
    )
    relative = f"places/route-bins-{slug_for_track(args.gpx)}.json"
    path = run.write_json(relative, table.to_dict())
    return {
        "path": str(path),
        "bin_km": table.bin_km,
        "bin_count": len(table.bins),
        "counts": sorted({name for bin_ in table.bins for name in bin_.counts}),
    }, None


def _discarded_issues(discarded: dict[str, int], categories: dict[str, Any]) -> list[Issue]:
    """Report places the server returned from outside the radius it was asked for.

    Worth saying out loud rather than dropping quietly, though it is not on its
    own evidence of a misbehaving endpoint: a way or relation reported by its
    centre can have entered the corridor while its centre stayed outside. Many
    of them, or any at all for a category of nodes, is the signal that the
    answer does not match the query.
    """
    return [
        Issue(
            code="places_outside_radius",
            severity="warning",
            message=(
                f"{count} {name} places were further from the track than the "
                f"{categories[name].radius_m:.0f} m searched and were discarded. A way or "
                "relation reported by its centre can account for a few; more than that means "
                "the endpoint is not answering the query as sent."
            ),
            detail={"category": name, "discarded": count},
        )
        for name, count in sorted(discarded.items())
    ]


def _selected_categories(args: argparse.Namespace) -> dict[str, Any]:
    """The categories to search, with any radius overrides applied."""
    names = [name.strip() for name in args.categories.split(",") if name.strip()]
    unknown = [name for name in names if name not in CATEGORIES]
    if unknown:
        raise ValueError(
            f"Unknown categories {', '.join(unknown)}. Available: {', '.join(CATEGORIES)}."
        )
    if not names:
        raise ValueError("Pass at least one category.")

    selected = {name: CATEGORIES[name] for name in names}
    for override in args.radius:
        name, _, value = override.partition("=")
        if name not in selected:
            raise ValueError(f"--radius {override} names a category that is not being searched.")
        try:
            radius_m = float(value)
        except ValueError:
            raise ValueError(f"--radius {override} is not a number of metres.") from None
        if radius_m <= 0:
            raise ValueError(f"--radius {override} must be positive.")
        selected[name] = replace(selected[name], radius_m=radius_m)

    return selected


def _places_cache(args: argparse.Namespace, run: Run) -> FileCache | None:
    """The response cache for this call, or ``None`` when it is switched off.

    Default location: ``.cache/overpass`` *beside* the run directories, not
    inside one. Inside a run it would be listed among that run's artifacts and,
    worse, would be inert -- the only query a single run repeats is the
    confirmation of an empty answer, which is deliberately not cached. Beside
    them it is shared by every run over the same track, which is the replanning
    case the cache exists for, and it is covered by the same git-ignore rule.
    """
    if args.no_cache:
        return None
    root = Path(args.cache_dir) if args.cache_dir else run.path.parent / ".cache" / "overpass"
    return FileCache(root)


def _log_query(
    run: Run,
    args: argparse.Namespace,
    name: str,
    category: Any,
    chunk: Chunk,
    query: str,
    elapsed_s: float,
    answer: FetchResult | None = None,
    error: str | None = None,
) -> None:
    """Record one Overpass query in the run's event log.

    Its own event kind rather than a ``tool_call`` field: one call to this
    subcommand sends a query per category per chunk, and the retrieval history
    is what the per-category timings and the cache's behaviour are read from
    afterwards. Without it a hit appears as a two-millisecond Overpass query
    that never happened, and the measured cost of a category exists only in a
    terminal someone had open.

    ``age_s`` is the entry's age on a hit and zero on a miss, so the log
    distinguishes a cached answer from a fresh one and says how old it was.
    """
    fields: dict[str, Any] = {
        "category": name,
        "chunk": chunk.index,
        "from_km": round(chunk.from_km, 3),
        "to_km": round(chunk.to_km, 3),
        "vertices": len(chunk.line),
        # What the server's run time is actually bound by, and what the chunk
        # count was chosen against: one ``around`` per tag filter per vertex.
        "statements": len(chunk.line) * len(category.tags),
        "radius_m": category.radius_m,
        "digest": cache_key(args.endpoint, query)[:12],
        "duration_ms": round(elapsed_s * 1000.0, 1),
    }
    if answer is None:
        fields.update(status="failed", error=error, cached=False, age_s=0.0)
    else:
        fields.update(
            status="empty" if answer.elements == 0 else "ok",
            cached=answer.cached,
            age_s=round(_age_s(answer), 1),
            elements=answer.elements,
            response_bytes=len(answer.body),
        )
    try:
        run.append_event("overpass_query", **fields)
    except OSError:
        # The response is already in hand; losing the log line is reported by
        # the tool_call record that follows, and must not fail the query.
        pass


def _age_s(answer: FetchResult) -> float:
    """How old the answer was when it was used. Zero for a fresh retrieval."""
    if not answer.cached:
        return 0.0
    return max((datetime.now(UTC) - answer.retrieved_at).total_seconds(), 0.0)


def _age_phrase(answer: FetchResult) -> str:
    """The age of a cache hit, for the progress line a person is watching."""
    hours = _age_s(answer) / 3600.0
    if hours < 1.0:
        return "minutes ago"
    if hours < 48.0:
        return f"{hours:.0f} h ago"
    return f"{hours / 24.0:.0f} days ago"


def _overpass_source(
    args: argparse.Namespace,
    category: str,
    chunk_index: int,
    answer: FetchResult,
) -> Source:
    """A source record for one query, for the plan's source register (R-05).

    ``retrieved_at`` comes from the answer, never from the clock. On a cache
    hit it is the time the entry was fetched, which may be weeks ago, and a
    report that showed it as the moment of the hit would claim a verification
    that did not happen (R-05, D-12).
    """
    # The row reads as what was searched for, not as the shape of a format
    # string: ``CATEGORIES`` already carries a description of each category and
    # nothing used it, so a register listed "OpenStreetMap rest data near the
    # route" where the research rows beside it read like sentences (D-35).
    described = CATEGORIES[category].description
    radius_m = CATEGORIES[category].radius_m
    within = f"{radius_m / 1000.0:.1f} km" if radius_m >= 1000.0 else f"{radius_m:.0f} m"
    return Source(
        id=f"osm-{category}-{chunk_index}",
        title=f"{described}, within {within} of the route (OpenStreetMap)",
        publisher="OpenStreetMap contributors, via the Overpass API",
        url=args.endpoint,
        retrieved_at=answer.retrieved_at,
        claim=f"{described}, as mapped within {within} of the track.",
        status="used",
        # Every record from this pass is crowd-sourced by construction, so the
        # tier is set here rather than left for a worker to assert.
        tier="crowd_sourced",
        limitations=(
            "Open Database License; attribution required in any report using it. Presence in "
            "OpenStreetMap is not verification that a place exists, is open, or is reachable, "
            "and absence is not evidence that nothing is there. "
            f"Returned {answer.elements} elements."
        ),
    )


def _places_message(survey: PlaceSurvey) -> str:
    """The outcome in figures, including what was not retrieved."""
    summary = survey.category_summary()
    found = [f"{entry['found']} {name}" for name, entry in summary.items() if entry["found"]]
    failed = [name for name, entry in summary.items() if entry["status"] == "failed"]

    worst_name, worst = max(
        (
            (name, entry.get("longest_gap"))
            for name, entry in summary.items()
            if entry.get("longest_gap")
        ),
        key=lambda item: item[1]["length_km"],
        default=(None, None),
    )
    gap = (
        f" Longest {worst_name} gap {worst['length_km']:.1f} km "
        f"(km {worst['from_km']:.0f}-{worst['to_km']:.0f})."
        if worst is not None
        else ""
    )
    missing = f" Not retrieved: {', '.join(failed)}." if failed else ""

    total = len(survey.places)
    return (
        f"{total} place{'' if total == 1 else 's'} along {survey.length_km:.1f} km"
        f"{': ' + ', '.join(found) if found else ''}.{gap}{missing}"
    )


def _place_issues(survey: PlaceSurvey) -> list[Issue]:
    """What the caller has to act on or must not mistake for a fact."""
    issues: list[Issue] = []
    for name, entry in survey.category_summary().items():
        if entry["status"] == "failed":
            issues.append(
                Issue(
                    code="places_query_failed",
                    severity="warning",
                    message=(
                        f"{name} could not be retrieved, so this route's {name} is unknown "
                        f"rather than absent: {entry['error']}"
                    ),
                    detail={"category": name},
                )
            )
            continue

        if entry["found"] == 0:
            issues.append(
                Issue(
                    code="places_not_found",
                    severity="info",
                    message=(
                        f"Nothing tagged as {name} is in OpenStreetMap within "
                        f"{entry['radius_m']:.0f} m of this track. That is a negative search "
                        "result, not evidence that nothing is there."
                    ),
                    detail={"category": name, "radius_m": entry["radius_m"]},
                )
            )
            continue

        worst = entry.get("longest_gap")
        if worst is not None and worst["length_km"] >= survey.gap_warning_km:
            covering = entry.get("longest_gap_covered_by") or []
            unknown = entry.get("longest_gap_unknown_categories") or []
            issues.append(
                Issue(
                    code="long_service_gap",
                    severity="warning",
                    message=(
                        f"{worst['length_km']:.1f} km with no {name} found, from km "
                        f"{worst['from_km']:.1f} to {worst['to_km']:.1f}. "
                        + _gap_coverage_sentence(covering, unknown)
                        + " A stage boundary in this stretch has to account for it."
                    ),
                    detail={
                        "category": name,
                        **worst,
                        "covered_by": covering,
                        "unknown_categories": unknown,
                    },
                )
            )
    return issues


def _gap_coverage_sentence(covering: Sequence[Mapping[str, Any]], unknown: Sequence[str]) -> str:
    """What else the stretch holds, so a gap in one category reads as one.

    The slice-4 run warned about 43.7 km of dry route as the rider passed a
    supermarket 43 m off the track, because the finding never said which other
    categories cover the stretch it was reporting.
    """
    parts = []
    if covering:
        # Every covering category, not the largest few: the counts order them
        # and the most useful one for a gap in water is food or supplies, which
        # a cap by count is exactly what would drop.
        listed = ", ".join(
            f"{entry['category']} ({entry['count']}, nearest km {entry['nearest_km']:.1f} at "
            f"{entry['nearest_offset_m']:.0f} m off the track)"
            for entry in covering
        )
        parts.append(f"The stretch does hold {listed}.")
    else:
        parts.append("No other category searched holds anything in it either.")
    if unknown:
        parts.append(
            f"Unknown for {', '.join(unknown)}, whose query failed in this run — not empty."
        )
    return " ".join(parts)


# Which categories may answer which kind of stop. Planning guidance rather than
# arithmetic, which is why it lives here at the command line and is overridable
# per call rather than being a table inside ``places``. Water is deliberately
# absent: a four-hundred-metre tap presented as a break is worse than the
# day-level service gap the discovery pass already measures.
DEFAULT_STOP_TARGETS: dict[str, tuple[str, ...]] = {
    "rest": ("rest", "food", "supplies", "attraction"),
    "meal": ("food", "supplies"),
}


def _add_match_stops(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "match-stops",
        "Resolve a day's rule-placed stops against the places discovered in the run.",
    )
    parser.add_argument(
        "day",
        help=(
            "An evaluate-day response, as written to a file. Its stops are rewritten in "
            "place: one call, one set of arithmetic, rather than a position at a time."
        ),
    )
    parser.add_argument(
        "--places",
        default=None,
        help=(
            "A places.json from find-places-along-route (default: the run's own). A run "
            "that has not searched cannot match, and the refusal says so."
        ),
    )
    parser.add_argument(
        "--reach-budget-m",
        type=float,
        default=DEFAULT_REACH_BUDGET_M,
        help=(
            "What reaching a place may cost a stop, in metres of equivalent riding "
            f"(default: {DEFAULT_REACH_BUDGET_M:.0f}). The cost is "
            f"{OFFSET_COST_WEIGHT:g} x offset_m + {ALONG_ROUTE_COST_WEIGHT:g} x metres "
            "along the route: one budget against one cost, so a candidate is admissible on "
            "the same figure that ranks it. A stop is never moved to find one."
        ),
    )
    parser.add_argument(
        "--target",
        action="append",
        default=None,
        metavar="KIND=CATEGORY[,CATEGORY]",
        help=(
            "Which categories may answer a kind of stop; repeatable. Default: "
            + "; ".join(f"{kind}={','.join(names)}" for kind, names in DEFAULT_STOP_TARGETS.items())
            + ". Water is not a target by default."
        ),
    )
    _add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_match_stops)


def _handle_match_stops(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    try:
        targets = _stop_targets(args.target)
    except ValueError as exc:
        return Result.input_error("match-stops", "stop_target_invalid", str(exc))

    try:
        day = json.loads(Path(args.day).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "match-stops", "day_unreadable", f"Could not read the day response: {exc}"
        )
    # Either the whole envelope or the data it carries, because both are things
    # a caller has in hand and neither is wrong to pass.
    data = day.get("data", day)
    stops = data.get("stops")
    if not isinstance(stops, list) or not stops:
        return Result.input_error(
            "match-stops",
            "day_has_no_stops",
            "That response carries no stops to match. Only a day whose stop time was "
            "derived places stops along the track; one given --stop-minutes has none.",
        )

    places_path = Path(args.places) if args.places else run.path / "places" / "places.json"
    try:
        discovered = _discovered_places(places_path)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "match-stops",
            "places_unreadable",
            f"Could not read discovered places from {places_path}: {exc}. Run "
            "find-places-along-route first; matching cannot invent what was never searched.",
        )

    positions = [
        places.StopPosition(index=index, kind=str(stop.get("kind", "other")), at_km=at_km)
        for index, stop in enumerate(stops)
        if (at_km := stop.get("at_km")) is not None
    ]
    matches = places.match_stops(
        positions,
        discovered.places,
        targets,
        reach_budget_m=args.reach_budget_m,
    )

    legs, leg_times = _day_legs(data)
    rewritten = [dict(stop) for stop in stops]
    for match in matches:
        _apply_match(
            rewritten[match.stop.index],
            match,
            discovered,
            args.reach_budget_m,
            legs,
            leg_times,
        )

    matched = [m for m in matches if m.place is not None]
    out = dict(data)
    out["stops"] = rewritten
    out["matching"] = {
        "reach_budget_m": args.reach_budget_m,
        "along_route_cost_weight": ALONG_ROUTE_COST_WEIGHT,
        "offset_cost_weight": OFFSET_COST_WEIGHT,
        "candidate_weights": dict(CANDIDATE_WEIGHTS),
        "targets": {kind: list(names) for kind, names in targets.items()},
        "places": str(places_path),
        "matched": len(matched),
        "unmatched": len(matches) - len(matched),
    }
    relative = f"plans/day-{data.get('day', 1)}-stops.json"
    path = run.write_json(relative, out)
    run.update_manifest()

    message = (
        f"{len(matched)} of {len(matches)} stops took a discovered place within a reach "
        f"budget of {args.reach_budget_m:.0f} m; {len(matches) - len(matched)} stayed a "
        f"position and say, in cost terms, what was searched for. Written to {relative}."
    )
    return Result.from_issues(
        "match-stops",
        message,
        {**out, "artifact": str(path)},
        _match_issues(matches, args.reach_budget_m),
    )


def _stop_targets(given: list[str] | None) -> dict[str, tuple[str, ...]]:
    """Parse ``--target KIND=CATEGORY[,CATEGORY]``, or return the documented default."""
    if not given:
        return dict(DEFAULT_STOP_TARGETS)
    targets: dict[str, tuple[str, ...]] = {}
    for entry in given:
        kind, _, names = entry.partition("=")
        wanted = tuple(name.strip() for name in names.split(",") if name.strip())
        if not kind.strip() or not wanted:
            raise ValueError(f"Expected KIND=CATEGORY[,CATEGORY], got {entry!r}.")
        unknown = [name for name in wanted if name not in CATEGORIES]
        if unknown:
            raise ValueError(
                f"Unknown categor{'y' if len(unknown) == 1 else 'ies'} {', '.join(unknown)} "
                f"in {entry!r}. Known: {', '.join(sorted(CATEGORIES))}."
            )
        targets[kind.strip()] = wanted
    return targets


@dataclass(frozen=True)
class _Discovered:
    """The places a run found, with the radius each category was searched at."""

    places: list[places.Place]
    radius_m: dict[str, float]
    source_ids: dict[str, list[str]]


def _discovered_places(path: Path) -> _Discovered:
    """Read a ``places.json`` artifact back into places, radii and source ids.

    A matched stop's ``source_ids`` name every source of its category rather
    than the one chunk the place came from: a place carries no chunk index, and
    naming the category's whole discovery pass is accurate where guessing a
    chunk would not be. The ids come from the ``sources.json`` written beside
    the places, so a source this run never recorded is never claimed.
    """
    document = json.loads(path.read_text(encoding="utf-8"))
    found = [
        places.Place(
            osm_type=entry["osm_type"],
            osm_id=entry["osm_id"],
            category=entry["category"],
            name=entry.get("name"),
            lat=entry["lat"],
            lon=entry["lon"],
            at_km=entry["at_km"],
            offset_m=entry["offset_m"],
            tags=entry.get("tags", {}),
        )
        for entry in document["places"]
    ]
    radius = {
        name: detail["radius_m"]
        for name, detail in (document.get("categories") or {}).items()
        if detail.get("radius_m") is not None
    }

    ids: dict[str, list[str]] = {}
    sources_path = path.parent / "sources.json"
    try:
        recorded = json.loads(sources_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        recorded = []
    for source in recorded:
        identifier = source.get("id", "")
        for name in radius:
            if identifier.startswith(f"osm-{name}-"):
                ids.setdefault(name, []).append(identifier)
    return _Discovered(places=found, radius_m=radius, source_ids=ids)


def _day_legs(data: Mapping[str, Any]) -> tuple[list[Leg], list[float]]:
    """The day's legs and their riding times, for repositioning a matched stop.

    Rebuilt from the span the day recorded -- its track, its boundaries and its
    ascent threshold -- rather than from arguments passed again here: the
    figures that placed the stops are the figures that must move them, and a
    second set could disagree with the first. A day given bare figures has no
    span to rebuild from and keeps the hour marks it was placed on.
    """
    span = data.get("span") or {}
    if not span.get("gpx"):
        return [], []
    try:
        rebuilt = _track_span(
            gpx=span["gpx"],
            from_km=span.get("requested_from_km"),
            to_km=span.get("requested_to_km"),
            ascent_threshold_m=span.get("ascent_threshold_m", DEFAULT_ASCENT_THRESHOLD_M),
        )
    except (GpxError, OSError, ValueError):
        # The track has moved or become unreadable since the day was built.
        # A stop then keeps the hour mark the rule gave it, which is stated in
        # the artifact rather than silently corrected.
        return [], []

    assumptions = data.get("assumptions") or {}
    model = SpeedModel(
        flat_speed_kmh=assumptions.get("flat_speed_kmh", DEFAULT_FLAT_SPEED_KMH),
        ascent_penalty_h_per_1000m=assumptions.get(
            "ascent_penalty_h_per_1000m", DEFAULT_ASCENT_PENALTY_H_PER_1000M
        ),
    )
    return rebuilt.legs, [
        model.riding_time_h(leg.distance_km, leg.ascent_m) for leg in rebuilt.legs
    ]


def _apply_match(
    stop: dict[str, Any],
    match: places.StopMatch,
    discovered: _Discovered,
    reach_budget_m: float,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
) -> None:
    """Rewrite one stop in place, as a match or as a recorded negative result.

    The whole transition happens together or not at all: a stop that keeps
    ``derived: true`` while naming a place would assert a position nothing
    looked up, and one that drops it without a source would assert a place with
    no evidence.
    """
    # What placed the stop, before the match rewrites where it is. A stop that
    # took a place still has a criterion, and the note is where a reader meets
    # it: "found at a cafe" does not say why the break is here at all.
    criterion = stop.get("criterion")
    placed = (
        f"{criterion_sentence(criterion, stop.get('at_km'))} "
        if isinstance(criterion, dict)
        else ""
    )

    place = match.place
    if place is None:
        search = _stop_search(match, discovered, reach_budget_m)
        stop["search"] = search.model_dump(mode="json")
        # The note is rewritten, not left alone. The stop rule wrote "nothing
        # has been looked up here", which was true when it was placed and is
        # false now: something was looked for and the answer was negative. A
        # stop carrying both would contradict its own search block, in the one
        # field a reader sees first.
        stop["notes"] = placed + _unmatched_note(match, search, reach_budget_m)
        return

    moved_from = match.stop.at_km
    category = CATEGORIES[place.category]
    identifying = places.identifying_tags(place, category)
    stop["derived"] = False
    stop["name"] = places.place_label(place, category)
    stop["at_km"] = place.at_km
    stop["source_ids"] = sorted(
        {*stop.get("source_ids", []), *discovered.source_ids.get(place.category, [])}
    )
    stop.pop("search", None)
    if legs:
        after_h = riding_h_at_km(place.at_km, legs, leg_times)
        if after_h is not None:
            stop["after_h"] = round(after_h, 4)
    described = ", ".join(f"{key}={value}" for key, value in identifying.items())
    # What the tags establish beyond the match itself. For a rest place this is
    # the difference between waiting out a shower and standing in it, and it is
    # the reason those tags are kept at all (KEPT_TAGS).
    qualities = ", ".join(
        f"{key}={place.tags[key]}" for key in ("shelter", "covered", "bench") if key in place.tags
    )
    weight = match.weight
    cost = places.reach_cost_m(place, moved_from)
    stop["notes"] = (
        placed + f"Found in the {place.category} search as {described or 'an untagged match'}, "
        f"{place.offset_m:.0f} m from the track, and taken for the break the stop rule "
        f"placed at km {moved_from:.2f} ({match.delta_km:+.2f} km along the route)."
        + (f" Tagged {qualities}." if qualities else "")
        + f" Reaching it costs {cost:.0f} m of equivalent riding against the "
        f"{reach_budget_m:.0f} m this stop may spend"
        + (
            f", weighted by {weight.value:.2f} for being {', '.join(weight.components)}"
            if weight is not None and weight.components
            else ", with no weight from its tags"
        )
        + ". Its duration is unchanged: matching establishes what the stop is, not how long "
        "it lasts. Mapped in OpenStreetMap, which is not verification that it exists, is "
        "open, or is reachable."
    )


def _unmatched_note(
    match: places.StopMatch,
    search: StopSearch,
    reach_budget_m: float,
) -> str:
    """Prose for a stop that stayed a position, consistent with its search block.

    The figures live in the block; this says the same thing in the field a
    reader sees first, so the two cannot disagree.
    """
    if not search.categories:
        return (
            "Still a position. None of the categories admissible for a "
            f"{match.stop.kind} stop was searched in this run"
            + (f" ({', '.join(search.not_searched)})." if search.not_searched else ".")
            + " Nothing here has been established either way."
        )

    cheapest = min(
        (e.reach_cost_m for e in search.nearest if e.reach_cost_m is not None), default=None
    )
    opening = (
        f"Still a position: {', '.join(search.categories)} searched, nothing reachable for "
        f"the {reach_budget_m:.0f} m this stop may spend"
        + (f"; the cheapest candidate costs {cheapest:.0f} m." if cheapest is not None else ".")
    )
    parts = [opening]
    if match.taken_elsewhere is not None:
        parts.append(
            f"The nearest candidate in reach, "
            f"{match.taken_elsewhere.name or 'an unnamed place'} at km "
            f"{match.taken_elsewhere.at_km:.2f}, was taken by another stop."
        )
    nearest = min(search.nearest, key=lambda entry: abs(entry.delta_km), default=None)
    if nearest is not None:
        parts.append(
            f"The nearest of any searched category is "
            f"{nearest.name or nearest.what or 'an unnamed place'} ({nearest.category}) at "
            f"km {nearest.at_km:.2f}, {nearest.delta_km:+.2f} km along the route and "
            f"{nearest.offset_m:.0f} m off it."
        )
    if search.not_searched:
        parts.append(
            f"Not searched in this run: {', '.join(search.not_searched)} — so this is a "
            "negative result for what was looked for, not for everything that could be."
        )
    return " ".join(parts)


def _stop_search(
    match: places.StopMatch,
    discovered: _Discovered,
    reach_budget_m: float,
) -> StopSearch:
    """The negative result for a stop that stayed a position.

    Not "nothing has been looked up here", which stops being true the moment a
    run searches: which categories were looked for, within what radius, and
    what the nearest candidate of each was.
    """
    searched = [name for name in match.categories if name in discovered.radius_m]
    return StopSearch(
        categories=searched,
        not_searched=[name for name in match.categories if name not in discovered.radius_m],
        reach_budget_m=reach_budget_m,
        along_route_cost_weight=ALONG_ROUTE_COST_WEIGHT,
        offset_cost_weight=OFFSET_COST_WEIGHT,
        radius_m={name: discovered.radius_m[name] for name in searched},
        nearest=[
            NearestCandidate(
                category=place.category,
                name=place.name,
                what=", ".join(
                    f"{key}={value}"
                    for key, value in places.identifying_tags(
                        place, CATEGORIES[place.category]
                    ).items()
                )
                or None,
                at_km=place.at_km,
                delta_km=round(place.at_km - match.stop.at_km, 3),
                offset_m=place.offset_m,
                reach_cost_m=round(places.reach_cost_m(place, match.stop.at_km), 1),
                source_id=f"osm-{place.osm_type}-{place.osm_id}",
            )
            for place in match.nearest
        ],
    )


def _match_issues(matches: Sequence[places.StopMatch], reach_budget_m: float) -> list[Issue]:
    """One finding per stop that stayed a position, so the gap is on the wire.

    Informational, not a warning: a stretch can genuinely have nothing within
    reach, and a rule that treated that as a fault would be satisfied by
    naming a place nothing established.
    """
    issues: list[Issue] = []
    for match in matches:
        if match.place is not None:
            continue
        nearest = min(
            match.nearest,
            key=lambda place: places.reach_cost_m(place, match.stop.at_km),
            default=None,
        )
        issues.append(
            Issue(
                code="stop_has_no_place_in_reach",
                severity="info",
                message=(
                    f"The {match.stop.kind} stop at km {match.stop.at_km:.2f} stays a "
                    f"position: nothing in "
                    f"{', '.join(match.categories) or 'any target category'} was reachable "
                    f"for the {reach_budget_m:.0f} m this stop may spend."
                    + (
                        f" The cheapest is {nearest.name or 'an unnamed candidate'} at km "
                        f"{nearest.at_km:.2f}, costing "
                        f"{places.reach_cost_m(nearest, match.stop.at_km):.0f} m."
                        if nearest is not None
                        else ""
                    )
                ),
                detail={
                    "stop_index": match.stop.index,
                    "kind": match.stop.kind,
                    "at_km": round(match.stop.at_km, 3),
                    "categories": list(match.categories),
                    "reach_budget_m": reach_budget_m,
                    "cheapest_cost_m": (
                        round(places.reach_cost_m(nearest, match.stop.at_km), 1)
                        if nearest is not None
                        else None
                    ),
                },
            )
        )
    return issues


# How long a rider is assumed to spend looking at one thing, used only to turn
# an allowance into the number of candidates that could fill it. Not a claim
# about any particular place: it exists so the occupancy bound is stated in the
# unit of the decision rather than as a count nothing justifies.
DEFAULT_LOOK_MINUTES = 10.0

# The allowance an area stop is proposed for. An input, not a derivation: how
# long a rider wants to wander is theirs to say, and the density only answers
# whether the stretch can absorb it.
DEFAULT_AREA_ALLOWANCE_MIN = 60.0


def _add_assemble_day(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "assemble-day",
        "Build one day of a plan from the run's own schedule response and stops.",
    )
    parser.add_argument(
        "schedule",
        help=(
            "The evaluate-day response for this day, as the envelope or the data it "
            "carries. Every figure in the day is read from it; none is recalculated."
        ),
    )
    parser.add_argument(
        "--stops",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A document carrying a 'stops' list, repeatable: the match-stops artifact, "
            "plus one file per stop decided on afterwards such as an area from "
            "propose-areas. They are concatenated and ordered along the route rather "
            "than edited into one file, which would overwrite a step's own evidence. "
            "Without any, the schedule's own stops are the day's."
        ),
    )
    parser.add_argument(
        "--judgement",
        default=None,
        metavar="FILE",
        help=(
            "A day-judgement document: the date, assumptions, uncertainties, overnight "
            "area, and whether the day is provisional. This is the part no tool can "
            "calculate, which is why it arrives separately from the figures. "
            "See `schema --model day-judgement`."
        ),
    )
    parser.add_argument(
        "--start-km",
        type=float,
        default=None,
        help="Where the day starts along the route, when the schedule carries no span.",
    )
    parser.add_argument(
        "--end-km",
        type=float,
        default=None,
        help="Where the day ends along the route, when the schedule carries no span.",
    )
    _add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_assemble_day)


def _handle_assemble_day(args: argparse.Namespace) -> Result:
    """Build a day and save it, rather than a person copying figures across.

    This is the one step that used to happen by hand, and the only place where
    a consistently wrong figure passed every check: save-plan validates a
    structure and validate-plan checks a plan against itself. The day is
    written as its own version and never over an earlier one, for the reason
    D-13 versions a plan -- a day that was adjusted and the day it replaced
    are both part of what the run did, and a comparison needs them both.
    """
    run = open_run(args.run)

    try:
        document = json.loads(Path(args.schedule).read_text(encoding="utf-8"))
        schedule = schedule_payload(document)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "assemble-day", "schedule_unreadable", f"Could not read the schedule: {exc}"
        )

    stop_documents: list[dict[str, Any]] = []
    for name in args.stops or []:
        try:
            stop_documents.append(json.loads(Path(name).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            return Result.input_error(
                "assemble-day", "stops_unreadable", f"Could not read stops from {name}: {exc}"
            )

    judgement = DayJudgement()
    if args.judgement is not None:
        try:
            judgement = DayJudgement.model_validate_json(
                Path(args.judgement).read_text(encoding="utf-8")
            )
        except OSError as exc:
            return Result.input_error(
                "assemble-day",
                "judgement_unreadable",
                f"Could not read the day judgement: {exc}",
            )

    built = assemble_day(
        schedule,
        stop_documents,
        judgement=judgement,
        start_km=args.start_km,
        end_km=args.end_km,
    )
    issues = [*built.issues, *_outside_the_run_issues(run, args)]

    version = _next_day_version(run.path, built.day.day)
    relative = f"plans/day-{built.day.day}-v{version}.json"
    path = run.write_json(relative, built.day.model_dump(mode="json"))
    run.update_manifest()

    data = built.to_dict()
    data["path"] = str(path)
    data["version"] = version
    data["sources"] = {
        "schedule": args.schedule,
        "stops": list(args.stops or []),
        "judgement": args.judgement,
    }
    data["note"] = (
        "Every figure here was read from the documents above. Pass this file to "
        "save-plan with --day to put it in a plan."
    )
    message = (
        f"Assembled day {built.day.day} as version {version}: {built.day.distance_km:.1f} km, "
        f"{len(built.day.stops)} stops, {data['stop_minutes']:.0f} stop minutes, to {path}."
    )
    return Result.from_issues("assemble-day", message, data, issues)


def _outside_the_run_issues(run: Run, args: argparse.Namespace) -> list[Issue]:
    """Say when a day was built from a document the run does not hold.

    The run directory is the deliverable, and a day assembled from a path
    outside it leaves the run recording a location that may not exist tomorrow
    -- which is D-06d's rule about evidence, one step in: the figures are all
    from tools, but what the day's prose rested on is somewhere else.

    A warning and not a refusal. Whether a path outside the run is durable is
    not something this tool can tell: a judgement kept beside the code is
    fine, the same file in a temporary directory is not, and a rule that had
    to tell them apart would need a list of exceptions (D-28). So the fact is
    recorded, with one fixed severity, and the choice stays the caller's.
    """
    inputs = [("schedule", args.schedule), ("judgement", args.judgement)]
    inputs += [("stops", name) for name in args.stops or []]
    try:
        root = run.path.resolve()
    except OSError:  # pragma: no cover - a run that cannot be resolved cannot be written
        return []

    outside = []
    for role, name in inputs:
        if name is None:
            continue
        if not Path(name).resolve().is_relative_to(root):
            outside.append({"role": role, "path": str(name)})
    if not outside:
        return []
    return [
        Issue(
            code="day_input_outside_the_run",
            severity="warning",
            message=(
                f"{len(outside)} of this day's inputs are not in the run: "
                + ", ".join(f"{entry['role']} ({entry['path']})" for entry in outside)
                + ". The day was built and saved, and the run now records a path a later "
                "reader may not be able to open. Put a day's own documents in the run — "
                "plans/day-<n>-schedule.json, plans/day-<n>-stops.json, "
                "plans/day-<n>-judgement.json, plans/day-<n>-visit.json — and assemble "
                "from there."
            ),
            detail={"inputs": outside, "run": str(run.path)},
        )
    ]


def _next_day_version(run_path: Path, day: int) -> int:
    """The next version for this day, so a rebuild never overwrites one."""
    versions = []
    for path in (run_path / "plans").glob(f"day-{day}-v*.json"):
        try:
            versions.append(int(path.stem.split("-v")[-1]))
        except ValueError:
            # A file someone else dropped in the directory is not a version.
            continue
    return (max(versions) if versions else 0) + 1


def _add_propose_areas(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "propose-areas",
        "Find the stretches dense enough to spend an allowance in rather than visit one place in.",
    )
    parser.add_argument(
        "--bins",
        default=None,
        help=(
            "A route-bins artifact from find-places-along-route (default: the run's own). "
            "The counts are read from it; nothing is queried here."
        ),
    )
    parser.add_argument(
        "--category",
        default="attraction",
        help=(
            "Which category's density defines an area (default: attraction). The rule is "
            "the overnight rule applied to sightseeing, so sixty-five shops in a kilometre "
            "is not a reason to spend an hour."
        ),
    )
    parser.add_argument(
        "--allowance-min",
        type=float,
        default=DEFAULT_AREA_ALLOWANCE_MIN,
        help=(
            f"The time an area stop is proposed for (default: {DEFAULT_AREA_ALLOWANCE_MIN:.0f}). "
            "Stated, never derived from the count: the density says only whether the "
            "stretch can absorb it."
        ),
    )
    parser.add_argument(
        "--look-min",
        type=float,
        default=DEFAULT_LOOK_MINUTES,
        help=(
            f"Minutes assumed per thing looked at (default: {DEFAULT_LOOK_MINUTES:.0f}), used "
            "only to turn the allowance into the candidates that could fill it."
        ),
    )
    parser.add_argument(
        "--core-factor",
        type=float,
        default=DEFAULT_DENSITY_CORE_FACTOR,
        help=(
            "A core kilometre carries this many times the route's own mean count per "
            f"occupied kilometre (default: {DEFAULT_DENSITY_CORE_FACTOR}). The window "
            "extends outward while kilometres stay above that mean."
        ),
    )
    parser.add_argument(
        "--places",
        default=None,
        help=(
            "A places.json from find-places-along-route (default: the run's own), read for "
            "the candidates' tags so a window's score is the weight of what is in it and "
            "not only how many. Without it the score is the count, and the response says "
            "so rather than presenting an unweighted figure as a weighted one."
        ),
    )
    _add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_propose_areas)


def _handle_propose_areas(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    if args.look_min <= 0:
        return Result.input_error(
            "propose-areas", "look_min_invalid", "--look-min must be positive."
        )

    bins_path = Path(args.bins) if args.bins else _run_route_bins(run)
    if bins_path is None:
        return Result.input_error(
            "propose-areas",
            "route_bins_missing",
            "This run holds no route-bins artifact. Run find-places-along-route first; "
            "a density cannot be proposed from a route nothing was counted along.",
            detail={"run": str(run.path)},
        )
    try:
        table = json.loads(bins_path.read_text(encoding="utf-8"))
        bins = places.density_bins_from_rows(table["bins"])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return Result.input_error(
            "propose-areas",
            "route_bins_unreadable",
            f"Could not read the route bins from {bins_path}: {exc}",
        )

    category = table.get("categories", {}).get(args.category)
    if category is None:
        return Result.input_error(
            "propose-areas",
            "category_not_searched",
            f"{args.category} was never searched along this route, so its density is "
            "unknown rather than zero. Search it first, or name a category that was.",
            detail={"searched": sorted(table.get("categories", {}))},
        )

    # The occupancy bound in the unit of the decision: enough to fill the
    # allowance at the assumed rate, which is why it is derived here and not a
    # constant someone has to defend.
    min_candidates = max(1, ceil(args.allowance_min / args.look_min))

    # The weights are derived here rather than read from the bins table: that
    # table is per track and shared by every run over it (D-23, D-27), so a
    # weight written into it would hand the next run this one's reading of the
    # candidates.
    weights: dict[int, float] | None = None
    weights_from: str | None = None
    weight_issues: list[Issue] = []
    places_path = Path(args.places) if args.places else run.path / "places" / "places.json"
    try:
        discovered = _discovered_places(places_path)
    except (OSError, ValueError):
        weight_issues.append(
            Issue(
                code="window_score_is_unweighted",
                severity="info",
                message=(
                    f"No candidate tags were read from {places_path}, so each window's "
                    "score is its count. A weighted score says which of two equally busy "
                    "stretches holds the better candidates; this one cannot."
                ),
                detail={"places": str(places_path)},
            )
        )
    else:
        weights = places.bin_candidate_weights(discovered.places, args.category, bins)
        weights_from = str(places_path)

    scan = places.density_scan(
        bins,
        args.category,
        core_factor=args.core_factor,
        min_candidates=min_candidates,
        weights=weights,
    )
    if scan is None:
        return Result.input_error(
            "propose-areas",
            "category_not_counted",
            f"No bin carries a count for {args.category}, so its density is unknown rather "
            "than zero. A bin omits a category whose query failed (D-04).",
        )
    windows = scan.accepted

    radius_m = category.get("radius_m")
    source_ids = _bin_source_ids(run, args.category)
    numbered = {id(window): index + 1 for index, window in enumerate(scan.accepted + scan.rejected)}
    areas = [
        {
            "window": numbered[id(window)],
            "span": StopSpan(
                from_km=window.from_km,
                to_km=window.to_km,
                category=window.category,
                count=window.count,
                per_km=round(window.per_km or 0.0, 2),
                per_km2=_density_per_km2(window, radius_m),
                source_ids=source_ids,
            ).model_dump(mode="json"),
            "allowance_min": args.allowance_min,
            "at_km": round((window.from_km + window.to_km) / 2.0, 3),
            "background_per_km": round(window.background_per_km, 2),
            "weight": round(window.weight, 2),
            "notes": (
                f"An estimate, not a measured visit: {window.count} {window.category} "
                f"candidates over km {window.from_km:.1f}-{window.to_km:.1f}, against this "
                f"route's own mean of {window.background_per_km:.1f} per occupied kilometre. "
                f"The {args.allowance_min:.0f} minutes is an allowance for wandering among "
                "them, not time at any one of them, and no candidate here has been "
                "established to be open or worth the stop."
            ),
        }
        for window in windows
    ]

    data = {
        "category": args.category,
        "bins": str(bins_path),
        "allowance_min": args.allowance_min,
        "rule": {
            "core_factor": args.core_factor,
            "candidate_weights": dict(CANDIDATE_WEIGHTS) if weights is not None else None,
            "weights_from": weights_from,
            # Recorded rather than left to be recomputed from the factor and
            # the background, so a reader can check the selection directly.
            "core_per_km": round(scan.core_per_km, 2),
            "background_per_km": round(scan.background_per_km, 2),
            "min_candidates": min_candidates,
            "look_min": args.look_min,
            "basis": (
                "A core of kilometres at core_factor times the route's mean count per "
                "occupied kilometre, extended while kilometres stay above that mean, and "
                "accepted when it holds enough candidates to fill the allowance."
            ),
        },
        "areas": areas,
        # Every bin the rule scored, in route order, not only the ones that
        # ended in a window. The accepted areas are a filter over this table,
        # and a reader who is given only the filter's output cannot check the
        # filter -- recomputing the figures from the counts is doing the work
        # again rather than reviewing it.
        "scored_bins": [
            {
                "from_km": b.from_km,
                "to_km": b.to_km,
                "count": b.count,
                "per_km": None if b.per_km is None else round(b.per_km, 2),
                "per_km2": (
                    None
                    if b.per_km is None or radius_m is None
                    else round(b.per_km / (2.0 * radius_m / 1000.0), 2)
                ),
                "ratio_to_background": (
                    None if b.ratio_to_background is None else round(b.ratio_to_background, 3)
                ),
                "role": b.role,
                "window": b.window,
            }
            for b in scan.bins
        ],
        # What the rule reached and then turned down. Kept for the reason an
        # unmatched stop keeps its search: a stretch that cleared the core and
        # held too little to fill an allowance is a measured negative result,
        # and a reader who cannot see it cannot tell a route with no centre
        # from a rule that came close twice.
        "rejected": [
            {
                "window": numbered[id(window)],
                "from_km": window.from_km,
                "to_km": window.to_km,
                "count": window.count,
                "per_km": round(window.per_km or 0.0, 2),
                "reason": (
                    f"Reached the core of {scan.core_per_km:.1f}/km but holds {window.count} "
                    f"candidates, under the {min_candidates} that would fill "
                    f"{args.allowance_min:.0f} minutes at {args.look_min:.0f} each."
                ),
            }
            for window in scan.rejected
        ],
    }
    relative = f"plans/areas-{args.category}.json"
    data["artifact"] = str(run.write_json(relative, data))
    run.update_manifest()

    if not areas:
        message = (
            f"No stretch of this route is dense enough in {args.category} to spend "
            f"{args.allowance_min:.0f} minutes in. That is an answer, not a gap: a route "
            "through open country has no centre to wander."
        ) + (
            f" {len(scan.rejected)} stretch(es) reached the core of "
            f"{scan.core_per_km:.1f}/km and held too little to fill it; they are under "
            "'rejected'."
            if scan.rejected
            else ""
        )
    else:
        message = "; ".join(
            f"km {area['span']['from_km']:.1f}-{area['span']['to_km']:.1f} holds "
            f"{area['span']['count']} ({area['span']['per_km']:.0f}/km)"
            for area in areas
        )
        message = f"{len(areas)} area(s) for a {args.allowance_min:.0f} min allowance: {message}."
    return Result.from_issues("propose-areas", message, data, weight_issues)


def _density_per_km2(window: places.DensityWindow, radius_m: float | None) -> float | None:
    """The area figure, or None where the radius this category was searched at is unknown."""
    if radius_m is None:
        return None
    value = window.per_km2(radius_m)
    return None if value is None else round(value, 2)


def _run_route_bins(run: Run) -> Path | None:
    """The run's own route-bins artifact, whatever track it was written for."""
    found = sorted((run.path / "places").glob("route-bins-*.json"))
    return found[0] if found else None


def _bin_source_ids(run: Run, category: str) -> list[str]:
    """The discovery sources for ``category`` that this run recorded.

    An area's count has to be traceable to the pass that produced it, which is
    what ``area_stops_name_their_density`` fails a plan for omitting.
    """
    try:
        recorded = json.loads((run.path / "places" / "sources.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return sorted(
        source["id"]
        for source in recorded
        if str(source.get("id", "")).startswith(f"osm-{category}-")
    )


def _add_evaluate_day(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "evaluate-day",
        "Build the time budget for one riding day and check it against limits.",
    )
    parser.add_argument("--day", type=int, default=1, help="Day number (default: 1).")
    parser.add_argument(
        "--start-time", required=True, help="Start time as HH:MM. Required: no default is assumed."
    )
    parser.add_argument(
        "--gpx",
        default=None,
        help=(
            "Path to the GPX file. The distance and ascent of the span are derived from the "
            "track, so they need not be copied from inspect-route."
        ),
    )
    parser.add_argument(
        "--from-km",
        type=float,
        default=None,
        help="Where the day starts along the track, with --gpx (default: the start).",
    )
    parser.add_argument(
        "--to-km",
        type=float,
        default=None,
        help="Where the day ends along the track, with --gpx (default: the end).",
    )
    parser.add_argument(
        "--distance-km",
        type=float,
        default=None,
        help="Distance for a day not taken from a track. Not valid together with --gpx.",
    )
    parser.add_argument(
        "--ascent-m",
        type=float,
        default=None,
        help=(
            "Ascent for a day not taken from a track. Omit when the ascent is unknown; it is "
            "not treated as zero. Not valid together with --gpx."
        ),
    )
    parser.add_argument(
        "--ascent-threshold-m",
        type=float,
        default=DEFAULT_ASCENT_THRESHOLD_M,
        help=(
            "With --gpx, elevation change below this is treated as noise "
            f"(default: {DEFAULT_ASCENT_THRESHOLD_M})."
        ),
    )
    parser.add_argument(
        "--stop-minutes",
        type=float,
        default=None,
        help=(
            "Total stop time for the day. Omit it and rest and meal stops are derived "
            "from the riding time and the climbing, and placed along the track. Pass 0 "
            "for a day planned with no stops at all."
        ),
    )
    parser.add_argument("--buffer-hours", type=float, default=DEFAULT_BUFFER_H)
    parser.add_argument("--flat-speed-kmh", type=float, default=DEFAULT_FLAT_SPEED_KMH)
    parser.add_argument(
        "--ascent-penalty-h-per-1000m",
        type=float,
        default=DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    )
    parser.add_argument("--preferred-distance-km", type=float, default=None)
    parser.add_argument("--max-distance-km", type=float, default=None)
    parser.add_argument("--max-ascent-m", type=float, default=None)
    parser.add_argument("--max-duration-h", type=float, default=None)
    _add_run_option(parser)
    parser.set_defaults(handler=_handle_evaluate_day)


def _handle_evaluate_day(args: argparse.Namespace) -> Result:
    span = _day_span(args)
    speed_model = SpeedModel(
        flat_speed_kmh=args.flat_speed_kmh,
        ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
    )

    # A stated stop budget is a decision; only a silence is filled in.
    stop_plan: StopPlan | None = None
    if args.stop_minutes is None:
        stop_plan = derive_stop_plan(span.legs, speed_model=speed_model, rest_model=RestModel())

    schedule = evaluate_day(
        day=args.day,
        start_time=_parse_time(args.start_time),
        distance_km=span.distance_km,
        ascent_m=span.ascent_m,
        stop_minutes=0.0 if args.stop_minutes is None else args.stop_minutes,
        stop_plan=stop_plan,
        buffer_h=args.buffer_hours,
        speed_model=speed_model,
        limits=DailyLimits(
            preferred_distance_km=args.preferred_distance_km,
            max_distance_km=args.max_distance_km,
            max_ascent_m=args.max_ascent_m,
            max_day_duration_h=args.max_duration_h,
        ),
    )
    data = schedule.to_dict()
    data.pop("violations")
    if span.source is not None:
        data["span"] = span.source

    finish = schedule.finish_time
    if schedule.finish_date_offset_days:
        finish += f" (+{schedule.finish_date_offset_days} day)"
    message = (
        f"Day {schedule.day}: {schedule.distance_km:.1f} km starting "
        f"{schedule.start_time}, finishing about {finish} on a "
        f"{schedule.total_time_h:.1f} h budget."
    )
    return Result.from_issues("evaluate-day", message, data, [*span.findings, *schedule.violations])


@dataclass(frozen=True)
class _DaySpan:
    """The distance and ascent for one day, however they were obtained."""

    distance_km: float
    ascent_m: float | None
    # Present only when the figures came from a track, so a reader can see
    # which part of which file produced them.
    source: dict[str, Any] | None = None
    findings: list[Issue] = field(default_factory=list)
    # How the day's climbing is distributed along it, at the resolution the
    # track allows. The rest rule needs this to find the final hour; a span
    # given as bare figures has one leg and no distribution to read.
    legs: list[Leg] = field(default_factory=list)


def _day_span(args: argparse.Namespace) -> _DaySpan:
    """Resolve the day's distance and ascent from the arguments.

    Deriving them from the track is the preferred path: it saves the caller
    copying figures out of an ``inspect-route`` response, where a mistyped
    number would produce a confident but wrong schedule (D-02c).
    """
    from_track = {"--from-km": args.from_km, "--to-km": args.to_km}
    given_with_track = [name for name, value in from_track.items() if value is not None]

    if args.gpx is None:
        if given_with_track:
            raise ValueError(f"{', '.join(given_with_track)} requires --gpx.")
        if args.distance_km is None:
            raise ValueError("Pass either --gpx with an optional span, or --distance-km.")
        return _DaySpan(
            distance_km=args.distance_km,
            ascent_m=args.ascent_m,
            legs=[Leg(from_km=0.0, to_km=args.distance_km, ascent_m=args.ascent_m)],
        )

    conflicting = [
        name
        for name, value in (("--distance-km", args.distance_km), ("--ascent-m", args.ascent_m))
        if value is not None
    ]
    if conflicting:
        raise ValueError(
            f"{', '.join(conflicting)} cannot be combined with --gpx, which derives "
            "both from the track."
        )

    return _track_span(
        gpx=args.gpx,
        from_km=args.from_km,
        to_km=args.to_km,
        ascent_threshold_m=args.ascent_threshold_m,
    )


def _track_span(
    gpx: str,
    from_km: float | None,
    to_km: float | None,
    ascent_threshold_m: float,
) -> _DaySpan:
    """Measure the span of ``gpx`` between ``from_km`` and ``to_km``."""
    track = load_track(gpx)
    total_km = path_length_m(track.points) / 1000.0

    start_km = 0.0 if from_km is None else from_km
    end_km = total_km if to_km is None else to_km
    if start_km < 0:
        raise ValueError("--from-km must not be negative.")
    if end_km <= start_km:
        raise ValueError(f"--to-km ({end_km}) must be greater than --from-km ({start_km}).")
    if start_km >= total_km:
        raise ValueError(
            f"--from-km ({start_km}) is at or past the track length of {total_km:.4f} km."
        )
    if end_km > total_km:
        # Four decimals, not one: a limit rounded to 64.7, or even to 64.651,
        # reads as no smaller than the 64.651 it has just rejected, and the
        # caller is left to guess by how much they overshot.
        raise ValueError(f"--to-km ({end_km}) is past the track length of {total_km:.4f} km.")

    points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
    elevation = elevation_stats(points, threshold_m=ascent_threshold_m)

    # An absent elevation is unknown, not zero (D-04): a day budget built on a
    # zero ascent would understate a climb rather than admit it is unmeasured.
    ascent_known = elevation.coverage > 0.0

    return _DaySpan(
        distance_km=path_length_m(points) / 1000.0,
        ascent_m=elevation.ascent_m if ascent_known else None,
        source={
            "gpx": track.source_path,
            "requested_from_km": start_km,
            "requested_to_km": end_km,
            "track_length_km": total_km,
            "point_count": len(points),
            "elevation_coverage": elevation.coverage,
            "ascent_threshold_m": elevation.threshold_m,
            "note": (
                "The span snaps to the nearest recorded track points, so its distance "
                "differs slightly from the requested boundaries."
            ),
        },
        findings=_span_findings(elevation.coverage),
        legs=_legs_from_points(points, start_km, ascent_threshold_m),
    )


def _legs_from_points(
    points: Sequence[Any], start_km: float, ascent_threshold_m: float
) -> list[Leg]:
    """Split a span into one-kilometre legs carrying their own climbing.

    The profile is reused rather than recomputed per leg: its bins already
    carry the threshold reference across their boundaries, so the legs sum to
    the span's ascent instead of disagreeing with it.

    Positions are absolute along the whole track, because a stop placed in a
    plan is read against the track and not against the day.
    """
    profile = elevation_profile(points, bin_km=1.0, threshold_m=ascent_threshold_m)
    if profile is None:
        # No elevation anywhere in the span. One leg with unknown climbing says
        # exactly that; a kilometre-by-kilometre list of unknowns would not.
        return [
            Leg(from_km=start_km, to_km=start_km + path_length_m(points) / 1000.0, ascent_m=None)
        ]
    return [
        Leg(
            from_km=start_km + bin_.from_km,
            to_km=start_km + bin_.to_km,
            ascent_m=bin_.ascent_m,
        )
        for bin_ in profile.bins
    ]


def _span_findings(elevation_coverage: float) -> list[Issue]:
    """Report elevation gaps that make the derived ascent incomplete.

    These use the same codes as ``inspect-route`` so that a caller reading the
    issue list needs only one vocabulary.
    """
    if elevation_coverage == 0.0:
        return [
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No point in this span carries elevation. The ascent is unknown, so the "
                    "riding time excludes any climbing penalty and is optimistic."
                ),
            )
        ]
    if elevation_coverage < 1.0:
        return [
            Issue(
                code="partial_elevation",
                severity="warning",
                message=(
                    f"Only {elevation_coverage:.1%} of points in this span carry elevation, "
                    "so the ascent and the riding time are understated."
                ),
                detail={"coverage": elevation_coverage},
            )
        ]
    return []


def _add_save_worker_result(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "save-worker-result",
        "Check a research worker's output against the WorkerResult model and save it in a run.",
    )
    parser.add_argument("result", help="Path to the worker result JSON to save.")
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
    """
    run = open_run(args.run)
    result = WorkerResult.model_validate_json(Path(args.result).read_text(encoding="utf-8"))

    issues = _worker_result_issues(result)
    if any(issue.severity == "error" for issue in issues):
        return Result.from_issues(
            "save-worker-result",
            (
                f"Refused to save {result.worker!r}'s result: its citations do not resolve "
                "within it. Nothing was written."
            ),
            None,
            issues,
        )

    previous = _worker_result_count(run.path, result.worker)
    relative = f"workers/{_slug(result.worker)}-{previous + 1}.json"
    path = run.write_json(relative, result.model_dump(mode="json"))
    run.update_manifest()

    message = (
        f"Saved {result.worker!r}'s result for {result.task!r}: "
        f"{len(result.candidates)} candidates, {len(result.sources)} sources, "
        f"{len(result.failed_research)} unsuccessful searches."
    )
    data = {
        "path": str(path),
        "worker": result.worker,
        "task": result.task,
        "candidates": len(result.candidates),
        "sources": len(result.sources),
        "uncertainties": len(result.uncertainties),
        "failed_research": len(result.failed_research),
        "budget_note": result.budget_note,
        "note": (
            "Saving checks the result's structure and that its citations resolve. It "
            "establishes nothing about whether the research was any good."
        ),
    }
    return Result.from_issues("save-worker-result", message, data, issues)


def _worker_result_issues(result: WorkerResult) -> list[Issue]:
    """What the saved result says about itself that a reader has to know."""
    issues: list[Issue] = []
    known = {source.id for source in result.sources}

    dangling = sorted(
        {
            source_id
            for candidate in result.candidates
            for source_id in candidate.source_ids
            if source_id not in known
        }
    )
    if dangling:
        issues.append(
            Issue(
                code="worker_source_ids_resolve",
                severity="error",
                message=(
                    f"{len(dangling)} cited source ids are not carried in this result: "
                    f"{', '.join(dangling)}. A citation pointing at nothing is worse than "
                    "no citation."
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


def _worker_result_count(run_path: Path, worker: str) -> int:
    """How many results this worker has already saved in the run."""
    return len(list((run_path / "workers").glob(f"{_slug(worker)}-*.json")))


def _slug(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "worker"


def _add_save_plan(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "save-plan",
        "Check a plan against the Plan model and save it as the next version in a run.",
    )
    parser.add_argument("plan", help="Path to the plan JSON to save.")
    parser.add_argument(
        "--day",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A day built by assemble-day, repeatable, in riding order. The days are read "
            "from these files rather than from the plan, so a day's figures reach the plan "
            "without passing through anyone's hands. A plan that also lists days of its own "
            "is refused: two sources for one field is how they come to disagree."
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

    if args.day:
        if document.get("days"):
            return Result.input_error(
                "save-plan",
                "plan_days_given_twice",
                "The plan file already lists days and --day was given as well. Remove the "
                "days from the plan: a day belongs to the file assemble-day wrote, and two "
                "sources for one field is how they come to disagree.",
            )
        days = []
        for name in args.day:
            try:
                days.append(json.loads(Path(name).read_text(encoding="utf-8")))
            except (OSError, ValueError) as exc:
                return Result.input_error(
                    "save-plan", "day_unreadable", f"Could not read the day from {name}: {exc}"
                )
        document["days"] = days

    submitted = Plan.model_validate(document)

    previous = _plan_versions(run.path)
    version = (previous[-1] if previous else 0) + 1
    plan = submitted.model_copy(update={"version": version, "created_at": datetime.now(UTC)})

    relative = f"plans/plan-v{version}.json"
    path = run.write_json(relative, plan.model_dump(mode="json"))
    run.update_manifest()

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

    message = f"Saved version {version} of {plan.title!r} with {len(plan.days)} days to {path}."
    data = {
        "path": str(path),
        "version": version,
        "previous_versions": previous,
        "title": plan.title,
        "days": len(plan.days),
        "created_at": plan.created_at.isoformat() if plan.created_at else None,
        "day_files": list(args.day or []),
        "note": (
            "Saving checks the plan's structure, not its truth. Run validate-plan for the "
            "constraint and consistency checks."
        ),
    }
    return Result.from_issues("save-plan", message, data, issues)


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
    parser = _add_command(
        subparsers,
        "validate-plan",
        "Check a saved plan against its own recorded data and constraints.",
    )
    parser.add_argument("plan", help="Path to a plan JSON file.")
    parser.add_argument("--flat-speed-kmh", type=float, default=DEFAULT_FLAT_SPEED_KMH)
    parser.add_argument(
        "--ascent-penalty-h-per-1000m",
        type=float,
        default=DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    )
    _add_run_option(parser)
    parser.set_defaults(handler=_handle_validate_plan)


def _handle_validate_plan(args: argparse.Namespace) -> Result:
    plan = Plan.model_validate_json(Path(args.plan).read_text(encoding="utf-8"))
    report = validate_plan(
        plan,
        speed_model=SpeedModel(
            flat_speed_kmh=args.flat_speed_kmh,
            ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
        ),
    )

    passed = sum(1 for check in report.checks if check.status == "pass")
    message = (
        f"Validated {len(plan.days)} days of {plan.title!r}: "
        f"{passed} of {len(report.checks)} checks passed."
    )
    return Result.from_issues("validate-plan", message, report.to_dict(), report.issues())


def _add_export_days(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "export-days",
        "Split a GPX track into one file per riding day at the given boundaries.",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--boundaries-km",
        required=True,
        help=(
            "Comma-separated cumulative distances where days end, excluding the start and "
            "the end of the track. Example: 62,124"
        ),
    )
    parser.add_argument("--out-dir", required=True, help="Directory to write the day files into.")
    parser.add_argument("--name-prefix", default="day", help="Filename prefix (default: day).")
    _add_run_option(parser)
    parser.set_defaults(handler=_handle_export_days)


def _handle_export_days(args: argparse.Namespace) -> Result:
    track = load_track(args.gpx)
    boundaries = _parse_boundaries(args.boundaries_km)

    total_km = path_length_m(track.points) / 1000.0
    beyond = [km for km in boundaries if km >= total_km]
    if beyond:
        raise ValueError(
            f"Boundaries {beyond} are at or past the track length of {total_km:.1f} km."
        )

    cuts = [0.0, *boundaries, total_km]
    out_dir = Path(args.out_dir)

    exports: list[dict[str, Any]] = []
    for index, (start_km, end_km) in enumerate(itertools.pairwise(cuts), start=1):
        points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
        path = write_gpx(
            points,
            out_dir / f"{args.name_prefix}-{index}.gpx",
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
        "boundary_note": (
            "Day boundaries snap to the nearest recorded track point, so exported "
            "distances differ slightly from the requested boundaries."
        ),
        "days": exports,
    }
    message = (
        f"Wrote {len(exports)} day files to {out_dir} covering {total_km:.1f} km. "
        "Boundaries snap to the nearest recorded track point."
    )
    return Result.ok("export-days", message, data)


def _add_new_run(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "new-run",
        "Create a timestamped run directory and copy the inputs into it.",
    )
    parser.add_argument(
        "--slug",
        default=None,
        help="Short name for the run (default: the track filename).",
    )
    parser.add_argument("--request", default=None, help="Path to a request JSON file.")
    parser.add_argument("--track", default=None, help="Path to the GPX track.")
    parser.add_argument("--runs-dir", default=DEFAULT_RUNS_DIR)
    parser.set_defaults(handler=_handle_new_run)


def _git_output(package_dir: Path, *arguments: str) -> str | None:
    """One git command's stdout, or ``None`` if it could not be run."""
    try:
        finished = subprocess.run(
            ["git", *arguments],
            cwd=package_dir,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return finished.stdout if finished.returncode == 0 else None


def _source_provenance() -> tuple[str | None, bool | None]:
    """The commit this code was run from, and whether its tree was modified.

    Both are unknown outside a checkout: a deployed package has no repository
    to ask, and `tool_version` identifies the code in that case. Unknown is
    reported as unknown (D-04); nothing here guesses a commit.

    The lookup is anchored to this package's own directory, not the process
    working directory. A call made from inside an unrelated repository would
    otherwise record that repository's commit, and a provenance that is wrong
    is worse than one that is absent, because nothing later can tell.
    """
    package_dir = Path(__file__).resolve().parent
    toplevel = _git_output(package_dir, "rev-parse", "--show-toplevel")
    if toplevel is None or not package_dir.is_relative_to(Path(toplevel.strip())):
        return None, None
    commit = _git_output(package_dir, "rev-parse", "HEAD")
    status = _git_output(package_dir, "status", "--porcelain")
    if commit is None or status is None:
        return None, None
    return commit.strip(), bool(status.strip())


def _handle_new_run(args: argparse.Namespace) -> Result:
    slug = args.slug
    if slug is None:
        if args.track is None:
            raise ValueError("Pass --slug, or --track to name the run after the track.")
        slug = slug_for_track(args.track)

    source_commit, source_dirty = _source_provenance()
    run = create_run(
        slug=slug,
        runs_dir=args.runs_dir,
        request_path=args.request,
        track_path=args.track,
        source_commit=source_commit,
        source_dirty=source_dirty,
    )
    data = {
        "run_id": run.run_id,
        "path": str(run.path),
        "status": "in_progress",
        "input_dir": str(run.input_dir),
        "exports_dir": str(run.exports_dir),
        "workers_dir": str(run.workers_dir),
        "manifest": str(run.manifest_path),
        "events": str(run.events_path),
        "notes": str(run.notes_path),
    }
    message = (
        f"Created run {run.run_id} at {run.path}. "
        "Pass --run to record later calls in its event log."
    )
    return Result.ok("new-run", message, data)


# The steps of the trip-planning procedure, so a note says which part of
# planning it belongs to, plus "lesson" for an observation worth carrying
# beyond this run.
NOTE_PHASES = (
    "request",
    "route",
    "discovery",
    "stages",
    "research",
    "schedule",
    "validation",
    "report",
    "correction",
    "lesson",
)


def _add_append_note(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "append-note",
        "Append a working note to the run's notes.md and its event log.",
    )
    parser.add_argument(
        "--phase", required=True, choices=NOTE_PHASES, help="Which step this note belongs to."
    )
    parser.add_argument(
        "--text",
        required=True,
        help=(
            "The note. Record why a decision was made, what was rejected, and what is still "
            "unresolved. Anything the plan depends on belongs in the plan as well."
        ),
    )
    _add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_append_note)


def _handle_append_note(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    event = run.append_note(phase=args.phase, text=args.text)

    data = {
        "run_id": run.run_id,
        "notes": str(run.notes_path),
        "phase": args.phase,
        "seq": event["seq"],
    }
    issues = []
    if args.phase == "lesson":
        issues.append(
            Issue(
                code="lesson_not_yet_promoted",
                severity="info",
                message=(
                    "Recorded in this run only. A lesson that should change how planning works "
                    "has to be promoted into docs/trip-planning/lessons.md by a person."
                ),
            )
        )
    return Result.from_issues(
        "append-note",
        f"Appended a {args.phase} note to {run.notes_path}.",
        data,
        issues,
    )


def _add_close_run(subparsers: Any) -> None:
    parser = _add_command(
        subparsers,
        "close-run",
        "Record that a run is finished, and whether it completed or was abandoned.",
    )
    parser.add_argument(
        "--status",
        required=True,
        choices=("complete", "abandoned"),
        help="How the run ended. A run stays in_progress until this is set.",
    )
    _add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_close_run)


def _handle_close_run(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    manifest = close_run(run, status=args.status)

    data = {
        "run_id": run.run_id,
        "status": manifest["status"],
        "closed_at": manifest["closed_at"],
        "artifacts": manifest["artifacts"],
    }
    return Result.ok(
        "close-run",
        f"Closed run {run.run_id} as {manifest['status']} with "
        f"{len(manifest['artifacts'])} artifacts.",
        data,
    )


def _parse_time(value: str) -> time:
    """Parse an HH:MM start time."""
    try:
        return time.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Could not parse time {value!r}; expected HH:MM.") from None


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


def _emit(data: Any) -> None:
    """Write the response to stdout.

    Errors go to stdout alongside successes, so a caller parses one stream
    whatever the outcome. ``default=str`` renders dates and times.
    """
    json.dump(data, sys.stdout, indent=2, ensure_ascii=False, default=str)
    sys.stdout.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())
