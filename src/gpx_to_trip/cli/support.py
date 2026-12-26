"""Shared pieces of the command line interface: what a handler reads a run through.

The run's selection read once for the commands acting on it
(``read_selected``) with the variant its newest adjustment leaves
(``current_variant``), the discovery pass with its register, the run's sources
and research documents, and the issues a call outside the run gets. The parser
and the options every command shares are :mod:`gpx_to_trip.cli.parsing`.
Separate from
:mod:`gpx_to_trip.cli` so a command module can use them without importing the
module that imports it.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

from gpx_to_trip.constants.research import BRIEF, PREFETCH, RANKING, RESEARCH_PLAN, WORKER_RESULT
from gpx_to_trip.gpx_io import GpxError, load_track
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import MergedCandidates, WorkerBrief, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stages import (
    BreakAdjustment,
    StageAdjustment,
    StageProposal,
    StageSelection,
    StageVariant,
)
from gpx_to_trip.models.stop_candidates import StopCandidates
from gpx_to_trip.place_rules import discovered_places
from gpx_to_trip.research import merge
from gpx_to_trip.research.merge import brief_dates
from gpx_to_trip.research.query import picked_refs, visit_minutes
from gpx_to_trip.run_inputs import document_read, nearest_document
from gpx_to_trip.runs import Run
from gpx_to_trip.stage.selected import adjusted_day, adjusted_variant
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.report import SourceOrigin
from gpx_to_trip.types.result import Issue, Refusal
from gpx_to_trip.types.runs import Document, DocumentRead
from gpx_to_trip.utils.geo import cumulative_distances_m, point_at_km
from gpx_to_trip.utils.text import slug

__all__ = [
    "DAY_OPTION_HELP",
    "Selected",
    "apply_adjustments",
    "apply_adjustments_to_day",
    "asked_days",
    "call_parameters",
    "current_variant",
    "day_ranking",
    "newest_adjustment",
    "outside_run_issues",
    "progress",
    "ranking_series",
    "read_selected",
    "run_sources",
    "track_locator",
    "worker_result_paths",
    "worker_results",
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

    ``rows`` are ``run_inputs.inputs_outside``'s, passed as data: this module's one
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
            ).stops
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
    request = selected.request
    return adjusted_variant(
        selected.proposal,
        selected.variant,
        request,
        selected.candidates,
        selected.discovered,
        adjustments,
        researched=_researched(research_path),
        picks=rider_picks(run),
        locate=track_locator(request),
    )


def apply_adjustments_to_day(
    run: Run,
    selected: Selected,
    adjustments: list[BreakAdjustment],
    research_path: Path | None,
    day: int,
    candidates: Sequence[Any],
) -> tuple[DayPlan | None, list[Issue]]:
    """Day ``day`` of ``apply_adjustments``' variant, with ``candidates`` for the selection's.

    For ``fit-stops``, which builds the day with a draft's stops among the
    rider's once per prefix (D-68): the adjustments are checked whole and only
    the day is built, so the other days are the current variant's.
    """
    request = selected.request
    return adjusted_day(
        selected.proposal,
        selected.variant,
        request,
        candidates,
        selected.discovered,
        adjustments,
        day,
        researched=_researched(research_path),
        picks=rider_picks(run),
        locate=track_locator(request),
    )


def _researched(research_path: Path | None) -> dict[tuple[str, int], list[str]]:
    """The places the merged research at ``research_path`` answered, with their sources."""
    if research_path is None:
        return {}
    try:
        return merge.researched(
            MergedCandidates.model_validate_json(research_path.read_text(encoding="utf-8"))
        ).source_ids
    except (OSError, ValueError) as exc:
        raise Refusal(
            "research_unreadable",
            f"Could not read the run's research from {research_path}: {exc}.",
        ) from exc


def newest_adjustment(
    run: Run, selected: Selected
) -> tuple[str, list[BreakAdjustment], Path | None] | None:
    """The selection's newest adjustment: its path, its list and the research it read.

    None where nothing adjusted the selection.
    """
    path = selected.selection_read.row["path"] if selected.selection_read.row else None
    rows = [
        row for row in run.documents("adjustment") if (row.get("derived_from") or [None])[0] == path
    ]
    if not rows:
        return None
    newest = max(rows, key=lambda row: row.get("number") or 0)
    source = str(newest["path"])
    adjustment = read_model(run.path / source, StageAdjustment, "adjustment_unreadable", source)
    research_path = next((run.path / str(p) for p in (newest.get("derived_from") or [])[1:]), None)
    return source, list(adjustment.adjustments), research_path


def current_variant(run: Run, selected: Selected) -> tuple[StageVariant, str | None]:
    """The selection's variant as its newest adjustment leaves it, and that adjustment's path.

    The path is None where nothing adjusted the selection. The adjustment
    stores its list and the research it read, so the variant is applied again
    from them; an adjustment that no longer applies is refused rather than
    passed over, since the variant it stood for is then not the one shown.
    """
    newest = newest_adjustment(run, selected)
    if newest is None:
        return selected.variant, None
    source, adjustments, research_path = newest
    variant, issues = apply_adjustments(run, selected, adjustments, research_path)
    if variant is None:
        raise Refusal(
            "adjustment_not_applicable",
            f"{source} no longer applies to the selected variant: "
            + " ".join(issue.message for issue in issues if issue.severity == "error"),
        )
    return variant, source


DAY_OPTION_HELP = "The selected variant's day whose newest ranking is read (default: 1)."


def asked_days(given: Sequence[int] | None) -> list[int]:
    """The days a repeatable ``--day`` names, each once in day order; day 1 where none is."""
    return sorted(set(given or [1]))


def ranking_series(day: int) -> str:
    """The discriminator of a day's rankings: each day's are one series (D-44)."""
    return f"day-{day}"


def day_ranking(run: Run, day: int) -> DocumentRead:
    """The newest ranking of ``day``: a day ranked since leaves another day's as it was."""
    return document_read(run, RANKING, discriminator=ranking_series(day))


