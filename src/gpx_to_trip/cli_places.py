"""The subcommands that discover places along a route and match stops to them.

That includes §3.1: the stops the rider named, resolved against a discovery
pass (`resolve-stops`, `save-stop-candidates`, D-55).
"""

from __future__ import annotations

import argparse
import json
import time as time_module
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from . import research
from .cli_support import (
    add_command,
    add_run_option,
    call_parameters,
    outside_run_issues,
    progress,
)
from .geo import (
    DEFAULT_ASCENT_THRESHOLD_M,
    DEFAULT_PROFILE_BIN_KM,
    Point,
    cumulative_distances_m,
    decimate_indices,
    elevation_profile,
    path_length_m,
)
from .gpx_io import load_track
from .models import (
    RequestRecord,
    Source,
    StopCandidates,
    StopReadings,
    TripRequest,
)
from .overpass import (
    DEFAULT_ENDPOINT,
    DEFAULT_QUERY_BUDGET,
    Chunk,
    FetchResult,
    OverpassError,
    OverpassIncomplete,
    build_query,
    chunk_track,
    fetch_cached,
    filter_count,
    max_vertices_for,
)
from .overpass_cache import FileCache, cache_key
from .pacing import TripPacing
from .places import CATEGORIES, CategoryResult
from .resolve import Resolution, resolve_stops, revise_candidates
from .result import Issue, Result
from .route_table import route_bins
from .runs import Document, DocumentRead, Run, document_read, inputs_outside, open_run
from .stops import (
    ALONG_ROUTE_COST_WEIGHT,
    DEFAULT_REACH_BUDGET_M,
    OFFSET_COST_WEIGHT,
    discovered_places,
    place_stops,
)
from .survey import (
    DEFAULT_GAP_WARNING_KM,
    QUERY_RADIUS_FLOOR_M,
    VERTEX_SPACING_FRACTION,
    PlaceSurvey,
    centre_tolerance_for,
    dedupe,
    place_from_element,
    query_radius_for,
    vertex_spacing_for,
    within_radius,
)
from .weights import CANDIDATE_WEIGHTS

__all__ = ["add_subcommands"]


# The discovery pass runs before stage boundaries are chosen, so a boundary can
# be placed where there is somewhere to stay (D-10). It is deliberately cheap:
# positions and names, not opening hours or judgement.
PROFILE_PLACES_BIN_KM = 15.0


def _add_find_places(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "find-places-along-route",
        "Find overnight, resupply, and sightseeing candidates near the track (OpenStreetMap).",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--categories",
        default=",".join(CATEGORIES),
        help=f"Comma-separated categories to search (default: all of {', '.join(CATEGORIES)}).",
    )
    parser.add_argument(
        "--radius",
        action="append",
        default=[],
        metavar="CATEGORY=METRES",
        help="Override one category's search radius. Repeatable.",
    )
    parser.add_argument(
        "--bin-km",
        type=float,
        default=PROFILE_PLACES_BIN_KM,
        help=f"Width of one bin in the per-bin counts (default: {PROFILE_PLACES_BIN_KM}).",
    )
    parser.add_argument(
        "--ascent-threshold-m",
        type=float,
        default=DEFAULT_ASCENT_THRESHOLD_M,
        help=(
            "Elevation change below this is treated as noise in the saved route table "
            f"(default: {DEFAULT_ASCENT_THRESHOLD_M}). Pass the figure the route step "
            "used, or the table's terrain will not match the profile."
        ),
    )
    parser.add_argument(
        "--route-bin-km",
        type=float,
        default=DEFAULT_PROFILE_BIN_KM,
        help=(
            "Width of one bin in the saved route table, which joins the terrain, the "
            f"candidate counts and the accrued stop time (default: {DEFAULT_PROFILE_BIN_KM}). "
            "The response keeps the coarser summary; a cluster is only visible at this "
            "width."
        ),
    )
    parser.add_argument(
        "--gap-warning-km",
        type=float,
        default=DEFAULT_GAP_WARNING_KM,
        help=(
            "A stretch longer than this with nothing found is reported as a warning "
            f"(default: {DEFAULT_GAP_WARNING_KM})."
        ),
    )
    parser.add_argument(
        "--vertex-spacing-m",
        type=float,
        default=None,
        help=(
            "Track points closer together than this are dropped from the query geometry. "
            "Derived per category when not given: the margin of the "
            f"{QUERY_RADIUS_FLOOR_M:.0f} m query floor for a small radius, which covers the "
            f"radius on any track shape, and {VERTEX_SPACING_FRACTION} of the radius "
            "otherwise. One value here applies to every category searched."
        ),
    )
    parser.add_argument(
        "--query-budget",
        type=int,
        default=DEFAULT_QUERY_BUDGET,
        help=(
            "Overpass statements per request, one per exact tag filter per vertex "
            f"(default: {DEFAULT_QUERY_BUDGET}). How much route a request covers is "
            "derived from this and the category's own spacing, so a category with "
            "more filters is split into more chunks over the same track."
        ),
    )
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT, help="Overpass API endpoint.")
    parser.add_argument(
        "--cache-dir",
        default=None,
        help=(
            "Where Overpass responses are cached. Defaults to .cache/overpass beside the "
            "run directories, so repeated and replanned queries are served locally "
            "instead of from a free public service."
        ),
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Query the endpoint for every chunk, and write nothing to the cache.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Ignore any cached answer and replace it with a fresh one.",
    )
    # Required here, unlike the calculation tools: every query is a source
    # record the plan needs (R-05), and the run is where evidence is kept.
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_find_places)


