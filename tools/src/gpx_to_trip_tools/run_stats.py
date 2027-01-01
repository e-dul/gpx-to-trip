"""What a run holds and what its calls returned, per data layer, across runs.

    uv run python scripts/measure/run_stats.py RUN [RUN ...] [--json] [--files]

A development script, not a package command: the runtime agent has no use for
it. It reads only what a run records -- its files, `manifest.json`,
`documents.jsonl` and `events.jsonl` -- and prints, per run:

- **Layers.** Every file grouped into a data layer (request, discovery,
  ranking, briefs, worker results, stages, plan, ...), with its versions or
  calls, its bytes and bytes / 4 as a rough token count. A file is the
  agent's where its name says so (a draft, a judgement, the stop readings, a
  request amendment, a worker's own result); every other file is a tool's or
  the run's own record, named in the run's rows or not. A worker's own result,
  in the run's `workers/inbox/` or, before 0.29.0, beside the run in
  `<run>-results/`, is counted with the worker results.
- **Read by tools.** How many documents name each layer's documents in their
  `derived_from`: what the tools read. What the coordinator or a worker read
  is not in the run -- the event log records tool calls, not an agent's file
  reads -- so it is reported as unknown rather than guessed;
  `scripts/measure/transcript_stats.py` reads it from the harness transcript.
- **Calls.** Per command, from the event log: calls, statuses, total and
  largest response bytes (what each call put into the caller's context),
  duration; then the recurring issue codes, and the Overpass queries with how
  many came from the cache.
- **Repeated calls.** The loops a repeatable flag folds: *bursts*, adjacent
  calls of one command under 3 s apart whose arguments other than `--field`
  differ from the call before in exactly one, grouped by command and the
  arguments varied; and the calls *asked again*, an earlier call's arguments
  with another `--field` set.
- **Refused calls.** The calls recorded with status `error`, grouped by
  command and issue codes, with the `--field` path each refused (D-02e: the
  event's `refused_path`, from 0.92.0). A refused projection logged before
  that names no path, and its call's paths are shown as asked; before 0.81.0
  it was logged `ok` and is not among these.

Bytes / 4 is a rough figure for English and JSON, not a tokenizer's count.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from itertools import pairwise
from pathlib import Path

from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.name_rule import picks_reach
from gpx_to_trip.ranking.order import cluster_places
from gpx_to_trip.runs import open_run

TOKENS_PER_BYTE = 0.25

# Calls of one command closer than this are one burst: a loop, not a decision.
BURST_GAP_S = 3.0

# A path a refused call asked, logged before its event named the path refused.
ASKED = " (asked)"

# Path patterns to layers, in order: the first match wins. A layer is what a
# reader asks about ("how large are the briefs"), not a module or a directory.
LAYERS: tuple[tuple[str, str], ...] = (
    (r"^input/request-", "request"),
    (r"^input/", "inputs"),
    (r"^route/", "route profile"),
    (r"^places/(query|raw)-", "discovery: raw answers"),
    (r"^places/(places|route-bins|sources)-", "discovery"),
    (r"^places/ranking-", "ranking"),
    (r"^stops/", "stop candidates"),
    (r"^stages/stages-", "stages"),
    (r"^stages/(selection|adjustment)", "selection and adjustment"),
    (r"^workers/prefetch", "prefetch"),
    (r"^workers/research-plan", "research plan"),
    (r"^workers/brief-", "briefs"),
    (r"^workers/contract/", "worker contract"),
    (r"^workers/worker-result", "worker results"),
    (r"^(results|workers/inbox)/", "worker results"),
    (r"^workers/merged-candidates", "merged candidates"),
    (r"^plans/", "plan"),
    (r"^validation/", "validation"),
    (r"^report[-/]", "report"),
    (r"^exports/", "exports"),
    (r"^(events\.jsonl|documents\.jsonl|manifest\.json|notes\.md)$", "run record"),
)


# Files the agent or a worker wrote by hand; everything else a tool wrote.
AGENT_WRITTEN = re.compile(
    r"draft|judgement|readings\.json$|request-amend|^results/|^workers/inbox/"
)


def layer_of(relative: str) -> str:
    """The layer a run file belongs to; ``other`` where no pattern matches."""
    for pattern, layer in LAYERS:
        if re.search(pattern, relative):
            return layer
    return "other"


@dataclass
class Layer:
    """One data layer of one run."""

    name: str
    files: int = 0
    bytes: int = 0
    agent_written: int = 0
    read_by_tools: int = 0
    largest: str | None = None
    largest_bytes: int = 0

    @property
    def tokens(self) -> int:
        return round(self.bytes * TOKENS_PER_BYTE)


@dataclass
class Command:
    """One command's calls in one run."""

    name: str
    calls: int = 0
    statuses: Counter = field(default_factory=Counter)
    response_bytes: int = 0
    largest_response: int = 0
    duration_ms: float = 0.0
    longest_ms: float = 0.0
    # The commands its calls ran inside them (`apply-change`, D-122), how often each.
    steps: Counter = field(default_factory=Counter)