def worker_result_paths(run: Run) -> list[Path]:
    """Every worker result saved in the run, in the order they were saved.

    Read off the rows ``save-worker-result`` and
    ``save-research-plan`` wrote, so the contract, a plan, a merge or a draft
    an agent left in ``workers/`` is never taken for a result (D-22).
    """
    return [run.path / str(row["path"]) for row in run.documents(WORKER_RESULT)]


def worker_results(run: Run) -> list[WorkerResult]:
    """Every readable worker result saved in the run, in the order they were saved."""
    results = []
    for path in worker_result_paths(run):
        try:
            results.append(WorkerResult.model_validate_json(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return results


def run_source_records(run: Run) -> list[tuple[SourceOrigin, Source]]:
    """Every source record the run holds, each with where it was read, in reading order.

    Discovery's registers first, then the prefetch's records, then the
    workers'. Every record is kept, a repeated id included: the report's
    register counts what was read (``report.register``), and a caller that
    resolves ids keeps the first (``run_sources``).
    """
    found: list[tuple[SourceOrigin, Source]] = []
    for row in run.documents("sources"):
        try:
            records = json.loads((run.path / str(row["path"])).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for record in records if isinstance(records, list) else []:
            try:
                found.append(("discovery", Source.model_validate(record)))
            except ValueError:
                continue
    for row in run.documents(PREFETCH):
        try:
            prefetch = Prefetch.model_validate_json(
                (run.path / str(row["path"])).read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
        found += [("prefetch", source) for source in prefetch.sources]
    for result in worker_results(run):
        found += [("research", source) for source in result.sources]
    return found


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
    conflicting: set[str] = set()
    for origin, source in run_source_records(run):
        found.setdefault(source.id, source)
        if origin == "research" and source.status == "conflicting":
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
    ``save-worker-result`` treats one.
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

    Read off each worker's newest brief of each day (D-71), the candidates marked
    ``selected_by: rider``. Stop placement counts them among the rider's
    interests (``weights.candidate_weight``): a place the rider chose to have
    researched is one they want weighed for a stop. An unreadable plan is
    skipped, as ``research_plans`` skips it.
    """
    return picked_refs(research_plans(run))


def pick_minutes(run: Run, research_path: Path | None) -> dict[str, float | None]:
    """Each place the rider picked for research, with the visit minutes research settled, or None.

    Only a ``visit_minutes`` claim a worker confirmed counts; where it is a
    lead, contradicted or unasked the minutes are unknown, never a default
    (R-02). The merged research that placement read (``research_path``) is the
    one asked.
    """
    picks = rider_picks(run)
    if not picks or research_path is None:
        return dict.fromkeys(picks)
    try:
        merged = MergedCandidates.model_validate_json(research_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return dict.fromkeys(picks)
    return visit_minutes(merged, picks)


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


def run_brief_dates(run: Run) -> dict[tuple[str, int, str | None], list[dt.date]]:
    """The dates the run's briefs asked (D-109).

    A brief that does not read names none, and the merge reports its findings'
    dated claims as undated.
    """
    briefs = []
    for row in run.documents(BRIEF):
        try:
            briefs.append(
                WorkerBrief.model_validate_json(
                    (run.path / str(row["path"])).read_text(encoding="utf-8")
                )
            )
        except (OSError, ValueError):
            continue
    return brief_dates(briefs)
