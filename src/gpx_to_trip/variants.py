"""What §4 and §6 decide about a stage variant, apart from computing it.

``stage_proposal`` computes a proposal's variants and ``stage_adjust`` adjusts one (D-57, D-60); the
stage commands read and write the run. What they decide on the way is here,
over values (docs/development/tools.md § How a command is built):

- **Proposing.** ``propose`` stages the route at the request's pacing and
  returns every figure the proposal stores, refusing a route with no bins;
  ``check_buffer`` and ``check_overnight`` refuse a negative contingency or
  one the rider already stated (D-74), and a multi-day request whose pass
  never searched overnight (D-84).
  ``candidate_notes`` says the request's stops are unaccounted for, or were
  resolved against another request version. ``removed_services`` lists each
  merge that removed a day's only service once, naming its variants (D-89).
- **Reading a variant to the rider.** ``variant_readings`` is §4.1's list: a
  stop with somewhere else to go (D-65), a meal whose window holds no food
  (D-68), and, where the request is silent on resupply, a stretch with no
  shop longer than the stop rhythm (D-88).
- **Choosing and adjusting.** ``check_selection`` refuses a variant the
  proposal does not hold or one that breaks a hard limit (D-57) and names
  what a reader of the choice must know; ``research_not_merged`` refuses an
  adjustment on a merge its saved results never entered, or of a day whose
  research is still being answered (D-71, D-109);
  ``unapplied`` is the refusal of a set of adjustments that cannot be
  applied, none of them.
- **What a response shows of a variant.** ``variant_summary`` and
  ``day_rows``: each day with its clock times, its sun times, what was found
  on it and one row per stop, copied from the variant, a duration only
  rounded to the minute and written out so the agent quotes it rather than
  converting it (D-34). ``track_unreadable`` says why a call's days have no
  sun times (D-75).
- **A break's reach.** ``break_at`` finds a break and where its reach is
  measured from; ``break_reach`` lists what is in its window (D-60, D-86).

A refused input raises ``Refusal`` with the code the response carries.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gpx_to_trip.legs import window_km
from gpx_to_trip.local_facts import LocalFacts
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.research import OpenPlan
from gpx_to_trip.models.stages import (
    AskedSplits,
    OutlineSplit,
    RuledOutCount,
    StageArea,
    StageProposal,
    StageSelection,
    StageVariant,
)
from gpx_to_trip.models.stop_candidates import StopCandidate, StopCandidates
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.pacing import TripPacing, interval_km, trip_pacing
from gpx_to_trip.reach import detour_min, in_reach
from gpx_to_trip.route_table import overnight_areas, route_view
from gpx_to_trip.settlements import empty_reading
from gpx_to_trip.stage_outline import asked_splits, outline
from gpx_to_trip.stage_proposal import offered, propose_variants
from gpx_to_trip.stage_readings import (
    days_beyond_split,
    route_windows,
    spare_time,
    summary_issues,
    with_daylight,
)
from gpx_to_trip.stop_backups import meal_food_gap, rest_at_stop, supplies_gaps
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.runs import BreakReach
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.clock import Moment, quoted_duration

__all__ = [
    "Proposed",
    "break_at",
    "break_reach",
    "candidate_notes",
    "check_buffer",
    "check_overnight",
    "check_selection",
    "day_rows",
    "proposal_pacing",
    "propose",
    "removed_services",
    "research_not_merged",
    "track_unreadable",
    "unapplied",
    "variant_readings",
    "variant_summary",
]


# --- Proposing --------------------------------------------------------------


def check_buffer(buffer_minutes: float | None, request: TripRequest | None = None) -> None:
    """Refuse a negative contingency, and a flag where the rider stated every day's buffer (D-74).

    The flag fills the days that state no buffer, the trip's or their own
    (D-105); it is refused where none is left: the trip states one, or every
    day of a stated count does.
    """
    if buffer_minutes is not None and buffer_minutes < 0:
        raise Refusal("buffer_invalid", "--buffer-minutes must not be negative.")
    if buffer_minutes is None or request is None:
        return
    stated = request.limits.buffer_minutes
    own = {
        day: terms.limits.buffer_minutes
        for day, terms in request.day_terms.items()
        if terms.limits.buffer_minutes is not None
    }
    every_day = request.days is not None and all(d in own for d in range(1, request.days + 1))
    if stated is not None or every_day:
        where = (
            f"{stated:g} min for the trip (limits.buffer_minutes)"
            if stated is not None
            else "one for every day (day_terms.<day>.limits.buffer_minutes)"
        )
        raise Refusal(
            "buffer_stated_by_rider",
            f"The request states the rider's buffer, {where}, so --buffer-minutes has "
            "nothing to set. Drop the flag; a changed buffer is the rider's, a new request "
            "version (D-74).",
            detail={"buffer_minutes": stated, "day_buffers": own, "flag": buffer_minutes},
        )


def check_overnight(request: TripRequest, discovered: Discovered, places: str) -> None:
    """Refuse a multi-day request whose pass has no answer for overnight (D-84).

    Where a day can end is read from overnight, fetched for any request that
    is not a single day. A pass without it, unasked or failed, knows nothing
    about where to stay, which is not the same as nowhere.
    """
    if request.days != 1 and "overnight" not in discovered.radius_m:
        failed = "overnight" in discovered.failed
        raise Refusal(
            "overnight_not_searched",
            f"{places} "
            + ("searched overnight and the query failed" if failed else "did not search overnight")
            + ", and this request is not a single "
            "day, so where a day can end is unknown. Run find-places-along-route again: it "
            "fetches overnight for this request.",
            detail={"places": places},
        )


def proposal_pacing(proposal: StageProposal, request: TripRequest) -> TripPacing:
    """The pacing a proposal was made at, buffer included, else the request's.

    Every command reading a proposal's days reads them at this pacing rather
    than one decided again, so an adjusted day differs from the proposed one by
    its adjustments only.
    """
    return TripPacing.from_assumptions(proposal.pacing) or trip_pacing(request)


@dataclass(frozen=True)
class Proposed:
    """A proposal's figures and its variants, before the run names the documents read.

    The closest existing type is ``StageProposal``, which also holds the paths
    of the request, the pass and the table it answers; those are the run's to
    resolve, so the command adds them.
    """

    pacing: TripPacing
    counts: list[int]
    ruled_out: list[RuledOutCount]
    areas: list[StageArea]
    outline: list[OutlineSplit]
    asked: list[OutlineSplit]
    view: list[ViewBin]
    windows: list[Any]
    variants: list[StageVariant]
    issues: list[Issue]


def propose(
    request: TripRequest,
    bins: Sequence[Mapping[str, Any]],
    discovered: Discovered,
    candidates: Sequence[StopCandidate],
    *,
    pins: Sequence[StopCandidate] = (),
    asked: AskedSplits | None = None,
    buffer_minutes: float | None,
    locate: Callable[[float], tuple[float, float]] | None,
    bins_path: str,
) -> Proposed:
    """The route staged at the request's pacing: the day counts, the variants, the issues."""
    pacing = trip_pacing(request, buffer_minutes=buffer_minutes)
    overnight = [p for p in discovered.places if p.category == "overnight"]
    view = route_view(bins, pacing.speed, overnight)
    if not view:
        raise Refusal(
            "route_bins_empty", f"{bins_path} holds no bins, so there is no route to stage."
        )
    context = StopContext(discovered, priority=tuple(request.preferences.interest_categories))
    counts, below = offered(view, request, pacing, candidates, context, pins)
    lines = outline(view, request, pacing, counts, candidates, context, pins)
    weighed, not_weighed = (
        asked_splits(view, request, pacing, asked, candidates, context, pins)
        if asked is not None
        else ([], [])
    )
    variants = propose_variants(view, request, pacing, counts, candidates, context, pins)
    variants = [with_daylight(variant, request, locate) for variant in variants]
    return Proposed(
        pacing=pacing,
        counts=counts,
        ruled_out=[
            RuledOutCount(
                day_count=split.count,
                day=split.miss["day"],
                limit_name=split.miss["limit_name"],
                limit=split.miss["limit"],
                actual=split.miss["actual"],
            )
            for split in below
            if split.miss
        ],
        areas=overnight_areas(view, discovered.places),
        outline=lines,
        asked=weighed,
        view=view,
        windows=route_windows(view, discovered),
        variants=variants,
        issues=[
            *summary_issues(variants, request, counts, candidates, lines),
            *removed_services(variants),
            *not_weighed,
            *days_beyond_split(request, [*counts, *(line.day_count for line in weighed)]),
        ],
    )


