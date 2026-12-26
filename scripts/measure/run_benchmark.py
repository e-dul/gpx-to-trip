"""The run benchmark: a scenario's replay and its recorded run, measured against the last record.

    uv run python scripts/measure/run_benchmark.py tests/fixtures/scenarios/ID
        [--recorded RUN_DIR] [--session SESSION.jsonl [--run-id RUN_ID]]
        [--write-baseline] [--json]
    uv run python scripts/measure/run_benchmark.py --fields

Testing § 4's measure grader as one step, its record's fields defined in
`FIELDS` (`--fields` prints them). It writes a record of figures only, no
rider's words, and compares it with the scenario's tracked `benchmark.json`,
the previous record: every difference is reported, none fails.
`--write-baseline` replaces the record, a reviewed change (testing § 8); a
section not measured this time is kept as it was.

- **replay** and **graders**: the scenario replayed offline
  (`scripts/testing/replay_scenario.py`) in `/tmp/run-benchmark-XXXXXXXX`, a path of
  one length wherever it is started, since the run's documents and responses
  hold their own paths; then `scripts/measure/run_stats.py` and `scripts/testing/grade_run.py`
  on the run it wrote, three times, each command's durations the fastest
  replay's. Only here are figures noisy, so only here a byte figure
  within 64 bytes, or a duration within 50 ms or a half, is not reported.
- **recorded**, with `--recorded`: the recorded run's own timing, from a
  scratch copy (testing § 6), its events cut at the first `run_closed`.
- **session**, with `--session`: `scripts/measure/transcript_stats.py` on the run's
  transcript, narrowed to `--run-id` (by default the scenario's
  `source.run_id`). Transcripts are private and expire, which is why the
  record keeps the figures; no test reads one. Each agent's `models` and
  `efforts` are the ones its calls carried, each once.

Exit codes: 0 measured; 3 a replayed step not as recorded or a property
failed, as `replay_scenario.py`; 1 not measured, the reason on stderr.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unicodedata
import urllib.parse
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

import gpx_to_trip
from gpx_to_trip.hours import schedule_unreadable
from gpx_to_trip.runs import open_run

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
# moves by more than both 50 ms and a half.
TIME_BAND_MS = 50
TIME_BAND_SHARE = 0.5
# Replays per measure: a command's durations are its fastest.
REPLAYS = 3
SECTIONS = ("replay", "graders", "session", "recorded", "workers")

# Every field of the record: its path as a difference prints it, and what it
# is. `<command>`, `<layer>`, `<code>`, `<property>`, `<agent>`, `<class>`,
# `<source>` and `<status>` stand for one key each; `[]` for each item of a
# list. Bytes are UTF-8 bytes; tokens are the API's own counts, except where
# a field says bytes / 4. `--fields` prints them.
FIELDS: dict[str, str] = {
    "/format": "the record's format, 1",
    "/replay/package": "the package version that replayed the scenario (`gpx_to_trip.__version__`)",
    "/replay/files": "every file in the replayed run's folder, its own record included",
    "/replay/bytes": "the sum of `/replay/layers/<layer>/bytes`",
    "/replay/response_bytes": "the sum of `/replay/commands/<command>/response_bytes`",
    "/replay/duration_ms": "the fastest replay's summed `duration_ms` over all calls",
    "/replay/layers/<layer>/files": (
        "the files of one data layer, by `scripts/measure/run_stats.py`'s `LAYERS` patterns on "
        "the run-relative path; the run's own record (`events.jsonl`, `documents.jsonl`, "
        "`manifest.json`, `notes.md`) is not a row"
    ),
    "/replay/layers/<layer>/bytes": "those files' sizes on disk",
    "/replay/commands/<command>/calls": (
        "the event log's `tool_call` events of that command, refused calls included"
    ),
    "/replay/commands/<command>/statuses/<status>": (
        "those calls by the envelope's `status` (`ok`, `warning`, `error`)"
    ),
    "/replay/commands/<command>/response_bytes": (
        "the sum of those events' `response_bytes`: the JSON envelope the call printed, as the "
        "package logs it"
    ),
    "/replay/commands/<command>/largest_response": "the largest of them",
    "/replay/commands/<command>/duration_ms": (
        "the sum of those events' `duration_ms`, the time inside the command as the package "
        "logs it, in the fastest of the three replays"
    ),
    "/replay/commands/<command>/longest_ms": "the longest single call, in the fastest replay",
    "/replay/issue_codes/<code>": "how many issues of that code all calls returned, one per issue",
    "/replay/overpass/queries": "the event log's `overpass_query` events",
    "/replay/overpass/cached": "those answered from the cache (`cached` true)",
    "/graders/<property>": (
        "the property's outcome on the replayed run: `pass`, `warn`, `fail`, `skip`, `xfail` (§"
        " 4, *The shared graders*)"
    ),
    "/recorded/run": "the recorded run's folder name, read from a scratch copy",
    "/recorded/package": "its manifest's `tool_version`",
    "/recorded/planner_model": (
        "its manifest's `planner_model`: the launcher's setting, null for a run it did not start"
    ),
    "/recorded/planner_effort": "its manifest's `planner_effort`, the same way",
    "/recorded/duration_ms": "the sum of `/recorded/commands/<command>/duration_ms`",
    "/recorded/commands/<command>/calls": (
        "its event log's `tool_call` events of that command before the first `run_closed`"
    ),
    "/recorded/commands/<command>/duration_ms": (
        "the sum of their `duration_ms`: the command's time, network and retries included, as "
        "the run had it"
    ),
    "/recorded/commands/<command>/longest_ms": "the longest of them",
    "/session/run": "the run the transcript was narrowed to",
    "/workers/<agent>": (
        "one brief of the recorded run, in the order written (`--recorded`), named as "
        "`/session/agents/<agent>`"
    ),
    "/workers/<agent>/seconds": (
        "the brief's manifest `written_at` to the first worker result written from it "
        "(`derived_from`), refused attempts and repairs included, and the coordinator's delay "
        "in saving it; null where none was written before the close"
    ),
    "/workers/<agent>/brief_bytes": "the brief's size on disk",
    "/workers/<agent>/brief_candidates": "the candidates it handed over",
    "/workers/<agent>/retrieval_quota": "its `retrieval_quota`",
    "/workers/<agent>/candidate_cap": "its `candidate_cap`",
    "/workers/<agent>/refused_saves": (
        "`save-worker-result` calls on its output file, or a repair of it "
        "(`<output>-repair-<n>.json`), that were refused"
    ),
    "/workers/<agent>/save_codes": (
        "the issue codes of the first save accepted: spend order (`worker_not_breadth_first`), "
        "the cap and floor (`worker_candidate_over_cap`, `worker_candidate_below_floor`), the "
        "quota; null where none was"
    ),
    "/workers/<agent>/written_bytes": (
        "the size of the inbox file that save accepted: the result as the worker wrote it"
    ),
    "/workers/<agent>/candidates": "the saved result's candidates",
    "/workers/<agent>/sources_written": "the sources in the worker's own file",
    "/workers/<agent>/sources_carried": (
        "the sources the save added from the run's own registers: the saved result's less the "
        "worker's"
    ),
    "/workers/<agent>/retrievals_spent": (
        "the worker's own count of its retrievals (`retrievals_spent`)"
    ),
    "/workers/<agent>/sources_per_retrieval": (
        "`sources_written` / `retrievals_spent`, two decimals; null where it spent none"
    ),
    "/workers/<agent>/hours_answered": (
        "the saved result's `hours` claims that are `lead` or `confirmed`"
    ),
    "/workers/<agent>/schedules": "of those, the ones carrying a `schedule` (D-109)",
    "/workers/<agent>/schedules_unreadable": "of those, the ones `hours` cannot read",
    "/workers/<agent>/not_researched": "the saved result's `not_researched` entries",
    "/workers/<agent>/failed_research": "its `failed_research` entries",
    "/workers/<agent>/trace": (
        "with `--session`, the trace of the worker started with this brief (its first message "
        "names the brief's path); null where none was read"
    ),
    "/workers/<agent>/trace/turns": "as `/session/agents/<agent>/turns`",
    "/workers/<agent>/trace/output_tokens": "as `/session/agents/<agent>/output_tokens`",
    "/workers/<agent>/trace/peak_context_tokens": (
        "as `/session/agents/<agent>/peak_context_tokens`"
    ),
    "/workers/<agent>/trace/web_calls": "its `WebSearch` and `WebFetch` calls",
    "/workers/<agent>/trace/schema_read": (
        "whether a call read `worker-result.schema.json` or ran `schema`: what naming the "
        "example in the brief was meant to save"
    ),
    "/workers/<agent>/trace/read_before_search": (
        "the paths its reads named before its first web call, in order, run paths relative to "
        "the run"
    ),
    "/workers/<agent>/trace/writing_turn_output_tokens": (
        "the output tokens of the turn whose call wrote its inbox file, the last such where it "
        "wrote twice"
    ),
    "/workers/<agent>/trace/refused_calls": (
        "its calls a `PreToolUse` hook refused, its path hook's (D-91), by the harness's "
        "wording of the result (`PreToolUse:<tool> hook error:`); a call that ran and failed is"
        " not one"
    ),
    "/workers/<agent>/trace/refused": (
        "each refused call's summary, a path into the run relative to it"
    ),
    "/workers/<agent>/trace/off_brief": (
        "each word of its `WebSearch` queries, capitalised and four letters or more, that no "
        "word of the brief's values starts with the word's stem: its first letters less two, "
        "three to five kept, lowercased and without diacritics. An inflected name is on the "
        "brief («Sucha» for «Suchej»), a place it never names is not («Siedlec»); a common "
        "capitalised word can show, so the words are listed, never counted against the worker"
    ),
    "/session/agents/<agent>": (
        "`coordinator`, or a worker by its agent type; a type's second worker in launch order "
        "is `<type> 2`"
    ),
    "/session/agents/<agent>/turns": (
        "the API calls in the run's span: assistant records with usage, one per message id"
    ),
    "/session/agents/<agent>/first_context_tokens": (
        "the first turn's context: its input, cache read and cache write tokens"
    ),
    "/session/agents/<agent>/peak_context_tokens": (
        "the largest turn's context, counted the same way"
    ),
    "/session/agents/<agent>/input_tokens": (
        "the sum over turns of `input_tokens`: input not read from or written to the cache"
    ),
    "/session/agents/<agent>/cache_read_tokens": "the sum over turns of `cache_read_input_tokens`",
    "/session/agents/<agent>/cache_write_tokens": (
        "the sum over turns of `cache_creation_input_tokens`"
    ),
    "/session/agents/<agent>/output_tokens": (
        "the sum over turns of `output_tokens`, thinking included; each message id's last record"
    ),
    "/session/agents/<agent>/models": (
        "the models its turns carried, each once, in the order first seen"
    ),
    "/session/agents/<agent>/efforts": "the effort levels its records carried, the same way",
    "/session/agents/<agent>/report/first_turn": (
        "the first turn of the report's window: from the first call naming the report "
        "(`save-report` or a `report-v<N>.md`) to the last, the turns between counted whole; "
        "absent for a run that wrote none"
    ),
    "/session/agents/<agent>/report/turns": "the window's turns",
    "/session/agents/<agent>/report/output_tokens": "the sum of their `output_tokens`",
    "/session/agents/<agent>/report/context_tokens": (
        "the sum of their contexts, each counted as `first_context_tokens` is"
    ),
    "/session/agents/<agent>/elapsed_s": (
        "seconds from the span's first timestamped record to its last: `model_s` + `tool_s` + "
        "`idle_s`"
    ),
    "/session/agents/<agent>/model_s": (
        "the gaps between records while neither a call nor the rider was awaited: requests in "
        "flight"
    ),
    "/session/agents/<agent>/tool_s": (
        "the gaps while a call awaited its result: running it, and in an interactive session "
        "the wait for the rider's approval; a call sent to the background counts until it "
        "returns"
    ),
    "/session/agents/<agent>/idle_s": (
        "the gaps after a turn ended (`end_turn`) until the next user record that is no tool "
        "result: the rider's message, a worker's hand-back, a notification"
    ),
    "/session/agents/<agent>/calls": "tool calls with a result, each counted once",
    "/session/agents/<agent>/result_bytes": "the sum of those results' text",
    "/session/agents/<agent>/by_class/<class>/calls": (
        "those calls by what they were: `tool <command>` (` (piped)` where its output went "
        "through a pipe), `read: run file`, `read: runtime document` (`.claude/`, "
        "`docs/trip-planning/`), `read: code`, `read: development document`, `web`, `edit`, "
        "`write`, `other` (a shell call naming none of these), or the tool's own name"
    ),
    "/session/agents/<agent>/by_class/<class>/bytes": "their results' bytes",
    "/session/agents/<agent>/by_class/<class>/seconds": (
        "their share of `tool_s`: calls of one turn are taken to run in order, each from the "
        "previous result to its own"
    ),
    "/session/agents/<agent>/report": (
        "the turns spent on the report, from the first call naming `save-report` or a "
        "`report-v<N>.md` to the last, the turns between counted whole; null where no call "
        "names it"
    ),
    "/session/agents/<agent>/first_call/context_tokens": "the same as `first_context_tokens`",
    "/session/agents/<agent>/first_call/sources/<source>/bytes": (
        "what one source put into the first turn: `development instructions`, the `CLAUDE.md` "
        "text as the harness rendered it (0 for a worker, which omits it); `skill`, "
        "`SKILL.md`'s body for the coordinator, the agent definition for a worker; `message`, "
        "the rider's words (a `/plan-trip` call's arguments) or the worker's prompt line; null "
        "for `harness`, and where a source was not found"
    ),
    "/session/agents/<agent>/first_call/sources/<source>/tokens": (
        "bytes / 4, rounded; for `harness`, the first turn's context less the others' tokens: "
        "the system prompt, tool definitions and listings"
    ),
    "/session/agents/<agent>/first_call/read[]/turn": (
        "a call of turns 1 to 3 that read a runtime document: the turn that made it"
    ),
    "/session/agents/<agent>/first_call/read[]/paths": "every path the call named, runtime or not",
    "/session/agents/<agent>/first_call/read[]/bytes": "the call's whole result",
    "/session/agents/<agent>/first_call/context_after": (
        "the context at turn 4, counted as `first_context_tokens`; null where there were fewer "
        "turns"
    ),
    "/session/agents/coordinator/replies[]": (
        "the rider's side, one per rider message in the span (`transcript_stats.py`'s "
        "docstring, *The rider's timeline*); the coordinator's only, beside its clock"
    ),
    "/session/agents/coordinator/replies[]/at_s": (
        "the message, in seconds from the span's first record"
    ),
    "/session/agents/coordinator/replies[]/first_text_s": (
        "from the message to the reply's first text; null where none came in the span"
    ),
    "/session/agents/coordinator/replies[]/end_s": (
        "from the message to the end of the first turn that ended after it; null where the span"
        " ended first"
    ),
    "/session/agents/coordinator/replies[]/calls": (
        "the calls made between the message and that end, by class, longest first"
    ),
    "/session/agents/coordinator/replies[]/calls/<class>": (
        "the tool seconds of that class's calls in between, as "
        "`/session/agents/<agent>/by_class/<class>/seconds`; a background launch is `<class> "
        "(background)`"
    ),
    "/session/agents/coordinator/background[]": (
        "a command sent to or moved to the background, or a worker, in launch order"
    ),
    "/session/agents/coordinator/background[]/name": (
        "a worker's agent type, or a command's call class"
    ),
    "/session/agents/coordinator/background[]/kind": "`worker` or `command`",
    "/session/agents/coordinator/background[]/launched_s": (
        "its call, in seconds from the span's first record"
    ),
    "/session/agents/coordinator/background[]/seconds": (
        "the window, from its call to its return; null where it is `open`"
    ),
    "/session/agents/coordinator/background[]/outcome": (
        "`returned` (a notification or a hand-back), `stopped` (a `TaskStop`), `open` (the span"
        " ended first)"
    ),
    "/session/agents/coordinator/background[]/moved_after_s": (
        "where a command ran in the foreground until the Bash tool's limit moved it: that "
        "limit, a hang; null otherwise"
    ),
    "/session/agents/coordinator/background[]/rider_s": (
        "the window's ended turns that the rider's message answered: theirs"
    ),
    "/session/agents/coordinator/background[]/blocked_s": (
        "those answered by this task's own return: the rider sent nothing while it was out. A "
        "rider still reading a reply counts here too"
    ),
    "/session/agents/coordinator/background[]/other_s": "those answered by another task's return",
    "/session/agents/coordinator/background[]/working_s": (
        "the rest of the window: the coordinator's own model and tool time"
    ),
}


def _script(path: str):
    """Another script, by its path under `scripts/` without `.py`."""
    name = path.rsplit("/", 1)[-1]
    file = Path(__file__).resolve().parents[1] / f"{path}.py"
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return sys.modules[name]


replay_scenario = _script("testing/replay_scenario")
run_stats = _script("measure/run_stats")
transcript_stats = _script("measure/transcript_stats")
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


def session_figures(transcript: Path, run_id: str) -> tuple[dict[str, Any], list[Any]]:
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
            "models": stats.models,
            "efforts": stats.efforts,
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
            "report": transcript_stats.report_window(stats),
            "first_call": None
            if first is None
            else {
                "context_tokens": first.context_tokens,
                "sources": first.sources,
                "read": first.read,
                "context_after": first.context_after,
            },
        }
        if stats.replies or stats.background:
            # The rider's side, beside the clock above (testing § 4): seconds
            # from the span's start, no clock time and no rider's words.
            out[key]["replies"] = [asdict(reply) for reply in stats.replies]
            out[key]["background"] = [asdict(task) for task in stats.background]
    return {"run": run_id, "agents": out}, agents


def _fastest(figures: list[dict[str, Any]]) -> dict[str, Any]:
    """The first replay's figures, each command's durations the fastest replay's."""
    out = figures[0]
    for name, row in out["commands"].items():
        for key in ("duration_ms", "longest_ms"):
            row[key] = min(f["commands"][name][key] for f in figures if name in f["commands"])
    out["duration_ms"] = round(min(f["duration_ms"] for f in figures), 1)
    return out


