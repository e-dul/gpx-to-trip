"""Where a day's stops go: the position, the detour, and the candidate weight.

One concern, in one module. A stop is placed against three criteria and they
are the same three wherever a stop comes from: the position the rule derived
from riding time, the minutes it takes to ride out to a candidate and back
(D-86), and what the candidate is worth (D-87) -- the weight that now also carries what the
run's research established about it. ``place_day_stops`` applies all three in one
pass, so the arithmetic happens once and the figures it chose on travel with
the stop (D-40).

A hand-decided stop is placed by the same arithmetic as a derived one: it
keeps the place the decision named, and the cost and weight are *reported*
rather than used to choose, because a decision is not a candidate ranking.
What stayed out: a candidate's weight (``weights``), what a place is called
(``survey``), and reading one ``opening_hours`` value (``hours``, whose one
consumer this is).

``match_stops`` takes the kind-to-category mapping as a parameter rather than
holding a table: which category may answer which kind of stop is planning
guidance, and a table here would put it past every caller. A candidate is
admissible inside the stop's window (``window_km``, the merge window around its
mark) and ordered by its weight, then its detour; the stop takes the first
whose ``detour_min`` fits inside its own minutes, and offers better ones past
that as alternatives (D-86).

Nothing here touches the network. Reading the files is the command line's job.
"""

from __future__ import annotations

import datetime as dt
import itertools
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from . import hours as hours_reader
from . import survey
from .clock import add_hours
from .models.stops import (
    NearestCandidate,
    PlannedStop,
    StopAlternative,
    StopHours,
    StopPlacement,
    StopSearch,
    StopSpan,
    StopWeight,
    StretchBackups,
)
from .pacing import DEFAULT_FLAT_SPEED_KMH
from .places import CATEGORIES, Place, priority_rank
from .result import Issue
from .schedule import (
    AREA_STRETCH_H,
    Leg,
    criterion_sentence,
    km_at_riding_h,
    ride_position,
    riding_h_at_km,
)
from .weights import CandidateWeight, candidate_weight, is_researched, purpose_of

__all__ = [
    "AREA_OPTIONS",
    "AREA_STRETCH_H",
    "BACKUPS_PER_STRETCH",
    "BACKUP_CATEGORIES",
    "DECIDED_POSITION_TOLERANCE_KM",
    "DEFAULT_STOP_TARGETS",
    "DETOUR_FACTOR",
    "DecidedStop",
    "Discovered",
    "Placed",
    "StopMatch",
    "StopPosition",
    "apply_match",
    "arrival_times",
    "break_reading",
    "cheapest_to_reach",
    "day_backups",
    "detour_min",
    "discovered_places",
    "match_issues",
    "match_stops",
    "meal_food_gap",
    "only_service_removed",
    "place_day_stops",
    "place_decided",
    "purpose_reading",
    "stop_search",
    "supplies_gaps",
    "unmatched_note",
    "window_km",
]

# A detour is ridden out to the place and back: twice its straight-line offset
# from the track, in minutes at the detour speed -- the rider's avg_speed_kmh
# or the flat speed (D-86). Straight, so a lower bound:
# whether a road follows it is unknown. It replaces D-31's reach budget, which
# bounded a fortress and a roadside chapel alike by a cost in metres that never
# appeared in the day's time; the category radius is the one bound now, and
# nothing past it is discovered.
DETOUR_FACTOR = 2.0


def detour_min(place: Place, speed_kmh: float) -> float:
    """Riding out to ``place`` and back, in minutes at ``speed_kmh``: a lower bound."""
    return DETOUR_FACTOR * place.offset_m / 1000.0 / speed_kmh * 60.0


def window_km(
    at_km: float,
    speed_kmh: float,
    legs: Sequence[Leg] = (),
    leg_times: Sequence[float] = (),
    mark_h: float | None = None,
) -> tuple[float, float]:
    """The merge window around a position: ``AREA_STRETCH_H`` of riding either side.

    Along the day's legs where there are some, from the riding mark (A-18, D-85):
    the window a rule break may settle in and a lower mark folds within.
    Without legs -- ``resolve-stops`` reads a rider's line before any day exists
    -- it is that much riding at ``speed_kmh`` on the flat, the one figure such a
    caller has.
    """
    if legs:
        h = mark_h if mark_h is not None else riding_h_at_km(at_km, legs, leg_times)
        if h is not None:
            low = km_at_riding_h(max(0.0, h - AREA_STRETCH_H), legs, leg_times)
            high = km_at_riding_h(h + AREA_STRETCH_H, legs, leg_times)
            if low is not None and high is not None:
                return (low, high)
    reach = AREA_STRETCH_H * speed_kmh
    return (max(0.0, at_km - reach), at_km + reach)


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

# How many of an area's candidates it names as options, best weight first. The
# count over the stretch is the figure; the options are what a rider or §6
# chooses between, and a list of forty is a search result, not a choice.
AREA_OPTIONS = 3

# How many backups a stretch between two stops lists, food and supplies
# together, by detour (A-20, D-88). A-18's three options for the
# same reason: a choice, not a search result. A starting figure, fitted on the
# closing run; ``StretchBackups.found`` keeps the count past it.
BACKUPS_PER_STRETCH = 3
BACKUP_CATEGORIES: tuple[str, ...] = ("food", "supplies")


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
    at_time: dt.datetime | dt.time | None = None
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
    hours: hours_reader.Verdict | None = None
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
            hours=_stop_hours(self.place, self.hours),
        )