def track_unreadable(track: str) -> Issue:
    """The request's track could not be read, so no day has a position (D-75)."""
    return Issue(
        code="request_track_unreadable",
        severity="warning",
        message=(
            f"The request's track {track} could not be read, so no day has a position and "
            "its sun times are unknown. Run the command again from where that path "
            "resolves, or correct the request's track."
        ),
        detail={"track": track},
    )


def candidate_notes(
    document: StopCandidates | None, request: TripRequest, request_path: str | None
) -> list[Issue]:
    """The request's stops unaccounted for, or resolved against another request version."""
    if document is None:
        if not request.mandatory_stops:
            return []
        return [
            Issue(
                code="stop_candidates_missing",
                severity="warning",
                message=(
                    "The request names mandatory stops and the run holds no stop "
                    "candidates, so no variant accounts for them. Run resolve-stops first."
                ),
            )
        ]
    if document.request_record == request_path:
        return []
    return [
        Issue(
            code="stop_candidates_stale",
            severity="warning",
            message=(
                f"The stop candidates were resolved against {document.request_record}, "
                f"and these variants answer {request_path}. Run resolve-stops "
                "against the request staged here."
            ),
            detail={
                "candidates_request_record": document.request_record,
                "request_record": request_path,
            },
        )
    ]


def removed_services(variants: Sequence[StageVariant]) -> list[Issue]:
    """Each ``only_service_removed`` the merge produced, once, naming the variants it is in.

    Recorded in each day's placement; the response is what the agent reads
    (D-89), and two variants sharing a day share its finding.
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


# --- Reading a variant to the rider ---------------------------------------------


def variant_readings(
    variant: StageVariant,
    request: TripRequest,
    pacing: TripPacing,
    discovered: Discovered,
    picks: Mapping[str, float | None] | None = None,
) -> list[dict[str, Any]]:
    """What the agent has to put to the rider at §4.1, one line each.

    ``stop`` (D-65): a rule-placed break with a kilometre to move to,
    or a rider's stop whose place does not serve its purpose -- a stop that is
    not an area and carries alternatives. An area break's alternatives are its
    options, already the stop; the alternatives themselves are in the document.

    ``meal_in_food_gap`` (D-68): a stop serving the meal whose
    merge window holds no food -- the rider is asked the meal's time or place,
    with the nearest food either way. Whatever the request says: a meal needs
    food, and the window is A-18's quarter hour at the trip's pace.

    ``rest_at_stop`` (D-65): a rider's rest at a natural place, with the rest
    places beside it by kind and distance -- told, not asked: what the stop
    offers, so nothing is searched for by name.

    ``supplies_gap`` (D-88): where the request is silent on resupply, a day's
    stretch with no shop longer than its stop rhythm -- ``break_every``'s
    interval, else an hour's riding at the trip's flat pace, the effort
    model's mark spacing (A-12). A rider who stated ``resupply_every`` said
    what they want, and the day's backups answer it.

    ``research_pick`` (D-67): a place the rider picked for research that no
    stop of its day takes, with what a stop there would cost -- the detour at
    the trip's pace and, where research settled it, the visit's minutes
    (``picks`` maps each pick's OSM reference to them). Code finds the gap;
    the rider decides whether to stop.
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
    window = pacing.merge_window_km
    for day in variant.days:
        for stop in day.stops:
            gap = meal_food_gap(stop, discovered, window)
            if gap is not None:
                found.append(
                    {"reading": "meal_in_food_gap", "day": day.day, **gap, "rider_stop": False}
                )
    for day in variant.days:
        for stop in day.stops:
            rest = rest_at_stop(stop, discovered)
            if rest is not None:
                found.append(
                    {"reading": "rest_at_stop", "day": day.day, **rest, "rider_stop": True}
                )
    return [
        *found,
        *_supplies_gap_readings(variant, request, pacing, discovered),
        *research_pick_readings(variant, pacing, discovered, picks or {}),
    ]


def research_pick_readings(
    variant: StageVariant,
    pacing: TripPacing,
    discovered: Discovered,
    picks: Mapping[str, float | None],
) -> list[dict[str, Any]]:
    """Each place the rider picked for research that no stop of its day takes (D-67)."""
    taken = {
        stop.placement.place_ref
        for day in variant.days
        for stop in day.stops
        if stop.placement is not None and stop.placement.place_ref
    }
    # A pick may be a place the pass set aside, named by the rider (D-84).
    places = {f"{p.osm_type}/{p.osm_id}": p for p in discovered.named}
    found: list[dict[str, Any]] = []
    for ref, minutes in picks.items():
        place = places.get(ref)
        if place is None or ref in taken:
            continue
        day = next((d for d in variant.days if d.start_km <= place.at_km <= d.end_km), None)
        if day is None:
            continue
        found.append(
            {
                "reading": "research_pick",
                "day": day.day,
                "place": ref,
                "name": place.name,
                "at_km": round(place.at_km, 3),
                "offset_m": round(place.offset_m, 1),
                "detour_min": round(detour_min(place, pacing.speed.detour_speed_kmh), 1),
                "minutes": minutes,
                "rider_stop": False,
            }
        )
    return found


def _supplies_gap_readings(
    variant: StageVariant, request: TripRequest, pacing: TripPacing, discovered: Discovered
) -> list[dict[str, Any]]:
    """Each day's ``supplies_gap``, where the request is silent on resupply (D-88)."""
    found: list[dict[str, Any]] = []
    preferences = request.preferences
    if preferences.resupply_every is not None:
        return found
    speed = pacing.speed.detour_speed_kmh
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


# --- What a response shows of a variant ---------------------------------------


def variant_summary(
    variant: StageVariant, request: TripRequest, pacing: TripPacing, discovered: Discovered
) -> dict[str, Any]:
    """One variant as ``propose-stages`` returns it: its figures, readings, spare time, days.

    Every other figure is in the proposal, which is sized for the next step
    rather than for a model's context (D-02d).
    """
    return {
        "variant_id": variant.variant_id,
        "area_based": variant.area_based,
        "day_count": variant.day_count,
        "meets_hard_limits": variant.meets_hard_limits,
        "boundaries_km": [d.end_km for d in variant.days[:-1]],
        "longest_day_km": variant.longest_day_km,
        "longest_riding_day_h": variant.longest_riding_day_h,
        "max_preferred_delta_km": variant.max_preferred_delta_km,
        "preference_breaches": variant.preference_breaches,
        "detour_m": variant.detour_m,
        "readings": variant_readings(variant, request, pacing, discovered),
        "spare_time": spare_time(variant, request),
        "days": day_rows(variant),
    }


def day_rows(variant: StageVariant) -> list[dict[str, Any]]:
    """Each day of ``variant`` as the agent reads it: clock times and one row per stop.

    What recorded runs opened a 110-250 KB stages or adjustment document for
    with a script (D-02c), a day's issues and sun times among it, and what the agent
    quotes to the rider instead of its own arithmetic. Every figure is copied
    from the document, none is computed here -- a duration is only rounded to
    the minute and written out -- and one a stop does not carry is null. ``break_id`` is the name an adjustment and ``query-break`` give a
    rule-placed break, and null for any other stop.
    """
    characteristics = {c.day: c for c in variant.day_characteristics}
    return [_day_row(day, characteristics.get(day.day)) for day in variant.days]


def _day_row(day: DayPlan, characteristics: Any = None) -> dict[str, Any]:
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
        # include the buffer.
        "end_arrival": schedule.get("end_arrival"),
        "finish_time": schedule.get("finish_time"),
        "day_end_time": schedule.get("day_end_time"),
        "riding": quoted_duration(schedule.get("riding_time_h")),
        "stop_time": quoted_duration(schedule.get("stop_time_h")),
        "buffer": quoted_duration(schedule.get("buffer_h")),
        "total": quoted_duration(schedule.get("total_time_h")),
        # The sun's times with their method, or why they are unknown (D-75).
        "daylight": schedule.get("daylight"),
        # The day's violations and its placement's findings. Their detail stays
        # in the document (D-02d).
        "issues": [
            {key: found[key] for key in ("code", "severity", "message")}
            for found in [
                *(schedule.get("violations") or []),
                *((schedule.get("placement") or {}).get("issues") or []),
            ]
        ],
        "provisional": day.provisional,
        # The day's windows by the settlement they are in, each name once
        # however many categories' windows carry it (D-83).
        "settlements": [
            {"names": g.settlements, "km": [g.from_km, g.to_km], "categories": g.categories}
            for g in (characteristics.settlements if characteristics is not None else [])
        ],
        "stops": [_stop_row(stop) for stop in day.stops],
    }