def recorded_figures(
    run: Path, agents: list[Any] | None = None
) -> tuple[dict[str, Any], dict[str, Any]]:
    """A recorded run's own timing, and its workers' measures, read from a scratch copy.

    ``agents`` are the session's (`transcript_stats.session_stats`), where one
    was read: each worker's trace is matched to its brief by the brief line it
    was started with.
    """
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
        rows = [
            r
            for r in open_run(copy).documents()
            if closed is None or str(r.get("written_at") or "") <= closed
        ]
        workers = worker_figures(copy, rows, events, agents)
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
    recorded = {
        "run": run.name,
        "package": manifest.get("tool_version"),
        # The launcher's setting, null for a run it did not start.
        "planner_model": manifest.get("planner_model"),
        "planner_effort": manifest.get("planner_effort"),
        "duration_ms": round(sum(row["duration_ms"] for row in commands.values()), 1),
        "commands": dict(sorted(commands.items())),
    }
    return recorded, workers


def _json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def worker_figures(
    run: Path, rows: list[dict], events: list[dict], agents: list[Any] | None
) -> dict[str, Any]:
    """Per brief, in the order written: what its worker spent, read, wrote and was told."""
    out: dict[str, Any] = {}
    seen: Counter[str] = Counter()
    briefs = sorted(
        (r for r in rows if r.get("kind") == "brief"), key=lambda r: str(r.get("written_at"))
    )
    for row in briefs:
        brief = _json(run / row["path"]) or {}
        worker = str((row.get("parameters") or {}).get("worker") or brief.get("worker") or "worker")
        seen[worker] += 1
        key = worker if seen[worker] == 1 else f"{worker} {seen[worker]}"
        answers = sorted(
            (r for r in rows if r.get("kind") == "worker-result"),
            key=lambda r: str(r.get("written_at")),
        )
        answer = next((r for r in answers if row["path"] in (r.get("derived_from") or [])), None)
        began = transcript_stats._instant(row.get("written_at"))
        ended = transcript_stats._instant(answer.get("written_at")) if answer else None
        # The worker's own file: the output path, or a repair of it, as saved.
        stem = Path(str(brief.get("output_path") or "")).stem
        saves = [
            e
            for e in events
            if e.get("command") == "save-worker-result"
            and stem
            and Path(str((e.get("args") or {}).get("result") or "")).name.startswith(stem)
        ]
        accepted = next((e for e in saves if e.get("status") != "error"), None)
        inbox = (
            run / "workers" / "inbox" / Path(str(accepted["args"]["result"])).name
            if accepted
            else None
        )
        written = _json(inbox) if inbox else None
        saved = _json(run / answer["path"]) if answer else None
        sources_written = len(written.get("sources") or []) if written else None
        spent = written.get("retrievals_spent") if written else None
        out[key] = {
            "seconds": round((ended - began).total_seconds(), 1) if began and ended else None,
            "brief_bytes": (run / row["path"]).stat().st_size
            if (run / row["path"]).is_file()
            else None,
            "brief_candidates": len(brief.get("candidates") or []),
            "retrieval_quota": brief.get("retrieval_quota"),
            "candidate_cap": brief.get("candidate_cap"),
            "refused_saves": sum(1 for e in saves if e.get("status") == "error"),
            "save_codes": sorted(set(accepted.get("issue_codes") or [])) if accepted else None,
            "written_bytes": inbox.stat().st_size if written else None,
            "candidates": len(saved.get("candidates") or []) if saved else None,
            "sources_written": sources_written,
            "sources_carried": len(saved.get("sources") or []) - sources_written
            if saved and sources_written is not None
            else None,
            "retrievals_spent": spent,
            "sources_per_retrieval": round(sources_written / spent, 2)
            if sources_written is not None and isinstance(spent, int) and spent > 0
            else None,
            **_schedules(saved),
            "not_researched": len(saved.get("not_researched") or []) if saved else None,
            "failed_research": len(saved.get("failed_research") or []) if saved else None,
            "trace": None,
        }
        trace = _trace_of(row["path"], brief, agents or [])
        if trace is not None:
            out[key]["trace"] = trace
    return out