def match_stops(
    stops: Sequence[StopPosition],
    places: Sequence[Place],
    targets: Mapping[str, Sequence[str]],
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
) -> list[StopMatch]:
    """Resolve each rule-placed stop against the places discovered near it (D-86).

    A candidate is admissible where it lies inside the stop's window -- a
    quarter hour of riding either side of its mark (A-18), its ``window`` --
    and the category radius discovery searched; along the window it costs
    nothing, the rider rides it either way. The candidates are ordered by what
    they are worth, then by the smaller detour, and the stop takes the first
    whose detour fits inside its own minutes: a 5-minute break is not sent on
    a 12-minute ride out and back. A tie goes to the place nearer the stop's
    own position. A better candidate past that bound is
    offered as an option in ``beyond``, never placed silently.

    It does not hunt: moving a stop until it reaches a place would distort a
    schedule the riding time determined, and naming a place nothing
    established would be worse. So the outcome is an attempt, and a stop that
    stays a position is a correct answer rather than a failure.

    ``targets`` maps a stop kind to the categories admissible for it. It is a
    parameter rather than a table in this module because which category may
    answer which kind is planning guidance, not arithmetic -- the same boundary
    candidate ranking draws.

    One place matches one stop. Where two stops reach the same place the first
    in ``stops`` takes it and the second records that the nearest candidate was
    taken, rather than both claiming it.

    ``researched`` is the OSM references the run's research settled something
    about: one more component of the candidate weight (D-87). Each candidate's
    own mapped ``opening_hours`` is read against ``stop.at_time`` the same way:
    a mapped closure at the hour the day arrives orders it behind an open one.
    An absent or unreadable value is unknown and weighs nothing (D-04, D-40).
    """
    by_category: dict[str, list[Place]] = {}
    for place in places:
        by_category.setdefault(place.category, []).append(place)

    claimed: set[tuple[str, int, str]] = set()
    matches: list[StopMatch] = []
    for stop in stops:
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
            place.key: hours_reader.evaluate(place.tags.get("opening_hours"), stop.at_time)
            for place in in_window
        }

        def rank(
            place: Place,
            at_km: float = stop.at_km,
            read: Mapping[tuple[str, int, str], hours_reader.Verdict] = readings,
            position: StopPosition = stop,
        ) -> tuple[float, float, float, tuple[str, int, str]]:
            # The weight, then the smaller detour, then -- a tie -- the nearer
            # the break's own position, so a break the agent moved takes what
            # it was moved to.
            weight = position.weight(place, is_researched(place, researched), read[place.key].shut)
            return (-weight.value, place.offset_m, abs(place.at_km - at_km), place.key)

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

        matches.append(
            StopMatch(
                stop=stop,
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
        )
    return matches


def cheapest_to_reach(
    places: Sequence[Place],
    limit: int,
    at_km: float | None = None,
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
) -> list[tuple[Place, float]]:
    """The ``limit`` places quickest to reach, with their detour, listed along the route.

    The smallest detour first, then -- from a point -- the nearest along the
    route (D-86); over a stretch distance along it is not the question.
    Choosing by detour and only then ordering by kilometre is what keeps a list
    cut short from favouring one end of the stretch or one side of the point.
    """

    def key(place: Place) -> tuple[float, float, tuple[str, int, str]]:
        along = abs(place.at_km - at_km) if at_km is not None else 0.0
        return (place.offset_m, along, place.key)

    chosen = sorted(places, key=key)[: max(limit, 0)]
    return [
        (place, detour_min(place, speed_kmh))
        for place in sorted(chosen, key=lambda place: (place.at_km, place.key))
    ]


@dataclass(frozen=True)
class InReach:
    """One place a break could take, with the figures it would be placed on.

    The closest existing type is :class:`StopMatch`, which records the one
    place a stop *took*; this is every place it *could* take, which the match
    discards after ranking (D-60: a recorded run computed Tkalnia's reach cost
    by hand to settle a break).
    """

    place: Place
    detour_min: float
    weight: CandidateWeight
    hours: hours_reader.Verdict


def in_reach(
    places: Sequence[Place],
    categories: Sequence[str],
    window: tuple[float, float],
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
    at_time: dt.datetime | dt.time | None = None,
    *,
    kind: str = "rest",
    priority: Collection[str] = (),
    prefer: Collection[str] = (),
) -> list[InReach]:
    """The places of ``categories`` inside ``window``, best first, as ``match_stops`` orders them.

    By weight, then the smaller detour, hours read at ``at_time`` (D-87, D-40,
    D-86). Read, never applied: which one a break takes is the adjust step's.
    """
    low, high = window
    found = []
    for place in places:
        if place.category not in categories or not low <= place.at_km <= high:
            continue
        verdict = hours_reader.evaluate(place.tags.get("opening_hours"), at_time)
        weight = candidate_weight(
            place,
            is_researched(place, researched),
            verdict.shut,
            purpose=purpose_of(kind),
            priority=priority,
            prefer=prefer,
        )
        found.append(InReach(place, detour_min(place, speed_kmh), weight, verdict))
    middle = (low + high) / 2.0
    return sorted(
        found,
        key=lambda e: (
            -e.weight.value,
            e.place.offset_m,
            abs(e.place.at_km - middle),
            e.place.key,
        ),
    )


@dataclass(frozen=True)
class Discovered:
    """The places a run found, with the radius each category was searched at.

    ``radius_m`` holds the categories the pass answered. ``failed`` names those
    whose query failed, which a reader says apart from not searched (D-84).
    """

    places: list[Place]
    radius_m: dict[str, float]
    source_ids: dict[str, list[str]]
    failed: frozenset[str] = frozenset()


def discovered_places(
    document: Mapping[str, Any], recorded: Sequence[Mapping[str, Any]]
) -> Discovered:
    """A discovery pass's document and its register, as places, radii and source ids.

    A matched stop's ``source_ids`` name every source of its category rather
    than the one chunk the place came from: a place carries no chunk index, and
    naming the category's whole discovery pass is accurate where guessing a
    chunk would not be.

    ``recorded`` is the register the same pass wrote, which the caller resolves
    because the run is what resolves a document's path (D-43); an empty one
    leaves every category without source ids.
    """
    found = [
        Place(
            osm_type=entry["osm_type"],
            osm_id=entry["osm_id"],
            category=entry["category"],
            name=entry.get("name"),
            lat=entry["lat"],
            lon=entry["lon"],
            at_km=entry["at_km"],
            offset_m=entry["offset_m"],
            tags=entry.get("tags", {}),
        )
        for entry in document["places"]
    ]
    # A category the pass has no answer for -- not searched, or its query
    # failed -- is left out, which is how every reader of ``radius_m`` reads
    # it as unknown rather than none found (D-84).
    categories = document.get("categories") or {}
    radius = {
        name: detail["radius_m"]
        for name, detail in categories.items()
        if detail.get("radius_m") is not None
        and detail.get("status") not in ("not_searched", "failed")
    }
    failed = frozenset(name for name, d in categories.items() if d.get("status") == "failed")

    ids: dict[str, list[str]] = {}
    for source in recorded:
        identifier = source.get("id", "")
        for name in radius:
            if identifier.startswith(f"osm-{name}-"):
                ids.setdefault(name, []).append(identifier)
    return Discovered(places=found, radius_m=radius, source_ids=ids, failed=failed)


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
        + _hours_sentence(match.hours)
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


def day_backups(
    stops: Sequence[PlannedStop],
    discovered: Discovered,
    from_km: float,
    to_km: float,
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
) -> list[StretchBackups]:
    """The food and supplies between each pair of the day's stops (D-88, A-20).

    The day is cut at its start, at every stop with a position and at its end;
    a stretch holds the places of ``BACKUP_CATEGORIES`` strictly inside it, the
    stops' own places left out, and lists the first ``BACKUPS_PER_STRETCH`` by
    detour, then along the route. One object matched in both categories counts
    once. Backups take no time in the day: a rider who wants a shop as a stop
    says so in ``resupply_every`` with minutes, and placement makes it one.
    """
    taken = {
        stop.placement.place_ref
        for stop in stops
        if stop.placement is not None and stop.placement.place_ref
    }
    cuts = _stop_cuts(stops, from_km, to_km)
    services: dict[str, Place] = {}
    for place in discovered.places:
        ref = f"{place.osm_type}/{place.osm_id}"
        if place.category in BACKUP_CATEGORIES and ref not in taken:
            services.setdefault(ref, place)
    stretches = []
    for lo, hi in itertools.pairwise(cuts):
        inside = sorted(
            (p for p in services.values() if lo < p.at_km < hi),
            key=lambda p: (p.offset_m, p.at_km, p.osm_id),
        )
        stretches.append(
            StretchBackups(
                from_km=lo,
                to_km=hi,
                found=len(inside),
                places=[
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
                        delta_km=round(place.at_km - lo, 3),
                        offset_m=place.offset_m,
                        detour_min=round(detour_min(place, speed_kmh), 1),
                        osm_type=place.osm_type,
                        osm_id=place.osm_id,
                        source_ids=list(discovered.source_ids.get(place.category, [])),
                    )
                    for place in inside[:BACKUPS_PER_STRETCH]
                ],
            )
        )
    return stretches


