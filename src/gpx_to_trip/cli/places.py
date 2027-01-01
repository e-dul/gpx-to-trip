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

from gpx_to_trip.cli.parsing import (
    add_ascent_threshold_option,
    add_bin_km_option,
    add_command,
    add_run_option,
)
from gpx_to_trip.cli.support import call_parameters, contact_issues, progress
from gpx_to_trip.constants.network import DEFAULT_ENDPOINT, DEFAULT_QUERY_BUDGET
from gpx_to_trip.constants.places import (
    CARRY_PARAMETERS,
    CATEGORIES,
    DEFAULT_GAP_WARNING_KM,
    DEFAULT_QUERY_FORM,
    DEFAULT_SEGMENT_KM,
    FIRST_GROUP,
    MINOR_KIND_DESCRIPTIONS,
    MINOR_KIND_NAMES,
    QUERY_FORMS,
    SECOND_GROUP,
    TagGroup,
)
from gpx_to_trip.discovery import (
    answer_age_s,
    answer_category,
    carried_results,
    carries,
    category_geometry,
    discarded_issues,
    nothing_retrieved,
    place_issues,
    search_categories,
    select_categories,
    water_source_names,
)
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.models.sources import Source
from gpx_to_trip.overpass import (
    Hold,
    OverpassError,
    OverpassIncomplete,
    broad_queries,
    category_share,
    fetch_cached,
    filter_count,
    group_queries,
)
from gpx_to_trip.overpass_cache import FileCache, cache_key
from gpx_to_trip.place_rules import searched_categories, set_aside_counts
from gpx_to_trip.recorded import from_environment
from gpx_to_trip.route_table import route_bins
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.reading import discovery_register, newest_request, read_discovered
from gpx_to_trip.survey import (
    category_summary,
    detail_dict,
    survey_dict,
    water_summary,
)
from gpx_to_trip.types.network import Chunk, FetchResult, GroupQuery
from gpx_to_trip.types.places import CategoryAnswer, CategoryResult, PlaceSurvey, Searched
from gpx_to_trip.types.result import Result
from gpx_to_trip.types.runs import Document
from gpx_to_trip.utils.geo import (
    DEFAULT_PROFILE_BIN_KM,
    Point,
    TrackIndex,
    elevation_profile,
    path_length_m,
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
        reads="the track, the run's newest request and pass, .cache/overpass/",
        writes=(
            "places/query-*, raw-*, places-<NNN>.json, route-bins-<NNN>.json, sources-<NNN>.json"
        ),
        decisions="D-10, D-11, D-20–D-23, D-27, D-35, D-50, D-51, D-73, D-83, D-84",
    )
    parser.add_argument("gpx", help="Path to the GPX file.")
    parser.add_argument(
        "--radius",
        action="append",
        default=[],
        metavar="CATEGORY=METRES",
        help="Override one category's search radius. Repeatable.",
    )
    add_bin_km_option(parser, PROFILE_PLACES_BIN_KM, "the per-bin counts")
    add_ascent_threshold_option(
        parser,
        "It is read for the saved route table: pass the figure the route step used, or the "
        "table's terrain will not match the profile.",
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
        "--segment-km",
        type=float,
        default=DEFAULT_SEGMENT_KM,
        help=(
            "Route kilometres per rectangle queried: each stretch's bounding box, padded "
            f"by the category's radius (default: {DEFAULT_SEGMENT_KM:g}). One value applies "
            "to every category searched."
        ),
    )
    parser.add_argument(
        "--query-budget",
        type=int,
        default=DEFAULT_QUERY_BUDGET,
        help=(
            "Overpass statements per request, one per exact tag filter per rectangle "
            f"(default: {DEFAULT_QUERY_BUDGET}). How much route a request covers is "
            "derived from this and the segment length, so a category with more filters "
            "is split into more requests over the same track."
        ),
    )
    parser.add_argument(
        "--query-form",
        choices=QUERY_FORMS,
        default=DEFAULT_QUERY_FORM,
        help=(
            "exact: a request per category, every value named. broad: a request per group of "
            "the first pass, its shared keys asked with any value and sorted here; fewer "
            "requests, more data. mixed: the first group broad, the rest exact, as each was "
            "fastest. The places are the same but for a few mapped as outlines. "
            f"Default: {DEFAULT_QUERY_FORM}."
        ),
    )
    parser.add_argument(
        "--first-group",
        action="store_true",
        help=(
            f"Search only {', '.join(FIRST_GROUP)}: what a first proposal needs. The same call "
            f"without it then adds {' and '.join(SECOND_GROUP)}, and what the request asks for, "
            "in a new pass that carries this one."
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
    parser.add_argument(
        "--print-queries",
        action="store_true",
        help=(
            "Return the queries this call would ask and stop: nothing is sent and nothing is "
            "written. What the cache would answer is not checked."
        ),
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
        first_group=args.first_group,
    )
    categories = select_categories(wanted, args.radius)
    # The minor kinds the request keeps; every other is set aside (D-84).
    kept_kinds = [
        name
        for name in (request.preferences.extra_categories if request is not None else [])
        if name in MINOR_KIND_NAMES
    ]
    carried, carried_from = _carried(run, args, kept_kinds)
    if args.print_queries:
        return _unsent(args, track.points, categories, list(carried))

    evidence = _Evidence(
        [*([carried_from] if carried_from else []), *([request_path] if request_path else [])]
    )
    found = _search(run, args, track, categories, carried, evidence, kept_kinds)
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
    places_doc, sources_doc = _write_pass(
        run, args, survey, found, evidence.paths, carried_from, kept_kinds
    )
    data = survey_dict(survey)
    data["detail"] = {
        "path": str(places_doc.path),
        "pass": places_doc.number,
        "count": len(survey.places),
        "sources": str(sources_doc.path),
        "parameters": places_doc.row["parameters"],
        "derived_from": places_doc.row["derived_from"],
    }
    data["route_bins"] = _write_route_bins(args, run, track.points, results, places_doc)
    data["left_out"] = _left_out(results)

    return Result.from_issues(
        "find-places-along-route",
        _places_message(survey)
        + _set_aside_sentence(results)
        + _fetch_sentence(evidence.fetch_log, len(carried), carried_from),
        data,
        [
            *place_issues(survey),
            *discarded_issues(found.discarded),
            *contact_issues(run, sent=evidence.asked_a_server),
        ],
    )


def _unsent(
    args: argparse.Namespace,
    points: Sequence[Point],
    categories: Mapping[str, Any],
    carried: Sequence[str],
) -> Result:
    """The queries the call would ask, in order, with nothing sent or written."""
    distances_m = TrackIndex(points).distances_m
    queries, printed = [], set()
    to_ask = {name: c for name, c in categories.items() if name not in carried}
    for name, requests in _planned(args, points, distances_m, to_ask).items():
        for request in requests:
            if request.query in printed:
                continue
            printed.add(request.query)
            queries.append(
                {
                    "category": name,
                    **({"categories": list(request.shared_by)} if request.shared_by else {}),
                    "group": request.group.name,
                    "chunk": request.chunk.index,
                    "from_km": round(request.chunk.from_km, 3),
                    "to_km": round(request.chunk.to_km, 3),
                    "query": request.query,
                }
            )
    return Result.from_issues(
        "find-places-along-route",
        f"{len(queries)} queries, none sent and nothing written.",
        {"endpoint": args.endpoint, "carried": list(carried), "queries": queries},
        [],
    )


def _planned(
    args: argparse.Namespace,
    points: Sequence[Point],
    distances_m: Sequence[float],
    categories: Mapping[str, Any],
) -> dict[str, list[GroupQuery]]:
    """Each category's requests, in the form asked; what is fetched on demand always exact."""
    segments = {
        name: category_geometry(category, points, distances_m, segment_km=args.segment_km)
        for name, category in categories.items()
    }
    # Each tag group is chunked from its own filter count (D-24).
    planned = {
        name: group_queries(category, segments[name], query_budget=args.query_budget)
        for name, category in categories.items()
    }
    for group in QUERY_FORMS[args.query_form]:
        together = {name: categories[name] for name in group if name in categories}
        # One category alone shares no request, so it is asked exactly.
        if len(together) > 1:
            planned.update(broad_queries(together, segments, args.query_budget))
    return planned


@dataclass
class _Evidence:
    """What a call wrote and timed as it searched."""

    # What the pass's own document is derived from, in the order it was
    # written: the pass it carries, the request, every query sent and every
    # answer kept.
    paths: list[str]
    # The queries the server answered without finishing (D-50).
    unfinished: set[str] = field(default_factory=set)
    # Per category this call fetched, each chunk's (cached, age s, elapsed s):
    # what the message says came from the cache and what was queried.
    fetch_log: dict[str, list[tuple[bool, float, float]]] = field(default_factory=dict)

    def log_fetch(
        self, name: str, request: GroupQuery, cached: bool, age_s: float, elapsed_s: float
    ) -> None:
        """One request's answer, for each category it asks; its time counted once, for ``name``."""
        for asked in request.shared_by or (name,):
            took = elapsed_s if asked == name else 0.0
            self.fetch_log.setdefault(asked, []).append((cached, age_s, took))

    @property
    def asked_a_server(self) -> bool:
        return any(not cached for chunks in self.fetch_log.values() for cached, _, _ in chunks)


def _search(
    run: Run,
    args: argparse.Namespace,
    track: Any,
    categories: dict[str, Any],
    carried: dict[str, tuple[CategoryResult, list[Source]]],
    evidence: _Evidence,
    kept_kinds: Sequence[str],
) -> Searched:
    """The pass's categories, each fetched one asked through the run's cache and kept in it."""
    # A replay answers below the cache, which is off for it (D-100).
    replay = from_environment()
    replayed = (
        {
            "transport": replay.overpass,
            "status": replay.status,
            "sleep": replay.sleep,
            "clock": replay.clock,
        }
        if replay is not None
        else {}
    )
    cache = None if replay is not None else _places_cache(args, run)
    # Named before the first query: a run under another --runs-dir shares
    # nothing with the warm cache, and only the timings would show it.
    if cache is not None:
        progress(f"Overpass cache: {cache.root.resolve()}")
    else:
        progress(f"Overpass cache: off ({'a replay' if replay is not None else '--no-cache'})")
    # One server answers every query of the pass, so its wait holds them all.
    hold = Hold()
    # Built once: every place of every category is positioned against it.
    index = TrackIndex(track.points)

    to_ask = {name: c for name, c in categories.items() if name not in carried}
    planned = _planned(args, track.points, index.distances_m, to_ask)
    # A broad request is sent for the first of its categories and kept for the rest.
    shared: dict[str, FetchResult | str] = {}

    def fetch(name: str, category: Any) -> CategoryAnswer:
        answer = answered(name, category, planned[name])
        if evidence.unfinished.isdisjoint(r.query for r in planned[name] if r.shared_by):
            return answer
        # Too much for one request: this category is asked alone, exactly.
        segments = category_geometry(
            category, track.points, index.distances_m, segment_km=args.segment_km
        )
        return answered(name, category, group_queries(category, segments, args.query_budget))

    def answered(name: str, category: Any, requests: Sequence[GroupQuery]) -> CategoryAnswer:
        in_group = Counter(request.group.name for request in requests)

        def ask(request: GroupQuery) -> FetchResult | str:
            if not request.shared_by:
                return send(request)
            if request.query not in shared:
                shared[request.query] = send(request)
            held = shared[request.query]
            if isinstance(held, str):
                return held
            return category_share(held, category, request.chunk.boxes)

        def send(request: GroupQuery) -> FetchResult | str:
            return _ask(
                run,
                args,
                name,
                category,
                request,
                in_group[request.group.name],
                cache,
                replayed,
                evidence,
                hold,
            )

        return answer_category(
            name,
            category,
            requests,
            ask,
            index=index,
            endpoint=args.endpoint,
            segment_km=args.segment_km,
            kept_kinds=kept_kinds,
        )

    return search_categories(categories, carried, fetch)


def _ask(
    run: Run,
    args: argparse.Namespace,
    name: str,
    category: Any,
    request: GroupQuery,
    of: int,
    cache: FileCache | None,
    replayed: dict[str, Any],
    evidence: _Evidence,
    hold: Hold,
) -> FetchResult | str:
    """Send one request, keep its query and its answer in the run, and log it.

    Returns the answer, or the error as text where the request failed.
    """
    group, chunk, query = request.group, request.chunk, request.query
    together = {"categories": list(request.shared_by)} if request.shared_by else {}
    # The query and the answer are the pass's evidence, numbered per
    # call like everything else it writes: a second pass adds its own
    # and the first one's stays readable (D-43).
    evidence.paths.append(
        _keep(run, "query", query, name, group, chunk, suffix=".overpassql", **together)
    )
    progress(
        f"{group.name}: querying km {chunk.from_km:.0f}-{chunk.to_km:.0f} "
        f"({chunk.index}/{of}), {len(chunk.boxes)} rectangles "
        f"within {category.radius_m:.0f} m"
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
                **together,
                "chunk": chunk.index,
                "from_km": round(chunk.from_km, 3),
                "to_km": round(chunk.to_km, 3),
                "gpx": args.gpx,
            },
            attempts=attempts,
            hold=hold,
            **replayed,
        )
    except OverpassError as exc:
        elapsed = time_module.perf_counter() - started
        if isinstance(exc, OverpassIncomplete):
            evidence.unfinished.add(query)
        progress(f"{group.name}: failed after {elapsed:.0f}s: {exc}")
        evidence.log_fetch(name, request, False, 0.0, elapsed)
        _log_query(run, args, name, category, request, elapsed, attempts, error=exc)
        return str(exc)
    elapsed = time_module.perf_counter() - started
    age_s = answer_age_s(answer.cached, answer.retrieved_at)
    evidence.log_fetch(name, request, answer.cached, age_s, elapsed)
    progress(
        f"{group.name}: {answer.elements} elements in {elapsed:.0f}s"
        + (f" (cached {_age_phrase(answer)})" if answer.cached else "")
    )
    _log_query(run, args, name, category, request, elapsed, attempts, answer=answer)
    evidence.paths.append(
        _keep(
            run,
            "raw",
            answer.body,
            name,
            group,
            chunk,
            endpoint=args.endpoint,
            cached=answer.cached,
            **together,
        )
    )
    return answer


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
    found: Searched,
    evidence: Sequence[str],
    carried_from: str | None,
    kept_kinds: Sequence[str],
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
        # Left out where exact, the one form of every pass written before there were others.
        **({"query_form": args.query_form} if args.query_form != "exact" else {}),
        # Still to be completed by the next call, which a reader has to know (D-84).
        **({"first_group": True} if args.first_group else {}),
        # The minor kinds the request kept; every other was set aside (D-84).
        "kept_kinds": ",".join(kept_kinds),
    }
    places_doc = run.write_document(
        "places",
        detail_dict(survey),
        directory="places",
        parameters=parameters,
        derived_from=evidence,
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
    run: Run, args: argparse.Namespace, kept_kinds: Sequence[str]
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
    return carried_results(document, places, register, kept_kinds), str(row["path"])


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
    request: GroupQuery,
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
    group, chunk, query = request.group, request.chunk, request.query
    fields: dict[str, Any] = {
        "category": name,
        **({"categories": list(request.shared_by)} if request.shared_by else {}),
        "group": group.name,
        "chunk": chunk.index,
        "from_km": round(chunk.from_km, 3),
        "to_km": round(chunk.to_km, 3),
        "boxes": len(chunk.boxes),
        # What the chunk count was chosen against: one statement per tag
        # filter per rectangle (D-24).
        "statements": query.count("\n  nwr")
        if request.shared_by
        else len(chunk.boxes) * filter_count(group),
        "radius_m": category.radius_m,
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
    summary = category_summary(survey)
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


def _left_out(results: Sequence[CategoryResult]) -> list[dict[str, Any]]:
    """What the pass leaves out unless the request asks, each with what it holds (D-84).

    The categories not searched, then the minor kinds set aside with their
    count: what §1's first summary says in one line, from the code rather
    than from the procedure.
    """
    unsearched = [
        {"name": r.name, "kind": "not_searched", "description": CATEGORIES[r.name].description}
        for r in results
        if not r.searched
    ]
    counts: dict[str, int] = {}
    for result in results:
        for kind, count in set_aside_counts(result).items():
            counts[kind] = counts.get(kind, 0) + count
    aside = [
        {
            "name": kind,
            "kind": "set_aside",
            "description": MINOR_KIND_DESCRIPTIONS[kind],
            "count": counts[kind],
        }
        for kind in MINOR_KIND_NAMES
        if kind in counts
    ]
    return unsearched + aside


def _set_aside_sentence(results: Sequence[CategoryResult]) -> str:
    """The minor kinds set aside, by name and count, for the message (D-84)."""
    aside = [entry for entry in _left_out(results) if entry["kind"] == "set_aside"]
    if not aside:
        return ""
    named = ", ".join(f"{entry['count']} {entry['name']}" for entry in aside)
    return f" Set aside unless asked for: {named}."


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
    row = water_summary(survey)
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
