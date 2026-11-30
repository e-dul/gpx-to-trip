"""The subcommands that discover places along a route and match stops to them.

That includes §3.1: the stops the rider named, resolved against a discovery
pass (`resolve-stops`, `save-stop-candidates`, D-55).
"""

from __future__ import annotations

import argparse
import json
import time as time_module
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ..discovery import (
    CARRY_PARAMETERS,
    answer_age_s,
    carried_results,
    carries,
    category_geometry,
    category_result,
    check_categories,
    discarded_issues,
    nothing_retrieved,
    overpass_source,
    place_issues,
    places_answer,
    query_span,
    select_categories,
    stretch_view,
    water_source_names,
)
from ..geo import (
    DEFAULT_ASCENT_THRESHOLD_M,
    DEFAULT_PROFILE_BIN_KM,
    Point,
    TrackIndex,
    elevation_profile,
    path_length_m,
)
from ..gpx_io import load_track
from ..models.request import RequestRecord, TripRequest
from ..models.sources import Source
from ..models.stops import StopCandidates, StopReadings
from ..overpass import (
    DEFAULT_ENDPOINT,
    DEFAULT_QUERY_BUDGET,
    Chunk,
    FetchResult,
    OverpassError,
    OverpassIncomplete,
    fetch_cached,
    filter_count,
    group_queries,
)
from ..overpass_cache import FileCache, cache_key
from ..places import CATEGORIES, CategoryResult, TagGroup, searched_categories
from ..ranking import FUNNELS
from ..recorded import from_environment
from ..request import line_successors
from ..resolve import (
    Resolution,
    check_candidate,
    minutes_source_issues,
    parse_place_ref,
    read_lines,
    resolve_stops,
    revise_candidates,
    revised_ids,
    settled,
    settled_outcome,
    stop_window_km,
)
from ..result import Result
from ..route import MAX_REPORTED_ITEMS
from ..route_table import STRETCH_BREAK_KM, density_bins_from_rows, route_bins
from ..runs import Document, DocumentRead, Run, document_read, inputs_outside, open_run
from ..stages import route_windows
from ..survey import (
    DEFAULT_GAP_WARNING_KM,
    QUERY_RADIUS_FLOOR_M,
    VERTEX_SPACING_FRACTION,
    PlaceSurvey,
    place_from_element,
    query_radius_for,
)
from .support import (
    add_command,
    add_run_option,
    call_parameters,
    discovery_register,
    newest_request,
    outside_run_issues,
    progress,
    read_discovered,
    run_sources,
)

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
    track = load_track(args.gpx)
    run = open_run(args.run)
    # What is searched is the request's, never a flag's (D-84):
    # the first pass always, and what the run's newest request adds to it.
    request, request_path = newest_request(run)
    wanted = searched_categories(
        request.days if request is not None else None,
        request.preferences.extra_categories if request is not None else [],
        has_request=request is not None,
    )
    categories = select_categories(wanted, args.radius)
    carried, carried_from = _carried(run, args)

    # A replay answers below the cache, which is off for it (D-100).
    replay = from_environment()
    replayed = (
        {"transport": replay.overpass, "sleep": replay.sleep, "clock": replay.clock}
        if replay is not None
        else {}
    )
    cache = None if replay is not None else _places_cache(args, run)
    # Built once: every place of every category is positioned against it.
    index = TrackIndex(track.points)
    route_distances_m = index.distances_m

    results: list[CategoryResult] = []
    sources: list[Source] = []
    discarded: dict[str, int] = {}
    # What the pass's own document is derived from, in the order it was
    # written: the pass it carries, the request, every query sent and every
    # answer kept.
    evidence: list[str] = [
        *([carried_from] if carried_from else []),
        *([request_path] if request_path else []),
    ]
    fetched: list[str] = []
    # Per category this call fetched, each chunk's (cached, age s, elapsed s):
    # what the message says came from the cache and what was queried.
    fetch_log: dict[str, list[tuple[bool, float, float]]] = {}
    for name in CATEGORIES:
        if name in carried:
            # The previous pass answered it with the same parameters: carried,
            # not asked again.
            result, carried_sources = carried[name]
            results.append(result)
            sources.extend(carried_sources)
            continue
        if name not in categories:
            results.append(
                CategoryResult(
                    name=name,
                    radius_m=CATEGORIES[name].radius_m,
                    places=None,
                    searched=False,
                )
            )
            continue
        category = categories[name]
        fetched.append(name)
        spacing_m, query_radius_m, line, line_km = category_geometry(
            category, track.points, route_distances_m, vertex_spacing_m=args.vertex_spacing_m
        )
        # Each tag group is chunked from its own filter count (D-24).
        requests = group_queries(
            category, line, line_km, radius_m=query_radius_m, query_budget=args.query_budget
        )
        in_group = Counter(request.group.name for request in requests)
        places = []
        failure: str | None = None
        for request in requests:
            group, chunk, query = request.group, request.chunk, request.query
            # The query and the answer are the pass's evidence, numbered per
            # call like everything else it writes: a second pass adds its own
            # and the first one's stays readable (D-43).
            evidence.append(
                run.write_document(
                    "query",
                    text=query,
                    directory="places",
                    discriminator=f"{group.name}-{chunk.index}",
                    suffix=".overpassql",
                    parameters={"category": name, "chunk": chunk.index},
                ).relative
            )
            progress(
                f"{group.name}: querying km {chunk.from_km:.0f}-{chunk.to_km:.0f} "
                f"({chunk.index}/{in_group[group.name]}), {len(chunk.line)} points "
                f"within {query_radius_m:.0f} m"
                + (
                    f", kept within {category.radius_m:.0f} m"
                    if query_radius_m > category.radius_m
                    else ""
                )
            )
            started = time_module.perf_counter()
            attempts: list[dict[str, str]] = []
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
                    attempts=attempts,
                    **replayed,
                )
            except OverpassError as exc:
                # The whole category is given up on: a category answered for
                # part of the route would report gaps that are artefacts of the
                # missing chunk rather than of the route.
                elapsed = time_module.perf_counter() - started
                progress(f"{group.name}: failed after {elapsed:.0f}s: {exc}")
                fetch_log.setdefault(name, []).append((False, 0.0, elapsed))
                _log_query(
                    run, args, name, category, group, chunk, query, elapsed, attempts, error=exc
                )
                failure = str(exc)
                break
            elapsed = time_module.perf_counter() - started
            age_s = answer_age_s(answer.cached, answer.retrieved_at)
            fetch_log.setdefault(name, []).append((answer.cached, age_s, elapsed))
            progress(
                f"{group.name}: {answer.elements} elements in {elapsed:.0f}s"
                + (f" (cached {_age_phrase(answer)})" if answer.cached else "")
            )
            _log_query(
                run, args, name, category, group, chunk, query, elapsed, attempts, answer=answer
            )
            evidence.append(
                run.write_document(
                    "raw",
                    text=answer.body,
                    directory="places",
                    discriminator=f"{group.name}-{chunk.index}",
                    parameters={
                        "category": name,
                        "chunk": chunk.index,
                        "endpoint": args.endpoint,
                        "cached": answer.cached,
                    },
                ).relative
            )
            sources.append(
                overpass_source(
                    args.endpoint,
                    name,
                    group.name,
                    chunk.index,
                    answer.retrieved_at,
                    answer.elements,
                )
            )
            places.extend(
                place
                for element in answer.parsed["elements"]
                if (place := place_from_element(element, name, category.tags, index)) is not None
            )

        result, unasked = category_result(
            name,
            category,
            places,
            failure=failure,
            spacing_m=spacing_m,
            query_radius_m=query_radius_m,
        )
        if unasked:
            discarded[name] = unasked
        results.append(result)

    error = nothing_retrieved(results)
    if error is not None:
        return Result.input_error(
            "find-places-along-route",
            "overpass_unreachable",
            "No category could be retrieved, so nothing is known about places along this "
            f"route: {error}",
            detail={"endpoint": args.endpoint},
        )
    searched = [result for result in results if result.searched]

    survey = PlaceSurvey(
        length_km=path_length_m(track.points) / 1000.0,
        bin_km=args.bin_km,
        endpoint=args.endpoint,
        results=results,
        gap_warning_km=args.gap_warning_km,
    )

    # The pass is a numbered call, and the figures that distinguish it are in
    # the document's row rather than in its name (D-43, D-45). A second search
    # of the same run is another pass beside this one, not a replacement of it,
    # which is what lifted D-22's refusal.
    parameters = {
        **call_parameters(args, "gpx", *CARRY_PARAMETERS, "bin_km", "gap_warning_km", "refresh"),
        # What this pass holds and how it came by each: searched, fetched by
        # this call, or carried from the pass named.
        "categories": ",".join(result.name for result in searched),
        "fetched": ",".join(fetched),
        "carried_from": carried_from,
    }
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
    table = _write_route_bins(args, run, track.points, results, places_doc)
    data["route_bins"] = table

    return Result.from_issues(
        "find-places-along-route",
        _places_message(survey) + _fetch_sentence(fetch_log, len(carried), carried_from),
        data,
        [
            *place_issues(survey),
            *discarded_issues(discarded, categories),
        ],
    )


