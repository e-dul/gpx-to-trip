"""The text of the queries sent to Overpass, and what of a broad answer each category asked for.

A corridor is a union of padded rectangles, one per ``DEFAULT_SEGMENT_KM`` of
track (D-11): each stretch's bounding box widened by the category's radius,
which covers the radius on any track shape. The answer holds more than the
corridor and is filtered back to the radius by the caller. ``nwr`` with
``out center``, because campsites and guest houses are often ways or
relations. One query per tag group per chunk of rectangles: a combined query
would lose every category to one timeout. A ``Chunk``'s ``from_km``/``to_km``
are route kilometres, the span its rectangles cover.

Nothing here touches the network; ``overpass`` sends what this writes.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from gpx_to_trip.constants.network import DEFAULT_QUERY_BUDGET, DEFAULT_QUERY_TIMEOUT_S
from gpx_to_trip.constants.places import BROAD_KEYS, Category, TagGroup
from gpx_to_trip.types.network import Chunk, FetchResult, GroupQuery
from gpx_to_trip.utils.geo import BoundingBox, Segment


def max_boxes_for(category: Category | TagGroup, query_budget: int = DEFAULT_QUERY_BUDGET) -> int:
    """How many rectangles of a tag group fit in one request (D-24).

    ``build_query`` emits one statement per exact filter per rectangle. The
    budget is per request and global, because the limit it stands for is the
    server's rather than the category's.
    """
    filters = filter_count(category)
    if query_budget < filters:
        raise ValueError(
            f"A query budget of {query_budget} cannot hold one rectangle of {filters} tag filters"
        )
    return query_budget // filters


def chunk_segments(segments: Sequence[Segment], max_boxes: int) -> list[Chunk]:
    """Consecutive ``segments`` grouped into requests of at most ``max_boxes`` rectangles.

    Filled in order rather than equalised in size: both take the same number
    of requests, so equalising would change every query's text, and with it
    every cache key, for no saving (D-24).
    """
    if max_boxes < 1:
        raise ValueError("max_boxes must be at least 1")
    return [
        Chunk(
            index=number,
            from_km=part[0].from_km,
            to_km=part[-1].to_km,
            boxes=[segment.box for segment in part],
        )
        for number, start in enumerate(range(0, len(segments), max_boxes), start=1)
        for part in [segments[start : start + max_boxes]]
    ]


def filter_count(category: Category | TagGroup) -> int:
    """Exact-match filters per rectangle: one per value, one for a key-only filter."""
    return sum(len(values) if values else 1 for _, values in category.tags)


def build_query(
    category: Category | TagGroup,
    boxes: Sequence[BoundingBox],
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> str:
    """An Overpass QL query for ``category`` inside ``boxes`` (D-11).

    One exact-match statement per value per rectangle, never a value regex
    (D-51): the two select the same objects, and the regex was the dominant
    cost measured. A rectangle's edges are rounded outward to the sixth
    decimal, so the rounding never takes a point out of it.

    ``nwr`` and ``out center`` rather than ``node`` and ``out``: campsites and
    many guest houses are mapped as ways or relations, and a node-only query
    would miss most of them. ``center`` gives each one a single coordinate to
    position against the route.
    """
    if not boxes:
        raise ValueError("Cannot build a query for no rectangle")
    statements = "\n".join(
        f"  nwr{tag_filter}({_bounds(box)});"
        for tag_filter in _tag_filters(category)
        for box in boxes
    )
    return f"[out:json][timeout:{timeout_s}];\n(\n{statements}\n);\nout center tags;"


def _bounds(box: BoundingBox) -> str:
    """``south,west,north,east`` at six decimals, each rounded away from the box's inside."""

    def down(value: float) -> str:
        return f"{math.floor(value * 1e6) / 1e6:.6f}"

    def up(value: float) -> str:
        return f"{math.ceil(value * 1e6) / 1e6:.6f}"

    return f"{down(box.min_lat)},{down(box.min_lon)},{up(box.max_lat)},{up(box.max_lon)}"


def _tag_filters(category: Category | TagGroup) -> list[str]:
    """The category's filters in Overpass QL, one exact match per value.

    A key with no value list accepts any value, which is how ``historic=*``
    covers the many kinds of historic site without listing them; it is a
    key lookup, not a regex, so it stays one filter. A filter's narrowing --
    a key it must carry, a value it must not -- is appended to its own
    statement and adds none (D-84).
    """
    groups = category.groups if isinstance(category, Category) else (category,)
    return [
        (f'["{key}"]' if value is None else f'["{key}"="{value}"]')
        + "".join(f'["{required}"]' for required in narrowing.required)
        + "".join(f'["{other}"!="{excluded}"]' for other, excluded in narrowing.excluded)
        for group in groups
        for key, values in group.tags
        for value in (values or [None])
        for narrowing in [group.narrowing_for(key, value)]
    ]


