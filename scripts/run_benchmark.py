"""The run benchmark: a scenario's replay and its recorded run, measured against the last record.

    uv run python scripts/run_benchmark.py tests/fixtures/scenarios/ID
        [--recorded RUN_DIR] [--session SESSION.jsonl [--run-id RUN_ID]]
        [--write-baseline] [--json]

Testing § 4's measure grader as one step, its record's fields defined in
testing § 4, *The run benchmark*. It writes a record of figures only, no
rider's words, and compares it with the scenario's tracked `benchmark.json`,
the previous record: every difference is reported, none fails.
`--write-baseline` replaces the record, a reviewed change (testing § 8); a
section not measured this time is kept as it was.

- **replay** and **graders**: the scenario replayed offline
  (`scripts/replay_scenario.py`) in `/tmp/run-benchmark-XXXXXXXX`, a path of
  one length wherever it is started, since the run's documents and responses
  hold their own paths; then `scripts/run_stats.py` and `scripts/grade_run.py`
  on the run it wrote, three times, each command's durations the fastest
  replay's. Only here are figures noisy, so only here a byte figure
  within 64 bytes, or a duration within 50 ms or a quarter, is not reported.
- **recorded**, with `--recorded`: the recorded run's own timing, from a
  scratch copy (testing § 6), its events cut at the first `run_closed`.
- **session**, with `--session`: `scripts/transcript_stats.py` on the run's
  transcript, narrowed to `--run-id` (by default the scenario's
  `source.run_id`). Transcripts are private and expire, which is why the
  record keeps the figures; no test reads one.

Exit codes: 0 measured; 3 a replayed step not as recorded or a property
failed, as `replay_scenario.py`; 1 not measured, the reason on stderr.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import gpx_to_trip

BENCHMARK = "benchmark.json"
FORMAT = 1
# A fixed parent, not $TMPDIR: the replay's paths are part of what it measures.
WORK_PARENT = "/tmp"
# The event log, manifest and notes: their bytes hold each call's duration.
UNTIMED = "run record"
# A replay's clock values (timestamps, elapsed seconds) change width by a few
# bytes from one replay to the next; a byte figure moving less is not reported.
BYTE_BAND = 64
# A replay's durations measure the machine: a duration is reported where it
# moves by more than both 50 ms and a quarter.
TIME_BAND_MS = 50
TIME_BAND_SHARE = 0.25
# Replays per measure: a command's durations are its fastest.
REPLAYS = 3
SECTIONS = ("replay", "graders", "session", "recorded")


def _sibling(name: str):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return sys.modules[name]


replay_scenario = _sibling("replay_scenario")
run_stats = _sibling("run_stats")
transcript_stats = _sibling("transcript_stats")
grade_run = replay_scenario.grade_run


def replay_figures(run: Path) -> dict[str, Any]:
    """What the record keeps of a run's files and calls."""
    stats = run_stats.run_stats(run)
    layers = {
        name: {"files": layer.files, "bytes": layer.bytes}
        for name, layer in sorted(stats.layers.items())
        if name != UNTIMED
    }
    return {
        "package": gpx_to_trip.__version__,
        "files": len(stats.files),
        "bytes": sum(layer["bytes"] for layer in layers.values()),
        "response_bytes": stats.response_bytes,
        "duration_ms": round(sum(c.duration_ms for c in stats.commands.values()), 1),
        "layers": layers,
        "commands": {
            name: {
                "calls": command.calls,
                "statuses": dict(sorted(command.statuses.items())),
                "response_bytes": command.response_bytes,
                "largest_response": command.largest_response,
                "duration_ms": round(command.duration_ms, 1),
                "longest_ms": round(command.longest_ms, 1),
            }
            for name, command in sorted(stats.commands.items())
        },
        "issue_codes": dict(sorted(stats.issue_codes.items())),
        "overpass": {"queries": stats.overpass_queries, "cached": stats.overpass_cached},
    }


