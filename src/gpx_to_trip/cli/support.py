"""Shared pieces of the command line interface.

The response envelope every subcommand prints, the parser that reports a usage
error inside that envelope, the projection a caller reads one figure through,
the options every subcommand declares the same way, and the run's selection
read once for the commands acting on it (``read_selected``) with the variant
its newest adjustment leaves (``current_variant``). Separate from
:mod:`gpx_to_trip.cli` so a command module can use them without importing the
module that imports it.
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn, TypeVar

from pydantic import BaseModel

from gpx_to_trip import research_merge
from gpx_to_trip.constants.research import PREFETCH, RESEARCH_PLAN, WORKER_RESULT
from gpx_to_trip.gpx_io import GpxError, load_track
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.request import RequestRecord, TripRequest
from gpx_to_trip.models.research import MergedCandidates, ResearchPlan, WorkerResult
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import (
    BreakAdjustment,
    StageAdjustment,
    StageProposal,
    StageSelection,
    StageVariant,
)
from gpx_to_trip.models.stops import StopCandidates
from gpx_to_trip.place_rules import discovered_places
from gpx_to_trip.runs import Run, document_read
from gpx_to_trip.stage_adjust import adjust_variant
from gpx_to_trip.stage_readings import with_daylight
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, Issue, Refusal, Result
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.geo import cumulative_distances_m, point_at_km
from gpx_to_trip.utils.output import dumps
from gpx_to_trip.utils.text import slug
from gpx_to_trip.variants import proposal_pacing, track_unreadable

__all__ = [
    "FieldPathError",
    "JsonArgumentParser",
    "Selected",
    "add_command",
    "add_field_option",
    "add_run_option",
    "apply_adjustments",
    "call_parameters",
    "current_variant",
    "emit",
    "outside_run_issues",
    "progress",
    "project",
    "read_selected",
    "run_sources",
    "track_locator",
    "worker_result_paths",
]


def outside_run_issues(
    command: str,
    rows: list[dict[str, Any]],
    run_path: str,
) -> list[Issue]:
    """The envelope's statement about inputs taken from outside the named run.

    One issue per severity, so a call that mixes a foreign schedule with a
    judgement kept beside the code reports the break and the note separately
    rather than averaging them.

    ``rows`` are ``runs.inputs_outside``'s, passed as data: this module's one
    dependency is ``types.result``, and the helper that produces them writes through
    a run.
    """
    issues: list[Issue] = []
    for severity, codes in (
        ("error", "input_outside_the_run"),
        ("warning", "input_not_in_the_run"),
    ):
        named = [row for row in rows if row["severity"] == severity]
        if not named:
            continue
        listed = ", ".join(f"{row['role']} ({row['path']})" for row in named)
        issues.append(
            Issue(
                code=codes,
                severity=severity,  # type: ignore[arg-type]
                message=(
                    f"{len(named)} input(s) of this call are not in the run: {listed}. "
                    + (
                        "A document a tool writes is addressable in the run it was "
                        "written into, so one taken from elsewhere is a provenance break: "
                        "the run would record a figure read from a document it cannot "
                        "show. Pass the run's own."
                        if severity == "error"
                        else "The call was carried out, and the run now records a path a "
                        "later reader may not be able to open. Whether that path is "
                        "durable is yours to judge; a document of this run's own is not."
                    )
                ),
                detail={"inputs": named, "run": run_path},
            )
        )
    return issues


def call_parameters(args: argparse.Namespace, *names: str) -> dict[str, Any]:
    """The options that distinguish this call, as a document's row records them.

    The one line that turns a parser's ``Namespace`` into the parameter
    mapping ``Run.write_document`` writes. It lives here rather than in
    ``runs`` because the argparse shape is the command line's, and the helper
    that writes the document must not depend on it.

    An option the parser does not carry is ``None``: unset, which is what a
    reader of the row needs to see rather than a key that is simply absent.
    """
    return {name: getattr(args, name, None) for name in names}


def emit(data: Any) -> None:
    """Write the response to stdout.

    Errors go to stdout alongside successes, so a caller parses one stream
    whatever the outcome. ``default=str`` renders dates and times.
    """
    sys.stdout.write(dumps(data) + "\n")


def progress(message: str) -> None:
    """Say what a slow call is waiting on, without touching the response.

    Network calls take tens of seconds each, and a tool that prints nothing
    until it is finished is indistinguishable from one that has hung. This goes
    to stderr so the JSON envelope on stdout stays machine-readable.
    """
    print(f"... {message}", file=sys.stderr, flush=True)


def revision_unchanged(*documents: Document) -> list[Issue]:
    """An info issue per revision a call left as it was (D-44).

    Info, never a warning: nothing failed, the run already held the answer.
    The code reaches the event log, so how often a call re-asks what a run
    holds can be counted across runs.
    """
    return [
        Issue(
            code="revision_unchanged",
            severity="info",
            message=(
                f"{document.relative} already holds this {document.kind} over the same "
                "inputs, so no new version was written."
            ),
            detail={"current": document.relative, "version": document.number},
        )
        for document in documents
        if not document.written
    ]


class FieldPathError(ValueError):
    """A ``--field`` path that does not resolve against a response's data."""


