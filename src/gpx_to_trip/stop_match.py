"""A rule-placed stop matched to a place: the candidates in its window, the one taken, and what is said of it.

``match_stops`` resolves each position the rule derived against the discovered
places, the cheapest weighted cost inside the stop's own minutes taking it
(D-25, D-31, D-86, D-87), and offers better ones past that as alternatives.
``apply_match`` writes the result onto the stop, ``unmatched_note`` and
``stop_search`` say what a stop with no match searched, and ``match_issues``
and ``hours_issues`` are the findings over a day's matches.

``match_stops`` takes the kind-to-category mapping as a parameter rather than
holding a table: which category may answer which kind of stop is planning
guidance, and a table here would put it past every caller.

Nothing here touches the network.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from gpx_to_trip import hours, survey
from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.hours import Verdict, hours_sentence, shut_issue, stop_hours
from gpx_to_trip.legs import Leg, riding_h_at_km, window_km
from gpx_to_trip.local_facts import LocalFacts
from gpx_to_trip.models.stops import (
    NearestCandidate,
    StopAlternative,
    StopPlacement,
    StopSearch,
    StopWeight,
)
from gpx_to_trip.reach import detour_min
from gpx_to_trip.result import Issue
from gpx_to_trip.stop_marks import criterion_sentence
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.utils.clock import Moment
from gpx_to_trip.weights import CandidateWeight, candidate_weight, is_researched, purpose_of

__all__ = [
    "AREA_OPTIONS",
    "StopMatch",
    "StopPosition",
    "apply_match",
    "detour_issue",
    "hours_issues",
    "match_issues",
    "match_stop",
    "match_stops",
    "places_by_category",
    "stop_search",
    "unmatched_note",
]


# How many of an area's candidates it names as options, best weight first. The
# count over the stretch is the figure; the options are what a rider or §6
# chooses between, and a list of forty is a search result, not a choice.
AREA_OPTIONS = 3


@dataclass(frozen=True)
class StopPosition:
    """Where a rule placed a stop, and what kind of stop it is.

    The input to matching, kept to the three fields the arithmetic needs, so
    this module stays independent of how a day is scheduled.
    """

    index: int
    kind: str
    at_km: float
    # When the rider reaches this position, where the day's own figures give
    # it. It is here because the third thing a candidate is weighed on is what
    # its mapped hours say at that moment, and None is unknown: a stop with no
    # arrival reads every candidate's hours as unknown rather than as open.
    at_time: Moment | None = None
    # The stop's own minutes, which a rule break's detour must fit inside to
    # settle on its own (D-86), and the stretch it may settle in, [from, to] km.
    minutes: float = 0.0
    window: tuple[float, float] | None = None
    # What the stop is weighed with beside its purpose (A-19): the categories it
    # asked for -- a rhythm's ``prefer``, supplies for a break that is also the
    # resupply -- and the rider's interest_categories.
    prefer: tuple[str, ...] = ()
    priority: tuple[str, ...] = ()

    def weight(self, place: Place, researched: bool, shut: bool) -> CandidateWeight:
        """What ``place`` is worth to this stop, for its purpose (A-19)."""
        return candidate_weight(
            place,
            researched,
            shut,
            purpose=purpose_of(self.kind),
            priority=self.priority,
            prefer=self.prefer,
        )


@dataclass(frozen=True)
class StopMatch:
    """What a discovered place did or did not establish at one stop's position.

    ``place`` is the match, None when nothing of a target category was in
    reach. ``nearest`` carries the closest candidate of every category
    searched, in reach or not, because a rider can act on "the nearest water is
    3.2 km further on" and cannot act on silence.
    """

    stop: StopPosition
    categories: tuple[str, ...]
    place: Place | None
    nearest: tuple[Place, ...]
    taken_elsewhere: Place | None = None
    # Whether the run's research settled something about the match. Carried on
    # the match rather than looked up again, so the weight a reader is shown is
    # the weight the choice was made on.
    researched: bool = False
    # How many candidates were inside the budget at this position, the chosen
    # one included. A choice of one out of one and one out of nine are not the
    # same statement, and the ranking is only inspectable with both.
    in_reach: int = 0
    # What the match's own mapped hours say at the moment the day reaches it.
    # Carried rather than read again for the same reason ``researched`` is: the
    # weight a reader is shown has to be the weight the choice was made on.
    hours: Verdict | None = None
    # A place a decision chose for this break rather than the ranking: the
    # cost and weight are reported, not used, and nothing was ranked, so how
    # many were in reach is not stated (D-40).
    decided: bool = False

    @property
    def weight(self) -> CandidateWeight | None:
        """What the match was worth, and which of its tags and findings said so."""
        if self.place is None:
            return None
        return self.stop.weight(
            self.place, self.researched, self.hours is not None and self.hours.shut
        )

    @property
    def delta_km(self) -> float | None:
        """Signed distance along the route from the stop's position to the match."""
        return None if self.place is None else self.place.at_km - self.stop.at_km

    # Candidates that rank ahead of the match, or stand in for none, but whose
    # detour is longer than the stop's minutes: offered as options, never
    # placed silently (D-86).
    beyond: tuple[Place, ...] = ()
    # The speed a detour is timed at: the rider's avg_speed_kmh or the flat one.
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH

    @property
    def detour_min(self) -> float | None:
        """Riding out to the match and back, so a reader never recomputes it."""
        return None if self.place is None else detour_min(self.place, self.speed_kmh)

    def placement(self, rule: str = "effort") -> StopPlacement | None:
        """The criteria this match was decided on, as figures (D-40).

        None where nothing was taken: a stop that stayed a position carries a
        ``StopSearch`` instead. ``rule`` is the rule that placed a rule-placed
        stop -- ``rhythm`` or ``effort`` (D-85).
        """
        weight = self.weight
        detour = self.detour_min
        if self.place is None or weight is None or detour is None:
            return None
        return StopPlacement(
            placed_by="decision" if self.decided else rule,  # type: ignore[arg-type]
            position_at_km=self.stop.at_km,
            place_ref=f"{self.place.osm_type}/{self.place.osm_id}",
            within_stop_time=detour <= self.stop.minutes + 1e-9,
            weight=StopWeight(value=round(weight.value, 3), components=list(weight.components)),
            researched=self.researched,
            candidates_in_reach=None if self.decided else self.in_reach,
            hours=stop_hours(self.place, self.hours),
        )


