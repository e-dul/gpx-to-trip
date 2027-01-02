"""The subcommand that asks a discovery pass what lies near a position, or where a rider can resupply."""

from __future__ import annotations

import argparse
import json
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_places_option, add_run_option
from gpx_to_trip.constants.research import FUNNELS
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS, STRETCH_BREAK_KM
from gpx_to_trip.discovery import check_categories, places_answer, query_span, stretch_view
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.reading import newest_request, outside_run_issues, read_discovered
from gpx_to_trip.survey import kind_tags
from gpx_to_trip.types.result import Result
from gpx_to_trip.utils.geo import Point, haversine_m

__all__ = ["add_subcommands"]


# How many tag values a cut query-places message names. The message is what
# the event log keeps, so it is kept to a line; the data carries the rest.
BREAKDOWN_IN_MESSAGE = 8


# The services a stretch is rolled up over by default: funnel B's.
SERVICE_CATEGORIES: tuple[str, ...] = FUNNELS["research-services"].categories


def _tag_filter(text: str) -> tuple[str, str | None]:
    key, _, value = text.partition("=")
    return key, value or None


def _coordinate(text: str) -> Point:
    """``LAT,LON`` in degrees, refused where it is not a position on the globe."""
    try:
        lat, lon = (float(part) for part in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not LAT,LON in degrees") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise argparse.ArgumentTypeError(f"{text!r} is outside the range of LAT,LON in degrees")
    return Point(lat, lon)


def _service_stretches(args: argparse.Namespace, run: Run) -> Result:
    """Where along the route a rider can resupply, and where not (D-67).

    A view over the route bins (D-23), read at the rider's checkpoint beside
    their ``resupply_every``: *km 0-30: 4 shops; km 30-64: none*
    (``discovery.stretch_view``).
    """
    command = "query-places"
    if args.name or args.tag or args.ref or args.near or args.at_km is not None:
        return Result.input_error(
            command,
            "query_stretches_and_filters",
            "--stretches rolls up every place of its categories; --name, --tag, --ref, --near "
            "and --at-km ask about places, so give one or the other.",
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


def _add_query_places(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "query-places",
        "List the places a discovery pass found, by category, stretch, point, name, id or tag.",
        reads="a pass (--places), the route bins with --stretches, the request",
        writes="nothing",
        decisions="D-02c, D-55, D-86, D-88",
    )
    add_places_option(parser)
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
        help=(
            "A point on the route: where the list is cut, the places quickest to reach stay, "
            "and of two with one detour the nearest to it (D-86)."
        ),
    )
    parser.add_argument(
        "--within-km",
        type=float,
        default=None,
        help=(
            "With --at-km: how far along the route either side of it to look. With --near: how "
            "far around it, in a straight line."
        ),
    )
    parser.add_argument(
        "--near",
        type=_coordinate,
        default=None,
        metavar="LAT,LON",
        help=(
            "A coordinate, with --within-km: the places around it, each with its from_near_m. "
            "Write a negative latitude as --near=LAT,LON."
        ),
    )
    parser.add_argument(
        "--ref",
        action="append",
        default=None,
        help="A place by its id, as node/123 (repeatable: a place matching any).",
    )
    parser.add_argument(
        "--name",
        action="append",
        default=None,
        help=(
            "Words a place's name contains, folded for case and diacritics (repeatable: "
            "a place matching any)."
        ),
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
    near, refs = args.near, list(dict.fromkeys(args.ref or []))
    from_km, to_km = query_span(args.at_km, args.within_km, args.from_km, args.to_km, near)
    request, _ = newest_request(run)
    answer = places_answer(
        discovered.places,
        categories=categories,
        from_km=from_km,
        to_km=to_km,
        names=list(args.name or []),
        tags=list(args.tag or []),
        at_km=args.at_km,
        speed_kmh=request.rider.avg_speed_kmh if request is not None else None,
        limit=MAX_REPORTED_ITEMS,
        refs=refs,
        near=near,
        near_m=args.within_km * 1000.0 if near is not None else 0.0,
    )
    # An id the pass does not hold at all, apart from one another filter left out.
    held = {place.place_ref for place in discovered.places}
    absent = [ref for ref in refs if ref not in held]
    matched, listed, breakdown, cut = answer.matched, answer.listed, answer.breakdown, answer.cut
    speed = answer.speed_kmh
    message = f"{len(matched)} place(s) match"
    if cut:
        named = ", ".join(f"{pair} {n}" for pair, n in breakdown[:BREAKDOWN_IN_MESSAGE])
        more = len(breakdown) - BREAKDOWN_IN_MESSAGE
        message += (
            f", the {len(listed)} {'nearest' if near is not None else 'quickest to reach'} "
            f"listed along the route. By tag: {named}"
            + (f" and {more} more" if more > 0 else "")
            + "; narrow with --tag"
        )
    message += "."
    if absent:
        message += f" Not in this pass: {', '.join(absent)}."
    data = {
        "places_read": read.to_dict(),
        "filters": {
            "categories": categories,
            "from_km": from_km,
            "to_km": to_km,
            "at_km": args.at_km,
            "near": {"lat": near.lat, "lon": near.lon} if near is not None else None,
            "within_km": args.within_km,
            "refs": refs,
            "names": list(args.name or []),
            "tags": [f"{k}={v}" if v is not None else k for k, v in args.tag or []],
        },
        "counts": {"matched": len(matched), "listed": len(listed)},
        "refs_absent": absent,
        # Every match counted, not only the listed ones; empty where nothing
        # was cut. Capped like any list a response carries, the cut declared.
        "breakdown": [{"tag": pair, "count": n} for pair, n in breakdown[:MAX_REPORTED_ITEMS]],
        "breakdown_omitted": max(0, len(breakdown) - MAX_REPORTED_ITEMS),
        # The discovery source each listed category cites, so a brief or a
        # plan stop names it without reading the register (D-41).
        "source_ids": {
            key: list(discovered.source_ids.get(key, []))
            for key in [
                *sorted({place.category for place, _ in listed}),
                # A place looked up by name rests on its own (D-123).
                *sorted({p.place_ref for p, _ in listed if p.place_ref in discovered.source_ids}),
            ]
        },
        "detour_speed_kmh": speed,
        "places": [
            {
                # No address or contact: the worker's, not the planner's (D-79).
                "ref": place.place_ref,
                **{k: v for k, v in place.to_dict().items() if k != "contact"},
                # What kind of place it is, as --tag takes it, and its hours as written.
                "kind": kind_tags(place),
                "opening_hours": place.tags.get("opening_hours"),
                # Out and back in minutes, a straight-line lower bound (D-86).
                "detour_min": round(detour, 1),
                **(
                    {"from_near_m": round(haversine_m(near, Point(place.lat, place.lon)), 1)}
                    if near is not None
                    else {}
                ),
            }
            for place, detour in listed
        ],
    }
    return Result.from_issues(command, message, data, [])


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_query_places(subparsers)