def _handle_find_places(args: argparse.Namespace) -> Result:
    categories = _selected_categories(args)
    track = load_track(args.gpx)
    run = open_run(args.run)

    cache = _places_cache(args, run)
    route_distances_m = cumulative_distances_m(track.points)

    results: list[CategoryResult] = []
    sources: list[Source] = []
    discarded: dict[str, int] = {}
    # What the pass's own document is derived from, in the order it was
    # written: every query sent and every answer kept.
    evidence: list[str] = []
    for name, category in categories.items():
        # Each category is thinned and chunked for its own radius: a four-
        # hundred-metre water search needs the track followed closely, while a
        # four-kilometre overnight search does not, and sending it the close
        # geometry anyway buys nothing and costs the server a great deal.
        spacing_m = args.vertex_spacing_m or vertex_spacing_for(category.radius_m)
        # Wider than the category's radius under the floor (D-52); the answer is
        # filtered back to the category's own radius below.
        query_radius_m = query_radius_for(category.radius_m)
        kept = decimate_indices(track.points, min_spacing_m=spacing_m)
        # Each chunk reports where it is on the route, not how long the thinned
        # geometry it sent was: those differ by several kilometres, and by a
        # different amount per category, so the span is read from the original
        # track's distances.
        chunks = chunk_track(
            [track.points[index] for index in kept],
            max_vertices=max_vertices_for(category, args.query_budget),
            positions_m=[route_distances_m[index] for index in kept],
        )
        places = []
        failure: str | None = None
        for chunk in chunks:
            query = build_query(category, chunk.line, radius_m=query_radius_m)
            # The query and the answer are the pass's evidence, numbered per
            # call like everything else it writes: a second pass adds its own
            # and the first one's stays readable (7d-1).
            evidence.append(
                run.write_document(
                    "query",
                    text=query,
                    directory="places",
                    discriminator=f"{name}-{chunk.index}",
                    suffix=".overpassql",
                    parameters={"category": name, "chunk": chunk.index},
                ).relative
            )
            progress(
                f"{name}: querying km {chunk.from_km:.0f}-{chunk.to_km:.0f} "
                f"({chunk.index}/{len(chunks)}), {len(chunk.line)} points "
                f"within {query_radius_m:.0f} m"
                + (
                    f", kept within {category.radius_m:.0f} m"
                    if query_radius_m > category.radius_m
                    else ""
                )
            )
            started = time_module.perf_counter()
            try:
                answer = fetch_cached(
                    args.endpoint,
                    query,
                    cache=cache,
                    refresh=args.refresh,
                    meta={
                        "category": name,
                        "chunk": chunk.index,
                        "from_km": round(chunk.from_km, 3),
                        "to_km": round(chunk.to_km, 3),
                        "gpx": args.gpx,
                    },
                )
            except OverpassError as exc:
                # The whole category is given up on: a category answered for
                # part of the route would report gaps that are artefacts of the
                # missing chunk rather than of the route.
                elapsed = time_module.perf_counter() - started
                progress(f"{name}: failed after {elapsed:.0f}s: {exc}")
                _log_query(run, args, name, category, chunk, query, elapsed, error=exc)
                failure = str(exc)
                break
            elapsed = time_module.perf_counter() - started
            progress(
                f"{name}: {answer.elements} elements in {elapsed:.0f}s"
                + (f" (cached {_age_phrase(answer)})" if answer.cached else "")
            )
            _log_query(run, args, name, category, chunk, query, elapsed, answer=answer)
            evidence.append(
                run.write_document(
                    "raw",
                    text=answer.body,
                    directory="places",
                    discriminator=f"{name}-{chunk.index}",
                    parameters={
                        "category": name,
                        "chunk": chunk.index,
                        "endpoint": args.endpoint,
                        "cached": answer.cached,
                    },
                ).relative
            )
            sources.append(_overpass_source(args, name, chunk.index, answer))
            places.extend(
                place
                for element in answer.parsed["elements"]
                if (place := place_from_element(element, name, category.tags, track.points))
                is not None
            )

        tolerance_m = centre_tolerance_for(category.radius_m)
        inside, outside = within_radius(places, category.radius_m, tolerance_m)
        # Past the category's radius but inside the query's is the floor working
        # as designed. Only a place past what was asked for says the endpoint
        # answered a different query.
        unasked = [place for place in outside if place.offset_m > query_radius_m + tolerance_m]
        if unasked:
            discarded[name] = len(unasked)

        results.append(
            CategoryResult(
                name=name,
                radius_m=category.radius_m,
                places=None if failure else dedupe(inside),
                error=failure,
                vertex_spacing_m=spacing_m,
                query_radius_m=query_radius_m,
            )
        )

    if all(result.places is None for result in results):
        return Result.input_error(
            "find-places-along-route",
            "overpass_unreachable",
            "No category could be retrieved, so nothing is known about places along this "
            f"route: {results[0].error}",
            detail={"endpoint": args.endpoint},
        )

    survey = PlaceSurvey(
        length_km=path_length_m(track.points) / 1000.0,
        bin_km=args.bin_km,
        endpoint=args.endpoint,
        results=results,
        gap_warning_km=args.gap_warning_km,
    )

    # The pass is a numbered call, and the figures that distinguish it are in
    # the document's row rather than in its name (7d-1, 7d-3). A second search
    # of the same run is another pass beside this one, not a replacement of it,
    # which is what lifted D-22's refusal.
    parameters = call_parameters(
        args,
        "gpx",
        "categories",
        "radius",
        "bin_km",
        "gap_warning_km",
        "vertex_spacing_m",
        "query_budget",
        "endpoint",
        "refresh",
    )
    places_doc = run.write_document(
        "places",
        survey.detail_dict(),
        directory="places",
        parameters=parameters,
        derived_from=evidence,
    )
    sources_doc = run.write_document(
        "sources",
        [source.model_dump(mode="json") for source in sources],
        directory="places",
        derived_from=[places_doc.relative],
    )
    data = survey.to_dict()
    data["detail"] = {
        "path": str(places_doc.path),
        "pass": places_doc.number,
        "count": len(survey.places),
        "sources": str(sources_doc.path),
        "parameters": places_doc.row["parameters"],
        "derived_from": places_doc.row["derived_from"],
    }
    table, table_issue = _write_route_bins(args, run, track.points, results, places_doc)
    data["route_bins"] = table

    return Result.from_issues(
        "find-places-along-route",
        _places_message(survey),
        data,
        [
            *_place_issues(survey),
            *_discarded_issues(discarded, categories),
            *([table_issue] if table_issue is not None else []),
        ],
    )


