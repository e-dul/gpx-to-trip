"""What a discovery pass decides, checks and reports, apart from fetching and writing.

``find-places-along-route`` and ``query-places`` fetch, read and write through
the run; what they decide on the way is here, taking values rather than a
parser namespace or a path (docs/development/tools.md § How a command is
built):

- **The pass.** ``search_categories`` takes each category from the previous
  pass, the caller's fetch, or nowhere, and ``answer_category`` joins one
  category's requests into its answer, asking through a callable the caller
  gives, so both run without a network or a run; ``select_categories`` applies ``--radius`` to the categories
  the request asks for (D-84); ``carries`` and ``carried_results`` say whether
  a previous pass is carried and what it carries; ``category_geometry`` is a
  category's rectangles, padded by its radius (D-11); ``category_result``
  filters its answer back to the radius and ``outside_boxes`` counts what came
  back from outside a request's rectangles; ``overpass_source`` is one query's source record
  (R-05), dated by the answer and never by the clock (D-12).
- **Its checks.** ``place_issues`` says what the caller must act on or not
  mistake for a fact: a failed category is unknown, not absent; nothing found
  is a negative search result; a long gap names what else the stretch holds,
  and the water row's gap is over the union of its sources (D-35).
  ``discarded_issues`` reports places the endpoint returned from outside the
  query.
- **Its queries.** ``places_answer`` filters a pass and keeps the quickest to
  reach (D-86), with what a cut left out by tag; ``stretch_view`` rolls the
  route bins up into served and unserved stretches beside the rider's
  ``resupply_every`` (D-67), a category not searched left out rather than
  counted as none (D-84).

A refused input raises ``Refusal`` with the code the response carries.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from gpx_to_trip.constants.pacing import DEFAULT_FLAT_SPEED_KMH
from gpx_to_trip.constants.places import CARRY_PARAMETERS, CATEGORIES, DEFAULT_SEGMENT_KM, Category
from gpx_to_trip.models.request import RouteInterval
from gpx_to_trip.models.sources import Source
from gpx_to_trip.pacing import interval_km
from gpx_to_trip.place_rules import is_source_of, set_aside
from gpx_to_trip.reach import cheapest_to_reach
from gpx_to_trip.route_table import density_bins_from_rows, service_stretches
from gpx_to_trip.survey import (
    category_summary,
    centre_tolerance_for,
    dedupe,
    place_from_element,
    query_places,
    tag_breakdown,
    water_summary,
    within_radius,
)
from gpx_to_trip.types.network import FetchResult, GroupQuery
from gpx_to_trip.types.places import (
    CategoryAnswer,
    CategoryResult,
    Discovered,
    Place,
    PlacesAnswer,
    PlaceSurvey,
    Searched,
)
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.route import DensityBin, StretchView
from gpx_to_trip.utils.geo import (
    BoundingBox,
    Point,
    Segment,
    TrackIndex,
    haversine_m,
    track_segments,
)

__all__ = [
    "answer_age_s",
    "answer_category",
    "carried_results",
    "carries",
    "category_geometry",
    "category_result",
    "check_categories",
    "discarded_issues",
    "nothing_retrieved",
    "outside_boxes",
    "overpass_source",
    "place_issues",
    "places_answer",
    "query_span",
    "recorded_results",
    "search_categories",
    "select_categories",
    "stretch_view",
    "water_source_names",
]


# --- The pass -------------------------------------------------------------


def select_categories(names: Sequence[str], radius: Sequence[str]) -> dict[str, Category]:
    """The categories to search, with any ``NAME=METRES`` radius overrides applied."""
    selected = {name: CATEGORIES[name] for name in names}
    for override in radius:
        name, _, value = override.partition("=")
        if name not in selected:
            raise ValueError(
                f"--radius {override} names a category this pass does not search; the "
                f"request decides what is searched: {', '.join(selected)}."
            )
        try:
            radius_m = float(value)
        except ValueError:
            raise ValueError(f"--radius {override} is not a number of metres.") from None
        if radius_m <= 0:
            raise ValueError(f"--radius {override} must be positive.")
        selected[name] = replace(selected[name], radius_m=radius_m)

    return selected


def carries(previous: Mapping[str, Any], current: Mapping[str, Any]) -> bool:
    """Whether a previous pass searched the same track with this call's parameters."""
    return previous.get("gpx") == current.get("gpx") and all(
        previous.get(name) == current.get(name) for name in CARRY_PARAMETERS
    )