def match_stops(
    stops: Sequence[StopPosition],
    places: Sequence[Place],
    targets: Mapping[str, Sequence[str]],
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
) -> list[StopMatch]:
    """Resolve each rule-placed stop against the places discovered near it (D-86).

    ``match_stop`` over ``stops`` in their order, one place to one stop: where
    two stops reach the same place the first takes it and the second records
    that the nearest candidate was taken, rather than both claiming it. Each
    candidate's hours are read at its stop's ``at_time``; the placement pass
    reads each at its own arrival instead (``match_stop``'s ``arrival``).
    """
    by_category = places_by_category(places)
    claimed: set[tuple[str, int, str]] = set()
    return [
        match_stop(stop, by_category, targets, claimed, speed_kmh=speed_kmh, researched=researched)
        for stop in stops
    ]


def places_by_category(places: Sequence[Place]) -> dict[str, list[Place]]:
    """The discovered places grouped by category, the pool ``match_stop`` reads."""
    by_category: dict[str, list[Place]] = {}
    for place in places:
        by_category.setdefault(place.category, []).append(place)
    return by_category


def match_stop(
    stop: StopPosition,
    by_category: Mapping[str, Sequence[Place]],
    targets: Mapping[str, Sequence[str]],
    claimed: set[tuple[str, int, str]],
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
    arrival: Callable[[Place], Moment | None] | None = None,
    local_facts: LocalFacts | None = None,
) -> StopMatch:
    """Resolve one rule-placed stop against the places discovered near it (D-86).

    A candidate is admissible where it lies inside the stop's window -- a
    quarter hour of riding either side of its mark (A-18), its ``window``,
    which the placement pass cuts at the stop's neighbours (D-25) -- and the
    category radius discovery searched; along the window it costs nothing, the
    rider rides it either way. The candidates are ordered by what they are
    worth, then by the smaller detour, and the stop takes the first whose
    detour fits inside its own minutes: a 5-minute break is not sent on a
    12-minute ride out and back. A tie goes to the place nearer the stop's own
    position. A better candidate past that bound is offered as an option in
    ``beyond``, never placed silently.

    It does not hunt: moving a stop until it reaches a place would distort a
    schedule the riding time determined, and naming a place nothing
    established would be worse. So the outcome is an attempt, and a stop that
    stays a position is a correct answer rather than a failure.

    ``targets`` maps a stop kind to the categories admissible for it. It is a
    parameter rather than a table in this module because which category may
    answer which kind is planning guidance, not arithmetic -- the same boundary
    candidate ranking draws. ``claimed`` holds the places earlier stops took,
    and gains this one's.

    ``researched`` is the OSM references the run's research settled something
    about: one more component of the candidate weight (D-87). Each candidate's
    own mapped ``opening_hours`` is read at ``arrival(candidate)``, when the
    rider would reach that candidate (D-86), or at ``stop.at_time`` without
    one, on the date where the route is (``local_facts``, D-101): a mapped
    closure at that hour orders it behind an open one. An absent or unreadable
    value is unknown and weighs nothing (D-04, D-40).
    """
    categories = tuple(targets.get(stop.kind, ()))
    pool = [place for name in categories for place in by_category.get(name, [])]
    low, high = stop.window or window_km(stop.at_km, speed_kmh)

    nearest: list[Place] = []
    for name in categories:
        candidates = by_category.get(name)
        if candidates:
            nearest.append(min(candidates, key=lambda p: (abs(p.at_km - stop.at_km), p.key)))

    in_window = [p for p in pool if low <= p.at_km <= high]
    readings = {
        place.key: hours.read_place(
            place, arrival(place) if arrival is not None else stop.at_time, local_facts
        )
        for place in in_window
    }

    def rank(place: Place) -> tuple[float, float, float, tuple[str, int, str]]:
        # The weight, then the smaller detour, then -- a tie -- the nearer
        # the break's own position, so a break the agent moved takes what
        # it was moved to.
        weight = stop.weight(place, is_researched(place, researched), readings[place.key].shut)
        return (-weight.value, place.offset_m, abs(place.at_km - stop.at_km), place.key)

    ordered = sorted(in_window, key=rank)
    free = [p for p in ordered if p.key not in claimed]
    fits = [p for p in free if detour_min(p, speed_kmh) <= stop.minutes + 1e-9]
    chosen = fits[0] if fits else None
    if chosen is not None:
        claimed.add(chosen.key)
    beyond = tuple(
        p
        for p in free[: free.index(chosen) if chosen is not None else len(free)]
        if detour_min(p, speed_kmh) > stop.minutes + 1e-9
    )[:AREA_OPTIONS]
    taken = ordered[0] if chosen is None and ordered and not free else None

    return StopMatch(
        stop=stop if chosen is None or arrival is None else replace(stop, at_time=arrival(chosen)),
        categories=categories,
        place=chosen,
        nearest=tuple(nearest),
        taken_elsewhere=taken,
        researched=chosen is not None and is_researched(chosen, researched),
        in_reach=len(in_window),
        hours=readings.get(chosen.key) if chosen is not None else None,
        beyond=beyond,
        speed_kmh=speed_kmh,
    )


