"""A variant's day: its schedule assessed, its stops placed and named (D-58, D-61).

``assess_day`` is one day's schedule as ``evaluate_day`` records it, with the
rider's resolved stops as additions and the overnight's detour folded in as a
costed distance (D-49). ``place_stops`` puts the day's stops through the one
placement step (``stops.placement.place_day_stops``, D-40) and ``label_stops`` gives each
its settlement label (D-83). ``StopContext`` is what placement reads beyond the
day, so every variant of a proposal is placed under the same rules. A rule-placed
break is named by ``break_id``, derived from what defines it, so the name holds
while the rule's marks hold (D-85).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip import survey
from gpx_to_trip.constants.pacing import AREA_STRETCH_H
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.constants.research import FUNNELS
from gpx_to_trip.constants.runs import SCHEDULE_ONLY_STOP_FIELDS
from gpx_to_trip.constants.stops import BACKUP_CATEGORIES
from gpx_to_trip.day.load import check_distance_and_ascent, evaluate_day
from gpx_to_trip.legs import ride_position
from gpx_to_trip.models.base import OFF_RIDE_PARTS, PlaceRef, place_ref
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.stages import BreakAdjustment, StageArea
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import PlannedStop, StretchBackups
from gpx_to_trip.reach import detour_min
from gpx_to_trip.settlements import label_point, label_span, near_point, near_span, town_sources
from gpx_to_trip.stops.backups import day_backups, only_service_removed
from gpx_to_trip.stops.placement import place_day_stops
from gpx_to_trip.stops.plan import derive_stop_plan
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.pacing import DaySchedule, TripPacing
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Span
from gpx_to_trip.types.stops import StopAddition, StopContext


def label_stops(stops: Sequence[PlannedStop], discovered: Discovered) -> list[PlannedStop]:
    """Each stop with its settlement label and what is around it (D-83).

    An area break is labelled by span membership, a point stop by the nearest
    node within the settlement radius, either by its addresses where it has no
    node; a stop with no position stays
    unlabelled. The label is None where the pass did not search settlements,
    so it never reads as no town.
    """
    searched = "settlement" in discovered.radius_m
    labelled = []
    for stop in stops:
        if stop.span is not None:
            names = label_span(discovered.places, stop.span.from_km, stop.span.to_km)
            near = near_span(
                discovered.places, discovered.radius_m, stop.span.from_km, stop.span.to_km
            )
        elif stop.at_km is not None:
            names = label_point(discovered.places, stop.at_km)
            near = near_point(discovered.places, discovered.radius_m, stop.at_km)
        else:
            labelled.append(stop)
            continue
        settlements = names if searched else None
        labelled.append(stop.model_copy(update={"settlements": settlements, "near": near}))
    return labelled


def _place_what(stop: Mapping[str, Any], by_ref: Mapping[str, Place]) -> str | None:
    """What the discovered place a scheduled stop took is, before its ref is stripped.

    The place is its placement's, the rule's or a decision's; else the one a
    decided stop names by ``osm_type``/``osm_id``. None for a position or an area.
    """
    ref = (stop.get("placement") or {}).get("place_ref")
    if ref is None and stop.get("osm_type") and stop.get("osm_id") is not None:
        ref = f"{stop['osm_type']}/{stop['osm_id']}"
    place = by_ref.get(ref) if ref else None
    return survey.identifying_what(place) if place is not None else None


def _candidate_km(candidate: StopCandidate) -> float | None:
    outcome = candidate.outcome
    if isinstance(outcome, (PlaceResolution, PositionResolution)):
        return outcome.at_km
    return None


Places = Mapping[tuple[str, int], Place]


def _stop_name(candidate: StopCandidate, places: Places | None = None) -> str:
    """What a rider's resolved stop is called in the plan.

    The title research named the place by, where it did: a place the run's
    merged research named from its own ``wikipedia`` tag's article
    (``resolve-stops``, D-41) carries a name the pass does not hold, unique
    where the mapped one is not («Pałac w Krzyżowej» for «Pałac»). Otherwise
    the rider's name, else the place's; a place mapped without a name is called
    as every other stop calls it, by what its tags say it is and its OSM
    reference (``survey.place_label``), never by the line, whose text holds the
    minutes and the rider's notes (D-83). Its category and kilometre only where
    the pass's places are not at hand. Where the reading holds the rider's own
    word (``called``), the name is the map's, shown beside it; a place mapped
    without one is named by the word. A position in a town is called by the
    town (D-83); any other position has no place, and the line is all there is
    to call it by.
    """
    reading, outcome = candidate.reading, candidate.outcome
    if isinstance(outcome, PlaceResolution) and reading.called:
        return outcome.name or reading.called
    if isinstance(outcome, PlaceResolution) and outcome.name:
        mapped = (places or {}).get(outcome.osm_key)
        if mapped is not None and mapped.name and outcome.name != mapped.name:
            return outcome.name
    if reading.name:
        return reading.name
    if isinstance(outcome, PlaceResolution):
        if outcome.name:
            return outcome.name
        place = (places or {}).get(outcome.osm_key)
        if place is not None:
            return survey.place_label(place, CATEGORIES[place.category])
        return f"{outcome.category} at km {outcome.at_km:.1f}"
    if isinstance(outcome, PositionResolution) and outcome.settlement:
        return outcome.settlement
    return reading.line


# The overnight's detour is ridden out and back (D-49): twice the
# straight-line offset of the area's night. Kept as it was built when the
# stops' reach budget gave way to their detour time (D-86). Half of it is
# each day's the night borders: the ride out ends the arriving day, the ride
# back starts the next (D-103).
_OVERNIGHT_DETOUR_FACTOR = 2.0
_OVERNIGHT_LEG_SHARE = 0.5


def overnight_legs_m(start: StageArea | None, end: StageArea | None) -> float:
    """A day's share of the overnight detours it borders, in metres (D-49, D-103).

    The ride back from the night it starts at and the ride out to the night it
    ends at, each half of that night's detour.
    """
    return sum(
        _OVERNIGHT_LEG_SHARE * _OVERNIGHT_DETOUR_FACTOR * area.night_offset_m
        for area in (start, end)
        if area is not None and area.night_offset_m is not None
    )


# A kilometre's ride_position as the part of the day it is in.
_KM_PART = {"in_ride": "ride", "before_ride": "before_ride", "after_ride": "after_ride"}


def on_day_km(at_km: float, from_km: float, to_km: float, last: bool) -> bool:
    """Whether a kilometre is the riding of the day from ``from_km`` to ``to_km``.

    A day's end kilometre is the next day's start, so the next day's, except on
    the last day. Every reader that places a kilometre on a day reads this one
    bound, so what ``fit-stops`` prices is what the day places (D-68).
    """
    return from_km <= at_km and (at_km < to_km or last)


def day_part_on(
    at_km: float | None,
    from_km: float,
    to_km: float,
    last: bool,
    area: StageArea | None = None,
    start_area: StageArea | None = None,
) -> tuple[bool, str | None]:
    """Whether a discovered place at ``at_km`` is the day's from ``from_km`` to ``to_km`` (D-109).

    What the ranking and research read a place's day by, a place having no
    rider's words: in the area of the night the day ends at, it is this day's,
    wherever in the area it lies -- where in it the rider sleeps is unknown
    (R-04) -- and ``after_ride``; in the area of the night the day starts
    from, the day before's. Anywhere else the kilometre places it. A rider's
    stop is placed by ``stop_on_day`` instead.
    """
    if at_km is None:
        return False, None
    if not last and area is not None and area.from_km <= at_km <= area.to_km:
        return True, "after_ride"
    if start_area is not None and start_area.from_km <= at_km <= start_area.to_km:
        return False, None
    if not on_day_km(at_km, from_km, to_km, last):
        return False, None
    return True, None


def stop_on_day(
    at_km: float | None,
    reading: StopReading,
    number: int,
    from_km: float,
    to_km: float,
    last: bool,
) -> tuple[bool, str | None]:
    """Whether a rider's resolved stop is day ``number``'s, and its part (D-39, D-107).

    An off-ride item (``before_ride``, ``after_ride``) is the day its reading
    names, whatever its kilometre: the planner read the day from the rider's
    words or the conversation, and the tool infers none, so one naming no day
    is on none (``propose-stages`` says so). Any other stop is the day whose
    riding passes its kilometre, its part the reading's, else the kilometre's
    (None here).
    """
    if at_km is None:
        return False, None
    part = reading.day_part
    if part in OFF_RIDE_PARTS:
        return (True, part) if reading.day == number else (False, None)
    if not on_day_km(at_km, from_km, to_km, last):
        return False, None
    return True, part


def day_areas(
    areas: Sequence[StageArea], start_km: float, end_km: float, last: bool
) -> tuple[StageArea | None, StageArea | None]:
    """The overnight areas a day starts from and ends in, by the kilometres it starts and ends at.

    None where no area holds the kilometre: the route's start, the last day's
    end, or a night the proposal holds no area for.
    """

    def holding(km: float) -> StageArea | None:
        return next((a for a in areas if a.from_km <= km <= a.to_km), None)

    return (
        holding(start_km) if start_km > 0 else None,
        None if last else holding(end_km),
    )


def _additions(
    span: Span,
    candidates: Sequence[StopCandidate],
    last: bool,
    number: int,
    pacing: TripPacing,
    places: Places | None = None,
) -> list[StopAddition]:
    """The rider's resolved stops inside the day, each with its line's length (D-90).

    The merge of marks then decides what a rule mark folded into one does to
    that length (D-85).
    """
    additions = []
    for candidate in candidates:
        if candidate.day_end:
            continue  # a pin is a night, not a stop (D-103)
        at_km = _candidate_km(candidate)
        reading = candidate.reading
        ours, part = stop_on_day(at_km, reading, number, span.from_km, span.to_km, last)
        if not ours:
            continue
        minutes, origin, basis = _line_length(reading, pacing)
        additions.append(
            StopAddition(
                name=_stop_name(candidate, places),
                minutes=minutes,
                placed_by=f"the rider's line, resolved as {candidate.candidate_id}{basis}",
                at_km=at_km,
                source_ids=list(reading.minutes_source_ids),
                kind=reading.kind,
                candidate_id=candidate.candidate_id,
                minutes_origin=origin,
                day_part=part,
            )
        )
    return additions


def _line_length(reading: StopReading, pacing: TripPacing) -> tuple[float, str, str]:
    """A rider's line's minutes, their origin, and the words for a figure not given (D-90).

    A figure with the sources it was read from is the source's, put in the
    request by the rider's yes (D-60, D-68); a figure alone is the
    rider's, 0 included -- the rider riding past. Without one a ``meal`` line
    is a meal with no length, which the day's merge sizes -- the rider's meal
    length for the day's first meal, else a share of the food owed -- so it
    leaves here at 0 with origin ``effort``; any other, ``food`` included, is
    none: zero, and never the effort model's share.
    """
    if reading.minutes is not None:
        return reading.minutes, "source" if reading.minutes_source_ids else "rider", ""
    if reading.kind == "meal":
        return 0.0, "effort", "; no length was given, so it takes the day's meal length"
    return 0.0, "none", "; no length was given, so it counts as 0"


def evaluate(
    span: Span,
    area: StageArea | None,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    last: bool,
    number: int = 1,
    detour_minutes: float = 0.0,
    places: Places | None = None,
    start_area: StageArea | None = None,
) -> tuple[DaySchedule, float, list[Issue]]:
    """One day as ``evaluate_day`` computes it, its overnight detour, its violations.

    The overnight detours the day borders are folded into it as a costed
    distance (D-49): the ride back from ``start_area``, the night it starts at,
    and the ride out to ``area``, the night it ends at, half of each (D-103).
    The record is ``schedule_record``'s, built apart because the split's search
    reads only the violations.
    """
    detour_m = overnight_legs_m(start_area, area)
    terms = request.for_day(number)
    legs = span.legs()
    plan = derive_stop_plan(
        legs, pacing, _additions(span, candidates, last, number, pacing, places)
    )
    additions = plan.additions
    day = evaluate_day(
        number,
        terms.start_time,
        _ridden_km(span, detour_m),
        span.ascent_m,
        pacing=pacing.on_day(terms),
        limits=terms.limits,
        stop_plan=plan,
        stop_additions=additions,
        ride_from_km=span.from_km,
        ride_to_km=span.to_km,
        detour_minutes=detour_minutes,
    )
    return day, detour_m, list(day.violations)


def stretch_violations(
    span: Span,
    area: StageArea | None,
    limits: DailyLimits,
    start_area: StageArea | None = None,
) -> list[Issue]:
    """The day's distance and ascent against ``limits``, as ``evaluate`` checks them, no schedule built.

    What a day with no hard time limit can miss: its distance, the overnight
    legs it borders included, and its ascent need its stretch alone.
    """
    distance_km = _ridden_km(span, overnight_legs_m(start_area, area))
    return check_distance_and_ascent(distance_km, span.ascent_m, limits)


def _ridden_km(span: Span, detour_m: float) -> float:
    """The day's ridden distance: its stretch and the overnight legs it borders (D-49)."""
    return span.distance_km + detour_m / 1000.0