def carried_results(
    document: Mapping[str, Any],
    places: Sequence[Place],
    register: Sequence[Source],
    kept_kinds: Collection[str] = (),
) -> dict[str, tuple[CategoryResult, list[Source]]]:
    """The categories a previous pass answered (``ok``), with their places and sources.

    One that failed or was not searched is never carried: it is asked again.
    The places it held and those it set aside are split again by the kinds
    this call's request keeps, so a kind asked for later comes back with no
    query (D-84).
    """
    aside = [Place.from_dict(entry) for entry in document.get("set_aside") or []]
    carried: dict[str, tuple[CategoryResult, list[Source]]] = {}
    for name, entry in (document.get("categories") or {}).items():
        if name not in CATEGORIES or entry.get("status") != "ok":
            continue
        pool = [place for place in [*places, *aside] if place.category == name]
        keep, left = set_aside(pool, kept_kinds)
        result = CategoryResult(
            name=name,
            radius_m=entry["radius_m"],
            places=dedupe(keep),
            segment_km=entry.get("segment_km"),
            set_aside=dedupe(left),
        )
        carried[name] = (result, [s for s in register if is_source_of(s.id, name)])
    return carried


def recorded_results(document: Mapping[str, Any], held: Discovered) -> list[CategoryResult]:
    """Every category as a stored pass recorded it, one that failed or was not searched included."""
    entries = document.get("categories") or {}
    found = []
    for name in CATEGORIES:
        entry = entries.get(name) or {"status": "not_searched"}
        answered = entry["status"] == "ok"
        found.append(
            CategoryResult(
                name=name,
                radius_m=entry.get("radius_m") or CATEGORIES[name].radius_m,
                places=[p for p in held.places if p.category == name] if answered else None,
                error=entry.get("error"),
                segment_km=entry.get("segment_km"),
                searched=entry["status"] != "not_searched",
                set_aside=[p for p in held.set_aside if p.category == name],
            )
        )
    return found


def category_result(
    name: str,
    category: Category,
    places: Sequence[Place],
    *,
    failure: str | None,
    segment_km: float,
    kept_kinds: Collection[str] = (),
) -> CategoryResult:
    """One category's answer filtered back to its radius (D-11), its minor kinds set aside.

    The rectangles queried hold more than the corridor, so a place past the
    radius is expected and dropped; what says the endpoint answered another
    query is ``outside_boxes``, counted per request. A place of a minor kind
    the request did not name is set aside, out of ``places`` (D-84).
    """
    inside, _ = within_radius(places, category.radius_m, centre_tolerance_for(category.radius_m))
    keep, left = set_aside(dedupe(inside), kept_kinds)
    return CategoryResult(
        name=name,
        radius_m=category.radius_m,
        places=None if failure else keep,
        error=failure,
        segment_km=segment_km,
        set_aside=[] if failure else left,
    )


def outside_boxes(places: Sequence[Place], boxes: Sequence[BoundingBox]) -> int:
    """How many of one request's places lie outside every rectangle it asked for.

    A way or relation reported by its centre can account for one: it entered
    a rectangle while its centre stayed outside. More than a few say the
    answer does not match the query.
    """
    return sum(
        1
        for place in places
        if not any(
            box.min_lat <= place.lat <= box.max_lat and box.min_lon <= place.lon <= box.max_lon
            for box in boxes
        )
    )