def apply_match(
    stop: dict[str, Any],
    match: StopMatch,
    discovered: Discovered,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
) -> None:
    """Rewrite one stop in place, as a match or as a recorded negative result.

    The whole transition happens together or not at all: a stop that keeps
    ``derived: true`` while naming a place would assert a position nothing
    looked up, and one that drops it without a source would assert a place with
    no evidence.
    """
    # What placed the stop, before the match rewrites where it is. A stop that
    # took a place still has a criterion, and the note is where a reader meets
    # it: "found at a cafe" does not say why the break is here at all.
    criterion = stop.get("criterion")
    placed = (
        f"{criterion_sentence(criterion, stop.get('at_km'))} "
        if isinstance(criterion, dict)
        else ""
    )

    place = match.place
    if place is None:
        search = stop_search(match, discovered)
        stop["search"] = search.model_dump(mode="json")
        # The note is rewritten, not left alone. The stop rule wrote "nothing
        # has been looked up here", which was true when it was placed and is
        # false now: something was looked for and the answer was negative. A
        # stop carrying both would contradict its own search block, in the one
        # field a reader sees first.
        stop["notes"] = placed + unmatched_note(match, search, discovered.failed)
        if match.beyond:
            stop["alternatives"] = [
                _beyond_option(stop, p, match, discovered) for p in match.beyond
            ]
        # Which rule placed it, though it took no place (D-85): the
        # figures a place would have are unknown, as for a decided stop whose
        # place this run did not discover.
        stop["placement"] = StopPlacement(
            placed_by=str(stop.get("rule") or "effort"),  # type: ignore[arg-type]
            position_at_km=match.stop.at_km,
            unknown=(
                "No discovered place was taken, so the stop stays at its position with its "
                "search; the detour to a place and what it is worth are unknown."
            ),
        ).model_dump(mode="json")
        return

    moved_from = match.stop.at_km
    category = CATEGORIES[place.category]
    identifying = survey.identifying_tags(place, category)
    stop["derived"] = False
    stop["name"] = survey.place_label(place, category)
    stop["at_km"] = place.at_km
    stop["source_ids"] = sorted(
        {*stop.get("source_ids", []), *discovered.source_ids.get(place.category, [])}
    )
    stop.pop("search", None)
    # A stop that names no rule was placed by the effort model's marks.
    placement = match.placement(str(stop.get("rule") or "effort"))
    if placement is not None:
        stop["placement"] = placement.model_dump(mode="json")
    detour = detour_min(place, match.speed_kmh)
    stop["detour_min"] = round(detour, 1)
    if legs:
        after_h = riding_h_at_km(place.at_km, legs, leg_times)
        if after_h is not None:
            stop["after_h"] = round(after_h, 4)
    described = ", ".join(f"{key}={value}" for key, value in identifying.items())
    # What the tags establish beyond the match itself. For a rest place this is
    # the difference between waiting out a shower and standing in it, and it is
    # the reason those tags are kept at all (KEPT_TAGS).
    qualities = ", ".join(
        f"{key}={place.tags[key]}" for key in ("shelter", "covered", "bench") if key in place.tags
    )
    weight = match.weight
    stop["notes"] = (
        placed + f"Found in the {place.category} search as {described or 'an untagged match'}, "
        f"{place.offset_m:.0f} m from the track, and taken for the break the stop rule "
        f"placed at km {moved_from:.2f} ({match.delta_km:+.2f} km along the route)."
        + (f" Tagged {qualities}." if qualities else "")
        + f" Riding out to it and back takes about {detour:.0f} minutes at "
        f"{match.speed_kmh:.0f} km/h, a straight-line lower bound counted in the day "
        f"beside its {float(stop.get('duration_min') or 0):.0f} minutes (D-86)"
        + (
            f"; weighted {weight.value:.2f} for being {', '.join(weight.components)}"
            if weight is not None and weight.components
            else "; no weight from its tags"
        )
        + ". Its duration is unchanged: matching establishes what the stop is, not how long "
        "it lasts."
        + (
            " Research in this run settled something about it, which is one component of "
            "that weight."
            if match.researched
            else ""
        )
        + hours_sentence(match.hours)
        + " Mapped in OpenStreetMap, which is not verification that it exists, is "
        "open, or is reachable."
    )