def _write_route_bins(
    args: argparse.Namespace,
    run: Run,
    points: Sequence[Point],
    results: Sequence[CategoryResult],
    places_doc: Document,
) -> dict[str, Any]:
    """Write the joined per-bin table, and say where it went.

    The terrain is recomputed here from the same track with the same function
    the route step uses, rather than read out of ``route/profile-*.json`` or
    joined into it. Reading it would make this step depend on an earlier one
    having run; writing into it would be one step overwriting evidence it did
    not produce, which is D-22 one step out. Recomputing costs a pass over the
    points and cannot drift from the profile as long as the threshold matches,
    which is why the threshold is recorded in the table.
    """
    profile = elevation_profile(
        points, bin_km=args.route_bin_km, threshold_m=args.ascent_threshold_m
    )
    # No pacing: discovery runs beside §1, often before the request exists, so
    # the trip's pace is applied where the request is known (D-23).
    table = route_bins(
        profile.bins,
        results,
        bin_km=profile.bin_km,
        length_km=profile.length_km,
        ascent_threshold_m=profile.threshold_m,
    )
    # Numbered by call rather than keyed by the track: the track is one of the
    # parameters in the row, and two passes over the same track differ by the
    # figures beside it, not by its name (D-43).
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
    }


def _carried(
    run: Run, args: argparse.Namespace
) -> tuple[dict[str, tuple[CategoryResult, list[Source]]], str | None]:
    """The categories the run's newest pass already answered, to carry into this one.

    Only where that pass searched the same track with the same parameters
    (``discovery.carries``); ``--refresh`` carries nothing. The second return
    is the carried pass's path, None where nothing is carried.
    """
    row = run.latest_document("places")
    current = {name: getattr(args, name, None) for name in ("gpx", *CARRY_PARAMETERS)}
    if row is None or args.refresh or not carries(row.get("parameters") or {}, current):
        return {}, None
    path = run.path / str(row["path"])
    document = json.loads(path.read_text(encoding="utf-8"))
    try:
        register = [Source.model_validate(entry) for entry in discovery_register(run, path)]
    except ValueError:
        register = []
    places = read_discovered(run, path).places
    return carried_results(document, places, register), str(row["path"])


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
    group: TagGroup,
    chunk: Chunk,
    query: str,
    elapsed_s: float,
    attempts: Sequence[Mapping[str, str]],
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

    ``attempts`` is every request the query took, in order, with its outcome:
    without it an answer after a 504 logged as one that came first time. A hit
    took none.

    A refused answer (D-50) also carries the server's ``remark`` and
    ``rejected_elements``, the count that came back and was discarded. The
    count is what says whether truncated answers happen at all, which is the
    evidence any rule softer than refusal would have to rest on.
    """
    fields: dict[str, Any] = {
        "category": name,
        "group": group.name,
        "chunk": chunk.index,
        "from_km": round(chunk.from_km, 3),
        "to_km": round(chunk.to_km, 3),
        "vertices": len(chunk.line),
        # What the server's run time is actually bound by, and what the chunk
        # count was chosen against: one ``around`` per tag filter per vertex.
        "statements": len(chunk.line) * filter_count(group),
        "radius_m": category.radius_m,
        "query_radius_m": query_radius_for(category.radius_m),
        "digest": cache_key(args.endpoint, query)[:12],
        "duration_ms": round(elapsed_s * 1000.0, 1),
        "attempts": list(attempts),
    }
    if answer is None:
        fields.update(status="failed", error=str(error), cached=False, age_s=0.0)
        if isinstance(error, OverpassIncomplete):
            fields.update(remark=error.remark, rejected_elements=error.partial_elements)
    else:
        fields.update(
            status="empty" if answer.elements == 0 else "ok",
            cached=answer.cached,
            age_s=round(answer_age_s(answer.cached, answer.retrieved_at), 1),
            elements=answer.elements,
            response_bytes=len(answer.body),
        )
    try:
        run.append_event("overpass_query", **fields)
    except OSError:
        # The response is already in hand; losing the log line is reported by
        # the tool_call record that follows, and must not fail the query.
        pass


def _age_phrase(answer: FetchResult) -> str:
    """The age of a cache hit, for the progress line a person is watching."""
    hours = answer_age_s(answer.cached, answer.retrieved_at) / 3600.0
    if hours < 1.0:
        return "minutes ago"
    if hours < 48.0:
        return f"{hours:.0f} h ago"
    return f"{hours / 24.0:.0f} days ago"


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
    # Not asked for, which is neither a failure nor nothing found (D-04).
    unasked = [name for name, entry in summary.items() if entry["status"] == "not_searched"]
    missing += f" Not searched: {', '.join(unasked)}." if unasked else ""

    total = len(survey.places)
    return (
        f"{total} place{'' if total == 1 else 's'} along {survey.length_km:.1f} km"
        f"{': ' + ', '.join(found) if found else ''}.{gap}{_water_sentence(survey)}{missing}"
    )


def _fetch_sentence(
    log: Mapping[str, Sequence[tuple[bool, float, float]]], carried: int, carried_from: str | None
) -> str:
    """What the call fetched, as the message says it (D-84).

    A category whose every chunk came from the cache is *from cache*, with the
    entries' age range; one with any chunk sent to the endpoint is *queried*,
    with the time its chunks took. The per-chunk lines and ``events.jsonl``
    hold the detail; this is what an agent reads, and a pass it calls cached
    must have sent nothing.
    """
    cached = {name: chunks for name, chunks in log.items() if all(c for c, _, _ in chunks)}
    queried = {name: chunks for name, chunks in log.items() if name not in cached}
    parts = []
    if cached:
        ages = [age for chunks in cached.values() for _, age, _ in chunks]
        low, high = _age_words(min(ages)), _age_words(max(ages))
        parts.append(f"{len(cached)} from cache ({low if low == high else f'{low}-{high}'} old)")
    if queried:
        seconds = sum(elapsed for chunks in queried.values() for _, _, elapsed in chunks)
        parts.append(f"{len(queried)} queried ({seconds:.0f} s)")
    if carried:
        parts.append(f"{carried} carried from {carried_from}")
    total = len(log) + carried
    if not total:
        return ""
    return f" {total} categor{'y' if total == 1 else 'ies'}: {', '.join(parts)}."


def _age_words(seconds: float) -> str:
    """A cache entry's age in the unit a reader compares by."""
    hours = seconds / 3600.0
    if hours < 1.0:
        return "under 1 h"
    if hours < 48.0:
        return f"{hours:.0f} h"
    return f"{hours / 24.0:.0f} days"


