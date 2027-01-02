"""The smoke run: the planner against a rider model, the whole workflow live, graded from documents.

    cd T/repo && uv run --group trials python scripts/testing/smoke_run.py \\
        tests/fixtures/smoke/SCENARIO [--network live|recorded] [--rider-model M] \\
        [--trials N] [--skip-probes] [--against EARLIER.json] [--json] \\
        [--planner-model M] [--planner-effort E]   # default sonnet, high
        [--recorded-delays] [--web]   # the conversation held with the web UI's server
    uv run python scripts/testing/smoke_run.py tests/fixtures/smoke/SCENARIO --set SET.json \
        [--against EARLIER.json]

Testing § 13, *The smoke run* (L3). A scenario (`scenario.json`, testing § 8)
holds the rider's opening words as written, the ride's date, the rider's
brief, its turning points, its caps and its track's probe file. Each run:

1. **The probes** (`probes.py`): discovery live over the track, the cache
   off; a miss refuses the start (exit 3), since with discovery's data missing
   no expectation could be met. `--skip-probes` starts anyway, the run marked
   `probes_skipped`. Skipped under `--network recorded`. Then a wait of the
   queries' declared timeout before the session: Overpass refuses a query
   from one address while the same query sent less than that ago still holds
   its slot (`duplicate_query`, D-11), and the planner's discovery sends the
   probes' queries again.
2. **A fresh working directory**: a worktree of this one's commit, its
   uncommitted files copied in, `uv sync`ed. Its own transcript folder stays
   readable, since the skill's close exports the dialogue from it; every
   other transcript folder, every other session's scratch, the source
   checkout, this worktree, the results, and the fresh one's `tests/` and
   `docs/plan/` are denied (testing § 12).
3. **The session** (the Agent SDK, testing § 11), the planner on Sonnet at
   high unless `--planner-model` and `--planner-effort` say otherwise: the planning tools with
   `Agent`, `WebSearch` and `WebFetch`; Bash in the sandbox with any host
   allowed (`live`, the prefetch's websites included), or none, discovery and
   the prefetch answering from recordings (`recorded`), at once or, with
   `--recorded-delays`, after as long as the server took; the workers are live
   in both. The opening
   is sent as written; after each reply the rider model (`rider_model.py`)
   writes the next message from the brief, the dialogue as the rider sees it,
   and a turning point fired on the run's documents. A reply that asks nothing
   while a background task runs waits for that task's turn; every 5 min with
   none, the rider asks for a very short progress update, counted apart from
   the rider messages. With `--web` the web UI's server, started in the fresh
   directory, holds the session, and the runner talks to it as the page does
   (`smoke_web.py`); the rest is the same.
4. **The stop**: `closed` when the run's manifest is; at 80% of any cap the
   rider model accepts the plan as it stands (`wrapped_up`); at a cap the
   runner stops (`abandoned`). The run is graded on the documents it has.
5. **The grading**: task 1's properties on the `trial` record with the
   runner's dialogue; the labels by their judges (`place_in_plan`,
   `request_value`, `stop_line_minutes`); the run's own register against the
   probes (a miss marks the run `unreliable`, counted in no k of n); the
   calls that opened a `stages/` document by Bash or Read; whether the
   opening's file mention became an attachment.
6. The run moved to `T/results/runs/`, the fresh worktree removed.

The set is written to `T/results/smoke-<scenario>-<stamp>.json`, beside
each run's own record, and its figures are reported against the scenario's
caps. No baseline is tracked while the instructions, the rider model and the
scenarios change nearly every run (owner, 2026-11-27): the caps, set at 1.5×
what the draft's runs measured, are the tracked reference, and `--against`
compares with an earlier set on demand. Nothing fails (testing § 4).

Exit codes: 0 run; 1 not run, the reason on stderr; 3 the probes or the
sandbox probe refused the start.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Self

from gpx_to_trip.constants.network import DEFAULT_QUERY_TIMEOUT_S
from gpx_to_trip_tools import (
    export_dialogue,
    grade_run,
    planner_trial,
    probes,
    rider_model,
    session_cost,
    smoke_web,
    transcript_stats,
    worker_trial,
)
from gpx_to_trip_tools.paths import REPO


def wait_out_probes(sleep=time.sleep) -> float:
    """Wait the queries' declared timeout after live probes, before the session.

    The planner's discovery sends the probes' queries again from the same
    address, and Overpass refuses each as `duplicate_query` while the probe's
    is younger than its declared timeout (D-11): 12 refusals in the
    route-1-baseline smoke run of 2026-12-26, each within 116 s of its probe.
    A fixed wait, not one timed from the probes' last send: a few seconds more,
    and no event log read. Only under `--network live`, the one case where
    both the probes and the planner query Overpass.
    """
    print(
        f"Waiting {DEFAULT_QUERY_TIMEOUT_S} s: Overpass refuses a repeat of a probe's "
        "query until its declared timeout has passed.",
        file=sys.stderr,
    )
    sleep(DEFAULT_QUERY_TIMEOUT_S)
    return DEFAULT_QUERY_TIMEOUT_S


PROJECTS = planner_trial.PROJECTS
SCRATCH = planner_trial.SCRATCH
FORMAT = 1
TRIALS = 1
# The session a rider's launcher starts (scripts/runtime/plan_trip.sh).
TOOLS = planner_trial.planner_session.TOOLS
# Per message: the planner's turns and the wall clock; the run's caps are the scenario's.
MAX_TURNS = 200
MESSAGE_LIMIT_S = 30 * 60
# How long a reply that asks nothing waits for a background task's own turn before the
# rider asks for a short progress update (owner, 2026-11-27); a ping is no rider message.
PROGRESS_S = 5 * 60
PROGRESS_SAY = "Ask the assistant, in a few words, for a very short progress update; nothing else."
WRAP_UP = 0.8
DOMAINS = planner_trial.planner_session.DOMAINS
# The planner a smoke run starts by default (owner, 2026-11-30): cheaper than Opus at
# medium, and its labels held on route-1-baseline; the launcher's default since 2026-12-29.
PLANNER_MODEL = "sonnet"
PLANNER_EFFORT = "high"
NETWORKS = ("live", "recorded")
# A run's own file keeps these; the set holds figures.
PRIVATE = ("dialogue", "replies", "rider", "session", "started", "calls_opened")
STOP_KEYS = ("rider_messages", "output_tokens", "wall_s")


# --- the scenario ---------------------------------------------------------------------


def load_scenario(folder: Path) -> dict[str, Any]:
    """A smoke scenario, checked as every scenario is and as an L3 one; a ValueError."""
    path = folder / "scenario.json"
    scenario = grade_run.load_scenario(path)
    problems = []
    if scenario["level"] != "L3" or scenario["record"] != "trial":
        problems.append("not an L3 trial")
    if not str(scenario.get("opening") or "").strip():
        problems.append("no opening")
    try:
        rider_model.check_brief(scenario.get("rider"))
    except ValueError as exc:
        problems.append(f"rider: {exc}")
    stop = scenario.get("stop") or {}
    if set(stop) != set(STOP_KEYS) or not all(
        isinstance(v, int | float) and v > 0 for v in stop.values()
    ):
        problems.append(f"stop is not {{{', '.join(STOP_KEYS)}}}, each a positive number")
    for turn in scenario.get("turns") or []:
        after = (turn or {}).get("after") or {}
        if not (turn.get("id") and turn.get("say") and set(after) & set(TRIGGERS)):
            problems.append(f"a turn is not {{id, after: {{{'|'.join(TRIGGERS)}}}, say}}: {turn!r}")
        if not isinstance(turn.get("verbatim", False), bool):
            problems.append(f"a turn's verbatim is true or false: {turn!r}")
    for label in scenario.get("labels") or []:
        kind = (label.get("judge") or {}).get("kind")
        if kind is not None and kind not in JUDGES:
            problems.append(f"{label['id']}: no judge {kind!r}")
        if kind in planner_trial.READS_THE_SESSION:
            problems.append(
                f"{label['id']}: {kind} reads a trial's reply or commands, which a smoke run "
                "does not judge; its python reads are the record's `python_reads`"
            )
        if kind == "request_value":
            stale = planner_trial.request_path_problem(str(label["judge"].get("path")))
            if stale:
                problems.append(f"{label['id']}: {stale}")
    probe_path = (folder / str(scenario.get("probes"))).resolve()
    if not probe_path.is_file():
        problems.append(f"probes {scenario.get('probes')} is no file")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return {**scenario, "dir": folder, "probe_file": probe_path}


# --- the run's documents, as the rider and the judges read them -------------------------


def find_run(work: Path) -> Path | None:
    """The run the planner created: the one manifest in the working directory's `runs/`."""
    manifests = sorted((work / "runs").glob("*/manifest.json"))
    return manifests[-1].parent if manifests else None