def _beyond_option(
    stop: Mapping[str, Any], place: Place, match: StopMatch, discovered: Discovered
) -> dict[str, Any]:
    """A better place whose detour is longer than the break: offered, never placed (D-86)."""
    detour = detour_min(place, match.speed_kmh)
    minutes = float(stop.get("duration_min") or 0.0)
    return StopAlternative(
        name=survey.place_label(place, CATEGORIES[place.category]),
        kind=str(stop.get("kind", "other")),
        duration_min=minutes,
        at_km=round(place.at_km, 3),
        source_ids=list(discovered.source_ids.get(place.category, [])),
        notes=(
            f"{place.category}, {place.offset_m:.0f} m off the track: about {detour:.0f} "
            f"minutes out and back, longer than this {minutes:.0f}-minute break, so it was "
            "not placed on its own (D-86). Settling the break here is the rider's call, "
            "with the detour counted."
        ),
    ).model_dump(mode="json", exclude_none=True)


def unmatched_note(match: StopMatch, search: StopSearch, failed: Collection[str] = ()) -> str:
    """Prose for a stop that stayed a position, consistent with its search block.

    The figures live in the block; this says the same thing in the field a
    reader sees first, so the two cannot disagree. The block's ``not_searched``
    holds every category without an answer; ``failed`` says which of them were
    asked and failed (D-84).
    """
    unasked = [name for name in search.not_searched if name not in failed]
    lost = [name for name in search.not_searched if name in failed]
    failure = (
        f" The query failed in this run for {', '.join(lost)}: unknown, not none found."
        if lost
        else ""
    )
    if not search.categories:
        return (
            "Still a position. None of the categories admissible for a "
            f"{match.stop.kind} stop was "
            + ("answered" if lost else "searched")
            + " in this run"
            + (f" ({', '.join(search.not_searched)})." if search.not_searched else ".")
            + failure
            + " Nothing here has been established either way."
        )
    window = search.window_km
    where = f" in km {window[0]:.1f}-{window[1]:.1f}" if window else ""
    if match.beyond:
        opening = (
            f"Still a position: {', '.join(search.categories)} searched{where}, and the "
            f"places there take longer to ride out to and back than this "
            f"{match.stop.minutes:.0f}-minute stop; the best are offered as alternatives, "
            "not placed (D-86)."
        )
    else:
        opening = (
            f"Still a position: {', '.join(search.categories)} searched{where}, a quarter "
            "hour of riding either side of the mark, and nothing found there."
        )
    parts = [opening]
    if match.taken_elsewhere is not None:
        parts.append(
            f"The best candidate in the window, "
            f"{match.taken_elsewhere.name or 'an unnamed place'} at km "
            f"{match.taken_elsewhere.at_km:.2f}, was taken by another stop."
        )
    nearest = min(search.nearest, key=lambda entry: abs(entry.delta_km), default=None)
    if nearest is not None:
        parts.append(
            f"The nearest of any searched category is "
            f"{nearest.name or nearest.what or 'an unnamed place'} ({nearest.category}) at "
            f"km {nearest.at_km:.2f}, {nearest.delta_km:+.2f} km along the route and "
            f"{nearest.offset_m:.0f} m off it."
        )
    if unasked:
        parts.append(
            f"Not searched in this run: {', '.join(unasked)} — so this is a "
            "negative result for what was looked for, not for everything that could be."
        )
    if failure:
        parts.append(failure.strip())
    return " ".join(parts)