def _water_sentence(survey: PlaceSurvey) -> str:
    """The water row as the message says it (D-35)."""
    row = survey.water_summary()
    if row is None or not row["answered_from"]:
        return ""
    worst = row["longest_gap"]
    sentence = f" Water: from {water_source_names(row['answered_from'])}" + (
        f", longest gap {worst['length_km']:.1f} km" if worst is not None else ""
    )
    if row["water_points"] == "not_searched":
        sentence += ", water points not searched"
    return sentence + "."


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
            "line it read as a stop, each line named by its candidate_id from save-request's "
            "stop_lines. See schema --model stop-readings --example."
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
        return read, read_discovered(run, read.path).places
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            command,
            "places_unreadable",
            f"Could not read discovered places from {read.path}: {exc}",
        )


def _pass_windows(run: Run, places_read: DocumentRead) -> list[Any]:
    """The pass's labelled D-27 windows, from the route-bins table built from it.

    What a town's extent is read from (D-83). Empty where the
    pass has no table, and a town's places are then those near its node.
    """
    if places_read.path is None or places_read.row is None:
        return []
    built = [
        row
        for row in run.documents("route-bins")
        if places_read.row.get("path") in (row.get("derived_from") or [])
    ]
    if not built:
        return []
    try:
        rows = json.loads((run.path / str(built[-1]["path"])).read_text(encoding="utf-8"))["bins"]
    except (OSError, ValueError, KeyError):
        return []
    return route_windows(density_bins_from_rows(rows), read_discovered(run, places_read.path))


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
    window_km: float | None,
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
        window_km=window_km,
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
        "window_km": window_km,
        **extra,
    }
    return Result.from_issues(command, message, data, resolution.issues)


