"""Every recorded run's documents, each read through today's model of its kind.

    uv run python scripts/measure/recorded_runs.py [RUN ...] [--json]
    uv run python scripts/measure/recorded_runs.py [RUN ...] --rankings [--json]

For a rule to be tried on what riders' runs hold, before it is built. Only
reads, and sends nothing. RUN is a run's folder; without one, every run in
`runs/`.

Plain, it prints per kind how many documents today's model reads, and why the
others do not: most runs are older than some model. A document that does not
read is counted, never left out in silence.

With `--rankings` it prints each run's newest ranking of each day: its first
sights, as many as research picks from, with their kinds and how many of each
kind over all the days; and its clusters, with their places, kilometres and
width on the ground. Each is shown as recorded and, where it differs, as
today's code orders the same day again from the documents the ranking names.

A check of one's own imports the module (`recorded`, `ranked_again`): there is
no option that holds one.

Exit codes: 0 printed; 1 no run to read, the reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.constants.research import RESEARCH_BUDGET
from gpx_to_trip.day.stops import day_areas
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.prefetch import Prefetch
from gpx_to_trip.models.ranking import CandidateRanking, RankedCluster, RankedPlace, TopicRanking
from gpx_to_trip.models.report import ReportProse
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.research import MergedCandidates, WorkerBrief, WorkerResult
from gpx_to_trip.models.research_plan import ResearchPlan
from gpx_to_trip.models.stages import StageAdjustment, StageProposal, StageSelection
from gpx_to_trip.models.stop_candidates import StopCandidates
from gpx_to_trip.name_rule import picks_reach
from gpx_to_trip.ranking.cut import rank_candidates
from gpx_to_trip.ranking.selection import ranked_day
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.reading import read_discovered
from gpx_to_trip.types.result import Refusal
from gpx_to_trip.utils.geo import Point, haversine_m
from gpx_to_trip_tools.paths import REPO

RUNS = REPO / "runs"

# A document row's kind, and the model that reads it. A kind without one (a raw
# answer, the discovery pass, the exports) is no model's and is not counted.
MODEL_OF: dict[str, type[BaseModel]] = {
    "request-record": RequestRecord,
    "stop-candidates": StopCandidates,
    "stages": StageProposal,
    "selection": StageSelection,
    "adjustment": StageAdjustment,
    "ranking": CandidateRanking,
    "research-plan": ResearchPlan,
    "brief": WorkerBrief,
    "worker-result": WorkerResult,
    "merged-candidates": MergedCandidates,
    "prefetch": Prefetch,
    "plan": Plan,
    "report-prose": ReportProse,
}
# Reasons shown a kind, the most frequent first; the rest are counted.
REASONS = 3
SIGHTS = "research-sights"


@dataclass(frozen=True)
class Recorded:
    """One document of a run: read through today's model, or the reason it does not read."""

    run: Path
    row: dict[str, Any]
    value: Any = None
    problem: str | None = None

    @property
    def path(self) -> str:
        return str(self.row["path"])


def runs_in(folder: Path = RUNS) -> list[Path]:
    """The runs of a folder, oldest first: what holds a manifest."""
    return sorted(path.parent for path in folder.glob("*/manifest.json"))


def _reason(error: Exception) -> str:
    """Why a document does not read, without its list positions, so that like reasons count as one."""
    if isinstance(error, ValidationError):
        first = error.errors()[0]
        where = ".".join("*" if isinstance(part, int) else str(part) for part in first["loc"])
        return f"{where or 'the document'}: {first['msg']}"
    if isinstance(error, FileNotFoundError):
        return "its file is gone"
    return re.sub(r"\d+", "N", f"{type(error).__name__}: {error}")


def read(run: Path, row: dict[str, Any], model: type[BaseModel]) -> Recorded:
    """The document of ``row`` read through ``model``."""
    try:
        text = (run / str(row["path"])).read_text(encoding="utf-8")
        return Recorded(run, row, value=model.model_validate_json(text))
    except (OSError, ValueError) as error:  # pydantic's ValidationError is a ValueError
        return Recorded(run, row, problem=_reason(error))


def recorded(kind: str, runs: Sequence[Path] | None = None) -> Iterator[Recorded]:
    """Each document of ``kind`` in ``runs`` (every recorded run by default), oldest first."""
    for run in runs_in() if runs is None else runs:
        for row in open_run(run).documents(kind):
            yield read(run, row, MODEL_OF[kind])


# --- the rankings ---------------------------------------------------------------------