def _register(run: Path) -> dict[str, str]:
    """Each discovered place's ref (`node/123`) to its name, over every pass the run holds."""
    out: dict[str, str] = {}
    for row in planner_trial.documents(run):
        if row.get("kind") == "places":
            document = json.loads((run / row["path"]).read_text(encoding="utf-8"))
            for place in document.get("places") or []:
                if place.get("name"):
                    out[f"{place['osm_type']}/{place['osm_id']}"] = place["name"]
    return out


def _stop_names(stops: list[dict], register: dict[str, str]) -> list[str]:
    """A day's stops by the register's names; a stop at no place by its own name."""
    names = []
    for stop in stops:
        ref = (stop.get("placement") or {}).get("place_ref")
        names.append(register.get(ref) if ref in register else stop.get("name") or "")
    return names


def _newest(run: Path, kind: str) -> dict | None:
    rows = [d for d in planner_trial.documents(run) if d.get("kind") == kind]
    return max(rows, key=lambda d: d.get("number") or 0) if rows else None


def proposal_names(run: Path) -> list[str]:
    """The stops of the proposal being shown: the newest selection's variant, in its proposal."""
    selection = _newest(run, "selection")
    if selection is None:
        return []
    chosen = json.loads((run / selection["path"]).read_text(encoding="utf-8"))["variant_id"]
    stages = next(
        (p for p in selection.get("derived_from") or [] if p.startswith("stages/stages-")), None
    )
    stages_path = run / stages if stages else run / (_newest(run, "stages") or {}).get("path", "")
    if not stages_path.is_file():
        return []
    proposal = json.loads(stages_path.read_text(encoding="utf-8"))
    variant = next((v for v in proposal["variants"] if v["variant_id"] == chosen), None)
    if variant is None:
        return []
    register = _register(run)
    return [n for day in variant["days"] for n in _stop_names(day.get("stops") or [], register)]


def _plans(run: Path) -> list[dict]:
    """Every plan version the run holds, oldest first."""
    rows = [d for d in planner_trial.documents(run) if d.get("kind") == "plan"]
    rows.sort(key=lambda d: d.get("number") or 0)
    return [json.loads((run / d["path"]).read_text(encoding="utf-8")) for d in rows]


def _day(plan: dict | None, number: int) -> dict | None:
    return next((d for d in (plan or {}).get("days") or [] if d.get("day") == number), None)


def plan_names(run: Path, day: int | None = None) -> list[str]:
    """The stops of the newest plan version, or of its day ``day``, by the register's names."""
    plans = _plans(run)
    if not plans:
        return []
    register = _register(run)
    return [
        n
        for d in plans[-1]["days"]
        if day is None or d.get("day") == day
        for n in _stop_names(d.get("stops") or [], register)
    ]


def _holds(names: list[str], wanted: str) -> bool:
    return any(wanted.casefold() in n.casefold() for n in names)


def place_in_plan(run: Path, judge: dict, state: list[dict]) -> bool:
    """The newest plan stops at a place whose register name holds ``name``, case-folded.

    With ``day``, the stop is one of that day's.
    """
    return _holds(plan_names(run, judge.get("day")), judge["name"])


def day_ends_at_km(run: Path, judge: dict, state: list[dict]) -> bool:
    """The newest plan's day ``day`` ends within ``tolerance_km`` of ``km``."""
    plans = _plans(run)
    day = _day(plans[-1] if plans else None, judge["day"])
    return day is not None and abs(day["end_km"] - judge["km"]) <= judge["tolerance_km"]