def _write_route_bins(
    args: argparse.Namespace,
    run: Run,
    points: Sequence[Point],
    results: Sequence[CategoryResult],
    places_doc: Document,
) -> tuple[dict[str, Any] | None, Issue | None]:
    """Write the joined per-bin table, and say where it went.

    The terrain is recomputed here from the same track with the same function
    the route step uses, rather than read out of ``route/profile-*.json`` or
    joined into it. Reading it would make this step depend on an earlier one
    having run; writing into it would be one step overwriting evidence it did
    not produce, which is L-09 one step out. Recomputing costs a pass over the
    points and cannot drift from the profile as long as the threshold matches,
    which is why the threshold is recorded in the table.
    """
    profile = elevation_profile(
        points, bin_km=args.route_bin_km, threshold_m=args.ascent_threshold_m
    )
    if profile is None:
        return None, Issue(
            code="route_bins_without_elevation",
            severity="info",
            message=(
                "No point on this track carries an elevation, so the per-bin table would "
                "hold candidate counts and no terrain or stop-time accrual. It was not "
                "written; the pass's own places document has every candidate with its "
                "position."
            ),
            detail={"bin_km": args.route_bin_km},
        )

    # The project's default pacing: discovery runs beside §1, often before the
    # request exists, so it has no trip pacing to read (slice 7e task 14).
    default = TripPacing()
    speed = default.speed
    rest = default.rest

    def riding_minutes(distance_km: float, ascent_m: float | None) -> float | None:
        if ascent_m is None:
            # The bin's climbing is unmeasured, so its riding time is unknown
            # rather than its flat-ground time (D-04).
            return None
        return speed.riding_time_h(distance_km, ascent_m) * 60.0

    def rest_minutes(riding_min: float | None, ascent_m: float | None) -> float | None:
        if riding_min is None or ascent_m is None:
            return None
        return (riding_min / 60.0) * rest.rest_minutes_per_hour + (
            ascent_m / rest.ascent_step_m
        ) * rest.rest_minutes_per_ascent_step

    table = route_bins(
        profile.bins,
        results,
        bin_km=profile.bin_km,
        length_km=profile.length_km,
        ascent_threshold_m=profile.threshold_m,
        riding_minutes=riding_minutes,
        rest_minutes=rest_minutes,
        assumptions={**speed.assumptions(), **rest.assumptions()},
    )
    # Numbered by call rather than keyed by the track: the track is one of the
    # parameters in the row, and two passes over the same track differ by the
    # figures beside it, not by its name (7d-1).
    bins_doc = run.write_document(
        "route-bins",
        table.to_dict(),
        directory="places",
        parameters=call_parameters(args, "gpx", "route_bin_km", "ascent_threshold_m"),
        derived_from=[places_doc.relative],
    )
    return {
        "path": str(bins_doc.path),
        "pass": bins_doc.number,
        "parameters": bins_doc.row["parameters"],
        "derived_from": bins_doc.row["derived_from"],
        "bin_km": table.bin_km,
        "bin_count": len(table.bins),
        "counts": sorted({name for bin_ in table.bins for name in bin_.counts}),
    }, None


def _discarded_issues(discarded: dict[str, int], categories: dict[str, Any]) -> list[Issue]:
    """Report places the server returned from outside the radius it was asked for.

    Worth saying out loud rather than dropping quietly, though it is not on its
    own evidence of a misbehaving endpoint: a way or relation reported by its
    centre can have entered the corridor while its centre stayed outside. Many
    of them, or any at all for a category of nodes, is the signal that the
    answer does not match the query.
    """
    return [
        Issue(
            code="places_outside_radius",
            severity="warning",
            message=(
                f"{count} {name} places were further from the track than the "
                f"{query_radius_for(categories[name].radius_m):.0f} m searched and were "
                "discarded. A way or "
                "relation reported by its centre can account for a few; more than that means "
                "the endpoint is not answering the query as sent."
            ),
            detail={"category": name, "discarded": count},
        )
        for name, count in sorted(discarded.items())
    ]


