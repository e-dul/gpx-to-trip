"""§3.1's match: one request line's reading against one discovery pass (D-55).

`resolve_one` takes the agent's reading of a line -- the name, the kilometre
the rider gave, the category -- and the pass's places. Equality once folded,
against the label or an alternative-name tag, settles a match inside the
line's window (`stop_window_km`, D-86); anything that needs judgement comes
back unresolved with the options it considered, ordered and capped, because
procedure §3.1 leaves a doubtful match to the rider.

The rest of the family reads the lines, checks the candidates and carries the
decisions; this module is the match rule alone. Pure: nothing here touches the network
or the filesystem.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

from gpx_to_trip.constants.pacing import AREA_STRETCH_H, DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.places import LABEL_CATEGORIES, SETTLEMENT_RADIUS_M
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stop_candidates import (
    ConsideredPlace,
    NameTag,
    PlaceResolution,
    PositionResolution,
    StopReading,
    StopResolution,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import StopSpan
from gpx_to_trip.place_rules import priority_rank
from gpx_to_trip.settlements import addressed_in, distance_m, label_point, majority_town
from gpx_to_trip.types.places import Place
from gpx_to_trip.utils.geo import Point, haversine_m
from gpx_to_trip.utils.text import fold

__all__ = ["place_names", "resolve_one", "stop_window_km"]

# The alternative-name tags a match is compared with, in the order they are
# tried after discovery's own label. `survey._KEPT_TAGS` retains all three.
_NAME_TAGS: tuple[NameTag, ...] = ("alt_name", "official_name", "short_name")

# How many options an unresolved line carries; the total is reported beside
# them, and what was cut is counted by stretch in the reason. The first figure
# was 5; a recorded run cut twenty of 26 matches, so it grew as a compromise against the
# document's size (owner, 2026-11-14).
_MAX_ALTERNATIVES = 10

# Where the line gives no kilometre the options are ordered by their offset
# from the track, which says less about which one is meant than a kilometre
# does, so fewer are listed and the stretch counts carry the rest.
_MAX_ALTERNATIVES_WITHOUT_KM = 5

# The width of a stretch the options left out are counted by.
_LEFT_OUT_STRETCH_KM = 10.0

# How many of those stretches a reason names, the fullest; the rest are totalled.
_LEFT_OUT_NAMED = 3

# A word shorter than this is a preposition or an initial, and sharing one is
# not a partial match (*w*, *na*, *St*).
_MIN_WORD_CHARS = 3


def _words(folded: str) -> set[str]:
    return {word for word in re.findall(r"[^\W_]+", folded) if len(word) >= _MIN_WORD_CHARS}


def place_names(place: Place) -> Iterable[tuple[NameTag, str]]:
    """Every name the place answers to, folded, with the tag it came from."""
    if place.name:
        yield "name", fold(place.name)
    for tag in _NAME_TAGS:
        # OpenStreetMap separates several values of one key with a semicolon.
        for value in (place.tags.get(tag) or "").split(";"):
            if value.strip():
                yield tag, fold(value)


def _key(place: Place) -> tuple[str, int]:
    return place.osm_key


def _considered(place: Place, at_km: float | None, rejected_because: str) -> ConsideredPlace:
    return ConsideredPlace(
        osm_type=place.osm_type,
        osm_id=place.osm_id,
        category=place.category,
        name=place.name,
        at_km=round(place.at_km, 3),
        offset_m=round(place.offset_m, 1),
        distance_from_implied_km=None if at_km is None else round(abs(place.at_km - at_km), 3),
        rejected_because=rejected_because,
    )


@dataclass(frozen=True)
class _Options:
    """The options as offered, and what the list says about the ones it left out."""

    listed: list[ConsideredPlace]
    # Every option that qualified, listed or not.
    total: int
    # The named options past the cut, by stretch, as a sentence for a reason.
    left_out: str = ""
    # The unnamed options counted rather than listed; None where none was.
    unnamed: int | None = None

    @property
    def unnamed_sentence(self) -> str:
        return f" {self.unnamed} unnamed are counted, not listed." if self.unnamed else ""


def _ordered(
    options: Sequence[tuple[Place, str]],
    at_km: float | None,
    priority: Sequence[str],
    *,
    by_offset: bool = False,
) -> _Options:
    """The options as offered, by one rule for every list (D-55).

    Where a kilometre orders them -- the rider's -- nearest it first. Where
    none does -- no kilometre given, or the places in a town (``by_offset``)
    -- the categories the rider prioritised (D-53), then nearest the track,
    and only the named ones are listed: an unnamed place gives a rider nothing
    to choose by, so it is counted. Ties go along the route, then by name.
    ``at_km`` is still what each option's distance is measured from.

    ``interest_categories`` only orders. Nothing here turns an option into a
    match. The options left out past the cut are counted by stretch of the
    route, so a cluster past it is visible without the places file.
    """
    unique: dict[tuple[str, int, str], tuple[Place, str]] = {}
    for place, why in options:
        unique.setdefault(place.key, (place, why))
    by_offset = by_offset or at_km is None
    ordered = sorted(
        unique.values(),
        key=lambda item: (
            0.0 if by_offset or at_km is None else abs(item[0].at_km - at_km),
            priority_rank(item[0].category, priority, item[0].tags),
            item[0].offset_m if by_offset else 0.0,
            item[0].at_km,
            item[0].name or "",
        ),
    )
    unnamed = None
    if by_offset:
        named = [item for item in ordered if item[0].name]
        unnamed = (len(ordered) - len(named)) or None
        listable = named
    else:
        listable = ordered
    cap = _MAX_ALTERNATIVES if at_km is not None else _MAX_ALTERNATIVES_WITHOUT_KM
    return _Options(
        listed=[_considered(p, at_km, why) for p, why in listable[:cap]],
        total=len(ordered),
        left_out=_left_out([p for p, _ in listable[cap:]]),
        unnamed=unnamed,
    )


def _left_out(places: Sequence[Place]) -> str:
    """The options past the cut, counted per stretch of the route.

    The fullest stretches are named, in route order, and the rest totalled, so
    the sentence does not grow with the track past a reason's length.
    """
    if not places:
        return ""
    counts: dict[int, int] = {}
    for place in places:
        stretch = int(place.at_km // _LEFT_OUT_STRETCH_KM)
        counts[stretch] = counts.get(stretch, 0) + 1
    fullest = sorted(counts, key=lambda index: (-counts[index], index))[:_LEFT_OUT_NAMED]
    width = _LEFT_OUT_STRETCH_KM
    named = [
        f"km {index * width:g}-{(index + 1) * width:g}: {counts[index]}"
        for index in sorted(fullest)
    ]
    elsewhere = len(places) - sum(counts[index] for index in fullest)
    if elsewhere:
        named.append(f"elsewhere: {elsewhere}")
    return f" {len(places)} more are not listed, by stretch: {', '.join(named)}."


def stop_window_km(request: TripRequest) -> float:
    """How far either side of a rider's kilometre a place still answers the line (D-86).

    The merge window, a quarter hour of riding (A-18, D-85), at the rider's
    ``avg_speed_kmh`` or the flat speed: no day exists yet to time it along.
    """
    return AREA_STRETCH_H * (request.rider.avg_speed_kmh or DEFAULT_FLAT_SPEED_KMH)


def _in_window(place: Place, at_km: float, window_km: float) -> bool:
    return abs(place.at_km - at_km) <= window_km + 1e-9


def _within_reach(places: Iterable[Place], at_km: float, window_km: float) -> list[Place]:
    return [p for p in places if _in_window(p, at_km, window_km)]


@dataclass(frozen=True)
class _Town:
    """The settlement a reading names, its stretch of the route, and its places."""

    name: str
    # Its ``place`` node, or the middle one of the places addressed in it.
    anchor: Place
    # The D-27 windows labelled with it; empty where it has none.
    spans: list[StopSpan]
    members: list[Place]
    # The pass, for a town known from addresses alone; empty where it has a node.
    addressed: Sequence[Place] = ()

    def holds(self, at_km: float) -> bool:
        """Whether a kilometre lies in the town as the route sees it: inside one
        of its windows, or within the settlement radius of its node where it has
        none. A town known from addresses holds what they label with it too."""
        if self.addressed and label_point(self.addressed, at_km) == [self.name]:
            return True
        if self.spans:
            return any(w.from_km <= at_km <= w.to_km for w in self.spans)
        return distance_m(self.anchor, at_km) <= SETTLEMENT_RADIUS_M

    def within(self, places: Sequence[Place]) -> list[Place]:
        """The services among ``places`` inside the town: in one of its windows,
        or within the settlement radius of its node where it has none."""
        services = [p for p in places if p.category not in LABEL_CATEGORIES]
        if self.spans:
            return [p for p in services if any(w.from_km <= p.at_km <= w.to_km for w in self.spans)]
        origin = Point(self.anchor.lat, self.anchor.lon)
        return [
            p for p in services if haversine_m(origin, Point(p.lat, p.lon)) <= SETTLEMENT_RADIUS_M
        ]

    def extent(self) -> str:
        if self.spans:
            return f"km {min(w.from_km for w in self.spans):g}-{max(w.to_km for w in self.spans):g}"
        what = "its addresses around" if self.addressed else "its node at"
        return f"within {SETTLEMENT_RADIUS_M:.0f} m of {what} km {self.anchor.at_km:.1f}"


def _town(
    reading: StopReading, places: Sequence[Place], windows: Sequence[StopSpan]
) -> _Town | UnresolvedResolution:
    """The settlement a reading names, and the places in it (D-83).

    The node is the ``place`` node answering the name, folded as every match is
    (D-55). Its places are those inside the D-27 windows labelled with it -- the
    town's extent as the route sees it -- or, where it has no window, those
    within the settlement radius of the node. Two nodes of the name are a
    judgement, as two places of one name are. With no node it is the town the
    places' addresses give, standing at the middle one of them.

    A node's town takes only the windows its node lies in: one labelled with it
    by address alone names the stretch and adds nothing to the town (D-83).
    """
    wanted = fold(reading.settlement or "")
    nodes = {
        _key(p): p
        for p in places
        if p.category in LABEL_CATEGORIES and any(name == wanted for _, name in place_names(p))
    }
    if not nodes and (found := addressed_in(places, wanted)):
        name = majority_town(p.contact["addr:city"] for p in found) or wanted
        spans = [w for w in windows if any(fold(n) == wanted for n in w.settlements or [])]
        town = _Town(name, found[len(found) // 2], spans, [], places)
        return replace(town, members=town.within(places))
    if not nodes:
        return UnresolvedResolution(
            reason=f"No settlement in the pass is called {reading.settlement!r}.",
            considered_total=0,
        )
    if len(nodes) > 1:
        options = _ordered(
            [(p, f"one of {len(nodes)} settlements with this name") for p in nodes.values()],
            reading.at_km,
            (),
        )
        return UnresolvedResolution(
            reason=(
                f"{len(nodes)} settlements in the pass are called {reading.settlement!r}; "
                "which one is meant is the agent's or the rider's call." + options.left_out
            ),
            considered=options.listed,
            considered_total=options.total,
        )
    (node,) = nodes.values()
    label = fold(node.name or "")
    spans = [
        w
        for w in windows
        if w.from_km <= node.at_km <= w.to_km
        and any(fold(name) == label for name in w.settlements or [])
    ]
    town = _Town(name=node.name or "", anchor=node, spans=spans, members=[])
    return replace(town, members=town.within(places))


def resolve_one(
    reading: StopReading,
    places: Sequence[Place],
    priority: Sequence[str],
    window_km: float,
    windows: Sequence[StopSpan] = (),
    aside: Sequence[Place] = (),
) -> StopResolution:
    """One reading against the pass.

    ``aside`` is what the pass set aside (D-84): a line naming one of those
    places by name asks for it, so it joins the places a name is matched
    against and never the options listed for a line that names no place.
    """
    at_km = reading.at_km
    where = ""
    if reading.settlement is not None:
        town = _town(reading, places, windows)
        if isinstance(town, UnresolvedResolution):
            return town
        places, aside = town.members, town.within(aside)
        where = f" in {town.name}"
        if reading.name is None:
            # The town itself, labelling a position: the kilometre the reading
            # gave where the town holds it, else the node's (D-83).
            # What of the reading's category is in it is listed, never chosen.
            if at_km is not None and not town.holds(at_km):
                return UnresolvedResolution(
                    reason=(
                        f"The line names {town.name} and km {at_km:g}, and km {at_km:g} is "
                        f"outside {town.name} as the route sees it ({town.extent()}): either "
                        "the town or the kilometre is not the one meant."
                    ),
                    considered_total=0,
                )
            position = at_km if at_km is not None else town.anchor.at_km
            in_town = [
                p for p in places if reading.category is None or p.category == reading.category
            ]
            options = _ordered(
                [(p, f"in {town.name}; which place answers it is not settled") for p in in_town],
                position,
                priority,
                by_offset=True,
            )
            return PositionResolution(
                at_km=round(position, 3),
                settlement=town.name,
                considered=options.listed,
                considered_unnamed=options.unnamed,
            )
    # A settlement labels the route and is no facility's match: a line naming
    # a town reads it into ``settlement``, above.
    pool = [
        p
        for p in places
        if p.category not in LABEL_CATEGORIES
        and (reading.category is None or p.category == reading.category)
    ]

    if reading.name is None:
        if at_km is None:
            return UnresolvedResolution(
                reason=(
                    "The line names no place and no kilometre. What it is -- a preference, "
                    "a constraint, a stop -- is the agent's to decide."
                ),
                considered_total=0,
            )
        nearby = _within_reach(pool, at_km, window_km) if reading.category else []
        options = _ordered(
            [
                (p, f"inside the window around km {at_km:g}; which place answers it is not settled")
                for p in nearby
            ],
            at_km,
            priority,
        )
        return PositionResolution(at_km=at_km, considered=options.listed)

    by_name = [
        *pool,
        *(p for p in aside if reading.category is None or p.category == reading.category),
    ]
    wanted = fold(reading.name)
    exact: dict[tuple[str, int], list[tuple[Place, NameTag]]] = {}
    for place in by_name:
        tag = next((tag for tag, name in place_names(place) if name == wanted), None)
        if tag is not None:
            exact.setdefault(_key(place), []).append((place, tag))

    # A kilometre the rider gave settles a name tie (D-55): the objects of the
    # name inside the window around it are the ones the single-match test sees.
    # Two or more there stay a judgement, offered with every object of the name.
    matched = exact
    in_reach_count: int | None = None
    if at_km is not None and len(exact) > 1:
        in_reach = {
            key: entries
            for key, entries in exact.items()
            if any(_in_window(p, at_km, window_km) for p, _ in entries)
        }
        in_reach_count = len(in_reach)
        if len(in_reach) == 1:
            matched = in_reach

    if len(matched) == 1:
        (entries,) = matched.values()
        if len(entries) > 1:
            categories = ", ".join(sorted(p.category for p, _ in entries))
            options = _ordered(
                [(p, "the same object under another category") for p, _ in entries],
                at_km,
                priority,
            )
            return UnresolvedResolution(
                reason=(
                    f"{reading.name!r} is one OpenStreetMap object found as {categories}; "
                    "the reading states no category, and which one the stop is for is the "
                    "agent's call." + options.left_out
                ),
                considered=options.listed,
                considered_total=options.total,
            )
        place, tag = entries[0]
        if at_km is None or _in_window(place, at_km, window_km):
            return PlaceResolution(
                osm_type=place.osm_type,
                osm_id=place.osm_id,
                category=place.category,
                name=place.name,
                at_km=round(place.at_km, 3),
                offset_m=round(place.offset_m, 1),
                matched_on=tag,
            )

    # Everything from here is a judgement: the options are offered, never matched.
    options: list[tuple[Place, str]] = []
    for entries in exact.values():
        for place, _ in entries:
            if at_km is not None and not _in_window(place, at_km, window_km):
                why = (
                    f"the name, but {abs(place.at_km - at_km):.1f} km from km {at_km:g}, "
                    f"outside the {window_km:.1f} km window either side"
                )
            else:
                why = f"one of {len(exact)} places with this name"
            options.append((place, why))
    words = _words(wanted)
    exact_keys = set(exact)
    for place in by_name:
        if _key(place) in exact_keys:
            continue
        if words and any(words & _words(name) for _, name in place_names(place)):
            options.append((place, "shares a word of the name, not the name"))
    if at_km is not None and reading.category is not None:
        for place in _within_reach(pool, at_km, window_km):
            if _key(place) not in exact_keys:
                options.append(
                    (place, f"inside the window around km {at_km:g}, under another name")
                )
    offered = _ordered(options, at_km, priority)

    category = f" as {reading.category}" if reading.category else ""
    if not exact and reading.category in LABEL_CATEGORIES:
        # A label names the route, not a place to stop, so it is never a match
        # (D-83): a recorded run read "Srebrna Góra" as a settlement-category
        # place, and the bare "no place is called" read as a failed match.
        reason = (
            f"No place{where or ' in the pass'} is called {reading.name!r}{category}: "
            f"{reading.category} labels the route and is no stop's match. A town the line "
            "names goes in the reading's settlement, which resolves to the town (D-83)."
        )
    elif not exact:
        reason = f"No place{where or ' in the pass'} is called {reading.name!r}{category}."
    elif len(exact) > 1:
        in_reach_note = (
            ""
            if in_reach_count is None
            else f", {in_reach_count} of them inside the window around km {at_km:g}"
        )
        reason = (
            f"{len(exact)} places{where or ' in the pass'} are called {reading.name!r}{category}"
            f"{in_reach_note}; which one is meant is the agent's or the rider's call."
        )
    else:
        ((place, _),) = next(iter(exact.values()))
        reason = (
            f"The one place called {reading.name!r}{category} is at km {place.at_km:.1f}, "
            f"beyond reach of km {at_km:g} the rider gave: either the kilometre or the name "
            "is not the one meant."
        )
    return UnresolvedResolution(
        reason=reason + offered.left_out + offered.unnamed_sentence,
        considered=offered.listed,
        considered_total=offered.total,
        considered_unnamed=offered.unnamed,
    )