def days_researched(run: Path, judge: dict, state: list[dict]) -> bool:
    """Each of ``days`` has a research plan that a saved worker result spent retrievals on."""
    rows = planner_trial.documents(run)
    answered = {
        result.get("research_plan_version")
        for d in rows
        if d.get("kind") == "worker-result"
        for result in [planner_trial._json(run, d)]
        if result.get("retrievals_spent")
    }
    days = {
        plan.get("day")
        for d in rows
        if d.get("kind") == "research-plan"
        for plan in [planner_trial._json(run, d)]
        if plan.get("version") in answered
    }
    return set(judge["days"]) <= days


def day_kept(run: Path, judge: dict, state: list[dict]) -> bool:
    """Day ``day`` is the same in the newest plan as in the first: start, end, stops and minutes.

    False where only one plan was saved: a correction that never reached a plan
    shows nothing about the days it should leave alone.
    """
    plans = _plans(run)
    if len(plans) < 2:
        return False
    register = _register(run)

    def shape(day: dict | None) -> tuple | None:
        if day is None:
            return None
        stops = day.get("stops") or []
        minutes = [s.get("minutes") for s in stops]
        names = _stop_names(stops, register)
        return (day.get("start_time"), day.get("end_km"), list(zip(names, minutes, strict=True)))

    first = shape(_day(plans[0], judge["day"]))
    return first is not None and first == shape(_day(plans[-1], judge["day"]))


def stop_line_minutes(run: Path, judge: dict, state: list[dict]) -> bool:
    """Task 8's judge from the edit on: the line at the minutes in the request version that first
    states them and every one after, and no stop reading since overriding them.

    The state task 8's judge takes is every document written before that
    version: a whole run's earlier readings held the old minutes, rightly.
    """
    rows = sorted(
        (d for d in planner_trial.documents(run) if d.get("kind") == "request-record"),
        key=lambda d: d.get("number") or 0,
    )
    word = judge["line"].lower()

    def holds(row: dict) -> bool:
        lines = planner_trial._json(run, row)["request"].get("mandatory_stops") or []
        named = [x for x in lines if word in x.lower()]
        return len(named) == 1 and planner_trial.stated_minutes(named[0]) == judge["minutes"]

    first = None
    for row in reversed(rows):
        if not holds(row):
            break
        first = row
    if first is None:
        return False
    before = [
        d
        for d in planner_trial.documents(run)
        if (d.get("written_at") or "") < (first.get("written_at") or "")
    ]
    return planner_trial.stop_line_minutes(run, judge, before)


JUDGES = {
    **planner_trial.JUDGES,
    "stop_line_minutes": stop_line_minutes,
    "place_in_plan": place_in_plan,
    "day_ends_at_km": day_ends_at_km,
    "days_researched": days_researched,
    "day_kept": day_kept,
}

TRIGGERS = {
    "proposal_has": lambda run, value: all(_holds(proposal_names(run), n) for n in value),
    "plan_saved": lambda run, value: bool(value) and _newest(run, "plan") is not None,
}


def verbatim_answer(turn: dict | None) -> dict[str, Any] | None:
    """A verbatim turn's message as the rider's answer, sent as written; None for any other.

    No model is asked, so it answers no pending question: a scenario marks a
    turn verbatim only where the planner waits on none, such as after a saved
    plan, and where the recording quotes the words.
    """
    if not (turn and turn.get("verbatim")):
        return None
    return {
        "reply": turn["say"],
        "off_brief": [],
        "complaints": [],
        "accept": False,
        "usage": None,
        "cost_usd": 0.0,
        "wall_s": 0.0,
    }


def due_turn(scenario: dict, run: Path | None, fired: set[str]) -> dict | None:
    """The first turning point not yet fired whose condition the run's documents now meet."""
    if run is None:
        return None
    for turn in scenario.get("turns") or []:
        if turn["id"] in fired:
            continue
        if all(TRIGGERS[key](run, value) for key, value in turn["after"].items()):
            return turn
    return None


def judge_labels(scenario: dict, run: Path | None) -> dict[str, bool | None]:
    """Each label met or not, on the run's documents; None where no run was created."""
    out: dict[str, bool | None] = {}
    for label in scenario.get("labels") or []:
        judge = label.get("judge") or {}
        if judge.get("kind") not in JUDGES:
            continue
        out[label["id"]] = None if run is None else bool(JUDGES[judge["kind"]](run, judge, []))
    return out


def stages_opened(calls: list[dict]) -> list[str]:
    """The planner's Bash and Read calls that opened a stage or adjustment document (0.6.0)."""
    out = []
    for call in calls:
        tool = call.get("tool")
        text = json.dumps(call.get("input") or {}, ensure_ascii=False)
        if tool in ("Bash", "Read") and (
            "stages/stages-v" in text or "stages/adjustment-v" in text
        ):
            out.append(f"{tool}: {text[:200]}")
    return out


# --- the working directory and its isolation --------------------------------------------


def _git(*argv: str, cwd: Path) -> str:
    done = subprocess.run(["git", *argv], cwd=cwd, capture_output=True, text=True, check=True)
    return done.stdout


def fresh_worktree(base: Path, stamp: str, web: bool = False) -> tuple[Path, list[str]]:
    """A worktree of this one's commit with its uncommitted files copied in, synced; the files."""
    work = base / f"run-{stamp}"
    _git("worktree", "add", "--detach", str(work), "HEAD", cwd=REPO)
    copied = []
    for line in _git("status", "--porcelain", "-uall", cwd=REPO).splitlines():
        status, path = line[:2], line[3:].split(" -> ")[-1]
        source = REPO / path
        if "D" in status:
            (work / path).unlink(missing_ok=True)
        elif source.is_file():
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, work / path)
        copied.append(path)
    subprocess.run(["uv", "sync", "-q", *(["--all-packages"] if web else [])], cwd=work, check=True)
    return work, copied


def remove_worktree(work: Path) -> None:
    subprocess.run(["git", "worktree", "remove", "--force", str(work)], cwd=REPO, check=False)


def denied_paths(work: Path, results: Path, source: Path) -> list[Path]:
    """What a smoke run must not read (testing § 12), its own transcript folder left readable.

    Every other transcript folder, the rider model's included (made before the
    session, so it is listed); every other session's scratch, and in its own
    every session's already there; the source checkout, this worktree, the
    results; and in the fresh worktree the fixtures and the plan files.
    """
    own = PROJECTS / worker_trial._project_folder(work)
    paths = [p for p in PROJECTS.iterdir() if p.is_dir() and p != own] if PROJECTS.is_dir() else []
    scratch_own = SCRATCH / worker_trial._project_folder(work)
    if SCRATCH.is_dir():
        paths += [p for p in SCRATCH.iterdir() if p.is_dir() and p != scratch_own]
    if scratch_own.is_dir():
        paths += [p for p in scratch_own.iterdir() if p.is_dir()]
    return [*paths, *hidden_paths(work, results, source)]