def _selected_categories(args: argparse.Namespace) -> dict[str, Any]:
    """The categories to search, with any radius overrides applied."""
    names = [name.strip() for name in args.categories.split(",") if name.strip()]
    unknown = [name for name in names if name not in CATEGORIES]
    if unknown:
        raise ValueError(
            f"Unknown categories {', '.join(unknown)}. Available: {', '.join(CATEGORIES)}."
        )
    if not names:
        raise ValueError("Pass at least one category.")

    selected = {name: CATEGORIES[name] for name in names}
    for override in args.radius:
        name, _, value = override.partition("=")
        if name not in selected:
            raise ValueError(f"--radius {override} names a category that is not being searched.")
        try:
            radius_m = float(value)
        except ValueError:
            raise ValueError(f"--radius {override} is not a number of metres.") from None
        if radius_m <= 0:
            raise ValueError(f"--radius {override} must be positive.")
        selected[name] = replace(selected[name], radius_m=radius_m)

    return selected


def _places_cache(args: argparse.Namespace, run: Run) -> FileCache | None:
    """The response cache for this call, or ``None`` when it is switched off.

    Default location: ``.cache/overpass`` *beside* the run directories, not
    inside one. Inside a run it would be listed among that run's artifacts and,
    worse, would be inert -- the only query a single run repeats is the
    confirmation of an empty answer, which is deliberately not cached. Beside
    them it is shared by every run over the same track, which is the replanning
    case the cache exists for, and it is covered by the same git-ignore rule.
    """
    if args.no_cache:
        return None
    root = Path(args.cache_dir) if args.cache_dir else run.path.parent / ".cache" / "overpass"
    return FileCache(root)


def _log_query(
    run: Run,
    args: argparse.Namespace,
    name: str,
    category: Any,
    chunk: Chunk,
    query: str,
    elapsed_s: float,
    answer: FetchResult | None = None,
    error: OverpassError | None = None,
) -> None:
    """Record one Overpass query in the run's event log.

    Its own event kind rather than a ``tool_call`` field: one call to this
    subcommand sends a query per category per chunk, and the retrieval history
    is what the per-category timings and the cache's behaviour are read from
    afterwards. Without it a hit appears as a two-millisecond Overpass query
    that never happened, and the measured cost of a category exists only in a
    terminal someone had open.

    ``age_s`` is the entry's age on a hit and zero on a miss, so the log
    distinguishes a cached answer from a fresh one and says how old it was.

    A refused answer (D-50) also carries the server's ``remark`` and
    ``rejected_elements``, the count that came back and was discarded. The
    count is what says whether truncated answers happen at all, which is the
    evidence any rule softer than refusal would have to rest on.
    """
    fields: dict[str, Any] = {
        "category": name,
        "chunk": chunk.index,
        "from_km": round(chunk.from_km, 3),
        "to_km": round(chunk.to_km, 3),
        "vertices": len(chunk.line),
        # What the server's run time is actually bound by, and what the chunk
        # count was chosen against: one ``around`` per tag filter per vertex.
        "statements": len(chunk.line) * filter_count(category),
        "radius_m": category.radius_m,
        "query_radius_m": query_radius_for(category.radius_m),
        "digest": cache_key(args.endpoint, query)[:12],
        "duration_ms": round(elapsed_s * 1000.0, 1),
    }
    if answer is None:
        fields.update(status="failed", error=str(error), cached=False, age_s=0.0)
        if isinstance(error, OverpassIncomplete):
            fields.update(remark=error.remark, rejected_elements=error.partial_elements)
    else:
        fields.update(
            status="empty" if answer.elements == 0 else "ok",
            cached=answer.cached,
            age_s=round(_age_s(answer), 1),
            elements=answer.elements,
            response_bytes=len(answer.body),
        )
    try:
        run.append_event("overpass_query", **fields)
    except OSError:
        # The response is already in hand; losing the log line is reported by
        # the tool_call record that follows, and must not fail the query.
        pass


def _age_s(answer: FetchResult) -> float:
    """How old the answer was when it was used. Zero for a fresh retrieval."""
    if not answer.cached:
        return 0.0
    return max((datetime.now(UTC) - answer.retrieved_at).total_seconds(), 0.0)


def _age_phrase(answer: FetchResult) -> str:
    """The age of a cache hit, for the progress line a person is watching."""
    hours = _age_s(answer) / 3600.0
    if hours < 1.0:
        return "minutes ago"
    if hours < 48.0:
        return f"{hours:.0f} h ago"
    return f"{hours / 24.0:.0f} days ago"


def _overpass_source(
    args: argparse.Namespace,
    category: str,
    chunk_index: int,
    answer: FetchResult,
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
        id=f"osm-{category}-{chunk_index}",
        title=f"{described}, within {within} of the route (OpenStreetMap)",
        publisher="OpenStreetMap contributors, via the Overpass API",
        url=args.endpoint,
        retrieved_at=answer.retrieved_at,
        claim=f"{described}, as mapped within {within} of the track.",
        status="used",
        # Every record from this pass is crowd-sourced by construction, so the
        # tier is set here rather than left for a worker to assert.
        tier="crowd_sourced",
        limitations=(
            "Open Database License; attribution required in any report using it. Presence in "
            "OpenStreetMap is not verification that a place exists, is open, or is reachable, "
            "and absence is not evidence that nothing is there. "
            f"Returned {answer.elements} elements."
        ),
    )


