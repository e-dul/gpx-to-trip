"""The subcommands of the store of local facts: reading it, and a proposal's two steps into it (D-101).

``query-local-facts`` reads the store. ``save-local-facts`` takes the
extraction's draft and writes it as a proposal for review, each fact labelled
against the store, never touching it; ``merge-local-facts`` adds a reviewed
proposal's new facts to the checkout's store. Both writers are development
tools: a planning session is denied them (``scripts/runtime/planner_session.py``)."""

from __future__ import annotations

import argparse
import datetime as dt
from datetime import UTC, datetime

from pydantic import ValidationError

from gpx_to_trip import __version__
from gpx_to_trip.cli.parsing import add_command, add_run_option
from gpx_to_trip.constants.runs import DEFAULT_PROPOSALS_DIR
from gpx_to_trip.local_facts import day_facts, run_days
from gpx_to_trip.local_facts_store import (
    label,
    load,
    merge,
    read_json,
    store_countries,
    store_file,
    unquoted,
    write_proposal,
    write_store,
)
from gpx_to_trip.models.country_facts import CountryFacts
from gpx_to_trip.refusals import unread
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.reading import newest_request
from gpx_to_trip.types.result import Issue, Result

__all__ = ["add_subcommands"]

QUERY_LOCAL_FACTS = "query-local-facts"
SAVE_LOCAL_FACTS = "save-local-facts"
MERGE_LOCAL_FACTS = "merge-local-facts"


def add_subcommands(subparsers: object) -> None:
    parser = add_command(
        subparsers,
        QUERY_LOCAL_FACTS,
        "Read the store of local facts: a country's file, one date's reading, or a run's days.",
        reads=(
            "the package's store of local facts; with --run and no country, the run's newest "
            "request"
        ),
        writes="nothing",
        decisions="D-101, D-04, D-06d",
        detail=(
            "A country's file, narrowed by --field through the store's own tree (rules, "
            "chains.<brand>, years.<YYYY>); --date that date's reading, its status one of "
            "ban, early_closing, holiday, ordinary or unknown with unknown_why, and the facts"
            " it rests on; --run alone, each day and stretch of the run's request, an info "
            "per day whose status is unknown."
        ),
    )
    parser.add_argument(
        "country",
        nargs="?",
        default=None,
        help=(
            "A country's ISO code, as the request's stretches hold it (PL): its file, narrowed "
            "by --field (rules, chains.<brand>, years.<YYYY>). Omitted with --run: the run's days."
        ),
    )
    parser.add_argument(
        "--date",
        type=dt.date.fromisoformat,
        default=None,
        help=(
            "With a country, an ISO date: that day's reading -- holiday, ban, early closing, "
            "ordinary, or unknown and why -- with the facts it rests on."
        ),
    )
    add_run_option(parser)
    parser.set_defaults(handler=_handle)

    save = add_command(
        subparsers,
        SAVE_LOCAL_FACTS,
        "Write the extraction's draft of local facts as a proposal for review, each fact "
        "labelled against the store; the store is not touched.",
        reads="a draft (country-facts, schema --model country-facts --example), the store",
        writes="local-facts-proposals/<CC>-<NNN>.json, git-ignored; never the store",
        decisions="D-101",
        detail=(
            "A development command, denied to a planning session. Each proposed fact is "
            "labelled against the store: new, held, or conflict (a held date under another "
            "name, a date a held whole-year list leaves out, a whole-year list missing a held"
            " date, another trading rule, another brand_wikidata), each conflict a "
            "local_fact_conflict warning. Refused without writing where the draft is not a "
            "country-facts document (local_facts_draft_invalid) or a fact's source lacks the "
            "page's words in quote (local_fact_unquoted)."
        ),
    )
    save.add_argument(
        "draft",
        help=(
            "A country-facts document holding only the facts to propose, each source with the "
            "page's own words in quote (schema country-facts --example)."
        ),
    )
    save.add_argument(
        "--proposals-dir",
        default=DEFAULT_PROPOSALS_DIR,
        help="Where the proposal is written, as <CC>-<NNN>.json (default: %(default)s).",
    )
    save.set_defaults(handler=_handle_save)

    merged = add_command(
        subparsers,
        MERGE_LOCAL_FACTS,
        "Add a reviewed proposal's new facts to the store of local facts, refusing while any "
        "conflicts with it.",
        reads="a proposal save-local-facts wrote, the store",
        writes="src/gpx_to_trip/data/local-facts/<CC>.json, in a checkout only",
        decisions="D-101",
        detail=(
            "A development command, denied to a planning session. Labels the proposal again "
            "against the store as it stands and adds its new facts; refused, writing nothing,"
            " while any conflicts (local_facts_conflict), and where the package is installed "
            "rather than checked out (local_facts_store_not_writable)."
        ),
    )
    merged.add_argument("proposal", help="A proposal save-local-facts wrote.")
    merged.set_defaults(handler=_handle_merge)