def newest_rankings(runs: Sequence[Path] | None = None) -> list[Recorded]:
    """Each run's newest ranking of each day, one that does not read included."""
    newest: dict[tuple[Path, Any], Recorded] = {}
    for found in recorded("ranking", runs):
        newest[found.run, found.row.get("discriminator")] = found
    return list(newest.values())


def ranked_again(found: Recorded) -> CandidateRanking:
    """The day of a recorded ranking ranked by today's code, from the documents its row names.

    As ``steps.ranking`` ranks it, but over the selection and the pass the
    ranking read, not over the run's newest. Raises ValueError with the reason
    where one of them does not read.
    """
    run = open_run(found.run)
    recorded_ranking: CandidateRanking = found.value

    def named(kind: str, path: str | None) -> Any:
        row = next((r for r in run.documents(kind) if r["path"] == path), None)
        if row is None:
            raise ValueError(f"the ranking names no {kind} of its run")
        document = read(found.run, row, MODEL_OF[kind])
        if document.problem:
            raise ValueError(f"{kind}: {document.problem}")
        return row, document.value

    row, selection = named("selection", recorded_ranking.selection)
    _, proposal = named("stages", (row.get("derived_from") or [None])[0])
    _, record = named("request-record", proposal.request_record)
    variant = next((v for v in proposal.variants if v.variant_id == selection.variant_id), None)
    if variant is None:
        raise ValueError("the selection names a variant its proposal lacks")
    try:
        day = ranked_day(variant, recorded_ranking.day)
        discovered = read_discovered(run, found.run / recorded_ranking.places)
    except (Refusal, OSError, KeyError, TypeError) as error:
        raise ValueError(_reason(error)) from error
    preferences = record.request.preferences
    last = day.day == len(variant.days)
    return rank_candidates(
        discovered.places,
        discovered.source_ids,
        day=day.day,
        from_km=day.start_km,
        to_km=day.end_km,
        quotas=dict(RESEARCH_BUDGET.worker_quotas),
        places_path=recorded_ranking.places,
        priority=list(preferences.interest_categories) if preferences else [],
        selected=day,
        selection=recorded_ranking.selection,
        variant_id=variant.variant_id,
        declined=preferences.declined_places if preferences else (),
        areas=(*day_areas(proposal.areas, day.start_km, day.end_km, last), last),
    )


def first_sights(ranking: CandidateRanking) -> list[RankedPlace]:
    """The day's sights research picks from: the first ranks, as many as the topic's quota."""
    topic = ranking.topic(SIGHTS)
    return topic.ranked()[: picks_reach(topic.quota)] if topic else []


def width_km(cluster: RankedCluster, topic: TopicRanking) -> float:
    """The longest distance on the ground between two of a cluster's places."""
    held = [p for ref in cluster.members if (p := topic.place(ref)) is not None]
    points = [Point(p.lat, p.lon) for p in held]
    return max((haversine_m(a, b) for a, b in combinations(points, 2)), default=0.0) / 1000.0


def kind(place: RankedPlace) -> str | None:
    """The tags that put a ranked place in its categories, as ``survey.kind_tags`` reads one category's."""
    held = (
        f"{key}={place.tags[key]}"
        for name in place.categories
        for key, values in (CATEGORIES[name].tags if name in CATEGORIES else ())
        if key in place.tags and (values is None or place.tags[key] in values)
    )
    return ", ".join(dict.fromkeys(held)) or None


def _sights(ranking: CandidateRanking) -> list[dict[str, Any]]:
    return [
        {"ref": p.ref, "name": p.name, "at_km": p.at_km, "kind": kind(p)}
        for p in first_sights(ranking)
    ]


def _clusters(ranking: CandidateRanking) -> list[dict[str, Any]]:
    topic = ranking.topic(SIGHTS)
    return [
        {
            "settlement": c.settlement,
            "places": len(c.members),
            "from_km": c.from_km,
            "to_km": c.to_km,
            "width_km": round(width_km(c, topic), 1),
        }
        for c in (topic.clusters if topic else [])
    ]


def rankings(runs: Sequence[Path] | None = None) -> list[dict[str, Any]]:
    """A row a run and day: the first sights and the clusters, as recorded and by today's code."""
    rows = []
    for found in newest_rankings(runs):
        row: dict[str, Any] = {
            "run": found.run.name,
            "path": found.path,
            "problem": found.problem,
            "recorded": None,
            "today": None,
            "today_problem": None,
        }
        rows.append(row)
        if found.problem:
            continue
        row["recorded"] = {"sights": _sights(found.value), "clusters": _clusters(found.value)}
        try:
            again = ranked_again(found)
        except ValueError as error:
            row["today_problem"] = str(error)
            continue
        row["today"] = {"sights": _sights(again), "clusters": _clusters(again)}
    return rows