def _places_message(survey: PlaceSurvey) -> str:
    """The outcome in figures, including what was not retrieved."""
    summary = survey.category_summary()
    found = [f"{entry['found']} {name}" for name, entry in summary.items() if entry["found"]]
    failed = [name for name, entry in summary.items() if entry["status"] == "failed"]

    worst_name, worst = max(
        (
            (name, entry.get("longest_gap"))
            for name, entry in summary.items()
            if entry.get("longest_gap")
        ),
        key=lambda item: item[1]["length_km"],
        default=(None, None),
    )
    gap = (
        f" Longest {worst_name} gap {worst['length_km']:.1f} km "
        f"(km {worst['from_km']:.0f}-{worst['to_km']:.0f})."
        if worst is not None
        else ""
    )
    missing = f" Not retrieved: {', '.join(failed)}." if failed else ""

    total = len(survey.places)
    return (
        f"{total} place{'' if total == 1 else 's'} along {survey.length_km:.1f} km"
        f"{': ' + ', '.join(found) if found else ''}.{gap}{missing}"
    )


def _place_issues(survey: PlaceSurvey) -> list[Issue]:
    """What the caller has to act on or must not mistake for a fact."""
    issues: list[Issue] = []
    for name, entry in survey.category_summary().items():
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
                        + _gap_coverage_sentence(covering, unknown)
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
    return issues