def stop_search(match: StopMatch, discovered: Discovered) -> StopSearch:
    """The negative result for a stop that stayed a position.

    Not "nothing has been looked up here", which stops being true the moment a
    run searches: which categories were looked for and answered, in which
    stretch and radius, and what the nearest candidate of each was.
    """
    searched = [name for name in match.categories if name in discovered.radius_m]
    window = match.stop.window
    return StopSearch(
        categories=searched,
        not_searched=[name for name in match.categories if name not in discovered.radius_m],
        window_km=[round(window[0], 3), round(window[1], 3)] if window else None,
        radius_m={name: discovered.radius_m[name] for name in searched},
        nearest=[
            NearestCandidate(
                category=place.category,
                name=place.name,
                what=", ".join(
                    f"{key}={value}"
                    for key, value in survey.identifying_tags(
                        place, CATEGORIES[place.category]
                    ).items()
                )
                or None,
                at_km=place.at_km,
                delta_km=round(place.at_km - match.stop.at_km, 3),
                offset_m=place.offset_m,
                detour_min=round(detour_min(place, match.speed_kmh), 1),
                osm_type=place.osm_type,
                osm_id=place.osm_id,
                source_ids=list(discovered.source_ids.get(place.category, [])),
            )
            for place in match.nearest
        ],
    )