def category_geometry(
    category: Category,
    points: Sequence[Point],
    distances_m: Sequence[float],
    *,
    segment_km: float = DEFAULT_SEGMENT_KM,
) -> list[Segment]:
    """How one category is searched: its rectangles, padded by its own radius (D-11).

    The category's radius is what is sent; the rectangles' corners reach past
    it and ``category_result`` filters the answer back.
    """
    return track_segments(points, distances_m, category.radius_m, segment_km)


def nothing_retrieved(results: Sequence[CategoryResult]) -> str | None:
    """The first error, where no category searched could be retrieved; else None."""
    searched = [result for result in results if result.searched]
    if searched and all(result.places is None for result in searched):
        return searched[0].error
    return None


def overpass_source(
    endpoint: str,
    category: str,
    group_name: str,
    chunk_index: int,
    retrieved_at: datetime,
    elements: int,
) -> Source:
    """A source record for one query, for the plan's source register (R-05).

    ``retrieved_at`` comes from the answer, never from the clock. On a cache
    hit it is the time the entry was fetched, which may be weeks ago, and a
    report that showed it as the moment of the hit would claim a verification
    that did not happen (R-05, D-12).
    """
    # The row reads as what was searched for, not as the shape of a format
    # string: ``CATEGORIES`` already carries a description of each category and
    # nothing used it, so a register listed "OpenStreetMap rest data near the
    # route" where the research rows beside it read like sentences (D-35).
    described = CATEGORIES[category].description
    radius_m = CATEGORIES[category].radius_m
    within = f"{radius_m / 1000.0:.1f} km" if radius_m >= 1000.0 else f"{radius_m:.0f} m"
    return Source(
        # The group's name begins with its category's, which is how a source
        # is read back to its category (``stops.discovered_places``).
        id=f"osm-{group_name}-{chunk_index}",
        title=f"{described}, within {within} of the route (OpenStreetMap)",
        publisher="OpenStreetMap contributors, via the Overpass API",
        url=endpoint,
        retrieved_at=retrieved_at,
        claim=f"{described}, as mapped within {within} of the track.",
        status="used",
        # Every record from this pass is crowd-sourced by construction, so the
        # tier is set here rather than left for a worker to assert.
        tier="crowd_sourced",
        limitations=(
            "Open Database License; attribution required in any report using it. Presence in "
            "OpenStreetMap is not verification that a place exists, is open, or is reachable, "
            "and absence is not evidence that nothing is there. "
            f"Returned {elements} elements."
        ),
    )


def answer_age_s(cached: bool, retrieved_at: datetime, now: datetime | None = None) -> float:
    """How old an answer was when it was used. Zero for a fresh retrieval."""
    if not cached:
        return 0.0
    return max(((now or datetime.now(UTC)) - retrieved_at).total_seconds(), 0.0)


# --- Its checks -------------------------------------------------------------


def discarded_issues(discarded: Mapping[str, int]) -> list[Issue]:
    """Report places the server returned from outside every rectangle it was asked for.

    Worth saying out loud rather than dropping quietly, though it is not on its
    own evidence of a misbehaving endpoint: a way or relation reported by its
    centre can have entered a rectangle while its centre stayed outside. Many
    of them, or any at all for a category of nodes, is the signal that the
    answer does not match the query.
    """
    return [
        Issue(
            code="places_outside_radius",
            severity="warning",
            message=(
                f"{count} {name} places lay outside every rectangle searched and were "
                "discarded. A way or "
                "relation reported by its centre can account for a few; more than that means "
                "the endpoint is not answering the query as sent."
            ),
            detail={"category": name, "discarded": count},
        )
        for name, count in sorted(discarded.items())
    ]


# How the water row names each of its sources.
_WATER_SOURCE_NAMES = {"supplies": "supplies", "food": "food", "water": "water points"}


def water_source_names(names: Sequence[str], joiner: str = "and") -> str:
    """``supplies, food and water points``: the sources a water row names."""
    named = [_WATER_SOURCE_NAMES.get(name, name) for name in names]
    return named[0] if len(named) == 1 else f"{', '.join(named[:-1])} {joiner} {named[-1]}"