@dataclass
class RunStats:
    run: str
    tool_version: str | None
    layers: dict[str, Layer]
    commands: dict[str, Command]
    issue_codes: Counter
    overpass_queries: int
    overpass_cached: int
    files: list[tuple[str, str, int, bool]]  # (relative path, layer, bytes, agent-written)
    # The prefetch's geosearches (D-80): made, each outcome, refused attempts, retries,
    # and those the local cache answered.
    geosearch: Counter = field(default_factory=Counter)
    # Bursts, by command and the arguments varied: bursts, calls, largest, first seqs.
    bursts: list[dict] = field(default_factory=list)
    # Per command, the seqs of the calls asking an earlier call's arguments again
    # with another --field set.
    asked_again: dict[str, list[int]] = field(default_factory=dict)
    # Calls with status error, by command and codes: calls, seqs, --field paths refused.
    refused: list[dict] = field(default_factory=list)
    # The prefetch's calls (D-80): fetches made, carried, failed, refused, the
    # refusals over the ceiling, and the time each call took beside its fetches'.
    prefetch: dict[str, float | str] = field(default_factory=dict)

    @property
    def total_bytes(self) -> int:
        return sum(layer.bytes for layer in self.layers.values())

    @property
    def response_bytes(self) -> int:
        return sum(command.response_bytes for command in self.commands.values())


def _cluster_places(run_dir: Path, document: dict) -> list[list[str]] | None:
    """The places shown beside each picked cluster's first, in the ranking a prefetch read.

    None where it read none of this shape: an older line's ranking is a record, not an input (D-48).
    """
    try:
        ranking = CandidateRanking.model_validate(
            _read_json(run_dir / str(document.get("ranking")))
        )
    except ValueError:
        return None
    sights = next((t for t in ranking.topics if t.funnel == "places_to_see"), None)
    if sights is None:
        return None
    picked = {p.ref for p in sights.ranked()[: picks_reach(sights.quota)]}
    return [
        [p.ref for p in cluster_places(c, sights)[0] if p.ref != c.representative]
        for c in sights.clusters
        if c.representative in picked
    ]


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _query(event: dict) -> dict:
    """A call's arguments but ``--field``: what it asked, not which part it read."""
    return {k: v for k, v in (event.get("args") or {}).items() if k != "field"}


def _varied(before: dict, after: dict) -> list[str]:
    """The arguments, ``--field`` aside, whose values differ between two calls."""
    a, b = _query(before), _query(after)
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def _gap_s(before: dict, after: dict) -> float | None:
    try:
        return (
            datetime.fromisoformat(after["ts"]) - datetime.fromisoformat(before["ts"])
        ).total_seconds()
    except (KeyError, TypeError, ValueError):
        return None