# --- what is printed ------------------------------------------------------------------


def counts(runs: Sequence[Path] | None = None) -> dict[str, dict[str, Any]]:
    """Per kind, how many documents read, how many do not, and the reasons with their counts."""
    out = {}
    for kind in MODEL_OF:
        documents = list(recorded(kind, runs))
        reasons = Counter(d.problem for d in documents if d.problem)
        out[kind] = {
            "read": sum(d.problem is None for d in documents),
            "not_read": sum(reasons.values()),
            "reasons": dict(reasons.most_common()),
        }
    return out


def render_counts(found: dict[str, dict[str, Any]], runs: int) -> str:
    lines = [f"{runs} runs", "", "| Kind | Read | Not read | Why not |", "|---|---:|---:|---|"]
    for kind, row in found.items():
        shown = [f"{n} × {reason[:100]}" for reason, n in list(row["reasons"].items())[:REASONS]]
        more = len(row["reasons"]) - len(shown)
        why = "; ".join([*shown, *([f"{more} more reasons"] if more else [])]).replace("|", "\\|")
        lines.append(f"| {kind} | {row['read']} | {row['not_read']} | {why} |")
    return "\n".join(lines)


def _sight_lines(sights: list[dict[str, Any]]) -> list[str]:
    return [
        f"  {n}. {s['name'] or s['ref']} ({s['kind'] or 'no kind'}), km {s['at_km']:.1f}"
        for n, s in enumerate(sights, 1)
    ]


def _cluster_lines(clusters: list[dict[str, Any]]) -> list[str]:
    return [
        f"  - {c['settlement'] or 'no town'}: {c['places']} places, "
        f"km {c['from_km']:.1f}-{c['to_km']:.1f}, {c['width_km']:.1f} km wide"
        for c in clusters
    ]


def _kinds(rows: list[dict[str, Any]], side: str) -> Counter[str]:
    return Counter(s["kind"] or "no kind" for row in rows if row[side] for s in row[side]["sights"])


def render_rankings(rows: list[dict[str, Any]]) -> str:
    compared = [row for row in rows if row["today"]]
    lines = [
        (
            f"{len(rows)} days ranked: {sum(row['recorded'] is not None for row in rows)} read, "
            f"{len(compared)} ranked again by today's code, "
            f"{sum(row['today'] == row['recorded'] for row in compared)} of them as recorded."
        ),
        "",
        "First sights by kind, over the days ranked again:",
        "",
        "| Kind | Recorded | Today |",
        "|---|---:|---:|",
    ]
    was, now = _kinds(compared, "recorded"), _kinds(compared, "today")
    for kind in sorted({*was, *now}, key=lambda kind: (-was[kind], -now[kind], kind)):
        lines.append(f"| {kind} | {was[kind]} | {now[kind]} |")
    for row in rows:
        lines += ["", f"## {row['run']} {row['path']}"]
        if row["problem"]:
            lines.append(f"Not read: {row['problem']}")
            continue
        for part, show in (("sights", _sight_lines), ("clusters", _cluster_lines)):
            lines += [
                f"{part.capitalize()}, recorded:",
                *(show(row["recorded"][part]) or ["  none"]),
            ]
            if row["today"] and row["today"][part] != row["recorded"][part]:
                lines += [f"{part.capitalize()}, today:", *(show(row["today"][part]) or ["  none"])]
        if row["today_problem"]:
            lines.append(f"Not ranked again: {row['today_problem']}")
        elif row["today"] == row["recorded"]:
            lines.append("Today's code gives the same.")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("runs", nargs="*", type=Path, help="Runs' folders (default: every run).")
    parser.add_argument(
        "--rankings", action="store_true", help="Each day's first sights and clusters."
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    runs = args.runs or runs_in()
    missing = [str(run) for run in runs if not (run / "manifest.json").is_file()]
    if missing or not runs:
        print(f"recorded_runs: no run in {', '.join(missing) or RUNS}", file=sys.stderr)
        return 1
    found: Any = rankings(runs) if args.rankings else counts(runs)
    if args.json:
        print(json.dumps(found, ensure_ascii=False, indent=1))
    else:
        print(render_rankings(found) if args.rankings else render_counts(found, len(runs)))
    return 0
