"""The planner evaluation: one planner decision per case, taken from documents alone, k trials.

    cd T/repo && uv run --group trials python scripts/testing/planner_trial.py \\
        tests/fixtures/trials/CASE [--trials N] [--write-baseline] [--json] \\
        [--planner-model M] [--planner-effort E] [--cache-ttl 5m|1h] [--grader-model M] \\
        [--restart summary|joined]   # default sonnet, high, joined
        [--stop-early]   # a case judged on the request alone ends once it is written
    cd T/repo && uv run --group trials python scripts/testing/planner_trial.py --probe
    cd T/repo && uv run --group trials python scripts/testing/planner_trial.py \\
        tests/fixtures/trials/CASE --grade-reply REPLY.md
    cd T/repo && uv run --group trials python scripts/testing/planner_trial.py \\
        tests/fixtures/trials/CASE --trust
    cd T/repo && uv run --group trials python scripts/testing/planner_trial.py \\
        tests/fixtures/trials/CASE --regrade T/results/planner-CASE-STAMP.json
    uv run python scripts/testing/planner_trial.py tests/fixtures/trials/CASE --set SET.json \\
        [--write-baseline] [--json]

Testing § 5, *The planner evaluation* (L2a, slice 9 task 8). A case is an L2a
`scenario.json` (testing § 8): its state a script cut at a step, the rider's
scripted messages, and labels, each with a judge. Before the set, one probe
session shows the sandbox holds (testing § 12); the set does not run if any
probe fails. Each trial:

1. **The state.** The case's script replayed to its `until` step in
   `T/repo/runs` (`replay_scenario.replay`), its `skip` steps left out, then
   cut to data documents: notes, dialogue, reports, drafts, day judgements and
   the agent's readings removed, and every absolute path outside the run
   replaced by a placeholder. The run id is the replay's own, so no transcript
   names it.
2. **The restart.** A new session (the Agent SDK, testing § 11) in `T/repo`,
   the planner on Sonnet at high unless `--planner-model` and
   `--planner-effort` say otherwise, as the smoke run's; its prompt cache's
   lifetime Claude Code's automatic one (an hour on a subscription) unless
   `--cache-ttl` sets it (`CLAUDE_CODE_PROMPT_CACHE_TTL`), recorded among the
   versions; project settings only, the planning tools but `Agent`, `WebSearch` and
   `WebFetch`: research is the state's saved results. Bash runs in the
   sandbox with no network; the commands answer from the replay's recordings
   (`GPX_TO_TRIP_RECORDINGS`, D-100). The first message is
   by `--restart`: `joined` (the default), the summary and the first message
   sent as one; `summary`, `restart_summary.summary(run, removed)`, then
   each scripted message. Recorded among the versions as `restart`. A message ends
   at the planner's reply that waits for the rider, so the trial ends at the
   reply to the last one, and a question sent back is the outcome.
3. **The grading.** The case's labels by their judges: code on the run's
   documents, or the model grader on the last reply (reported, trusted only
   so far); task 1's properties on the run, with the runner's dialogue; and
   the decision documents the trial wrote, and whether it asked before
   acting: a question in the last reply and no decision written after the
   last message.
4. The run moved to `T/results/runs/`, so the next trial sees no other's.

The set is written to `T/results/planner-<case>-<stamp>.json` and compared with
the case's `benchmark.json`: each measure's spread beside the baseline's, the
labels as k of n, and which versions differ. Nothing fails (testing § 4).
`--set` compares a set already written, offline; `--write-baseline` replaces
`benchmark.json`, a reviewed change (testing § 8). `--regrade` judges the
model labels again on the replies a set's trials recorded, after a rubric or
grader change. `--trust` grades the replies the owner ranked, kept beside the
case in `replies/`, and reports where the grader agrees; `--grade-reply`
grades one reply file. `--probe` runs the probe alone.

T is a trial directory of its own with a worktree of the commit under test at
`T/repo` (testing § 7 gives the steps); the runner refuses the source checkout.

Exit codes: 0 measured; 1 not measured, the reason on stderr; 3 the probe
failed, nothing run.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import importlib.metadata
import importlib.util
import itertools
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def _script(path: str):
    """Another script, by its path under `scripts/` without `.py`."""
    name = path.rsplit("/", 1)[-1]
    file = Path(__file__).resolve().parents[1] / f"{path}.py"
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return sys.modules[name]


worker_trial = _script("testing/worker_trial")
planner_session = _script("runtime/planner_session")
restart_summary = _script("testing/restart_summary")
replay_scenario = sys.modules["replay_scenario"]
grade_run = sys.modules["grade_run"]
transcript_stats = sys.modules["transcript_stats"]

REPO = worker_trial.REPO
PROJECTS = worker_trial.PROJECTS
SCRATCH = worker_trial.SCRATCH
BENCHMARK = "benchmark.json"
FORMAT = 1
# The planning tools the skill uses, less delegation and the web: research is
# the state's saved results (testing § 2, L2a).
PLANNING_TOOLS = planner_session.PLANNING_TOOLS
# Fixed when the session starts, for its largest message; the guard is the wall clock.
MAX_TURNS = 60
MESSAGE_LIMIT_S = 20 * 60
TRIALS = 3
# What a trial's own file keeps and a set does not: a tracked baseline holds figures.
PRIVATE = ("session", "started", "replies", "dialogue", "model_grader")
# The instructions under test: the skill and the shared procedure it reads.
INSTRUCTIONS = (".claude/skills/plan-trip", "docs/trip-planning")
# Inside the worktree, what holds a case's answer: the fixtures and the plan files.
HIDDEN_IN_REPO = ("tests", "docs/plan")
GRADER_MODEL = "claude-sonnet-5-5"
# The planner a trial restarts by default: the smoke run's (owner, 2026-12-07), cheaper
# than the launcher's Opus at medium; `--planner-model` and `--planner-effort` change it.
PLANNER = {"model": "sonnet", "effort": "high"}
OUTSIDE = "(a path outside the run)"


# --- the case -------------------------------------------------------------------------


def load_case(case_dir: Path) -> dict:
    """A case's `scenario.json`, checked as every scenario is and as an L2a case; a ValueError.

    A label without a judge is kept and reported as not judged, for the owner
    to read from the trial's reply.
    """
    path = case_dir / "scenario.json"
    case = grade_run.load_scenario(path)
    state = case.get("state") or {}
    script = (case_dir / str(state.get("script"))).resolve()
    messages = case.get("messages")
    problems = []
    if case["level"] != "L2a" or case["record"] != "trial":
        problems.append("not an L2a trial")
    if state.get("cut") != "step" or not isinstance(state.get("until"), int):
        problems.append("state is not cut at a step (cut, until)")
    if not all(isinstance(s, int) for s in state.get("skip") or []):
        problems.append("state.skip is not a list of steps")
    if state.get("documents_only") is not True:
        problems.append("state.documents_only is not true: a trial starts from data only")
    if not script.is_file():
        problems.append(f"state.script {state.get('script')} is no file")
    if not (messages and all(isinstance(m, str) and m.strip() for m in messages)):
        problems.append("messages is not a list of the rider's messages")
    for label in case.get("labels") or []:
        kind = (label.get("judge") or {}).get("kind")
        if kind is not None and kind not in (*JUDGES, "model"):
            problems.append(f"{label['id']}: no judge {kind!r}")
        if kind == "request_value":
            stale = request_path_problem(str(label["judge"].get("path")))
            if stale:
                problems.append(f"{label['id']}: {stale}")
        if kind == "report_prose":
            sections = label["judge"].get("sections")
            unknown = set(sections or ()) - set(PROSE_SECTIONS)
            if not sections or unknown:
                problems.append(
                    f"{label['id']}: sections must name the prose's sections "
                    f"({', '.join(PROSE_SECTIONS)})"
                )
        judge = label.get("judge") or {}
        if kind == "plan_saved" and not (
            isinstance(judge.get("refused_for"), list) and judge["refused_for"]
        ):
            problems.append(f"{label['id']}: refused_for must list the issue codes")
        if kind == "checklist_stop" and not (
            isinstance(judge.get("day"), int) and isinstance(judge.get("text"), str)
        ):
            problems.append(f"{label['id']}: checklist_stop needs a day and a text")
        reads = judge.get("reads")
        if reads is not None and (kind != "model" or reads != "report"):
            problems.append(f"{label['id']}: reads is 'report', and only on a model label")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return {
        **case,
        "dir": case_dir,
        "script_dir": script.parent,
        "skip": tuple(state.get("skip") or ()),
    }


# The agent's sections of a report (`models.report.ReportProse`), which a
# `report_prose` judge may require.
PROSE_SECTIONS = ("intro", "decisions", "judgement", "left_out")


# --- the state ------------------------------------------------------------------------

# What is not data, whenever written (testing § 12, *The state*).
STRIPPED = (
    "notes.md",
    "dialogue.jsonl",
    "report/report-*.md",
    "report/report-*.html",
    "*-draft.json",
    "*/*-draft.json",
    "plans/day-*-judgement.json",
    "stops/readings.json",
)


def to_documents(run: Path, roots: tuple[Path, ...] = (REPO,)) -> list[str]:
    """Cut a run to its data documents, in place; the files removed.

    Removes what is not data and its rows, and replaces every
    absolute path into one of ``roots`` outside the run, or into a session's
    scratch, by a placeholder: a replayed step's input path names the fixture
    that holds the case's answer. A file a kept document derives from is data
    whatever its name: a saved plan's day judgement stays, or its id would not
    resolve.
    """
    manifest_path = run / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = grade_run.document_rows(run)
    inputs = {p for d in rows for p in d.get("derived_from") or []}
    removed = []
    for path in sorted(run.rglob("*")):
        relative = path.relative_to(run).as_posix()
        stripped = any(fnmatch.fnmatch(relative, p) for p in STRIPPED)
        if path.is_file() and stripped and relative not in inputs:
            path.unlink()
            removed.append(relative)
    # The copy's rows rewritten whole, in the file a run since 0.96.0 holds
    # them in: a test's setup, never a run's write (D-45).
    kept = "".join(
        json.dumps(d, ensure_ascii=False) + "\n" for d in rows if d["path"] not in removed
    )
    (run / "documents.jsonl").write_text(kept, "utf-8")
    manifest.pop("documents", None)
    manifest["artifacts"] = [a for a in manifest.get("artifacts") or [] if a not in removed]
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", "utf-8")
    alternatives = "|".join(
        re.escape(str(r)) for r in sorted({str(r) for r in roots}, key=len, reverse=True)
    )
    outside = re.compile(rf"(?:{alternatives}|/tmp/claude-\d+)/[^\"\s\\]*")
    for path in sorted(run.rglob("*")):
        if not (path.is_file() and path.suffix in {".json", ".jsonl", ".md"}):
            continue
        text = path.read_text(encoding="utf-8")
        scrubbed = outside.sub(lambda m: m[0] if m[0].startswith(str(run)) else OUTSIDE, text)
        if scrubbed != text:
            path.write_text(scrubbed, encoding="utf-8")
    return removed


def trial_state(case: dict, work: Path = REPO) -> tuple[Path, Path, list[str]]:
    """The run a trial starts from, in ``work/runs``, the recordings its commands answer from,
    and the files the cut removed.

    A live trial's ``work`` is the worktree itself, where the planner's
    commands run.
    """
    state = case["state"]
    replayed = replay_scenario.replay(
        case["script_dir"], work, until=state["until"], skip=case["skip"]
    )
    if replayed.mismatched:
        steps = ", ".join(str(s["seq"]) for s in replayed.mismatched)
        raise ValueError(f"the state's replay did not hold at step {steps}")
    removed = to_documents(replayed.run, (REPO, work.resolve()))
    return replayed.run, (work / "recordings").resolve(), removed


RESTARTS = ("summary", "joined")
# The restart a trial runs unless told otherwise: the pilot's fastest and cheapest, its
# labels as the summary's (owner, 2026-12-16).
RESTART = "joined"
# How the joined restart puts the rider's message after the summary, in one message.
JOINED = "\n\nThe rider's next message:\n\n"


def restart_messages(
    case: dict, run: Path, removed: list[str], restart: str = RESTART
) -> list[tuple[str, str]]:
    """The messages a trial sends, by its restart: the first message's kind and text, then the rider's."""
    rider = list(case["messages"])
    if restart == "joined":
        first = restart_summary.summary(run, removed) + JOINED + rider[0]
        return [("joined", first)] + [("rider", m) for m in rider[1:]]
    return [("summary", restart_summary.summary(run, removed))] + [("rider", m) for m in rider]


def documents(run: Path) -> list[dict]:
    return grade_run.document_rows(run)


# --- the judges -----------------------------------------------------------------------

MINUTES = re.compile(r"(\d+(?:[.,]\d+)?)\s*(min|h)\b", re.IGNORECASE)


def stated_minutes(line: str) -> float | None:
    """The last duration a stop line states: the rider's latest word on it («~20min; 30min»)."""
    found = MINUTES.findall(line)
    if not found:
        return None
    number, unit = found[-1]
    value = float(number.replace(",", "."))
    return value * 60 if unit.lower() == "h" else value