def _repeated(calls: list[dict]) -> tuple[list[dict], dict[str, list[int]]]:
    """The bursts, grouped by command and the arguments varied, and the calls asked again."""
    runs: list[list[dict]] = []
    for before, after in zip([None, *calls], calls):
        gap = _gap_s(before, after) if before else None
        if (
            before is not None
            and after.get("command") == before.get("command")
            and gap is not None
            and gap < BURST_GAP_S
            and len(_varied(before, after)) == 1
        ):
            runs[-1].append(after)
        else:
            runs.append([after])
    grouped: dict[tuple[str, tuple[str, ...]], dict] = {}
    for burst in (r for r in runs if len(r) > 1):
        varied = tuple(sorted({k for b, a in pairwise(burst) for k in _varied(b, a)}))
        row = grouped.setdefault(
            (burst[0].get("command", "?"), varied),
            {
                "command": burst[0].get("command", "?"),
                "varied": list(varied),
                "bursts": 0,
                "calls": 0,
                "largest": 0,
                "first_seqs": [],
            },
        )
        row["bursts"] += 1
        row["calls"] += len(burst)
        row["largest"] = max(row["largest"], len(burst))
        row["first_seqs"].append(burst[0].get("seq"))

    fields_asked: dict[tuple[str, str], list] = {}
    asked_again: dict[str, list[int]] = {}
    for call in calls:
        key = (call.get("command", "?"), json.dumps(_query(call), sort_keys=True))
        fields = (call.get("args") or {}).get("field")
        earlier = fields_asked.setdefault(key, [])
        if earlier and fields not in earlier:
            asked_again.setdefault(key[0], []).append(call.get("seq"))
        earlier.append(fields)
    return sorted(grouped.values(), key=lambda row: -row["calls"]), asked_again


def _refused(calls: list[dict]) -> list[dict]:
    """The calls with status ``error``, by command and codes, with the paths they refused.

    A projection refused before the event named its path counts each path it
    asked, marked so; a call refused for another reason read no path.
    """
    grouped: dict[tuple[str, tuple[str, ...]], dict] = {}
    for call in calls:
        if call.get("status") != "error":
            continue
        codes = tuple(dict.fromkeys(call.get("issue_codes") or []))
        row = grouped.setdefault(
            (call.get("command", "?"), codes),
            {
                "command": call.get("command", "?"),
                "codes": list(codes),
                "seqs": [],
                "paths": Counter(),
            },
        )
        row["seqs"].append(call.get("seq"))
        if call.get("refused_path"):
            row["paths"][call["refused_path"]] += 1
        elif "field_unknown" in codes:
            asked = (call.get("args") or {}).get("field") or []
            row["paths"].update(f"{path}{ASKED}" for path in asked)
    return sorted(grouped.values(), key=lambda row: (-len(row["seqs"]), row["command"]))


