"""Where a day's stops go: the one placement step.

A stop is placed against three criteria and they are the same three wherever a
stop comes from: the position the rule derived from riding time, the minutes it
takes to ride out to a candidate and back (D-86, ``reach``), and what the
candidate is worth (D-87, ``weights``) -- the weight that also carries what the
run's research established about it. ``place_day_stops`` applies all three in one
pass, so the arithmetic happens once and the figures it chose on travel with
the stop (D-40).

A hand-decided stop is placed by the same arithmetic as a derived one: it
keeps the place the decision named, and the cost and weight are *reported*
rather than used to choose, because a decision is not a candidate ranking.

What stayed out, each in a module of its own: the match of a rule-placed
stop to a place (``stops.match``), a decided stop (``stops.decided``), the
readings that are never applied (``stops.readings``), the backups and gaps
(``stops.backups``), the arrival times (``arrivals``), and reading one
``opening_hours`` value (``hours``).

Nothing here touches the network. Reading the files is the command line's job.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace
from typing import Any

from gpx_to_trip import hours, survey
from gpx_to_trip.arrivals import DayClock, order_mark
from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.constants.stops import AREA_OPTIONS
from gpx_to_trip.hours import hours_sentence
from gpx_to_trip.legs import km_at_riding_h, part_position, riding_h_at_km, window_km
from gpx_to_trip.models.stops import StopAlternative, StopSpan
from gpx_to_trip.reach import detour_min
from gpx_to_trip.stops.decided import decided_place, place_decided
from gpx_to_trip.stops.match import (
    apply_match,
    hours_issues,
    match_issues,
    match_stop,
    places_by_category,
)
from gpx_to_trip.stops.readings import break_reading, purpose_reading
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Leg
from gpx_to_trip.types.stops import DecidedStop, Placed, StopMatch, StopPosition
from gpx_to_trip.utils.clock import Moment, clock_text
from gpx_to_trip.weights import candidate_weight, is_researched, purpose_of

__all__ = ["Placed", "place_day_stops"]


# How far an area break runs either side of the riding mark the rule placed it
# at, in riding hours (A-18), defined beside the merge it is also the window of
# (``schedule.AREA_STRETCH_H``, D-85). Breaks fall an hour apart
# (A-12), so half an hour either side is the most before two breaks share a
# candidate; a quarter leaves a gap between neighbouring stretches as wide as
# each. Hours rather than kilometres so the stretch follows the trip's pace: at
# A-05's 16 km/h it is about 4 km either way. One route's reasoning, not yet
# judged on another.


def place_day_stops(
    day: Mapping[str, Any],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    discovered: Discovered,
    targets: Mapping[str, Sequence[str]],
    decided: Sequence[tuple[str, Mapping[str, Any]]] = (),
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
    date: dt.date | None = None,
    area_h: float | None = None,
    exclude: Collection[tuple[str, int]] = (),
    settle: Mapping[int, Place] | None = None,
    move: Mapping[int, float] | None = None,
    reading_h: float | None = None,
    priority: Sequence[str] = (),
    local_facts: LocalFacts | None = None,
    start_leg_h: float = 0.0,
    end_leg_h: float = 0.0,
) -> Placed:
    """Place every stop of one day against the position, the cost and the weight.

    The one placement step (D-40), taking the day's legs and their riding times
    as values, so a caller that built them -- stage proposal, from the route
    view -- places with the same arithmetic as one reading a saved day. ``day``
    is the day's schedule as recorded: its ``stops``, its ``stop_additions``
    and its start time.

    With ``area_h``, a rule-placed break commits to a stretch rather than a
    place: the riding hours either side of its mark, its candidates counted
    and the best named as options (D-58, A-18). A break whose
    stretch holds no candidate is matched as any other, and so ends a position
    with its search. A decided stop is never an area: a decision named it.

    §6's two adjustments (D-60). ``exclude`` takes OSM references
    out of the day's candidates, so a declined place is not chosen again and
    the break is placed without it. ``settle`` maps a rule-placed stop's index
    to the place a decision chose for it: the break takes that place at its own
    minutes, and the cost and weight are reported against it, not ranked.

    One pass over both kinds of stop a day has. A rule-placed position is
    resolved against the discovered places, cheapest weighted cost inside the
    budget taking it (D-25, D-31, D-87). A stop a decision placed -- a
    researched visit, something the rider asked for, arriving in the same stop
    documents ``assemble-day`` takes -- keeps the place the decision named and
    has its cost and weight *reported* against the same budget. The decision is
    not re-ranked: a worker can establish what no tag says, and a weight that
    overruled that would make research worth less than a bench.

    Both come out carrying a ``placement``, so the plan holds the figures the
    choice was made on rather than prose a reader has to parse. The day's own
    stops are copied, never edited in place: a step that rewrites another
    step's artifact destroys the evidence of the first (D-22).

    ``decided`` pairs each document's path with the document, so a finding can
    name the file a stop came from.

    ``date`` is the day the ride happens, which the schedule does not carry: a
    weekday or a month in a mapped ``opening_hours`` cannot be read without it,
    and without it those values are reported unknown rather than guessed at.
    ``local_facts`` reads that date where the route is: a public holiday, a
    trading-ban day, a chain's facts (D-101).

    ``start_leg_h`` and ``end_leg_h`` are the overnight legs the day's riding
    counts and the legs do not (D-49, D-103): the ride back from the night it
    starts at, before every arrival on the ride, and the ride out to the night
    it ends at, before the visits after the ride.

    ``reading_h`` adds D-65's readings, never applied: each
    rule-placed break that is not an area reads its kilometre against the best
    one within that many riding hours of its mark, and each decided stop whose
    named place does not serve its kind lists the places that do. ``move``
    maps a rule-placed break's index to the kilometre the agent moved it to:
    the break is placed from there at its own minutes, and the breaks after it
    keep their marks. ``priority`` is the rider's ``interest_categories``,
    which orders what the readings name (D-53).
    """
    stops = [dict(stop) for stop in (day.get("stops") or []) if isinstance(stop, dict)]
    for index, to_km in (move or {}).items():
        if 0 <= index < len(stops):
            moved_from = stops[index].get("at_km")
            stops[index]["at_km"] = to_km
            reached = riding_h_at_km(to_km, legs, leg_times)
            if reached is not None:
                stops[index]["after_h"] = reached
            stops[index]["moved_from_km"] = moved_from
    if move:
        day = {**day, "stops": stops}
    settle = dict(settle or {})
    if exclude:
        excluded = set(exclude)
        discovered = replace(
            discovered,
            places=[p for p in discovered.places if p.osm_key not in excluded],
        )
    clock = DayClock(day, date, legs, leg_times, start_leg_h)
    passes = _day_pass(stops, decided, discovered, settle, legs, leg_times, clock, end_leg_h)
    by_category = places_by_category(discovered.places)
    claimed: set[tuple[str, int, str]] = set()
    arrivals: dict[int, Moment] = {}
    areas: dict[int, dict[str, Any]] = {}
    ruled: dict[int, StopMatch] = {}
    settled: dict[int, StopMatch] = {}
    issues: list[Issue] = []
    placed_decided: list[DecidedStop] = []
    # The stops as the pass leaves them, by where they are reached; the
    # breaks are rewritten after it, so they are kept by index.
    out: dict[str, list[dict[str, Any] | int]] = {
        "before_ride": [],
        "on_ride": [],
        "after_ride": [],
        "none": [],
    }
    # What the rider's lines taken before one at the same position take: they
    # follow each other in the documents' order, which is the request's
    # (D-39), and no stop counts its own minutes. Keyed by the position's
    # riding hour, or ``before_ride`` and ``after_ride``.
    earlier_min: dict[str | float, float] = {}

    def mark_of(stop: Mapping[str, Any]) -> float | None:
        mark = stop.get("after_h")
        return float(mark) if isinstance(mark, int | float) else None

    def position_of(index: int, at_time: Moment | None, window: tuple[float, float] | None):
        stop = stops[index]
        return StopPosition(
            index=index,
            kind=str(stop.get("kind", "other")),
            at_km=float(stop["at_km"]),
            at_time=at_time,
            minutes=float(stop.get("minutes") or 0.0),
            window=window,
            prefer=tuple(stop.get("prefer") or ()),
            priority=tuple(priority),
        )

    def detour_of(place: Place | None) -> float:
        return detour_min(place, speed_kmh) if place is not None else 0.0

    # Every stop in the order the rider reaches it (D-86): the visits before
    # the ride, the stops on it along the route with a break first at one
    # position, then the visits after it. Each is read and published at one
    # arrival -- the riding time to its own position, the ride back from last
    # night's area included (D-49), what the stops before it took, half its
    # own detour -- and then counted for the stops after it.
    # A rule break's window is cut at its neighbours, the place the one before
    # took and the next one's fixed place or mark (D-25), so the order holds
    # by construction and no stop is read twice.
    ended_h = 0.0
    last_km: float | None = None
    for i, (where, riding_h, what) in enumerate(passes):
        if isinstance(what, int):
            index, stop = what, stops[what]
            minutes = float(stop.get("minutes") or 0.0)
            place = settle.get(index)
            if place is not None:
                detour = detour_of(place)
                at = clock.at(riding_h, detour / 2)
                settled[index] = StopMatch(
                    stop=position_of(
                        index,
                        at,
                        window_km(stop["at_km"], speed_kmh, legs, leg_times, mark_of(stop)),
                    ),
                    categories=(place.category,),
                    place=place,
                    nearest=(),
                    researched=is_researched(place, researched),
                    hours=hours.read_place(place, at, local_facts),
                    decided=True,
                    speed_kmh=speed_kmh,
                )
                last_km = place.at_km
            elif riding_h is None:
                # No riding mark: matched as it stands, its hours unknown, and
                # nothing after it can count what it takes.
                if stop.get("at_km") is not None:
                    ruled[index] = match_stop(
                        position_of(index, None, None),
                        by_category,
                        targets,
                        claimed,
                        speed_kmh=speed_kmh,
                        researched=researched,
                    )
                out["on_ride" if stop.get("at_km") is not None else "none"].append(index)
                continue
            else:
                detour = 0.0
                at = clock.at(riding_h)
                area = (
                    _area_stop(
                        stop,
                        legs,
                        leg_times,
                        discovered,
                        tuple(targets.get(str(stop.get("kind", "other")), ())),
                        area_h,
                        researched,
                        at,
                        priority,
                        local_facts,
                    )
                    if area_h is not None
                    else None
                )
                if area is not None:
                    areas[index] = area
                    last_km = float(stop["at_km"]) if stop.get("at_km") is not None else last_km
                elif stop.get("at_km") is not None:
                    low, high = window_km(stop["at_km"], speed_kmh, legs, leg_times, mark_of(stop))
                    if last_km is not None:
                        low = max(low, last_km)
                    next_km = _next_km(passes, i, stops, settle)
                    if next_km is not None:
                        high = min(high, next_km)
                    mark_h = riding_h
                    match = match_stop(
                        position_of(index, at, (low, high)),
                        by_category,
                        targets,
                        claimed,
                        speed_kmh=speed_kmh,
                        researched=researched,
                        arrival=lambda p, h=mark_h: clock.at(
                            clock.riding_h(p.at_km, h), detour_of(p) / 2
                        ),
                        local_facts=local_facts,
                    )
                    if match.place is not None:
                        detour = detour_of(match.place)
                        at = match.stop.at_time
                        last_km = match.place.at_km
                    else:
                        last_km = float(stop["at_km"])
                    ruled[index] = match
            if at is not None:
                arrivals[index] = at
            clock.passed(minutes, detour)
            reached_h = clock.riding_h(last_km, riding_h)
            ended_h = max(ended_h, reached_h if reached_h is not None else riding_h)
            out["on_ride" if stop.get("at_km") is not None else "none"].append(index)
            continue

        document_path, stop, place = what
        # An item off the ride is reached off the bike: no detour, no riding
        # time; after the ride it arrives when the riding ends, after the
        # items before it in line order (D-39, D-86).
        off_ride = where in ("before_ride", "after_ride")
        detour = (
            0.0
            if off_ride
            else detour_of(place)
            if place is not None
            else float(stop["detour_min"])
            if isinstance(stop.get("detour_min"), int | float)
            else 0.0
        )
        group: str | float | None
        if where == "before_ride":
            group = "before_ride"
            earlier = earlier_min.get(group, 0.0)
            decided_at = clock.at_start(earlier + detour / 2)
        else:
            mark = riding_h
            if where == "after_ride" and mark is not None:
                # Every break is before the after-ride stops, which are reached
                # no earlier than the one before them: going back 70 m is not
                # riding.
                ended_h = mark = max(ended_h, mark)
            group = "after_ride" if where == "after_ride" else mark
            earlier = earlier_min.get(group, 0.0) if group is not None else 0.0
            decided_at = clock.at(mark, earlier + detour / 2)
            if where != "after_ride" and mark is not None:
                ended_h = max(ended_h, mark)
        if group is not None:
            line = stop.get("minutes")
            earlier_min[group] = earlier + (float(line) if isinstance(line, int | float) else 0.0)
        if decided_at is not None:
            stop["arrival"] = clock_text(decided_at)
        found_place, found = place_decided(
            stop,
            discovered,
            speed_kmh=speed_kmh,
            researched=researched,
            legs=legs,
            leg_times=leg_times,
            document=document_path,
            at_time=decided_at,
            priority=priority,
            local_facts=local_facts,
            off_ride=off_ride,
        )
        if group is not None:
            # The rider's lines' minutes are the day's additions; the detour is
            # theirs alone to add.
            clock.passed(detour_min=detour)
        issues.extend(found)
        if found_place is not None:
            _cite_research(stop, found_place, researched)
        if reading_h is not None:
            stop_km = stop.get("at_km")
            offered = purpose_reading(
                stop,
                found_place,
                discovered,
                tuple(targets.get(str(stop.get("kind", "other")), ())),
                (
                    window_km(float(stop_km), speed_kmh, legs, leg_times)
                    if isinstance(stop_km, int | float)
                    else None
                ),
                decided_at,
                researched,
                priority,
                local_facts,
            )
            if offered is not None:
                stop["alternatives"], sentence = offered
                stop["notes"] = f"{stop.get('notes') or ''} {sentence}".strip()
        placed_decided.append(DecidedStop(stop=stop, place=found_place, document=document_path))
        if where in ("before_ride", "after_ride"):
            out[where].append(stop)
        else:
            out["on_ride" if stop.get("at_km") is not None else "none"].append(stop)
        if place is not None:
            last_km = place.at_km
        elif isinstance(stop.get("at_km"), int | float) and where == "on_ride":
            last_km = float(stop["at_km"])

    matches = [ruled[i] for i in sorted(ruled)] + [settled[i] for i in sorted(settled)]
    rewritten = {index: areas.get(index, dict(stops[index])) for index in range(len(stops))}
    # The name an adjustment gives this break (BreakAdjustment.break_id),
    # carried so a reader never matches a break to its mark: a moved or
    # settled break no longer sits at it, and an area break is a new record.
    for index, stop in rewritten.items():
        if stops[index].get("break_id") is not None:
            stop["break_id"] = stops[index]["break_id"]
    # About when the rider gets here, on the day's own figures and buffer-free
    # (D-86): the report published an arrival estimated by hand because no
    # artifact in a run carried one. A stop nothing could place keeps no
    # arrival rather than the hour the riding alone would reach.
    for index, arrival in arrivals.items():
        rewritten[index]["arrival"] = clock_text(arrival)
    for match in matches:
        apply_match(rewritten[match.stop.index], match, discovered, legs, leg_times)
        if match.place is not None:
            _cite_research(rewritten[match.stop.index], match.place, researched)
    for index, stop in enumerate(stops):
        if "moved_from_km" in stop:
            moved = rewritten[index]
            moved.pop("moved_from_km", None)
            moved["notes"] = (
                f"Moved by the agent from km {stop['moved_from_km']:.2f} to km "
                f"{stop['at_km']:.2f} (D-65), at its own {float(stop.get('minutes') or 0):.0f} "
                "minutes; the breaks after it keep their marks. " + str(moved.get("notes") or "")
            )
        if reading_h is not None and index not in areas and index not in settle:
            offered = break_reading(
                stop,
                legs,
                leg_times,
                discovered,
                tuple(targets.get(str(stop.get("kind", "other")), ())),
                reading_h,
                priority,
            )
            if offered is not None:
                rewritten[index]["alternatives"] = [offered]

    issues = match_issues(matches) + hours_issues(matches) + issues

    # The order they are reached in, the pass's. The stops on the ride are
    # already in route order, which the stable sort keeps at a shared
    # kilometre; it places only a stop the pass could not time. A stop with
    # no position keeps the order it arrived in after them: sorting None
    # against a kilometre would invent a position for it.
    def final(group: str) -> list[dict[str, Any]]:
        return [rewritten[s] if isinstance(s, int) else s for s in out[group]]

    return Placed(
        stops=[
            *final("before_ride"),
            *sorted(final("on_ride"), key=lambda stop: stop["at_km"]),
            *final("after_ride"),
            *final("none"),
        ],
        matches=matches,
        decided=placed_decided,
        issues=issues,
    )


# One stop of the pass: where it is reached (``before_ride``, ``on_ride``,
# ``after_ride``, or ``unknown`` with no riding hour), the riding hour of its
# position, and what it is -- a break of the day by its index, or a decided
# stop as its document's path, the stop and the place it names.
_Pass = tuple[str, float | None, "int | tuple[str, dict[str, Any], Place | None]"]


def _day_pass(
    stops: Sequence[dict[str, Any]],
    decided: Sequence[tuple[str, Mapping[str, Any]]],
    discovered: Discovered,
    settle: Mapping[int, Place],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    clock: DayClock,
    end_leg_h: float = 0.0,
) -> list[_Pass]:
    """The day's stops in the order the rider reaches them.

    The visits before the ride in the documents' order, then the breaks and
    the stops on the ride by the riding hour of their position (a settled
    break's place, else its mark), a break first at one position and the
    rider's lines in the documents' order (D-39), then the visits after it,
    from the riding's end: the legs and ``end_leg_h``, the ride out to the
    night the day ends at (D-49, D-103); the clock adds the ride back from
    the night it starts at to every hour on the ride and after it.
    A stop with no riding hour comes last.
    """
    before: list[_Pass] = []
    on_ride: list[tuple[tuple[float, int, int], _Pass]] = []
    after: list[_Pass] = []
    unknown: list[_Pass] = []
    for index, stop in enumerate(stops):
        place = settle.get(index)
        h = clock.riding_h(place.at_km) if place is not None else None
        if h is None:
            h = order_mark(stop, legs, leg_times)
        if h is None:
            unknown.append(("unknown", None, index))
        else:
            on_ride.append(((h, 0, index), ("on_ride", h, index)))
    seq = 0
    for document_path, document in decided:
        for entry in document.get("stops") or []:
            if not isinstance(entry, dict):
                continue
            stop = dict(entry)
            at_km = entry.get("at_km")
            where = (
                part_position(entry.get("day_part"), float(at_km), legs[0].from_km, legs[-1].to_km)
                if legs and isinstance(at_km, int | float)
                else "unknown"
            )
            h = order_mark(entry, legs, leg_times)
            if where == "after_ride" and leg_times:
                # After the ride is after all of it, the ride to the night
                # included: reached once the riding ends, wherever it is (D-39).
                h = sum(leg_times) + end_leg_h
            what = (document_path, stop, decided_place(stop, discovered))
            if where in ("before_ride", "after_ride"):
                (before if where == "before_ride" else after).append((where, h, what))
            elif h is None:
                unknown.append(("unknown", None, what))
            else:
                on_ride.append(((h, 1, seq), ("on_ride", h, what)))
            seq += 1
    return [*before, *(item for _, item in sorted(on_ride, key=lambda e: e[0])), *after, *unknown]


def _next_km(
    passes: Sequence[_Pass], i: int, stops: Sequence[Mapping[str, Any]], settle: Mapping[int, Place]
) -> float | None:
    """Where the stop after ``passes[i]`` on the ride is: where a rule break's window ends (D-25).

    Its kilometre where it is fixed -- a settled break's place, a decided
    stop's place or position -- else its mark; None where no stop follows on
    the ride.
    """
    if i + 1 >= len(passes) or passes[i + 1][0] != "on_ride":
        return None
    what = passes[i + 1][2]
    if isinstance(what, int):
        place = settle.get(what)
        at_km = place.at_km if place is not None else stops[what].get("at_km")
    else:
        _, stop, place = what
        at_km = place.at_km if place is not None else stop.get("at_km")
    return float(at_km) if isinstance(at_km, int | float) else None


def _cite_research(
    stop: dict[str, Any], place: Place, researched: Collection[tuple[str, int]]
) -> None:
    """Add the sources the run's research cites about ``place`` to the stop that took it.

    ``researched`` maps each reference to its source ids where the caller read
    them from a merge; a bare collection of references carries none (D-64).
    Without this a stop research verified cites only the discovery query, and
    ``claims_verified_or_leads`` reads a verified visit as a lead.
    """
    if not isinstance(researched, Mapping):
        return
    cited = researched.get(place.osm_key) or ()
    if cited:
        stop["source_ids"] = sorted({*(stop.get("source_ids") or []), *cited})


def _area_stop(
    stop: Mapping[str, Any],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    discovered: Discovered,
    categories: Sequence[str],
    area_h: float,
    researched: Collection[tuple[str, int]],
    at_time: Moment | None,
    priority: Sequence[str] = (),
    local_facts: LocalFacts | None = None,
) -> dict[str, Any] | None:
    """A rule-placed break as a stretch with its options, or None where it cannot be one.

    The stretch is ``area_h`` of riding either side of the break's mark, clipped
    to the day. A candidate counts where it lies inside it, within the category
    radius it was discovered in (D-86): along the stretch the rider rides
    anyway. Its options are ranked by D-87's weight at
    the hour the rider reaches the mark, hours included, and are *offered*,
    not chosen -- their time is the break's own, outside the day's budget, as
    ``StopAlternative`` says.

    None where the break has no riding mark, the day no legs, or the stretch no
    candidate: an area of nothing is a position, and the match records that
    search (``area_stops_name_their_density`` fails a count of zero).
    """
    mark = stop.get("after_h")
    if not legs or not categories or not isinstance(mark, int | float):
        return None
    from_km = km_at_riding_h(max(0.0, float(mark) - area_h), legs, leg_times)
    to_km = km_at_riding_h(float(mark) + area_h, legs, leg_times)
    if from_km is None or to_km is None or to_km <= from_km:
        return None
    found: dict[tuple[str, int], Place] = {}
    for place in discovered.places:
        if place.category in categories and from_km <= place.at_km <= to_km:
            # One object can match two categories; it is one option.
            found.setdefault(place.osm_key, place)
    if not found:
        return None

    weighed = []
    for place in found.values():
        reading = hours.read_place(place, at_time, local_facts)
        weight = candidate_weight(
            place,
            is_researched(place, researched),
            reading.shut,
            purpose=purpose_of(str(stop.get("kind", "other"))),
            priority=priority,
            prefer=tuple(stop.get("prefer") or ()),
        )
        weighed.append((place, weight, reading))
    weighed.sort(key=lambda item: (-item[1].value, item[0].offset_m, item[0].at_km))
    present = sorted({place.category for place in found.values()})
    sources = sorted({i for name in present for i in discovered.source_ids.get(name, [])})
    count = len(found)
    length = to_km - from_km
    kind = str(stop.get("kind", "other"))
    duration = stop.get("minutes") or 0.0

    options = []
    for place, weight, reading in weighed[:AREA_OPTIONS]:
        label = survey.place_label(place, CATEGORIES[place.category])
        options.append(
            StopAlternative(
                name=label,
                kind=kind,
                minutes=duration,
                at_km=round(place.at_km, 3),
                source_ids=list(discovered.source_ids.get(place.category, [])),
                notes=(
                    f"{place.category}, {place.offset_m:.0f} m off the track, weighted "
                    f"{weight.value:.2f}"
                    + (f" for being {', '.join(weight.components)}." if weight.components else ".")
                    + hours_sentence(reading)
                ),
            ).model_dump(mode="json", exclude_none=True)
        )

    area = {
        key: value
        for key, value in stop.items()
        if key in ("kind", "minutes", "at_km", "after_h", "criterion")
    }
    area.update(
        {
            "name": f"{kind.capitalize()} break, km {from_km:.1f}-{to_km:.1f}",
            "derived": False,
            "source_ids": sources,
            "span": StopSpan(
                from_km=round(from_km, 3),
                to_km=round(to_km, 3),
                category=",".join(present),
                count=count,
                per_km=round(count / length, 2),
                source_ids=sources,
            ).model_dump(mode="json"),
            "alternatives": options,
            "notes": (
                f"A {float(duration):.0f}-minute break anywhere in km {from_km:.1f}-{to_km:.1f}: "
                f"{area_h * 60:.0f} riding minutes either side of the riding-time mark at "
                f"{float(mark):.2f} h (A-18), where {count} {'/'.join(present)} candidate(s) "
                "are mapped near the track. The best by weight are listed as "
                "options; which one, if any, is the rider's or the adjust step's to settle. "
                "Mapped in OpenStreetMap, which is not verification that any exists, is "
                "open, or is reachable."
            ),
        }
    )
    if at_time is not None:
        area["arrival"] = clock_text(at_time)
    return area
