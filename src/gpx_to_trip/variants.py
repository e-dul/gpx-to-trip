"""What §4 and §6 decide about a stage variant, apart from computing it.

``stage.proposal`` computes a proposal's variants and ``stage.adjust`` adjusts one (D-57, D-60); the
stage commands read and write the run. What they decide of a proposal on the way
is here, over values (docs/development/tools.md § How a command is built):

- **Proposing.** ``propose`` stages the route at the request's pacing and
  returns every figure the proposal stores, refusing a route with no bins;
  ``check_overnight`` refuses a multi-day request whose pass never searched
  overnight (D-84).
  ``candidate_notes`` says the request's stops are unaccounted for, or were
  resolved against another request version. ``removed_services`` lists each
  merge that removed a day's only service once, naming its variants (D-89).
  ``off_ride_stops_unplaced`` names a rider's off-ride stop a variant holds on
  no day (D-107), and ``stops_without_minutes`` the rider's stops nothing gave
  a length (D-90).
- **Reading a variant to the rider.** ``variant_readings`` is §4.1's list: a
  stop with somewhere else to go (D-65), a meal whose window holds no food
  (D-68), and, where the request is silent on resupply, a stretch with no
  shop longer than the stop rhythm (D-88).
- **What a response shows of a variant.** ``variant_summary`` and
  ``day_rows``: each day with its clock times, its sun times, what was found
  on it and one row per stop, copied from the variant, a duration only
  rounded to the minute and written out so the agent quotes it rather than
  converting it (D-34). ``track_unreadable`` says why a call's days have no
  sun times (D-75).

What is decided once a variant is chosen is ``stage.selected``.

A refused input raises ``Refusal`` with the code the response carries.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.places import SECOND_GROUP
from gpx_to_trip.models.base import OFF_RIDE_PARTS
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import (
    AskedSplits,
    RuledOutCount,
    StageProposal,
    StageVariant,
)
from gpx_to_trip.models.stop_candidates import StopCandidate, StopCandidates, StopReading
from gpx_to_trip.models.stops import PlannedStop
from gpx_to_trip.pacing import interval_km, trip_pacing
from gpx_to_trip.reach import detour_min
from gpx_to_trip.route_table import overnight_areas, route_view
from gpx_to_trip.settlements import empty_reading
from gpx_to_trip.stage.outline import asked_splits, outline
from gpx_to_trip.stage.proposal import DaySchedules, offered, propose_variants
from gpx_to_trip.stage.readings import (
    days_beyond_split,
    spare_time,
    summary_issues,
    with_daylight,
)
from gpx_to_trip.stops.backups import meal_reading, rest_at_stop, supplies_gaps
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.route import Proposed
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.clock import quoted_duration

__all__ = [
    "candidate_notes",
    "check_overnight",
    "day_rows",
    "off_ride_stops_unplaced",
    "proposal_pacing",
    "propose",
    "removed_services",
    "stops_without_minutes",
    "track_unreadable",
    "variant_readings",
    "variant_summary",
]


# --- Proposing --------------------------------------------------------------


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


def propose(
    request: TripRequest,
    bins: Sequence[Mapping[str, Any]],
    discovered: Discovered,
    candidates: Sequence[StopCandidate],
    *,
    pins: Sequence[StopCandidate] = (),
    asked: AskedSplits | None = None,
    assumed: Collection[str] = (),
    locate: Callable[[float], tuple[float, float]] | None,
    bins_path: str,
    breaks_searched: bool = True,
) -> Proposed:
    """The route staged at the request's pacing: the day counts, the variants, the issues.

    ``assumed`` are the request's values the planner assumed, by path: a
    buffer among them is labelled as theirs. ``breaks_searched`` is whether the
    pass looked for what a break is placed at: until it has, the outline is
    the whole answer, the nights pinned or not (D-84).
    """
    pacing = trip_pacing(request, assumed=assumed)
    overnight = [p for p in discovered.places if p.category == "overnight"]
    view = route_view(bins, pacing.speed, overnight)
    if not view:
        raise Refusal(
            "route_bins_empty", f"{bins_path} holds no bins, so there is no route to stage."
        )
    context = StopContext(discovered, priority=tuple(request.preferences.interest_categories))
    schedules = DaySchedules(view, request, pacing, candidates, context, pins)
    counts, below = offered(schedules)
    lines = outline(schedules, counts)
    weighed, not_weighed = asked_splits(schedules, asked) if asked is not None else ([], [])
    variants = propose_variants(schedules, counts)
    variants = [with_daylight(variant, request, locate) for variant in variants]
    waiting = bool(variants) and not breaks_searched
    if waiting:
        variants = []
    summary = summary_issues(variants, request, counts, candidates, lines)
    if waiting:
        # Nothing is left to pin, and no count is without a split: it only waits.
        over = [i for i in summary if i.code == "no_split_meets_hard_limits"]
        summary = [_breaks_still_searching(), *over]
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
        windows=schedules.windows,
        variants=variants,
        issues=[
            *summary,
            *removed_services(variants),
            *off_ride_stops_unplaced(variants, candidates),
            *stops_without_minutes(variants, candidates),
            *not_weighed,
            *days_beyond_split(request, [*counts, *(line.day_count for line in weighed)]),
        ],
    )


def _breaks_still_searching() -> Issue:
    """The days are known and their breaks are not: the second search is still out (D-84)."""
    return Issue(
        code="breaks_still_searching",
        severity="info",
        message=(
            f"{' and '.join(SECOND_GROUP)} are not searched yet, so no break is placed and there "
            "is no variant. The outline holds the days; their finish times are approximate. Once "
            "find-places-along-route without --first-group has returned, an empty apply-change "
            "draft proposes the days in full."
        ),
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


def off_ride_stops_unplaced(
    variants: Sequence[StageVariant], candidates: Sequence[StopCandidate]
) -> list[Issue]:
    """Each rider's off-ride stop a variant holds on no day, naming the variants (D-107).

    The stop is placed on its reading's day only, so a reading naming none --
    one stored before readings named it -- is on no day of any variant, and one
    naming a day a variant does not have is on none of that variant's. A
    stated day count is checked at ``resolve-stops``; this says which variants
    leave the stop out rather than letting it vanish.
    """
    issues: list[Issue] = []
    for candidate in candidates:
        reading = candidate.reading
        if not isinstance(reading, StopReading) or reading.day_part not in OFF_RIDE_PARTS:
            continue
        where = {"field": reading.field, "line": reading.line}
        if reading.day is None:
            issues.append(
                Issue(
                    code="off_ride_stop_without_day",
                    severity="warning",
                    message=(
                        f"{reading.field} line {reading.line!r} is read {reading.day_part} "
                        "and names no day, so no variant holds it. Read its day and run "
                        "resolve-stops again."
                    ),
                    detail={**where, "day_part": reading.day_part},
                )
            )
            continue
        short = [v.variant_id for v in variants if v.day_count < reading.day]
        if short:
            issues.append(
                Issue(
                    code="off_ride_stop_past_last_day",
                    severity="warning",
                    message=(
                        f"{reading.field} line {reading.line!r} is read as day "
                        f"{reading.day}'s, and {', '.join(short)} end before it, so they hold "
                        "the stop on no day. Pick a variant with that day, or ask the rider "
                        "which day it is."
                    ),
                    detail={**where, "day": reading.day, "variants": short},
                )
            )
    return issues


def stops_without_minutes(
    variants: Sequence[StageVariant], candidates: Sequence[StopCandidate]
) -> list[Issue]:
    """The rider's stops left at zero because nothing gave them a length, in one issue (D-90).

    Read off the placed stops, so a line that took a meal's length or a folded
    mark's (D-85) is not among them, and neither is a stated 0, whose origin is
    the rider's. Each names its day and the variants that hold it so.
    """
    lines = {c.candidate_id: c.reading.line for c in candidates}
    found: dict[tuple[str, int], dict[str, Any]] = {}
    for variant in variants:
        for day in variant.days:
            for stop in day.stops:
                if stop.minutes_origin != "none" or stop.candidate_id not in lines:
                    continue
                row = found.setdefault(
                    (stop.candidate_id, day.day),
                    {
                        "candidate_id": stop.candidate_id,
                        "line": lines[stop.candidate_id],
                        "kind": stop.kind,
                        "day": day.day,
                        "at_km": stop.at_km,
                        "variants": [],
                    },
                )
                row["variants"].append(variant.variant_id)
    if not found:
        return []
    return [
        Issue(
            code="stop_without_minutes",
            severity="warning",
            message=(
                "The rider gave these stops no length, so each counts as 0 minutes: "
                + "; ".join(
                    f"{row['line']!r} (day {row['day']}, {', '.join(row['variants'])})"
                    for row in found.values()
                )
                + ". Suggest a length for each and ask the rider; 0 is an answer too, a stop "
                "ridden past."
            ),
            detail={"stops": list(found.values())},
        )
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

    ``meal_choice`` (D-88): a ride's meal whose place the rider has not
    picked, with the food in its merge window, A-18's quarter hour at the
    trip's pace, each priced by its detour: the rider picks, and research
    goes to the pick. ``meal_in_food_gap`` where the window holds no food --
    the rider is asked the meal's time or place, with the nearest food either
    way. Whatever the request says: a meal needs food.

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
    window, speed = pacing.merge_window_km, pacing.speed.detour_speed_kmh
    for day in variant.days:
        for stop in day.stops:
            meal = meal_reading(stop, discovered, window, speed)
            if meal is not None:
                # Asked in §4.1's second round, with the services, never the first.
                found.append({**meal, "day": day.day, "rider_stop": False})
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
    """Each place the rider picked for research that no stop takes or lists to see (D-67, D-83)."""
    taken = {
        stop.placement.place_ref
        for day in variant.days
        for stop in day.stops
        if stop.placement is not None and stop.placement.place_ref
    } | {inside.ref for day in variant.days for stop in day.stops for inside in stop.places}
    # A pick may be a place the pass set aside, named by the rider (D-84).
    places = {p.place_ref: p for p in discovered.named}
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
        # The overnight area the day ends in; null on the last day.
        "night": day.overnight.area if day.overnight is not None else None,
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
    area = stop.span or stop.dense_area
    return {
        "break_id": stop.break_id,
        "name": stop.name,
        "kind": stop.kind,
        "at_km": stop.at_km,
        "arrival": stop.arrival,
        "minutes": stop.minutes,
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
        "area_km": [area.from_km, area.to_km] if area is not None else None,
        "settlements": stop.settlements,
        # Read from the stop's own label and counts, never computed afresh.
        "settlement_reading": empty_reading(stop.settlements, stop.near),
        "alternatives": len(stop.alternatives),
    }


# --- Choosing and adjusting ---------------------------------------------------


# --- A break's reach ----------------------------------------------------------