def run_stats(run_dir: Path) -> RunStats:
    """Everything this script reports about one run directory."""
    manifest = _read_json(run_dir / "manifest.json")
    manifest = manifest if isinstance(manifest, dict) else {}
    rows = open_run(run_dir).documents() if (run_dir / "manifest.json").is_file() else []
    read_count: Counter = Counter()
    for row in rows:
        for source in row.get("derived_from") or []:
            read_count[source] += 1

    files: list[tuple[str, str, int, bool]] = []
    for path in sorted(run_dir.rglob("*")):
        if path.is_file():
            relative = path.relative_to(run_dir).as_posix()
            agent = bool(AGENT_WRITTEN.search(relative))
            files.append((relative, layer_of(relative), path.stat().st_size, agent))
    results_dir = run_dir.with_name(run_dir.name + "-results")
    if results_dir.is_dir():
        for path in sorted(results_dir.rglob("*")):
            if path.is_file():
                relative = "results/" + path.relative_to(results_dir).as_posix()
                files.append((relative, layer_of(relative), path.stat().st_size, True))

    layers: dict[str, Layer] = {}
    for relative, name, size, agent in files:
        layer = layers.setdefault(name, Layer(name))
        layer.files += 1
        layer.bytes += size
        layer.agent_written += agent
        layer.read_by_tools += read_count.get(relative, 0)
        if size > layer.largest_bytes:
            layer.largest, layer.largest_bytes = relative, size

    geosearch: Counter = Counter()
    prefetch: Counter = Counter()
    shown_sizes: str | None = None
    for row in rows:
        if row.get("kind") != "prefetch":
            continue
        document = _read_json(run_dir / str(row.get("path")))
        if isinstance(document, dict):
            prefetch["calls"] += 1
            for key in ("made", "failed", "carried", "refused", "elapsed_s", "fetch_time_s"):
                prefetch[key] += document.get(key) or 0
            tier = _cluster_places(run_dir, document)
            if tier is not None:
                # Rule 6b's monitoring (D-78): the places shown per picked cluster, the newest
                # call's ranking, and the fetches and seconds they add.
                shown_sizes = "/".join(str(len(t)) for t in tier) or "0"
                members = {ref for t in tier for ref in t}
                for entry in document.get("fetched") or []:
                    if entry.get("carried_from") or entry.get("candidate_ref") not in members:
                        continue
                    prefetch["cluster_places_made"] += 1
                    if entry.get("started_s") is not None and entry.get("ended_s") is not None:
                        prefetch["cluster_places_s"] += entry["ended_s"] - entry["started_s"]
            prefetch["over_ceiling"] += sum(
                1
                for entry in document.get("fetched") or []
                for refusal in entry.get("refusals") or []
                if refusal.get("over_ceiling")
            ) + sum(
                1
                for record in document.get("geosearches") or []
                for a in record.get("attempts") or []
                if a.get("over_ceiling")
            )
        records = document.get("geosearches") if isinstance(document, dict) else None
        for record in records or []:
            attempts = record.get("attempts") or []
            if not attempts and record.get("carried_from"):
                # Judged again from an earlier call's articles: no request.
                geosearch["carried"] += 1
                continue
            if record.get("cached_at") and not attempts:
                # Another run's answer, from the local cache: no request (D-80c).
                geosearch["cached"] += 1
                continue
            geosearch["made"] += 1
            geosearch[str(record.get("outcome"))] += 1
            geosearch["retries"] += max(0, len(attempts) - 1)
            geosearch["refused"] += sum(
                1
                for a in attempts
                if a.get("error") or a.get("error_code") or (a.get("status") or 0) >= 400
            )

    commands: dict[str, Command] = {}
    issues: Counter = Counter()
    queries = cached = 0
    events_path = run_dir / "events.jsonl"
    lines = events_path.read_text(encoding="utf-8").splitlines() if events_path.exists() else []
    calls: list[dict] = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("kind") == "overpass_query":
            queries += 1
            cached += bool(event.get("cached"))
        if event.get("kind") != "tool_call":
            continue
        calls.append(event)
        command = commands.setdefault(event.get("command", "?"), Command(event.get("command", "?")))
        command.calls += 1
        command.statuses[event.get("status", "?")] += 1
        size = int(event.get("response_bytes") or 0)
        command.response_bytes += size
        command.largest_response = max(command.largest_response, size)
        duration = float(event.get("duration_ms") or 0.0)
        command.duration_ms += duration
        command.longest_ms = max(command.longest_ms, duration)
        command.steps.update(step["command"] for step in event.get("steps") or [])
        issues.update(event.get("issue_codes") or [])
    bursts, asked_again = _repeated(calls)

    return RunStats(
        run=run_dir.name,
        tool_version=manifest.get("tool_version"),
        layers=layers,
        commands=commands,
        issue_codes=issues,
        overpass_queries=queries,
        overpass_cached=cached,
        files=files,
        geosearch=geosearch,
        bursts=bursts,
        asked_again=asked_again,
        refused=_refused(calls),
        prefetch={key: round(value, 3) for key, value in prefetch.items()}
        | ({"cluster_places_sizes": shown_sizes} if shown_sizes is not None else {}),
    )


def _kb(size: int) -> str:
    return f"{size / 1024:.1f}"


def _seqs(seqs: list) -> str:
    return ", ".join(str(seq) for seq in seqs)