def hidden_paths(work: Path, results: Path, source: Path) -> list[Path]:
    """What a smoke run hides beyond a rider's session: the checkouts, results, tests, plans."""
    return [source, REPO, results, *(work / p for p in planner_trial.HIDDEN_IN_REPO)]


def domains_of(network: str) -> list[str]:
    return DOMAINS if network == "live" else []


def sandbox_settings(denied: list[Path], network: str) -> str:
    return json.dumps(planner_trial.planner_session.sandbox_settings(denied, domains_of(network)))


# --- the session ------------------------------------------------------------------------


class Recorder(planner_trial.Recorder):
    """The planner's own messages only: a worker's text is no reply to the rider.

    Background tasks are tracked, so a reply that asks nothing while one runs
    waits for its turn rather than drawing a rider message.
    """

    def __init__(self) -> None:
        super().__init__()
        self.open_tasks: set[str] = set()
        self.output_tokens = 0

    def take(self, message: Any) -> None:
        kind = type(message).__name__
        if kind == "TaskStartedMessage":
            self.open_tasks.add(message.task_id)
            return
        if kind == "TaskNotificationMessage":
            self.open_tasks.discard(message.task_id)
            return
        if kind == "AssistantMessage" and getattr(message, "parent_tool_use_id", None):
            return
        if kind == "ResultMessage":
            current = self.messages[-1]
            texts = "\n\n".join(t for t in current["texts"] if t.strip())
            message_result = getattr(message, "result", None)
            self.output_tokens += int(
                ((getattr(message, "usage", None) or {}).get("output_tokens")) or 0
            )
            super().take(message)
            # The rider reads every text of the turn, not only its last.
            reply = texts or message_result or ""
            current["reply"] = reply
            self.dialogue[-1]["text"] = reply
            current["texts"] = []
            return
        super().take(message)

    def resume(self) -> None:
        """A turn the planner starts itself (a task's notification), with no rider message."""
        self.messages.append(
            {"kind": "continued", "at_s": round(time.monotonic() - self.sent, 2), "texts": []}
        )


def session_env(
    work: Path, network: str, planner: dict[str, str | None], prefetch: bool, delays: bool = False
) -> dict[str, str]:
    """The environment the session's commands see, whoever holds the session."""
    # Empty, not inherited: the runner's own `uv run --with` environment would make every
    # `uv run gpx-to-trip` open with uv's "VIRTUAL_ENV does not match" warning, read by
    # the planner as part of each response (slice 9b, item 6).
    env = {"UV_OFFLINE": "1", "VIRTUAL_ENV": ""}
    for key, name in (
        ("model", "GPX_TO_TRIP_PLANNER_MODEL"),
        ("effort", "GPX_TO_TRIP_PLANNER_EFFORT"),
    ):
        if planner.get(key):
            env[name] = str(planner[key])
    # The requests' contact, the runner's own where it sets one (D-80).
    env |= planner_trial.contact_env()
    if network == "recorded":
        env["GPX_TO_TRIP_RECORDINGS"] = str(recordings_of(work))
        if delays:
            env["GPX_TO_TRIP_RECORDED_DELAYS"] = "on"
    if not prefetch:
        env["GPX_TO_TRIP_PREFETCH"] = "off"
    if planner.get("cache_ttl"):
        env["CLAUDE_CODE_PROMPT_CACHE_TTL"] = str(planner["cache_ttl"])
    return env


def web_setup(
    work: Path,
    results: Path,
    source: Path,
    network: str,
    planner: dict[str, str | None],
    prefetch: bool,
    delays: bool = False,
) -> dict[str, Any]:
    """The same session for the web UI's server to start: `session.launch.Setup`'s fields."""
    chosen = {key: planner[key] for key in ("model", "effort") if planner.get(key)}
    return {
        "denied": [str(path) for path in hidden_paths(work, results, source)],
        "domains": domains_of(network),
        "env": session_env(work, network, planner, prefetch, delays),
        **chosen,
    }


def session_options(
    recorder: Recorder,
    work: Path,
    results: Path,
    source: Path,
    network: str,
    planner: dict[str, str | None],
    prefetch: bool = True,
    delays: bool = False,
):
    """The session's options, the planner on ``planner``'s model and effort.

    Given ones reach `new-run` as the launcher's do, so the run's manifest
    records them.
    """
    from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

    denied = denied_paths(work, results, source)
    hooks = {
        name: [HookMatcher(matcher=None, hooks=[recorder.hook(kind)])]
        for name, kind in (
            ("PreToolUse", "pre"),
            ("PostToolUse", "post"),
            ("PostToolUseFailure", "failed"),
        )
    }
    env = session_env(work, network, planner, prefetch, delays)
    tools = TOOLS
    return ClaudeAgentOptions(
        cwd=str(work),
        cli_path=shutil.which("claude"),
        system_prompt={"type": "preset", "preset": "claude_code"},
        setting_sources=["project"],
        strict_mcp_config=True,
        tools=tools,
        allowed_tools=planner_trial.planner_session.allowed(tools),
        skills=planner_trial.planner_session.SKILLS,
        disallowed_tools=[f"Read(/{p}/**)" for p in denied],
        settings=sandbox_settings(denied, network),
        permission_mode="acceptEdits",
        max_turns=MAX_TURNS,
        env=env,
        hooks=hooks,
        model=planner.get("model"),
        effort=planner.get("effort"),
    )


def recordings_of(work: Path) -> Path:
    """Where a recorded run's answers are, in its working directory."""
    return work / "recordings"


def recording_sources(scenario: dict, repo: Path = REPO) -> tuple[Path, Path]:
    """The track's recordings: discovery's, committed, and the prefetch's pages, the trial's own."""
    stem = Path(scenario["track"]).stem
    return repo / "tests" / "fixtures" / "recordings" / stem, repo.parent / "recordings" / stem