# The envelope's keys besides ``data``. A path naming one is the caller
# reaching for the envelope, which ``--field`` never narrows: the error says
# so, since one run asked for ``message`` five times in one call.
ENVELOPE_KEYS = frozenset({"status", "command", "run_id", "message", "issues"})


FIELD_HELP = (
    "Print only these paths of the response's data, repeatable: a dotted path "
    "relative to data, with list indexes, as in stops.0.at_km, or * for every item "
    "of a list, as in days.*.stops.*.name, which gives a list per list. The "
    "envelope is unchanged -- status, command, message and issues are all still there -- "
    "and the run records the call, not the view. A path that does not resolve is an "
    "error, so a mistyped field cannot read as a missing figure."
)
FIELD_HELP_SHORT = (
    "Print only these paths of data, repeatable: stops.0.at_km, days.*.stops.*.name "
    "(--help --verbose for the rules)."
)


def add_field_option(parser: argparse.ArgumentParser, verbose: bool = False) -> None:
    """Add ``--field``, the read-only projection over a response's ``data``.

    Registered once for every subcommand from :mod:`gpx_to_trip.cli` rather
    than declared per command: it is a property of the envelope (D-02e), so a
    command that returns data gets it by existing and cannot forget it. Its
    help is one line, and the rules with ``--help --verbose``.
    """
    parser.add_argument(
        "--field",
        action="append",
        default=None,
        metavar="PATH",
        help=FIELD_HELP if verbose else FIELD_HELP_SHORT,
    )


def project(data: Any, paths: list[str]) -> dict[str, Any]:
    """The values at ``paths`` within ``data``, keyed by the path as given.

    Read-only and data-relative: nothing above ``data`` is addressable, because
    `status` and `issues` are in every response anyway and a projection that
    could drop them is how a warning goes unread.

    A ``*`` step maps the rest of the path over every item of a list, so
    ``days.*.stops.*.name`` is a list of each day's names: one call where a
    run wrote a filter script for each response it read a stop row from. Every
    item has to resolve, so one stop missing a field is an error, not a gap.

    A path that does not resolve raises :class:`FieldPathError` rather than
    resolving to ``None``. An unknown figure and a figure that is unknown are
    different answers, and a projection that conflated them would be the
    failure mode this option exists to remove.
    """
    return {path: _resolve(data, path, path.split("."), []) for path in paths}


