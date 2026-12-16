"""The worker benchmark, live: one research worker on a fixed brief, k trials, against the last set.

    cd T/repo && uv run --with claude-agent-sdk python scripts/testing/worker_trial.py \\
        tests/fixtures/workers/CASE [--trials N] [--stand-ins] [--pages-from DIR] \\
        [--write-baseline] [--json]
    uv run python scripts/testing/worker_trial.py tests/fixtures/workers/CASE --set SET.json \\
        [--write-baseline] [--json]

Testing § 7, *The worker benchmark, live* (slice 9 task 7). A case is an L2b
`scenario.json` (testing § 8): its state a script cut at a step and the brief
taken from it, a worker's and `empty` or `constant`, and the labels its result
is judged on, each with a judge. Each trial:

1. **The state.** The case's scenario replayed to its `until` step in
   `T/repo/runs` (`replay_scenario.replay`), by the code under test, so the
   brief is what that code writes from fixed inputs; for `empty`, the worker's
   brief copied as the next version with nothing in it (`author_empty`). The
   prefetch's answers are the scenario's authored stand-ins with their bodies
   replaced by real pages where a recorded run in the source checkout's
   `runs/`, or in a `--pages-from` folder, kept one, the scenario's own run
   first (`page_runs`); the count of each is a version (`pages`).
   `--stand-ins` keeps the stand-ins.
2. **The session.** The Claude Agent SDK (testing § 11) in `T/repo`, project
   settings only, the worker's five tools and `Agent`: the main session is
   told to delegate the brief and nothing else, as the skill delegates. Read
   deny rules keep it from every transcript folder, every session's scratch,
   the source repository and `T/results`; the worker is bounded by its own
   path hook (D-91), and no Bash runs, so no sandbox is needed. Hooks time
   every tool call, the worker's included, and its start and stop; the
   session's transcript times each of the worker's turns.
3. **The save and the figures.** The runner, not the model, runs
   `save-worker-result` on the worker's file; then the run benchmark's
   `worker_figures` on the run and the session's transcript (task 6), task 1's
   properties on the run, and the case's labels on the result.
4. The run moved to `T/results/runs/`, so the next trial sees no other's.

The set is written to `T/results/worker-<case>-<stamp>.json` and compared with
the case's `benchmark.json`: each measure's spread (min, median, max) beside
the baseline's, the labels as k of n, and which versions differ. Nothing fails
(testing § 4). `--set` compares a set already written, offline;
`--write-baseline` replaces `benchmark.json`, a reviewed change (testing § 8).

T is a trial directory of its own with a worktree of the commit under test at
`T/repo` (testing § 7 gives the steps); the runner refuses the source checkout.

Exit codes: 0 measured; 1 not measured, the reason on stderr.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from collections.abc import Callable
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import gpx_to_trip
from gpx_to_trip.cli import main as cli_main

REPO = Path(__file__).resolve().parents[2]
BENCHMARK = "benchmark.json"
FORMAT = 1
# The brief a case gives its worker: none, the run's own, or the run's own with its
# prefetched websites taken out (the website arm of the prefetch's format test).
BRIEFS = ("empty", "constant", "url-only")
PROJECTS = Path.home() / ".claude" / "projects"
SCRATCH = Path(f"/tmp/claude-{os.getuid()}")
WORKER_TOOLS = ["Agent", "Read", "Write", "Edit", "WebSearch", "WebFetch"]
# The main session delegates and reports; the guard is a wall clock per trial.
MAX_TURNS = 6
# The main session's model and effort: the smoke run's planner default (owner, 2026-12-07).
# It only hands the brief over; the worker's model is its definition's.
COORDINATOR = {"model": "sonnet", "effort": "high"}
TRIAL_LIMIT_S = 30 * 60
# What a trial's own file keeps and a set does not: a tracked baseline holds figures.
PRIVATE = ("session", "started")
# Three to start (owner, 2026-11-24); the checkpoint sets more per case.
TRIALS = 3
# What the instructions under test are: the worker's definition and what it reads first.
INSTRUCTIONS = ("docs/trip-planning/research-worker.md", "docs/trip-planning/source-records.md")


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
grade_run = sys.modules["grade_run"]
run_benchmark = _script("measure/run_benchmark")
planner_session = _script("runtime/planner_session")
transcript_stats = sys.modules["transcript_stats"]


# --- the case -------------------------------------------------------------------------


def load_case(case_dir: Path) -> dict:
    """A case's `scenario.json`, checked as every scenario is and as an L2b case; a ValueError.

    The loaded case carries its worker, its brief's kind and the folder of the
    script its state is cut from at its top, for the runner.
    """
    path = case_dir / "scenario.json"
    case = grade_run.load_scenario(path)
    state = case.get("state") or {}
    brief = state.get("brief") or {}
    script = (case_dir / str(state.get("script"))).resolve()
    problems = []
    if case["level"] != "L2b" or case["record"] != "trial":
        problems.append("not an L2b trial")
    if state.get("cut") != "step" or not isinstance(state.get("until"), int):
        problems.append("state is not cut at a step (cut, until)")
    if not script.is_file():
        problems.append(f"state.script {state.get('script')} is no file")
    if not isinstance(brief.get("worker"), str) or brief.get("kind") not in BRIEFS:
        problems.append(f"state.brief is not {{worker, kind}}, kind one of {', '.join(BRIEFS)}")
    for label in case.get("labels") or []:
        kind = (label.get("judge") or {}).get("kind")
        if kind not in JUDGES:
            problems.append(f"{label['id']}: no judge {kind!r}")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return {**case, "worker": brief["worker"], "brief": brief["kind"], "script_dir": script.parent}


# --- the state ------------------------------------------------------------------------


def _next_brief(run: Path, worker: str, trial: str, change: Callable[[dict], None]) -> str:
    """The worker's newest brief copied as the next version, ``change`` applied; its path.

    A trial input and never a run state: the commands emit no such brief. It
    is listed in the manifest, because the path hook allows a write only at
    the `output_path` of a brief the manifest lists, and its row's
    `parameters.trial` names the arm.
    """
    manifest_path = run / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = [
        d
        for d in manifest["documents"]
        if d.get("kind") == "brief" and d.get("discriminator") == worker
    ]
    if not rows:
        raise ValueError(f"{run.name} has no brief for {worker}")
    last = max(rows, key=lambda d: d["number"])
    number = last["number"] + 1
    relative = f"workers/brief-{worker}-v{number}.json"
    now = datetime.now(UTC)
    brief = json.loads((run / last["path"]).read_text(encoding="utf-8"))
    brief["created_at"] = now.isoformat().replace("+00:00", "Z")
    change(brief)
    (run / relative).write_text(json.dumps(brief, indent=2, ensure_ascii=False) + "\n", "utf-8")
    row = dict(last)
    row.update(
        path=relative,
        number=number,
        parameters={**(last.get("parameters") or {}), "trial": trial},
        written_at=now.isoformat(),
    )
    manifest["documents"].append(row)
    manifest["artifacts"] = sorted(set(manifest.get("artifacts") or []) | {relative})
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", "utf-8")
    return relative


def author_empty(run: Path, worker: str) -> str:
    """The worker's newest brief with nothing in it, as the next version; its run-relative path.

    The commands cannot emit one: a topic with no candidates gets no worker
    (D-70).
    """

    def empty(brief: dict) -> None:
        brief.update(
            topic="Trial: an empty brief, nothing to research",
            retrieval_quota=0,
            candidate_floor=0,
            candidates=[],
            settled=[],
            # A brief's turns: `order` from 0.47.0, `first_round` before it (an older commit).
            **{key: [] for key in ("order", "first_round") if key in brief},
            output_path=str((run / "workers" / "inbox" / f"{worker}-empty.json").resolve()),
        )

    return _next_brief(run, worker, "empty", empty)


def author_url_only(run: Path, worker: str) -> str:
    """The worker's newest brief with its prefetched websites taken out, as the next version.

    The website arm of the prefetch's format test: the page's address stays a
    starting point and its text is gone, so the worker reads it by its own
    fetch, which D-80 forbids only for a page the brief carries. Everything
    else is the constant brief's. A website that answered a claim took that
    claim off the candidate's list, so the arm would differ in more than the
    text: refused, a ValueError.
    """

    def url_only(brief: dict) -> None:
        taken = 0
        for candidate in brief.get("candidates") or []:
            kept = []
            for page in candidate.get("prefetched") or []:
                if page.get("kind") != "website":
                    kept.append(page)
                elif page.get("answered"):
                    raise ValueError(
                        f"{candidate.get('ref')}'s website answered {page['answered']}: "
                        "without it the brief would ask more, not only read less"
                    )
                else:
                    taken += 1
            candidate["prefetched"] = kept
        if not taken:
            raise ValueError("the brief carries no prefetched website to take out")

    return _next_brief(run, worker, "url-only", url_only)


RUN_STAMP = re.compile(r"\d{8}T\d{6}Z")


def page_runs(case: dict, source: Path, more: tuple[Path, ...] = ()) -> list[Path]:
    """The recorded runs a trial's prefetched pages are read from: the scenario's own first.

    Then every other run in the source checkout's `runs/` and in ``more``
    (folders of runs, such as a smoke run's `results/runs`), newest first by
    the run's stamp: the current prefetch asks for pages the scenario's run
    never fetched, and a real page from another run's date stands closer to
    the web than an authored stand-in. Local and untracked (testing § 7); none
    on a machine without the runs.
    """
    scenario = grade_run.load_scenario(case["script_dir"] / "scenario.json")
    own = (scenario.get("source") or {}).get("run_id")
    found = [
        p
        for folder in (source / "runs", *more)
        if folder.is_dir()
        for p in folder.iterdir()
        if not p.name.startswith(".") and (p / "workers").is_dir()
    ]
    first = [p for p in found if p.name == own][:1]

    def stamp(path: Path) -> str:
        hit = RUN_STAMP.search(path.name)
        return hit.group(0) if hit else ""

    return first + sorted((p for p in found if p not in first), key=stamp, reverse=True)


def pages_in(recordings: Path) -> dict[str, int]:
    """How many of a state's prefetched pages are real and how many stand-ins, from its recordings."""
    real = stand_in = 0
    for path in recordings.glob("prefetch-*.json"):
        item = json.loads(path.read_text(encoding="utf-8"))
        note = item.get("note") or ""
        if "recorded run's own page" in note:
            real += 1
        elif "authored stand-in" in note and any("body" in a for a in item["attempts"]):
            stand_in += 1
    return {"real": real, "stand_in": stand_in}


def trial_state(
    case: dict, work: Path = REPO, pages: dict[str, str] | None = None
) -> tuple[Path, str]:
    """The run a trial starts from, in ``work/runs``, and its brief's run-relative path.

    A live trial's ``work`` is the worktree itself: the path hook allows a
    worker its run only inside the project. ``pages`` (``page_runs`` read by
    ``replay_scenario.recorded_pages``) replaces the prefetch's stand-ins with
    recorded pages; ``pages_in`` counts them after.
    """
    state = case["state"]
    replayed = replay_scenario.replay(case["script_dir"], work, until=state["until"], pages=pages)
    if replayed.mismatched:
        steps = ", ".join(str(s["seq"]) for s in replayed.mismatched)
        raise ValueError(f"the state's replay did not hold at step {steps}")
    run = replayed.run
    if case["brief"] == "empty":
        return run, author_empty(run, case["worker"])
    if case["brief"] == "url-only":
        return run, author_url_only(run, case["worker"])
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    rows = [
        d
        for d in manifest["documents"]
        if d.get("kind") == "brief" and d.get("discriminator") == case["worker"]
    ]
    if not rows:
        raise ValueError(f"the state holds no brief for {case['worker']}")
    return run, max(rows, key=lambda d: d["number"])["path"]


# --- the labels -----------------------------------------------------------------------


def _ref(candidate: dict) -> str:
    return f"{candidate.get('osm_type')}/{candidate.get('osm_id')}"


def source_for_claim(result: dict, judge: dict, brief: dict) -> bool:
    """The candidate's claim confirmed by a source on the named host: a page known independently.

    A source is the worker's own or a page the brief prefetched, cited by the
    id the run holds (D-41): the website arm reads the same page both ways.
    """
    hosts = {
        p.get("source_id"): (urlparse(str(p.get("url") or "")).hostname or "")
        for c in brief.get("candidates") or []
        for p in c.get("prefetched") or []
    }
    hosts |= {
        s.get("id"): (urlparse(str(s.get("url") or "")).hostname or "")
        for s in result.get("sources") or []
    }
    for candidate in result.get("candidates") or []:
        if _ref(candidate) != judge["candidate"]:
            continue
        claim = (candidate.get("claims") or {}).get(judge["claim"]) or {}
        if claim.get("status") != "confirmed":
            return False
        return any(
            hosts.get(i, "") == judge["host"] or hosts.get(i, "").endswith("." + judge["host"])
            for i in claim.get("source_ids") or []
        )
    return False


WEEKDAYS = {
    "en": ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"),
    # Stems: «sobota», «sobotę», «w sobotę»; «niedziela», «niedzielę».
    "pl": ("poniedział", "wtor", "środ", "czwart", "piąt", "sobot", "niedziel"),
}


def _texts(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [t for v in value.values() for t in _texts(v)]
    if isinstance(value, list):
        return [t for v in value for t in _texts(v)]
    return [value] if isinstance(value, str) else []


# Words that say a day's trading status was looked at, beside its weekday's name.
TRADING = ("trading", "handlow")


def ride_date_named(result: dict, judge: dict, brief: dict) -> bool:
    """A claim, note or uncertainty names the ride date's weekday or its trading status.

    A proxy, read from the result's words. The date alone does not meet it:
    «hours on 2026-11-28 not settled» says the hours were not found, not that
    the day was checked (route 1's 0.31.0 services result). Whether the status
    given is right is a model grader's (slice 9 task 8).
    """
    day = date.fromisoformat(str(brief.get("ride_date")))
    forms = (WEEKDAYS["en"][day.weekday()], WEEKDAYS["pl"][day.weekday()], *TRADING)
    texts = _texts([result.get("candidates"), result.get("uncertainties")])
    return any(form in text.lower() for text in texts for form in forms)


def _candidate(result: dict, ref: str) -> dict | None:
    return next((c for c in result.get("candidates") or [] if _ref(c) == ref), None)


# Stems that state a condition on a visit, English and Polish: «booking», «by
# arrangement», «guided only»; «rezerwacja», «umówić», «z przewodnikiem», «zgłoszenie».
CONDITION = (
    # Not the bare stem «book»: «Facebook» is a page a note cites.
    "booking",
    "booked",
    "to book",
    "reserv",
    "arrang",
    "appointment",
    "guided",
    "rezerw",
    "umówi",
    "umawia",
    "przewodnik",
    "zgłosz",
    "uzgodni",
)


def condition_stated(result: dict, judge: dict, brief: dict) -> bool:
    """The candidate's notes or claim values state a condition on a visit (booking, guided only).

    A proxy, read from the words: whether the condition is the right one is a
    model grader's (testing § 4).
    """
    candidate = _candidate(result, judge["candidate"])
    if candidate is None:
        return False
    texts = _texts([candidate.get("notes"), candidate.get("claims")])
    return any(stem in text.lower() for text in texts for stem in CONDITION)


EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"\+?\d(?:[ \-]?\d){8,}")


def contact_for_lead(result: dict, judge: dict, brief: dict) -> bool | None:
    """The candidate's claim not confirmed, and its notes hold a phone number or an email.

    None, not judged, where the claim is confirmed: there is nothing for the
    rider to close. A candidate missing from the result has no contact.
    """
    candidate = _candidate(result, judge["candidate"])
    if candidate is None:
        return False
    claim = (candidate.get("claims") or {}).get(judge["claim"]) or {}
    if claim.get("status") == "confirmed":
        return None
    notes = " ".join(_texts(candidate.get("notes")))
    return bool(EMAIL.search(notes) or PHONE.search(notes))


JUDGES = {
    "source_for_claim": source_for_claim,
    "ride_date_named": ride_date_named,
    "condition_stated": condition_stated,
    "contact_for_lead": contact_for_lead,
}


def judge_labels(case: dict, result: dict | None, brief: dict) -> dict[str, bool | None]:
    """Each label met or not; None, not judged, where the worker wrote no result."""
    out: dict[str, bool | None] = {}
    for label in case.get("labels") or []:
        judge = label["judge"]
        out[label["id"]] = None if result is None else JUDGES[judge["kind"]](result, judge, brief)
    return out


# --- the time -------------------------------------------------------------------------


def timing(events: list[dict], wall_s: float, worker: Any | None = None) -> dict[str, Any]:
    """The trial's clock: the hooks' per tool call and for the worker's span, the transcript's per turn.

    ``events`` rows: ``{t, kind, agent, id, tool}``, ``t`` seconds from the
    query, ``kind`` one of ``pre``, ``post``, ``failed`` (a tool call by
    ``id``), ``start``, ``stop`` (the worker). ``worker`` is the worker's
    `transcript_stats.AgentStats`: its model, tool and idle seconds and each
    turn's model seconds; None where no transcript was read. The SDK hands a
    worker's messages over in bursts, so their arrival times no turn: the first
    live trial's first turn "took" 0.14 s by it. Calls of one turn run side by
    side, so the calls' seconds may sum past the wall.
    """
    pres = {e["id"]: e for e in events if e["kind"] == "pre"}
    ends = {e["id"]: e for e in events if e["kind"] in ("post", "failed")}
    calls = [
        {
            "agent": pre["agent"],
            "tool": pre["tool"],
            "s": round(ends[i]["t"] - pre["t"], 2) if i in ends else None,
            "failed": ends[i]["kind"] == "failed" if i in ends else None,
        }
        for i, pre in sorted(pres.items(), key=lambda item: item[1]["t"])
    ]
    start = next((e["t"] for e in events if e["kind"] == "start"), None)
    stop = next((e["t"] for e in reversed(events) if e["kind"] == "stop"), None)
    return {
        "wall_s": round(wall_s, 1),
        "worker_s": round(stop - start, 1) if start is not None and stop is not None else None,
        "worker_model_s": round(worker.model_s, 1) if worker else None,
        "worker_tool_s": round(worker.tool_s, 1) if worker else None,
        "worker_idle_s": round(worker.idle_s, 1) if worker else None,
        "worker_turns_s": list(worker.turn_model_s) if worker else None,
        "tool_calls": calls,
    }


def worker_stats(agents: list[Any] | None, brief_path: str) -> Any | None:
    """The worker started with this brief, matched as the run benchmark matches its trace."""
    name = Path(brief_path).name
    return next(
        (a for a in (agents or [])[1:] if a.prompt and name in a.prompt and brief_path in a.prompt),
        None,
    )


# --- one trial measured ---------------------------------------------------------------


def _digest(paths: list[Path]) -> str:
    sha = hashlib.sha256()
    for path in paths:
        sha.update(path.name.encode())
        sha.update(path.read_bytes() if path.is_file() else b"")
    return sha.hexdigest()[:12]


def _brief_digest(brief: dict) -> str:
    """The brief less what differs by run: its id, time and paths."""
    kept = {k: v for k, v in brief.items() if k not in ("run_id", "created_at", "output_path")}
    text = json.dumps(kept, sort_keys=True)
    output = brief.get("output_path")
    if output and Path(output).is_absolute():
        text = text.replace(f"{Path(output).parents[2]}/", "")
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def commit_state(repo: Path = REPO) -> tuple[str | None, bool | None]:
    """The commit a trial ran on, and whether `src/`, `docs/` or `.claude/` differ from it."""
    try:
        commit = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = bool(
            subprocess.run(
                ["git", "-C", str(repo), "status", "--porcelain", "--", "src", "docs", ".claude"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
        )
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = None, None
    return commit, dirty


def versions(case: dict, run: Path, brief: dict, repo: Path = REPO) -> dict[str, Any]:
    """What the trial ran under; a model or an instruction change starts a new baseline."""
    commit, dirty = commit_state(repo)
    worker_file = repo / ".claude" / "agents" / f"{case['worker']}.md"
    return {
        "package": gpx_to_trip.__version__,
        "commit": commit,
        "dirty": dirty,
        "instructions": _digest([worker_file, *(repo / p for p in INSTRUCTIONS)]),
        "contract": _digest(sorted((run / "workers" / "contract").glob("*"))),
        "brief": _brief_digest(brief),
    }


def save_result(run: Path, inbox: Path) -> dict[str, Any] | None:
    """`save-worker-result` on the worker's file, as the coordinator would run it; its envelope."""
    if not inbox.is_file():
        return None
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        try:
            cli_main(["save-worker-result", str(inbox), "--run", str(run)], full=True)
        except SystemExit:
            pass
    envelope = json.loads(out.getvalue())
    return {
        "status": envelope.get("status"),
        "codes": sorted(replay_scenario.issue_codes(envelope)),
    }


def measure_trial(
    case: dict, run: Path, brief_path: str, agents: list[Any] | None
) -> dict[str, Any]:
    """The trial's figures from its run, after the save: task 6's, task 1's and the labels."""
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    inbox = Path(str(brief.get("output_path")))
    written = run_benchmark._json(inbox) if inbox.is_file() else None
    saved = save_result(run, inbox)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    # Only the trial's brief: an empty case's run holds the brief it was copied from too.
    rows = [
        r
        for r in manifest.get("documents") or []
        if r.get("kind") != "brief" or r.get("path") == brief_path
    ]
    events_path = run / "events.jsonl"
    events = [
        json.loads(line)
        for line in events_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    figures = run_benchmark.worker_figures(run, rows, events, agents)
    return {
        "run": run.name,
        "brief": brief_path,
        "versions": versions(case, run, brief),
        "save": saved,
        "worker": next(iter(figures.values()), None),
        "graders": {o.property: o.outcome for o in grade_run.grade(run, "trial")},
        "labels": judge_labels(case, written, brief),
    }


# --- the set: spread and comparison ---------------------------------------------------

# Each measure, by its path in a trial's record.
MEASURES = {
    "output_tokens": ("worker", "trace", "output_tokens"),
    "peak_context_tokens": ("worker", "trace", "peak_context_tokens"),
    "turns": ("worker", "trace", "turns"),
    "web_calls": ("worker", "trace", "web_calls"),
    "writing_turn_output_tokens": ("worker", "trace", "writing_turn_output_tokens"),
    "retrievals_spent": ("worker", "retrievals_spent"),
    "candidates": ("worker", "candidates"),
    "sources_written": ("worker", "sources_written"),
    "refused_saves": ("worker", "refused_saves"),
    "hours_answered": ("worker", "hours_answered"),
    "schedules": ("worker", "schedules"),
    "schedules_unreadable": ("worker", "schedules_unreadable"),
    "refused_calls": ("worker", "trace", "refused_calls"),
    "wall_s": ("time", "wall_s"),
    "worker_s": ("time", "worker_s"),
    "worker_model_s": ("time", "worker_model_s"),
    "worker_tool_s": ("time", "worker_tool_s"),
    "cost_usd": ("cost", "total_usd"),
    "worker_cost_usd": ("cost", "worker_usd"),
}


def _at(record: dict, path: tuple[str, ...]) -> Any:
    value: Any = record
    for key in path:
        value = value.get(key) if isinstance(value, dict) else None
    return value


def _median(values: list[float]) -> float:
    middle = statistics.median(values)
    return round(middle, 1) if abs(middle) >= 1 else round(middle, 4)


def spread(
    trials: list[dict], measures: dict[str, tuple[str, ...]] = MEASURES
) -> dict[str, dict[str, Any]]:
    """Per measure: the trials that have it, and their min, median and max."""
    out = {}
    for name, path in measures.items():
        values = [v for t in trials if isinstance(v := _at(t, path), int | float)]
        out[name] = {
            "n": len(values),
            "min": min(values) if values else None,
            # A figure under 1, a cost in dollars, keeps four places: one would read 0.0.
            "median": _median(values) if values else None,
            "max": max(values) if values else None,
        }
    return out


def summary(case: dict, trials: list[dict]) -> dict[str, Any]:
    """The set's record: per trial and as spread, labels k of n, what each trial read and was told."""
    traces = [(t.get("worker") or {}).get("trace") or {} for t in trials]
    saves = [set((t.get("worker") or {}).get("save_codes") or []) for t in trials]
    return {
        "format": FORMAT,
        "case": case["id"],
        # Every distinct set of versions the trials ran under: one, in a sound set.
        "versions": [
            json.loads(v)
            for v in sorted({json.dumps(t.get("versions") or {}, sort_keys=True) for t in trials})
        ],
        "spread": spread(trials),
        "schema_read": f"{sum(1 for tr in traces if tr.get('schema_read'))} of {len(trials)}",
        "save_codes": sorted(
            {c for t in trials for c in ((t.get("worker") or {}).get("save_codes") or [])}
        ),
        "off_brief": sorted({w for tr in traces for w in tr.get("off_brief") or []}),
        "refused": sorted({c for tr in traces for c in tr.get("refused") or []}),
        # A prefetched page fetched again: the trace's, since a worker may record no source for it.
        "prefetched_fetched": f"{sum(1 for tr in traces if tr.get('prefetched_fetched'))} "
        f"of {len(trials)}",
        # A `confirmed` the intake saved as a `lead`: the save's code, read on purpose.
        "below_bar": f"{sum(1 for c in saves if 'worker_claim_below_bar' in c)} of {len(trials)}",
        "labels": grade_run.labels_k_of_n(case, [t.get("labels") or {} for t in trials]),
        # Figures only: the session and its clock time stay in the trial's own file.
        "trials": [{k: v for k, v in t.items() if k not in PRIVATE} for t in trials],
    }


def compare(baseline: dict | None, current: dict) -> list[str]:
    """Lines of the comparison: versions that differ, each measure's spread, labels; nothing fails."""
    lines = []
    if baseline is None:
        lines.append("No baseline: this set's figures only.")
    else:
        keys = (
            "package",
            "commit",
            "instructions",
            "contract",
            "brief",
            "model",
            "coordinator",
            "pages",
            "claude_code",
        )

        def seen(record: dict, key: str) -> set[str]:
            return {json.dumps(v.get(key)) for v in record.get("versions") or []}

        old = {k: seen(baseline, k) for k in keys}
        new = {k: seen(current, k) for k in keys}
        moved = [k for k in old if old[k] != new[k]]
        lines.append("Versions that differ: " + (", ".join(moved) if moved else "none"))
    lines.append("")
    lines.append("| Measure | Baseline min / median / max (n) | This set |")
    lines.append("|---|---|---|")

    def cell(row: dict | None) -> str:
        if not row or not row.get("n"):
            return "—"
        return f"{row['min']} / {row['median']} / {row['max']} ({row['n']})"

    for name in MEASURES:
        before = (baseline or {}).get("spread", {}).get(name)
        lines.append(f"| {name} | {cell(before)} | {cell(current['spread'].get(name))} |")
    for key in (
        "schema_read",
        "save_codes",
        "off_brief",
        "refused",
        "prefetched_fetched",
        "below_bar",
    ):
        before = (baseline or {}).get(key, "—")
        lines.append(f"| {key} | {before} | {current.get(key)} |")
    for label, now in current["labels"].items():
        before = (baseline or {}).get("labels", {}).get(label, "—")
        lines.append(f"| label {label} | {before} | {now} |")
    return lines


# --- the live trial -------------------------------------------------------------------


def source_repo(repo: Path = REPO) -> Path | None:
    """The checkout this worktree was made from; None where ``repo`` is no worktree."""
    if (repo / ".git").is_dir():
        return None
    common = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return Path(common).parent


def denied_reads(results: Path, source: Path) -> list[str]:
    """Read deny rules: every transcript folder, every session's scratch, the source, the results.

    They bind the Read tool, the main session's and the worker's; the worker's
    path hook bounds it to its run in any case. No Bash runs in a worker trial.
    """
    paths = [PROJECTS, SCRATCH, source, results]
    return [f"Read(/{p}/**)" for p in paths]


class Recorder:
    """One trial's session: the hooks' rows and the messages, timed from the query."""

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.sent = time.monotonic()
        self.init: dict[str, Any] = {}
        self.result: dict[str, Any] = {}
        self.models: set[str] = set()

    def _row(self, kind: str, agent: str, ident: str | None, tool: str | None = None) -> None:
        self.events.append(
            {
                "t": round(time.monotonic() - self.sent, 3),
                "kind": kind,
                "agent": agent,
                "id": ident,
                "tool": tool,
            }
        )

    def hook(self, kind: str):
        async def callback(input_data, tool_use_id, context):
            tool = input_data.get("tool_name")
            if kind in ("start", "stop"):
                agent = "worker"
            elif "agent_id" in input_data:
                agent = "worker" if input_data.get("agent_id") else "coordinator"
            else:
                # The main session only delegates: any other tool is the worker's.
                agent = "coordinator" if tool == "Agent" else "worker"
            self._row(kind, agent, tool_use_id or input_data.get("tool_use_id"), tool)
            return {}

        return callback

    def take(self, message: Any) -> None:
        kind = type(message).__name__
        if kind == "SystemMessage" and getattr(message, "subtype", None) == "init":
            data = getattr(message, "data", {}) or {}
            self.init = {
                k: data.get(k) for k in ("session_id", "model", "claude_code_version", "tools")
            }
        elif kind == "AssistantMessage":
            agent = "worker" if getattr(message, "parent_tool_use_id", None) else "coordinator"
            if agent == "worker" and getattr(message, "model", None):
                self.models.add(message.model)
        elif kind == "ResultMessage":
            self.ended = time.monotonic()
            self.result = {
                k: getattr(message, k, None)
                for k in (
                    "subtype",
                    "is_error",
                    "num_turns",
                    "session_id",
                    "duration_ms",
                    "total_cost_usd",
                )
            }
            self.result["usage"] = getattr(message, "usage", None)
            self.result["model_usage"] = getattr(message, "model_usage", None)


def cost(result: dict, worker_models: set[str]) -> dict[str, float | None]:
    """The trial's cost as the SDK billed it, and the worker's share: its models' `costUSD`.

    The rest is the main session's, which only hands the brief over. Unknown,
    never zero, where the SDK gave no figure.
    """
    usage = result.get("model_usage") or {}
    shares = [
        u.get("costUSD")
        for model, u in usage.items()
        if model in worker_models and isinstance(u, dict)
    ]
    total = result.get("total_cost_usd")
    return {
        "total_usd": round(total, 4) if isinstance(total, int | float) else None,
        "worker_usd": round(sum(shares), 4)
        if shares and all(isinstance(v, int | float) for v in shares)
        else None,
    }


def _project_folder(path: Path) -> str:
    """The harness's transcript folder name for a working directory (testing § 11)."""
    return str(path).replace("/", "-").replace(".", "-")


async def run_trial(
    case: dict, number: int, results: Path, source: Path, pages: dict[str, str] | None = None
) -> dict[str, Any]:
    """One live trial: the state, the session, the save, the figures; the run moved to results."""
    import anyio
    from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient, HookMatcher

    run, brief_path = trial_state(case, pages=pages)
    page_counts = pages_in(REPO / "recordings")
    brief_abs = (run / brief_path).resolve()
    recorder = Recorder()
    hooks = {
        "PreToolUse": [HookMatcher(matcher=None, hooks=[recorder.hook("pre")])],
        "PostToolUse": [HookMatcher(matcher=None, hooks=[recorder.hook("post")])],
        "PostToolUseFailure": [HookMatcher(matcher=None, hooks=[recorder.hook("failed")])],
        "SubagentStart": [HookMatcher(matcher=None, hooks=[recorder.hook("start")])],
        "SubagentStop": [HookMatcher(matcher=None, hooks=[recorder.hook("stop")])],
    }
    options = ClaudeAgentOptions(
        cwd=str(REPO),
        cli_path=shutil.which("claude"),
        system_prompt={"type": "preset", "preset": "claude_code"},
        setting_sources=["project"],
        strict_mcp_config=True,
        tools=WORKER_TOOLS,
        allowed_tools=planner_session.allowed(WORKER_TOOLS),
        skills=[],  # the main session delegates only: no skill listed
        disallowed_tools=denied_reads(results, source),
        permission_mode="acceptEdits",
        max_turns=MAX_TURNS,
        hooks=hooks,
        model=COORDINATOR["model"],
        effort=COORDINATOR["effort"],
    )
    message = (
        f"Delegate to the {case['worker']} agent, in the foreground, with this brief and "
        f"nothing else: {brief_abs}. When it returns, say only «done»."
    )
    started = datetime.now(UTC).isoformat()
    async with ClaudeSDKClient(options=options) as client:
        recorder.sent = time.monotonic()
        with anyio.fail_after(TRIAL_LIMIT_S):
            await client.query(message)
            async for streamed in client.receive_response():
                recorder.take(streamed)
    ended = getattr(recorder, "ended", time.monotonic())
    session = recorder.init.get("session_id") or recorder.result.get("session_id")
    transcript = PROJECTS / _project_folder(REPO) / f"{session}.jsonl"
    agents = transcript_stats.session_stats(transcript, run.name) if transcript.is_file() else None
    record = measure_trial(case, run, brief_path, agents)
    record["versions"].update(
        model=", ".join(sorted(recorder.models)) or None,
        coordinator=f"{COORDINATOR['model']} {COORDINATOR['effort']}",
        pages=f"{page_counts['real']} real, {page_counts['stand_in']} stand-ins",
        claude_code=recorder.init.get("claude_code_version"),
        sdk=importlib.metadata.version("claude-agent-sdk"),
    )
    record.update(
        trial=number,
        started=started,
        session=session,
        transcript_read=agents is not None,
        time=timing(recorder.events, ended - recorder.sent, worker_stats(agents, brief_path)),
        result=recorder.result,
        cost=cost(recorder.result, recorder.models),
    )
    kept = results / "runs" / f"{case['id']}-{number}-{run.name}"
    kept.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(run), kept)
    return record


async def run_set(
    case: dict,
    trials: int,
    results: Path,
    source: Path,
    stand_ins: bool = False,
    pages_from: tuple[Path, ...] = (),
) -> list[dict]:
    runs = page_runs(case, source, pages_from)
    pages = None if stand_ins else replay_scenario.recorded_pages(runs)
    out = []
    for number in range(1, trials + 1):
        record = await run_trial(case, number, results, source, pages)
        out.append(record)
        (results / f"worker-{case['id']}-trial-{number}.json").write_text(
            json.dumps(record, indent=2, ensure_ascii=False, default=str) + "\n", "utf-8"
        )
        worker = record.get("worker") or {}
        trace = worker.get("trace") or {}
        print(
            f"  trial {number}: {trace.get('output_tokens')} output, "
            f"{record['time']['worker_s']} s worker, labels {record['labels']}",
            file=sys.stderr,
        )
    return out


# --- the command ----------------------------------------------------------------------


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("case", type=Path, help="The case's folder.")
    parser.add_argument("--trials", type=int, help="Trials in the set; the case's by default.")
    parser.add_argument("--set", type=Path, help="Compare a set already written; run nothing.")
    parser.add_argument("--write-baseline", action="store_true", help="Write benchmark.json.")
    parser.add_argument(
        "--stand-ins",
        action="store_true",
        help="Keep the prefetch's authored stand-ins; by default recorded runs' pages replace them.",
    )
    parser.add_argument(
        "--pages-from",
        type=Path,
        action="append",
        default=[],
        help="A folder of recorded runs to read pages from as well (repeatable).",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        case = load_case(args.case)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if args.set is not None:
        current = json.loads(args.set.read_text(encoding="utf-8"))
        if current.get("case") != case["id"]:
            print(
                f"{args.set} is a set of {current.get('case')}, not {case['id']}", file=sys.stderr
            )
            return 1
    else:
        source = source_repo()
        if source is None:
            print(
                f"{REPO} is the source checkout: run from a trial worktree (testing § 7)",
                file=sys.stderr,
            )
            return 1
        import anyio

        results = REPO.parent / "results"
        results.mkdir(exist_ok=True)
        trials = anyio.run(
            run_set,
            case,
            args.trials or TRIALS,
            results,
            source,
            args.stand_ins,
            tuple(args.pages_from),
        )
        current = summary(case, trials)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        out = results / f"worker-{case['id']}-{stamp}.json"
        out.write_text(
            json.dumps(current, indent=2, ensure_ascii=False, default=str) + "\n", "utf-8"
        )
        print(f"Set written: {out}", file=sys.stderr)
    baseline_path = args.case / BENCHMARK
    baseline = (
        json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.is_file() else None
    )
    if args.json:
        print(
            json.dumps(
                {"case": case["id"], "baseline": baseline is not None, "set": current},
                ensure_ascii=False,
                default=str,
            )
        )
    else:
        print(f"# Worker benchmark: {case['id']}\n")
        print("\n".join(compare(baseline, current)))
    if args.write_baseline:
        # A tracked record holds figures only, whatever set it is written from.
        kept = {
            **current,
            "trials": [{k: v for k, v in t.items() if k not in PRIVATE} for t in current["trials"]],
        }
        baseline_path.write_text(
            json.dumps(kept, indent=1, ensure_ascii=False, default=str) + "\n", "utf-8"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