def untimed_recordings(folders: tuple[Path, ...]) -> list[str]:
    """The map answers a run with delays could not hold back, a later folder's file winning."""
    found = {path.name: path for folder in folders for path in folder.glob("overpass-*.json")}
    return [
        name
        for name, path in sorted(found.items())
        if any("took_s" not in a for a in json.loads(path.read_text("utf-8"))["attempts"])
    ]


def recording_misses(run: Path | None) -> list[str]:
    """The run's calls a recording had no answer for, by command: holes, not findings (D-100)."""
    if run is None or not (run / "events.jsonl").is_file():
        return []
    out = []
    for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines():
        event = json.loads(line) if line.strip() else {}
        if "recording_missing" in (event.get("issue_codes") or []):
            out.append(str(event.get("command")))
    return out


def caps_reached(scenario: dict, recorder: Recorder, wall_s: float, share: float) -> list[str]:
    """The caps at ``share`` of their value or past it."""
    stop = scenario["stop"]
    rider = sum(1 for m in recorder.messages if m["kind"] in ("opening", "rider"))
    measured = {"rider_messages": rider, "output_tokens": recorder.output_tokens, "wall_s": wall_s}
    return [k for k in STOP_KEYS if measured[k] >= share * stop[k]]


def closed(run: Path | None) -> bool:
    if run is None:
        return False
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    return manifest.get("status") not in (None, "in_progress")


class SdkTalk:
    """The conversation over the SDK's client, as a session with no server between."""

    def __init__(self, options, recorder: Recorder) -> None:
        from claude_agent_sdk import ClaudeSDKClient

        self._client = ClaudeSDKClient(options=options)
        self._recorder = recorder

    async def __aenter__(self) -> Self:
        await self._client.__aenter__()
        return self

    async def __aexit__(self, *problem: object) -> None:
        await self._client.__aexit__(*problem)

    async def say(self, text: str, kind: str) -> bool:
        import anyio

        self._recorder.start(text, kind)
        await self._client.query(text)
        with anyio.fail_after(MESSAGE_LIMIT_S):
            async for streamed in self._client.receive_response():
                self._recorder.take(streamed)
        return True

    async def own_turn(self, seconds: float) -> bool:
        """The turn a background task's notification starts; False where none came in time."""
        import anyio

        self._recorder.resume()
        with anyio.move_on_after(seconds) as scope:
            async for streamed in self._client.receive_response():
                self._recorder.take(streamed)
        if scope.cancelled_caught:
            self._recorder.messages.pop()
            return False
        return True


async def converse(
    scenario: dict,
    talk: SdkTalk | smoke_web.WebTalk,
    recorder: Recorder,
    work: Path,
    rider_cwd: Path,
    rider_name: str,
) -> dict[str, Any]:
    """The opening, then a rider message per reply until the run closes or a cap stops it."""
    fired: list[dict] = []
    rider_calls: list[dict] = []
    outcome = {"stop": None, "wrapped_up": False, "caps": []}

    async def ask_rider(due: str | None, wrap: bool, turn: dict | None) -> dict[str, Any]:
        """The rider model's next message, one retry on a reply with no JSON; its call kept."""
        seen = [r for r in recorder.dialogue if r["role"] in ("rider", "planner")]
        answer = verbatim_answer(turn)
        for _ in range(0 if answer else 2):
            answer = await rider_model.rider_turn(
                scenario["rider"], seen, rider_cwd, due=due, wrap_up=wrap, model=rider_name
            )
            if answer["reply"] is not None:
                break
        keys = ("reply", "off_brief", "complaints", "accept", "usage", "cost_usd", "wall_s")
        rider_calls.append(
            {k: answer.get(k) for k in keys}
            | {
                "turn": turn["id"] if turn else None,
                "wrap_up": wrap,
                "progress": due == PROGRESS_SAY,
            }
        )
        return answer

    async with talk:
        recorder.sent = time.monotonic()
        await talk.say(scenario["opening"], "opening")
        while True:
            last = recorder.messages[-1].get("reply") or ""
            while recorder.open_tasks and "?" not in last:
                if not await talk.own_turn(PROGRESS_S):
                    if caps_reached(scenario, recorder, time.monotonic() - recorder.sent, 1.0):
                        break
                    ping = await ask_rider(PROGRESS_SAY, False, None)
                    if ping["reply"] is None:
                        break
                    await talk.say(ping["reply"], "progress")
                last = recorder.messages[-1].get("reply") or ""
            run = find_run(work)
            wall = time.monotonic() - recorder.sent
            if closed(run):
                outcome["stop"] = "closed"
                break
            over = caps_reached(scenario, recorder, wall, 1.0)
            if over:
                outcome.update(stop="abandoned", caps=over)
                break
            wrap = bool(caps_reached(scenario, recorder, wall, WRAP_UP))
            outcome["wrapped_up"] |= wrap
            turn = due_turn(scenario, run, {t["id"] for t in fired})
            answer = await ask_rider(turn["say"] if turn else None, wrap, turn)
            if answer["reply"] is None:
                outcome["stop"] = "rider_failed"
                break
            if turn:
                fired.append({"id": turn["id"], "at_message": len(rider_calls) + 1})
            if not await talk.say(answer["reply"], "rider") and turn:
                fired.pop()  # the planner wrote meanwhile, so the turning point is still due
    if outcome["wrapped_up"] and outcome["stop"] == "closed":
        outcome["stop"] = "wrapped_up"
    return {**outcome, "fired": fired, "rider_calls": rider_calls}


# --- one run measured -----------------------------------------------------------------


def opening_attachment(transcript: Path) -> bool | None:
    """Whether a file attachment precedes the first assistant turn: the `@` mention expanded."""
    if not transcript.is_file():
        return None
    for line in transcript.read_text(encoding="utf-8").splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("type") == "assistant":
            return False
        attachment = record.get("attachment") or {}
        if record.get("type") == "attachment" and attachment.get("type") in ("file", "new_file"):
            return True
    return False


def cost(transcript: Path, run: Path | None) -> dict[str, Any] | None:
    """The planner's figures and the workers' share apart, from the session's transcript."""
    if not transcript.is_file():
        return None
    agents = transcript_stats.session_stats(transcript, run.name if run else None)
    main, workers = agents[0], agents[1:]
    return {
        "turns": main.turns,
        "output_tokens": main.output_tokens,
        "cache_read_tokens": main.cache_read_tokens,
        "cache_write_tokens": main.cache_write_tokens,
        "first_context_tokens": main.first_context_tokens,
        "peak_context_tokens": main.peak_context_tokens,
        "tool_calls": len(main.calls),
        "model_s": round(main.model_s, 1),
        "tool_s": round(main.tool_s, 1),
        "workers": len(workers),
        "workers_output_tokens": sum(w.output_tokens for w in workers),
    }