def session_figures(transcript: Path, run_id: str) -> dict[str, Any]:
    """What the record keeps of the run's session; a ValueError where it never names the run."""
    agents = transcript_stats.session_stats(transcript, run_id)
    if not agents[0].turns:
        raise ValueError(f"{transcript.name} never names {run_id}")
    out: dict[str, Any] = {}
    seen: Counter[str] = Counter()
    for stats in agents:
        kind = stats.name.split(" (", 1)[0]
        seen[kind] += 1
        key = kind if seen[kind] == 1 else f"{kind} {seen[kind]}"
        first = stats.first_call
        timed = transcript_stats.seconds_by_class(stats)
        out[key] = {
            "turns": stats.turns,
            "first_context_tokens": stats.first_context_tokens,
            "peak_context_tokens": stats.peak_context_tokens,
            "input_tokens": stats.input_tokens,
            "cache_read_tokens": stats.cache_read_tokens,
            "cache_write_tokens": stats.cache_write_tokens,
            "output_tokens": stats.output_tokens,
            "calls": len(stats.calls),
            "result_bytes": sum(call.result_bytes for call in stats.calls),
            "elapsed_s": round(stats.elapsed_s, 1),
            "model_s": round(stats.model_s, 1),
            "tool_s": round(stats.tool_s, 1),
            "idle_s": round(stats.idle_s, 1),
            "by_class": {
                k: {"calls": c, "bytes": b, "seconds": round(timed.get(k, 0.0), 1)}
                for k, c, b in sorted(transcript_stats.by_class(stats))
            },
            "first_call": None
            if first is None
            else {
                "context_tokens": first.context_tokens,
                "sources": first.sources,
                "read": first.read,
                "context_after": first.context_after,
            },
        }
    return {"run": run_id, "agents": out}


def _fastest(figures: list[dict[str, Any]]) -> dict[str, Any]:
    """The first replay's figures, each command's durations the fastest replay's."""
    out = figures[0]
    for name, row in out["commands"].items():
        for key in ("duration_ms", "longest_ms"):
            row[key] = min(f["commands"][name][key] for f in figures if name in f["commands"])
    out["duration_ms"] = round(min(f["duration_ms"] for f in figures), 1)
    return out


def recorded_figures(run: Path) -> dict[str, Any]:
    """What the record keeps of a recorded run's own timing, read from a scratch copy."""
    work = Path(tempfile.mkdtemp(prefix="run-benchmark-recorded-"))
    try:
        copy = Path(shutil.copytree(run, work / run.name))
        manifest = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
        events = []
        closed = None
        for line in (copy / "events.jsonl").read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event.get("kind") == "run_closed":
                # What came after the close is not the run's (testing § 6).
                closed = event.get("ts")
                break
            events.append(event)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    commands: dict[str, dict[str, Any]] = {}
    for event in events:
        if event.get("kind") != "tool_call":
            continue
        row = commands.setdefault(
            event.get("command", "?"), {"calls": 0, "duration_ms": 0.0, "longest_ms": 0.0}
        )
        duration = float(event.get("duration_ms") or 0.0)
        row["calls"] += 1
        row["duration_ms"] = round(row["duration_ms"] + duration, 1)
        row["longest_ms"] = max(row["longest_ms"], duration)
    rows = [
        r
        for r in manifest.get("documents") or []
        if closed is None or str(r.get("written_at") or "") <= closed
    ]
    workers: dict[str, Any] = {}
    seen: Counter[str] = Counter()
    briefs = sorted(
        (r for r in rows if r.get("kind") == "brief"), key=lambda r: str(r.get("written_at"))
    )
    for brief in briefs:
        worker = str((brief.get("parameters") or {}).get("worker") or "worker")
        seen[worker] += 1
        key = worker if seen[worker] == 1 else f"{worker} {seen[worker]}"
        answers = sorted(
            str(r.get("written_at"))
            for r in rows
            if r.get("kind") == "worker-result" and brief["path"] in (r.get("derived_from") or [])
        )
        began = transcript_stats._instant(brief.get("written_at"))
        ended = transcript_stats._instant(answers[0]) if answers else None
        workers[key] = {
            "seconds": round((ended - began).total_seconds(), 1) if began and ended else None
        }
    return {
        "run": run.name,
        "package": manifest.get("tool_version"),
        "duration_ms": round(sum(row["duration_ms"] for row in commands.values()), 1),
        "commands": dict(sorted(commands.items())),
        "workers": workers,
    }


def measure(
    scenario_dir: Path,
    transcript: Path | None = None,
    run_id: str | None = None,
    recorded: Path | None = None,
    replays: int = REPLAYS,
) -> tuple[dict[str, Any], bool]:
    """The record, and whether the replay held (every step as recorded, no property failed)."""
    scenario = grade_run.load_scenario(scenario_dir / "scenario.json")
    figures = []
    for attempt in range(replays):
        work = Path(tempfile.mkdtemp(prefix="run-benchmark-", dir=WORK_PARENT))
        try:
            replayed = replay_scenario.replay(scenario_dir, work)
            figures.append(replay_figures(replayed.run))
            if attempt == 0:
                graded = grade_run.grade(replayed.run, scenario["record"], scenario=scenario)
                held = not replayed.mismatched and not any(o.outcome == "fail" for o in graded)
        finally:
            shutil.rmtree(work, ignore_errors=True)
    record: dict[str, Any] = {
        "format": FORMAT,
        "replay": _fastest(figures),
        "graders": {o.property: o.outcome for o in graded},
    }
    if transcript is not None:
        source = (scenario.get("source") or {}).get("run_id")
        if not (run_id or source):
            raise ValueError("no run to narrow the session to: name --run-id")
        record["session"] = session_figures(transcript, run_id or source)
    if recorded is not None:
        record["recorded"] = recorded_figures(recorded)
    return record, held