def _gap_coverage_sentence(covering: Sequence[Mapping[str, Any]], unknown: Sequence[str]) -> str:
    """What else the stretch holds, so a gap in one category reads as one.

    The slice-4 run warned about 43.7 km of dry route as the rider passed a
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
    if unknown:
        parts.append(
            f"Unknown for {', '.join(unknown)}, whose query failed in this run — not empty."
        )
    return " ".join(parts)


# Which categories may answer which kind of stop. Planning guidance rather than
# arithmetic, which is why it lives here at the command line and is overridable
# per call rather than being a table inside ``places``. Water is deliberately
# absent: a four-hundred-metre tap presented as a break is worse than the
# day-level service gap the discovery pass already measures.
DEFAULT_STOP_TARGETS: dict[str, tuple[str, ...]] = {
    "rest": ("rest", "food", "supplies", "attraction"),
    "meal": ("food", "supplies"),
}


def _add_match_stops(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "match-stops",
        "Place every stop of a day: the position, the reach cost and the candidate weight.",
    )
    parser.add_argument(
        "day",
        help=(
            "An evaluate-day response, as written to a file. Its stops are rewritten in "
            "place: one call, one set of arithmetic, rather than a position at a time."
        ),
    )
    parser.add_argument(
        "--stop",
        action="append",
        default=None,
        metavar="FILE",
        help=(
            "A document carrying a 'stops' list, repeatable: a stop a decision placed "
            "rather than the rule -- a researched visit, something the rider asked for -- "
            "in the same shape assemble-day --stops takes. It keeps the place the decision "
            "named and is reported against the same reach budget and candidate weight as a "
            "derived stop, so one call places every stop of the day (D-40). Pass this "
            "call's artifact to assemble-day rather than the documents themselves."
        ),
    )
    parser.add_argument(
        "--places",
        default=None,
        help=(
            "A places.json from find-places-along-route (default: the run's own). A run "
            "that has not searched cannot match, and the refusal says so."
        ),
    )
    parser.add_argument(
        "--reach-budget-m",
        type=float,
        default=DEFAULT_REACH_BUDGET_M,
        help=(
            "What reaching a place may cost a stop, in metres of equivalent riding "
            f"(default: {DEFAULT_REACH_BUDGET_M:.0f}). The cost is "
            f"{OFFSET_COST_WEIGHT:g} x offset_m + {ALONG_ROUTE_COST_WEIGHT:g} x metres "
            "along the route: one budget against one cost, so a candidate is admissible on "
            "the same figure that ranks it. A stop is never moved to find one."
        ),
    )
    parser.add_argument(
        "--target",
        action="append",
        default=None,
        metavar="KIND=CATEGORY[,CATEGORY]",
        help=(
            "Which categories may answer a kind of stop; repeatable. Default: "
            + "; ".join(f"{kind}={','.join(names)}" for kind, names in DEFAULT_STOP_TARGETS.items())
            + ". Water is not a target by default."
        ),
    )
    parser.add_argument(
        "--date",
        default=None,
        metavar="YYYY-MM-DD",
        help=(
            "The day the ride happens, used to read a candidate's own mapped opening_hours "
            "against the hour the rider reaches it (D-40). A mapped closure then orders "
            "that candidate behind an open one and is reported as a lead; without this, a "
            "value selecting by weekday or month is unknown rather than guessed at."
        ),
    )
    parser.add_argument(
        "--research",
        default=None,
        metavar="FILE",
        help=(
            "A merged-candidates file from merge-research (default: the run's own newest, "
            "if it holds one). A candidate the run settled something about carries one more "
            "weight component, which orders the candidates inside the reach budget and buys "
            "no reach. Without one the weight is the candidates' tags alone."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_match_stops)


def _handle_match_stops(args: argparse.Namespace) -> Result:
    run = open_run(args.run)
    try:
        targets = _stop_targets(args.target)
    except ValueError as exc:
        return Result.input_error("match-stops", "stop_target_invalid", str(exc))

    try:
        day = json.loads(Path(args.day).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "match-stops", "day_unreadable", f"Could not read the day response: {exc}"
        )
    # Either the whole envelope or the data it carries, because both are things
    # a caller has in hand and neither is wrong to pass.
    data = day.get("data", day)
    stops = data.get("stops")
    # A day given --stop-minutes derives no stops, and a rider who decided his
    # whole day is exactly that case: the stops are in the --stop documents,
    # and refusing the call cost that day every figure D-40 assigns to this
    # step -- the reach cost, the candidate weight, and the mapped hours read
    # against the hour of arrival. So what is refused is a call with nothing to
    # place at all, in either list.
    if not (isinstance(stops, list) and stops) and not (args.stop or []):
        return Result.input_error(
            "match-stops",
            "day_has_no_stops",
            "That response carries no stops to match, and no --stop document was given. "
            "A day whose stop time was derived places stops along the track; a day given "
            "--stop-minutes places none, so its stops arrive as the documents "
            "assemble-day --stops takes.",
        )

    # The pass this call matched against, named in the response: a stop's
    # position is only re-derivable against the document it was matched in
    # (7d-1).
    places_read = document_read(run, "places", args.places)
    if places_read.path is None:
        return Result.input_error(
            "match-stops",
            "places_unreadable",
            "This run holds no discovery pass, so there is nothing to match against. Run "
            "find-places-along-route first; matching cannot invent what was never searched.",
        )
    try:
        discovered = discovered_places(places_read.path)
    except (OSError, ValueError) as exc:
        return Result.input_error(
            "match-stops",
            "places_unreadable",
            f"Could not read discovered places from {places_read.path}: {exc}. Run "
            "find-places-along-route first; matching cannot invent what was never searched.",
        )

    research_path = (
        Path(args.research) if args.research else research.latest_merged_candidates(run.path)
    )
    weighed = research.Researched.empty()
    if research_path is not None:
        try:
            weighed = research.researched_from(research_path)
        except (OSError, ValueError) as exc:
            return Result.input_error(
                "match-stops",
                "research_unreadable",
                f"Could not read the run's research from {research_path}: {exc}. Matching "
                "without it would weigh the candidates as if nothing had been researched.",
            )

    # The places document and the run's research are tool-written and
    # addressable; a stop document the agent wrote may live elsewhere (D-28).
    outside = inputs_outside(
        run,
        [
            ("places", args.places),
            ("research", args.research),
            *(("stops", name) for name in args.stop or []),
        ],
    )
    containment = outside_run_issues("match-stops", outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues("match-stops", "Nothing was matched.", None, containment)

    documents: list[tuple[str, dict[str, Any]]] = []
    for given in args.stop or []:
        try:
            document = json.loads(Path(given).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return Result.input_error(
                "match-stops",
                "stop_document_unreadable",
                f"Could not read the stop document {given}: {exc}",
            )
        payload = document.get("data", document)
        if not isinstance(payload, dict) or not isinstance(payload.get("stops"), list):
            return Result.input_error(
                "match-stops",
                "stop_document_has_no_stops",
                f"{given} carries no 'stops' list. A decided stop arrives in the same "
                "document assemble-day --stops takes.",
            )
        documents.append((given, payload))

    try:
        ride_date = date.fromisoformat(args.date) if args.date else None
    except ValueError:
        return Result.input_error(
            "match-stops",
            "date_invalid",
            f"Could not read {args.date!r} as a date. Expected YYYY-MM-DD.",
        )

    placed = place_stops(
        data,
        discovered,
        targets,
        decided=documents,
        reach_budget_m=args.reach_budget_m,
        researched=weighed.references,
        date=ride_date,
    )
    matches = placed.matches
    matched = [m for m in matches if m.place is not None]
    weighed_stops = [
        {"stop": m.stop.index, "place": m.place.name if m.place else None}
        for m in matched
        if m.researched
    ] + [
        {"stop": None, "place": decided.stop.get("name")}
        for decided in placed.decided
        if (decided.stop.get("placement") or {}).get("researched")
    ]
    out = dict(data)
    out["stops"] = placed.stops
    out["matching"] = {
        "reach_budget_m": args.reach_budget_m,
        "along_route_cost_weight": ALONG_ROUTE_COST_WEIGHT,
        "offset_cost_weight": OFFSET_COST_WEIGHT,
        "candidate_weights": dict(CANDIDATE_WEIGHTS),
        "targets": {kind: list(names) for kind, names in targets.items()},
        "places": str(places_read.path),
        "places_read": places_read.to_dict(),
        "matched": len(matched),
        "unmatched": len(matches) - len(matched),
        # What the run's own mapped hours said, and about which stops. A reader
        # has to be able to tell a route where every value was unknown from one
        # where the rule was never applied for want of a date.
        "hours": {
            "date": args.date,
            "readings": {
                reading: sum(
                    1
                    for stop in placed.stops
                    if ((stop.get("placement") or {}).get("hours") or {}).get("reading") == reading
                )
                for reading in ("open", "shut", "unknown")
            },
        },
        # The stops the rule never placed, counted apart from the matches: they
        # were not ranked against anything, and counting them as matches would
        # read as the arithmetic having chosen them.
        "decided": [
            {
                "name": decided.stop.get("name"),
                "at_km": decided.stop.get("at_km"),
                "document": decided.document,
                "placement": decided.stop.get("placement"),
            }
            for decided in placed.decided
        ],
        # What research contributed to the ordering, and what it did not: a
        # reader has to be able to tell a run where research changed a choice
        # from one where the rule was never exercised.
        "research": {
            **weighed.to_dict(research_path),
            "weighed_matches": weighed_stops,
        },
    }
    # Four parameters is the case the naming policy was decided on: they go in
    # the document and in its manifest row, and the artifact is numbered, so a
    # rematch at a different reach budget does not destroy the evidence of the
    # first match (7d-1).
    parameters = call_parameters(
        args, "reach_budget_m", "target", "date", "research", "places", "stop"
    )
    out["parameters"] = parameters
    stops_doc = run.write_document(
        "stops",
        out,
        directory="plans",
        discriminator=f"day-{data.get('day', 1)}",
        parameters=parameters,
        derived_from=[
            read.row["path"]
            for read in (places_read,)
            if read.row is not None and read.row.get("path")
        ],
    )
    relative = stops_doc.relative

    decided_clause = (
        f"{len(placed.decided)} stop(s) a decision placed carry what reaching them "
        "costs and what their tags are worth, reported rather than ranked"
        if placed.decided
        else ""
    )
    if matches:
        message = (
            f"{len(matched)} of {len(matches)} rule-placed stops took a discovered place "
            f"within a reach budget of {args.reach_budget_m:.0f} m; "
            f"{len(matches) - len(matched)} stayed a position and say, in cost terms, what "
            f"was searched for" + (f"; {decided_clause}" if decided_clause else "")
        )
    else:
        # A day the rider decided himself. Saying "0 of 0 rule-placed stops"
        # would read as the arithmetic having found nothing, when the rule was
        # never asked: this day's stop time was stated.
        message = (
            f"No stop was placed by the rule -- this day's stop time was stated, so it "
            f"derives none -- and {decided_clause or 'nothing was decided either'}"
        )
    message += f". Written to {relative}."
    return Result.from_issues(
        "match-stops",
        message,
        {**out, "artifact": str(stops_doc.path), "match": stops_doc.number},
        [*placed.issues, *containment],
    )


def _stop_targets(given: list[str] | None) -> dict[str, tuple[str, ...]]:
    """Parse ``--target KIND=CATEGORY[,CATEGORY]``, or return the documented default."""
    if not given:
        return dict(DEFAULT_STOP_TARGETS)
    targets: dict[str, tuple[str, ...]] = {}
    for entry in given:
        kind, _, names = entry.partition("=")
        wanted = tuple(name.strip() for name in names.split(",") if name.strip())
        if not kind.strip() or not wanted:
            raise ValueError(f"Expected KIND=CATEGORY[,CATEGORY], got {entry!r}.")
        unknown = [name for name in wanted if name not in CATEGORIES]
        if unknown:
            raise ValueError(
                f"Unknown categor{'y' if len(unknown) == 1 else 'ies'} {', '.join(unknown)} "
                f"in {entry!r}. Known: {', '.join(sorted(CATEGORIES))}."
            )
        targets[kind.strip()] = wanted
    return targets


# --- §3.1: resolve-stops and save-stop-candidates (D-55) --------------------


def _add_resolve_stops(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "resolve-stops",
        "Resolve the stops the rider named against a discovery pass, from the agent's readings.",
    )
    parser.add_argument(
        "readings",
        help=(
            "The agent's reading of every mandatory_stops line, and of each locked_decisions "
            "line it read as a stop, each line quoted verbatim. See schema --model "
            "stop-readings."
        ),
    )
    parser.add_argument(
        "--request",
        default=None,
        help="A request record in the run (default: the run's newest).",
    )
    parser.add_argument(
        "--places",
        default=None,
        help="A discovery pass in the run (default: the run's newest).",
    )
    parser.add_argument(
        "--reach-budget-m",
        type=float,
        default=DEFAULT_REACH_BUDGET_M,
        help=(
            "The budget a kilometre the rider gave is measured against, in metres of "
            f"equivalent riding (D-31; default: {DEFAULT_REACH_BUDGET_M:.0f})."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_resolve_stops)


def _add_save_stop_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "save-stop-candidates",
        "Record the agent's or the rider's choice for stop candidates resolve-stops wrote.",
    )
    parser.add_argument(
        "candidates_draft",
        metavar="draft",
        help=(
            "The stop-candidates version revised, edited: every candidate handed back, "
            "readings unchanged, outcomes as decided. A place is refilled from the pass by "
            "its OSM reference. See schema --model stop-candidates."
        ),
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The candidates version revised (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_save_stop_candidates)


def _read_draft(command: str, path: str, model: Any) -> Any:
    """The agent's draft, or the input error that says why it is not one."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(command, "draft_unreadable", f"Could not read {path}: {exc}")
    payload = document.get("data", document) if isinstance(document, dict) else document
    return model.model_validate(payload)


