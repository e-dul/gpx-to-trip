"""One riding day's span, and its stops resolved against discovered places.

Two concerns that share the day as their subject. The span turns a track and a
pair of boundaries into the distance, the climbing and the one-kilometre legs a
budget is built from; the matching rewrites a rule-placed stop as a named place
or as a recorded negative result. Both are pure: the command line reads the
arguments and the files, and this module does the arithmetic and the prose.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import places
from .geo import (
    DEFAULT_ASCENT_THRESHOLD_M,
    elevation_profile,
    elevation_stats,
    path_length_m,
)
from .gpx_io import GpxError, load_track, slice_points
from .models import NearestCandidate, StopSearch
from .places import ALONG_ROUTE_COST_WEIGHT, CATEGORIES, OFFSET_COST_WEIGHT
from .result import Issue
from .schedule import (
    DEFAULT_ASCENT_PENALTY_H_PER_1000M,
    DEFAULT_FLAT_SPEED_KMH,
    Leg,
    SpeedModel,
    criterion_sentence,
    riding_h_at_km,
)

__all__ = [
    "DaySpan",
    "Discovered",
    "apply_match",
    "day_legs",
    "discovered_places",
    "legs_from_points",
    "match_issues",
    "span_findings",
    "stop_search",
    "track_span",
    "unmatched_note",
]


@dataclass(frozen=True)
class DaySpan:
    """The distance and ascent for one day, however they were obtained."""

    distance_km: float
    ascent_m: float | None
    # Present only when the figures came from a track, so a reader can see
    # which part of which file produced them.
    source: dict[str, Any] | None = None
    findings: list[Issue] = field(default_factory=list)
    # How the day's climbing is distributed along it, at the resolution the
    # track allows. The rest rule needs this to find the final hour; a span
    # given as bare figures has one leg and no distribution to read.
    legs: list[Leg] = field(default_factory=list)


def track_span(
    gpx: str,
    from_km: float | None,
    to_km: float | None,
    ascent_threshold_m: float,
) -> DaySpan:
    """Measure the span of ``gpx`` between ``from_km`` and ``to_km``."""
    track = load_track(gpx)
    total_km = path_length_m(track.points) / 1000.0

    start_km = 0.0 if from_km is None else from_km
    end_km = total_km if to_km is None else to_km
    if start_km < 0:
        raise ValueError("--from-km must not be negative.")
    if end_km <= start_km:
        raise ValueError(f"--to-km ({end_km}) must be greater than --from-km ({start_km}).")
    if start_km >= total_km:
        raise ValueError(
            f"--from-km ({start_km}) is at or past the track length of {total_km:.4f} km."
        )
    if end_km > total_km:
        # Four decimals, not one: a limit rounded to 64.7, or even to 64.651,
        # reads as no smaller than the 64.651 it has just rejected, and the
        # caller is left to guess by how much they overshot.
        raise ValueError(f"--to-km ({end_km}) is past the track length of {total_km:.4f} km.")

    points = slice_points(track.points, start_km * 1000.0, end_km * 1000.0)
    elevation = elevation_stats(points, threshold_m=ascent_threshold_m)

    # An absent elevation is unknown, not zero (D-04): a day budget built on a
    # zero ascent would understate a climb rather than admit it is unmeasured.
    ascent_known = elevation.coverage > 0.0

    return DaySpan(
        distance_km=path_length_m(points) / 1000.0,
        ascent_m=elevation.ascent_m if ascent_known else None,
        source={
            "gpx": track.source_path,
            "requested_from_km": start_km,
            "requested_to_km": end_km,
            "track_length_km": total_km,
            "point_count": len(points),
            "elevation_coverage": elevation.coverage,
            "ascent_threshold_m": elevation.threshold_m,
            "note": (
                "The span snaps to the nearest recorded track points, so its distance "
                "differs slightly from the requested boundaries."
            ),
        },
        findings=span_findings(elevation.coverage),
        legs=legs_from_points(points, start_km, ascent_threshold_m),
    )


def legs_from_points(
    points: Sequence[Any], start_km: float, ascent_threshold_m: float
) -> list[Leg]:
    """Split a span into one-kilometre legs carrying their own climbing.

    The profile is reused rather than recomputed per leg: its bins already
    carry the threshold reference across their boundaries, so the legs sum to
    the span's ascent instead of disagreeing with it.

    Positions are absolute along the whole track, because a stop placed in a
    plan is read against the track and not against the day.
    """
    profile = elevation_profile(points, bin_km=1.0, threshold_m=ascent_threshold_m)
    if profile is None:
        # No elevation anywhere in the span. One leg with unknown climbing says
        # exactly that; a kilometre-by-kilometre list of unknowns would not.
        return [
            Leg(from_km=start_km, to_km=start_km + path_length_m(points) / 1000.0, ascent_m=None)
        ]
    return [
        Leg(
            from_km=start_km + bin_.from_km,
            to_km=start_km + bin_.to_km,
            ascent_m=bin_.ascent_m,
        )
        for bin_ in profile.bins
    ]


def span_findings(elevation_coverage: float) -> list[Issue]:
    """Report elevation gaps that make the derived ascent incomplete.

    These use the same codes as ``inspect-route`` so that a caller reading the
    issue list needs only one vocabulary.
    """
    if elevation_coverage == 0.0:
        return [
            Issue(
                code="no_elevation",
                severity="warning",
                message=(
                    "No point in this span carries elevation. The ascent is unknown, so the "
                    "riding time excludes any climbing penalty and is optimistic."
                ),
            )
        ]
    if elevation_coverage < 1.0:
        return [
            Issue(
                code="partial_elevation",
                severity="warning",
                message=(
                    f"Only {elevation_coverage:.1%} of points in this span carry elevation, "
                    "so the ascent and the riding time are understated."
                ),
                detail={"coverage": elevation_coverage},
            )
        ]
    return []


@dataclass(frozen=True)
class Discovered:
    """The places a run found, with the radius each category was searched at."""

    places: list[places.Place]
    radius_m: dict[str, float]
    source_ids: dict[str, list[str]]


def discovered_places(path: Path) -> Discovered:
    """Read a ``places.json`` artifact back into places, radii and source ids.

    A matched stop's ``source_ids`` name every source of its category rather
    than the one chunk the place came from: a place carries no chunk index, and
    naming the category's whole discovery pass is accurate where guessing a
    chunk would not be. The ids come from the ``sources.json`` written beside
    the places, so a source this run never recorded is never claimed.
    """
    document = json.loads(path.read_text(encoding="utf-8"))
    found = [
        places.Place(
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
    radius = {
        name: detail["radius_m"]
        for name, detail in (document.get("categories") or {}).items()
        if detail.get("radius_m") is not None
    }

    ids: dict[str, list[str]] = {}
    sources_path = path.parent / "sources.json"
    try:
        recorded = json.loads(sources_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        recorded = []
    for source in recorded:
        identifier = source.get("id", "")
        for name in radius:
            if identifier.startswith(f"osm-{name}-"):
                ids.setdefault(name, []).append(identifier)
    return Discovered(places=found, radius_m=radius, source_ids=ids)


def day_legs(data: Mapping[str, Any]) -> tuple[list[Leg], list[float]]:
    """The day's legs and their riding times, for repositioning a matched stop.

    Rebuilt from the span the day recorded -- its track, its boundaries and its
    ascent threshold -- rather than from arguments passed again here: the
    figures that placed the stops are the figures that must move them, and a
    second set could disagree with the first. A day given bare figures has no
    span to rebuild from and keeps the hour marks it was placed on.
    """
    span = data.get("span") or {}
    if not span.get("gpx"):
        return [], []
    try:
        rebuilt = track_span(
            gpx=span["gpx"],
            from_km=span.get("requested_from_km"),
            to_km=span.get("requested_to_km"),
            ascent_threshold_m=span.get("ascent_threshold_m", DEFAULT_ASCENT_THRESHOLD_M),
        )
    except (GpxError, OSError, ValueError):
        # The track has moved or become unreadable since the day was built.
        # A stop then keeps the hour mark the rule gave it, which is stated in
        # the artifact rather than silently corrected.
        return [], []

    assumptions = data.get("assumptions") or {}
    model = SpeedModel(
        flat_speed_kmh=assumptions.get("flat_speed_kmh", DEFAULT_FLAT_SPEED_KMH),
        ascent_penalty_h_per_1000m=assumptions.get(
            "ascent_penalty_h_per_1000m", DEFAULT_ASCENT_PENALTY_H_PER_1000M
        ),
    )
    return rebuilt.legs, [
        model.riding_time_h(leg.distance_km, leg.ascent_m) for leg in rebuilt.legs
    ]


def apply_match(
    stop: dict[str, Any],
    match: places.StopMatch,
    discovered: Discovered,
    reach_budget_m: float,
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
        search = stop_search(match, discovered, reach_budget_m)
        stop["search"] = search.model_dump(mode="json")
        # The note is rewritten, not left alone. The stop rule wrote "nothing
        # has been looked up here", which was true when it was placed and is
        # false now: something was looked for and the answer was negative. A
        # stop carrying both would contradict its own search block, in the one
        # field a reader sees first.
        stop["notes"] = placed + unmatched_note(match, search, reach_budget_m)
        return

    moved_from = match.stop.at_km
    category = CATEGORIES[place.category]
    identifying = places.identifying_tags(place, category)
    stop["derived"] = False
    stop["name"] = places.place_label(place, category)
    stop["at_km"] = place.at_km
    stop["source_ids"] = sorted(
        {*stop.get("source_ids", []), *discovered.source_ids.get(place.category, [])}
    )
    stop.pop("search", None)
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
    cost = places.reach_cost_m(place, moved_from)
    stop["notes"] = (
        placed + f"Found in the {place.category} search as {described or 'an untagged match'}, "
        f"{place.offset_m:.0f} m from the track, and taken for the break the stop rule "
        f"placed at km {moved_from:.2f} ({match.delta_km:+.2f} km along the route)."
        + (f" Tagged {qualities}." if qualities else "")
        + f" Reaching it costs {cost:.0f} m of equivalent riding against the "
        f"{reach_budget_m:.0f} m this stop may spend"
        + (
            f", weighted by {weight.value:.2f} for being {', '.join(weight.components)}"
            if weight is not None and weight.components
            else ", with no weight from its tags"
        )
        + ". Its duration is unchanged: matching establishes what the stop is, not how long "
        "it lasts."
        + (
            " Research in this run settled something about it, which is one component of "
            "that weight: it ordered this candidate ahead of others already in reach and "
            "bought it no reach of its own."
            if match.researched
            else ""
        )
        + " Mapped in OpenStreetMap, which is not verification that it exists, is "
        "open, or is reachable."
    )


def unmatched_note(
    match: places.StopMatch,
    search: StopSearch,
    reach_budget_m: float,
) -> str:
    """Prose for a stop that stayed a position, consistent with its search block.

    The figures live in the block; this says the same thing in the field a
    reader sees first, so the two cannot disagree.
    """
    if not search.categories:
        return (
            "Still a position. None of the categories admissible for a "
            f"{match.stop.kind} stop was searched in this run"
            + (f" ({', '.join(search.not_searched)})." if search.not_searched else ".")
            + " Nothing here has been established either way."
        )

    cheapest = min(
        (e.reach_cost_m for e in search.nearest if e.reach_cost_m is not None), default=None
    )
    opening = (
        f"Still a position: {', '.join(search.categories)} searched, nothing reachable for "
        f"the {reach_budget_m:.0f} m this stop may spend"
        + (f"; the cheapest candidate costs {cheapest:.0f} m." if cheapest is not None else ".")
    )
    parts = [opening]
    if match.taken_elsewhere is not None:
        parts.append(
            f"The nearest candidate in reach, "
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
    if search.not_searched:
        parts.append(
            f"Not searched in this run: {', '.join(search.not_searched)} — so this is a "
            "negative result for what was looked for, not for everything that could be."
        )
    return " ".join(parts)


def stop_search(
    match: places.StopMatch,
    discovered: Discovered,
    reach_budget_m: float,
) -> StopSearch:
    """The negative result for a stop that stayed a position.

    Not "nothing has been looked up here", which stops being true the moment a
    run searches: which categories were looked for, within what radius, and
    what the nearest candidate of each was.
    """
    searched = [name for name in match.categories if name in discovered.radius_m]
    return StopSearch(
        categories=searched,
        not_searched=[name for name in match.categories if name not in discovered.radius_m],
        reach_budget_m=reach_budget_m,
        along_route_cost_weight=ALONG_ROUTE_COST_WEIGHT,
        offset_cost_weight=OFFSET_COST_WEIGHT,
        radius_m={name: discovered.radius_m[name] for name in searched},
        nearest=[
            NearestCandidate(
                category=place.category,
                name=place.name,
                what=", ".join(
                    f"{key}={value}"
                    for key, value in places.identifying_tags(
                        place, CATEGORIES[place.category]
                    ).items()
                )
                or None,
                at_km=place.at_km,
                delta_km=round(place.at_km - match.stop.at_km, 3),
                offset_m=place.offset_m,
                reach_cost_m=round(places.reach_cost_m(place, match.stop.at_km), 1),
                source_id=f"osm-{place.osm_type}-{place.osm_id}",
            )
            for place in match.nearest
        ],
    )


def match_issues(matches: Sequence[places.StopMatch], reach_budget_m: float) -> list[Issue]:
    """One finding per stop that stayed a position, so the gap is on the wire.

    Informational, not a warning: a stretch can genuinely have nothing within
    reach, and a rule that treated that as a fault would be satisfied by
    naming a place nothing established.
    """
    issues: list[Issue] = []
    for match in matches:
        if match.place is not None:
            continue
        nearest = min(
            match.nearest,
            key=lambda place: places.reach_cost_m(place, match.stop.at_km),
            default=None,
        )
        issues.append(
            Issue(
                code="stop_has_no_place_in_reach",
                severity="info",
                message=(
                    f"The {match.stop.kind} stop at km {match.stop.at_km:.2f} stays a "
                    f"position: nothing in "
                    f"{', '.join(match.categories) or 'any target category'} was reachable "
                    f"for the {reach_budget_m:.0f} m this stop may spend."
                    + (
                        f" The cheapest is {nearest.name or 'an unnamed candidate'} at km "
                        f"{nearest.at_km:.2f}, costing "
                        f"{places.reach_cost_m(nearest, match.stop.at_km):.0f} m."
                        if nearest is not None
                        else ""
                    )
                ),
                detail={
                    "stop_index": match.stop.index,
                    "kind": match.stop.kind,
                    "at_km": round(match.stop.at_km, 3),
                    "categories": list(match.categories),
                    "reach_budget_m": reach_budget_m,
                    "cheapest_cost_m": (
                        round(places.reach_cost_m(nearest, match.stop.at_km), 1)
                        if nearest is not None
                        else None
                    ),
                },
            )
        )
    return issues