def schedule_record(day: DaySchedule, detour_m: float, violations: Sequence[Issue]) -> dict:
    """The day's record, as a plan day has always carried it.

    The clock times the report reads, the stop budget's derivation, the
    additions and what placed them, time off the bike at either end (D-38,
    D-39), so a variant's day becomes the plan's with nothing left to compute
    (D-61).
    """
    return {
        **day.to_dict(),
        "detour_m": round(detour_m, 1),
        "violations": [v.to_dict() for v in violations],
    }


def assess_day(
    span: Span,
    area: StageArea | None,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    last: bool,
    number: int = 1,
    detour_minutes: float = 0.0,
    places: Places | None = None,
    start_area: StageArea | None = None,
) -> tuple[dict, list[Issue]]:
    """One day's record (``schedule_record``) and its violations (``evaluate``)."""
    day, detour_m, violations = evaluate(
        span, area, request, pacing, candidates, last, number, detour_minutes, places, start_area
    )
    return schedule_record(day, detour_m, violations), violations


def _decided(
    span: Span,
    candidates: Sequence[StopCandidate],
    last: bool,
    number: int,
    discovered: Discovered,
    pacing: TripPacing,
    merged: Sequence[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    """The rider's resolved stops inside the day, as the stop documents placement takes.

    A place outcome names its OSM reference, so its cost and weight are reported
    against the place (D-40); a position outcome has no place and keeps the
    rider's kilometre, its figures unknown. A position in a town cites the
    discovery source its node came from, which is what established the town is
    there (D-83); one in a dense area cites the searches its sights came from
    and costs the ride out to the nearest of them. The minutes and purposes are the day's load's own, after the
    merge of marks (``merged``, the schedule's additions): the line's length
    (``_line_length``), or a folded mark's where D-85 has it win.
    """
    by_ref = {str(a["candidate_id"]): a for a in merged if a.get("candidate_id") is not None}
    places = discovered.by_reference()
    stops = []
    for candidate in candidates:
        if candidate.day_end:
            continue  # a pin is a night, not a stop (D-103)
        at_km = _candidate_km(candidate)
        reading, outcome = candidate.reading, candidate.outcome
        ours, part = stop_on_day(at_km, reading, number, span.from_km, span.to_km, last)
        if not ours:
            continue
        minutes, origin, _ = _line_length(reading, pacing)
        load = by_ref.get(candidate.candidate_id) or {}
        duration = float(load.get("minutes", minutes))
        purposes = list(load.get("purposes") or [reading.kind])
        stop: dict[str, Any] = {
            "name": _stop_name(candidate, places),
            "kind": reading.kind,
            "minutes": duration,
            "minutes_origin": load.get("minutes_origin") or origin,
            "at_km": at_km,
            # Every rider's stop says its part: the reading's, else the
            # kilometre's (D-39, D-107).
            "day_part": part or _KM_PART.get(ride_position(at_km, span.from_km, span.to_km)),
            "candidate_id": candidate.candidate_id,
            "resolution": outcome.resolution,
            "purposes": purposes,
        }
        if reading.places:
            stop["places"] = [inside.model_dump(mode="json") for inside in reading.places]
        if reading.called and (isinstance(outcome, PlaceResolution) or reading.name):
            stop["called"] = reading.called
        # The sources a sourced figure was read from are the stop's (D-90).
        stop["source_ids"] = list(reading.minutes_source_ids)
        if isinstance(outcome, PlaceResolution):
            stop["osm_type"] = outcome.osm_type
            stop["osm_id"] = outcome.osm_id
        elif isinstance(outcome, PositionResolution) and outcome.area is not None:
            area = outcome.area
            stop["dense_area"] = area.model_dump(mode="json")
            # The searches its sights were counted in established it (D-83).
            counted = next(f.categories for f in FUNNELS.values() if f.clusters)
            stop["source_ids"] += [i for c in counted for i in discovered.source_ids.get(c, ())]
            if area.settlement and not reading.name:
                stop["town"] = area.settlement
            # Ridden to as its nearest sight is, out and back (D-86).
            ref = PlaceRef.parse(area.ref)
            nearest = places.get(ref.osm_key) if ref is not None else None
            if nearest is not None:
                stop["detour_min"] = detour_min(nearest, pacing.speed.detour_speed_kmh)
        elif isinstance(outcome, PositionResolution) and outcome.settlement:
            stop["source_ids"] += town_sources(
                discovered.places, discovered.source_ids, outcome.settlement
            )
            if not reading.name:
                stop["town"] = outcome.settlement
            # Over a settlement the stop is on the route: no detour (D-83, D-86).
            stop["detour_min"] = 0.0
        stops.append(stop)
    return stops


def place_stops(
    span: Span,
    schedule: Mapping[str, Any],
    number: int,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    last: bool,
    context: StopContext,
    area_h: float | None,
    adjustments: Sequence[BreakAdjustment] = (),
    area: StageArea | None = None,
    start_area: StageArea | None = None,
) -> tuple[list[PlannedStop], dict[str, Any], list[StretchBackups]]:
    """The day's stops through the one placement step (D-40), what it was run with,
    and the backups between them (D-88).

    The legs are the view's, at the trip's pace -- the same ones that budgeted
    the day -- so a break moves by the figures that placed it.
    """
    legs = span.legs()
    leg_times = [pacing.speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
    date = request.date_of(number)
    day = {
        "start_time": schedule["start_time"],
        "riding_start_time": schedule["riding_start_time"],
        "stops": schedule["stops"],
        "stop_additions": schedule["stop_additions"],
    }
    decided = _decided(
        span,
        candidates,
        last,
        number,
        context.discovered,
        pacing,
        schedule.get("stop_additions") or (),
    )
    places = context.discovered.by_reference()
    # A place the rider declined is never placed, as §6's decline is not: the
    # request's decline holds for every proposal, not only the adjusted one.
    exclude = {(a.osm_type, a.osm_id) for a in adjustments if a.action == "decline"}
    exclude |= request.preferences.declined_keys()
    index_of = {stop.get("break_id"): i for i, stop in enumerate(schedule["stops"])}
    # A break the day built here lacks, a stop taking it in (D-85), carries no
    # settle or move: said after placement (D-89), never indexed.
    held = [a for a in adjustments if a.action == "decline" or a.break_id in index_of]
    dropped = [a for a in adjustments if a not in held]
    settle = {
        index_of[a.break_id]: places[(a.osm_type, a.osm_id)] for a in held if a.action == "settle"
    }
    move = {index_of[a.break_id]: a.at_km for a in held if a.action == "move"}
    local_facts = LocalFacts(request)
    placed = place_day_stops(
        day,
        legs,
        leg_times,
        context.discovered,
        context.targets,
        decided=[("stop-candidates", {"stops": decided})] if decided else (),
        speed_kmh=pacing.speed.detour_speed_kmh,
        date=date,
        area_h=area_h,
        researched=context.researched,
        exclude=exclude,
        settle=settle,
        move=move,
        # The readings are for a named variant; an area break already offers its
        # stretch (D-65).
        reading_h=None if area_h is not None else AREA_STRETCH_H,
        priority=context.priority,
        local_facts=local_facts,
        # The overnight legs the day's riding counts (D-49): the ride back
        # from the night it starts at comes before every arrival on the ride,
        # the ride out to the night it ends at before the visits after it.
        start_leg_h=pacing.speed.riding_time_h(overnight_legs_m(start_area, None) / 1000, 0.0),
        end_leg_h=pacing.speed.riding_time_h(overnight_legs_m(None, area) / 1000, 0.0),
    )
    by_ref = {p.place_ref: p for p in context.discovered.places}
    stops = label_stops(
        [
            PlannedStop.model_validate(
                {k: v for k, v in stop.items() if k not in SCHEDULE_ONLY_STOP_FIELDS}
                # What its place is, read while the stop still names it (D-88).
                | {"what": _place_what(stop, by_ref)}
            )
            for stop in placed.stops
        ],
        context.discovered,
    )
    # Each local fact the stops' readings cite, once for the day (D-101).
    cited = list(
        dict.fromkeys(
            fact_id
            for stop in stops
            if stop.placement is not None and stop.placement.hours is not None
            for fact_id in stop.placement.hours.local_facts
        )
    )
    record = {
        "local_facts": [local_facts.cited[i].model_dump(mode="json") for i in cited],
        "detour_speed_kmh": pacing.speed.detour_speed_kmh,
        # The rider's interest_categories, which every candidate's weight read
        # (A-19), so query-break weighs the same places the same way.
        "priority": list(context.priority),
        "targets": {kind: list(names) for kind, names in context.targets.items()},
        "area_h": area_h,
        "date": date.isoformat() if date else None,
        # Research runs after §4, so at §4 nothing here was weighed by it.
        "researched": bool(context.researched),
        "issues": [issue.to_dict() for issue in placed.issues],
    }
    if adjustments:
        record["adjustments"] = [a.model_dump(mode="json") for a in adjustments]
    # Cut at the stops as placed, so a move or a settle moves the stretches.
    backups = day_backups(
        stops, context.discovered, span.from_km, span.to_km, pacing.speed.detour_speed_kmh
    )
    record["issues"] += [
        issue.to_dict()
        for issue in only_service_removed(
            stops,
            context.discovered,
            span.from_km,
            span.to_km,
            _folded_away(schedule, context.discovered, pacing.merge_window_km),
        )
    ]
    record["issues"] += [issue.to_dict() for issue in _not_carried(dropped, stops)]
    return stops, record, backups


def _not_carried(dropped: Sequence[BreakAdjustment], stops: Sequence[PlannedStop]) -> list[Issue]:
    """Each settle or move whose break a stop of the day took in, so it is not carried (D-89).

    A settle is ``info`` where a stop of the day holds its place and a
    ``warning`` where none does, as ``save-plan`` reads an earlier selection's;
    a move is ``info``: the break's rest is taken in the stop that folded it.
    """
    held = {stop.placement.place_ref: stop for stop in stops if stop.placement is not None}
    issues = []
    for adjustment in dropped:
        folded = f"Break {adjustment.break_id} is taken in by a stop of the day (D-85)"
        detail = {"break_id": adjustment.break_id, "action": adjustment.action}
        if adjustment.action == "move":
            issues.append(
                Issue(
                    code="move_not_carried",
                    severity="info",
                    message=f"{folded}, so its move to km {adjustment.at_km} is not carried.",
                    detail={**detail, "at_km": adjustment.at_km},
                )
            )
            continue
        ref = place_ref(str(adjustment.osm_type), int(adjustment.osm_id or 0))
        stop = held.get(ref)
        detail |= {
            "place_ref": ref,
            "held_by": None if stop is None else {"name": stop.name, "at_km": stop.at_km},
        }
        issues.append(
            Issue(
                code="settle_not_carried",
                severity="info" if stop is not None else "warning",
                message=f"{folded}, so its settle on {ref} is not carried: "
                + (
                    f"the stop {stop.name!r} (km {stop.at_km}) holds that place."
                    if stop is not None
                    else "no stop of the day holds that place. Tell the rider it is dropped, "
                    "or place the stop there."
                ),
                detail=detail,
            )
        )
    return issues


def _folded_away(
    schedule: Mapping[str, Any], discovered: Discovered, window_km: float
) -> list[tuple[Place, str]]:
    """The services inside the window of each mark the merge folded into a rider's stop.

    What the fold took a stop away from (D-89): the rest the rider's
    Platforma stop absorbed was due beside Rabat, the only shop for 45 km.
    """
    lost: list[tuple[Place, str]] = []
    for found in schedule.get("violations") or []:
        if found.get("code") != "break_absorbed_by_rider_stop":
            continue
        detail = found.get("detail") or {}
        folded = " and ".join(detail.get("folded") or ["rule"])
        for km in detail.get("folded_at_km") or []:
            change = (
                f"the {folded} mark due at km {km:.1f} folded into the rider's "
                f"{detail.get('rider_stop')} (km {float(detail.get('rider_stop_at_km') or 0):.1f})"
            )
            lost += [
                (place, change)
                for place in discovered.places
                if place.category in BACKUP_CATEGORIES and abs(place.at_km - km) <= window_km
            ]
    return lost


def unresolved_note(candidates: Sequence[StopCandidate]) -> list[str]:
    """What makes a day provisional: every unresolved line, by its id.

    With no kilometre, every day is one it could fall in.
    """
    return [
        f"{c.reading.field} line {c.reading.line!r} ({c.candidate_id}) is unresolved; "
        "this day may have to hold it."
        for c in candidates
        if isinstance(c.outcome, UnresolvedResolution) and not c.day_end
    ]


def break_id(day: int, stop: Mapping[str, Any]) -> str:
    """A rule-placed break's name: its day, its kind and its riding-time mark.

    Derived from what defines the break, as a stop candidate's id is derived
    from its line (D-55), so it holds while the rule's marks hold -- a break
    moved, settled or declined leaves it as it was -- and changes when the
    marks do: a new pace, a new split, or a rider stop that resets the marks
    after it (D-85), which is a different break. Riding time excludes stops, so
    a stop added before the mark does not move it. The position along the
    route is the fallback for a break with no mark.
    """
    kind = str(stop.get("kind", "other"))
    mark = stop.get("after_h")
    if isinstance(mark, int | float):
        return f"d{day}-{kind}-{float(mark):.2f}h"
    return f"d{day}-{kind}-km{float(stop.get('at_km') or 0.0):.2f}"


def name_breaks(stops: Sequence[dict[str, Any]], day: int) -> None:
    """Give each of a day's rule-placed breaks its ``break_id``, made unique if two coincide."""
    seen: dict[str, int] = {}
    for stop in stops:
        name = break_id(day, stop)
        seen[name] = seen.get(name, 0) + 1
        stop["break_id"] = name if seen[name] == 1 else f"{name}-{seen[name]}"
