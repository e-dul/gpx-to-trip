"""The prefetch-references command: fetch the ranked candidates' own references (D-80)."""

from __future__ import annotations

import argparse
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.prefetching import search_ahead, switched_off, write_prefetch
from gpx_to_trip.cli.support import DAY_OPTION_HELP, call_parameters
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.prefetch.fetch import alternatives_searched, chosen, ranking_lang
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.ranking import likely_first_day
from gpx_to_trip.steps.reading import day_ranking, read_model
from gpx_to_trip.types.result import Result

__all__ = ["add_subcommands"]


def _add_prefetch(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "prefetch-references",
        "Fetch the ranked candidates' own Wikipedia and website references (the prefetch, D-80).",
        reads=(
            "a day's newest ranking, the run's earlier prefetches, the request record (the "
            "route's country, for a chain's homepage); --early: the newest pass, request and "
            "outline"
        ),
        writes="workers/prefetch/*, workers/prefetch-<NNN>.json; --early: nothing in the run",
        decisions="D-80, D-101",
    )
    parser.add_argument("--day", type=int, default=1, help=DAY_OPTION_HELP)
    parser.add_argument(
        "--lang",
        default=None,
        help=(
            "The Wikipedia a wikidata-only candidate is read in (default: the language most "
            "of the ranking's wikipedia tags use, else en)."
        ),
    )
    when = parser.add_mutually_exclusive_group()
    when.add_argument(
        "--part",
        choices=("picks", "alternatives"),
        default=None,
        help=(
            "picks: all but the alternatives Wikipedia has to be searched for, which is what "
            "the planner waits for. alternatives: those alone, their searches giving way to "
            "any the planner waits for. The two can run at once (default: both, in one call)."
        ),
    )
    when.add_argument(
        "--early",
        action="store_true",
        help=(
            "Before any day is chosen: search Wikipedia for the sights with no article link "
            "day 1 is likely to show, the whole route on a single day, else day 1 of the first "
            "outline that misses none of the rider's preferences. The answers are kept beside the runs for the prefetch to find; "
            "nothing is fetched into the run, and it gives way to every other search."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_prefetch)


def _handle_prefetch(args: argparse.Namespace) -> Result:
    """Fetch what research reads of each topic, carrying what the run already holds."""
    command = "prefetch-references"
    run = open_run(args.run)
    if switched_off():
        return Result.ok(
            command,
            "The prefetch is off in this session: nothing was fetched. Research opens the "
            "references itself.",
            {"prefetch": "off"},
        )
    if args.early:
        return _early(run, args)
    read = day_ranking(run, args.day)
    if read.path is None:
        return Result.input_error(
            command,
            "ranking_missing",
            f"This run holds no ranking of day {args.day}. Run rank-candidates --day "
            f"{args.day} first.",
        )
    ranking = read_model(
        read.path, CandidateRanking, "ranking_unreadable", f"the ranking {read.path}"
    )
    lang = args.lang or ranking_lang(ranking)
    picked, geosearch, skipped = chosen(ranking, lang)
    later = alternatives_searched(ranking, geosearch)
    part = {"part": args.part} if args.part else {}
    left = {}
    if args.part == "picks":
        picked = [p for p in picked if p.ref not in later]
        geosearch -= later
        left = {"alternatives_left": len(later)}
    elif args.part == "alternatives":
        if not later:
            return Result.ok(
                command,
                f"Day {args.day} has no alternative to search Wikipedia for: nothing was fetched.",
                {**part, "made": 0, "ranking_read": read.to_dict()},
            )
        picked = [p for p in picked if p.ref in later]
        geosearch = later
        skipped = []
    written = write_prefetch(
        run,
        picked,
        geosearch=geosearch,
        lang=lang,
        ranking=str(read.row["path"]) if read.row else str(read.path),
        ranking_version=ranking.version,
        skipped=skipped,
        parameters={**call_parameters(args), "lang": lang, **part},
        planner_waits=args.part != "alternatives",
    )
    return Result.from_issues(
        command,
        written.message(len(picked))
        + (f" {len(later)} alternatives are left to their own part." if left and later else ""),
        {**written.data(len(picked)), **part, **left, "ranking_read": read.to_dict()},
        written.issues,
    )


def _early(run: Run, args: argparse.Namespace) -> Result:
    """Search ahead for the day 1 the run is likely to choose, into the cache alone (D-80c)."""
    if args.day != 1:
        return Result.input_error(
            args.command,
            "invalid_arguments",
            f"--early searches for day 1, not day {args.day}: later days are prefetched while "
            "day 1 is discussed.",
        )
    ranking = likely_first_day(run)
    lang = args.lang or ranking_lang(ranking)
    picked, geosearch, _ = chosen(ranking, lang)
    counts, issues = search_ahead(run, [p for p in picked if p.ref in geosearch], lang)
    return Result.from_issues(
        args.command,
        f"Searched Wikipedia early, km {ranking.from_km:g}-{ranking.to_km:g}: "
        f"{counts['searches']} searches, {counts['answered']} answered, {counts['cached']} "
        f"already kept, {counts['failed']} failed and left to the prefetch.",
        {
            "early": counts,
            "from_km": ranking.from_km,
            "to_km": ranking.to_km,
            "lang": lang,
        },
        issues,
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_prefetch(subparsers)