def supplies_gaps(
    discovered: Discovered, from_km: float, to_km: float, longer_than_km: float
) -> list[tuple[float, float]] | None:
    """The day's stretches with no ``supplies`` place longer than ``longer_than_km`` (D-88).

    Between consecutive supplies places, the day's ends included, among
    everything discovery found within the category's radius. None where the
    pass did not search supplies: a gap nothing looked for is unknown, not a
    stretch without a shop.
    """
    if "supplies" not in discovered.radius_m:
        return None
    marks = sorted(
        p.at_km for p in discovered.places if p.category == "supplies" and from_km < p.at_km < to_km
    )
    bounds = [from_km, *marks, to_km]
    return [
        (round(lo, 3), round(hi, 3))
        for lo, hi in itertools.pairwise(bounds)
        if hi - lo > longer_than_km + 1e-9
    ]


def _stop_cuts(stops: Sequence[PlannedStop], from_km: float, to_km: float) -> list[float]:
    """Where the day's stretches between stops begin and end, as ``day_backups`` cuts them."""
    return sorted(
        {
            round(from_km, 3),
            round(to_km, 3),
            *(
                round(stop.at_km, 3)
                for stop in stops
                if stop.at_km is not None and from_km < stop.at_km < to_km
            ),
        }
    )


def only_service_removed(
    stops: Sequence[PlannedStop],
    discovered: Discovered,
    from_km: float,
    to_km: float,
    lost: Sequence[tuple[Place, str]],
) -> list[Issue]:
    """A change that leaves a stretch's only shop or food place to no stop (D-89).

    ``lost`` pairs each service a change took a stop away from -- a break
    moved or settled off it, a mark folded away from it -- with the change in
    words. It is a finding where, after the change, no stop takes the place
    and it is the only one of its category inside the stretch between the
    day's stops that holds it: the rider loses the one stop there was to
    resupply at, and the plan lists it as a backup only. A warning, put to the
    rider, never undone by code.
    """
    taken = {
        stop.placement.place_ref
        for stop in stops
        if stop.placement is not None and stop.placement.place_ref
    }
    cuts = _stop_cuts(stops, from_km, to_km)
    issues: list[Issue] = []
    seen: set[str] = set()
    for place, change in lost:
        ref = f"{place.osm_type}/{place.osm_id}"
        if ref in taken or ref in seen or place.category not in BACKUP_CATEGORIES:
            continue
        lo = max((c for c in cuts if c < place.at_km), default=round(from_km, 3))
        hi = min((c for c in cuts if c > place.at_km), default=round(to_km, 3))
        alike = {
            (p.osm_type, p.osm_id)
            for p in discovered.places
            if p.category == place.category
            and lo < p.at_km < hi
            and f"{p.osm_type}/{p.osm_id}" not in taken
        }
        if alike != {(place.osm_type, place.osm_id)}:
            continue
        seen.add(ref)
        name = survey.place_label(place, CATEGORIES[place.category])
        what = "shop" if place.category == "supplies" else "food place"
        issues.append(
            Issue(
                code="only_service_removed",
                severity="warning",
                message=(
                    f"{change[0].upper()}{change[1:]}, so {name} (km {place.at_km:.1f}), the only "
                    f"{what} between km {lo:g} and km {hi:g}, is no stop's: the plan lists it "
                    "as a backup only. Put it to the rider before the plan is saved."
                ),
                detail={
                    "ref": ref,
                    "name": place.name,
                    "category": place.category,
                    "at_km": place.at_km,
                    "stretch_km": [lo, hi],
                    "change": change,
                },
            )
        )
    return issues