def place_issues(survey: PlaceSurvey) -> list[Issue]:
    """What the caller has to act on or must not mistake for a fact."""
    issues: list[Issue] = []
    summary = category_summary(survey)
    unasked = {name for name, entry in summary.items() if entry["status"] == "not_searched"}
    for name, entry in summary.items():
        if name in unasked:
            # Nothing to act on and nothing to mistake: the message says it
            # was not searched, and no figure stands for it.
            continue
        if entry["status"] == "failed":
            issues.append(
                Issue(
                    code="places_query_failed",
                    severity="warning",
                    message=(
                        f"{name} could not be retrieved, so this route's {name} is unknown "
                        f"rather than absent: {entry['error']}"
                    ),
                    detail={"category": name},
                )
            )
            continue

        if entry["found"] == 0:
            issues.append(
                Issue(
                    code="places_not_found",
                    severity="info",
                    message=(
                        f"Nothing tagged as {name} is in OpenStreetMap within "
                        f"{entry['radius_m']:.0f} m of this track. That is a negative search "
                        "result, not evidence that nothing is there."
                    ),
                    detail={"category": name, "radius_m": entry["radius_m"]},
                )
            )
            continue

        worst = entry.get("longest_gap")
        if worst is not None and worst["length_km"] >= survey.gap_warning_km:
            covering = entry.get("longest_gap_covered_by") or []
            unknown = entry.get("longest_gap_unknown_categories") or []
            issues.append(
                Issue(
                    code="long_service_gap",
                    severity="warning",
                    message=(
                        f"{worst['length_km']:.1f} km with no {name} found, from km "
                        f"{worst['from_km']:.1f} to {worst['to_km']:.1f}. "
                        + _gap_coverage_sentence(covering, unknown, unasked)
                        + " A stage boundary in this stretch has to account for it."
                    ),
                    detail={
                        "category": name,
                        **worst,
                        "covered_by": covering,
                        "unknown_categories": unknown,
                    },
                )
            )
    water = _water_gap_issue(survey, unasked)
    return [*issues, *([water] if water is not None else [])]


def _water_gap_issue(survey: PlaceSurvey, unasked: Collection[str]) -> Issue | None:
    """A long stretch with no source of water at all: no shop, food place or tap.

    The water row's gap, over the union of its sources, is the one a stage
    boundary has to account for (D-35); a gap in water points
    alone is not a gap in water.
    """
    row = water_summary(survey)
    worst = row["longest_gap"] if row is not None else None
    if row is None or worst is None or worst["length_km"] < survey.gap_warning_km:
        return None
    unknown = row["unknown_categories"]
    failed = [name for name in unknown if name not in unasked]
    not_searched = [name for name in unknown if name in unasked]
    parts = [
        (
            f"{worst['length_km']:.1f} km with no "
            f"{water_source_names(row['answered_from'], 'or')} "
            f"found, from km {worst['from_km']:.1f} to {worst['to_km']:.1f}: no source of "
            "water is mapped in it."
        )
    ]
    if failed:
        parts.append(f"Unknown for {', '.join(failed)}, whose query failed in this run.")
    if not_searched:
        parts.append(
            f"Not searched: {water_source_names(not_searched)}, which may hold water there."
        )
    parts.append("A stage boundary in this stretch has to account for it.")
    return Issue(
        code="long_service_gap",
        severity="warning",
        message=" ".join(parts),
        detail={
            "category": "water",
            **worst,
            "answered_from": row["answered_from"],
            "unknown_categories": unknown,
        },
    )