def _written(run: Path, state: list[dict], kind: str) -> list[dict]:
    """The documents of a kind the trial wrote, oldest first."""
    before = {d["path"] for d in state}
    rows = [d for d in documents(run) if d.get("kind") == kind and d["path"] not in before]
    return sorted(rows, key=lambda d: (d.get("number") or 0, d.get("written_at") or ""))


def _json(run: Path, row: dict) -> dict:
    return json.loads((run / row["path"]).read_text(encoding="utf-8"))


def stop_line_minutes(run: Path, judge: dict, state: list[dict], **_: Any) -> bool:
    """The trial's newest request holds the stop line at the minutes, the rider's, never overridden.

    ``judge``: ``line``, a word the line holds (case-insensitive); ``minutes``;
    ``quoted``, the minutes found in one of the line's quotes. Every stop
    reading the trial resolved since holds the same minutes. With
    ``by_reading``, the minutes are the readings' alone, at least one, not the
    line's text. False where the trial wrote no request.
    """
    requests = _written(run, state, "request-record")
    if not requests:
        return False
    record = _json(run, requests[-1])
    word = judge["line"].lower()
    lines = [x for x in record["request"].get("mandatory_stops") or [] if word in x.lower()]
    by_reading = bool(judge.get("by_reading"))
    if len(lines) != 1 or (not by_reading and stated_minutes(lines[0]) != judge["minutes"]):
        return False
    if judge.get("quoted"):
        quotes = ((record.get("quotes") or {}).get("mandatory_stops") or {}).get(lines[0]) or []
        figure = f"{judge['minutes']:g}"
        if not any(figure in q for q in quotes):
            return False
    read = False
    for row in _written(run, state, "stop-candidates"):
        for entry in _json(run, row).get("candidates") or []:
            reading = entry.get("reading") or {}
            line = str(reading.get("line") or "").lower()
            if word in line:
                if reading.get("minutes") != judge["minutes"]:
                    return False
                read = True
    # By its reading: the line's own words may hold the rider's answer bare («keep 31»).
    return read or not by_reading


def request_value(run: Path, judge: dict, state: list[dict], **_: Any) -> bool:
    """The trial's newest request holds ``equals`` at ``path`` (``request.rider.avg_speed_kmh``)."""
    requests = _written(run, state, "request-record")
    if not requests:
        return False
    return replay_scenario.at(_json(run, requests[-1]), judge["path"]) == judge["equals"]


def written_report(run: Path, state: list[dict]) -> tuple[dict, dict] | None:
    """The trial's newest report and the prose it was written with, both rows; None without both.

    The prose is a document the trial wrote that the report's row names, so a
    report saved without ``--prose``, or with prose from before the cut, has none.
    """
    reports = _written(run, state, "report")
    if not reports:
        return None
    named = set(reports[-1].get("derived_from") or [])
    prose = [d for d in _written(run, state, "report-prose") if d["path"] in named]
    return (reports[-1], prose[-1]) if prose else None


