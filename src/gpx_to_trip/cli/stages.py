"""The subcommand that proposes stage variants for the whole route (procedure §4)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .. import research
from ..models import (
    MergedCandidates,
    RequestRecord,
    StageAdjustment,
    StageProposal,
    StageSelection,
    StageVariant,
    StopCandidates,
    TripRequest,
)
from ..result import Issue, Result
from ..route import MAX_REPORTED_ITEMS
from ..runs import DocumentRead, Run, document_read, inputs_outside, open_run
from ..settlements import empty_reading
from ..stages import spare_time
from ..variants import (
    break_at,
    break_reach,
    candidate_notes,
    check_buffer,
    check_overnight,
    check_selection,
    proposal_pacing,
    propose,
    research_not_merged,
    unapplied,
    variant_readings,
)
from .support import (
    add_command,
    add_run_option,
    apply_adjustments,
    call_parameters,
    current_variant,
    outside_run_issues,
    read_discovered,
    read_selected,
    track_locator,
)

__all__ = ["add_subcommands"]

COMMAND = "propose-stages"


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
            "trip, one figure for all of it (procedure §6). Recorded in the proposal's pacing "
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
    check_buffer(args.buffer_h)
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
        discovered = read_discovered(run, places_read.path)
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            COMMAND, "places_unreadable", f"Could not read {places_read.path}: {exc}"
        )
    check_overnight(request, discovered, str(places_read.path))

    candidates_read = document_read(run, "stop-candidates", args.candidates)
    candidates, notes = _candidates(candidates_read, request_read, request)
    if isinstance(candidates, Result):
        return candidates

    proposed = propose(
        request,
        table.get("bins") or [],
        discovered,
        candidates,
        buffer_h=args.buffer_h,
        locate=track_locator(request),
        bins_path=str(bins_read.path),
    )
    pacing, minimum, counts, variants = (
        proposed.pacing,
        proposed.minimum,
        proposed.counts,
        proposed.variants,
    )
    issues = [*proposed.issues, *notes, *containment]

    proposal = StageProposal(
        request_record=_relative(request_read) or str(request_read.path),
        places=_relative(places_read) or str(places_read.path),
        route_bins=_relative(bins_read) or str(bins_read.path),
        pacing=pacing.assumptions(),
        minimum_days=minimum,
        day_counts=counts,
        areas=proposed.areas,
        view=[bin_.to_dict() for bin_ in proposed.view],
        windows=proposed.windows,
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
                "readings": variant_readings(v, request, pacing, discovered),
                "spare_time": spare_time(v, request.limits),
                "days": _days(v),
            }
            for v in variants
        ],
    }
    return Result.from_issues(COMMAND, message, data, issues)


def _days(variant: StageVariant) -> list[dict[str, Any]]:
    """Each day of ``variant`` as the agent reads it: clock times and one row per stop.

    What recorded runs opened a 110-250 KB stages or adjustment document for
    with a script (D-02c), and what the agent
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
        # however many categories' windows carry it (D-83).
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
        # that settled it (D-85). A stop that took no place has no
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

    The text is the code's so the agent never converts a figure itself: recorded
    runs put "4 h 22 min" in front of the rider by hand (D-34).
    """
    if not isinstance(hours, int | float):
        return None
    minutes = round(hours * 60)
    whole, rest = divmod(minutes, 60)
    text = " ".join(
        part for part in (f"{whole} h" if whole else "", f"{rest} min" if rest else "") if part
    )
    return {"minutes": minutes, "text": text or "0 min"}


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
) -> tuple[list | Result, list[Issue]]:
    """The candidates §3.1 resolved, and what is wrong with reading them here."""
    if read.path is None:
        return [], candidate_notes(None, request, _relative(request_read))
    try:
        document = StopCandidates.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return (
            Result.input_error(
                COMMAND, "stop_candidates_unreadable", f"Could not read {read.path}: {exc}"
            ),
            [],
        )
    return list(document.candidates), candidate_notes(document, request, _relative(request_read))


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
    newest_request = run.latest_document("request-record")
    chosen, issues = check_selection(
        proposal,
        selection,
        stages_relative,
        str(newest_request.get("path")) if newest_request is not None else None,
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


def _merged_for(path: Path) -> tuple[bool, str | None]:
    """Whether the merged list at ``path`` reads, and the research plan it names."""
    try:
        merged = MergedCandidates.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False, None
    return True, merged.research_plan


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
    selected = read_selected(run, ADJUST)
    if isinstance(selected, Result):
        return selected
    selection_read, proposal, request = (
        selected.selection_read,
        selected.proposal,
        selected.request,
    )
    discovered, variant = selected.discovered, selected.variant

    research_path = document_read(run, research.MERGED_CANDIDATES).path
    plan_path = document_read(run, research.RESEARCH_PLAN).path
    readable, merged_for = _merged_for(research_path) if research_path else (True, None)
    # An unreadable merged list is reported by the read that follows.
    unmerged = (
        None
        if not readable
        else research_not_merged(
            str(plan_path) if plan_path else None,
            str(research_path) if research_path else None,
            merged_for,
        )
    )
    if unmerged is not None:
        return Result.from_issues(
            ADJUST, "Refused to adjust: the newest research is not merged.", None, [unmerged]
        )
    applied = apply_adjustments(run, selected, draft.adjustments, research_path, ADJUST)
    if isinstance(applied, Result):
        return applied
    adjusted, issues = applied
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
        "readings": variant_readings(adjusted, request, pacing, discovered),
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
    """The candidates in reach of one break, read off the selected variant (D-60, D-02c).

    The break is read from the run's newest adjustment of the selection, or the
    selected variant itself where nothing adjusted it yet, so a moved break is
    asked about where it now stands. Nothing is written: which place the break
    takes is the adjust step's, through ``adjust-variant``.
    """
    run = open_run(args.run)
    selected = read_selected(run, QUERY_BREAK)
    if isinstance(selected, Result):
        return selected
    current = current_variant(run, selected, QUERY_BREAK)
    if isinstance(current, Result):
        return current
    variant, adjustment = current
    source = adjustment or str(selected.selection_read.row["path"])
    day, stop, kind, at_km, placement = break_at(variant, args.break_id)
    researched = _researched(run)
    if isinstance(researched, Result):
        return researched
    arrival = stop.arrival if stop is not None else None
    found = break_reach(
        selected.discovered, day, stop, kind, at_km, placement, researched, args.break_id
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
        merged = MergedCandidates.model_validate_json(path.read_text(encoding="utf-8"))
        return set(research.researched(merged).source_ids)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            QUERY_BREAK,
            "research_unreadable",
            f"Could not read the run's research from {path}: {exc}.",
        )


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
