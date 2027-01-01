"""The rules over places: what is searched, set aside, prioritised and sheltered.

The category vocabulary is ``constants.places`` and the records
``types.places``. Here are the readings every module about places shares, and
``CategoryResult``, what the pass established about one category. ``survey``
finds and summarises places, ``weights`` says what a candidate is worth, and
``route_table`` builds the per-kilometre route table and the density rule.
Each depends on this module, and the one other edge among them is ``weights``
reading ``types.route.DensityBin``.

Nothing here touches the network or the filesystem. Query building and HTTP
live in ``overpass``; the artifacts are written by the ``cli_`` modules.

A failed category is ``None`` and an empty one ``[]``, because no answer and
nothing there are different facts (D-04). ``is_sheltered`` is the one tag
judgement made here, and it reads only tags that establish a roof.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.places import (
    ATTRACTION_CLASSES,
    CATEGORIES,
    CONTACT_TAG_PREFIXES,
    CONTACT_TAGS,
    FIRST_GROUP,
    FIRST_PASS,
    MINOR_KIND_NAMES,
    MINOR_KINDS,
    SHELTER_TAGS,
    VISIT_TOURISM,
)
from gpx_to_trip.models.base import place_ref
from gpx_to_trip.types.places import CategoryResult, Discovered, Place


def searched_categories(
    days: int | None, extra: Sequence[str], has_request: bool, first_group: bool = False
) -> list[str]:
    """The categories a pass searches, in vocabulary order (D-84).

    The first pass always; with a request, ``overnight`` unless the request is
    a single day -- where a day ends is read from it -- and the on-demand
    categories the request names in ``extra_categories``. Without a request,
    the first pass alone: discovery starts before §1 has one.

    ``first_group`` is the first group alone (``FIRST_GROUP``), ``overnight``
    in it until a request says the trip is a single day.
    """
    if first_group:
        return [n for n in CATEGORIES if n in FIRST_GROUP and (n != "overnight" or days != 1)]
    wanted = set(FIRST_PASS)
    if has_request:
        wanted.update(extra)
        if days != 1:
            wanted.add("overnight")
    return [name for name in CATEGORIES if name in wanted]


def _tag_values(tags: Mapping[str, str], key: str) -> set[str]:
    """The values of one tag, a ``;`` list split."""
    return {part.strip() for part in tags.get(key, "").split(";") if part.strip()}


def minor_kind(tags: Mapping[str, str]) -> str | None:
    """The name of the minor kind ``tags`` make a place, or None."""
    for kind, pairs in MINOR_KINDS.items():
        if any(value in _tag_values(tags, key) for key, value in pairs):
            return kind
    return None


def attraction_class(tags: Mapping[str, str]) -> str:
    """What an attraction is, in the classes a request and the weight name (A-19, D-53).

    ``historic`` is any ``historic`` tag; ``attraction`` is the rest.
    """
    if tags.get("tourism") == "viewpoint":
        return "viewpoint"
    if "historic" in tags:
        return "historic"
    if tags.get("tourism") in VISIT_TOURISM:
        return "museum"
    return "attraction"


def interest_names(
    categories: Collection[str] | str, tags: Mapping[str, str], ref: str | None = None
) -> frozenset[str]:
    """Every name a rider's interest may know a place by (D-53).

    Its categories, its class inside ``attraction`` and its minor kind: a
    rider who names ``historic`` means the castle, not the viewpoint beside it.
    ``ref`` is the place's own OSM reference (``node/1``), the name a place the
    rider picked for research is listed under beside the request's interests
    (D-67).
    """
    names = {categories} if isinstance(categories, str) else set(categories)
    if ref is not None:
        names.add(ref)
    if "attraction" in names:
        names.add(attraction_class(tags))
    kind = minor_kind(tags)
    if kind is not None:
        names.add(kind)
    return frozenset(names)


def set_aside(places: Sequence[Place], kept: Collection[str]) -> tuple[list[Place], list[Place]]:
    """``places`` split into those the pass keeps and those it sets aside (D-84)."""
    keep: list[Place] = []
    aside: list[Place] = []
    for place in places:
        (aside if set_aside_kind(place.tags, kept) else keep).append(place)
    return keep, aside


def set_aside_kind(tags: Mapping[str, str], kept: Collection[str]) -> str | None:
    """The minor kind a place is set aside as, by name, or None where it stays (D-84).

    ``kept`` are the kinds the request names; a place of any other minor kind
    is set aside.
    """
    kind = minor_kind(tags)
    return kind if kind is not None and kind not in kept else None


def contact_tags(tags: Mapping[str, Any]) -> dict[str, str]:
    """The address and contact tags of an OSM element's tags.

    One level under a prefix only: `addr:city:simc` and `addr:street:sym_ul`
    are the Polish register's codes, no search term.
    """
    return {
        key: str(value)
        for key, value in tags.items()
        if key in CONTACT_TAGS or (key.startswith(CONTACT_TAG_PREFIXES) and key.count(":") == 1)
    }


def category_priority_rank(category: str, priority: Sequence[str]) -> int:
    """0 for a category the rider prioritises in whole or in part, 1 for any other (D-53).

    For an ordering of categories, not of places (a break reading's bins, an
    area's options): ``attraction`` counts where the rider named it or a class
    or a minor kind inside it, so *historic places* still leads with
    attractions. A place is read by ``priority_rank``, which tells the castle
    from the viewpoint.
    """
    if category in priority:
        return 0
    inside = set(ATTRACTION_CLASSES) | set(MINOR_KIND_NAMES)
    return 0 if category == "attraction" and inside & set(priority) else 1


def priority_rank(
    categories: Collection[str] | str,
    priority: Sequence[str],
    tags: Mapping[str, str] | None = None,
    ref: str | None = None,
) -> int:
    """0 for a place the rider prioritises, 1 for any other (D-53).

    The one priority predicate every ordering reads -- ``stops``, ``resolve`` and
    ``ranking`` (the order, D-78) -- so the rule cannot drift between copies. It
    reads what the place is, not its category alone: a name in ``priority`` may
    be a category, a class inside ``attraction`` or a minor kind
    (``interest_names``). Binary on purpose: ``interest_categories`` is a
    priority, not an exclusion and not a ranking among the named ones, so a
    place the rider left out still sorts after, never away, and each caller
    breaks the tie on its own terms.
    """
    return 0 if interest_names(categories, tags or {}, ref) & set(priority) else 1


def is_sheltered(place: Place) -> bool:
    """Whether this place is established to be under a roof.

    ``amenity=shelter`` is one by definition; anything else needs a tag that
    says so. A bench, a park or a picnic site is somewhere to stop and not
    somewhere to wait out a shower, which is the distinction a rider in rain
    needs and the flat ``rest`` count cannot make.
    """
    if place.tags.get("amenity") == "shelter":
        return True
    return any(place.tags.get(key) == value for key, value in SHELTER_TAGS)


def discovered_places(
    document: Mapping[str, Any], recorded: Sequence[Mapping[str, Any]]
) -> Discovered:
    """A discovery pass's document and its register, as places, radii and source ids.

    A matched stop's ``source_ids`` name every source of its category rather
    than the one chunk the place came from: a place carries no chunk index, and
    naming the category's whole discovery pass is accurate where guessing a
    chunk would not be. A place looked up by name has a source of its own,
    held under its ref (``sources_of``).

    ``recorded`` is the register the same pass wrote, which the caller resolves
    because the run is what resolves a document's path (D-43); an empty one
    leaves every category without source ids.
    """
    found = [Place.from_dict(entry) for entry in document["places"]]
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
        if identifier.startswith("lookup-"):
            ids[place_ref(*identifier.rsplit("-", 2)[1:])] = [identifier]
            continue
        for name in radius:
            if is_source_of(identifier, name):
                ids.setdefault(name, []).append(identifier)
    aside = [Place.from_dict(entry) for entry in document.get("set_aside") or []]
    return Discovered(places=found, radius_m=radius, source_ids=ids, failed=failed, set_aside=aside)


def sources_of(place: Place, source_ids: Mapping[str, Sequence[str]]) -> list[str]:
    """What ``place`` rests on: its own lookup (D-123), else its category's searches."""
    return list(source_ids.get(place.place_ref) or source_ids.get(place.category, ()))


def is_source_of(identifier: str, category: str) -> bool:
    """Whether a register's source is one of ``category``'s: a search's, or a lookup's (D-123)."""
    return identifier.startswith((f"osm-{category}-", f"lookup-{category}-"))


def set_aside_counts(result: CategoryResult) -> dict[str, int]:
    """How many were set aside, per kind name."""
    counts: dict[str, int] = {}
    for place in result.set_aside:
        kind = set_aside_kind(place.tags, ())
        if kind is not None:
            counts[kind] = counts.get(kind, 0) + 1
    return dict(sorted(counts.items()))