def rider_cost(calls: list[dict]) -> dict[str, Any]:
    usage = [c.get("usage") or {} for c in calls]
    return {
        "calls": len(calls),
        "output_tokens": sum(int(u.get("output_tokens") or 0) for u in usage),
        "input_tokens": sum(
            int(u.get(k) or 0)
            for u in usage
            for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
        ),
        "wall_s": round(sum(c.get("wall_s") or 0 for c in calls), 1),
    }


def versions(scenario: dict, work: Path, rider_name: str) -> dict[str, Any]:
    commit, dirty = worker_trial.commit_state(REPO)
    return {
        "package": worker_trial.gpx_to_trip.__version__,
        "commit": commit,
        "dirty": dirty,
        "instructions": planner_trial._digest(work, planner_trial.INSTRUCTIONS),
        "rider_model": rider_name,
        "rider": rider_model.rider_revision(rider_name),
        "scenario": hashlib.sha256((scenario["dir"] / "scenario.json").read_bytes()).hexdigest()[
            :12
        ],
        "sdk": importlib.metadata.version("claude-agent-sdk"),
    }


def grade(scenario: dict, run: Path | None, recorder: Recorder) -> dict[str, Any]:
    """The properties, the labels and the probes on the run's own register."""
    if run is None:
        return {"properties": {}, "labels": judge_labels(scenario, None), "register_probes": None}
    dialogue = run.parent / f"{run.name}-smoke-dialogue.jsonl"
    dialogue.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recorder.dialogue), "utf-8"
    )
    properties = {o.property: o.outcome for o in grade_run.grade(run, "trial", dialogue=dialogue)}
    dialogue.unlink()
    try:
        register = probes.check_run(run, scenario["probe_file"])
    except ValueError:
        register = None
    return {
        "properties": properties,
        "labels": judge_labels(scenario, run),
        "register_probes": register,
    }


def rows_of(transcript: Path) -> list[dict]:
    return list(export_dialogue.rows_of([r for _, r in export_dialogue.main_chain(transcript)]))


def take_transcript(recorder: Recorder, transcript: Path) -> None:
    """What the SDK's messages tell of a session, read from its transcript: a server held it."""
    if not transcript.is_file():
        return
    records = [record for _, record in export_dialogue.main_chain(transcript)]
    recorder.calls = smoke_web.calls_of(records)
    recorder.init |= {
        "claude_code_version": next((r["version"] for r in records if r.get("version")), None),
        "model": next(
            (r["message"].get("model") for r in records if r["type"] == "assistant"), None
        ),
    }
    spends = session_cost.session_cost(transcript)
    by_model: dict[str, float] = {}
    for (_, model), spend in spends.items():
        if spend.total_usd is not None:
            by_model[model] = by_model.get(model, 0) + spend.total_usd
    recorder.result = {
        "total_cost_usd": session_cost.total(spends),
        "model_usage": {model: {"costUSD": usd} for model, usd in by_model.items()},
    }


async def run_once(
    scenario: dict,
    number: int,
    results: Path,
    source: Path,
    network: str,
    rider_name: str,
    probes_state: str,
    planner: dict[str, str | None],
    prefetch: bool,
    web: bool,
    delays: bool = False,
) -> dict[str, Any]:
    """One smoke run: the fresh worktree, the conversation, the grading; the run kept in results."""
    from claude_agent_sdk import ClaudeSDKError

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    work, copied = fresh_worktree(REPO.parent, stamp, web)
    if network == "recorded":
        for folder in recording_sources(scenario):
            shutil.copytree(folder, recordings_of(work), dirs_exist_ok=True)
    rider_cwd = results / "rider"
    rider_cwd.mkdir(parents=True, exist_ok=True)
    (PROJECTS / worker_trial._project_folder(rider_cwd)).mkdir(parents=True, exist_ok=True)
    recorder = Recorder()

    def transcript_of(session: str) -> Path:
        return PROJECTS / worker_trial._project_folder(work) / f"{session}.jsonl"

    if web:
        setup = web_setup(work, results, source, network, planner, prefetch, delays)
        talker = smoke_web.WebTalk(
            smoke_web.Server(work, setup, results / f"server-{stamp}"),
            recorder,
            transcript_of,
            rows_of,
            lambda transcript: transcript_stats.session_stats(transcript)[0].output_tokens,
            MESSAGE_LIMIT_S,
        )
    else:
        talker = SdkTalk(
            session_options(recorder, work, results, source, network, planner, prefetch, delays),
            recorder,
        )
    started = planner_trial._now()
    error, talk = None, {"stop": "error", "fired": [], "rider_calls": [], "caps": []}
    try:
        talk = await converse(scenario, talker, recorder, work, rider_cwd, rider_name)
    except (TimeoutError, ClaudeSDKError, smoke_web.WebError) as exc:  # kept as far as it went
        error = f"{type(exc).__name__}: {exc}"
    wall = time.monotonic() - recorder.sent
    run = find_run(work)
    session = recorder.init.get("session_id")
    transcript = transcript_of(session)
    if web:
        take_transcript(recorder, transcript)
    graded = grade(scenario, run, recorder)
    register = graded["register_probes"]
    misses = recording_misses(run)
    reliability = (
        "unreliable"
        if misses or register is None or not all(r["held"] for r in register)
        else probes_state
    )
    record = {
        "run_number": number,
        "started": started,
        "session": session,
        "network": network,
        "research": "live",
        "recording_misses": misses,
        "error": error,
        "run": run.name if run else None,
        "stop": talk["stop"],
        "caps": talk["caps"],
        "reliability": reliability,
        "versions": {
            **versions(scenario, work, rider_name),
            "network": network,
            **({} if prefetch else {"prefetch": "off"}),
            **({"recorded_delays": "on"} if delays else {}),
            **({"held_by": "web"} if web else {}),
            **({"cache_ttl": planner["cache_ttl"]} if planner.get("cache_ttl") else {}),
            "model": recorder.init.get("model"),
            "effort": planner.get("effort"),
            "claude_code": recorder.init.get("claude_code_version"),
            "copied": copied,
        },
        **graded,
        "fired": talk["fired"],
        "complaints": [c for call in talk["rider_calls"] for c in call.get("complaints") or []],
        "off_brief": [q for call in talk["rider_calls"] for q in call.get("off_brief") or []],
        "accepted": any(call.get("accept") for call in talk["rider_calls"]),
        "calls_opened": stages_opened(list(recorder.calls.values())),
        "python_read_calls": planner_trial.python_reads(
            [
                str((c.get("input") or {}).get("command") or "")
                for c in recorder.calls.values()
                if c.get("tool") == "Bash"
            ]
        ),
        "opening_attachment": opening_attachment(transcript),
        "rider_messages": sum(1 for m in recorder.messages if m["kind"] in ("opening", "rider")),
        "progress_asks": sum(1 for m in recorder.messages if m["kind"] == "progress"),
        "cost": cost(transcript, run),
        "rider_cost": rider_cost(talk["rider_calls"]),
        "dollars": planner_trial.dollars(
            recorder.result,
            [call.get("cost_usd") for call in talk["rider_calls"]],
            complete=error is None,
        ),
        "time": {
            "wall_s": round(wall, 1),
            "rider_s": rider_cost(talk["rider_calls"])["wall_s"],
            "messages_s": [
                round((m.get("ended_s") or wall) - m["at_s"], 1) for m in recorder.messages
            ],
        },
        "dialogue": recorder.dialogue,
        "rider": talk["rider_calls"],
    }
    if web:
        record["web"] = talker.record()
        record["dollars"]["estimated"] = True
    record["stages_opened"] = len(record["calls_opened"])
    record["python_reads"] = len(record["python_read_calls"])
    if run is not None:
        kept = results / "runs" / f"{scenario['id']}-{number}-{run.name}"
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(run), kept)
    remove_worktree(work)
    return record


