"""The subcommand that proposes stage variants for the whole route (procedure §4)."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import research
from .cli_support import (
    Selected,
    add_command,
    add_run_option,
    call_parameters,
    outside_run_issues,
    read_selected,
)
from .geo import cumulative_distances_m, point_at_km
from .gpx_io import GpxError, load_track
from .models import (
    MergedCandidates,
    RequestRecord,
    StageAdjustment,
    StageProposal,
    StageSelection,
    StageVariant,
    StopCandidates,
    TripRequest,
)
from .pacing import DEFAULT_FLAT_SPEED_KMH, TripPacing, trip_pacing
from .ranking import interval_km
from .result import Issue, Result
from .route import MAX_REPORTED_ITEMS
from .route_table import ViewBin, route_view
from .runs import DocumentRead, Run, document_read, inputs_outside, open_run
from .settlements import empty_reading
from .stages import (
    StopContext,
    adjust_variant,
    day_counts,
    detour_speed_kmh,
    minimum_days,
    overnight_areas,
    propose_variants,
    spare_time,
    summary_issues,
    with_daylight,
)
from .stops import (
    AREA_STRETCH_H,
    Discovered,
    discovered_places,
    in_reach,
    meal_food_gap,
    supplies_gaps,
    window_km,
)

__all__ = ["add_subcommands"]

COMMAND = "propose-stages"


def _track_locator(request: TripRequest):
    """The request's track as a kilometre-to-position lookup, or None where it cannot be read.

    The track is the request's own, resolved as ``save-request`` resolves it:
    the route bins carry kilometres and no coordinates, and the sun's times are
    read at a position (D-75).
    """
    try:
        points = load_track(request.track).points
    except (OSError, GpxError):
        return None
    cumulative = cumulative_distances_m(points)

    def locate(km: float) -> tuple[float, float]:
        point = point_at_km(points, cumulative, km)
        return point.lat, point.lon

    return locate


SELECT = "select-variant"
ADJUST = "adjust-variant"
QUERY_BREAK = "query-break"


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
    parser.add_argument(
        "--buffer-h",
        type=float,
        default=None,
        help=(
            "The contingency every day carries, in hours: the planner's margin for this "
            "trip, one figure for all of it (procedure §6). Recorded in each day's pacing "
            "as the call's own setting; omitted, the project's default applies. Not a "
            "rider fact, so not in the request (D-54)."
        ),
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
    if args.buffer_h is not None and args.buffer_h < 0:
        return Result.input_error(COMMAND, "buffer_invalid", "--buffer-h must not be negative.")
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
    # Where a day can end is read from overnight, fetched for any request that
    # is not a single day (slice 8b decision 8). A pass without it knows
    # nothing about where to stay, which is not the same as nowhere.
    if request.days != 1 and "overnight" not in discovered.radius_m:
        return Result.input_error(
            COMMAND,
            "overnight_not_searched",
            f"{places_read.path} did not search overnight, and this request is not a single "
            "day, so where a day can end is unknown. Run find-places-along-route again: it "
            "fetches overnight for this request.",
            detail={"places": str(places_read.path)},
        )

    candidates_read = document_read(run, "stop-candidates", args.candidates)
    candidates, notes = _candidates(candidates_read, request_read, request)
    if isinstance(candidates, Result):
        return candidates

    places = discovered.places
    pacing = trip_pacing(request, buffer_h=args.buffer_h)
    view = route_view(
        table.get("bins") or [], pacing.speed, [p for p in places if p.category == "overnight"]
    )
    if not view:
        return Result.input_error(
            COMMAND,
            "route_bins_empty",
            f"{bins_read.path} holds no bins, so there is no route to stage.",
        )
    minimum = minimum_days(view, request.limits, pacing, request.start_time_for(1))
    counts = day_counts(view[-1].to_km - view[0].from_km, request, minimum)
    variants = propose_variants(
        view,
        request,
        pacing,
        counts,
        candidates,
        StopContext(discovered, priority=tuple(request.preferences.interest_categories)),
    )
    locate = _track_locator(request)
    variants = [with_daylight(variant, request, locate) for variant in variants]
    issues = [
        *summary_issues(variants, request, counts, candidates),
        *_removed_services(variants),
        *notes,
        *containment,
    ]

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
        parameters=call_parameters(args, "request", "bins", "places", "candidates", "buffer_h"),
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
        # A summary per variant with its days as compact rows; every other
        # figure is in the document, which is sized for the next step rather
        # than for a model's context (D-02d).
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
                "readings": _readings(v, request, pacing, discovered),
                "spare_time": spare_time(v, request.limits),
                "days": _days(v),
            }
            for v in variants
        ],
    }
    return Result.from_issues(COMMAND, message, data, issues)


def _days(variant: StageVariant) -> list[dict[str, Any]]:
    """Each day of ``variant`` as the agent reads it: clock times and one row per stop.

    What slice 8's runs opened a 110-250 KB stages or adjustment document for
    with a script (docs/plan/slice-8c.md § *Top priority*), and what the agent
    quotes to the rider instead of its own arithmetic. Every figure is copied
    from the document, none is computed here -- a duration is only rounded to
    the minute and written out -- and one a stop does not carry is null. ``break_id`` is the name an adjustment and ``query-break`` give a
    rule-placed break, and null for any other stop.
    """
    characteristics = {c.day: c for c in variant.day_characteristics}
    return [_day(day, characteristics.get(day.day)) for day in variant.days]


def _day(day: Any, characteristics: Any = None) -> dict[str, Any]:
    schedule = day.schedule or {}
    return {
        "day": day.day,
        "date": day.date.isoformat() if day.date else None,
        "start_km": day.start_km,
        "end_km": day.end_km,
        "distance_km": day.distance_km,
        "ascent_m": day.ascent_m,
        "start_time": schedule.get("start_time"),
        "riding_start_time": schedule.get("riding_start_time"),
        # Buffer-free, as each stop's arrival is; finish_time and day_end_time
        # include the buffer. None for a day saved before 0.15.0.
        "end_arrival": schedule.get("end_arrival"),
        "finish_time": schedule.get("finish_time"),
        "day_end_time": schedule.get("day_end_time"),
        "riding": _duration(schedule.get("riding_time_h")),
        "stop_time": _duration(schedule.get("stop_time_h")),
        "buffer": _duration(schedule.get("buffer_h")),
        "total": _duration(schedule.get("total_time_h")),
        "sunset": (schedule.get("daylight") or {}).get("sunset"),
        "provisional": day.provisional,
        # The day's windows by the settlement they are in, each name once
        # however many categories' windows carry it (slice 8b decision 2).
        "settlements": [
            {"names": g.settlements, "km": [g.from_km, g.to_km], "categories": g.categories}
            for g in (characteristics.settlements if characteristics is not None else [])
        ],
        "stops": [_stop(stop) for stop in day.stops],
    }


def _stop(stop: Any) -> dict[str, Any]:
    placement = stop.placement
    hours = placement.hours if placement is not None else None
    return {
        "break_id": stop.break_id,
        "name": stop.name,
        "kind": stop.kind,
        "at_km": stop.at_km,
        "arrival": stop.arrival,
        "minutes": stop.duration_min,
        # Where the minutes came from (D-90): rider, source, effort or none.
        "minutes_origin": stop.minutes_origin,
        # rider, or the rule that placed it (rhythm, effort) or the decision
        # that settled it (slice 8d P1). A stop that took no place has no
        # detour_min, which is what said "position" before 0.14.0.
        "placed_by": (
            "rider"
            if stop.candidate_id is not None
            else placement.placed_by
            if placement is not None
            else None
        ),
        "purposes": stop.purposes,
        # Out and back to its place, beside its minutes and counted in the day
        # (D-86): "XYZ 15 min (5 min detour)".
        "detour_min": stop.detour_min,
        "within_stop_time": placement.within_stop_time if placement is not None else None,
        "hours": hours.reading if hours is not None else None,
        "area_km": [stop.span.from_km, stop.span.to_km] if stop.span is not None else None,
        "settlements": stop.settlements,
        # Read from the stop's own label and counts, never computed afresh.
        "settlement_reading": empty_reading(stop.settlements, stop.near),
        "alternatives": len(stop.alternatives),
    }


def _duration(hours: Any) -> dict[str, Any] | None:
    """A duration in whole minutes and as the agent quotes it, or None where it is unknown.

    The text is the code's so the agent never converts a figure itself: slice
    8's runs put "4 h 22 min" in front of the rider by hand (docs/plan/slice-8c.md).
    """
    if not isinstance(hours, int | float):
        return None
    minutes = round(hours * 60)
    whole, rest = divmod(minutes, 60)
    text = " ".join(
        part for part in (f"{whole} h" if whole else "", f"{rest} min" if rest else "") if part
    )
    return {"minutes": minutes, "text": text or "0 min"}


def _removed_services(variants: Sequence[StageVariant]) -> list[Issue]:
    """Each ``only_service_removed`` the merge produced, once, naming the variants it is in.

    Recorded in each day's placement; the response is what the agent reads
    (slice 8d task 8), and two variants sharing a day share its finding.
    """
    found: dict[tuple[int, str, str], tuple[dict[str, Any], list[str]]] = {}
    for variant in variants:
        for day in variant.days:
            for issue in ((day.schedule or {}).get("placement") or {}).get("issues") or []:
                if issue.get("code") != "only_service_removed":
                    continue
                key = (day.day, issue["detail"]["ref"], issue["detail"]["change"])
                found.setdefault(key, (issue, []))[1].append(variant.variant_id)
    return [
        Issue(
            code=issue["code"],
            severity=issue["severity"],
            message=f"Day {day} ({', '.join(ids)}): {issue['message']}",
            detail={**issue["detail"], "day": day, "variants": ids},
        )
        for (day, _, _), (issue, ids) in found.items()
    ]


def _readings(
    variant: StageVariant, request: TripRequest, pacing: TripPacing, discovered: Discovered
) -> list[dict[str, Any]]:
    """What the agent has to put to the rider at §4.1, one line each.

    ``stop`` (slice 7b, D-65): a rule-placed break with a kilometre to move to,
    or a rider's stop whose place does not serve its purpose -- a stop that is
    not an area and carries alternatives. An area break's alternatives are its
    options, already the stop; the alternatives themselves are in the document.

    ``meal_in_food_gap`` (slice 8d decision 7): a stop serving the meal whose
    merge window holds no food -- the rider is asked the meal's time or place,
    with the nearest food either way. Whatever the request says: a meal needs
    food, and the window is A-18's quarter hour at the trip's pace.

    ``supplies_gap`` (D-88): where the request is silent on resupply, a day's
    stretch with no shop longer than its stop rhythm -- ``break_every``'s
    interval, else an hour's riding at the trip's flat pace, the effort
    model's mark spacing (A-12). A rider who stated ``resupply_every`` said
    what they want, and the day's backups answer it.
    """
    found: list[dict[str, Any]] = []
    for day in variant.days:
        for stop in day.stops:
            if stop.span is not None or not stop.alternatives:
                continue
            found.append(
                {
                    "reading": "stop",
                    "day": day.day,
                    "stop": stop.name,
                    "at_km": stop.at_km,
                    "rider_stop": stop.candidate_id is not None,
                    "alternatives": [a.name for a in stop.alternatives],
                }
            )
    window = AREA_STRETCH_H * detour_speed_kmh(pacing)
    for day in variant.days:
        for stop in day.stops:
            gap = meal_food_gap(stop, discovered, window)
            if gap is not None:
                found.append(
                    {"reading": "meal_in_food_gap", "day": day.day, **gap, "rider_stop": False}
                )
    return found + _supplies_gap_readings(variant, request, pacing, discovered)


def _supplies_gap_readings(
    variant: StageVariant, request: TripRequest, pacing: TripPacing, discovered: Discovered
) -> list[dict[str, Any]]:
    """Each day's ``supplies_gap``, where the request is silent on resupply (D-88)."""
    found: list[dict[str, Any]] = []
    preferences = request.preferences
    if preferences.resupply_every is not None:
        return found
    speed = detour_speed_kmh(pacing)
    every = preferences.break_every
    rhythm_km, _ = interval_km(every.every, speed) if every is not None else (speed, None)
    if not rhythm_km:
        return found
    for day in variant.days:
        gaps = supplies_gaps(discovered, day.start_km, day.end_km, rhythm_km)
        for lo, hi in gaps or []:
            found.append(
                {
                    "reading": "supplies_gap",
                    "day": day.day,
                    "from_km": lo,
                    "to_km": hi,
                    "length_km": round(hi - lo, 3),
                    "rhythm_km": round(rhythm_km, 3),
                    "rhythm": "break_every" if every is not None else "effort",
                    "rider_stop": False,
                }
            )
    return found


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


