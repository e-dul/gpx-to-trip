"""The subcommands that budget, assemble and propose areas for one day."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from datetime import time
from math import ceil
from pathlib import Path
from typing import Any

from . import research
from .assemble import SCHEDULE_ONLY_STOP_FIELDS, assemble_day, schedule_payload
from .cli_support import add_command, add_run_option, call_parameters, outside_run_issues
from .day import DaySpan, track_span
from .geo import DEFAULT_ASCENT_THRESHOLD_M
from .models import DailyLimits, DayJudgement, PlannedStop, RequestRecord, StopSpan
from .pacing import (
    DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    DEFAULT_BUFFER_H,
    DEFAULT_FLAT_SPEED_KMH,
    TripPacing,
    trip_pacing,
)
from .result import Issue, Result
from .route_table import (
    DEFAULT_DENSITY_CORE_FACTOR,
    DensityWindow,
    density_bins_from_rows,
    density_scan,
)
from .runs import Run, document_read, inputs_outside, open_run
from .schedule import (
    Leg,
    StopAddition,
    StopPlan,
    derive_stop_plan,
    evaluate_day,
)
from .stops import discovered_places
from .weights import CANDIDATE_WEIGHTS, bin_candidate_weights

__all__ = ["add_subcommands"]


def _add_evaluate_day(subparsers: Any) -> None:
    parser = add_command(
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
    parser.add_argument(
        "--stop-addition",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A stop document whose stops are added to the day's stop time beside its "
            "budget, repeatable: one file per stop the rule does not derive, such as a "
            "researched visit. The budget keeps its own derivation. Each stop's notes are "
            "read as what placed it, and the same file goes to assemble-day --stops, so "
            "its minutes are stated once rather than retyped into a total."
        ),
    )
    parser.add_argument(
        "--buffer-hours",
        type=float,
        default=None,
        help=f"Override the trip's buffer, in hours (default: {DEFAULT_BUFFER_H}).",
    )
    parser.add_argument(
        "--avg-speed-kmh",
        type=float,
        default=None,
        help=(
            "The average speed the rider says they ride at, in km/h. It **replaces** the "
            "speed model rather than tuning it: the riding time is the distance at that "
            "average and the climbing carries no penalty on top, because a rider's own "
            "average over their own terrain already contains it. The day says which model "
            "produced its figures. Omit it and the average the rider stated in the run's "
            "request applies (D-54); where they stated none, distance and ascent are read "
            "against the project's own uncalibrated parameters (A-05). Given while the "
            "request states a different average, it is used and a warning says so."
        ),
    )
    parser.add_argument(
        "--flat-speed-kmh",
        type=float,
        default=None,
        help=f"Override the default model's flat speed (default: {DEFAULT_FLAT_SPEED_KMH}).",
    )
    parser.add_argument(
        "--ascent-penalty-h-per-1000m",
        type=float,
        default=None,
        help=(
            "Override the default model's climbing penalty "
            f"(default: {DEFAULT_ASCENT_PENALTY_H_PER_1000M})."
        ),
    )
    parser.add_argument("--preferred-distance-km", type=float, default=None)
    parser.add_argument("--max-distance-km", type=float, default=None)
    parser.add_argument("--max-ascent-m", type=float, default=None)
    parser.add_argument("--max-duration-h", type=float, default=None)
    # Required, unlike the other calculation tools: this call writes the
    # schedule the rest of the day is built on, and a document has nowhere to
    # go without a run (task 4; D-02d).
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_evaluate_day)


def _handle_evaluate_day(args: argparse.Namespace) -> Result:
    span = _day_span(args)
    run = open_run(args.run)

    # The trip's pacing comes from the run's request, so a day is paced at the
    # rider's own average without the agent retyping it (D-54). A flag is still
    # an override, and the day's assumptions say which figure came from where.
    request_read = document_read(run, "request-record")
    try:
        request = (
            RequestRecord.model_validate_json(request_read.path.read_text(encoding="utf-8")).request
            if request_read.path is not None
            else None
        )
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "evaluate-day",
            "request_unreadable",
            f"Could not read the run's request record {request_read.path}: {exc}",
        )
    pacing = trip_pacing(
        request,
        avg_speed_kmh=args.avg_speed_kmh,
        flat_speed_kmh=args.flat_speed_kmh,
        ascent_penalty_h_per_1000m=args.ascent_penalty_h_per_1000m,
        buffer_h=args.buffer_hours,
    )

    # A stated stop budget is a decision; only a silence is filled in.
    stop_plan: StopPlan | None = None
    if args.stop_minutes is None:
        stop_plan = derive_stop_plan(span.legs, pacing)

    try:
        additions = _stop_additions(args.stop_addition)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "evaluate-day", "stop_addition_unreadable", f"Could not read a stop addition: {exc}"
        )

    schedule = evaluate_day(
        day=args.day,
        start_time=_parse_time(args.start_time),
        distance_km=span.distance_km,
        ascent_m=span.ascent_m,
        stop_minutes=0.0 if args.stop_minutes is None else args.stop_minutes,
        stop_plan=stop_plan,
        stop_additions=additions,
        # The ride's own ends, so a stop with no riding on one side of it is an
        # activity at one end of the day rather than a break in it (D-39).
        ride_from_km=span.legs[0].from_km if span.legs else None,
        ride_to_km=span.legs[-1].to_km if span.legs else None,
        pacing=pacing,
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

    if additions:
        data["stop_additions_from"] = list(args.stop_addition)

    finish = schedule.finish_time
    if schedule.finish_date_offset_days:
        finish += f" (+{schedule.finish_date_offset_days} day)"
    added = (
        f" Stop time is {schedule.stop_budget_minutes:.0f} min of budget plus "
        f"{len(additions)} addition(s) of {schedule.stop_addition_minutes:.0f} min."
        if additions
        else ""
    )
    if schedule.off_ride_time_h:
        added += (
            f" {schedule.off_ride_time_h * 60:.0f} min of that is off the bike before or "
            f"after the ride, outside the riding day above; the rider is done about "
            f"{schedule.day_end_time}."
        )
    # The budget in the first sentence is the one the finish time belongs to:
    # the day the rider rides. They are the same figure unless something is
    # done off the bike at one end of it (D-39), and the sentence after says so.
    message = (
        f"Day {schedule.day}: {schedule.distance_km:.1f} km starting "
        f"{schedule.start_time}, finishing about {finish} on a "
        f"{schedule.riding_day_h:.1f} h budget.{added}"
    )
    # The tool writes its own schedule. It used to exist only because the
    # caller redirected stdout, which made the one document a day's arithmetic
    # rests on the only one nothing in the run had written -- and a second
    # evaluation, the visit re-run, a second redirect over the same path
    # (D-02d). Each evaluation is now a numbered document of its own.
    parameters = call_parameters(
        args,
        "day",
        "start_time",
        "gpx",
        "from_km",
        "to_km",
        "distance_km",
        "ascent_m",
        "stop_minutes",
        "stop_addition",
        "buffer_hours",
        "avg_speed_kmh",
        "flat_speed_kmh",
        "ascent_penalty_h_per_1000m",
        "preferred_distance_km",
        "max_distance_km",
        "max_ascent_m",
        "max_duration_h",
    )
    data["parameters"] = parameters
    data["request_record"] = request_read.to_dict()
    document = run.write_document(
        "schedule",
        data,
        directory="plans",
        discriminator=f"day-{args.day}",
        parameters=parameters,
        # The request version this day was paced from, so a day built before a
        # correction can be seen to be (slice 7e, § Order).
        derived_from=[request_read.path] if request_read.path is not None else [],
    )
    data["artifact"] = str(document.path)
    data["evaluation"] = document.number
    message += f" Written to {document.relative}."
    return Result.from_issues(
        "evaluate-day",
        message,
        data,
        [*_pacing_issues(pacing, request_read.path), *span.findings, *schedule.violations],
    )


def _pacing_issues(pacing: TripPacing, request_path: Path | None) -> list[Issue]:
    """Say where a flag replaced a figure the rider stated.

    The flag is honoured -- it is an override, and the agent may have a reason
    -- but a day paced other than at the rider's own figure is one a variant
    built from the request would disagree with, so it is never silent.
    """
    return [
        Issue(
            code="pacing_flag_overrides_request",
            severity="warning",
            message=(
                f"--{parameter.replace('_', '-')} replaced the {stated:g} the rider stated in "
                f"{request_path}. This day is paced at the flag's figure, and a day built from "
                "the request alone would be paced at the rider's."
            ),
            detail={
                "parameter": parameter,
                "stated": stated,
                "used": getattr(pacing.speed, parameter, None),
            },
        )
        for parameter, stated in pacing.overridden.items()
    ]


def _stop_additions(paths: list[str] | None) -> list[StopAddition]:
    """Read the day's stop additions from the stop documents they are stated in.

    A document here is the same thing `assemble-day --stops` takes, so a
    visit's minutes are stated once and read twice rather than retyped into a
    total (D-02c): the day's stop time then covers the stops it holds by
    construction, which is what assemble-day refuses a day for missing.

    A stop with no note is refused rather than added. The point of an addition
    is that the day can say where its minutes came from, and minutes with
    nothing behind them are the provenance this mode exists to keep.
    """
    additions: list[StopAddition] = []
    for name in paths or []:
        document = json.loads(Path(name).read_text(encoding="utf-8"))
        payload = document.get("data", document) if isinstance(document, dict) else document
        entries = payload.get("stops") if isinstance(payload, dict) else None
        if not isinstance(entries, list) or not entries:
            raise ValueError(
                f"{name} carries no 'stops' list, so there is nothing to add to the day."
            )
        for entry in entries:
            # The same document is read by match-stops, where a decided stop
            # names the place it was placed against (D-40). Those fields are
            # the join and not part of a planned stop, so they are dropped
            # here exactly as assemble-day drops them.
            kept = (
                {key: value for key, value in entry.items() if key not in SCHEDULE_ONLY_STOP_FIELDS}
                if isinstance(entry, dict)
                else entry
            )
            stop = PlannedStop.model_validate(kept)
            if stop.notes is None or not stop.notes.strip():
                raise ValueError(
                    f"the stop {stop.name!r} in {name} has no notes, so nothing says what "
                    "put it in the day. Add a note saying what placed it; a day's stop "
                    "time carries where each of its minutes came from."
                )
            additions.append(
                StopAddition(
                    name=stop.name,
                    minutes=stop.duration_min,
                    placed_by=stop.notes,
                    at_km=stop.at_km,
                    source_ids=list(stop.source_ids),
                )
            )
    return additions


def _day_span(args: argparse.Namespace) -> DaySpan:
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
        return DaySpan(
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

    return track_span(
        gpx=args.gpx,
        from_km=args.from_km,
        to_km=args.to_km,
        ascent_threshold_m=args.ascent_threshold_m,
    )


def _parse_time(value: str) -> time:
    """Parse an HH:MM start time."""
    try:
        return time.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Could not parse time {value!r}; expected HH:MM.") from None


def _add_assemble_day(subparsers: Any) -> None:
    parser = add_command(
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
    add_run_option(parser, required=True)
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
    # The schedule and the stops are documents this run writes, so one taken
    # from another run is a provenance break rather than a choice; a judgement
    # the agent wrote by hand may legitimately live elsewhere (task 10, D-28).
    outside = inputs_outside(
        run,
        [
            ("schedule", args.schedule),
            ("judgement", args.judgement),
            *(("stops", name) for name in args.stops or []),
        ],
    )
    issues = [
        *built.issues,
        *outside_run_issues("assemble-day", outside, str(run.path)),
    ]
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues("assemble-day", "Nothing was assembled.", None, issues)

    # A revision, not another call: `day-<n>-v<N>` supersedes the day it
    # revises, and the row says which documents it was assembled from, which is
    # what lets the manifest map a plan version back to them (7d-2, 7d-3).
    document = run.write_revision(
        "day",
        built.day.model_dump(mode="json"),
        directory="plans",
        discriminator=str(built.day.day),
        parameters=call_parameters(args, "schedule", "stops", "judgement", "start_km", "end_km"),
        derived_from=_inside_the_run(run, [args.schedule, *(args.stops or []), args.judgement]),
    )
    version = document.number
    path = document.path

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


# How long a rider is assumed to spend looking at one thing, used only to turn
# an allowance into the number of candidates that could fill it. Not a claim
# about any particular place: it exists so the occupancy bound is stated in the
# unit of the decision rather than as a count nothing justifies.
DEFAULT_LOOK_MINUTES = 10.0


# The allowance an area stop is proposed for. An input, not a derivation: how
# long a rider wants to wander is theirs to say, and the density only answers
# whether the stretch can absorb it.
DEFAULT_AREA_ALLOWANCE_MIN = 60.0


def _add_propose_areas(subparsers: Any) -> None:
    parser = add_command(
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
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_propose_areas)


def _handle_propose_areas(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    if args.look_min <= 0:
        return Result.input_error(
            "propose-areas", "look_min_invalid", "--look-min must be positive."
        )

    bins_read = document_read(run, "route-bins", args.bins)
    bins_path = bins_read.path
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
        bins = density_bins_from_rows(table["bins"])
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
    researched_in_score: dict[str, Any] | None = None
    places_read = document_read(run, "places", args.places)
    places_path = places_read.path
    try:
        discovered = discovered_places(places_path) if places_path is not None else None
    except (OSError, ValueError):
        discovered = None
    if discovered is None:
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
        # One weight is used at both places a candidate is weighed (D-32), so
        # the research component reaches a window score as well as a match.
        weighed = research.Researched.empty()
        research_path = research.latest_merged_candidates(run.path)
        if research_path is not None:
            try:
                weighed = research.researched_from(research_path)
            except (OSError, ValueError):
                weight_issues.append(
                    Issue(
                        code="window_score_ignores_research",
                        severity="warning",
                        message=(
                            f"The run's research at {research_path} could not be read, so "
                            "each window's score weighs the candidates' tags alone. A "
                            "window holding a researched candidate scores the same here as "
                            "one that does not."
                        ),
                        detail={"merged_candidates": str(research_path)},
                    )
                )
        weights = bin_candidate_weights(
            discovered.places, args.category, bins, researched=weighed.references
        )
        weights_from = str(places_path)
        researched_in_score = weighed.to_dict(research_path)

    outside = inputs_outside(run, [("bins", args.bins), ("places", args.places)])
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(
            "propose-areas",
            "Nothing was proposed.",
            None,
            outside_run_issues("propose-areas", outside, str(run.path)),
        )

    scan = density_scan(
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
                per_km=None if window.per_km is None else round(window.per_km, 2),
                unknown_km=[list(span) for span in window.unknown_km],
                per_km2=_density_per_km2(window, radius_m),
                peak_ratio=round(window.peak_ratio, 2),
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
            )
            + _unknown_edge_note(window),
        }
        for window in windows
    ]

    data = {
        "category": args.category,
        "bins": str(bins_path),
        # Which documents this proposal rests on, as the run named them: a
        # figure in it is re-derivable only against the pass it was read from
        # (7d-1).
        "bins_read": bins_read.to_dict(),
        "places_read": places_read.to_dict(),
        "allowance_min": args.allowance_min,
        "rule": {
            "core_factor": args.core_factor,
            "candidate_weights": dict(CANDIDATE_WEIGHTS) if weights is not None else None,
            "weights_from": weights_from,
            "research": researched_in_score,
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
                "per_km": None if window.per_km is None else round(window.per_km, 2),
                "unknown_km": [list(span) for span in window.unknown_km],
                "reason": (
                    f"Reached the core of {scan.core_per_km:.1f}/km but holds {window.count} "
                    f"candidates, under the {min_candidates} that would fill "
                    f"{args.allowance_min:.0f} minutes at {args.look_min:.0f} each."
                ),
            }
            for window in scan.rejected
        ],
    }
    # The three figures that distinguish one call from another are in the
    # document and in its manifest row, not in its name: a second call at a
    # different core factor is another numbered proposal beside this one
    # rather than a replacement of it (7d-1).
    parameters = call_parameters(
        args, "category", "core_factor", "allowance_min", "look_min", "bins", "places"
    )
    data["parameters"] = parameters
    areas_doc = run.write_document(
        "areas",
        data,
        directory="plans",
        discriminator=args.category,
        parameters=parameters,
        derived_from=[
            read.row["path"]
            for read in (bins_read, places_read)
            if read.row is not None and read.row.get("path")
        ],
    )
    data["artifact"] = str(areas_doc.path)
    data["proposal"] = areas_doc.number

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
            f"{area['span']['count']} "
            + (
                "(per km unknown: the span has no length)"
                if area["span"]["per_km"] is None
                else f"({area['span']['per_km']:.0f}/km)"
            )
            + (", bounded by an uncounted kilometre" if area["span"]["unknown_km"] else "")
            for area in areas
        )
        message = f"{len(areas)} area(s) for a {args.allowance_min:.0f} min allowance: {message}."
    return Result.from_issues(
        "propose-areas",
        message,
        data,
        [*weight_issues, *outside_run_issues("propose-areas", outside, str(run.path))],
    )


def _unknown_edge_note(window: DensityWindow) -> str:
    """What a window bounded by an uncounted kilometre has to say about its span.

    The count is measured over the span it states; what is not measured is
    where the stretch ends, because the search never returned a figure for the
    kilometre next to it. Saying so is the difference between a route that
    thins out and one nobody counted (D-04).
    """
    if window.span_measured:
        return ""
    edges = ", ".join(f"km {start:.1f}-{end:.1f}" for start, end in window.unknown_km)
    return (
        f" The span stops at {edges}, where {window.category} was never counted, so the "
        "count is a floor over a stretch that may run further rather than a complete one."
    )


def _density_per_km2(window: DensityWindow, radius_m: float | None) -> float | None:
    """The area figure, or None where the radius this category was searched at is unknown."""
    if radius_m is None:
        return None
    value = window.per_km2(radius_m)
    return None if value is None else round(value, 2)


def _inside_the_run(run: Run, given: Sequence[str | None]) -> list[str]:
    """The paths among ``given`` that are documents of this run.

    A ``derived_from`` entry names a document of this run only (7d-4), and a
    caller may legitimately pass one from outside it -- which the containment
    check reports separately. What cannot happen is a provenance claim naming
    a path no reader of this run can follow.
    """
    inside = []
    for name in given:
        if not name:
            continue
        try:
            inside.append(str(Path(name).resolve().relative_to(run.path.resolve())))
        except ValueError:
            continue
    return inside


def _bin_source_ids(run: Run, category: str) -> list[str]:
    """The discovery sources for ``category`` that this run recorded.

    An area's count has to be traceable to the pass that produced it, which is
    what ``area_stops_name_their_density`` fails a plan for omitting.
    """
    register = document_read(run, "sources")
    if register.path is None:
        return []
    try:
        recorded = json.loads(register.path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return sorted(
        source["id"]
        for source in recorded
        if str(source.get("id", "")).startswith(f"osm-{category}-")
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_evaluate_day(subparsers)
    _add_assemble_day(subparsers)
    _add_propose_areas(subparsers)