# --- the set and its comparison ---------------------------------------------------------

MEASURES = {
    "output_tokens": ("cost", "output_tokens"),
    "cache_read_tokens": ("cost", "cache_read_tokens"),
    "cache_write_tokens": ("cost", "cache_write_tokens"),
    "peak_context_tokens": ("cost", "peak_context_tokens"),
    "turns": ("cost", "turns"),
    "workers_output_tokens": ("cost", "workers_output_tokens"),
    "rider_output_tokens": ("rider_cost", "output_tokens"),
    "rider_messages": ("rider_messages",),
    "stages_opened": ("stages_opened",),
    "python_reads": ("python_reads",),
    "wall_s": ("time", "wall_s"),
    "rider_s": ("time", "rider_s"),
    "cost_usd": ("dollars", "total_usd"),
    "session_usd": ("dollars", "session_usd"),
}


def summary(scenario: dict, runs: list[dict]) -> dict[str, Any]:
    """The set: spread, labels and properties k of n over the reliable finished runs, stops."""
    # An unreliable run says nothing about the planner, and one cut by an error (a
    # usage limit, a timeout) graded documents it never finished writing.
    counted = [r for r in runs if r.get("reliability") != "unreliable" and not r.get("error")]
    properties: dict[str, dict[str, int]] = {}
    for r in counted:
        for prop, outcome in (r.get("properties") or {}).items():
            properties.setdefault(prop, {}).setdefault(outcome, 0)
            properties[prop][outcome] += 1
    return {
        "format": FORMAT,
        "scenario": scenario["id"],
        "versions": [
            json.loads(v)
            for v in sorted(
                {
                    json.dumps(
                        {k: x for k, x in (r.get("versions") or {}).items() if k != "copied"},
                        sort_keys=True,
                    )
                    for r in runs
                }
            )
        ],
        "spread": worker_trial.spread(runs, MEASURES),
        "stops": dict(sorted(_count(r.get("stop") for r in runs).items())),
        "reliability": dict(sorted(_count(r.get("reliability") for r in runs).items())),
        "properties": properties,
        "labels": grade_run.labels_k_of_n(scenario, [r.get("labels") or {} for r in counted]),
        "fired": [len(r.get("fired") or []) for r in runs],
        "complaints": sum(len(r.get("complaints") or []) for r in runs),
        "opening_attachment": [r.get("opening_attachment") for r in runs],
        "runs": [{k: v for k, v in r.items() if k not in PRIVATE} for r in runs],
    }


def _count(values) -> dict[str, int]:
    out: dict[str, int] = {}
    for value in values:
        out[str(value)] = out.get(str(value), 0) + 1
    return out


def compare(baseline: dict | None, current: dict, caps: dict | None = None) -> list[str]:
    """The set beside an earlier one and the caps: versions that differ, each measure's spread."""
    lines = []
    if caps:
        worst = {
            "rider_messages": (current["spread"].get("rider_messages") or {}).get("max"),
            "output_tokens": (current["spread"].get("output_tokens") or {}).get("max"),
            "wall_s": (current["spread"].get("wall_s") or {}).get("max"),
        }
        lines.append(
            "Against the caps (largest run / cap): "
            + ", ".join(f"{k} {worst[k]} / {caps[k]}" for k in STOP_KEYS)
        )
    if baseline is None:
        lines.append("No earlier set: this set's figures only.")
    else:
        keys = (
            "package",
            "commit",
            "instructions",
            "rider",
            "scenario",
            "network",
            "prefetch",
            "recorded_delays",
            "cache_ttl",
            "held_by",
            "model",
            "effort",
            "claude_code",
        )

        def seen(record: dict, key: str) -> set[str]:
            return {json.dumps(v.get(key)) for v in record.get("versions") or []}

        moved = [k for k in keys if seen(baseline, k) != seen(current, k)]
        lines.append("Versions that differ: " + (", ".join(moved) if moved else "none"))
    lines += ["", "| Measure | Earlier min / median / max (n) | This set |", "|---|---|---|"]

    def cell(row: dict | None) -> str:
        if not row or not row.get("n"):
            return "—"
        return f"{row['min']} / {row['median']} / {row['max']} ({row['n']})"

    for name in MEASURES:
        before = (baseline or {}).get("spread", {}).get(name)
        lines.append(f"| {name} | {cell(before)} | {cell(current['spread'].get(name))} |")
    for key in ("stops", "reliability", "fired", "complaints", "opening_attachment"):
        lines.append(f"| {key} | {(baseline or {}).get(key, '—')} | {current.get(key)} |")
    for prop, now in sorted(current.get("properties", {}).items()):
        before = (baseline or {}).get("properties", {}).get(prop, "—")
        lines.append(f"| property {prop} | {before} | {now} |")
    for label, now in current["labels"].items():
        before = (baseline or {}).get("labels", {}).get(label, "—")
        lines.append(f"| label {label} | {before} | {now} |")
    return lines