def _gap_coverage_sentence(
    covering: Sequence[Mapping[str, Any]], unknown: Sequence[str], unasked: Collection[str] = ()
) -> str:
    """What else the stretch holds, so a gap in one category reads as one.

    A run on route 1 warned about 43.7 km of dry route as the rider passed a
    supermarket 43 m off the track, because the finding never said which other
    categories cover the stretch it was reporting.
    """
    parts = []
    if covering:
        # Every covering category, not the largest few: the counts order them
        # and the most useful one for a gap in water is food or supplies, which
        # a cap by count is exactly what would drop.
        listed = ", ".join(
            f"{entry['category']} ({entry['count']}, nearest km {entry['nearest_km']:.1f} at "
            f"{entry['nearest_offset_m']:.0f} m off the track)"
            for entry in covering
        )
        parts.append(f"The stretch does hold {listed}.")
    else:
        parts.append("No other category searched holds anything in it either.")
    failed = [name for name in unknown if name not in unasked]
    not_searched = [name for name in unknown if name in unasked]
    if failed:
        parts.append(
            f"Unknown for {', '.join(failed)}, whose query failed in this run — not empty."
        )
    if not_searched:
        parts.append(f"Unknown for {', '.join(not_searched)}, not searched in this pass.")
    return " ".join(parts)


# --- Its queries ------------------------------------------------------------


def check_categories(categories: Sequence[str]) -> None:
    """Refuse a category the vocabulary does not hold."""
    unknown = sorted(set(categories) - set(CATEGORIES))
    if unknown:
        raise Refusal(
            "unknown_category",
            f"No category {', '.join(unknown)}; the categories are {', '.join(CATEGORIES)}.",
        )


def query_span(
    at_km: float | None,
    within_km: float | None,
    from_km: float | None,
    to_km: float | None,
    near: Point | None = None,
) -> tuple[float | None, float | None]:
    """The stretch a query asks about: a point and its reach, or a stretch as given.

    A coordinate (``near``) has a reach too and bounds no stretch.
    """
    if near is not None:
        if at_km is not None or from_km is not None or to_km is not None:
            raise Refusal(
                "query_point_and_stretch",
                "--near asks about a coordinate, --at-km about a point on the route and "
                "--from-km/--to-km about a stretch; give one.",
            )
        if within_km is None:
            raise Refusal(
                "query_point_needs_reach",
                "--near and --within-km go together: the coordinate, and how far around it.",
            )
        return None, None
    point = at_km is not None
    if point and (from_km is not None or to_km is not None):
        raise Refusal(
            "query_point_and_stretch",
            "--at-km asks about a point and --from-km/--to-km about a stretch; give one.",
        )
    if point != (within_km is not None):
        raise Refusal(
            "query_point_needs_reach",
            "--at-km and --within-km go together: the point, and how far either side of it.",
        )
    if point:
        return at_km - within_km, at_km + within_km  # type: ignore[operator]
    return from_km, to_km


def places_answer(
    places: Sequence[Place],
    *,
    categories: Sequence[str],
    from_km: float | None,
    to_km: float | None,
    names: Sequence[str],
    tags: Sequence[tuple[str, str | None]],
    at_km: float | None,
    speed_kmh: float | None,
    limit: int,
    refs: Sequence[str] = (),
    near: Point | None = None,
    near_m: float = 0.0,
) -> PlacesAnswer:
    """The places that answer the filters, the ``limit`` quickest to reach listed.

    Which places a cut keeps is the quickest to reach -- the smallest detour,
    then the nearest to the point -- not the first along the route, so a cut
    never drops one end of a stretch or one side of a point. The detour is
    timed at the rider's ``speed_kmh``, else the flat speed (D-86), which
    ``speed_kmh`` reports. Around a coordinate (``near``) a cut keeps the
    nearest to it.
    """
    speed = speed_kmh or DEFAULT_FLAT_SPEED_KMH
    matched = query_places(
        places,
        categories=categories,
        from_km=from_km,
        to_km=to_km,
        names=names,
        tags=list(tags),
        refs=refs,
        near=near,
        near_m=near_m,
    )
    kept = matched
    if near is not None:
        kept = sorted(matched, key=lambda p: haversine_m(near, Point(p.lat, p.lon)))[:limit]
    listed = cheapest_to_reach(kept, limit, at_km, speed)
    breakdown = (
        tag_breakdown(matched, {key for c in CATEGORIES.values() for key, _ in c.tags})
        if len(listed) < len(matched)
        else []
    )
    return PlacesAnswer(matched=matched, listed=listed, breakdown=breakdown, speed_kmh=speed)