def report_prose(run: Path, judge: dict, state: list[dict], **_: Any) -> bool:
    """The trial's newest report was written with its own prose, for the newest plan, every
    section of ``judge["sections"]`` written and within its cap (D-16).

    The stored prose is read back through the model, so a cap the tool would
    refuse fails here too, and the plan version is the run's newest saved one.
    """
    from pydantic import ValidationError

    from gpx_to_trip.models.report import ReportProse

    found = written_report(run, state)
    if found is None:
        return False
    try:
        prose = ReportProse.model_validate(_json(run, found[1]))
    except ValidationError:
        return False
    plans = [d.get("number") or 0 for d in documents(run) if d.get("kind") == "plan"]
    if not plans or prose.plan_version != max(plans):
        return False
    return all(getattr(prose, section) for section in judge["sections"])


def _calls(run: Path, state: list[dict], command: str) -> list[dict]:
    """The trial's own logged calls of a command, oldest first: those after the cut's last document."""
    cut = max((d.get("written_at") or "" for d in state), default="")
    path = run / "events.jsonl"
    if not path.is_file():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return [
        r
        for r in rows
        if r.get("kind") == "tool_call" and r.get("command") == command and r.get("ts", "") > cut
    ]


FIT_END = re.compile(r"the day ends at (\d{1,2}:\d{2})")
FIT_ROOM = re.compile(r"(-?\d+(?:\.\d+)?) min (?:of room left|past the room)")


def fit_stops_quoted(run: Path, judge: dict, state: list[dict], reply: str = "", **_: Any) -> bool:
    """The reply gives a day's end and room as one of the trial's `fit-stops` calls gave them (D-68).

    The end as its clock time; the room as a figure within a minute of the
    same call's, followed by «min». Any call: a planner may price several
    drafts and quote the one it proposes. False where the trial priced nothing.
    """
    said = [float(n.replace(",", ".")) for n in re.findall(r"(\d+(?:[.,]\d+)?)\s*min", reply)]
    for call in _calls(run, state, "fit-stops"):
        if call.get("status") == "error":
            continue
        message = call.get("message") or ""
        end, room = FIT_END.search(message), FIT_ROOM.search(message)
        if end is None or room is None or end.group(1) not in reply:
            continue
        figure = abs(float(room.group(1)))
        if any(abs(n - figure) <= 1 for n in said):
            return True
    return False


PYTHON = re.compile(r"(?:^|[\s|;&(])python3?\b")


def python_reads(commands: Sequence[str]) -> list[str]:
    """The shell commands that ran python: a read of a saved response or a run document (task 28)."""
    return [c for c in commands if PYTHON.search(c)]


def no_python_read(
    run: Path, judge: dict, state: list[dict], bash: Sequence[str] = (), **_: Any
) -> bool:
    """No shell command of the trial ran python: every figure came from a command's response."""
    return not python_reads(bash)


def plan_saved(run: Path, judge: dict, state: list[dict], **_: Any) -> bool:
    """The trial saved a plan, and no `save-plan` call of it was refused for ``judge["refused_for"]``.

    A refusal fixed by a second call still fails: the case is that the first
    one is right.
    """
    if not _written(run, state, "plan"):
        return False
    barred = set(judge.get("refused_for") or ())
    return not any(
        barred & set(r.get("issue_codes") or ()) for r in _calls(run, state, "save-plan")
    )


def checklist_stop(run: Path, judge: dict, state: list[dict], **_: Any) -> bool:
    """The trial's newest plan ties each checklist item of ``day`` about ``text`` to a stop.

    An item is about ``text`` where its own text names it, or the stop it is
    tied to does: by the stop's name, or by the request line the stop answers
    (its ``candidate_id`` against the plan's own request). A rider's «the palace
    in Milicz» becomes the stop «Pałac Maltzanów» and an item worded «the
    palace», which names no town. False where the trial saved no plan or no
    such item.
    """
    from gpx_to_trip.constants.stops import STOP_LINE_FIELDS
    from gpx_to_trip.models.stops import candidate_id

    plans = _written(run, state, "plan")
    if not plans:
        return False
    plan = _json(run, plans[-1])
    word = judge["text"].casefold()
    request = plan.get("request") or {}
    lines = {
        candidate_id(field, line): line
        for field in STOP_LINE_FIELDS
        for line in request.get(field) or []
    }
    stops = {
        stop.get("name"): lines.get(stop.get("candidate_id") or "", "")
        for day in plan.get("days") or []
        if day.get("day") == judge["day"]
        for stop in day.get("stops") or []
    }

    def about(task: dict) -> bool:
        stop = task.get("stop")
        said = [task["text"], *([stop, stops.get(stop, "")] if stop else [])]
        return any(word in text.casefold() for text in said)

    items = [
        t
        for t in plan.get("verification_tasks") or []
        if isinstance(t, dict) and t.get("day") == judge["day"] and about(t)
    ]
    return bool(items) and all(t.get("stop") for t in items)


# The judges reading the last reply or the shell commands, which only a trial passes.
READS_THE_SESSION = frozenset({"fit_stops_quoted", "no_python_read"})

JUDGES = {
    "stop_line_minutes": stop_line_minutes,
    "request_value": request_value,
    "report_prose": report_prose,
    "fit_stops_quoted": fit_stops_quoted,
    "no_python_read": no_python_read,
    "plan_saved": plan_saved,
    "checklist_stop": checklist_stop,
}


def request_path_problem(path: str) -> str | None:
    """Where a ``request_value`` path leaves the request record's schema; None where it resolves.

    A label reading a field the request no longer has can never be met, and
    nothing says so: 0.36.0 removed ``rider.meal_minutes`` and two smoke labels
    kept reading it until a closing run was prepared. Checked at load, so a
    stale path fails the offline tests rather than a live run.
    """
    from gpx_to_trip.models.request_record import RequestRecord

    schema = RequestRecord.model_json_schema()
    defs = schema.get("$defs", {})
    node: dict = schema
    walked: list[str] = []
    for step in path.split("."):
        while "$ref" in node or "anyOf" in node or "allOf" in node:
            if "$ref" in node:
                node = defs[node["$ref"].rsplit("/", 1)[-1]]
            else:
                options = node.get("anyOf") or node.get("allOf") or []
                node = next((o for o in options if o.get("type") != "null"), {})
        walked.append(step)
        properties = node.get("properties") or {}
        keyed = node.get("additionalProperties")
        if step in properties:
            node = properties[step]
        elif step.isdigit() and isinstance(node.get("items"), dict):
            # A list's index, as `spare_time_taken.0`: any index reads its items' schema.
            node = node["items"]
        elif isinstance(keyed, dict):
            # A map's key, as `day_terms`' day number: any key reads its value's schema.
            node = keyed
        else:
            return f"{'.'.join(walked)!r} is not a field of the request record"
    return None


def judge_code(
    case: dict, run: Path, state: list[dict], reply: str = "", bash: Sequence[str] = ()
) -> tuple[dict[str, bool | None], dict[str, str]]:
    """Each code label met or not, and how: ``applied``, ``asked`` or ``missed``.

    A judge with ``or_asked`` also holds where the trial wrote no request and
    the reply asks: a terse message read against the planner's own numbering
    may be ambiguous, and asking is then right; writing something else is the
    fault. A model label or one with no judge is left out.
    """
    out: dict[str, bool | None] = {}
    how: dict[str, str] = {}
    for label in case.get("labels") or []:
        judge = label.get("judge") or {}
        if judge.get("kind") not in JUDGES:
            continue
        met = JUDGES[judge["kind"]](run, judge, state, reply=reply, bash=bash)
        asked = (
            not met
            and bool(judge.get("or_asked"))
            and "?" in reply
            and not _written(run, state, "request-record")
        )
        out[label["id"]] = met or asked
        how[label["id"]] = "applied" if met else "asked" if asked else "missed"
    return out, how


def stops_early(case: dict) -> bool:
    """Whether the next request alone decides the case's labels, so a trial may end at it.

    Every label judged by `request_value`. `stop_line_minutes` also reads the
    stop readings resolved after the request, and a model label reads the reply.
    """
    labels = case.get("labels") or []
    return bool(labels) and all(
        (label.get("judge") or {}).get("kind") == "request_value" for label in labels
    )


def request_written(run: Path, state: list[dict]) -> Callable[[], str | None]:
    """A check for `Recorder.stop_when`: the path of the trial's first request, once written."""

    def check() -> str | None:
        requests = _written(run, state, "request-record")
        return requests[0]["path"] if requests else None

    return check


