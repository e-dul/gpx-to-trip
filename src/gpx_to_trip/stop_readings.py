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
from gpx_to_trip.hours import hours_sentence
from gpx_to_trip.legs import km_at_riding_h, riding_h_at_km
from gpx_to_trip.models.stops import StopAlternative, StopSpan
from gpx_to_trip.place_rules import category_priority_rank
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
            bucket.setdefault(place.category, set()).add((place.osm_type, place.osm_id))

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
    at_time: Moment | None = None,
    researched: Collection[tuple[str, int]] = (),
    priority: Sequence[str] = (),
    local_facts: LocalFacts | None = None,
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
        reading = hours.read_place(candidate, at_time, local_facts)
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
                    f"{weight.value:.2f}." + hours_sentence(reading)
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
