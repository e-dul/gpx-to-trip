"""What a candidate place is worth to a stop: what it is for the stop's purpose,
its tags, its research, and the rider's stated priorities.

Read by stop placement (``stops``) and research, which is why it is its own
module rather than part of either. The weight is per purpose (D-87): a viaduct
is worth stopping at for a break and nothing for a meal, a restaurant the
reverse. The figures are A-19's, fitted against the rider corrections A-19
lists and nothing else.

``candidate_weight`` returns the figure with the components that produced it,
because a bare multiplier would be a score the project cannot justify. A weight
orders candidates; admissibility stays on the detour (D-86). ``researched`` is
the one component that is not a tag, so the caller supplies it as a collection
of OSM references with ``is_researched`` as the membership test;
``research_merge.researched`` reads them out of a merged-candidates document, a
candidate counting where a worker's finding about it cites a source, and
``adjust-variant`` reads the run's newest (D-60).
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Any

from gpx_to_trip.places import Place, attraction_class, interest_names, minor_kind

# What a candidate's own tags are worth, as increments on a base of 1.0. Not a
# score of how good a place is, which nothing here could justify: each entry
# names a tag that was *retained* at discovery and says what its presence is
# worth, so a weight is always readable back as the tags that produced it.
#
# The case that asked for them: at km 10.54 of route 1 a shelter and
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
    # Restores what A-15's named-first precedence was written to protect: an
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
    # this is a record the run has read. It orders candidates inside a stop's
    # window and widens nothing (D-87, D-86).
    "researched": 0.5,
    # The rider's interest: a place of a category, a class or a minor kind they
    # prioritised, or a place they named for research, is worth more to any of
    # their stops (D-87, revisiting D-65's choice to keep the priority out of
    # the weight).
    "priority": 0.5,
    # A category the stop itself asked for: a break rhythm's ``prefer`` ("joined
    # with resupply or viewpoint"), or supplies for a break that is also the
    # resupply (D-85). Worth more than the priority, being this stop's words.
    "preferred": 0.75,
    # The only component that subtracts, and the only one read against a
    # moment rather than off the place alone: the hours the run already holds
    # say this place is shut when the day reaches it. Half, not a veto: the
    # value is crowd-sourced and often wrong -- a run on route 1 met an
    # ``Apr-Oct`` that was wrong about November -- so it orders the candidate
    # behind an open one inside the same window and takes nothing else away.
    # An absent or unreadable value is unknown and carries no component at
    # all, which is how it stays distinct from a mapped closure (D-04).
    "shut_on_arrival": -0.5,
}


# What a place *is* worth to each purpose (A-19). Each class is read off the
# place's category and tags (``place_class``) and is named as a request names
# an interest (D-53); a class a purpose does not list is worth nothing to it. A
# break is comfort and value: a view or a historic place is worth more than a
# roof, which the rider chose twice over (the Srebrna Góra viaduct over a
# shelter, Pieszyce palace over a roofed bus stop), and a viewpoint is worth what
# a historic place is, the rider's interest breaking the tie. A meal is what a
# place serves -- a restaurant, not a supermarket, for "a proper lunch". A
# resupply is what a place sells. A visit is what there is to see; a museum is
# worth a visit and nothing to a break, a door seen from outside. A ``glance``,
# a minor kind, is in the pass only where the rider asked for it and is worth a
# short stop, below a historic place.
KIND_WEIGHTS: dict[str, dict[str, float]] = {
    "rest": {
        "viewpoint": 1.0,
        "historic": 1.0,
        "attraction": 0.75,
        "glance": 0.5,
        "eats": 0.25,
    },
    "visit": {
        "viewpoint": 1.0,
        "historic": 1.0,
        "museum": 1.0,
        "attraction": 0.75,
        "glance": 0.5,
    },
    "meal": {"eats": 1.0},
    "resupply": {"sells": 1.0, "eats": 0.5},
}

# The purpose a stop's kind is weighed for. A rider's ``other`` stop is a break.
_PURPOSE_OF_KIND = {
    "rest": "rest",
    "meal": "meal",
    "food": "meal",
    "resupply": "resupply",
    "water": "resupply",
    "attraction": "visit",
}


def purpose_of(kind: str) -> str:
    """The purpose a stop of ``kind`` is weighed for (A-19)."""
    return _PURPOSE_OF_KIND.get(kind, "rest")


def place_class(place: Place) -> str | None:
    """What a place is, in the terms ``KIND_WEIGHTS`` prices.

    A minor kind is a ``glance``; the rest of an attraction is a ``viewpoint``,
    ``historic``, ``museum`` or plain ``attraction`` (``places.attraction_class``).
    """
    if minor_kind(place.tags) is not None:
        return "glance"
    if place.category == "attraction":
        return attraction_class(place.tags)
    if place.category == "food":
        return "eats"
    if place.category == "supplies":
        return "sells"
    return None


def candidate_weight(
    place: Place,
    researched: bool = False,
    shut: bool = False,
    *,
    purpose: str = "rest",
    priority: Collection[str] = (),
    prefer: Collection[str] = (),
) -> CandidateWeight:
    """What ``place`` is worth to a stop of ``purpose``, and which terms said so.

    The kind term is what the place is for that purpose (``KIND_WEIGHTS``);
    comfort -- a roof, a seat -- counts for a break alone. ``priority`` is the
    rider's interest, read as the ranking reads it (``places.interest_names``):
    the request's ``interest_categories``, and the references of the places the
    rider picked for research (D-67). ``prefer`` is what this stop asked for; a
    stop with a ``prefer`` takes no ``priority``. A break preferring supplies prices a shop as a resupply does. ``researched`` is what the run's own research
    established about this place, which no tag can say. ``shut`` is what the
    place's own mapped hours say about the moment the day reaches it. All are
    the caller's to decide, because the weight is computed in a module that
    knows nothing about worker results, requests or when a day arrives
    anywhere (D-87, D-40, A-19).
    """
    components: list[str] = []
    tags = place.tags
    kind = place_class(place)
    kind_table = KIND_WEIGHTS.get(purpose, {})
    # A break that asked for a shop prices a shop as a resupply does: "snack
    # breaks at shops" lost to an unnamed palace 930 m off the track, a shop
    # being worth nothing to a break (A-19).
    if purpose == "rest" and kind == "sells" and "supplies" in prefer:
        kind_table = {**kind_table, "sells": KIND_WEIGHTS["resupply"]["sells"]}
    if kind is not None and kind in kind_table:
        components.append(kind)
    if purpose == "rest":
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
    # A stop's own prefer replaces the rider's trip-wide priority rather than
    # adding to it: the stop's words say what this stop is for, and the two
    # together lifted a sight twice over a shop the stop asked for.
    ref = f"{place.osm_type}/{place.osm_id}"
    if interest_names(place.category, tags, ref) & set(priority) and not prefer:
        components.append("priority")
    if place.category in prefer:
        components.append("preferred")
    if shut:
        components.append("shut_on_arrival")
    return CandidateWeight(
        value=1.0
        + sum(
            kind_table[name]
            if name in kind_table and name not in CANDIDATE_WEIGHTS
            else CANDIDATE_WEIGHTS[name]
            for name in components
        ),
        components=tuple(components),
    )


def is_researched(place: Place, researched: Collection[tuple[str, int]]) -> bool:
    """Whether the run's research settled something about ``place`` itself.

    The join is the OSM reference and nothing else, for the reason the merge
    joins on it (D-37): a name is the one field a worker can return folded or
    retyped, and a weight keyed on one would credit the wrong place.
    """
    return (place.osm_type, place.osm_id) in researched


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
