"""A stop a decision placed: it keeps the place the decision named.

A researched visit or something the rider asked for is placed by the same
arithmetic as a derived stop, but its cost and weight are *reported* against the
budget, not used to choose: a worker can establish what no tag says, and a
weight that overruled that would make research worth less than a bench (D-40).

Nothing here touches the network.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from gpx_to_trip import hours
from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.hours import hours_sentence, shut_issue, stop_hours
from gpx_to_trip.legs import riding_h_at_km
from gpx_to_trip.local_facts import LocalFacts
from gpx_to_trip.models.stops import StopPlacement, StopWeight
from gpx_to_trip.reach import detour_min
from gpx_to_trip.stop_match import detour_issue
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Leg
from gpx_to_trip.utils.clock import Moment
from gpx_to_trip.weights import candidate_weight, is_researched, purpose_of

__all__ = [
    "DecidedStop",
    "decided_place",
    "place_decided",
]


# How far a decided stop's stated position may sit from the place it names
# before the move is reported. A hundred metres is the tolerance D-07 already
# uses for a position on a recorded track, not a difference of substance.
_DECIDED_POSITION_TOLERANCE_KM = 0.1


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


def place_decided(
    stop: dict[str, Any],
    discovered: Discovered,
    *,
    speed_kmh: float = DEFAULT_FLAT_SPEED_KMH,
    researched: Collection[tuple[str, int]] = (),
    legs: Sequence[Leg] = (),
    leg_times: Sequence[float] = (),
    document: str = "",
    at_time: Moment | None = None,
    priority: Sequence[str] = (),
    local_facts: LocalFacts | None = None,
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
    place = decided_place(stop, discovered)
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
    reading = hours.read_place(place, at_time, local_facts)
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
        hours=stop_hours(place, reading),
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
        + hours_sentence(reading, _research_ids(stop["source_ids"], discovered))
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
        issues.append(shut_issue(stop.get("name"), place, reading, document=document))
    if stated_km is not None and abs(stated_km - place.at_km) > _DECIDED_POSITION_TOLERANCE_KM:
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


def decided_place(stop: Mapping[str, Any], discovered: Discovered) -> Place | None:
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
    for place in discovered.named:
        if (place.osm_type, place.osm_id) in references:
            return place
    return None


def _research_ids(source_ids: Sequence[str], discovered: Discovered) -> list[str]:
    """The stop's sources that are not a discovery pass's own register."""
    mapped = {i for ids in discovered.source_ids.values() for i in ids}
    return [i for i in source_ids if i not in mapped]