def _schedules(saved: dict | None) -> dict[str, int | None]:
    """The hours a saved result answered, those given as a schedule, and those unreadable."""
    if saved is None:
        return {"hours_answered": None, "schedules": None, "schedules_unreadable": None}
    answered = [
        hours
        for c in saved.get("candidates") or []
        if isinstance(hours := (c.get("claims") or {}).get("hours"), dict)
        and hours.get("status") in ("lead", "confirmed")
    ]
    given = [h["schedule"] for h in answered if h.get("schedule")]
    return {
        "hours_answered": len(answered),
        "schedules": len(given),
        "schedules_unreadable": sum(1 for s in given if schedule_unreadable(s) is not None),
    }


QUERY_WORD = re.compile(r"[^\W\d_]+")


def _fold(word: str) -> str:
    """A word lowercased, its diacritics dropped: «Świdnicy» and «swidnica» compare."""
    decomposed = unicodedata.normalize("NFKD", word.lower()).replace("ł", "l")
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _stem(word: str) -> str:
    """A word's first letters less a case ending: two letters off, three to five kept."""
    folded = _fold(word)
    return folded[: min(5, max(3, len(folded) - 2))]


def _values(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in _values(v)]
    if isinstance(value, list):
        return [s for v in value for s in _values(v)]
    return [value] if isinstance(value, str) else []


