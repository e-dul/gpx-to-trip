"""The subcommand that discovers places along a route (`find-places-along-route`)."""

from __future__ import annotations

import argparse
import json
import time as time_module
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..discovery import (
    CARRY_PARAMETERS,
    answer_age_s,
    carried_results,
    carries,
    category_geometry,
    category_result,
    discarded_issues,
    nothing_retrieved,
    overpass_source,
    place_issues,
    select_categories,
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
from ..models.sources import Source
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
from ..recorded import from_environment
from ..result import Result
from ..route_table import route_bins
from ..runs import Document, Run, open_run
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
    progress,
    read_discovered,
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

    found = _search(run, args, track, categories, carried, carried_from, request_path)
    results = found.results
    error = nothing_retrieved(results)
    if error is not None:
        return Result.input_error(
            "find-places-along-route",
            "overpass_unreachable",
            "No category could be retrieved, so nothing is known about places along this "
            f"route: {error}",
            detail={"endpoint": args.endpoint},
        )

    survey = PlaceSurvey(
        length_km=path_length_m(track.points) / 1000.0,
        bin_km=args.bin_km,
        endpoint=args.endpoint,
        results=results,
        gap_warning_km=args.gap_warning_km,
    )
    places_doc, sources_doc = _write_pass(run, args, survey, found, carried_from)
    data = survey.to_dict()
    data["detail"] = {
        "path": str(places_doc.path),
        "pass": places_doc.number,
        "count": len(survey.places),
        "sources": str(sources_doc.path),
        "parameters": places_doc.row["parameters"],
        "derived_from": places_doc.row["derived_from"],
    }
    data["route_bins"] = _write_route_bins(args, run, track.points, results, places_doc)

    return Result.from_issues(
        "find-places-along-route",
        _places_message(survey) + _fetch_sentence(found.fetch_log, len(carried), carried_from),
        data,
        [
            *place_issues(survey),
            *discarded_issues(found.discarded, categories),
        ],
    )


@dataclass
class _Search:
    """What a pass has gathered so far: each category's answer and the evidence behind it."""

    results: list[CategoryResult] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    discarded: dict[str, int] = field(default_factory=dict)
    # What the pass's own document is derived from, in the order it was
    # written: the pass it carries, the request, every query sent and every
    # answer kept.
    evidence: list[str] = field(default_factory=list)
    fetched: list[str] = field(default_factory=list)
    # Per category this call fetched, each chunk's (cached, age s, elapsed s):
    # what the message says came from the cache and what was queried.
    fetch_log: dict[str, list[tuple[bool, float, float]]] = field(default_factory=dict)


def _search(
    run: Run,
    args: argparse.Namespace,
    track: Any,
    categories: dict[str, Any],
    carried: dict[str, tuple[CategoryResult, list[Source]]],
    carried_from: str | None,
    request_path: str | None,
) -> _Search:
    """Every category of the pass: carried from the previous one, skipped, or fetched."""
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

    found = _Search(
        evidence=[
            *([carried_from] if carried_from else []),
            *([request_path] if request_path else []),
        ]
    )
    for name in CATEGORIES:
        if name in carried:
            # The previous pass answered it with the same parameters: carried,
            # not asked again.
            result, carried_sources = carried[name]
            found.results.append(result)
            found.sources.extend(carried_sources)
            continue
        if name not in categories:
            found.results.append(
                CategoryResult(
                    name=name,
                    radius_m=CATEGORIES[name].radius_m,
                    places=None,
                    searched=False,
                )
            )
            continue
        found.fetched.append(name)
        _fetch_category(run, args, name, categories[name], track, index, cache, replayed, found)
    return found


def _fetch_category(
    run: Run,
    args: argparse.Namespace,
    name: str,
    category: Any,
    track: Any,
    index: TrackIndex,
    cache: FileCache | None,
    replayed: dict[str, Any],
    found: _Search,
) -> None:
    """Query every chunk of one category and add its answer, or its failure, to ``found``."""
    spacing_m, query_radius_m, line, line_km = category_geometry(
        category, track.points, index.distances_m, vertex_spacing_m=args.vertex_spacing_m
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
        found.evidence.append(_keep(run, "query", query, name, group, chunk, suffix=".overpassql"))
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
            found.fetch_log.setdefault(name, []).append((False, 0.0, elapsed))
            _log_query(run, args, name, category, group, chunk, query, elapsed, attempts, error=exc)
            failure = str(exc)
            break
        elapsed = time_module.perf_counter() - started
        age_s = answer_age_s(answer.cached, answer.retrieved_at)
        found.fetch_log.setdefault(name, []).append((answer.cached, age_s, elapsed))
        progress(
            f"{group.name}: {answer.elements} elements in {elapsed:.0f}s"
            + (f" (cached {_age_phrase(answer)})" if answer.cached else "")
        )
        _log_query(run, args, name, category, group, chunk, query, elapsed, attempts, answer=answer)
        found.evidence.append(
            _keep(
                run,
                "raw",
                answer.body,
                name,
                group,
                chunk,
                endpoint=args.endpoint,
                cached=answer.cached,
            )
        )
        found.sources.append(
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
        found.discarded[name] = unasked
    found.results.append(result)


def _keep(
    run: Run,
    kind: str,
    text: str,
    category: str,
    group: TagGroup,
    chunk: Chunk,
    suffix: str = ".json",
    **extra: Any,
) -> str:
    """One query or one answer, saved as the pass's evidence; its path in the run."""
    return run.write_document(
        kind,
        text=text,
        directory="places",
        discriminator=f"{group.name}-{chunk.index}",
        suffix=suffix,
        parameters={"category": category, "chunk": chunk.index, **extra},
    ).relative


def _write_pass(
    run: Run,
    args: argparse.Namespace,
    survey: PlaceSurvey,
    found: _Search,
    carried_from: str | None,
) -> tuple[Document, Document]:
    """Save the pass and the register of the sources it rests on."""
    searched = [result for result in found.results if result.searched]
    # The pass is a numbered call, and the figures that distinguish it are in
    # the document's row rather than in its name (D-43, D-45). A second search
    # of the same run is another pass beside this one, not a replacement of it,
    # which is what lifted D-22's refusal.
    parameters = {
        **call_parameters(args, "gpx", *CARRY_PARAMETERS, "bin_km", "gap_warning_km", "refresh"),
        # What this pass holds and how it came by each: searched, fetched by
        # this call, or carried from the pass named.
        "categories": ",".join(result.name for result in searched),
        "fetched": ",".join(found.fetched),
        "carried_from": carried_from,
    }
    places_doc = run.write_document(
        "places",
        survey.detail_dict(),
        directory="places",
        parameters=parameters,
        derived_from=found.evidence,
    )
    sources_doc = run.write_document(
        "sources",
        [source.model_dump(mode="json") for source in found.sources],
        directory="places",
        derived_from=[places_doc.relative],
    )
    return places_doc, sources_doc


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


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_find_places(subparsers)