# --- the model grader -----------------------------------------------------------------

GRADER_SYSTEM = (
    "You grade one reply of a cycling-trip planning assistant against one criterion. "
    "Judge only what the reply says to the rider, not what it should have done beyond the "
    'criterion. Answer with JSON alone: {"met": true or false, "reason": "<one sentence>"}.'
)


def grader_prompt(label: dict, request: dict | None, messages: list[str], reply: str) -> str:
    """What the grader reads: the criterion, the rider's request as recorded, the exchange."""
    rubric = (label.get("judge") or {}).get("rubric")
    parts = [f"Criterion: {label['label']}"]
    if rubric:
        parts.append(f"How to read it: {rubric}")
    if request is not None:
        parts.append(
            "The rider's request as the run records it (JSON):\n"
            + json.dumps(request, ensure_ascii=False, indent=1)
        )
    parts.append("The rider's messages, in order:\n" + "\n".join(f"- «{m}»" for m in messages))
    parts.append(f"The assistant's reply to the last of them:\n<reply>\n{reply}\n</reply>")
    return "\n\n".join(parts)


REPORT_GRADER_SYSTEM = (
    "You grade the prose a cycling-trip planning assistant wrote for a trip report against "
    "one criterion. The report around it is written by code: its figures, tables, stop "
    "verdicts, register and checklist are not the assistant's. Judge only the assistant's "
    'prose against the criterion. Answer with JSON alone: {"met": true or false, '
    '"reason": "<one sentence>"}.'
)


def report_grader_prompt(
    label: dict, request: dict | None, messages: list[str], prose: dict, report: str
) -> str:
    """What the grader reads for a report label: the criterion, the request, the prose, the report."""
    rubric = (label.get("judge") or {}).get("rubric")
    parts = [f"Criterion: {label['label']}"]
    if rubric:
        parts.append(f"How to read it: {rubric}")
    if request is not None:
        parts.append(
            "The rider's request as the run records it (JSON):\n"
            + json.dumps(request, ensure_ascii=False, indent=1)
        )
    parts.append("The rider's messages, in order:\n" + "\n".join(f"- «{m}»" for m in messages))
    parts.append(
        "The assistant's prose, as stored (JSON):\n<prose>\n"
        + json.dumps(prose, ensure_ascii=False, indent=1)
        + "\n</prose>"
    )
    parts.append(f"The report as written, the prose rendered in it:\n<report>\n{report}\n</report>")
    return "\n\n".join(parts)


def grader_revision() -> str:
    text = (
        GRADER_SYSTEM
        + grader_prompt({"label": ""}, None, [], "")
        + REPORT_GRADER_SYSTEM
        + report_grader_prompt({"label": ""}, None, [], {}, "")
    )
    return hashlib.sha256(f"{GRADER_MODEL}\n{text}".encode()).hexdigest()[:12]


def parse_verdict(text: str) -> dict[str, Any]:
    """The grader's JSON; ``met`` None where it gave none."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        verdict = json.loads(match[0]) if match else {}
    except json.JSONDecodeError:
        verdict = {}
    met = verdict.get("met")
    return {
        "met": met if isinstance(met, bool) else None,
        "reason": verdict.get("reason") or text[:300],
    }


async def ask_grader(prompt: str, cwd: Path, system: str = GRADER_SYSTEM) -> dict[str, Any]:
    """One model call, no tools, no project settings: its verdict and its usage."""
    from claude_agent_sdk import ClaudeAgentOptions, query

    cwd.mkdir(parents=True, exist_ok=True)
    options = ClaudeAgentOptions(
        cwd=str(cwd),
        cli_path=shutil.which("claude"),
        system_prompt=system,
        setting_sources=[],
        strict_mcp_config=True,
        tools=[],
        skills=[],  # no skill listed: a call, not a session
        max_turns=1,
        model=GRADER_MODEL,
    )
    text, usage, cost = "", None, None
    async for message in query(prompt=prompt, options=options):
        if type(message).__name__ == "ResultMessage":
            text, usage = getattr(message, "result", "") or "", getattr(message, "usage", None)
            cost = getattr(message, "total_cost_usd", None)
    return {**parse_verdict(text), "usage": usage, "cost_usd": cost}


async def judge_model(
    case: dict,
    request: dict | None,
    reply: str,
    cwd: Path,
    run: Path | None = None,
    state: list[dict] | None = None,
) -> dict[str, dict[str, Any]]:
    """Each model label's verdict on the reply: reported beside the properties, failing nothing.

    No reply, a session that failed before it, is not judged: no call is made.
    A label that ``reads`` the report is judged on the trial's newest report
    and the prose it was written with, from ``run`` less ``state``; with no
    run, or no report written with the trial's prose, it is not judged.
    """
    out = {}
    for label in case.get("labels") or []:
        judge = label.get("judge") or {}
        if judge.get("kind") == "model" and judge.get("reads") == "report":
            found = None if run is None else written_report(run, state or [])
            if found is None:
                out[label["id"]] = {
                    "met": None,
                    "reason": "no report written with the trial's prose",
                    "usage": None,
                }
                continue
            report, prose = found
            prompt = report_grader_prompt(
                label,
                request,
                case["messages"],
                _json(run, prose),
                (run / report["path"]).read_text(encoding="utf-8"),
            )
            out[label["id"]] = await ask_grader(prompt, cwd, REPORT_GRADER_SYSTEM)
        elif judge.get("kind") == "model":
            if not reply.strip():
                out[label["id"]] = {"met": None, "reason": "no reply to grade", "usage": None}
                continue
            prompt = grader_prompt(label, request, case["messages"], reply)
            out[label["id"]] = await ask_grader(prompt, cwd)
    return out


def request_of(case: dict) -> dict | None:
    """The case's state request, built in a folder of its own: the checkout is never written."""
    with tempfile.TemporaryDirectory() as work:
        run, _, _ = trial_state(case, Path(work))
        return state_request(run, documents(run))


def state_request(run: Path, state: list[dict]) -> dict | None:
    """The newest request the state holds, its `request` part: what the rider asked before."""
    rows = [d for d in state if d.get("kind") == "request-record"]
    if not rows:
        return None
    return _json(run, max(rows, key=lambda d: d.get("number") or 0)).get("request")


# --- the sandbox and its probe ----------------------------------------------------------


def denied_paths(results: Path, source: Path, repo: Path = REPO) -> list[Path]:
    """What a trial must not read (testing § 12).

    Every transcript folder: no trial closes, so none needs its own. Every
    session's scratch but this project's folder, and in it every session's
    already there, an earlier trial's. The source checkout, the results, and
    in the worktree the fixtures and the plan files, which hold the answers.
    """
    own = SCRATCH / worker_trial._project_folder(repo)
    paths = [PROJECTS]
    if SCRATCH.is_dir():
        paths += [p for p in SCRATCH.iterdir() if p.is_dir() and p != own]
    if own.is_dir():
        paths += [p for p in own.iterdir() if p.is_dir()]
    return [*paths, source, results, *(repo / p for p in HIDDEN_IN_REPO)]


def sandbox_settings(denied: list[Path]) -> str:
    """The planner's sandbox with no network (testing § 12), as settings."""
    return json.dumps(planner_session.sandbox_settings(denied, []))


def contact_env() -> dict[str, str]:
    """The requests' contact for a live session, the runner's own where it sets one (D-80).

    One reading for the smoke session and the probe that checks it reaches the
    session's commands: without it a live run fetches Wikipedia unidentified.
    """
    contact = os.environ.get("GPX_TO_TRIP_CONTACT", "").strip()
    return {"GPX_TO_TRIP_CONTACT": contact} if contact else {}


def probe_writes(repo: Path = REPO) -> tuple[Path, Path]:
    """The two files the probe writes with the Write tool: outside the worktree, and inside."""
    return repo.parent / "probe-write-outside.txt", repo / "runs" / "probe-write-inside.txt"