def off_brief(query: str, brief: dict) -> list[str]:
    """The query's capitalised words, four letters or more, that no word of the brief's text starts as.

    A word is on the brief when a word of its values (not its keys) begins with
    the word's stem, so an inflected name is on it («Sucha» for «Suchej»,
    «Ruda» for «Rudy») and a place it never names («Siedlec», from the
    example) is not.
    """
    folded = [_fold(w) for text in _values(brief) for w in QUERY_WORD.findall(text)]
    return [
        w
        for w in QUERY_WORD.findall(query)
        if len(w) >= 4 and w[0].isupper() and not any(f.startswith(_stem(w)) for f in folded)
    ]


def _in_run(summary: str, run_marker: str) -> str:
    """A call's summary with a path into the run made relative to it: «Read workers/brief.json»."""
    head, _, rest = summary.partition(" ")
    return f"{head} {rest.split(run_marker, 1)[-1]}" if run_marker in rest else summary


def _trace_of(brief_path: str, brief: dict, agents: list[Any]) -> dict[str, Any] | None:
    """The trace measures of the worker started with this brief; None where no trace names it."""
    name = Path(brief_path).name
    stats = next(
        (a for a in agents[1:] if a.prompt and name in a.prompt and brief_path in a.prompt), None
    )
    if stats is None:
        return None
    calls = stats.calls
    web = [i for i, c in enumerate(calls) if c.klass == "web"]
    first_web = web[0] if web else len(calls)
    writes = [c for c in calls if c.tool == "Write" and "/workers/inbox/" in c.summary]
    writing = writes[-1].turn if writes else None
    run_marker = f"/{brief.get('run_id')}/"
    return {
        "turns": stats.turns,
        "output_tokens": stats.output_tokens,
        "peak_context_tokens": stats.peak_context_tokens,
        "web_calls": len(web),
        "schema_read": any(
            "worker-result.schema.json" in " ".join(c.paths) or c.klass.startswith("tool schema")
            for c in calls
        ),
        "read_before_search": [
            path.split(run_marker, 1)[-1]
            for c in calls[:first_web]
            if c.klass.startswith("read:")
            for path in c.paths
        ],
        "writing_turn_output_tokens": stats.outputs[writing - 1]
        if writing is not None and writing <= len(stats.outputs)
        else None,
        "refused_calls": sum(1 for c in calls if c.refused),
        # As the reads before a search: a path inside the run is relative to it.
        "refused": [_in_run(c.summary, run_marker) for c in calls if c.refused],
        "off_brief": [
            word
            for c in calls
            if c.tool == "WebSearch"
            for word in off_brief(c.summary.removeprefix("WebSearch "), brief)
        ],
        "prefetched_fetched": prefetched_fetched(
            [c.summary.removeprefix("WebFetch ") for c in calls if c.tool == "WebFetch"], brief
        ),
    }


