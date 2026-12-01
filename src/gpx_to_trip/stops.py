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
stop to a place (``stop_match``), a decided stop (``stop_decided``), the
readings that are never applied (``stop_readings``), the backups and gaps
(``stop_backups``), the arrival times (``arrivals``), and reading one
``opening_hours`` value (``hours``).

Nothing here touches the network. Reading the files is the command line's job.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from . import hours as hours_reader
from . import survey
from .arrivals import arrival_times, day_start, decided_arrival, order_mark
from .clock import add_hours
from .hours import hours_sentence
from .legs import Leg, km_at_riding_h, ride_position, riding_h_at_km, window_km
from .models.stops import (
    StopAlternative,
    StopSpan,
)
from .pacing import DEFAULT_FLAT_SPEED_KMH
from .places import CATEGORIES, Discovered, Place
from .result import Issue
from .stop_decided import DecidedStop, place_decided
from .stop_match import (
    AREA_OPTIONS,
    StopMatch,
    StopPosition,
    apply_match,
    hours_issues,
    match_issues,
    match_stops,
)
from .stop_readings import break_reading, purpose_reading
from .weights import candidate_weight, is_researched, purpose_of

__all__ = ["DEFAULT_STOP_TARGETS", "Placed", "place_day_stops"]


# Which categories may answer which kind of stop. Planning guidance rather than
# arithmetic, which is why the command line lets a call override it rather than
# it being a table inside ``places``; it lives here so a core caller -- stage
# proposal -- reads the same table ``match-stops`` does. Water is deliberately
# absent: a four-hundred-metre tap presented as a break is worse than the
# day-level service gap the discovery pass already measures.
DEFAULT_STOP_TARGETS: dict[str, tuple[str, ...]] = {
    "rest": ("rest", "food", "supplies", "attraction"),
    "meal": ("food", "supplies"),
}

# How far an area break runs either side of the riding mark the rule placed it
# at, in riding hours (A-18), defined beside the merge it is also the window of
# (``schedule.AREA_STRETCH_H``, D-85). Breaks fall an hour apart
# (A-12), so half an hour either side is the most before two breaks share a
# candidate; a quarter leaves a gap between neighbouring stretches as wide as
# each. Hours rather than kilometres so the stretch follows the trip's pace: at
# A-05's 16 km/h it is about 4 km either way. One route's reasoning, not yet
# judged on another.