# --- the command ------------------------------------------------------------------------


def _write(path: Path, record: dict) -> None:
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, default=str) + "\n", "utf-8")


async def run_set(
    scenario: dict,
    trials: int,
    results: Path,
    source: Path,
    network: str,
    rider_name: str,
    probes_state: str,
    stamp: str,
    planner: dict[str, str | None],
    prefetch: bool,
    web: bool,
    delays: bool = False,
) -> list[dict]:
    out = []
    for number in range(1, trials + 1):
        record = await run_once(
            scenario,
            number,
            results,
            source,
            network,
            rider_name,
            probes_state,
            planner,
            prefetch,
            web,
            delays,
        )
        _write(results / f"smoke-{scenario['id']}-{stamp}-run-{number}.json", record)
        out.append(record)
        cost_ = record.get("cost") or {}
        print(
            f"  run {number}: {record['stop']}, {record['reliability']}, "
            f"{cost_.get('output_tokens')} output, {record['time']['wall_s']} s, "
            f"{record['rider_messages']} rider messages, labels {record['labels']}"
            + (f", web {record['web']}" if web else "")
            + (f", error {record['error']}" if record["error"] else ""),
            file=sys.stderr,
        )
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", type=Path, help="The scenario's folder.")
    parser.add_argument("--network", choices=NETWORKS, default="live")
    parser.add_argument(
        "--no-prefetch",
        action="store_true",
        help="Switch the prefetch off for the session: nothing fetched ahead of the workers.",
    )
    parser.add_argument(
        "--recorded-delays",
        action="store_true",
        help=(
            "With --network recorded: hold each map answer back for as long as the server took "
            "over it, so the planner waits as in a live run. Needs recordings made with --timed."
        ),
    )
    parser.add_argument("--rider-model", default=rider_model.RIDER_MODEL)
    parser.add_argument(
        "--planner-model",
        default=PLANNER_MODEL,
        help=f"The planner's model (default: {PLANNER_MODEL}).",
    )
    parser.add_argument(
        "--planner-effort",
        default=PLANNER_EFFORT,
        help=f"The planner's effort (default: {PLANNER_EFFORT}).",
    )
    parser.add_argument(
        "--cache-ttl",
        choices=("5m", "1h"),
        help="The planner's prompt cache lifetime (default: Claude Code's automatic one).",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Hold the conversation with the web UI's server, restarted once on the way.",
    )
    parser.add_argument("--trials", type=int, default=TRIALS)
    parser.add_argument("--skip-probes", action="store_true", help="Start even on a missed probe.")
    parser.add_argument("--set", type=Path, help="Compare a set already written; run nothing.")
    parser.add_argument("--against", type=Path, help="An earlier set to compare with.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.recorded_delays and args.network != "recorded":
        parser.error("--recorded-delays needs --network recorded: a live run has its own waits")
    try:
        scenario = load_scenario(args.scenario)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if args.set is not None:
        current = json.loads(args.set.read_text(encoding="utf-8"))
    else:
        source = worker_trial.source_repo()
        if source is None:
            print(
                f"{REPO} is the source checkout: run from a trial worktree (testing § 7)",
                file=sys.stderr,
            )
            return 1
        results = REPO.parent / "results"
        results.mkdir(exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        probes_state = "reliable"
        if args.network == "live":
            track = (REPO / scenario["track"]).resolve()
            try:
                _, rows = probes.live(track, results / "probes" / stamp)
            except ValueError as exc:
                print(f"The probes did not run: {exc}", file=sys.stderr)
                return 1
            print("\n".join(probes.report(rows)), file=sys.stderr)
            if not all(r["held"] for r in rows):
                if not args.skip_probes:
                    print("A probe missed: the smoke run is not started.", file=sys.stderr)
                    return 3
                probes_state = "probes_skipped"
            wait_out_probes()
        else:
            if args.skip_probes:
                probes_state = "probes_skipped"
            absent = [p for p in recording_sources(scenario) if not p.is_dir()]
            if absent:
                print(
                    f"No recordings in {', '.join(map(str, absent))}; the prefetch's pages are "
                    "made with record_responses.py --pages (testing § 13)",
                    file=sys.stderr,
                )
                return 1
            untimed = (
                untimed_recordings(recording_sources(scenario)) if args.recorded_delays else []
            )
            if untimed:
                print(
                    f"{len(untimed)} map answer(s) hold no time, {untimed[0]} among them: record "
                    "them from a live run with record_responses.py --timed (testing § 13)",
                    file=sys.stderr,
                )
                return 1
        import anyio

        rows = anyio.run(planner_trial.run_probe, results, source)
        if not all(r["passed"] for r in rows):
            print("The sandbox probe failed: the smoke run is not started.", file=sys.stderr)
            return 3
        runs = anyio.run(
            run_set,
            scenario,
            args.trials,
            results,
            source,
            args.network,
            args.rider_model,
            probes_state,
            stamp,
            {
                "model": args.planner_model,
                "effort": args.planner_effort,
                "cache_ttl": args.cache_ttl,
            },
            not args.no_prefetch,
            args.web,
            args.recorded_delays,
        )
        current = summary(scenario, runs)
        current["run_files"] = [
            f"smoke-{scenario['id']}-{stamp}-run-{n}.json" for n in range(1, len(runs) + 1)
        ]
        out = results / f"smoke-{scenario['id']}-{stamp}.json"
        _write(out, current)
        print(f"Set written: {out}", file=sys.stderr)
    baseline = (
        json.loads(args.against.read_text(encoding="utf-8")) if args.against is not None else None
    )
    if args.json:
        print(
            json.dumps(
                {"scenario": scenario["id"], "set": current}, ensure_ascii=False, default=str
            )
        )
    else:
        print(f"# Smoke run: {scenario['id']}\n")
        print("\n".join(compare(baseline, current, scenario["stop"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