def _previous_candidates(
    command: str, run: Run
) -> tuple[DocumentRead | None, StopCandidates | None] | Result:
    """The run's newest stop candidates, whose decided outcomes a new call keeps.

    None where the run holds none yet. An unreadable version is refused rather
    than skipped: skipping it would drop its decisions in silence (D-55).
    """
    read = document_read(run, "stop-candidates")
    if read.path is None:
        return None, None
    try:
        previous = StopCandidates.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return Result.input_error(
            command,
            "stop_candidates_unreadable",
            f"Could not read the previous stop candidates {read.path}, whose decisions this "
            f"call keeps: {exc}",
        )
    return read, previous


def _line_successors(
    command: str, run: Run, previous: StopCandidates | None, request_read: DocumentRead
) -> dict[tuple[str, str], str] | Result:
    """Where each line the previous stop candidates read went, by the request versions' edits.

    The versions after the one ``previous`` read, up to the one this call
    reads, each name the lines they edit (``replaces``, D-55). None between
    them, or a version read that is not newer, follows nothing.
    """
    if previous is None or request_read.row is None:
        return {}
    rows = sorted(run.documents("request-record"), key=lambda row: row.get("number") or 0)
    paths = [str(row.get("path")) for row in rows]
    if previous.request_record not in paths or str(request_read.row.get("path")) not in paths:
        return {}
    start = paths.index(previous.request_record)
    end = paths.index(str(request_read.row.get("path")))
    records = []
    for path in paths[start + 1 : end + 1]:
        try:
            text = (run.path / path).read_text(encoding="utf-8")
            records.append(RequestRecord.model_validate_json(text))
        except (OSError, ValueError) as exc:
            return Result.input_error(
                command,
                "request_unreadable",
                f"Could not read the request record {path}, whose edits say which line a "
                f"decided stop is now: {exc}",
            )
    return line_successors(records)