def _add_adjust_variant(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        ADJUST,
        "Apply §6's adjustments to the selected variant: a place declined, a break settled.",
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


def _research_not_merged(merged_path: Path | None, plan_path: Path | None) -> Issue | None:
    """A refusal where the run's newest research plan has no merge of its own (D-71).

    The adjustment reads the newest merged list. Where that list was merged
    before the newest plan, or none was, a chained command line runs the
    adjustment on research the newest plan's workers never entered — slice 8's
    run, where a refused merge left the pass-1 list in place. A run with no
    research plan has nothing to merge and is not refused; an unreadable merged
    list is reported by the read that follows.
    """
    if plan_path is None:
        return None
    merged_for = None
    if merged_path is not None:
        try:
            merged_for = MergedCandidates.model_validate_json(
                merged_path.read_text(encoding="utf-8")
            ).research_plan
        except (OSError, ValueError):
            return None
    if merged_for is not None and Path(merged_for).name == plan_path.name:
        return None
    return Issue(
        code="research_not_merged",
        severity="error",
        message=(
            f"The run's newest research plan, {plan_path.name}, has no merged research: "
            + (
                f"the newest merge, {merged_path.name}, was made for "
                f"{Path(merged_for).name if merged_for else 'no research plan'}."
                if merged_path is not None
                else "the run holds no merge."
            )
            + " Save every topic's result and run merge-research first."
        ),
        detail={
            "research_plan": plan_path.name,
            "merged_candidates": merged_path.name if merged_path is not None else None,
            "merged_for": Path(merged_for).name if merged_for else None,
        },
    )


def _handle_adjust_variant(args: argparse.Namespace) -> Result:
    """Recompute the run's selected variant with the draft's adjustments, and save it.

    Everything is read from what the selection names: its proposal, and through
    the proposal the request, the pass and the candidates the variant was built
    from, so the adjusted days are the proposed days with only the adjustments
    differing. The run's newest research merge weighs the candidates (D-87).
    """
    run = open_run(args.run)
    try:
        draft = StageAdjustment.model_validate_json(
            Path(args.adjustment).read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as exc:
        return Result.input_error(
            ADJUST, "adjustment_invalid", f"Could not read the adjustment draft: {exc}"
        )
    if draft.variant is not None:
        return Result.input_error(
            ADJUST,
            "adjustment_draft_has_variant",
            "The draft carries a variant. The adjusted variant is this tool's to compute; "
            "the draft lists the adjustments only.",
        )

    selected = read_selected(run, ADJUST)
    if isinstance(selected, Result):
        return selected
    selection_read, proposal, request = (
        selected.selection_read,
        selected.proposal,
        selected.request,
    )
    discovered, candidates, variant = selected.discovered, selected.candidates, selected.variant

    research_path = document_read(run, research.MERGED_CANDIDATES).path
    unmerged = _research_not_merged(research_path, document_read(run, research.RESEARCH_PLAN).path)
    if unmerged is not None:
        return Result.from_issues(
            ADJUST, "Refused to adjust: the newest research is not merged.", None, [unmerged]
        )
    researched: dict[tuple[str, int], list[str]] = {}
    if research_path is not None:
        try:
            researched = research.researched_from(research_path).source_ids
        except (OSError, ValueError) as exc:
            return Result.input_error(
                ADJUST,
                "research_unreadable",
                f"Could not read the run's research from {research_path}: {exc}.",
            )

    # The pacing the proposal was made at, buffer included, rather than one
    # decided again: the adjusted days differ from the proposed ones by the
    # adjustments only.
    pacing = TripPacing.from_assumptions(proposal.pacing) or trip_pacing(request)
    adjusted, issues = adjust_variant(
        [ViewBin(**row) for row in proposal.view],
        variant,
        request,
        pacing,
        candidates,
        StopContext(
            discovered,
            researched=researched,
            priority=tuple(request.preferences.interest_categories),
        ),
        draft.adjustments,
    )
    if adjusted is not None:
        adjusted = with_daylight(adjusted, request, _track_locator(request))
    if adjusted is None:
        errors = [issue for issue in issues if issue.severity == "error"]
        return Result.input_error(
            ADJUST,
            errors[0].code,
            f"{len(errors)} adjustment(s) cannot be applied, so none was: "
            + " ".join(issue.message for issue in errors)
            + " Nothing was saved.",
            {"issues": [issue.to_dict() for issue in issues]},
        )

    research_relative = (
        research_path.relative_to(run.path).as_posix()
        if research_path is not None and research_path.is_relative_to(run.path)
        else None
    )
    written = run.write_revision(
        "adjustment",
        StageAdjustment(adjustments=draft.adjustments, variant=adjusted).model_dump(mode="json"),
        directory="stages",
        parameters=call_parameters(args, "adjustment"),
        derived_from=[str(selection_read.row["path"]), *filter(None, [research_relative])],
    )
    message = (
        f"Applied {len(draft.adjustments)} adjustment(s) to {variant.variant_id}. "
        f"Written to {written.relative}."
    )
    data = {
        "path": str(written.path),
        "version": written.number,
        "variant_id": variant.variant_id,
        "selection": selection_read.to_dict(),
        "research": research_relative,
        "adjustments": len(draft.adjustments),
        "meets_hard_limits": adjusted.meets_hard_limits,
        "readings": _readings(adjusted, request, pacing, discovered),
        "spare_time": spare_time(adjusted, request.limits),
        "days": _days(adjusted),
    }
    return Result.from_issues(ADJUST, message, data, issues)


def _add_query_break(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_BREAK,
        "List the places one break of the selected variant could take, with cost, weight and hours.",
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
    """The candidates in reach of one break, read off the selected variant (slice 8c).

    The break is read from the run's newest adjustment of the selection, or the
    selected variant itself where nothing adjusted it yet, so a moved break is
    asked about where it now stands. Nothing is written: which place the break
    takes is the adjust step's, through ``adjust-variant``.
    """
    run = open_run(args.run)
    selected = read_selected(run, QUERY_BREAK)
    if isinstance(selected, Result):
        return selected
    current = _current_variant(run, selected)
    if isinstance(current, Result):
        return current
    variant, source = current
    found = _break_at(variant, args.break_id)
    if isinstance(found, Result):
        return found
    day, stop, kind, at_km, placement = found
    researched = _researched(run)
    if isinstance(researched, Result):
        return researched
    arrival = stop.arrival if stop is not None else None
    categories = list((placement.get("targets") or {}).get(kind) or [])
    # The speed the proposal timed detours at; a proposal from before 0.14.0
    # recorded none. Without the day's legs the window is a quarter hour at
    # that speed on the flat, as resolve-stops measures it (D-86).
    speed = float(placement.get("detour_speed_kmh") or DEFAULT_FLAT_SPEED_KMH)
    window = window_km(at_km, speed)
    minutes = float(stop.duration_min) if stop is not None else 0.0
    mark = next(
        m for m in (day.schedule or {}).get("stops") or [] if m.get("break_id") == args.break_id
    )
    reach = in_reach(
        selected.discovered.places,
        categories,
        window,
        speed,
        researched,
        _moment(day, arrival),
        kind=kind,
        priority=tuple(placement.get("priority") or ()),
        prefer=tuple(mark.get("prefer") or ()),
    )
    # A placed stop keeps its place's name and kilometre, not its OSM reference
    # (SCHEDULE_ONLY_STOP_FIELDS), so the place it took is found by those two.
    taken = (
        (stop.name, round(stop.at_km, 3))
        if stop is not None and not stop.derived and stop.at_km is not None
        else None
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
        "minutes": minutes,
        "current": stop.name if stop is not None else None,
        "in_reach": len(reach),
        "listed": len(listed),
        "places": [_in_reach_row(entry, taken, minutes) for entry in listed],
    }
    return Result.from_issues(QUERY_BREAK, message, data, [])


def _researched(run: Run) -> set[tuple[str, int]] | Result:
    """The OSM references the run's newest research merge settled something about (D-87)."""
    path = document_read(run, research.MERGED_CANDIDATES).path
    if path is None:
        return set()
    try:
        return set(research.researched_from(path).source_ids)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            QUERY_BREAK,
            "research_unreadable",
            f"Could not read the run's research from {path}: {exc}.",
        )


def _current_variant(run: Run, selected: Selected) -> tuple[StageVariant, str] | Result:
    """The selection's variant as the newest adjustment of it left it, and where it was read."""
    path = selected.selection_read.row["path"]
    adjustments = [
        row for row in run.documents("adjustment") if (row.get("derived_from") or [None])[0] == path
    ]
    if not adjustments:
        return selected.variant, str(path)
    source = str(adjustments[-1]["path"])
    try:
        adjusted = StageAdjustment.model_validate_json(
            (run.path / source).read_text(encoding="utf-8")
        ).variant
    except (OSError, ValueError) as exc:
        return Result.input_error(
            QUERY_BREAK, "adjustment_unreadable", f"Could not read {source}: {exc}"
        )
    return adjusted or selected.variant, source


def _break_at(variant: StageVariant, name: str) -> tuple | Result:
    """The break named ``name``: its day, the stop holding it, its kind, where reach is
    measured from, and the day's placement record.

    Reach is measured from the break's own position -- a moved break's new
    mark -- and the stop is None where the break placed none.
    """
    for day in variant.days:
        schedule = day.schedule or {}
        mark = next((m for m in schedule.get("stops") or [] if m.get("break_id") == name), None)
        if mark is None:
            continue
        stop = next((s for s in day.stops if s.break_id == name), None)
        at_km = (
            stop.placement.position_at_km
            if stop is not None
            and stop.placement is not None
            and stop.placement.position_at_km is not None
            else float(mark["at_km"])
        )
        return day, stop, str(mark.get("kind", "other")), at_km, schedule.get("placement") or {}
    names = sorted(
        str(m.get("break_id"))
        for day in variant.days
        for m in (day.schedule or {}).get("stops") or []
    )
    return Result.input_error(
        QUERY_BREAK,
        "break_not_found",
        f"{variant.variant_id} has no break {name!r}; it has {', '.join(names) or 'none'}.",
    )


def _moment(day: Any, arrival: str | None) -> dt.datetime | dt.time | None:
    """The arrival on the day's date, the hour alone without one, or None without either."""
    if not arrival:
        return None
    hour = dt.time.fromisoformat(arrival)
    return dt.datetime.combine(day.date, hour) if day.date else hour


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


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_propose_stages(subparsers)
    _add_select_variant(subparsers)
    _add_adjust_variant(subparsers)
    _add_query_break(subparsers)