def _read_request(
    command: str, run: Run, given: str | None
) -> tuple[DocumentRead, TripRequest] | Result:
    read = document_read(run, "request-record", given)
    if read.path is None:
        return Result.input_error(
            command,
            "request_missing",
            "This run holds no request record, so there is no line to resolve. Run "
            "save-request first.",
        )
    try:
        record = RequestRecord.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            command, "request_unreadable", f"Could not read the request record {read.path}: {exc}"
        )
    return read, record.request


def _read_pass(
    command: str, run: Run, given: str | Path | None
) -> tuple[DocumentRead, list] | Result:
    read = document_read(run, "places", given)
    if read.path is None:
        return Result.input_error(
            command,
            "places_unreadable",
            "This run holds no discovery pass, so there is nothing to resolve a stop against. "
            "Run find-places-along-route first.",
        )
    try:
        return read, discovered_places(read.path).places
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            command,
            "places_unreadable",
            f"Could not read discovered places from {read.path}: {exc}",
        )


def _newer_request(run: Run, read: DocumentRead) -> str | None:
    """The run's newest request record, where it is not the one read."""
    newest = run.latest_document("request-record")
    if newest is None or read.row is None or newest.get("path") == read.row.get("path"):
        return None
    return str(newest.get("path"))


def _write_candidates(
    command: str,
    run: Run,
    resolution: Resolution,
    *,
    request_read: DocumentRead,
    places_read: DocumentRead,
    reach_budget_m: float,
    parameters: dict[str, Any],
    derived_from: list[str],
    lead: str,
    extra: Mapping[str, Any],
) -> Result:
    if resolution.refused:
        return Result.from_issues(
            command,
            f"Refused: {resolution.issues[0].message} Nothing was written.",
            None,
            resolution.issues,
        )
    document = StopCandidates(
        request_record=str((request_read.row or {}).get("path")),
        places=str((places_read.row or {}).get("path")),
        reach_budget_m=reach_budget_m,
        candidates=resolution.candidates,
    )
    written = run.write_revision(
        "stop-candidates",
        document.model_dump(mode="json"),
        directory="stops",
        parameters=parameters,
        derived_from=derived_from,
    )
    counts = resolution.counts()
    message = (
        f"{lead} {len(resolution.candidates)} line(s): {counts['place']} matched a place, "
        f"{counts['position']} a position, {counts['unresolved']} unresolved"
        + (
            " -- each with the options it considered, for the agent or the rider to settle"
            if counts["unresolved"]
            else ""
        )
        + f". Written to {written.relative}."
    )
    data = {
        **resolution.to_dict(),
        "path": str(written.path),
        "version": written.number,
        "request_record": request_read.to_dict(),
        "places_read": places_read.to_dict(),
        "reach_budget_m": reach_budget_m,
        **extra,
    }
    return Result.from_issues(command, message, data, resolution.issues)