def _resolve(current: Any, path: str, steps: list[str], walked: list[str]) -> Any:
    """The value ``steps`` reach from ``current``; ``*`` maps the rest over a list."""
    if not steps:
        return current
    step, rest = steps[0], steps[1:]
    walked = [*walked, step]
    here = ".".join(walked)
    if isinstance(current, dict):
        if step not in current:
            envelope = (
                f" {step!r} is in every response's envelope, beside data, whatever --field names."
                if len(walked) == 1 and step in ENVELOPE_KEYS
                else ""
            )
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} is not a field of this "
                f"response's data. Available at that level: "
                f"{', '.join(sorted(map(str, current))) or 'nothing'}.{envelope}"
            )
        return _resolve(current[step], path, rest, walked)
    if isinstance(current, list):
        if step == "*":
            return [_resolve(item, path, rest, walked) for item in current]
        if not step.lstrip("-").isdigit():
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} indexes a list of "
                f"{len(current)}, so that step has to be a number or *."
            )
        index = int(step)
        if not -len(current) <= index < len(current):
            raise FieldPathError(
                f"{path!r} does not resolve: {here!r} is out of range for a list of {len(current)}."
            )
        return _resolve(current[index], path, rest, walked)
    raise FieldPathError(
        f"{path!r} does not resolve: {'.'.join(walked[:-1])!r} is a value, not a field or a list."
    )


@dataclass(frozen=True)
class Manual:
    """What a command reads, writes and implements, for ``--help --verbose``.

    The caller's reference for a command lives with its parser, so a command
    cannot be added without it and the help cannot drift from a copy kept
    elsewhere. ``detail`` is a paragraph for a command whose use the three
    lines do not cover.
    """

    reads: str
    writes: str
    decisions: str
    detail: str | None = None

    def lines(self) -> list[tuple[str, str]]:
        """The labelled lines the verbose help appends, in order."""
        lines = [("Reads", self.reads), ("Writes", self.writes), ("Decisions", self.decisions)]
        return lines + ([("Detail", self.detail)] if self.detail else [])


class _VerboseWithoutHelp(argparse.Action):
    """``--verbose`` named without ``--help``: refused, since only the help has it."""

    def __call__(self, parser: Any, namespace: Any, values: Any, option: Any = None) -> None:
        parser.error("--verbose goes with --help; a response has no verbose form")


class JsonArgumentParser(argparse.ArgumentParser):
    """An argument parser that reports usage errors in the response envelope.

    Argparse writes plain text to stderr and exits 2, which would break the
    promise that every invocation prints one JSON object to stdout.

    A subcommand's parser also carries its one-line ``summary`` and its
    :class:`Manual`; with ``verbose`` set, its help ends with the manual.
    """

    def __init__(
        self,
        *args: Any,
        command: str | None = None,
        summary: str | None = None,
        manual: Manual | None = None,
        add_help: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, add_help=False, **kwargs)
        if add_help:
            # -h and --verbose side by side, first in every options list.
            # main() strips --verbose where --help is present, so this action
            # runs only on a call that names it without --help.
            self.add_argument("-h", "--help", action="help", help="show this help message and exit")
            self.add_argument(
                "--verbose",
                action=_VerboseWithoutHelp,
                nargs=0,
                help="with --help: also what the command reads, writes and implements",
            )
        # The subcommand this parser belongs to, so a usage error names the
        # command the same way a successful call does. Argparse's own ``prog``
        # would say "gpx-to-trip inspect-route" where a result says
        # "inspect-route". The top-level parser has no subcommand and falls
        # back to the program name, since a call naming no valid subcommand
        # has none to report.
        self.command_name = command
        self.summary = summary
        self.manual = manual
        self.verbose = False

    def error(self, message: str) -> NoReturn:
        result = Result.input_error(self.command_name or self.prog, "invalid_arguments", message)
        emit(result.to_dict())
        raise SystemExit(EXIT_INPUT_ERROR)

    def format_help(self) -> str:
        text = super().format_help()
        if not (self.verbose and self.manual):
            return text
        width = self._get_formatter()._width
        blocks = [
            textwrap.fill(
                f"{label}: {value}", width=width, subsequent_indent="  ", break_on_hyphens=False
            )
            for label, value in self.manual.lines()
        ]
        return text + "\n" + "\n".join(blocks) + "\n"