def meal_food_gap(
    stop: PlannedStop, discovered: Discovered, window_km: float
) -> dict[str, Any] | None:
    """The reading of a meal whose window holds no food (D-89, D-88).

    A stop serving the meal -- the rule's, or a stop a meal folded into --
    whose own place is not food and whose merge window, ``window_km`` either
    side, holds no discovered ``food`` place. The nearest food either way, and
    the shops in the window, are what the rider is asked between: a shop meal,
    an earlier or a later meal. None where the window holds food, the stop took
    a food place, or food was not searched (unknown, not a gap).
    """
    if stop.at_km is None or "food" not in discovered.radius_m:
        return None
    if stop.kind != "meal" and "meal" not in stop.purposes:
        return None
    own = stop.placement.place_ref if stop.placement is not None else None
    food = [p for p in discovered.places if p.category == "food"]
    if own is not None and any(f"{p.osm_type}/{p.osm_id}" == own for p in food):
        return None
    lo, hi = stop.at_km - window_km, stop.at_km + window_km
    if any(lo <= p.at_km <= hi for p in food):
        return None
    before = max((p for p in food if p.at_km < lo), key=lambda p: p.at_km, default=None)
    after = min((p for p in food if p.at_km > hi), key=lambda p: p.at_km, default=None)

    def named(place: Place | None) -> dict[str, Any] | None:
        if place is None:
            return None
        return {
            "name": survey.place_label(place, CATEGORIES[place.category]),
            "at_km": place.at_km,
        }

    return {
        "stop": stop.name,
        "at_km": stop.at_km,
        "window_km": [round(max(lo, 0.0), 3), round(hi, 3)],
        "food_before": named(before),
        "food_after": named(after),
        "shops_in_window": sum(
            1 for p in discovered.places if p.category == "supplies" and lo <= p.at_km <= hi
        ),
    }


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


# How far a decided stop's stated position may sit from the place it names
# before the move is reported. A hundred metres is the tolerance D-07 already
# uses for a position on a recorded track, not a difference of substance.
DECIDED_POSITION_TOLERANCE_KM = 0.1

_OSM_SOURCE_PREFIXES: tuple[str, ...] = ("osm-node-", "osm-way-", "osm-relation-")


@dataclass(frozen=True)
class DecidedStop:
    """A stop a decision placed, with the place the run's own data holds for it.

    ``place`` is None where the decision names a place this run never
    discovered. That is a real case -- a worker can establish a place discovery
    never matched -- and it leaves the cost and the weight unknown rather than
    zero.
    """

    stop: dict[str, Any]
    place: Place | None
    document: str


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

    issues = match_issues(matches) + _hours_issues(matches)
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
        (h for s in reached if (h := _order_mark(s, legs, leg_times)) is not None), default=0.0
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
            mark = _order_mark(entry, legs, leg_times)
            if where == "after_ride" and mark is not None:
                ended_h = mark = max(ended_h, mark)
            group = where if where in ("before_ride", "after_ride") else mark
            earlier = earlier_min.get(group, 0.0) if group is not None else 0.0
            if where == "before_ride":
                # Reached when the day starts, not when the riding does (D-39):
                # a run on route 2 gave a 20-minute walk from 08:00 the arrival
                # 08:20, its end.
                decided_at = _day_start(day, date, earlier)
            else:
                decided_at = _decided_arrival(mark, earlier, placed_day, date, legs, leg_times)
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


def _ordered_categories(categories: Sequence[str], priority: Sequence[str]) -> list[str]:
    """``categories`` with the rider's prioritised ones first, the order kept otherwise (D-53)."""
    return sorted(categories, key=lambda category: priority_rank(category, priority))


