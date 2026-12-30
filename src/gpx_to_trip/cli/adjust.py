"""The subcommands that act on the selected variant: adjust-variant (procedure §6), query-break and fit-stops."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.support import call_parameters
from gpx_to_trip.constants.research import MERGED_CANDIDATES
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.models.research import MergedCandidates, WorkerResult
from gpx_to_trip.models.stages import StageAdjustment, StageVariant, StopFit
from gpx_to_trip.report.content import stage_day_contents
from gpx_to_trip.report.day_view import day_view
from gpx_to_trip.research import merge
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.stage.readings import spare_time
from gpx_to_trip.stage.selected import (
    break_at,
    break_reach,
    days_adjusted,
    research_not_merged,
    unapplied,
)
from gpx_to_trip.steps.reading import (
    apply_adjustments,
    apply_adjustments_to_day,
    current_variant,
    newest_adjustment,
    pick_minutes,
    read_model,
    read_selected,
    research_plans,
    revision_unchanged,
    rider_picks,
    worker_result_paths,
)
from gpx_to_trip.stops.fit import drafted_candidates, price_stops
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.result import Issue, Refusal, Result
from gpx_to_trip.types.stops import Pricing
from gpx_to_trip.variants import day_rows, proposal_pacing, research_pick_readings, variant_readings

ADJUST = "adjust-variant"

QUERY_BREAK = "query-break"

FIT_STOPS = "fit-stops"


def _add_adjust_variant(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        ADJUST,
        "Apply §6's adjustments to the selected variant: a place declined, a break settled.",
        reads="the agent's stage-adjustment, the selection, the newest merged research",
        writes="stages/adjustment-v<N>.json",
        decisions="D-39, D-60, D-68, D-75, D-89",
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


def _research_unmerged(
    run: Run, research_path: Path | None, variant: StageVariant, draft: StageAdjustment
) -> Issue | None:
    """The refusal where the adjustment would read research not merged for it (D-71, D-109).

    A saved result the newest merge does not join refuses any adjustment; a
    plan still being answered refuses only a day the draft adjusts. An
    unreadable merge or result is left to the reads that follow, which refuse
    it by name.
    """
    try:
        merged = (
            MergedCandidates.model_validate_json(research_path.read_text(encoding="utf-8"))
            if research_path is not None
            else None
        )
        results = {
            path.name: WorkerResult.model_validate_json(path.read_text(encoding="utf-8"))
            for path in worker_result_paths(run)
        }
    except (OSError, ValueError):
        return None
    return research_not_merged(
        merge.results_not_merged(results, merged),
        merge.open_plans(list(results.values()), research_plans(run)),
        days_adjusted(variant, draft.adjustments),
        str(research_path) if research_path is not None else None,
    )


def _handle_adjust_variant(args: argparse.Namespace) -> Result:
    """Recompute the run's selected variant with the draft's adjustments, and save it.

    Everything is read from what the selection names: its proposal, and through
    the proposal the request, the pass and the candidates the variant was built
    from, so the adjusted days are the proposed days with only the adjustments
    differing. The run's newest research merge weighs the candidates (D-87).
    """
    run = open_run(args.run)
    draft = read_model(
        Path(args.adjustment), StageAdjustment, "adjustment_invalid", "the adjustment draft"
    )
    selected = read_selected(run)
    selection_read, proposal, request = (
        selected.selection_read,
        selected.proposal,
        selected.request,
    )
    discovered, variant = selected.discovered, selected.variant

    research_path = document_read(run, MERGED_CANDIDATES).path
    unmerged = _research_unmerged(run, research_path, variant, draft)
    if unmerged is not None:
        return Result.from_issues(
            ADJUST,
            "Refused to adjust: research it would read is not merged.",
            None,
            [unmerged],
        )
    adjusted, issues = apply_adjustments(run, selected, draft.adjustments, research_path)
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
        f"Applied {len(draft.adjustments)} adjustment(s) to {variant.variant_id}. {written.stated}."
    )
    data = {
        "path": str(written.path),
        "version": written.number,
        "variant_id": variant.variant_id,
        "selection": selection_read.to_dict(),
        "request_record": proposal.request_record,
        "research": research_relative,
        "adjustments": len(draft.adjustments),
        "meets_hard_limits": adjusted.meets_hard_limits,
        "readings": variant_readings(
            adjusted, request, pacing, discovered, pick_minutes(run, research_path)
        ),
        "spare_time": spare_time(adjusted, request),
        "days": day_rows(adjusted),
        # Each day as the chat shows it and the report will: quoted as is.
        "day_view": day_view(stage_day_contents(adjusted.days, request), "variant"),
    }
    return Result.from_issues(
        ADJUST,
        message,
        data,
        [*issues, *_request_issues(run, proposal.request_record), *revision_unchanged(written)],
    )


def _add_query_break(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_BREAK,
        "List the places one break of the selected variant could take, with cost, weight and hours.",
        reads="the newest adjustment of the selection, or the selection; its pass",
        writes="nothing",
        decisions="D-40, D-60, D-86, D-87",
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
    selected = read_selected(run)
    variant, adjustment = current_variant(run, selected)
    source = adjustment or str(selected.selection_read.row["path"])
    day, stop, kind, at_km, placement = break_at(variant, args.break_id)
    researched = _researched(run)
    # The places the rider picked for research weigh as their interest (D-67).
    held = [*(placement.get("priority") or ()), *rider_picks(run)]
    placement = {**placement, "priority": list(dict.fromkeys(held))}
    arrival = stop.arrival if stop is not None else None
    found = break_reach(
        selected.discovered,
        day,
        stop,
        kind,
        at_km,
        placement,
        researched,
        args.break_id,
        LocalFacts(selected.request),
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
        "counts": {"in_reach": len(reach), "listed": len(listed)},
        "places": [_in_reach_row(entry, taken, minutes) for entry in listed],
    }
    return Result.from_issues(QUERY_BREAK, message, data, [])


def _researched(run: Run) -> set[tuple[str, int]]:
    """The OSM references the run's newest research merge settled something about (D-87)."""
    path = document_read(run, MERGED_CANDIDATES).path
    if path is None:
        return set()
    try:
        merged = MergedCandidates.model_validate_json(path.read_text(encoding="utf-8"))
        return set(merge.researched(merged).source_ids)
    except (OSError, ValueError) as exc:
        raise Refusal(
            "research_unreadable", f"Could not read the run's research from {path}: {exc}."
        ) from exc