def add_command(
    subparsers: Any,
    name: str,
    help_text: str,
    *,
    reads: str,
    writes: str,
    decisions: str,
    detail: str | None = None,
) -> argparse.ArgumentParser:
    """Add a subcommand whose usage errors report ``name`` as the command.

    ``help_text`` is the command's line in the top-level help and the opening
    of its own; ``reads``, ``writes`` and ``decisions`` are its manual, shown
    by ``--help --verbose``. Each is required, so a new command states them.
    """
    return subparsers.add_parser(
        name,
        command=name,
        description=help_text,
        summary=help_text,
        manual=Manual(reads=reads, writes=writes, decisions=decisions, detail=detail),
    )


def add_run_option(parser: argparse.ArgumentParser, required: bool = False) -> None:
    """Add ``--run``, which says where to record the call.

    Optional for the calculation tools: an exploratory call outside a run is
    legitimate and simply goes unrecorded. Required where the run *is* the
    subject of the call.
    """
    parser.add_argument(
        "--run",
        required=required,
        default=None,
        help=(
            "Path to a run directory created by new-run. The call is recorded in the run's "
            "event log" + ("." if required else ", and goes unrecorded when omitted.")
        ),
    )


def newest_request(run: Run) -> tuple[TripRequest | None, str | None]:
    """The run's newest ``TripRequest`` and its record's path; ``(None, None)`` where none reads.

    For a command that reads the request where the run holds one and works
    without it -- rank-candidates, the stretch view -- and says so itself.
    """
    read = document_read(run, "request-record")
    if read.path is None:
        return None, None
    try:
        record = RequestRecord.model_validate_json(read.path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    return record.request, str(read.row["path"]) if read.row else None


@dataclass(frozen=True)
class Selected:
    """What the run's selection names, read once for every command that acts on it."""

    selection_read: DocumentRead
    proposal: StageProposal
    request: TripRequest
    discovered: Any
    candidates: list[Any]
    variant: StageVariant


def read_selected(run: Run) -> Selected:
    """The selection's variant, and the proposal, request, pass and candidates behind it.

    Read from what the selection names rather than from the run's newest of
    each, so a later proposal or pass never mixes into the variant chosen.
    """
    selection_read = document_read(run, "selection")
    if selection_read.path is None or selection_read.row is None:
        raise Refusal("selection_missing", "This run holds no selection. Run select-variant first.")
    try:
        selection = StageSelection.model_validate_json(
            selection_read.path.read_text(encoding="utf-8")
        )
        stages_path = str((selection_read.row.get("derived_from") or [])[0])
        stages_row = next(
            (row for row in run.documents("stages") if row.get("path") == stages_path), {}
        )
        proposal = StageProposal.model_validate_json(
            (run.path / stages_path).read_text(encoding="utf-8")
        )
        request: TripRequest = RequestRecord.model_validate_json(
            (run.path / proposal.request_record).read_text(encoding="utf-8")
        ).request
        discovered = read_discovered(run, run.path / proposal.places)
        candidates_path = next(
            (
                path
                for path in stages_row.get("derived_from") or []
                if any(row.get("path") == path for row in run.documents("stop-candidates"))
            ),
            None,
        )
        candidates = (
            StopCandidates.model_validate_json(
                (run.path / candidates_path).read_text(encoding="utf-8")
            ).candidates
            if candidates_path
            else []
        )
    except (OSError, ValueError, KeyError, IndexError) as exc:
        raise Refusal(
            "selection_inputs_unreadable",
            f"Could not read what the selection {selection_read.path} rests on: {exc}",
        ) from exc
    variant = next((v for v in proposal.variants if v.variant_id == selection.variant_id), None)
    if variant is None:
        raise Refusal(
            "variant_not_found",
            f"{stages_path} holds no variant {selection.variant_id!r}, which the selection names.",
        )
    return Selected(selection_read, proposal, request, discovered, candidates, variant)


def track_locator(request: TripRequest):
    """The request's track as a kilometre-to-position lookup, or None where it cannot be read.

    The track is the request's own, resolved as ``save-request`` resolves it:
    the route bins carry kilometres and no coordinates, and the sun's times are
    read at a position (D-75).
    """
    try:
        points = load_track(request.track).points
    except (OSError, GpxError):
        return None
    cumulative = cumulative_distances_m(points)

    def locate(km: float) -> tuple[float, float]:
        point = point_at_km(points, cumulative, km)
        return point.lat, point.lon

    return locate


def apply_adjustments(
    run: Run,
    selected: Selected,
    adjustments: list[BreakAdjustment],
    research_path: Path | None,
) -> tuple[StageVariant | None, list[Issue]]:
    """The selected variant with ``adjustments`` applied, and what applying them found.

    One computation for ``adjust-variant``, which records the adjustments, and
    for every command that reads the variant they leave, which computes it
    again from what the adjustment names rather than reading a stored copy
    (D-60, D-94). ``research_path`` is the merged research the adjustment was made
    with; the variant is None where an adjustment cannot be applied.
    """
    researched: dict[tuple[str, int], list[str]] = {}
    if research_path is not None:
        try:
            researched = research_merge.researched(
                MergedCandidates.model_validate_json(research_path.read_text(encoding="utf-8"))
            ).source_ids
        except (OSError, ValueError) as exc:
            raise Refusal(
                "research_unreadable",
                f"Could not read the run's research from {research_path}: {exc}.",
            ) from exc
    proposal, request = selected.proposal, selected.request
    # The pacing the proposal was made at, buffer included, rather than one
    # decided again: the adjusted days differ from the proposed ones by the
    # adjustments only.
    pacing = proposal_pacing(proposal, request)
    adjusted, issues = adjust_variant(
        [ViewBin(**row) for row in proposal.view],
        selected.variant,
        request,
        pacing,
        selected.candidates,
        StopContext(
            selected.discovered,
            researched=researched,
            priority=(*request.preferences.interest_categories, *rider_picks(run)),
        ),
        adjustments,
    )
    if adjusted is not None:
        locate = track_locator(request)
        adjusted = with_daylight(adjusted, request, locate)
        if locate is None:
            issues = [*issues, track_unreadable(request.track)]
    return adjusted, issues


def current_variant(run: Run, selected: Selected) -> tuple[StageVariant, str | None]:
    """The selection's variant as its newest adjustment leaves it, and that adjustment's path.

    The path is None where nothing adjusted the selection. The adjustment
    stores its list and the research it read, so the variant is applied again
    from them; an adjustment that no longer applies is refused rather than
    passed over, since the variant it stood for is then not the one shown.
    """
    path = selected.selection_read.row["path"] if selected.selection_read.row else None
    rows = [
        row for row in run.documents("adjustment") if (row.get("derived_from") or [None])[0] == path
    ]
    if not rows:
        return selected.variant, None
    newest = max(rows, key=lambda row: row.get("number") or 0)
    source = str(newest["path"])
    adjustment = read_model(run.path / source, StageAdjustment, "adjustment_unreadable", source)
    research_path = next((run.path / str(p) for p in (newest.get("derived_from") or [])[1:]), None)
    variant, issues = apply_adjustments(run, selected, adjustment.adjustments, research_path)
    if variant is None:
        raise Refusal(
            "adjustment_not_applicable",
            f"{source} no longer applies to the selected variant: "
            + " ".join(issue.message for issue in issues if issue.severity == "error"),
        )
    return variant, source


def worker_result_paths(run: Run) -> list[Path]:
    """Every worker result saved in the run, in the order they were saved.

    Read off the manifest rows ``save-worker-result`` and
    ``save-research-plan`` wrote, so the contract, a plan, a merge or a draft
    an agent left in ``workers/`` is never taken for a result (D-22).
    """
    return [run.path / str(row["path"]) for row in run.documents(WORKER_RESULT)]


def run_sources(run: Run) -> tuple[dict[str, Source], set[str]]:
    """Every source record the run holds, by id, and the ids a worker marked conflicting.

    Discovery's registers first, then the prefetch's records, then the workers'.
    The prefetch's are read because the merge cites them: a page that answered
    a claim is a finding of its own (D-80), so a stop's sources name it, and a
    run on 0.49.0 failed `source_ids_resolve` twice on `prefetch-1-*` records
    the planner then copied in by hand.

    The first record of an id is kept. Discovery's ids are per pass and
    category, a worker's are its own, so a repeated id is the same record
    read twice rather than two claims under one name.
    """
    found: dict[str, Source] = {}
    paths = [run.path / str(row["path"]) for row in run.documents("sources")]
    for path in paths:
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for record in records if isinstance(records, list) else []:
            try:
                source = Source.model_validate(record)
            except ValueError:
                continue
            found.setdefault(source.id, source)
    for row in run.documents(PREFETCH):
        try:
            prefetch = Prefetch.model_validate_json(
                (run.path / str(row["path"])).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        for source in prefetch.sources:
            found.setdefault(source.id, source)
    conflicting: set[str] = set()
    for path in worker_result_paths(run):
        try:
            result = WorkerResult.model_validate_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for source in result.sources:
            found.setdefault(source.id, source)
            if source.status == "conflicting":
                conflicting.add(source.id)
    return found, conflicting


def discovery_register(run: Run, places: Path) -> list[dict[str, Any]]:
    """The sources register the discovery pass at ``places`` wrote, as recorded rows.

    The register is the ``sources`` row whose ``derived_from`` names that pass,
    so a pass's places and its sources cannot come from different passes
    (D-43). A pass the run did not record, or a register that cannot be read,
    gives none.
    """
    try:
        relative = str(places.resolve().relative_to(run.path.resolve()))
    except ValueError:
        return []
    row = next(
        (r for r in run.documents("sources") if relative in (r.get("derived_from") or [])), None
    )
    if row is None:
        return []
    try:
        recorded = json.loads((run.path / str(row["path"])).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [entry for entry in recorded if isinstance(entry, dict)]


M = TypeVar("M", bound=BaseModel)


def read_model(path: Path, model: type[M], code: str, what: str) -> M:
    """``path`` read as ``model``, or a ``Refusal`` under ``code`` saying what could not be read.

    The refusal is the dispatcher's to turn into the ``input_error``, so a
    command that cannot go on without the document stops where it reads it.
    """
    try:
        return model.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refusal(code, f"Could not read {what}: {exc}") from exc


def read_discovered(run: Run, places: Path) -> Discovered:
    """The discovery pass at ``places`` and its register, read back."""
    document = json.loads(places.read_text(encoding="utf-8"))
    return discovered_places(document, discovery_register(run, places))


def inside_the_run(run: Run, given: Sequence[str | None]) -> list[str]:
    """The paths among ``given`` that are documents of this run (D-06d)."""
    inside = []
    for name in given:
        if not name:
            continue
        try:
            inside.append(str(Path(name).resolve().relative_to(run.path.resolve())))
        except ValueError:
            continue
    return inside


def research_plans(run: Run, strict: bool = False) -> list[ResearchPlan]:
    """Every research plan in the run, oldest first, off the manifest rows.

    ``strict`` raises on an unreadable plan; otherwise it is skipped, as
    :func:`_read_research_plan` treats one.
    """
    plans = []
    for row in run.documents(RESEARCH_PLAN):
        path = run.path / str(row["path"])
        try:
            plans.append(ResearchPlan.model_validate_json(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            if strict:
                raise
    return plans


def rider_picks(run: Run) -> tuple[str, ...]:
    """The OSM references of the places the rider picked for research (D-67).

    Read off the run's newest research plan of each day, the candidates marked
    ``selected_by: rider``. Stop placement counts them among the rider's
    interests (``weights.candidate_weight``): a place the rider chose to have
    researched is one they want weighed for a stop. An unreadable plan is
    skipped, as ``research_plans`` skips it.
    """
    refs: dict[str, None] = {}
    for plan in research_merge.newest_plans(research_plans(run)):
        for topic in plan.topics:
            for candidate in topic.candidates:
                if candidate.selected_by == "rider":
                    refs.setdefault(candidate.ref(), None)
    return tuple(refs)


def pick_minutes(run: Run, research_path: Path | None) -> dict[str, float | None]:
    """Each place the rider picked for research, with the visit minutes research settled, or None.

    Only a ``visit_minutes`` claim a worker confirmed counts; where it is a
    lead, contradicted or unasked the minutes are unknown, never a default
    (R-02). The merged research that placement read (``research_path``) is the
    one asked.
    """
    picks = rider_picks(run)
    minutes: dict[str, float | None] = dict.fromkeys(picks)
    if not picks or research_path is None:
        return minutes
    try:
        merged = MergedCandidates.model_validate_json(research_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return minutes
    for candidate in merged.candidates:
        ref = f"{candidate.osm_type}/{candidate.osm_id}"
        claim = candidate.claims.get("visit_minutes")
        if ref in minutes and claim is not None and claim.status == "confirmed":
            value = claim.value
            minutes[ref] = float(value) if isinstance(value, int | float) else None
    return minutes


def recorded_sources(path: Path) -> dict[str, Source]:
    """The sources this run's own discovery pass recorded, by id.

    Read rather than required of the worker, which is what settles the
    disagreement between procedure §5 and D-17 (D-41). A row this cannot
    validate is skipped: an unreadable register resolves nothing, which leaves
    the citation dangling and the result refused, rather than resolving it
    against something no model recognises.
    """
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    recorded: dict[str, Source] = {}
    for row in rows if isinstance(rows, list) else []:
        try:
            source = Source.model_validate(row)
        except ValueError:
            continue
        recorded[source.id] = source
    return recorded


def write_worker_result(run: Run, result: WorkerResult, derived_from: Sequence[str]) -> Document:
    """Save one worker's result as the next call of that worker's series.

    A numbered call per worker: a result answers its own plan's topic and
    stands beside the worker's earlier ones rather than revising them (D-71).
    The worker is the discriminator, so the name still says who answered.
    """
    return run.write_document(
        WORKER_RESULT,
        result.model_dump(mode="json"),
        directory="workers",
        discriminator=worker_slug(result.worker),
        parameters={"worker": result.worker, "research_plan": result.research_plan_version},
        derived_from=derived_from,
    )


def worker_slug(value: str) -> str:
    """Reduce ``value`` to a lowercase, filesystem-safe slug."""
    return slug(value, "worker")


def plan_versions(run_path: Path) -> list[int]:
    """Versions already saved in this run, ascending."""
    versions = []
    for path in (run_path / "plans").glob("plan-v*.json"):
        try:
            versions.append(int(path.stem.removeprefix("plan-v")))
        except ValueError:
            # A file someone else dropped in the directory is not a version.
            continue
    return sorted(versions)


def plan_pass(run: Run, built_from: Sequence[str]) -> dict[str, Any] | None:
    """The discovery pass behind the plan, or None where none is found.

    Followed back through the manifest's ``derived_from``: to the stage
    proposal the plan's days come from and on to the pass it read -- the stop
    candidates may name an earlier one -- and straight to a pass where the plan
    has no proposal. Never the run's newest, which a later fetch may have
    written after the plan.
    """
    rows = {str(row.get("path")): row for row in run.documents()}
    stages = nearest_document(rows, built_from, "stages")
    start = built_from if stages is None else stages.get("derived_from") or []
    found = nearest_document(rows, start, "places")
    if found is None:
        return None
    try:
        return json.loads((run.path / str(found["path"])).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def nearest_document(
    rows: Mapping[str, dict[str, Any]], built_from: Sequence[str], kind: str
) -> dict[str, Any] | None:
    """The nearest document of ``kind`` behind ``built_from``, by ``derived_from``."""
    queue, seen = list(built_from), set()
    while queue:
        path = queue.pop(0)
        if path in seen:
            continue
        seen.add(path)
        row = rows.get(path)
        if row is None:
            continue
        if row.get("kind") == kind:
            return row
        queue.extend(row.get("derived_from") or [])
    return None