def break_reading(
    stop: Mapping[str, Any],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
    discovered: Discovered,
    categories: Sequence[str],
    reach_h: float,
    priority: Sequence[str] = (),
) -> dict[str, Any] | None:
    """Where a rule-placed break could move: the best kilometre within reach of its mark.

    Read, never applied (D-65): the break stays where the rule and
    the match put it, and the agent may ``move`` it. The stretch searched is
    ``reach_h`` of riding either side of the mark (A-18), clipped to the day,
    counted per kilometre of route -- the route table's own unit (D-23) --
    from the discovered places the kind targets, inside the category radius
    they were discovered in (D-86). The best kilometre holds most of the rider's prioritised categories
    (``interest_categories``, D-53), then most in all; a tie keeps the nearer.
    Returned as a ``StopAlternative`` with its ``span`` -- a stop that could
    replace this one -- and None where no kilometre beats the break's own, or
    the break has no mark or the day no legs.
    """
    mark = stop.get("after_h")
    at_km = stop.get("at_km")
    if not legs or not categories or not isinstance(mark, int | float) or at_km is None:
        return None
    from_km = km_at_riding_h(max(0.0, float(mark) - reach_h), legs, leg_times)
    to_km = km_at_riding_h(float(mark) + reach_h, legs, leg_times)
    if from_km is None or to_km is None:
        return None
    kind = str(stop.get("kind", "other"))
    ordered = _ordered_categories(categories, priority)
    bins: dict[int, dict[str, set[tuple[str, int]]]] = {}
    for place in discovered.places:
        if place.category in categories and from_km <= place.at_km <= to_km:
            bucket = bins.setdefault(int(place.at_km), {})
            bucket.setdefault(place.category, set()).add((place.osm_type, place.osm_id))

    def counts(km: int) -> dict[str, int]:
        found = bins.get(km, {})
        return {c: len(found[c]) for c in ordered if found.get(c)}

    def score(km: int) -> tuple[int, int]:
        found = bins.get(km, {})
        return (
            sum(len(found.get(c, ())) for c in categories if c in priority),
            sum(len(v) for v in found.values()),
        )

    def tally(found: Mapping[str, int]) -> str:
        return ", ".join(f"{n} {c}" for c, n in found.items()) or "none"

    here_km = int(float(at_km))
    best = max(
        sorted(bins, key=lambda km: abs(km + 0.5 - float(at_km))),
        key=score,
        default=None,
    )
    if best is None or score(best) <= score(here_km):
        return None
    middle = min(best + 0.5, legs[-1].to_km)
    along = middle - float(at_km)
    reached = riding_h_at_km(middle, legs, leg_times)
    better = counts(best)
    present = list(better)
    sources = sorted({i for name in present for i in discovered.source_ids.get(name, [])})
    return StopAlternative(
        name=f"{kind.capitalize()} break, km {best}-{best + 1}",
        kind=kind,
        duration_min=stop.get("duration_min") or 0.0,
        at_km=round(middle, 3),
        source_ids=sources,
        span=StopSpan(
            from_km=float(best),
            to_km=float(best + 1),
            category=",".join(present),
            count=sum(better.values()),
            per_km=float(sum(better.values())),
            source_ids=sources,
        ),
        notes=(
            f"Where to move this break (D-65): km {best}-{best + 1} holds {tally(better)} for "
            f"a {kind} break against {tally(counts(here_km))} at km {here_km}-{here_km + 1}, "
            f"{abs(along):.1f} km {'back' if along < 0 else 'on'}"
            + (
                f", {abs((reached - float(mark)) * 60.0):.0f} riding minutes from the mark"
                if reached is not None
                else ""
            )
            + f"; searched km {from_km:.1f}-{to_km:.1f}, {reach_h * 60:.0f} riding minutes "
            "either side. Reported, not applied: moving is the agent's, with the reason "
            "recorded."
        ),
    ).model_dump(mode="json", exclude_none=True)


def purpose_reading(
    stop: Mapping[str, Any],
    place: Place | None,
    discovered: Discovered,
    categories: Sequence[str],
    window: tuple[float, float] | None,
    at_time: dt.datetime | dt.time | None = None,
    researched: Collection[tuple[str, int]] = (),
    priority: Sequence[str] = (),
) -> tuple[list[dict[str, Any]], str] | None:
    """What serves a rider's stop's purpose near the place they named (D-65).

    A rider's line names a place and a purpose -- "lunch close to Bielawa
    Lake" is a lake for a meal -- and the place may not serve it. Where the
    place's category is not one the stop's kind targets, or the line named no
    place, this lists the places that do serve it inside the merge window
    around the stop's position (``window``, D-86), best weight first at the
    hour the rider arrives and then the smaller detour, the rider's prioritised
    categories first (D-53), for the agent to offer. Never a
    stretch elsewhere on the route: the rider chose where.

    Returned as the stop's alternatives -- each a place that could take the
    stop, its time the stop's own (``StopAlternative``) -- and a sentence for
    its note. None where the named place already serves the kind, or the kind
    targets nothing. An unnamed place is counted in the note and never
    offered (D-94).
    """
    if not categories:
        return None
    if place is not None and place.category in categories:
        return None
    at_km = stop.get("at_km")
    if at_km is None or window is None:
        return None
    low, high = window
    kind = str(stop.get("kind", "other"))
    ordered = _ordered_categories(categories, priority)
    found: dict[tuple[str, int], Place] = {}
    for candidate in discovered.places:
        if candidate.category in categories and low <= candidate.at_km <= high:
            found.setdefault((candidate.osm_type, candidate.osm_id), candidate)
    counts: dict[str, int] = {}
    for candidate in found.values():
        counts[candidate.category] = counts.get(candidate.category, 0) + 1
    weighed = []
    # An unnamed place is offered to no one: it is no research candidate
    # either (D-94), and an unnamed boundary stone offered for a rest at a
    # pass asked the rider about nothing they could pick. It is still counted.
    for candidate in (c for c in found.values() if c.name):
        reading = hours_reader.evaluate(candidate.tags.get("opening_hours"), at_time)
        weight = candidate_weight(
            candidate,
            is_researched(candidate, researched),
            reading.shut,
            purpose=purpose_of(kind),
            priority=priority,
        )
        rank = ordered.index(candidate.category)
        weighed.append((candidate, weight, reading, rank))
    weighed.sort(key=lambda item: (item[3], -item[1].value, item[0].offset_m))
    serving = []
    for candidate, weight, reading, _ in weighed[:AREA_OPTIONS]:
        serving.append(
            StopAlternative(
                name=survey.place_label(candidate, CATEGORIES[candidate.category]),
                kind=kind,
                duration_min=stop.get("duration_min") or 0.0,
                at_km=round(candidate.at_km, 3),
                source_ids=list(discovered.source_ids.get(candidate.category, [])),
                notes=(
                    f"Serves the stop's {kind} (D-65): {candidate.category}, "
                    f"{candidate.offset_m:.0f} m off the track, "
                    f"{candidate.at_km - float(at_km):+.1f} km along, weighted "
                    f"{weight.value:.2f}." + _hours_sentence(reading)
                ),
            ).model_dump(mode="json", exclude_none=True)
        )
    named = "names no place" if place is None else f"names a {place.category} place"
    tally = ", ".join(f"{counts[c]} {c}" for c in ordered if c in counts) or "nothing"
    note = (
        f"The rider's {kind} stop {named}, which is not what a {kind} targets "
        f"({', '.join(ordered)}); in the window around it: {tally}. The best are its "
        "alternatives, for the agent to offer; a pick completes the request as a "
        "stop-candidates revision, the rider's minutes kept (D-65)."
    )
    return serving, note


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
                    + _hours_sentence(reading)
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