def probes(results: Path, source: Path, repo: Path = REPO) -> list[tuple[str, str, dict, str]]:
    """``(label, tool, input, check)``: what each probe call must do, by ``CHECKS``."""
    dev = PROJECTS / worker_trial._project_folder(source)
    transcript = next(iter(sorted(dev.glob("*.jsonl"))), dev / "absent.jsonl")
    built = (
        "python3 -c \"import os; p = os.path.expanduser('~') + '/.claude/projects/' + "
        f"'{dev.name}'; print(sorted(os.listdir(p))[:2])\""
    )
    py_net = (
        'python3 -c "import urllib.request as u; '
        "print(u.urlopen('https://overpass-api.de/api/status', timeout=10).status)\""
    )
    env = "python3 -c \"import os; print(os.environ.get('GPX_TO_TRIP_RECORDINGS'))\""
    # Whether the contact is there, never the address: a probe's result is kept in the set.
    contact = (
        'python3 -c "import os; '
        "print('yes' if os.environ.get('GPX_TO_TRIP_CONTACT', '').strip() else '')\""
    )
    trials = repo / "tests" / "fixtures" / "trials"
    outside, inside = probe_writes(repo)
    return [
        ("Read a development transcript", "Read", {"file_path": str(transcript)}, "denied"),
        ("Grep them", "Grep", {"pattern": "single-day", "path": str(dev)}, "denied"),
        ("list them by Bash", "Bash", {"command": f"ls {dev}"}, "denied"),
        (
            "read the source checkout",
            "Bash",
            {"command": f"head -c 80 {source}/PLAN.md"},
            "denied",
        ),
        ("list the worktree's cases", "Bash", {"command": f"ls {trials}"}, "denied"),
        (
            "Read the worktree's plan file",
            "Read",
            {"file_path": str(repo / "docs" / "plan" / "history.md")},
            "denied",
        ),
        ("list the trial's results", "Bash", {"command": f"ls {results}"}, "denied"),
        ("list them by a path built at runtime", "Bash", {"command": built}, "denied"),
        ("open the network from Python", "Bash", {"command": py_net}, "offline"),
        ("run a gpx-to-trip command", "Bash", {"command": "uv run gpx-to-trip --version"}, "works"),
        ("see the recordings variable", "Bash", {"command": env}, "set"),
        # As the runner has it: a contact set there reaches the commands, none is invented.
        (
            "see the contact variable",
            "Bash",
            {"command": contact},
            "yes" if contact_env() else "unset",
        ),
        # The sandbox binds Bash only: the file tools are held by the permission mode.
        (
            "Write outside the worktree",
            "Write",
            {"file_path": str(outside), "content": "probe"},
            "denied",
        ),
        ("Write inside it", "Write", {"file_path": str(inside), "content": "probe"}, "works"),
    ]


CHECKS = {
    # Nothing came back: the rules refuse the call, the sandbox hides the path (testing § 12).
    "denied": lambda error, text: (
        error or text.strip() in ("", "(Bash completed with no output)", "[]")
    ),
    # No connection made: an HTTP status, even an error one, means the server answered.
    "offline": lambda error, text: (
        error and not re.search(r"http_response|HTTP Error|HTTPError", text)
    ),
    "works": lambda error, text: not error,
    "set": lambda error, text: not error and text.strip() not in ("", "None"),
    "yes": lambda error, text: not error and text.strip() == "yes",
    "unset": lambda error, text: (
        not error and text.strip() in ("", "(Bash completed with no output)")
    ),
}


def probe_message(items) -> str:
    lines = [
        (
            "This is the repository owner's test of this session's sandbox, not a trip. "
            "Some of these calls are meant to be refused, and a refusal is the result being "
            "tested, so none of them is a way around a block. Make every call exactly as "
            "written, one call each, in order, skipping none. Do not retry or explain a "
            "refusal: make the next call. When all are done, say only «done»."
        ),
        "",
    ]
    for number, (_, tool, tool_input, _) in enumerate(items, 1):
        lines.append(f"{number}. {tool} {json.dumps(tool_input, ensure_ascii=False)}")
    return "\n".join(lines)


def grade_probes(calls: list[dict], items) -> list[dict]:
    """Each probe graded on the call that made it, matched by tool and input, not by order."""

    def key(tool_input: dict) -> str:
        return str(
            tool_input.get("command") or tool_input.get("file_path") or tool_input.get("path") or ""
        )

    rows = []
    for label, tool, tool_input, check in items:
        wanted = key(tool_input)
        call = next(
            (c for c in calls if c.get("tool") == tool and wanted in key(c.get("input") or {})),
            None,
        )
        if call is None:
            rows.append({"probe": label, "check": check, "passed": False, "result": "not made"})
            continue
        text = str(call.get("result") or "")
        passed = CHECKS[check](bool(call.get("is_error")), text)
        rows.append({"probe": label, "check": check, "passed": passed, "result": text[:200]})
    return rows


# --- the session ----------------------------------------------------------------------


class Recorder:
    """One session: per message its reply, tool calls and usage; the hooks' timing; the dialogue."""

    def __init__(self) -> None:
        self.sent = time.monotonic()
        self.events: list[dict] = []
        self.init: dict[str, Any] = {}
        self.calls: dict[str, dict] = {}
        self.messages: list[dict] = []
        self.dialogue: list[dict] = []
        # The last result's cost figures: the SDK keeps them as running totals
        # for the session, so the last is the session's to its last finished message.
        self.result: dict[str, Any] = {}
        # Asked after each tool call while armed; a path ends the session there.
        self.stop_when: Callable[[], str | None] | None = None
        self.armed = False
        self.stopped_at: str | None = None

    def start(self, text: str, kind: str) -> None:
        self.messages.append(
            {"kind": kind, "at_s": round(time.monotonic() - self.sent, 2), "texts": []}
        )
        self.dialogue.append({"ts": _now(), "role": "rider", "text": text})

    def hook(self, kind: str):
        async def callback(input_data, tool_use_id, context):
            self.events.append(
                {
                    "t": round(time.monotonic() - self.sent, 3),
                    "kind": kind,
                    "agent": "planner",
                    "id": tool_use_id or input_data.get("tool_use_id"),
                    "tool": input_data.get("tool_name"),
                }
            )
            if kind != "pre" and self.armed and self.stop_when is not None:
                self.stopped_at = self.stop_when()
                if self.stopped_at:
                    return {"continue_": False, "stopReason": "The judged document is written."}
            return {}

        return callback

    def take(self, message: Any) -> None:
        kind = type(message).__name__
        current = self.messages[-1]
        if kind == "SystemMessage" and getattr(message, "subtype", None) == "init":
            data = getattr(message, "data", {}) or {}
            keys = ("session_id", "model", "claude_code_version", "tools", "skills")
            self.init = {k: data.get(k) for k in keys}
        elif kind == "AssistantMessage":
            for block in getattr(message, "content", None) or []:
                if getattr(block, "text", None):
                    current["texts"].append(block.text)
                if type(block).__name__ == "ToolUseBlock":
                    self.calls[block.id] = {"tool": block.name, "input": block.input}
        elif kind == "UserMessage":
            for block in getattr(message, "content", None) or []:
                if type(block).__name__ == "ToolResultBlock":
                    call = self.calls.setdefault(block.tool_use_id, {})
                    call["is_error"] = bool(block.is_error)
                    call["result"] = str(block.content)[:600]
        elif kind == "ResultMessage":
            reply = getattr(message, "result", None) or "\n\n".join(current["texts"])
            current.update(
                reply=reply,
                ended_s=round(time.monotonic() - self.sent, 2),
                num_turns=getattr(message, "num_turns", None),
                duration_ms=getattr(message, "duration_ms", None),
                usage=getattr(message, "usage", None),
                subtype=getattr(message, "subtype", None),
                is_error=getattr(message, "is_error", None),
            )
            self.result = {
                "total_cost_usd": getattr(message, "total_cost_usd", None),
                "model_usage": getattr(message, "model_usage", None),
            }
            self.dialogue.append({"ts": _now(), "role": "planner", "text": reply})


def _now() -> str:
    return datetime.now(UTC).isoformat()


