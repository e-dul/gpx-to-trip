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
import sys
from collections.abc import Sequence
from datetime import time
from pathlib import Path
from typing import Any, NoReturn

from pydantic import ValidationError

from . import __version__
from .geo import DEFAULT_ASCENT_THRESHOLD_M, path_length_m
from .gpx_io import GpxError, load_track, slice_points, write_gpx
from .models import DailyLimits, Plan
from .result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK, Result
from .route import DEFAULT_GAP_THRESHOLD_M, inspect_route
from .runs import DEFAULT_RUNS_DIR, create_run
from .schedule import (
    DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    SpeedModel,
    evaluate_day,
)
from .validate import validate_plan

__all__ = ["EXIT_CHECKS_FAILED", "EXIT_INPUT_ERROR", "EXIT_OK", "main"]


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the ``gpx-to-trip`` console script."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    command = args.command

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

    _emit(result.to_dict())
    return result.exit_code


class _JsonArgumentParser(argparse.ArgumentParser):
    """An argument parser that reports usage errors in the response envelope.

    Argparse writes plain text to stderr and exits 2, which would break the
    promise that every invocation prints one JSON object to stdout.
    """

    def error(self, message: str) -> NoReturn:
        result = Result.input_error(self.prog, "invalid_arguments", message)
        _emit(result.to_dict())
        raise SystemExit(EXIT_INPUT_ERROR)


def _build_parser() -> argparse.ArgumentParser:
    parser = _JsonArgumentParser(
        prog="gpx-to-trip",
        description="Deterministic route, schedule, validation, and export tools.",
    )
    parser.add_argument("--version", action="version", version=f"gpx-to-trip {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    _add_inspect_route(subparsers)
    _add_evaluate_day(subparsers)
    _add_validate_plan(subparsers)
    _add_export_days(subparsers)
    _add_new_run(subparsers)

    return parser


def _add_inspect_route(subparsers: Any) -> None:
    parser = subparsers.add_parser(
        "inspect-route",
        help="Summarise a GPX track and report input data-quality findings.",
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
    parser.set_defaults(handler=_handle_inspect_route)


def _handle_inspect_route(args: argparse.Namespace) -> Result:
    track = load_track(args.gpx)
    summary = inspect_route(
        track,
        ascent_threshold_m=args.ascent_threshold_m,
        gap_threshold_m=args.gap_threshold_m,
    )

    # The findings are the issues; carrying them in data as well would mean
    # maintaining two copies of the same list.
    data = summary.to_dict()
    data.pop("findings")

    ascent = (
        f"{summary.ascent_m:.0f} m ascent"
        if summary.elevation_coverage
        else "ascent unknown (no elevation data)"
    )
    message = (
        f"{summary.name or 'Route'}: {summary.distance_km:.1f} km, {ascent}, "
        f"{summary.point_count} points."
    )
    return Result.from_issues("inspect-route", message, data, summary.findings)


def _add_evaluate_day(subparsers: Any) -> None:
    parser = subparsers.add_parser(
        "evaluate-day",
        help="Build the time budget for one riding day and check it against limits.",
    )
    parser.add_argument("--day", type=int, default=1, help="Day number (default: 1).")
    parser.add_argument(
        "--start-time", required=True, help="Start time as HH:MM. Required: no default is assumed."
    )
    parser.add_argument("--distance-km", type=float, required=True)
    parser.add_argument(
        "--ascent-m",
        type=float,
        default=None,
        help="Omit when the ascent is unknown; it is not treated as zero.",
    )
    parser.add_argument("--stop-minutes", type=float, default=0.0)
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
    parser.set_defaults(handler=_handle_evaluate_day)


def _handle_evaluate_day(args: argparse.Namespace) -> Result:
    schedule = evaluate_day(
        day=args.day,
        start_time=_parse_time(args.start_time),
        distance_km=args.distance_km,
        ascent_m=args.ascent_m,
        stop_minutes=args.stop_minutes,
        buffer_h=args.buffer_hours,
        speed_model=SpeedModel(
            flat_speed_kmh=args.flat_speed_kmh,
            ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
        ),
        limits=DailyLimits(
            preferred_distance_km=args.preferred_distance_km,
            max_distance_km=args.max_distance_km,
            max_ascent_m=args.max_ascent_m,
            max_day_duration_h=args.max_duration_h,
        ),
    )
    data = schedule.to_dict()
    data.pop("violations")

    finish = schedule.finish_time
    if schedule.finish_date_offset_days:
        finish += f" (+{schedule.finish_date_offset_days} day)"
    message = (
        f"Day {schedule.day}: {schedule.distance_km:.1f} km starting "
        f"{schedule.start_time}, finishing about {finish} on a "
        f"{schedule.total_time_h:.1f} h budget."
    )
    return Result.from_issues("evaluate-day", message, data, schedule.violations)


def _add_validate_plan(subparsers: Any) -> None:
    parser = subparsers.add_parser(
        "validate-plan",
        help="Check a saved plan against its own recorded data and constraints.",
    )
    parser.add_argument("plan", help="Path to a plan JSON file.")
    parser.add_argument("--flat-speed-kmh", type=float, default=DEFAULT_FLAT_SPEED_KMH)
    parser.add_argument(
        "--ascent-penalty-h-per-1000m",
        type=float,
        default=DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    )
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
    parser = subparsers.add_parser(
        "export-days",
        help="Split a GPX track into one file per riding day at the given boundaries.",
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
    parser = subparsers.add_parser(
        "new-run",
        help="Create a timestamped run directory and copy the inputs into it.",
    )
    parser.add_argument("--slug", required=True, help="Short name for the run.")
    parser.add_argument("--request", default=None, help="Path to a request JSON file.")
    parser.add_argument("--track", default=None, help="Path to the GPX track.")
    parser.add_argument("--runs-dir", default=DEFAULT_RUNS_DIR)
    parser.set_defaults(handler=_handle_new_run)


def _handle_new_run(args: argparse.Namespace) -> Result:
    run = create_run(
        slug=args.slug,
        runs_dir=args.runs_dir,
        request_path=args.request,
        track_path=args.track,
    )
    data = {
        "run_id": run.run_id,
        "path": str(run.path),
        "input_dir": str(run.input_dir),
        "exports_dir": str(run.exports_dir),
        "workers_dir": str(run.workers_dir),
        "manifest": str(run.manifest_path),
    }
    return Result.ok("new-run", f"Created run {run.run_id} at {run.path}.", data)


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