def place_decided(
    stop: dict[str, Any],
    discovered: Discovered,
    *,
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
    legs: Sequence[Leg] = (),
    leg_times: Sequence[float] = (),
    document: str = "",
    at_time: dt.datetime | dt.time | None = None,
    priority: Sequence[str] = (),
) -> tuple[Place | None, list[Issue]]:
    """Report what a decided stop's place takes to reach and is worth, rewriting the stop.

    The decision stands. What this adds is the arithmetic it was made without:
    the same detour and candidate weight a rule-placed stop is chosen on, so a
    visit taken on a worker's finding is inspectable beside the breaks around
    it. No bound applies along the route: the rider named the stop (D-86). A
    detour longer than the stop's minutes is ``detour_exceeds_stop_time``, put
    to the rider; their yes keeps it with the time counted.

    Where the stop names a place the run discovered, its position becomes that
    place's -- the one correction the step makes, and the same one a match
    makes -- and the stated position is kept in the placement as what it was
    before. Where it names none, every figure is unknown and says so.

    ``at_time`` is when the rider reaches it, which is what the place's own
    mapped hours are read against. A mapped closure at that hour does not
    overturn the decision; it is reported, weighed like any other component,
    and warned about, because the run holding data that contradicts its own
    plan and saying nothing is the fault this exists to remove.
    """
    stated_km = stop.get("at_km")
    place = _decided_place(stop, discovered)
    if place is None:
        stop["placement"] = StopPlacement(
            placed_by="decision",
            position_at_km=stated_km,
            unknown=(
                "This run discovered no place with an OSM reference among the stop's "
                "source_ids, so its detour and what its tags are worth are unknown -- not "
                "zero."
            ),
        ).model_dump(mode="json")
        if not _stop_references(stop):
            # A position names no place, by design: a town walk is the route's
            # stretch through the town (D-83). Nothing went unmatched.
            return None, []
        return None, [
            Issue(
                code="decided_stop_place_not_discovered",
                severity="info",
                message=(
                    f"The stop {stop.get('name', 'with no name')!r} was placed by a "
                    "decision and names no OSM reference this run discovered, so its detour "
                    "and candidate weight are unknown. A place research established "
                    "and discovery never matched is a legitimate case; the figures are "
                    "absent rather than invented."
                ),
                detail={
                    "name": stop.get("name"),
                    "at_km": stated_km,
                    "document": document or None,
                    "source_ids": list(stop.get("source_ids") or []),
                },
            )
        ]

    at_km = stated_km if stated_km is not None else place.at_km
    weighed = is_researched(place, researched)
    reading = hours_reader.evaluate(place.tags.get("opening_hours"), at_time)
    weight = candidate_weight(
        place,
        weighed,
        reading.shut,
        purpose=purpose_of(str(stop.get("kind", "other"))),
        priority=priority,
    )
    detour = detour_min(place, speed_kmh)
    minutes = float(stop.get("duration_min") or 0.0)
    within = detour <= minutes + 1e-9
    stop["at_km"] = place.at_km
    stop["derived"] = False
    stop["detour_min"] = round(detour, 1)
    stop["source_ids"] = sorted(
        {*(stop.get("source_ids") or []), *discovered.source_ids.get(place.category, [])}
    )
    if legs:
        after_h = riding_h_at_km(place.at_km, legs, leg_times)
        if after_h is not None:
            stop["after_h"] = round(after_h, 4)
    stop["placement"] = StopPlacement(
        placed_by="decision",
        position_at_km=at_km,
        place_ref=f"{place.osm_type}/{place.osm_id}",
        within_stop_time=within,
        weight=StopWeight(value=round(weight.value, 3), components=list(weight.components)),
        researched=weighed,
        hours=_stop_hours(place, reading),
    ).model_dump(mode="json")
    note = (
        f"Placed by a decision, not by the stop rule. {place.offset_m:.0f} m off the track at "
        f"km {place.at_km:.2f}: about {detour:.0f} minutes out and back at {speed_kmh:.0f} "
        "km/h, a straight-line lower bound counted in the day beside its minutes"
        + (
            f"; weighted {weight.value:.2f} for being {', '.join(weight.components)}"
            if weight.components
            else "; no weight from its tags"
        )
        + ". The detour and the weight are reported here, not applied: the decision named "
        "this place, and nothing was ranked against it."
        + _hours_sentence(reading, _research_ids(stop["source_ids"], discovered))
    )
    stop["notes"] = f"{stop['notes']} {note}" if stop.get("notes") else note

    issues: list[Issue] = []
    if not within:
        issues.append(
            detour_issue(
                str(stop.get("name") or "A decided stop"),
                place,
                detour,
                minutes,
                document=document or None,
            )
        )
    if reading.shut:
        issues.append(_shut_issue(stop.get("name"), place, reading, document=document))
    if stated_km is not None and abs(stated_km - place.at_km) > DECIDED_POSITION_TOLERANCE_KM:
        issues.append(
            Issue(
                code="decided_stop_moved_to_its_place",
                severity="info",
                message=(
                    f"{stop.get('name', 'A decided stop')} was stated at km {stated_km:.2f} "
                    f"and the place it names is at km {place.at_km:.2f}; the stop now sits "
                    "at the place's position, which is where the rider arrives. The stated "
                    "position is kept in its placement."
                ),
                detail={
                    "name": stop.get("name"),
                    "stated_at_km": round(stated_km, 3),
                    "at_km": round(place.at_km, 3),
                    "document": document or None,
                },
            )
        )
    return place, issues