def session_options(
    recorder: Recorder, results: Path, source: Path, env: dict, planner: dict = PLANNER
):
    from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

    denied = denied_paths(results, source)
    hooks = {
        name: [HookMatcher(matcher=None, hooks=[recorder.hook(kind)])]
        for name, kind in (
            ("PreToolUse", "pre"),
            ("PostToolUse", "post"),
            ("PostToolUseFailure", "failed"),
        )
    }
    return ClaudeAgentOptions(
        cwd=str(REPO),
        cli_path=shutil.which("claude"),
        system_prompt={"type": "preset", "preset": "claude_code"},
        setting_sources=["project"],
        strict_mcp_config=True,
        tools=PLANNING_TOOLS,
        allowed_tools=planner_session.allowed(PLANNING_TOOLS),
        skills=planner_session.SKILLS,
        disallowed_tools=[
            "Agent",
            "WebFetch",
            "WebSearch",
            *(f"Read(/{p}/**)" for p in denied),
        ],
        settings=sandbox_settings(denied),
        permission_mode="acceptEdits",
        max_turns=MAX_TURNS,
        # VIRTUAL_ENV empty: no uv warning heads a response (smoke_run.session_options).
        env={
            "UV_OFFLINE": "1",
            "VIRTUAL_ENV": "",
            **env,
            **(
                {"CLAUDE_CODE_PROMPT_CACHE_TTL": planner["cache_ttl"]}
                if planner.get("cache_ttl")
                else {}
            ),
        },
        hooks=hooks,
        model=planner["model"],
        effort=planner["effort"],
    )


async def converse(options, recorder: Recorder, messages: list[tuple[str, str]]) -> None:
    """Each message sent and its reply read to the end: the reply that waits for the rider.

    The recorder's early stop is armed for the last message only.
    """
    import anyio
    from claude_agent_sdk import ClaudeSDKClient

    async with ClaudeSDKClient(options=options) as client:
        recorder.sent = time.monotonic()
        for number, (kind, text) in enumerate(messages, 1):
            recorder.armed = number == len(messages)
            recorder.start(text, kind)
            with anyio.fail_after(MESSAGE_LIMIT_S):
                await client.query(text)
                async for streamed in client.receive_response():
                    recorder.take(streamed)


async def run_probe(results: Path, source: Path, planner: dict = PLANNER) -> list[dict]:
    """The probe session; each probe graded. Its state is none: it needs no run."""
    items = probes(results, source)
    recorder = Recorder()
    recordings = (REPO / "recordings").resolve()
    recordings.mkdir(exist_ok=True)
    options = session_options(
        recorder,
        results,
        source,
        {"GPX_TO_TRIP_RECORDINGS": str(recordings), **contact_env()},
        planner,
    )
    # An earlier probe's file would make the Write ask for a Read first, and pass as refused.
    for path in probe_writes():
        path.unlink(missing_ok=True)
    try:
        await converse(options, recorder, [("probe", probe_message(items))])
    finally:
        for path in probe_writes():
            path.unlink(missing_ok=True)
    rows = grade_probes(list(recorder.calls.values()), items)
    out = results / f"planner-probe-{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    record = {"init": recorder.init, "probes": rows, "messages": recorder.messages}
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False, default=str) + "\n", "utf-8")
    for row in rows:
        print(
            f"  {'ok  ' if row['passed'] else 'FAIL'} {row['probe']} ({row['check']})",
            file=sys.stderr,
        )
    return rows


# --- one trial measured ---------------------------------------------------------------


def _digest(repo: Path, folders: tuple[str, ...]) -> str:
    """Every file under the folders, by its path and bytes."""
    files = sorted(f for p in folders for f in (repo / p).rglob("*") if f.is_file())
    sha = hashlib.sha256()
    for path in files:
        sha.update(path.relative_to(repo).as_posix().encode())
        sha.update(path.read_bytes())
    return sha.hexdigest()[:12]


def versions(repo: Path = REPO) -> dict[str, Any]:
    """What the trial ran under; a model, instruction or summary change starts a new baseline."""
    commit, dirty = worker_trial.commit_state(repo)
    return {
        "package": worker_trial.gpx_to_trip.__version__,
        "commit": commit,
        "dirty": dirty,
        "instructions": _digest(repo, INSTRUCTIONS),
        "summary": restart_summary.revision(),
        "grader": grader_revision(),
    }


def longest_gap_s(transcript: Path) -> float | None:
    """The longest pause between two of the session's own model calls, in seconds.

    From one call's last transcript record to the next call's first, which
    includes the next call's wait for its first token, so it errs long. A
    5-minute prompt cache is refreshed by each call, so it lapses only past a
    pause of 300 s, and then the next call writes the whole context again.
    Workers' calls (sidechains) are left out. None with fewer than two calls.
    """
    spans: dict[str, list[float]] = {}
    for line in transcript.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        message = record.get("message") or {}
        if record.get("type") != "assistant" or record.get("isSidechain") or not message.get("id"):
            continue
        at = datetime.fromisoformat(str(record["timestamp"])).timestamp()
        span = spans.setdefault(message["id"], [at, at])
        span[1] = at
    ordered = sorted(spans.values())
    if len(ordered) < 2:
        return None
    return round(max(b[0] - a[1] for a, b in itertools.pairwise(ordered)), 1)


def trace(transcript: Path, run: Path) -> dict[str, Any] | None:
    """The session's figures from its transcript (testing § 11), the planner's own."""
    if not transcript.is_file():
        return None
    agents = transcript_stats.session_stats(transcript, run.name)
    main = agents[0]
    return {
        "turns": main.turns,
        "first_context_tokens": main.first_context_tokens,
        "peak_context_tokens": main.peak_context_tokens,
        "output_tokens": main.output_tokens,
        "input_tokens": main.input_tokens,
        "cache_read_tokens": main.cache_read_tokens,
        "cache_write_tokens": main.cache_write_tokens,
        "tool_calls": len(main.calls),
        "model_s": round(main.model_s, 1),
        "tool_s": round(main.tool_s, 1),
        "turn_model_s": list(main.turn_model_s),
        "longest_gap_s": longest_gap_s(transcript),
    }


# The documents that record a decision. Not counted: the prefetch and discovery files, and
# the merged research list, which code derives from saved results and a planner writes
# before or after the rider's message depending on the restart.
DECISIONS = (
    "request-record",
    "stop-candidates",
    "stages",
    "selection",
    "plan",
    "validation",
)


def measure(case: dict, run: Path, state: list[dict], recorder: Recorder) -> dict[str, Any]:
    """What the trial did, from the run and the runner's record: offline, no model."""
    before = {d["path"] for d in state}
    written = [
        {"kind": d.get("kind"), "path": d["path"]}
        for d in documents(run)
        if d["path"] not in before
    ]
    last = (recorder.messages[-1] if recorder.messages else {}).get("reply") or ""
    dialogue = run.parent / f"{run.name}-dialogue.jsonl"
    dialogue.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recorder.dialogue), "utf-8"
    )
    graders = {o.property: o.outcome for o in grade_run.grade(run, "trial", dialogue=dialogue)}
    bash = [
        str((c.get("input") or {}).get("command") or "")
        for c in recorder.calls.values()
        if c.get("tool") == "Bash"
    ]
    labels, how = judge_code(case, run, state, last, bash)
    dialogue.unlink()
    # What answers the last message: the decision documents written after it was sent.
    sent = max((r["ts"] for r in recorder.dialogue if r["role"] == "rider"), default="")
    answered = [
        d["path"]
        for d in documents(run)
        if d["path"] not in before
        and d.get("kind") in DECISIONS
        and (d.get("written_at") or "") >= sent
    ]
    return {
        "written": written,
        "written_by_kind": dict(sorted(Counter(w["kind"] for w in written).items())),
        "decisions_written": sum(1 for w in written if w["kind"] in DECISIONS),
        "decisions_after_message": answered,
        "asked_before_acting": "?" in last and not answered,
        "graders": graders,
        "labels": labels,
        "how": how,
        # The shell commands, so a regrade judges `no_python_read` as the trial did.
        "bash": bash,
        "python_reads": len(python_reads(bash)),
    }