@dataclass(frozen=True)
class Placed:
    """Every stop of one day after one placement pass (D-40)."""

    stops: list[dict[str, Any]]
    matches: list[StopMatch]
    decided: list[DecidedStop]
    issues: list[Issue] = field(default_factory=list)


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
            places=[p for p in discovered.places if (p.osm_type, p.osm_id) not in excluded],
        )
    # The legs come first: an arrival counts the day's additions, whose mark is
    # a position along the route rather than a riding hour (D-38).
    arrivals = arrival_times(day, date, legs, leg_times)
    areas: dict[int, dict[str, Any]] = {}
    if area_h is not None:
        for index, stop in enumerate(stops):
            if index in settle:
                continue
            area = _area_stop(
                stop,
                legs,
                leg_times,
                discovered,
                tuple(targets.get(str(stop.get("kind", "other")), ())),
                area_h,
                researched,
                arrivals.get(index),
                priority,
            )
            if area is not None:
                areas[index] = area

    def mark_of(stop: Mapping[str, Any]) -> float | None:
        mark = stop.get("after_h")
        return float(mark) if isinstance(mark, int | float) else None

    positions = [
        StopPosition(
            index=index,
            kind=str(stop.get("kind", "other")),
            at_km=at_km,
            at_time=arrivals.get(index),
            minutes=float(stop.get("duration_min") or 0.0),
            window=window_km(at_km, speed_kmh, legs, leg_times, mark_of(stop)),
            prefer=tuple(stop.get("prefer") or ()),
            priority=tuple(priority),
        )
        for index, stop in enumerate(stops)
        if (at_km := stop.get("at_km")) is not None and index not in areas
    ]
    matches = match_stops(
        [position for position in positions if position.index not in settle],
        discovered.places,
        targets,
        speed_kmh=speed_kmh,
        researched=researched,
    )

    # A break is reached where its place is, not at its mark, whether the rule
    # matched the place or a decision settled it: a decision may settle a place
    # well past the mark (a recorded run: km 39.4 for a break at km 36.0 kept
    # the mark's 12:15), and the rule may match one anywhere in its window
    # (route 2: Rabat at km 48.08 for a mark at km 44.0 kept the
    # mark's 10:24, about 11 riding minutes early). So every arrival is read
    # again over the breaks as placed, and the place's hours at that arrival.
    # The rule ranked its candidates on hours read at the mark, which is the
    # only time it has before it has chosen.
    reached = [dict(stop) for stop in stops]
    if legs:
        taken = {match.stop.index: match.place for match in matches if match.place is not None}
        for index, place in (taken | settle).items():
            mark = riding_h_at_km(place.at_km, legs, leg_times)
            if 0 <= index < len(reached) and mark is not None:
                reached[index].update(at_km=place.at_km, after_h=mark)
    placed_day = {**day, "stops": reached}
    arrivals = arrival_times(placed_day, date, legs, leg_times)

    for i, match in enumerate(matches):
        if match.place is not None:
            at_time = arrivals.get(match.stop.index)
            matches[i] = replace(
                match,
                stop=replace(match.stop, at_time=at_time),
                hours=hours_reader.evaluate(match.place.tags.get("opening_hours"), at_time),
            )
    for position in positions:
        place = settle.get(position.index)
        if place is not None:
            at_time = arrivals.get(position.index)
            matches.append(
                StopMatch(
                    stop=replace(position, at_time=at_time),
                    categories=(place.category,),
                    place=place,
                    nearest=(),
                    researched=is_researched(place, researched),
                    hours=hours_reader.evaluate(place.tags.get("opening_hours"), at_time),
                    decided=True,
                    speed_kmh=speed_kmh,
                )
            )

    rewritten = [areas.get(index, dict(stop)) for index, stop in enumerate(stops)]
    # The name an adjustment gives this break (BreakAdjustment.break_id),
    # carried through the sort below so a reader never matches a break to its
    # mark: a moved or settled break no longer sits at it, and an area break
    # is a new record.
    for index, stop in enumerate(rewritten):
        if stops[index].get("break_id") is not None:
            stop["break_id"] = stops[index]["break_id"]
    # About when the rider gets here, on the day's own figures and buffer-free
    # (D-86): the report published an arrival estimated by hand because no
    # artifact in a run carried one. A stop nothing could place keeps no
    # arrival rather than the hour the riding alone would reach.
    for index, arrival in arrivals.items():
        rewritten[index]["arrival"] = arrival.strftime("%H:%M")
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
                f"{stop['at_km']:.2f} (D-65), at its own {float(stop.get('duration_min') or 0):.0f} "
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

    issues = match_issues(matches) + hours_issues(matches)
    placed_decided: list[DecidedStop] = []
    # A decided stop is reached after the day's breaks as they were placed, each
    # at the riding hour of the place it took, not at its mark: a meal matched
    # at km 39.904 for the 2.00 h mark is reached before a rider's lunch at
    # km 39.94, and its minutes count against the lunch's arrival (a
    # recorded run: both read 12:14 where the lunch is 12:44). Stops taken one
    # after another -- before the ride, after it, or at one position on it --
    # follow each other in the documents' order, which is the request's
    # (D-39): ``earlier_min`` is what that group's earlier lines take, and
    # no stop counts its own minutes.
    earlier_min: dict[str | float, float] = {}
    # Every break is before the after-ride stops, which are reached no earlier
    # than the one before them: going back 70 m is not riding.
    ended_h = max(
        (h for s in reached if (h := order_mark(s, legs, leg_times)) is not None), default=0.0
    )
    before_ride: list[dict[str, Any]] = []
    on_ride: list[dict[str, Any]] = []
    after_ride: list[dict[str, Any]] = []
    for document_path, document in decided:
        for entry in document.get("stops") or []:
            if not isinstance(entry, dict):
                continue
            stop = dict(entry)
            at_km = entry.get("at_km")
            where = (
                ride_position(float(at_km), legs[0].from_km, legs[-1].to_km)
                if legs and isinstance(at_km, int | float)
                else "unknown"
            )
            mark = order_mark(entry, legs, leg_times)
            if where == "after_ride" and mark is not None:
                ended_h = mark = max(ended_h, mark)
            group = where if where in ("before_ride", "after_ride") else mark
            earlier = earlier_min.get(group, 0.0) if group is not None else 0.0
            if where == "before_ride":
                # Reached when the day starts, not when the riding does (D-39):
                # a run on route 2 gave a 20-minute walk from 08:00 the arrival
                # 08:20, its end.
                decided_at = day_start(day, date, earlier)
            else:
                decided_at = decided_arrival(mark, earlier, placed_day, date, legs, leg_times)
            if group is not None:
                minutes = entry.get("duration_min")
                earlier_min[group] = earlier + (
                    float(minutes) if isinstance(minutes, int | float) else 0.0
                )
            {"before_ride": before_ride, "after_ride": after_ride}.get(where, on_ride).append(stop)
            if decided_at is not None:
                stop["arrival"] = decided_at.strftime("%H:%M")
            place, found = place_decided(
                stop,
                discovered,
                speed_kmh=speed_kmh,
                researched=researched,
                legs=legs,
                leg_times=leg_times,
                document=document_path,
                at_time=decided_at,
                priority=priority,
            )
            issues.extend(found)
            if place is not None:
                _cite_research(stop, place, researched)
            if reading_h is not None:
                stop_km = stop.get("at_km")
                offered = purpose_reading(
                    stop,
                    place,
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
                )
                if offered is not None:
                    stop["alternatives"], sentence = offered
                    stop["notes"] = f"{stop.get('notes') or ''} {sentence}".strip()
            placed_decided.append(DecidedStop(stop=stop, place=place, document=document_path))

    riding = [*rewritten, *on_ride]
    # The order they are reached in: the visits before the ride, the stops on
    # it along the route with a break first at one position, then the visits
    # after it. An unplaced stop keeps the order it arrived in: sorting None
    # against a kilometre would invent a position for it.
    ordered = [
        *before_ride,
        *sorted(
            (stop for stop in riding if stop.get("at_km") is not None),
            key=lambda stop: stop["at_km"],
        ),
        *after_ride,
    ]
    _count_earlier_detours(ordered)
    return Placed(
        stops=[*ordered, *(stop for stop in riding if stop.get("at_km") is None)],
        matches=matches,
        decided=placed_decided,
        issues=issues,
    )