def _handle_resolve_stops(args: argparse.Namespace) -> Result:
    command = "resolve-stops"
    run = open_run(args.run)
    drafts = _read_draft(command, args.readings, StopReadings)
    if isinstance(drafts, Result):
        return drafts

    outside = inputs_outside(run, [("request", args.request), ("places", args.places)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was resolved.", None, containment)

    request = _read_request(command, run, args.request)
    if isinstance(request, Result):
        return request
    request_read, trip = request
    readings, unread = read_lines(drafts.readings, trip)
    held, _ = run_sources(run)
    refused = unread or minutes_source_issues(readings, held)
    if refused:
        return Result.from_issues(command, "Nothing was resolved.", None, refused)
    found = _read_pass(command, run, args.places)
    if isinstance(found, Result):
        return found
    places_read, places = found
    found_previous = _previous_candidates(command, run)
    if isinstance(found_previous, Result):
        return found_previous
    previous_read, previous = found_previous

    successors = _line_successors(command, run, previous, request_read)
    if isinstance(successors, Result):
        return successors

    resolution = resolve_stops(
        readings,
        trip,
        places,
        newer_request=_newer_request(run, request_read),
        previous=previous,
        successors=successors,
        windows=_pass_windows(run, places_read),
    )
    return _write_candidates(
        command,
        run,
        resolution,
        request_read=request_read,
        places_read=places_read,
        window_km=stop_window_km(trip),
        # The readings live outside the run by design, as save-request's draft
        # does, so they are a parameter of the call and not a `derived_from`.
        parameters=call_parameters(args, "readings", "request", "places"),
        derived_from=[
            str(read.row["path"])
            for read in (request_read, places_read, previous_read)
            if read is not None and read.row is not None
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
    revised = _revised_version(command, run, args.candidates)
    if isinstance(revised, Result):
        return revised
    previous_read, previous = revised
    return _save_revision(
        command,
        run,
        previous_read,
        previous,
        draft,
        call_parameters(args, "candidates_draft", "candidates"),
    )


def _revised_version(
    command: str, run: Run, given: str | None
) -> tuple[DocumentRead, StopCandidates] | Result:
    """The stop-candidates version a revision supersedes: the one named, or the newest."""
    outside = inputs_outside(run, [("stop-candidates", given)])
    containment = outside_run_issues(command, outside, str(run.path))
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(command, "Nothing was revised.", None, containment)

    previous_read = document_read(run, "stop-candidates", given)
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
    return previous_read, previous


def _save_revision(
    command: str,
    run: Run,
    previous_read: DocumentRead,
    previous: StopCandidates,
    draft: StopCandidates,
    parameters: dict[str, Any],
) -> Result:
    """Write ``draft`` as the revision of ``previous``, through revise_candidates' checks."""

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
    return _write_candidates(
        command,
        run,
        resolution,
        request_read=request_read,
        places_read=places_read,
        window_km=previous.window_km,
        parameters=parameters,
        derived_from=[previous.request_record, previous.places, str(previous_read.row["path"])],
        lead="Revised",
        extra={
            "supersedes": str(previous_read.row["path"]),
            # Which outcomes the draft changed, read off the two versions rather
            # than declared by the agent.
            "revised": revised_ids(previous, resolution.candidates),
        },
    )


def _add_settle_stop(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "settle-stop",
        "Settle one stop line to a discovered place or a position, revising the stop candidates.",
    )
    parser.add_argument("candidate_id", help="The candidate resolve-stops assigned to the line.")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument(
        "--place",
        default=None,
        help="A place of the discovery pass, as TYPE/ID (node/123, way/45, relation/6).",
    )
    where.add_argument(
        "--position",
        type=float,
        default=None,
        help="A kilometre along the route, for a line no single place answers.",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="With --place: the category, where the pass holds the object under several.",
    )
    parser.add_argument(
        "--candidates",
        default=None,
        help="The candidates version revised (default: the run's newest).",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_settle_stop)


def _handle_settle_stop(args: argparse.Namespace) -> Result:
    """One line's outcome changed, the rest of the version carried as it was (D-55).

    The same revision ``save-stop-candidates`` makes from a whole edited
    document, through the same checks: the place is refilled from the pass by
    its reference, and the outcome is marked decided so a later
    ``resolve-stops`` keeps it (D-55).
    """
    command = "settle-stop"
    run = open_run(args.run)
    revised = _revised_version(command, run, args.candidates)
    if isinstance(revised, Result):
        return revised
    previous_read, previous = revised
    version = str(previous_read.row["path"])
    check_candidate(previous, args.candidate_id, version)
    place = parse_place_ref(args.place) if args.place is not None else None
    places: list = []
    if place is not None and args.position is None:
        found = _read_pass(command, run, run.path / previous.places)
        if isinstance(found, Result):
            return found
        places = found[1]
    outcome = settled_outcome(
        place=place,
        position=args.position,
        category=args.category,
        places=places,
        pass_name=previous.places,
    )
    draft = settled(previous, args.candidate_id, outcome, version)
    return _save_revision(
        command,
        run,
        previous_read,
        previous,
        draft,
        call_parameters(args, "candidate_id", "place", "position", "category", "candidates"),
    )


def _tag_filter(text: str) -> tuple[str, str | None]:
    key, _, value = text.partition("=")
    return key, value or None


# How many tag values a cut query-places message names. The message is what
# the event log keeps, so it is kept to a line; the data carries the rest.
BREAKDOWN_IN_MESSAGE = 8


def _add_query_places(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "query-places",
        "List the places a discovery pass found, by category, stretch, name or tag.",
    )
    parser.add_argument(
        "--places",
        default=None,
        help="A discovery pass in the run (default: the run's newest).",
    )
    parser.add_argument(
        "--category",
        action="append",
        default=None,
        help="A category to list (repeatable; default: every category).",
    )
    parser.add_argument("--from-km", type=float, default=None, help="Start of the stretch.")
    parser.add_argument("--to-km", type=float, default=None, help="End of the stretch.")
    parser.add_argument(
        "--at-km",
        type=float,
        default=None,
        help="A point on the route: places are ranked by D-31's reach cost from it.",
    )
    parser.add_argument(
        "--within-km",
        type=float,
        default=None,
        help="With --at-km: how far along the route either side of it to look.",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="Words a place's name contains, folded for case and diacritics.",
    )
    parser.add_argument(
        "--tag",
        action="append",
        default=None,
        type=_tag_filter,
        help="KEY or KEY=VALUE a place's kept tags carry (repeatable, all must hold).",
    )
    parser.add_argument(
        "--stretches",
        action="store_true",
        help=(
            "Roll the route bins up into stretches that hold a service and stretches that "
            "hold none, with the rider's resupply_every beside them (default categories: "
            "food, supplies, water)."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_places)


def _handle_query_places(args: argparse.Namespace) -> Result:
    """The places of one pass that answer the filters, without the pass read whole."""
    command = "query-places"
    run = open_run(args.run)
    if args.stretches:
        return _service_stretches(args, run)
    outside = inputs_outside(run, [("places", args.places)])
    if any(row["severity"] == "error" for row in outside):
        return Result.from_issues(
            command, "Nothing was read.", None, outside_run_issues(command, outside, str(run.path))
        )
    read = document_read(run, "places", args.places)
    if read.path is None:
        return Result.input_error(
            command,
            "places_unreadable",
            "This run holds no discovery pass. Run find-places-along-route first.",
        )
    try:
        discovered = read_discovered(run, read.path)
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            command, "places_unreadable", f"Could not read the pass {read.path}: {exc}"
        )
    categories = list(args.category or [])
    check_categories(categories)
    from_km, to_km = query_span(args.at_km, args.within_km, args.from_km, args.to_km)
    request, _ = newest_request(run)
    answer = places_answer(
        discovered.places,
        categories=categories,
        from_km=from_km,
        to_km=to_km,
        name=args.name,
        tags=list(args.tag or []),
        at_km=args.at_km,
        speed_kmh=request.rider.avg_speed_kmh if request is not None else None,
        limit=MAX_REPORTED_ITEMS,
    )
    matched, listed, breakdown, cut = answer.matched, answer.listed, answer.breakdown, answer.cut
    speed = answer.speed_kmh
    message = f"{len(matched)} place(s) match"
    if cut:
        named = ", ".join(f"{pair} {n}" for pair, n in breakdown[:BREAKDOWN_IN_MESSAGE])
        more = len(breakdown) - BREAKDOWN_IN_MESSAGE
        message += (
            f", the {len(listed)} quickest to reach listed along the route. By tag: {named}"
            + (f" and {more} more" if more > 0 else "")
            + "; narrow with --tag"
        )
    message += "."
    data = {
        "places_read": read.to_dict(),
        "filters": {
            "categories": categories,
            "from_km": from_km,
            "to_km": to_km,
            "at_km": args.at_km,
            "name": args.name,
            "tags": [f"{k}={v}" if v is not None else k for k, v in args.tag or []],
        },
        "matched": len(matched),
        "listed": len(listed),
        # Every match counted, not only the listed ones; empty where nothing
        # was cut. Capped like any list a response carries, the cut declared.
        "breakdown": [{"tag": pair, "count": n} for pair, n in breakdown[:MAX_REPORTED_ITEMS]],
        "breakdown_omitted": max(0, len(breakdown) - MAX_REPORTED_ITEMS),
        # The discovery source each listed category cites, so a brief or a
        # plan stop names it without reading the register (D-41).
        "source_ids": {
            name: list(discovered.source_ids.get(name, []))
            for name in sorted({place.category for place, _ in listed})
        },
        "detour_speed_kmh": speed,
        "places": [
            {
                **{k: v for k, v in place.to_dict().items() if k not in ("lat", "lon")},
                # Out and back in minutes, a straight-line lower bound (D-86).
                "detour_min": round(detour, 1),
            }
            for place, detour in listed
        ],
    }
    return Result.from_issues(command, message, data, [])


# The services a stretch is rolled up over by default: funnel B's.
SERVICE_CATEGORIES: tuple[str, ...] = FUNNELS["research-services"].categories


def _service_stretches(args: argparse.Namespace, run: Run) -> Result:
    """Where along the route a rider can resupply, and where not (D-67).

    A view over the route bins (D-23), read at the rider's checkpoint beside
    their ``resupply_every``: *km 0-30: 4 shops; km 30-64: none*
    (``discovery.stretch_view``).
    """
    command = "query-places"
    if args.name or args.tag or args.at_km is not None:
        return Result.input_error(
            command,
            "query_stretches_and_filters",
            "--stretches rolls up every place of its categories; --name, --tag and --at-km "
            "ask about places, so give one or the other.",
        )
    categories = list(args.category or SERVICE_CATEGORIES)
    check_categories(categories)
    read = document_read(run, "route-bins")
    if read.path is None:
        return Result.input_error(
            command,
            "route_bins_missing",
            "This run holds no route-bins table, which the stretches are rolled up from. "
            "find-places-along-route writes one where the track carries elevations.",
        )
    try:
        table = json.loads(read.path.read_text(encoding="utf-8"))
        table["bins"]
    except (OSError, ValueError, KeyError) as exc:
        return Result.input_error(
            command, "route_bins_unreadable", f"Could not read {read.path}: {exc}"
        )
    request, request_path = newest_request(run)
    rhythm = request.preferences.resupply_every if request is not None else None
    view = stretch_view(
        table,
        categories,
        from_km=args.from_km,
        to_km=args.to_km,
        every=rhythm.every if rhythm is not None else None,
        speed_kmh=request.rider.avg_speed_kmh if request else None,
    )
    stretches = view.stretches

    def line(stretch: Any) -> str:
        held = ", ".join(f"{n} {c}" for c, n in stretch.counts.items() if n)
        return f"km {stretch.from_km:g}-{stretch.to_km:g}: {held or 'none'}"

    message = (
        "; ".join(line(s) for s in stretches[:BREAKDOWN_IN_MESSAGE])
        + (
            f"; and {len(stretches) - BREAKDOWN_IN_MESSAGE} more"
            if len(stretches) > BREAKDOWN_IN_MESSAGE
            else ""
        )
        + (f". Not searched: {', '.join(view.not_searched)}" if view.not_searched else "")
        + (
            f". Failed, so unknown rather than absent: {', '.join(view.failed)}"
            if view.failed
            else ""
        )
    ).removeprefix(". ")
    data = {
        "route_bins_read": read.to_dict(),
        "categories": view.categories,
        "not_searched": view.not_searched,
        "failed": view.failed,
        "break_km": STRETCH_BREAK_KM,
        "resupply_every": view.every.model_dump(exclude_none=True) if view.every else None,
        "resupply_every_km": view.every_km,
        "resupply_speed_kmh": view.speed_kmh,
        "request_record": request_path,
        "stretches": [s.to_dict() for s in stretches[:MAX_REPORTED_ITEMS]],
        "stretches_omitted": max(0, len(stretches) - MAX_REPORTED_ITEMS),
        "longest_without": view.longest_without,
        "note": (
            "Counts are what discovery found within each category's radius per kilometre "
            "(D-23), not what is in reach or open on the ride date."
        ),
    }
    return Result.from_issues(
        command, message or "No route bins in the span.", data, view.over_issues()
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_find_places(subparsers)
    _add_query_places(subparsers)
    _add_resolve_stops(subparsers)
    _add_save_stop_candidates(subparsers)
    _add_settle_stop(subparsers)