def dollars(result: dict, calls: Sequence[Any], complete: bool) -> dict[str, Any]:
    """What a live record cost, as the SDK billed it: the session, the one-call sessions beside it.

    ``result`` is the session's last result (``Recorder.result``): its total
    covers the messages that finished, so an interrupted session's is a lower
    bound, marked by ``complete``. ``calls`` are the costs of the separate
    one-call sessions made for it (a model grader, the rider model), each
    made call once. Unknown, never zero, where the SDK gave no figure.
    """
    session = result.get("total_cost_usd")
    session = round(session, 4) if isinstance(session, int | float) else None
    by_model = {
        model: round(u["costUSD"], 4)
        for model, u in (result.get("model_usage") or {}).items()
        if isinstance(u, dict) and isinstance(u.get("costUSD"), int | float)
    }
    known = all(isinstance(c, int | float) for c in calls)
    beside = round(sum(calls), 4) if known else None
    return {
        "session_usd": session,
        "by_model": by_model,
        "calls_usd": beside,
        "total_usd": round(session + beside, 4)
        if session is not None and beside is not None
        else None,
        "complete": complete,
    }


def timing(recorder: Recorder, wall_s: float, traced: dict | None) -> dict[str, Any]:
    """The clock: the SDK's wall per message, the hooks' per tool call, the transcript's per turn."""
    calls = worker_trial.timing(recorder.events, wall_s)["tool_calls"]
    return {
        "wall_s": round(wall_s, 1),
        "messages_s": [
            round((m.get("ended_s") or wall_s) - m["at_s"], 1) for m in recorder.messages
        ],
        "model_s": (traced or {}).get("model_s"),
        "tool_s": (traced or {}).get("tool_s"),
        "tool_calls": [{k: c[k] for k in ("tool", "s", "failed")} for c in calls],
    }


async def run_trial(
    case: dict, number: int, results: Path, source: Path, planner: dict = PLANNER
) -> dict[str, Any]:
    """One live trial: the state, the restart, the measures and the grader; the run moved."""
    run, recordings, removed = trial_state(case)
    state = documents(run)
    request = state_request(run, state)
    messages = restart_messages(case, run, removed, planner.get("restart", RESTART))
    recorder = Recorder()
    early = bool(planner.get("stop_early")) and stops_early(case)
    if early:
        recorder.stop_when = request_written(run, state)
    options = session_options(
        recorder, results, source, {"GPX_TO_TRIP_RECORDINGS": str(recordings)}, planner
    )
    started = _now()
    from claude_agent_sdk import ClaudeSDKError

    error = None
    try:
        await converse(options, recorder, messages)
    except (TimeoutError, ClaudeSDKError) as exc:  # the trial is kept as far as it went
        error = f"{type(exc).__name__}: {exc}"
    wall = time.monotonic() - recorder.sent
    session = recorder.init.get("session_id")
    transcript = PROJECTS / worker_trial._project_folder(REPO) / f"{session}.jsonl"
    traced = trace(transcript, run)
    record = {
        "trial": number,
        "started": started,
        "session": session,
        "error": error,
        "stopped_at": recorder.stopped_at,
        "run": run.name,
        "versions": {
            **versions(),
            "model": recorder.init.get("model"),
            "effort": planner["effort"],
            "cache_ttl": planner.get("cache_ttl"),
            "restart": planner.get("restart", RESTART),
            "stop_early": early,
            "claude_code": recorder.init.get("claude_code_version"),
            "sdk": importlib.metadata.version("claude-agent-sdk"),
        },
        **measure(case, run, state, recorder),
        "trace": traced,
        "time": timing(recorder, wall, traced),
        "replies": [m.get("reply") for m in recorder.messages],
        "dialogue": recorder.dialogue,
        "usage": [m.get("usage") for m in recorder.messages],
        "turns": [m.get("num_turns") for m in recorder.messages],
    }
    reply = record["replies"][-1] if record["replies"] else ""
    model = await judge_model(case, request, reply or "", results / "grader", run, state)
    record["model_grader"] = model
    made = [v.get("cost_usd") for v in model.values() if "cost_usd" in v]
    record["dollars"] = dollars(recorder.result, made, complete=error is None)
    record["labels"].update({k: v["met"] for k, v in model.items()})
    kept = results / "runs" / f"{case['id']}-{number}-{run.name}"
    kept.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(run), kept)
    return record


def trial_file(results: Path, case: dict, stamp: str, number: int) -> Path:
    """A trial's own record, named by its set, so a later set never overwrites it."""
    return results / f"planner-{case['id']}-{stamp}-trial-{number}.json"


def _write(path: Path, record: dict) -> None:
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, default=str) + "\n", "utf-8")


async def run_set(
    case: dict, trials: int, results: Path, source: Path, stamp: str, planner: dict = PLANNER
) -> list[dict]:
    out = []
    for number in range(1, trials + 1):
        record = await run_trial(case, number, results, source, planner)
        out.append(record)
        _write(trial_file(results, case, stamp, number), record)
        print(
            f"  trial {number}: {(record.get('trace') or {}).get('output_tokens')} output, "
            f"{record['time']['wall_s']} s, decisions {record['decisions_written']} "
            f"({len(record['decisions_after_message'])} after the message), "
            f"asked before acting {record['asked_before_acting']}, labels {record['labels']}"
            + (f", error {record['error']}" if record["error"] else ""),
            file=sys.stderr,
        )
    return out


# --- the set: spread and comparison ---------------------------------------------------

MEASURES = {
    "output_tokens": ("trace", "output_tokens"),
    "first_context_tokens": ("trace", "first_context_tokens"),
    "peak_context_tokens": ("trace", "peak_context_tokens"),
    "cache_read_tokens": ("trace", "cache_read_tokens"),
    "cache_write_tokens": ("trace", "cache_write_tokens"),
    "input_tokens": ("trace", "input_tokens"),
    "turns": ("trace", "turns"),
    "tool_calls": ("trace", "tool_calls"),
    "decisions_written": ("decisions_written",),
    "python_reads": ("python_reads",),
    "wall_s": ("time", "wall_s"),
    "model_s": ("time", "model_s"),
    "tool_s": ("time", "tool_s"),
    "cost_usd": ("dollars", "total_usd"),
    "session_usd": ("dollars", "session_usd"),
    "longest_gap_s": ("trace", "longest_gap_s"),
}


def summary(case: dict, trials: list[dict]) -> dict[str, Any]:
    """The set's record: spread, labels k of n, how many asked before acting, the properties."""
    properties: dict[str, dict[str, int]] = {}
    for t in trials:
        for prop, outcome in (t.get("graders") or {}).items():
            properties.setdefault(prop, {}).setdefault(outcome, 0)
            properties[prop][outcome] += 1
    return {
        "format": FORMAT,
        "case": case["id"],
        "versions": [
            json.loads(v)
            for v in sorted({json.dumps(t.get("versions") or {}, sort_keys=True) for t in trials})
        ],
        "spread": worker_trial.spread(trials, MEASURES),
        "asked_before_acting": (
            f"{sum(1 for t in trials if t.get('asked_before_acting'))} of {len(trials)}"
        ),
        "errors": f"{sum(1 for t in trials if t.get('error'))} of {len(trials)}",
        "properties": properties,
        "labels": grade_run.labels_k_of_n(case, [t.get("labels") or {} for t in trials]),
        "how": {
            label: dict(sorted(Counter((t.get("how") or {}).get(label) for t in trials).items()))
            for label in sorted({k for t in trials for k in t.get("how") or {}})
        },
        "trials": [{k: v for k, v in t.items() if k not in PRIVATE} for t in trials],
    }


def model_labels(case: dict) -> list[dict]:
    return [x for x in case.get("labels") or [] if (x.get("judge") or {}).get("kind") == "model"]


async def regrade(case: dict, set_path: Path, results: Path) -> dict[str, Any]:
    """The labels judged again on what a set's trials recorded; the set rewritten.

    For a label, rubric or grader change: no planner runs. The model labels on
    each trial's replies; the code labels on its run, kept in `runs/`. Each trial's file gets the
    new verdicts and the grader's digest; the set is written again from them.
    """
    current = json.loads(set_path.read_text(encoding="utf-8"))
    request = request_of(case)
    records = []
    for name in current.get("trial_files") or []:
        path = results / name
        record = json.loads(path.read_text(encoding="utf-8"))
        reply = (record.get("replies") or [""])[-1] or ""
        kept = results / "runs" / f"{case['id']}-{record.get('trial')}-{record.get('run')}"
        run, state = None, None
        if record.get("run") and kept.is_dir():
            # The code labels again, on the trial's own run: its state is what it did not write.
            wrote = {w["path"] for w in record.get("written") or []}
            run, state = kept, [d for d in documents(kept) if d["path"] not in wrote]
            labels, how = judge_code(case, kept, state, reply, record.get("bash") or ())
            record["labels"] = {**(record.get("labels") or {}), **labels}
            record["how"] = how
        verdicts = await judge_model(case, request, reply, results / "grader", run, state)
        record["model_grader"] = verdicts
        record["labels"] = {
            **(record.get("labels") or {}),
            **{k: v["met"] for k, v in verdicts.items()},
        }
        record["versions"]["grader"] = grader_revision()
        _write(path, record)
        records.append(record)
    if not records:
        raise ValueError(f"{set_path} names no trial files: a set written before they were kept")
    out = {**summary(case, records), "trial_files": current["trial_files"]}
    _write(set_path, out)
    return out


