"""The prefetch-references command: fetch the ranked candidates' own references (D-80)."""

from __future__ import annotations

import argparse
from typing import Any

from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.cli.prefetching import write_prefetch
from gpx_to_trip.cli.support import call_parameters, read_model
from gpx_to_trip.constants.research import RANKING
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.prefetch import chosen, ranking_lang
from gpx_to_trip.run_inputs import document_read
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import Result

__all__ = ["add_subcommands"]


def _add_prefetch(subparsers: Any) -> None:
    parser = add_command(
        subparsers,
        "prefetch-references",
        "Fetch the ranked candidates' own Wikipedia and website references (the prefetch, D-80).",
        reads=(
            "the newest ranking, the run's earlier prefetches, the request record (the route's"
            " country, for a chain's homepage)"
        ),
        writes="workers/prefetch/*, workers/prefetch-<NNN>.json",
        decisions="D-80, D-101",
    )
    parser.add_argument(
        "--ranking", default=None, help="A ranking in the run (default: the run's newest)."
    )
    parser.add_argument(
        "--lang",
        default=None,
        help=(
            "The Wikipedia a wikidata-only candidate is read in (default: the language most "
            "of the ranking's wikipedia tags use, else en)."
        ),
    )
    add_run_option(parser, required=True)
    parser.set_defaults(handler=_handle_prefetch)


def _handle_prefetch(args: argparse.Namespace) -> Result:
    """Fetch what research reads of each topic, carrying what the run already holds."""
    command = "prefetch-references"
    run = open_run(args.run)
    read = document_read(run, RANKING, args.ranking)
    if read.path is None:
        return Result.input_error(
            command, "ranking_missing", "This run holds no ranking. Run rank-candidates first."
        )
    ranking = read_model(
        read.path, CandidateRanking, "ranking_unreadable", f"the ranking {read.path}"
    )
    lang = args.lang or ranking_lang(ranking)
    picked, geosearch, skipped = chosen(ranking, lang)
    written = write_prefetch(
        run,
        picked,
        geosearch=geosearch,
        lang=lang,
        ranking=str(read.row["path"]) if read.row else str(read.path),
        ranking_version=ranking.version,
        skipped=skipped,
        parameters={**call_parameters(args), "lang": lang},
    )
    return Result.from_issues(
        command,
        written.message(len(picked)),
        {**written.data(len(picked)), "ranking_read": read.to_dict()},
        written.issues,
    )


def add_subcommands(subparsers: Any) -> None:
    """Register this module's subcommands on the top-level parser."""
    _add_prefetch(subparsers)
