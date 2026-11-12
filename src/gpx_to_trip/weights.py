"""What a candidate place is worth to a stop: its tag weights and its research.

Read by stop placement (``stops``), the density rule's per-bin weights and
research, which is why it is its own module rather than part of either.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Any

from .places import Place
from .route_table import DensityBin

# What a candidate's own tags are worth, as increments on a base of 1.0. Not a
# score of how good a place is, which nothing here could justify: each entry
# names a tag that was *retained* at discovery and says what its presence is
# worth, so a weight is always readable back as the tags that produced it.
#
# The case that asked for them: at km 10.54 of the slice-4 route a shelter and
# a picnic site sat at the same kilometre, and 7.8 metres of reach cost chose
# between them. In rain the shelter is far the better stop, the discrimination
# was available in the tags KEPT_TAGS already retains, and match time was
# exactly where it did not happen.
#
# The *presence* of ``opening_hours`` is deliberately worth nothing. L-08
# measured it across two runs: both values had to be verified anyway and both
# were misleading, so a place carrying one is not a better stop for carrying
# it. A crowd-sourced statement of what a place *is* ages well; one of when it
# is *open* does not.
#
# What a mapped value *says* is a different question, and ``shut_on_arrival``
# is the answer to it: the one component below that subtracts. A value this run
# already holds, read against the hour the day arrives and saying the place is
# shut then, orders that candidate behind an open one -- and no further, since
# the value is a lead and the reading is of a syntax read in part (D-40).
CANDIDATE_WEIGHTS: dict[str, float] = {
    # A roof is the one quality that changes what a stop is for in bad
    # weather. ``amenity=shelter`` is the place itself; ``shelter`` and
    # ``covered`` are what separate a roofed bus stop from a bare pole.
    "roofed": 0.5,
    # Somewhere to sit, where the tags say so rather than the category
    # implying it.
    "seating": 0.25,
    # Restores what A-15's named-first precedence was written to protect, as a
    # weight a cost can outweigh rather than an order no cost can (D-31): an
    # unnamed bench is not somewhere a rider can be told to meet.
    "named": 0.5,
    # A candidate with a record of its own, from tags D-27 already names as
    # needing no research to use.
    "documented": 0.25,
    # The tag that paid, measured: a website let a worker fetch the operator
    # directly instead of searching for them (L-08).
    "contactable": 0.25,
    # The one component that does not come from a tag: a worker settled
    # something about this place against a source it cited. Worth more than
    # ``documented``, which is a tag saying a record exists somewhere, because
    # this is a record the run has read. It orders candidates inside the budget
    # and buys no reach, for the reason the tag weights buy none (D-32); what
    # the figure should be is docs/plan/slice-8.md's question, like every other
    # weight here.
    "researched": 0.5,
    # The only component that subtracts, and the only one read against a
    # moment rather than off the place alone: the hours the run already holds
    # say this place is shut when the day reaches it. Half, not a veto: the
    # value is crowd-sourced and often wrong -- the slice-6 run met an
    # ``Apr-Oct`` that was wrong about November -- so it orders the candidate
    # behind an open one inside the same budget and takes nothing else away.
    # An absent or unreadable value is unknown and carries no component at
    # all, which is how it stays distinct from a mapped closure (D-04).
    "shut_on_arrival": -0.5,
}


def candidate_weight(place: Place, researched: bool = False, shut: bool = False) -> CandidateWeight:
    """What ``place``'s tags are worth, and which of them said so.

    ``researched`` is what the run's own research established about this place,
    which no tag can say. ``shut`` is what the place's own mapped hours say
    about the moment the day reaches it, which no tag says on its own either.
    Both are the caller's to decide, because the weight is computed in a module
    that knows nothing about worker results and nothing about when a day
    arrives anywhere (D-32, D-40).
    """
    components: list[str] = []
    tags = place.tags
    if tags.get("amenity") == "shelter" or "yes" in (tags.get("shelter"), tags.get("covered")):
        components.append("roofed")
    if tags.get("bench") == "yes":
        components.append("seating")
    if place.name:
        components.append("named")
    if any(key in tags for key in ("heritage", "wikidata", "wikipedia")):
        components.append("documented")
    if "website" in tags:
        components.append("contactable")
    if researched:
        components.append("researched")
    if shut:
        components.append("shut_on_arrival")
    return CandidateWeight(
        value=1.0 + sum(CANDIDATE_WEIGHTS[name] for name in components),
        components=tuple(components),
    )


def is_researched(place: Place, researched: Collection[tuple[str, int]]) -> bool:
    """Whether the run's research settled something about ``place`` itself.

    The join is the OSM reference and nothing else, for the reason the merge
    joins on it (D-37): a name is the one field a worker can return folded or
    retyped, and a weight keyed on one would credit the wrong place.
    """
    return (place.osm_type, place.osm_id) in researched


def bin_candidate_weights(
    places: Sequence[Place],
    category: str,
    bins: Sequence[DensityBin],
    researched: Collection[tuple[str, int]] = (),
) -> dict[int, float]:
    """The mean candidate weight per bin, for the density rule's window score.

    Derived where an area is read rather than written into the bins table: that
    table is per track and shared by every run over it (D-23, D-27). A bin with
    no candidate of the category is absent rather than 1.0, so a caller cannot
    read a missing weight as an average one.

    ``researched`` is the OSM references the run's research settled something
    about. It is threaded here as well as into the match because one weight is
    used at both places a candidate is weighed, and a component that reached
    only one of them would leave the other quietly reading a different figure
    (D-32).
    """
    totals: dict[int, list[float]] = {}
    for place in places:
        if place.category != category:
            continue
        for index, bin_ in enumerate(bins):
            if bin_.from_km <= place.at_km < bin_.to_km:
                weighed = candidate_weight(place, is_researched(place, researched))
                totals.setdefault(index, []).append(weighed.value)
                break
    return {index: sum(values) / len(values) for index, values in totals.items()}


@dataclass(frozen=True)
class CandidateWeight:
    """One candidate's weight, with the tags that produced it.

    The components travel with the figure because a bare multiplier is a score
    the project cannot justify, while "roofed, named" is a statement a reader
    can check against the place's own tags.
    """

    value: float
    components: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {"value": round(self.value, 3), "components": list(self.components)}