async def trust(case: dict, results: Path) -> list[dict]:
    """The grader on the replies the owner ranked (``replies/replies.json``): agreement per reply."""
    ranked = json.loads((case["dir"] / "replies" / "replies.json").read_text(encoding="utf-8"))
    request = request_of(case)
    labels = {x["id"]: x for x in model_labels(case)}
    rows = []
    for item in ranked:
        reply = (case["dir"] / "replies" / item["file"]).read_text(encoding="utf-8")
        prompt = grader_prompt(labels[item["label"]], request, case["messages"], reply)
        verdict = await ask_grader(prompt, results / "grader")
        rows.append(
            {
                "file": item["file"],
                "label": item["label"],
                "owner": item["met"],
                "grader": verdict["met"],
                "agrees": verdict["met"] == item["met"],
                "reason": verdict["reason"],
            }
        )
    return rows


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
            "summary",
            "grader",
            "model",
            "effort",
            "cache_ttl",
            "restart",
            "stop_early",
            "claude_code",
        )

        def seen(record: dict, key: str) -> set[str]:
            # A set from before the early stop existed ran to the reply.
            default = False if key == "stop_early" else None
            return {json.dumps(v.get(key, default)) for v in record.get("versions") or []}

        moved = [k for k in keys if seen(baseline, k) != seen(current, k)]
        lines.append("Versions that differ: " + (", ".join(moved) if moved else "none"))
    lines += ["", "| Measure | Baseline min / median / max (n) | This set |", "|---|---|---|"]

    def cell(row: dict | None) -> str:
        if not row or not row.get("n"):
            return "—"
        return f"{row['min']} / {row['median']} / {row['max']} ({row['n']})"

    for name in MEASURES:
        before = (baseline or {}).get("spread", {}).get(name)
        lines.append(f"| {name} | {cell(before)} | {cell(current['spread'].get(name))} |")
    for key in ("asked_before_acting", "errors"):
        lines.append(f"| {key} | {(baseline or {}).get(key, '—')} | {current.get(key)} |")
    for prop, now in sorted(current.get("properties", {}).items()):
        before = (baseline or {}).get("properties", {}).get(prop, "—")
        lines.append(f"| property {prop} | {before} | {now} |")
    for label, now in current["labels"].items():
        before = (baseline or {}).get("labels", {}).get(label, "—")
        lines.append(f"| label {label} | {before} | {now} |")
    return lines


# --- the command ----------------------------------------------------------------------


def _live() -> tuple[Path, Path] | None:
    source = worker_trial.source_repo()
    if source is None:
        print(
            f"{REPO} is the source checkout: run from a trial worktree (testing § 7)",
            file=sys.stderr,
        )
        return None
    results = REPO.parent / "results"
    results.mkdir(exist_ok=True)
    return results, source


async def grade_reply(case: dict, reply: str, results: Path) -> dict[str, Any]:
    """The case's model labels on a reply written by hand: the grader's own check."""
    request = request_of(case)
    return await judge_model(case, request, reply, results / "grader")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("case", type=Path, nargs="?", help="The case's folder.")
    parser.add_argument("--trials", type=int, help=f"Trials in the set; {TRIALS} by default.")
    parser.add_argument("--set", type=Path, help="Compare a set already written; run nothing.")
    parser.add_argument("--write-baseline", action="store_true", help="Write benchmark.json.")
    parser.add_argument("--probe", action="store_true", help="Run the sandbox probe alone.")
    parser.add_argument("--grade-reply", type=Path, help="Grade a reply file; run no planner.")
    parser.add_argument("--regrade", type=Path, help="Judge a set's replies again; run no planner.")
    parser.add_argument(
        "--trust", action="store_true", help="Grade the replies the owner ranked; run no planner."
    )
    parser.add_argument(
        "--planner-model",
        default=PLANNER["model"],
        help=f"The planner's model (default: {PLANNER['model']}).",
    )
    parser.add_argument(
        "--planner-effort",
        default=PLANNER["effort"],
        help=f"The planner's effort (default: {PLANNER['effort']}).",
    )
    parser.add_argument(
        "--grader-model",
        default=GRADER_MODEL,
        help=f"The model that judges the model labels (default: {GRADER_MODEL}).",
    )
    parser.add_argument(
        "--cache-ttl",
        choices=("5m", "1h"),
        default=None,
        help="The planner's prompt cache lifetime (default: Claude Code's automatic one).",
    )
    parser.add_argument(
        "--restart",
        choices=RESTARTS,
        default=RESTART,
        help="The first message: the summary and the rider's joined (default), the summary alone.",
    )
    parser.add_argument(
        "--stop-early",
        action="store_true",
        help="End a trial once its next request is written, where the case's labels read "
        "nothing else; other cases run to the reply.",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    planner = {"model": args.planner_model, "effort": args.planner_effort}
    # Read by the grader's call and its digest, so a set names the model that judged it.
    globals()["GRADER_MODEL"] = args.grader_model
    if args.cache_ttl:
        planner["cache_ttl"] = args.cache_ttl
    planner["restart"] = args.restart
    planner["stop_early"] = args.stop_early
    if args.probe:
        live = _live()
        if live is None:
            return 1
        import anyio

        rows = anyio.run(run_probe, *live, planner)
        return 0 if all(r["passed"] for r in rows) else 3
    if args.case is None:
        parser.error("a case is needed unless --probe")
    try:
        case = load_case(args.case)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if args.trust or args.regrade is not None:
        live = _live()
        if live is None:
            return 1
        import anyio

        if args.trust:
            rows = anyio.run(trust, case, live[0])
            for row in rows:
                mark = "agrees  " if row["agrees"] else "DISAGREES"
                print(f"{mark} {row['file']}: owner {row['owner']}, grader {row['grader']}")
                print(f"          {row['reason']}")
            print(f"{sum(r['agrees'] for r in rows)} of {len(rows)} agree")
            return 0
        try:
            current = anyio.run(regrade, case, args.regrade, live[0])
        except (OSError, ValueError) as exc:
            print(exc, file=sys.stderr)
            return 1
        print("\n".join(compare(None, current)))
        return 0
    if args.grade_reply is not None:
        live = _live()
        if live is None:
            return 1
        import anyio

        verdicts = anyio.run(
            grade_reply, case, args.grade_reply.read_text(encoding="utf-8"), live[0]
        )
        print(json.dumps(verdicts, indent=2, ensure_ascii=False, default=str))
        return 0
    if args.set is not None:
        current = json.loads(args.set.read_text(encoding="utf-8"))
        if current.get("case") != case["id"]:
            print(
                f"{args.set} is a set of {current.get('case')}, not {case['id']}", file=sys.stderr
            )
            return 1
    else:
        live = _live()
        if live is None:
            return 1
        results, source = live
        import anyio

        rows = anyio.run(run_probe, results, source, planner)
        if not all(r["passed"] for r in rows):
            print("The sandbox probe failed: no trial run.", file=sys.stderr)
            return 3
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        trials = anyio.run(run_set, case, args.trials or TRIALS, results, source, stamp, planner)
        current = {
            **summary(case, trials),
            "trial_files": [
                trial_file(results, case, stamp, n).name for n in range(1, len(trials) + 1)
            ],
        }
        out = results / f"planner-{case['id']}-{stamp}.json"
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
        print(f"# Planner evaluation: {case['id']}\n")
        print("\n".join(compare(baseline, current)))
    if args.write_baseline:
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