def group_queries(
    category: Category,
    segments: Sequence[Segment],
    query_budget: int = DEFAULT_QUERY_BUDGET,
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> list[GroupQuery]:
    """Every request one category's pass sends, group by group (D-24).

    ``segments`` are the category's rectangles, padded by its radius. Each
    group is chunked from its own filter count, so a group's chunk boundaries
    and query text depend on that group alone: a group added to a category
    adds its own requests and changes no other's (D-24).
    """
    return [
        GroupQuery(group, chunk, build_query(group, chunk.boxes, timeout_s))
        for group in category.groups
        for chunk in chunk_segments(segments, max_boxes_for(group, query_budget))
    ]


def broad_queries(
    categories: Mapping[str, Category],
    segments: Mapping[str, Sequence[Segment]],
    query_budget: int = DEFAULT_QUERY_BUDGET,
    timeout_s: int = DEFAULT_QUERY_TIMEOUT_S,
) -> dict[str, list[GroupQuery]]:
    """One request per chunk for all of ``categories``, as each category's own list (D-24).

    A key of ``BROAD_KEYS`` they ask two or more values of is asked with any
    value, over the widest radius among its askers; every other filter as the
    exact form asks it. So the answer holds objects no category asked for, and
    ``category_share`` takes each one's. Every category's list carries the same
    query texts, to be sent once, with the category's own rectangles. A chunk
    holds as much route as the exact filters would allow, so the two forms are
    cut at comparable lengths.
    """
    asked: dict[str, int] = {}
    widest: dict[str, str] = {}
    for name, category in categories.items():
        for key, values in category.tags:
            asked[key] = asked.get(key, 0) + (len(values) if values else 1)
            if key not in widest or category.radius_m > categories[widest[key]].radius_m:
                widest[key] = name
    broad = [key for key in asked if key in BROAD_KEYS and asked[key] > 1]
    filters = sum(filter_count(category) for category in categories.values())
    if query_budget < filters:
        raise ValueError(
            f"A query budget of {query_budget} cannot hold one rectangle of {filters} tag filters"
        )
    chunks = {name: chunk_segments(segments[name], query_budget // filters) for name in categories}
    found: dict[str, list[GroupQuery]] = {name: [] for name in categories}
    for number in range(len(next(iter(chunks.values()), []))):
        lines = [
            f'  nwr["{key}"]({_bounds(box)});'
            for key in broad
            for box in chunks[widest[key]][number].boxes
        ]
        for name, category in categories.items():
            lines += [
                f"  nwr{tag_filter}({_bounds(box)});"
                for group in category.groups
                for key, values in group.tags
                if key not in broad
                for tag_filter in _tag_filters(
                    TagGroup(group.name, [(key, values)], group.narrowing)
                )
                for box in chunks[name][number].boxes
            ]
        statements = "\n".join(lines)
        query = f"[out:json][timeout:{timeout_s}];\n(\n{statements}\n);\nout center tags;"
        for name, category in categories.items():
            found[name].append(
                GroupQuery(category.groups[0], chunks[name][number], query, tuple(categories))
            )
    return found


def _asks_for(group: TagGroup, tags: Mapping[str, str]) -> bool:
    """Whether the group's exact query would select an object with ``tags``."""
    for key, values in group.tags:
        value = tags.get(key)
        if value is None or (values is not None and value not in values):
            continue
        narrowing = group.narrowing_for(key, None if values is None else value)
        if all(required in tags for required in narrowing.required) and not any(
            tags.get(other) == excluded for other, excluded in narrowing.excluded
        ):
            return True
    return False


def category_share(
    answer: FetchResult, category: Category, boxes: Sequence[BoundingBox]
) -> FetchResult:
    """What of a broad answer ``category``'s exact query over ``boxes`` would have returned.

    A node outside the rectangles is dropped, as the server would. A way or
    relation there may still reach into one, which its centre does not say, so
    it is kept: the radius decides, as for every place.
    """

    def inside(element: Mapping[str, Any]) -> bool:
        return element.get("type") != "node" or any(
            box.min_lat <= element["lat"] <= box.max_lat
            and box.min_lon <= element["lon"] <= box.max_lon
            for box in boxes
        )

    kept = [
        element
        for element in answer.parsed["elements"]
        if any(_asks_for(group, element.get("tags") or {}) for group in category.groups)
        and inside(element)
    ]
    return replace(answer, parsed={**answer.parsed, "elements": kept})