def _handle_resolve_stops(args: argparse.Namespace) -> Result:
    command = "resolve-stops"
    run = open_run(args.run)
    readings = _read_draft(command, args.readings, StopReadings)
    if isinstance(readings, Result):
        return readings

    outside = inputs_outside(run, [("request", args.request), ("places", args.places)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was resolved.", None, containment)

    request = _read_request(command, run, args.request)
    if isinstance(request, Result):
        return request
    request_read, trip = request
    found = _read_pass(command, run, args.places)
    if isinstance(found, Result):
        return found
    places_read, places = found

    resolution = resolve_stops(
        readings.readings,
        trip,
        places,
        reach_budget_m=args.reach_budget_m,
        newer_request=_newer_request(run, request_read),
    )
    return _write_candidates(
        command,
        run,
        resolution,
        request_read=request_read,
        places_read=places_read,
        reach_budget_m=args.reach_budget_m,
        # The readings live outside the run by design, as save-request's draft
        # does, so they are a parameter of the call and not a `derived_from`.
        parameters=call_parameters(args, "readings", "request", "places", "reach_budget_m"),
        derived_from=[
            str(read.row["path"]) for read in (request_read, places_read) if read.row is not None
        ],
        lead="Resolved",
        extra={},
    )


def _handle_save_stop_candidates(args: argparse.Namespace) -> Result:
    command = "save-stop-candidates"
    run = open_run(args.run)
    draft = _read_draft(command, args.candidates_draft, StopCandidates)
    if isinstance(draft, Result):
        return draft

    outside = inputs_outside(run, [("stop-candidates", args.candidates)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was revised.", None, containment)

    previous_read = document_read(run, "stop-candidates", args.candidates)
    if previous_read.path is None or previous_read.row is None:
        return Result.input_error(
            command,
            "stop_candidates_missing",
            "This run holds no stop candidates to revise. Run resolve-stops first.",
        )
    try:
        previous = StopCandidates.model_validate_json(
            previous_read.path.read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as exc:
        return Result.input_error(
            command,
            "stop_candidates_unreadable",
            f"Could not read the stop candidates {previous_read.path}: {exc}",
        )

    # A revision is resolved against what the version it supersedes read: a
    # newer request or pass is a new resolve-stops call, not a revision.
    request = _read_request(command, run, str(run.path / previous.request_record))
    if isinstance(request, Result):
        return request
    request_read, trip = request
    found = _read_pass(command, run, run.path / previous.places)
    if isinstance(found, Result):
        return found
    places_read, places = found

    resolution = revise_candidates(
        previous,
        draft,
        trip,
        places,
        newer_request=_newer_request(run, request_read),
    )
    before = {c.candidate_id: c.outcome for c in previous.candidates}
    return _write_candidates(
        command,
        run,
        resolution,
        request_read=request_read,
        places_read=places_read,
        reach_budget_m=previous.reach_budget_m,
        parameters=call_parameters(args, "candidates_draft", "candidates"),
        derived_from=[previous.request_record, previous.places, str(previous_read.row["path"])],
        lead="Revised",
        extra={
            "supersedes": str(previous_read.row["path"]),
            # Which outcomes the draft changed, read off the two versions rather
            # than declared by the agent.
            "revised": [
                after.candidate_id
                for after in resolution.candidates
                if after.outcome != before[after.candidate_id]
            ],
        },
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_find_places(subparsers)
    _add_match_stops(subparsers)
    _add_resolve_stops(subparsers)
    _add_save_stop_candidates(subparsers)