def compare(previous: dict[str, Any] | None, record: dict[str, Any]) -> dict[str, list[str] | None]:
    """Per section, where the record differs from the previous; None where either lacks it."""
    out: dict[str, list[str] | None] = {}
    for section in SECTIONS:
        if previous is None or section not in previous or section not in record:
            out[section] = None
        else:
            settled = (
                _settled(previous[section], record[section])
                if section == "replay"
                else record[section]
            )
            out[section] = replay_scenario.differences(previous[section], settled)
    return out


def _settled(old: Any, new: Any, key: str = "") -> Any:
    """``new`` with each figure within its band of ``old`` taken as ``old``: a replay's noise."""
    if isinstance(old, dict) and isinstance(new, dict):
        return {k: _settled(old[k], v, k) if k in old else v for k, v in new.items()}
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        return [_settled(a, b, key) for a, b in zip(old, new, strict=True)]
    is_bytes = key.endswith("bytes") or key == "largest_response"
    if is_bytes and isinstance(old, int) and isinstance(new, int) and abs(new - old) <= BYTE_BAND:
        return old
    is_time = key.endswith("_ms")
    if is_time and isinstance(old, int | float) and isinstance(new, int | float):
        moved = abs(new - old)
        if moved <= TIME_BAND_MS or moved <= TIME_BAND_SHARE * old:
            return old
    return new


def kept(previous: dict[str, Any] | None, record: dict[str, Any]) -> dict[str, Any]:
    """The record to write: a section not measured this time is the previous one's."""
    out = dict(record)
    for section in ("session", "recorded"):
        if previous and section in previous and section not in out:
            out[section] = previous[section]
    return out


def render(scenario_dir: Path, found: dict[str, list[str] | None], has_previous: bool) -> str:
    lines = [f"## {scenario_dir.name} against {BENCHMARK}", ""]
    if not has_previous:
        return "\n".join([*lines, f"No {BENCHMARK} yet: nothing to compare.", ""])
    for section, differences in found.items():
        if differences is None:
            lines.append(f"- **{section}**: not compared, measured on one side only")
        elif not differences:
            lines.append(f"- **{section}**: no difference")
        else:
            lines.append(f"- **{section}**: {len(differences)} differences")
            lines += [f"  - `{line}`" for line in differences]
    return "\n".join([*lines, ""])


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", type=Path, help="The scenario's folder.")
    parser.add_argument("--session", type=Path, default=None, help="The run's transcript.")
    parser.add_argument("--run-id", default=None, help="The run the session is narrowed to.")
    parser.add_argument(
        "--recorded", type=Path, default=None, help="The recorded run, read from a copy."
    )
    parser.add_argument("--write-baseline", action="store_true", help=f"Write {BENCHMARK}.")
    parser.add_argument("--json", action="store_true", help="Print the record and differences.")
    args = parser.parse_args(argv)
    if args.session is not None and not args.session.is_file():
        print(f"run_benchmark: not a transcript: {args.session}", file=sys.stderr)
        return 1
    path = args.scenario / BENCHMARK
    try:
        previous = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        if args.recorded is not None and not (args.recorded / "events.jsonl").is_file():
            raise ValueError(f"not a run directory, no events.jsonl in {args.recorded}")
        record, held = measure(args.scenario, args.session, args.run_id, args.recorded)
    except (OSError, ValueError, KeyError, AssertionError) as error:
        print(f"run_benchmark: {error!r}", file=sys.stderr)
        return 1
    found = compare(previous, record)
    if args.json:
        print(json.dumps({"record": record, "differences": found}, ensure_ascii=False, indent=1))
    else:
        print(render(args.scenario, found, previous is not None))
    if args.write_baseline:
        path.write_text(
            json.dumps(kept(previous, record), ensure_ascii=False, indent=1) + "\n", "utf-8"
        )
    return 0 if held else 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