def match_issues(matches: Sequence[StopMatch]) -> list[Issue]:
    """One finding per stop that stayed a position, so the gap is on the wire,
    and one per settled break whose detour is longer than its minutes.

    Informational for a position, not a warning: a stretch can genuinely have
    nothing in its window, and a rule that treated that as a fault would be
    satisfied by naming a place nothing established.
    """
    issues: list[Issue] = []
    for match in matches:
        detour = match.detour_min
        if match.decided and match.place is not None and detour is not None:
            if detour > match.stop.minutes + 1e-9:
                # The same warning a decided stop raises: a break a decision
                # settled is a decision too (route 2: Dino,
                # 705 m off the track, silent as an adjustment).
                issues.append(
                    detour_issue(
                        match.place.name or "The place settled",
                        match.place,
                        detour,
                        match.stop.minutes,
                        document=None,
                        stop_index=match.stop.index,
                    )
                )
            continue
        if match.place is not None:
            continue
        window = match.stop.window
        issues.append(
            Issue(
                code="stop_has_no_place_in_reach",
                severity="info",
                message=(
                    f"The {match.stop.kind} stop at km {match.stop.at_km:.2f} stays a "
                    f"position: nothing in "
                    f"{', '.join(match.categories) or 'any target category'}"
                    + (f" in km {window[0]:.1f}-{window[1]:.1f}" if window else "")
                    + (
                        f" fits inside its {match.stop.minutes:.0f} minutes out and back; "
                        f"{len(match.beyond)} better place(s) are offered as alternatives."
                        if match.beyond
                        else " was found there."
                    )
                ),
                detail={
                    "stop_index": match.stop.index,
                    "kind": match.stop.kind,
                    "at_km": round(match.stop.at_km, 3),
                    "categories": list(match.categories),
                    "window_km": [round(window[0], 3), round(window[1], 3)] if window else None,
                    "offered": len(match.beyond),
                },
            )
        )
    return issues


def detour_issue(
    name: str,
    place: Place,
    detour: float,
    minutes: float,
    *,
    document: str | None,
    stop_index: int | None = None,
) -> Issue:
    """A decided stop whose ride out and back is longer than the stop (D-86)."""
    detail: dict[str, Any] = {
        "name": name,
        "at_km": round(place.at_km, 3),
        "offset_m": place.offset_m,
        "detour_min": round(detour, 1),
        "minutes": minutes,
        "document": document,
    }
    if stop_index is not None:
        detail["stop_index"] = stop_index
    return Issue(
        code="detour_exceeds_stop_time",
        severity="warning",
        message=(
            f"{name} is {place.offset_m:.0f} m off the track: about {detour:.0f} minutes out "
            f"and back, longer than the stop's {minutes:.0f}. The decision stands and the "
            "day counts the detour; put it to the rider, whose yes keeps it."
        ),
        detail=detail,
    )


def hours_issues(matches: Sequence[StopMatch]) -> list[Issue]:
    """The same finding for a rule-placed stop that took a place mapped shut.

    The weight already ordered an open candidate ahead of this one, so a match
    reaching here is one where every candidate in reach was shut, or the only
    one was. That is exactly the case a reader has to be told about.
    """
    return [
        shut_issue(match.place.name, match.place, match.hours)
        for match in matches
        if match.place is not None and match.hours is not None and match.hours.shut
    ]