def _stop_row(stop: PlannedStop) -> dict[str, Any]:
    placement = stop.placement
    hours = placement.hours if placement is not None else None
    return {
        "break_id": stop.break_id,
        "name": stop.name,
        "kind": stop.kind,
        "at_km": stop.at_km,
        "arrival": stop.arrival,
        "duration_min": stop.duration_min,
        # Where the minutes came from (D-90): rider, source, effort or none.
        "minutes_origin": stop.minutes_origin,
        # rider, or the rule that placed it (rhythm, effort) or the decision
        # that settled it (D-85). A stop that took no place has no
        # detour_min.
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


# --- Choosing and adjusting ---------------------------------------------------


def check_selection(
    proposal: StageProposal,
    selection: StageSelection,
    stages_path: str,
    newest_request: str | None,
) -> tuple[StageVariant, list[Issue]]:
    """The variant a selection names, and what a reader of the choice must know.

    Refused where the proposal does not hold it -- an id from an earlier
    proposal names a split that proposal no longer stands behind -- and where
    it breaks a hard limit without the rider's words keeping it
    (``over_limit_accepted``): with them it is chosen, warned of, and the
    plan built on it is a partial result (D-57).
    """
    held = {variant.variant_id: variant for variant in proposal.variants}
    chosen = held.get(selection.variant_id)
    if chosen is None:
        raise Refusal(
            "variant_not_found",
            f"{stages_path} holds no variant {selection.variant_id!r}. An id from an "
            "earlier proposal names a split that proposal no longer stands behind; choose "
            "from the newest. Nothing was saved.",
            {"stages": stages_path, "variant_ids": list(held)},
        )
    issues: list[Issue] = []
    if not chosen.meets_hard_limits:
        violations = [
            {"day": day.day, **violation}
            for day in chosen.days
            for violation in (day.schedule or {}).get("violations", [])
            if violation.get("severity") == "error"
        ]
        if selection.over_limit_accepted is None:
            raise Refusal(
                "variant_breaks_hard_limits",
                f"{selection.variant_id} breaks a hard limit, and a plan is built on one only "
                "on the rider's decision. Take the violations to the rider with the ways out: "
                "another split, or a changed limit or day count, which is a new request "
                "version and propose-stages again. Where they keep this split, quote their "
                "words in over_limit_accepted and select it again: the plan is then a partial "
                "result (D-57). Nothing was saved.",
                {"variant_id": selection.variant_id, "violations": violations},
            )
        issues.append(
            Issue(
                code="selection_over_hard_limit",
                severity="warning",
                message=(
                    f"{selection.variant_id} breaks a hard limit and is kept on the rider's "
                    "words. The plan built on it fails validate-plan's hard limits and is a "
                    "partial result: the report names each day and limit (D-57)."
                ),
                detail={
                    "variant_id": selection.variant_id,
                    "violations": violations,
                    "words": selection.over_limit_accepted,
                },
            )
        )

    unknown = sorted(set(selection.alternatives) - set(held))
    if unknown:
        issues.append(
            Issue(
                code="alternative_not_in_proposal",
                severity="warning",
                message=(
                    f"The selection describes {', '.join(unknown)}, which {stages_path} "
                    "does not hold. Each alternative is keyed by a variant_id of the proposal."
                ),
                detail={"unknown": unknown, "variant_ids": list(held)},
            )
        )
    answered = proposal.request_record
    if newest_request is not None and newest_request != answered:
        issues.append(
            Issue(
                code="stages_stale",
                severity="warning",
                message=(
                    f"The proposal answers {answered}, and the run's newest request is "
                    f"{newest_request}. Run propose-stages against it before choosing."
                ),
                detail={"stages_request": answered, "request": newest_request},
            )
        )
    return chosen, issues


def research_not_merged(
    late: Sequence[str],
    open_plans: Sequence[OpenPlan],
    adjusted_days: Collection[int],
    merged: str | None,
) -> Issue | None:
    """A refusal where the adjustment would read research its own results never entered (D-71).

    ``late`` are saved results the newest merge (``merged``) does not join:
    a chained command line otherwise adjusts on an earlier merge -- a recorded
    run, where a refused merge left the pass-1 list in place -- and merging
    again always mends it. ``open_plans`` are the plans still being answered,
    which refuse only a day the draft adjusts: one day's research is never
    held for another day's (D-109). None where nothing is refused.
    """
    waiting = [plan for plan in open_plans if plan.day in adjusted_days]
    if not late and not waiting:
        return None
    parts = []
    if late:
        parts.append(
            f"{', '.join(late)} {'is' if len(late) == 1 else 'are'} saved and not in the newest "
            f"merge ({Path(merged).name if merged else 'the run holds none'}): run "
            "merge-research first."
        )
    if waiting:
        parts.append(
            "The draft adjusts "
            + ", ".join(
                f"day {plan.day}, whose research plan {plan.research_plan} still waits on "
                f"{', '.join(plan.topics)}"
                for plan in waiting
            )
            + ": save every topic's result and merge, or adjust that day later."
        )
    return Issue(
        code="research_not_merged",
        severity="error",
        message=" ".join(parts),
        detail={
            "results_not_merged": list(late),
            "merged_candidates": Path(merged).name if merged else None,
            "open": [plan.model_dump() for plan in waiting],
        },
    )


def unapplied(issues: Sequence[Issue]) -> Refusal:
    """The refusal of a set of adjustments of which one or more cannot be applied: none is."""
    errors = [issue for issue in issues if issue.severity == "error"]
    return Refusal(
        errors[0].code,
        f"{len(errors)} adjustment(s) cannot be applied, so none was: "
        + " ".join(issue.message for issue in errors)
        + " Nothing was saved.",
        {"issues": [issue.to_dict() for issue in issues]},
    )


# --- A break's reach ----------------------------------------------------------


def break_at(
    variant: StageVariant, name: str
) -> tuple[DayPlan, PlannedStop | None, str, float, dict[str, Any]]:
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
    raise Refusal(
        "break_not_found",
        f"{variant.variant_id} has no break {name!r}; it has {', '.join(names) or 'none'}.",
    )


def break_reach(
    discovered: Discovered,
    day: DayPlan,
    stop: PlannedStop | None,
    kind: str,
    at_km: float,
    placement: Mapping[str, Any],
    researched: set[tuple[str, int]],
    break_id: str,
    local_facts: LocalFacts | None = None,
) -> BreakReach:
    """The candidates in reach of one break, best first (D-60, D-86, D-87).

    The speed is the one the proposal timed detours at; without the day's
    legs the window is a quarter hour at that speed on the flat, as
    resolve-stops measures it (D-86).
    """
    arrival = stop.arrival if stop is not None else None
    categories = list((placement.get("targets") or {}).get(kind) or [])
    speed = float(placement["detour_speed_kmh"])
    window = window_km(at_km, speed)
    mark = next(m for m in (day.schedule or {}).get("stops") or [] if m.get("break_id") == break_id)
    reach = in_reach(
        discovered.places,
        categories,
        window,
        speed,
        researched,
        _moment(day, arrival),
        kind=kind,
        priority=tuple(placement.get("priority") or ()),
        prefer=tuple(mark.get("prefer") or ()),
        local_facts=local_facts,
    )
    taken = (
        (stop.name, round(stop.at_km, 3))
        if stop is not None and not stop.derived and stop.at_km is not None
        else None
    )
    return BreakReach(
        categories=categories,
        speed_kmh=speed,
        window=window,
        minutes=float(stop.duration_min) if stop is not None else 0.0,
        reach=reach,
        taken=taken,
    )


def _moment(day: DayPlan, arrival: str | None) -> Moment | None:
    """The arrival on the day's date, the hour alone without one, or None without either."""
    if not arrival:
        return None
    hour = dt.time.fromisoformat(arrival)
    return dt.datetime.combine(day.date, hour) if day.date else hour