def _handle(args: argparse.Namespace) -> Result:
    """The store as asked: a country's file, a date's reading, or each day of a run (D-101).

    Read-only. Without a country, ``--run`` reads the run's newest request and
    answers per day and stretch, so the rider's facts come from the request,
    never from flags (D-54).
    """
    command = QUERY_LOCAL_FACTS
    if args.country is None:
        if args.run is None:
            return Result.input_error(
                command,
                "country_or_run_needed",
                "Give a country's code (PL), or --run for the run's days.",
            )
        if args.date is not None:
            return Result.input_error(
                command,
                "date_needs_a_country",
                "--date reads one date in one country: give the country, or drop --date and "
                "read the run's own days.",
            )
        request, request_path = newest_request(open_run(args.run))
        if request is None:
            return Result.input_error(
                command, "request_missing", "This run holds no request record to read days from."
            )
        days = run_days(request)
        unknown = [d for d in days if d["status"] == "unknown"]
        message = (
            f"{len(days)} day reading(s) of the run's request"
            + (f", {len(unknown)} unknown" if unknown else "")
            + ("." if days else ": the request names no start date, so it has no dates to read.")
        )
        issues = [
            Issue(
                code="ride_date_status_unknown",
                severity="info",
                message=(
                    f"Day {d['day']}'s status is unknown ({d['unknown_why']}): the shops a "
                    "trading ban may close read unknown, and research settles their hours."
                ),
                detail={"day": d["day"], "date": d["date"], "country": d["country"]},
            )
            for d in unknown
        ]
        data = {"request_record": request_path, "days": days}
        return Result.from_issues(command, message, data, issues)

    country = args.country.upper()
    if args.run is not None:
        open_run(args.run)
    facts = load(country)
    if args.date is not None:
        day = day_facts(country, args.date, facts)
        message = f"{args.date} in {country}: {day.status}" + (
            f" ({day.unknown_why})." if day.status == "unknown" else "."
        )
        return Result.ok(command, message, day.to_dict())
    held = store_countries()
    if facts is None:
        return Result.from_issues(
            command,
            f"The store holds no facts for {country}.",
            {"country": country, "held": False, "countries": held},
            [
                Issue(
                    code="local_facts_none",
                    severity="info",
                    message=(
                        f"The store of local facts holds no file for {country}: every date "
                        "there reads unknown, and so do the shops a trading ban may close."
                    ),
                    detail={"country": country, "countries": held},
                )
            ],
        )
    years = ", ".join(sorted(facts.years)) or "none"
    message = (
        f"{country}: trading rule {'held' if facts.rules.trading_ban else 'not held'}; "
        f"years {years}; {len(facts.chains)} chain(s)."
    )
    return Result.ok(command, message, {"held": True, **facts.model_dump(mode="json")})


def _counts(labels: list) -> dict[str, int]:
    return {
        status: sum(1 for x in labels if x.status == status)
        for status in ("new", "held", "conflict")
    }


def _conflict_issues(labels: list) -> list[Issue]:
    return [
        Issue(
            code="local_fact_conflict",
            severity="warning",
            message=f"{entry.path}: {entry.reason}. The owner settles it; it is never replaced.",
            detail=entry.to_dict(),
        )
        for entry in labels
        if entry.status == "conflict"
    ]