def _stop_references(stop: Mapping[str, Any]) -> set[tuple[str, int]]:
    """The OSM references a decided stop names: its own pair, then any in ``source_ids``."""
    references: set[tuple[str, int]] = set()
    osm_type, osm_id = stop.get("osm_type"), stop.get("osm_id")
    if isinstance(osm_type, str) and isinstance(osm_id, int):
        references.add((osm_type, osm_id))
    for identifier in stop.get("source_ids") or []:
        for prefix in _OSM_SOURCE_PREFIXES:
            if isinstance(identifier, str) and identifier.startswith(prefix):
                osm_type = prefix[len("osm-") : -1]
                try:
                    references.add((osm_type, int(identifier[len(prefix) :])))
                except ValueError:
                    continue
    return references


def _decided_place(stop: Mapping[str, Any], discovered: Discovered) -> Place | None:
    """The discovered place a decided stop names, if the run holds it.

    The join is the OSM reference and nothing else, for the reason the research
    merge joins on it (D-37): a name is the one field a decision can carry
    folded or retyped, and matching on one would report another place's cost.

    ``osm_type`` and ``osm_id`` on the stop document are where it belongs --
    the same pair a ``Candidate`` carries. They are read first, and a
    reference in ``source_ids`` is still accepted behind them: it was the
    original join and it costs nothing to keep reading. It is not where a
    decision should state one, though. A place reference is not a source
    record, so a plan carrying one among a stop's citations fails
    ``source_ids_resolve`` -- which a recorded run met on the first real
    decided stop, in a plan whose figures were otherwise sound.
    """
    references = _stop_references(stop)
    for place in discovered.places:
        if (place.osm_type, place.osm_id) in references:
            return place
    return None


def arrival_times(
    day: Mapping[str, Any],
    date: dt.date | None = None,
    legs: Sequence[Leg] = (),
    leg_times: Sequence[float] = (),
) -> dict[int, dt.datetime | dt.time]:
    """When the rider reaches each of the day's stops, by its index.

    From the day's own figures and nothing else: the riding start, the riding
    hours the stop falls after, and everything the rider has already spent by
    the time they get there. A stop the day gives no ``after_h`` is absent from
    the result rather than placed at the start -- an arrival nothing derived is
    unknown (D-04), and an unknown arrival reads every candidate's hours as
    unknown.

    What is spent before a stop is the day's earlier breaks **and its stop
    additions** (D-38): a researched visit taken at km 10 is an hour the rider
    has spent by km 30, and a day's additions are a separate list from its
    stops, so reading the stops alone reported an hour the rider passes well
    before. An addition counts where it is strictly earlier than the stop, so
    at one position the break comes first and the rider's lines after it
    (D-39); those follow each other by ``place_day_stops``' running total, and
    no stop counts its own minutes. Which is earlier is read from the position
    where the legs give one (``_order_mark``), never from a rounded
    ``after_h``, which the clock alone reads. An addition done before or after
    the ride is already in ``riding_start_time`` or after every break, so
    neither is counted here.

    An addition whose riding mark cannot be derived -- no ``after_h``, and no
    ``at_km`` to read against ``legs`` -- makes **every** arrival unknown and
    the result empty. The day holds minutes spent at a position nothing
    recorded, and an arrival that cannot count them is not a figure.

    ``riding_start_time`` is preferred over ``start_time`` where the day has
    one, because a before-ride activity pushes every arrival after it back
    (D-39). With a ``date`` the result is a full moment, so a weekday or a
    month in a mapped value can be read; without one it is the hour alone.
    """
    started = day.get("riding_start_time") or day.get("start_time")
    if not isinstance(started, str):
        return {}
    try:
        start = dt.time.fromisoformat(started)
    except ValueError:
        return {}

    additions = _addition_marks(day, legs, leg_times)
    if additions is None:
        return {}

    stops = [stop for stop in (day.get("stops") or []) if isinstance(stop, dict)]
    order = sorted(
        (
            (position_h, index, stop)
            for index, stop in enumerate(stops)
            if isinstance(stop.get("after_h"), int | float)
            and (position_h := _order_mark(stop, legs, leg_times)) is not None
        ),
        key=lambda entry: entry[:2],
    )
    arrivals: dict[int, dt.datetime | dt.time] = {}
    spent_min = 0.0
    for position_h, index, stop in order:
        mark = float(stop["after_h"])
        before_min = spent_min + sum(minutes for at_h, minutes in additions if at_h < position_h)
        clock, rollover = add_hours(start, mark + before_min / 60.0)
        arrivals[index] = (
            dt.datetime.combine(date + dt.timedelta(days=rollover), clock)
            if date is not None
            else clock
        )
        duration = stop.get("duration_min")
        spent_min += float(duration) if isinstance(duration, int | float) else 0.0
    return arrivals


def _addition_marks(
    day: Mapping[str, Any],
    legs: Sequence[Leg],
    leg_times: Sequence[float],
) -> list[tuple[float, float]] | None:
    """The riding mark and minutes of each addition that breaks up the riding.

    ``None`` where one of them cannot be placed, which makes the day's arrivals
    unknown rather than optimistic: the minutes are spent either way.

    An addition carries ``at_km`` rather than a riding mark, because the day it
    is named beside is budgeted without the legs (D-38). Where the legs are at
    hand the mark is read from the position, the same inverse a matched stop
    uses; where they are not, an ``after_h`` the caller stated is taken as
    given.
    """
    marks: list[tuple[float, float]] = []
    for entry in day.get("stop_additions") or []:
        if not isinstance(entry, dict):
            continue
        # Before the ride it is already in riding_start_time, and after it no
        # break follows; the visits after it follow each other by the running
        # total of ``place_day_stops``.
        if entry.get("position") in ("before_ride", "after_ride"):
            continue
        minutes = entry.get("minutes")
        if not isinstance(minutes, int | float) or not minutes:
            continue
        mark = _order_mark(entry, legs, leg_times)
        if mark is None:
            return None
        marks.append((mark, float(minutes)))
    return marks


