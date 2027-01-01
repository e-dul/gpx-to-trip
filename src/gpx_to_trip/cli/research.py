"""The subcommands of the research funnel before a plan: rank the candidates, prefetch.

``rank-candidates`` is the cut and the order (D-78):
pure computation over a discovery pass, so re-ranking costs no query.
``prefetch-references`` is the prefetch (D-80): code fetching a ranked candidate's own
tagged references, bounded and monitored rather than counted against A-17
(D-80). The research plan, the workers' results and the merge stay in
``cli.plan``.
"""

from __future__ import annotations

import argparse
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_places_option, add_run_option
from gpx_to_trip.cli.support import asked_days
from gpx_to_trip.constants.research import PREFETCH
from gpx_to_trip.constants.route import MAX_REPORTED_ITEMS
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.prefetch.records import first_lines
from gpx_to_trip.ranking.selection import query_checks, query_ranking
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.steps.ranking import pass_by, rank_days
from gpx_to_trip.steps.reading import (
    day_ranking,
    read_model,
)
from gpx_to_trip.types.result import Result
from gpx_to_trip.utils.text import join_numbers

__all__ = ["add_subcommands"]


def _add_rank_candidates(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "rank-candidates",
        "Cut and order a day's discovered candidates per research topic (the cut and the "
        "order, D-78), for one day or several.",
        reads="the selection, the newest pass, the request",
        writes="places/ranking-day-<N>-v<V>.json",
        decisions="D-78, D-88",
    )
    parser.add_argument(
        "--day",
        type=int,
        action="append",
        default=None,
        help=(
            "The selected variant's day ranked (repeatable, each day its own ranking; "
            "default: 1). Its span, its meal and its backups are read from the run's "
            "selection (D-88)."
        ),
    )
    add_places_option(parser)
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_rank_candidates)


def _handle_rank_candidates(args: argparse.Namespace) -> Result:
    return rank_days(open_run(args.run), asked_days(args.day), places=args.places)


QUERY_RANKING = "query-ranking"


def _add_query_ranking(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        QUERY_RANKING,
        "List a stored ranking's entries per topic: its order past the response's top, "
        "where a named place stands, and the day's pass-by list.",
        reads="each day's newest ranking (--day)",
        writes="nothing",
        decisions="D-02c, D-78, D-94",
    )
    parser.add_argument(
        "--day",
        type=int,
        action="append",
        default=None,
        help=(
            "The selected variant's day whose newest ranking is read (repeatable, each day "
            "listed under days; default: 1)."
        ),
    )
    parser.add_argument(
        "--topic",
        default=None,
        help="One topic, by its worker (research-sights, research-services; default: every topic).",
    )
    parser.add_argument(
        "--from-rank",
        type=int,
        default=1,
        help=(
            f"The first rank listed, {MAX_REPORTED_ITEMS} entries from it in rank order "
            "(default: 1). Each topic's next_rank is the page after."
        ),
    )
    parser.add_argument(
        "--name",
        action="append",
        default=None,
        help=(
            "Words a place's name contains, folded for case and diacritics (repeatable: a "
            "place matching any): every entry matched, ranked, cut or absorbed into a cluster."
        ),
    )
    parser.add_argument(
        "--ref",
        action="append",
        default=None,
        help="A place by its OSM reference, as node/123 (repeatable), whatever its standing.",
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_query_ranking)


def _handle_query_ranking(args: argparse.Namespace) -> Result:
    """A page of each stored ranking asked, or where named places stand in it (D-02c, D-78, D-94).

    The ranking document holds every entry; ``rank-candidates`` returns each
    topic's top. This reads the rest without a script: the order past the top,
    and for a place the order does not hold, whether it was cut or absorbed
    into a cluster and which member stands for it; and the day's pass-by list.
    Each day asked is its own newest ranking, listed under ``days``, one shape
    for one day or several. Nothing is written.
    """
    run = open_run(args.run)
    reads = {day: day_ranking(run, day) for day in asked_days(args.day)}
    missing = [day for day, read in reads.items() if read.path is None]
    if missing:
        return Result.input_error(
            QUERY_RANKING,
            "ranking_missing",
            f"This run holds no ranking of day {join_numbers(missing)}. Run rank-candidates "
            + " ".join(f"--day {day}" for day in missing)
            + " first.",
        )
    names = list(args.name or [])
    refs = list(args.ref or [])
    lookup = any(names) or bool(refs)
    lines = _prefetched_lines(run)
    days: list[dict[str, Any]] = []
    messages: list[str] = []
    for read in reads.values():
        assert read.path is not None
        ranking = read_model(
            read.path, CandidateRanking, "ranking_unreadable", f"the ranking {read.path}"
        )
        query_checks(ranking, args.topic, args.from_rank)
        found = query_ranking(
            ranking,
            topic=args.topic,
            from_rank=args.from_rank,
            names=names,
            refs=refs,
            limit=MAX_REPORTED_ITEMS,
        )
        topics = found.to_dict()
        if lines is not None:
            _with_first_lines(lines, topics)
        days.append(
            {"day": ranking.day, "ranking_read": read.to_dict(), **topics, **pass_by(ranking)}
        )
        messages.append(
            f"Day {ranking.day}: "
            + "; ".join(
                f"{t['worker']}: {t['counts']['matched']} match, {t['counts']['listed']} listed"
                if lookup
                else f"{t['worker']}: ranks {args.from_rank}+ of {t['counts']['ranked']}, "
                f"{t['counts']['listed']} listed"
                + (f", next from {t['next_rank']}" if t["next_rank"] else "")
                for t in found.topics
            )
            + "."
        )
    data = {
        "filters": {
            "topic": args.topic,
            "from_rank": None if lookup else args.from_rank,
            "names": names,
            "refs": refs,
        },
        "prefetch": "not_run" if lines is None else "used",
        "days": days,
    }
    return Result.from_issues(QUERY_RANKING, " ".join(messages), data, [])


def _prefetched_lines(run: Run) -> dict[str, str] | None:
    """Each place's prefetched ``first_line``, from the run's prefetches, newest first.

    §4.1's question names each candidate with its first line, and a run joined
    the two by script from the prefetch's response. A line is the place's own
    page's, whichever call fetched it: a page is fetched once per run and
    carried after (D-80). The line is a Wikipedia sentence or a website's
    title, crowd_sourced or unknown, never an answer (D-29). None where the
    run holds no prefetch.
    """
    rows = sorted(run.documents(PREFETCH), key=lambda row: -(row.get("number") or 0))
    calls = []
    for row in rows:
        try:
            calls.append(
                Prefetch.model_validate_json((run.path / str(row["path"])).read_text("utf-8"))
            )
        except (OSError, ValueError):
            continue
    if not calls:
        return None
    return first_lines(calls)


def _with_first_lines(lines: dict[str, str], found: dict[str, Any]) -> None:
    """Each entry's ``first_line``, None where nothing was fetched for it."""
    for topic in found.get("topics", []):
        for entry in topic.get("places", []):
            entry["first_line"] = lines.get(entry["ref"])
            # Beside a pick, its alternative and its cluster's places (D-78).
            for nested in [entry.get("alternative"), *(entry.get("cluster_places") or ())]:
                if nested:
                    nested["first_line"] = lines.get(nested["ref"])


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_rank_candidates(subparsers)
    _add_query_ranking(subparsers)