def _handle_save(args: argparse.Namespace) -> Result:
    """A draft of local facts, validated and labelled against the store, written for review (D-101).

    Refused without writing where the draft does not match the store's model,
    or a fact's source carries no words of the page. A conflict is written
    with the proposal and reported: the merge refuses it until the owner
    settles it.
    """
    command = SAVE_LOCAL_FACTS
    try:
        proposal = CountryFacts.model_validate(read_json(args.draft))
    except (OSError, ValueError, ValidationError) as exc:
        return Result.input_error(
            command,
            "local_facts_draft_invalid",
            f"The draft {args.draft} is not a country-facts document: {unread(exc)}",
        )
    missing = unquoted(proposal)
    if missing:
        return Result.input_error(
            command,
            "local_fact_unquoted",
            "Each fact's source quotes the page's own words, so a reviewer checks it against "
            f"them. Missing at: {', '.join(missing)}.",
        )
    labels = label(proposal, load(proposal.country))
    counts = _counts(labels)
    path = write_proposal(
        {
            "country": proposal.country,
            "created_at": datetime.now(UTC).isoformat(),
            "tool_version": __version__,
            "draft": str(args.draft),
            "labels": [entry.to_dict() for entry in labels],
            "proposed": proposal.model_dump(mode="json", exclude_none=True),
        },
        proposal.country,
        args.proposals_dir,
    )
    message = (
        f"Proposal {path} for {proposal.country}: {counts['new']} new, {counts['held']} held, "
        f"{counts['conflict']} conflicting. Review it, then merge-local-facts."
    )
    return Result.from_issues(
        command,
        message,
        {
            "path": str(path),
            "country": proposal.country,
            "counts": counts,
            "labels": [entry.to_dict() for entry in labels],
        },
        _conflict_issues(labels),
    )


def _handle_merge(args: argparse.Namespace) -> Result:
    """A reviewed proposal's new facts added to the checkout's store (D-101).

    Labelled again against the store as it is now, so a store that changed
    since the proposal is read as it stands. Refused, writing nothing, while
    any fact conflicts, and where this is no checkout.
    """
    command = MERGE_LOCAL_FACTS
    try:
        document = read_json(args.proposal)
        proposal = CountryFacts.model_validate(document["proposed"])
    except (OSError, ValueError, KeyError, TypeError, ValidationError) as exc:
        return Result.input_error(
            command,
            "local_facts_proposal_invalid",
            f"{args.proposal} is not a proposal save-local-facts wrote: {unread(exc)}",
        )
    held = load(proposal.country)
    labels = label(proposal, held)
    counts = _counts(labels)
    if counts["conflict"]:
        return Result.from_issues(
            command,
            f"Not merged: {counts['conflict']} fact(s) conflict with the store. Settle them, "
            "then save the draft again.",
            {"proposal": str(args.proposal), "counts": counts},
            [
                Issue(
                    code="local_facts_conflict",
                    severity="error",
                    message="The proposal conflicts with the store; nothing was written.",
                    detail={"conflicts": [e.to_dict() for e in labels if e.status == "conflict"]},
                ),
                *_conflict_issues(labels),
            ],
        )
    if not counts["new"]:
        return Result.ok(
            command,
            f"Nothing to merge: the store holds every fact of {args.proposal}.",
            {"proposal": str(args.proposal), "counts": counts, "written": None},
        )
    if store_file(proposal.country) is None:
        return Result.input_error(
            command,
            "local_facts_store_not_writable",
            "The store of local facts is package data, changed in a checkout only; this "
            "package is installed (D-101).",
        )
    path = write_store(merge(proposal, held))
    return Result.ok(
        command,
        f"Merged {counts['new']} new fact(s) into {path}; review it with git diff.",
        {
            "proposal": str(args.proposal),
            "counts": counts,
            "written": str(path),
            "added": [e.to_dict() for e in labels if e.status == "new"],
        },
    )