def _count_earlier_detours(ordered: Sequence[dict[str, Any]]) -> None:
    """Move each stop's arrival later by the detours of the stops before it.

    The arrivals above are read off riding time and the earlier stops' minutes,
    and a detour is only known once a stop has taken its place, so it is added
    here, over the day's final stops in the order they are reached. The day's end already
    counts every detour as riding (D-86); without this an arrival did not, and
    a recorded run published Pałac Kornów at 13:11 against 13:14 with
    the three earlier detours. A stop's own detour is not counted: the rider is
    there when they reach it. The hours were read at the arrival before this
    shift, minutes earlier, which is the reading's own tolerance.
    """
    spent = 0.0
    for stop in ordered:
        arrival = stop.get("arrival")
        if spent and isinstance(arrival, str):
            clock, _ = add_hours(dt.time.fromisoformat(arrival), spent / 60.0)
            stop["arrival"] = clock.strftime("%H:%M")
        detour = stop.get("detour_min")
        spent += float(detour) if isinstance(detour, int | float) else 0.0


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
    cited = researched.get((place.osm_type, place.osm_id)) or ()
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
    at_time: dt.datetime | dt.time | None,
    priority: Sequence[str] = (),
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
            found.setdefault((place.osm_type, place.osm_id), place)
    if not found:
        return None

    weighed = []
    for place in found.values():
        reading = hours_reader.evaluate(place.tags.get("opening_hours"), at_time)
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
    duration = stop.get("duration_min") or 0.0

    options = []
    for place, weight, reading in weighed[:AREA_OPTIONS]:
        label = survey.place_label(place, CATEGORIES[place.category])
        options.append(
            StopAlternative(
                name=label,
                kind=kind,
                duration_min=duration,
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
        if key in ("kind", "duration_min", "at_km", "after_h", "criterion")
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
        area["arrival"] = at_time.strftime("%H:%M")
    return area
