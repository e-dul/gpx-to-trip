"""What could serve a stop better, read and never applied (D-65).

``break_reading`` finds where a rule-placed break could move within reach of its
mark, and ``purpose_reading`` what serves a rider's stop's purpose near the
place they named. Neither changes a stop: the agent may ``move`` or settle on
what they list.

Nothing here touches the network.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from gpx_to_trip import hours, survey
from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.constants.stops import AREA_OPTIONS
from gpx_to_trip.legs import km_at_riding_h
from gpx_to_trip.models.stops import StopAlternative, StopSpan
from gpx_to_trip.place_rules import category_priority_rank, sources_of
from gpx_to_trip.types.local_facts import LocalFacts
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.route import Leg
from gpx_to_trip.utils.clock import Moment
from gpx_to_trip.weights import candidate_weight, is_researched, purpose_of

__all__ = [
    "break_reading",
    "purpose_reading",
]


def _ordered_categories(categories: Sequence[str], priority: Sequence[str]) -> list[str]:
    """``categories`` with the rider's prioritised ones first, the order kept otherwise (D-53)."""
    return sorted(categories, key=lambda category: category_priority_rank(category, priority))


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
            bucket.setdefault(place.category, set()).add(place.osm_key)

    def counts(km: int) -> dict[str, int]:
        found = bins.get(km, {})
        return {c: len(found[c]) for c in ordered if found.get(c)}

    def score(km: int) -> tuple[int, int]:
        found = bins.get(km, {})
        return (
            sum(
                len(found.get(c, ()))
                for c in categories
                if category_priority_rank(c, priority) == 0
            ),
            sum(len(v) for v in found.values()),
        )

    here_km = int(float(at_km))
    best = max(
        sorted(bins, key=lambda km: abs(km + 0.5 - float(at_km))),
        key=score,
        default=None,
    )
    if best is None or score(best) <= score(here_km):
        return None
    middle = min(best + 0.5, legs[-1].to_km)
    better = counts(best)
    present = list(better)
    sources = sorted({i for name in present for i in discovered.source_ids.get(name, [])})
    return StopAlternative(
        name=f"{kind.capitalize()} break, km {best}-{best + 1}",
        kind=kind,
        minutes=stop.get("minutes") or 0.0,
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
    ).model_dump(mode="json", exclude_none=True)


def purpose_reading(
    stop: Mapping[str, Any],
    place: Place | None,
    discovered: Discovered,
    categories: Sequence[str],
    window: tuple[float, float] | None,
    at_time: Moment | None = None,
    researched: Collection[tuple[str, int]] = (),
    priority: Sequence[str] = (),
    local_facts: LocalFacts | None = None,
) -> list[dict[str, Any]] | None:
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
    stop, its time the stop's own (``StopAlternative``). None where the named
    place already serves the kind, or the kind targets nothing. An unnamed
    place is never offered (D-94).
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
            found.setdefault(candidate.osm_key, candidate)
    weighed = []
    # An unnamed place is offered to no one: it is no research candidate
    # either (D-94), and an unnamed boundary stone offered for a rest at a
    # pass asked the rider about nothing they could pick.
    for candidate in (c for c in found.values() if c.name):
        reading = hours.read_place(candidate, at_time, local_facts)
        weight = candidate_weight(
            candidate,
            is_researched(candidate, researched),
            reading.shut,
            purpose=purpose_of(kind),
            priority=priority,
        )
        rank = ordered.index(candidate.category)
        weighed.append((candidate, weight, rank))
    weighed.sort(key=lambda item: (item[2], -item[1].value, item[0].offset_m))
    serving = []
    for candidate, _, _ in weighed[:AREA_OPTIONS]:
        serving.append(
            StopAlternative(
                name=survey.place_label(candidate, CATEGORIES[candidate.category]),
                kind=kind,
                minutes=stop.get("minutes") or 0.0,
                at_km=round(candidate.at_km, 3),
                source_ids=sources_of(candidate, discovered.source_ids),
            ).model_dump(mode="json", exclude_none=True)
        )
    return serving