def _in_reach_row(
    entry: Any, taken: tuple[str | None, float] | None, minutes: float
) -> dict[str, Any]:
    place = entry.place
    return {
        "ref": place.place_ref,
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


def _add_fit_stops(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        FIT_STOPS,
        "Price the stops the agent means to propose for a day by the day placed with them: "
        "each stop's minutes and detour and what it moves the day by, the total, how many "
        "fit the room in order, and the day's end and room with them.",
        reads=(
            "the agent's draft (schema --model stop-fit --example); the newest adjustment of "
            "the selection, or the selection, built again with the draft's stops; its pass"
        ),
        writes="nothing",
        decisions="D-68, D-86, D-89",
    )
    parser.add_argument(
        "draft",
        help=(
            "The day, the minutes the rider agreed where they gave a figure, and the stops in "
            "the order proposed, each a place of the pass or a kilometre. See `schema --model "
            "stop-fit --example`."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_fit_stops)


def _handle_fit_stops(args: argparse.Namespace) -> Result:
    """The draft's stops priced by the selected variant's day built with them (D-68).

    Read-only. The day is built as the selection's newest adjustment builds
    it, with the draft's stops among the rider's, once per prefix of the
    draft, so every figure -- the end, the room, the breaks a stop takes in --
    is the one the plan will hold, and none is summed beside the schedule.
    Only the day is built per prefix (``build_day``); the variant read
    across days (its spare time, the research picks other days take) is the
    current one with that day in place.
    """
    run = open_run(args.run)
    draft = read_model(Path(args.draft), StopFit, "fit_draft_invalid", "the fit-stops draft")
    selected = read_selected(run)
    variant, adjustment = current_variant(run, selected)
    day = next((d for d in variant.days if d.day == draft.day), None)
    if day is None:
        raise Refusal(
            "fit_stop_day_unknown",
            f"The selected variant {variant.variant_id} has no day {draft.day}.",
            detail={"day": draft.day, "days": [d.day for d in variant.days]},
        )
    pacing = proposal_pacing(selected.proposal, selected.request)
    # A set-aside place is priced too: a stop line naming one asks for it, and
    # resolve-stops places it there (D-84).
    places = selected.discovered.named
    last = day.day == variant.days[-1].day
    priced = price_stops(draft, day, last, places, pacing.speed.detour_speed_kmh)
    newest = newest_adjustment(run, selected)
    adjustments, research_path = ([], None) if newest is None else newest[1:]
    prefixes = drafted_candidates(priced, selected.candidates, places)
    drafted = {c.candidate_id for c in prefixes[-1]} - {c.candidate_id for c in selected.candidates}
    placed_days = []
    for candidates in prefixes:
        built, issues = apply_adjustments_to_day(
            run, selected, adjustments, research_path, day.day, candidates
        )
        if built is None:
            raise unapplied(issues)
        days = [built if d.day == day.day else d for d in variant.days]
        placed_days.append((variant.model_copy(update={"days": days}), built))
    entries = [
        next(e for e in spare_time(built, selected.request) if e["day"] == day.day)
        for built, _ in placed_days
    ]
    final_variant, final_day = placed_days[-1]
    pricing = Pricing(
        day=day.day,
        stops=priced,
        detour_speed_kmh=pacing.speed.detour_speed_kmh,
        agreed_minutes=draft.agreed_minutes,
        total_h=[float((d.schedule or {})["total_time_h"]) for _, d in placed_days],
        room_minutes=[e["room_minutes"] for e in entries],
        placed=entries[-1],
    )
    # The draft's stops are the planner's proposal, not lines the rider gave.
    shown = final_day.model_copy(
        update={
            "stops": [
                stop.model_copy(update={"candidate_id": None})
                if stop.candidate_id in drafted
                else stop
                for stop in final_day.stops
            ]
        }
    )
    data = {
        "variant_id": variant.variant_id,
        "read_from": adjustment or str(selected.selection_read.row["path"]),
        "request_record": selected.proposal.request_record,
        **pricing.to_dict(),
        # The day with the stops placed, as the chat shows it: quoted as is.
        "day_view": day_view(stage_day_contents([shown], selected.request), "variant"),
        # The message that carries the fill proposal also carries the places the
        # rider picked for research that no stop of the day takes (D-67).
        "readings": [
            r
            for r in research_pick_readings(
                final_variant,
                pacing,
                selected.discovered,
                pick_minutes(run, document_read(run, MERGED_CANDIDATES).path),
            )
            if r["day"] == day.day
        ],
    }
    message = _fit_message(pricing, data)
    issues = [
        *_request_issues(run, selected.proposal.request_record),
        *_folds(final_day, drafted),
        *_not_carried(final_day),
    ]
    if pricing.room_minutes[0] is None or entries[0].get("outcome") == "no_deadline":
        issues.append(
            Issue(
                code="fit_room_unknown",
                severity="info",
                message=(
                    f"Day {day.day} has no deadline: the rider stated no finish or duration "
                    "for it, so its room is unknown, not zero. Ask for the day's time frame "
                    "(D-105); what fits is not counted."
                ),
                detail={"day": day.day},
            )
        )
    return Result.from_issues(FIT_STOPS, message, data, issues)


def _later(adds_min: float) -> str:
    """How much later the stops end the day; earlier where a rest they take in was longer (D-85)."""
    if adds_min < 0:
        return f"{-adds_min:g} min earlier, a rest taken into a stop"
    return f"{adds_min:g} min later"


def _fit_message(pricing: Pricing, data: dict[str, Any]) -> str:
    """The response's one line: the stops' cost, what fits, and the day placed with them."""
    placed = pricing.placed
    fits, room = pricing.fit_count, pricing.room_minutes[0]
    return (
        f"Day {pricing.day}: {len(pricing.stops)} stop(s), {data['minutes']:g} min and "
        f"{data['detour_min']:g} min of detours, {data['total_min']:g} min in all"
        + (
            f"; {data['over_agreed_min']:+g} min against the agreed {pricing.agreed_minutes:g}"
            if pricing.agreed_minutes is not None
            else ""
        )
        + (
            ""
            if fits is None or room is None
            else f"; none fit: the day has no room ({room:g} min)"
            if room <= 0
            else f"; {fits} of them fit the {room:g} min of room"
        )
        + (
            ""
            if placed.get("day_end_time") is None
            else f"; with them the day ends at {placed['day_end_time']}, buffer included, "
            + _later(data["adds_min"])
            + (
                ""
                if placed.get("room_minutes") is None
                else f", {placed['room_minutes']:g} min of room left"
                if placed["room_minutes"] >= 0
                else f", {-placed['room_minutes']:g} min past the room"
            )
        )
        + "."
    )


def _folds(day: Any, drafted: set[str]) -> list[Issue]:
    """The breaks the draft's stops take in, as the merge reported them (D-85)."""
    at_km = {round(stop.at_km, 3) for stop in day.stops if stop.candidate_id in drafted}
    return [
        Issue(
            code=found["code"],
            severity=found.get("severity", "info"),
            message=found.get("message", ""),
            detail=found.get("detail") or {},
        )
        for found in (day.schedule or {}).get("violations") or []
        if found.get("code") == "break_absorbed_by_rider_stop"
        and round(float((found.get("detail") or {}).get("rider_stop_at_km") or -1), 3) in at_km
    ]


def _not_carried(day: Any) -> list[Issue]:
    """The adjustments whose break the draft's stops took in, as the placement recorded them (D-89)."""
    return [
        Issue(**found)
        for found in ((day.schedule or {}).get("placement") or {}).get("issues") or []
        if found.get("code") in ("settle_not_carried", "move_not_carried")
    ]


def _request_issues(run: Run, answered: str) -> list[Issue]:
    """Where the run holds a request newer than the one ``answered``, the figures read the older.

    The spare time and the room are read from the proposal's request (D-68):
    an agreement saved since is not in them until propose-stages runs again.
    """
    newest = run.latest_document("request-record")
    newest_path = str(newest.get("path")) if newest is not None else None
    if newest_path is None or newest_path == answered:
        return []
    return [
        Issue(
            code="stages_stale",
            severity="warning",
            message=(
                f"The proposal answers {answered}, and the run's newest request is "
                f"{newest_path}: the spare time and limits here are {answered}'s. Run "
                "propose-stages against the newest before relying on them."
            ),
            detail={"stages_request": answered, "request": newest_path},
        )
    ]


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_adjust_variant(subparsers)
    _add_query_break(subparsers)
    _add_fit_stops(subparsers)