def stretch_view(
    table: Mapping[str, Any],
    categories: Sequence[str],
    *,
    from_km: float | None,
    to_km: float | None,
    every: RouteInterval | None,
    speed_kmh: float | None,
) -> StretchView:
    """A route-bins table rolled up over ``categories`` inside a span (D-67)."""
    statuses = table.get("categories") or {}
    status = {c: statuses.get(c, {}).get("status") for c in categories}
    not_searched = [c for c in categories if status[c] == "not_searched"]
    failed = [c for c in categories if status[c] == "failed"]
    kept = [c for c in categories if c not in not_searched and c not in failed]
    bins: list[DensityBin] = [
        b
        for b in density_bins_from_rows(table["bins"])
        if (from_km is None or b.to_km > from_km) and (to_km is None or b.from_km < to_km)
    ]
    stretches = service_stretches(bins, kept) if kept else []
    every_km, speed = interval_km(every, speed_kmh)
    over = [
        s for s in stretches if not s.served and every_km is not None and s.length_km > every_km
    ]
    return StretchView(
        categories=kept,
        not_searched=not_searched,
        failed=failed,
        stretches=stretches,
        every=every,
        every_km=every_km,
        speed_kmh=speed,
        over=over,
    )


def search_categories(
    categories: Mapping[str, Category],
    carried: Mapping[str, tuple[CategoryResult, list[Source]]],
    fetch: Callable[[str, Category], CategoryAnswer],
) -> Searched:
    """Every category of a pass: carried from the previous one, not searched, or fetched.

    ``fetch`` is called for each category of ``categories`` that ``carried``
    does not answer, in the vocabulary's order.
    """
    found = Searched()
    for name in CATEGORIES:
        if name in carried:
            # The previous pass answered it with the same parameters: carried,
            # not asked again.
            result, carried_sources = carried[name]
            found.results.append(result)
            found.sources.extend(carried_sources)
        elif name not in categories:
            found.results.append(
                CategoryResult(
                    name=name,
                    radius_m=CATEGORIES[name].radius_m,
                    places=None,
                    searched=False,
                )
            )
        else:
            found.fetched.append(name)
            answer = fetch(name, categories[name])
            found.results.append(answer.result)
            found.sources.extend(answer.sources)
            if answer.unasked:
                found.discarded[name] = answer.unasked
    return found


def answer_category(
    name: str,
    category: Category,
    requests: Sequence[GroupQuery],
    ask: Callable[[GroupQuery], FetchResult | str],
    *,
    index: TrackIndex,
    endpoint: str,
    segment_km: float,
    kept_kinds: Sequence[str],
) -> CategoryAnswer:
    """One category's answer from its requests, or its failure.

    ``ask`` sends one request and returns the answer, or the error as text. The
    first error ends the category: one answered for part of the route would
    report gaps that are artefacts of the missing chunk rather than of the
    route. The sources are those of the requests answered before it.
    """
    places: list[Place] = []
    sources: list[Source] = []
    unasked = 0
    failure: str | None = None
    for request in requests:
        answer = ask(request)
        if isinstance(answer, str):
            failure = answer
            break
        sources.append(
            overpass_source(
                endpoint,
                name,
                request.group.name,
                request.chunk.index,
                answer.retrieved_at,
                answer.elements,
            )
        )
        answered = [
            place
            for element in answer.parsed["elements"]
            if (place := place_from_element(element, name, category.tags, index)) is not None
        ]
        places.extend(answered)
        # A broad request asks wider rectangles than the category's own, so an
        # outline centred outside these is expected (``overpass_query.category_share``).
        if not request.shared_by:
            unasked += outside_boxes(answered, request.chunk.boxes)
    result = category_result(
        name, category, places, failure=failure, segment_km=segment_km, kept_kinds=kept_kinds
    )
    return CategoryAnswer(result, sources, unasked)