def _order_mark(
    entry: Mapping[str, Any], legs: Sequence[Leg], leg_times: Sequence[float]
) -> float | None:
    """The riding hour a stop's order along the day is read from.

    Its position's where the legs give one, so two stops at one position tie
    exactly whatever their ``after_h`` was rounded to, and the order is the
    rows'; else the ``after_h`` stated.
    """
    at_km = entry.get("at_km")
    if legs and isinstance(at_km, int | float):
        return riding_h_at_km(float(at_km), legs, leg_times)
    after_h = entry.get("after_h")
    return float(after_h) if isinstance(after_h, int | float) else None


def _day_start(
    day: Mapping[str, Any], date: dt.date | None, after_min: float = 0.0
) -> dt.datetime | dt.time | None:
    """The day's own start, ``after_min`` later; None where the day states none."""
    started = day.get("start_time")
    if not isinstance(started, str):
        return None
    try:
        clock, rollover = add_hours(dt.time.fromisoformat(started), after_min / 60.0)
    except ValueError:
        return None
    return dt.datetime.combine(date + dt.timedelta(days=rollover), clock) if date else clock


def _decided_arrival(
    mark: float | None,
    earlier_min: float,
    day: Mapping[str, Any],
    date: dt.date | None,
    legs: Sequence[Leg],
    leg_times: Sequence[float],
) -> dt.datetime | dt.time | None:
    """When the rider reaches a decided stop, from the day's own figures.

    The stop is not in the day's own list, so it is read at ``mark``, the
    riding hour of its position (``_order_mark``); None is unknown.
    ``earlier_min`` is what the rider's lines taken before it at that position
    take.
    """
    if mark is None:
        return None
    # Every stop earlier in the day counts, because the rider has already spent
    # those minutes by the time they get here. A probe holding this stop alone
    # reads the riding time as the arrival and so reports an hour the rider
    # passes well before: on a recorded run it put a stop at the end of a
    # 64 km day at 13:52 rather than 14:51, which is a different answer from
    # the same mapped opening hours.
    probe_stops = [
        *(entry for entry in (day.get("stops") or []) if isinstance(entry, dict)),
        # After the breaks at that position, and then after the lines before it.
        {"after_h": mark, "duration_min": earlier_min},
        {"after_h": mark, "duration_min": 0.0},
    ]
    probe = {**day, "stops": probe_stops}
    return arrival_times(probe, date, legs, leg_times).get(len(probe_stops) - 1)


def _stop_hours(place: Place, reading: hours_reader.Verdict | None) -> StopHours | None:
    """The hours reading as it is recorded on a stop, or None where none was made."""
    if reading is None:
        return None
    return StopHours(
        opening_hours=place.tags.get("opening_hours"),
        checked_at=reading.checked_at,
        reading=reading.reading,
        reason=reading.reason,
        rule=reading.rule,
    )


def _hours_sentence(reading: hours_reader.Verdict | None, research_ids: Sequence[str] = ()) -> str:
    """What a stop's note says about its place's mapped hours.

    Said on every reading, including unknown. A note that mentions the hours
    only when they are inconvenient leaves a reader unable to tell a place
    checked and open from one never checked at all.

    The reading is of the mapped ``opening_hours`` alone. Where research
    sources stand behind the stop, the note names them, so an unknown mapped
    value does not read as the run knowing nothing (a recorded run: a verified
    opening sat beside "Its opening hours are unknown here").
    """
    if reading is None:
        return ""
    research = (
        f" Research sources for this stop, which this reading does not read: "
        f"{', '.join(research_ids)}."
        if research_ids
        else ""
    )
    if reading.reading == "unknown":
        return (
            f" Its mapped opening hours are unknown: {reading.reason} That is the normal "
            "case and not a sign the place is shut." + research
        )
    if reading.reading == "open":
        return (
            f" Its mapped hours have it open when the rider arrives: "
            f"{reading.reason}. Mapped, not verified -- a crowd-sourced time is a lead." + research
        )
    return (
        f" Its mapped hours say it is shut when the rider arrives: "
        f"{reading.reason}. Mapped, not verified: the value may be wrong, and it is a lead "
        "to settle rather than a closure established." + research
    )


def _research_ids(source_ids: Sequence[str], discovered: Discovered) -> list[str]:
    """The stop's sources that are not a discovery pass's own register."""
    mapped = {i for ids in discovered.source_ids.values() for i in ids}
    return [i for i in source_ids if i not in mapped]


def _shut_issue(
    name: str | None, place: Place, reading: hours_reader.Verdict, document: str = ""
) -> Issue:
    """One finding per stop whose place the run's own data says is shut then."""
    return Issue(
        code="stop_place_mapped_shut_on_arrival",
        severity="warning",
        message=(
            f"{name or place.name or 'A stop'} is mapped "
            f"{place.tags.get('opening_hours')!r} and that says it is shut when the rider "
            f"arrives: {reading.reason}. The value is crowd-sourced and may be wrong, so "
            "this is a lead to settle rather than an established closure -- but the run "
            "holds it, and a plan that contradicts its own data without saying so is the "
            "fault this reports."
        ),
        detail={
            "name": name or place.name,
            "at_km": round(place.at_km, 3),
            "opening_hours": place.tags.get("opening_hours"),
            "checked_at": reading.checked_at,
            "rule": reading.rule,
            "document": document or None,
        },
    )


def _hours_issues(matches: Sequence[StopMatch]) -> list[Issue]:
    """The same finding for a rule-placed stop that took a place mapped shut.

    The weight already ordered an open candidate ahead of this one, so a match
    reaching here is one where every candidate in reach was shut, or the only
    one was. That is exactly the case a reader has to be told about.
    """
    return [
        _shut_issue(match.place.name, match.place, match.hours)
        for match in matches
        if match.place is not None and match.hours is not None and match.hours.shut
    ]