def _repeated_markdown(stats: RunStats) -> list[str]:
    out = [
        f"Repeated calls: bursts, calls of one command under {BURST_GAP_S:g} s apart whose "
        "arguments but `--field` differ from the call before in one"
        + (":" if stats.bursts else ": none."),
        "",
    ]
    if stats.bursts:
        out += [
            "| Command | Varied | Bursts | Calls | Largest | First seqs |",
            "|---|---|---|---|---|---|",
            *(
                f"| {row['command']} | {', '.join(row['varied'])} | {row['bursts']} "
                f"| {row['calls']} | {row['largest']} | {_seqs(row['first_seqs'])} |"
                for row in stats.bursts
            ),
            "",
        ]
    out += [
        "Asked again with another `--field` set: "
        + (
            "; ".join(
                f"{command} {len(seqs)} (seq {_seqs(seqs)})"
                for command, seqs in sorted(stats.asked_again.items(), key=lambda kv: -len(kv[1]))
            )
            or "none"
        )
        + ".",
        "",
    ]
    return out


def _path_count(path: str, n: int) -> str:
    asked = path.endswith(ASKED)
    return f"`{path.removesuffix(ASKED)}`{ASKED if asked else ''} {n}"


def _refused_markdown(stats: RunStats) -> list[str]:
    if not stats.refused:
        return ["Refused calls (status error): none.", ""]
    return [
        (
            "Refused calls (status error), by command and codes, with the `--field` path "
            "each refused (or, logged before 0.92.0, the paths it asked):"
        ),
        "",
        "| Command | Codes | Calls | Seqs | `--field` paths refused |",
        "|---|---|---|---|---|",
        *(
            f"| {row['command']} | {', '.join(f'`{c}`' for c in row['codes'])} "
            f"| {len(row['seqs'])} | {_seqs(row['seqs'])} "
            f"| {', '.join(_path_count(p, n) for p, n in row['paths'].most_common()) or '—'} |"
            for row in stats.refused
        ),
        "",
    ]