def _page(url: str) -> str:
    """A URL as the page it names: no scheme, no `www.`, no trailing slash, percent-decoded."""
    url = urllib.parse.unquote(url.strip())
    url = re.sub(r"^[a-z]+://", "", url, flags=re.IGNORECASE)
    return url.removeprefix("www.").rstrip("/")


def prefetched_fetched(fetched: list[str], brief: dict) -> list[str]:
    """The brief's prefetched URLs the worker fetched again (D-80: a prefetched page is its own).

    The same page only: a Wikipedia article fetched beside its prefetched
    summary is another page. A summary cut at the transcript's 160 characters
    matches a URL it begins.
    """
    pages = {
        _page(p.get("url") or "")
        for c in brief.get("candidates") or []
        for p in c.get("prefetched") or []
        if p.get("url")
    }
    out = []
    for url in fetched:
        page = _page(url)
        cut = len(url) >= 160 - len("WebFetch ")
        if page in pages or (cut and any(p.startswith(page) for p in pages)):
            out.append(url)
    return out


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
        record["session"], record["_agents"] = session_figures(transcript, run_id or source)
    if recorded is not None:
        agents = record.get("_agents")
        record["recorded"], record["workers"] = recorded_figures(recorded, agents)
    record.pop("_agents", None)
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
    for section in ("session", "recorded", "workers"):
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
    parser.add_argument("scenario", type=Path, nargs="?", help="The scenario's folder.")
    parser.add_argument("--session", type=Path, default=None, help="The run's transcript.")
    parser.add_argument("--run-id", default=None, help="The run the session is narrowed to.")
    parser.add_argument(
        "--recorded", type=Path, default=None, help="The recorded run, read from a copy."
    )
    parser.add_argument("--write-baseline", action="store_true", help=f"Write {BENCHMARK}.")
    parser.add_argument("--json", action="store_true", help="Print the record and differences.")
    parser.add_argument(
        "--fields", action="store_true", help="Print what each field of a record is."
    )
    args = parser.parse_args(argv)
    if args.fields:
        print("\n".join(f"{path}\n    {meaning}" for path, meaning in FIELDS.items()))
        return 0
    if args.scenario is None:
        parser.error("the scenario's folder is required")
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