def render_markdown(all_stats: list[RunStats], show_files: bool = False) -> str:
    """The report, one section per run, then the layers side by side."""
    out: list[str] = []
    for stats in all_stats:
        out += [
            f"## {stats.run}",
            "",
            (
                f"Package {stats.tool_version or 'unknown'}; {len(stats.files)} files, "
                f"{_kb(stats.total_bytes)} KB (≈{round(stats.total_bytes * TOKENS_PER_BYTE):,} "
                f"tokens); tool responses {_kb(stats.response_bytes)} KB "
                f"(≈{round(stats.response_bytes * TOKENS_PER_BYTE):,} tokens). Read by an "
                "agent: unknown (the event log records tool calls only)."
            ),
            "",
            "| Layer | Files | By the agent | KB | ≈ tokens | Read by tools | Largest |",
            "|---|---|---|---|---|---|---|",
        ]
        for layer in sorted(stats.layers.values(), key=lambda item: -item.bytes):
            out.append(
                f"| {layer.name} | {layer.files} | {layer.agent_written} "
                f"| {_kb(layer.bytes)} | {layer.tokens:,} | {layer.read_by_tools} "
                f"| `{layer.largest}` {_kb(layer.largest_bytes)} KB |"
            )
        out += [
            "",
            "| Command | Calls | Statuses | Response KB | Largest KB | Seconds |",
            "|---|---|---|---|---|---|",
        ]
        for command in sorted(stats.commands.values(), key=lambda item: -item.response_bytes):
            statuses = ", ".join(f"{k} {v}" for k, v in sorted(command.statuses.items()))
            out.append(
                f"| {command.name} | {command.calls} | {statuses} | {_kb(command.response_bytes)} "
                f"| {_kb(command.largest_response)} | {command.duration_ms / 1000:.1f} |"
            )
        for command in stats.commands.values():
            if command.steps:
                inside = ", ".join(f"`{name}` {n}" for name, n in command.steps.items())
                out += ["", f"Run inside `{command.name}`: {inside}."]
        recurring = [(code, n) for code, n in stats.issue_codes.most_common() if n > 1]
        out += [
            "",
            "Recurring issue codes: "
            + (", ".join(f"`{code}` {n}" for code, n in recurring) or "none")
            + f". Overpass queries: {stats.overpass_queries}, {stats.overpass_cached} cached.",
            "",
        ]
        if stats.prefetch.get("calls"):
            f = stats.prefetch
            out += [
                (
                    f"Prefetch (D-80): {f['calls']:.0f} calls, {f.get('made', 0):.0f} fetches made, "
                    f"{f.get('carried', 0):.0f} carried, {f.get('failed', 0):.0f} failed; "
                    f"{f.get('refused', 0):.0f} requests refused by a server, "
                    f"{f.get('over_ceiling', 0):.0f} asking past the 15 s ceiling; "
                    f"{f.get('elapsed_s', 0):.1f} s in the calls, "
                    f"{f.get('fetch_time_s', 0):.1f} s inside the fetches."
                    + (
                        f" Cluster places (D-78a): {f['cluster_places_sizes']} per picked cluster, "
                        f"{f.get('cluster_places_made', 0):.0f} fetches made, "
                        f"{f.get('cluster_places_s', 0):.1f} s inside them."
                        if "cluster_places_sizes" in f
                        else ""
                    )
                ),
                "",
            ]
        if stats.geosearch["made"] or stats.geosearch["cached"]:
            g = stats.geosearch
            out += [
                (
                    f"Geosearches (D-80): {g['made']} made; {g['accepted']} accepted, "
                    f"{g['no_match']} no match, {g['empty']} empty, {g['failed']} failed; "
                    f"{g['refused']} attempts refused, {g['retries']} retries"
                    + (f"; {g['cached']} more from the cache." if g["cached"] else ".")
                ),
                "",
            ]
        out += _repeated_markdown(stats) + _refused_markdown(stats)
        if show_files:
            out += ["| File | Layer | KB | Writer |", "|---|---|---|---|"]
            out += [
                f"| `{rel}` | {name} | {_kb(size)} | {'agent' if agent else 'tool or record'} |"
                for rel, name, size, agent in stats.files
            ]
            out.append("")
    if len(all_stats) > 1:
        names = sorted({name for stats in all_stats for name in stats.layers})
        out += [
            "## Layers across runs (KB)",
            "",
            "| Layer | " + " | ".join(stats.run for stats in all_stats) + " |",
            "|---|" + "---|" * len(all_stats),
        ]
        for name in names:
            cells = [
                _kb(stats.layers[name].bytes) if name in stats.layers else "—"
                for stats in all_stats
            ]
            out.append(f"| {name} | " + " | ".join(cells) + " |")
        out.append("")
    return "\n".join(out)


def to_json(all_stats: list[RunStats]) -> str:
    def one(stats: RunStats) -> dict:
        return {
            "run": stats.run,
            "tool_version": stats.tool_version,
            "total_bytes": stats.total_bytes,
            "response_bytes": stats.response_bytes,
            "layers": {
                name: {**asdict(layer), "tokens": layer.tokens}
                for name, layer in stats.layers.items()
            },
            "commands": {
                name: {
                    **asdict(command),
                    "statuses": dict(command.statuses),
                    "steps": dict(command.steps),
                }
                for name, command in stats.commands.items()
            },
            "issue_codes": dict(stats.issue_codes),
            "overpass": {"queries": stats.overpass_queries, "cached": stats.overpass_cached},
            "geosearch": dict(stats.geosearch),
            "prefetch": stats.prefetch,
            "bursts": stats.bursts,
            "asked_again": stats.asked_again,
            "refused": [{**row, "paths": dict(row["paths"])} for row in stats.refused],
            "read_by_agents": None,
        }

    return json.dumps([one(stats) for stats in all_stats], indent=2, ensure_ascii=False)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", nargs="+", type=Path, help="Run directories.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    parser.add_argument("--files", action="store_true", help="List every file under its run.")
    args = parser.parse_args(argv)
    missing = [str(run) for run in args.runs if not (run / "manifest.json").is_file()]
    if missing:
        print(f"Not a run directory (no manifest.json): {', '.join(missing)}", file=sys.stderr)
        return 1
    all_stats = [run_stats(run) for run in args.runs]
    print(to_json(all_stats) if args.json else render_markdown(all_stats, args.files))
    return 0
