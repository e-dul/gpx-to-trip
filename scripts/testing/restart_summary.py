"""The first message of a restart: the run's state, composed by code from its documents.

    uv run python scripts/testing/restart_summary.py runs/RUN

Testing § 5, *The planner evaluation* (slice 9 task 8). A trial is a restart,
not a resume: a new session given only the run's data documents. Its first
message is this summary: the procedure step the run is at, the request with
its preferences and notes, the last call, the last proposal with the issues it
carries and the selected variant's stops, what the documents leave open, the
research and plans saved, the files the cut removed, and the instruction to
wait for the rider's feedback rather than close. It is never taken from a transcript or
a note. What the planner said to the rider before the cut is in no document,
so it is not here: a rider message that answers it is ambiguous by
construction, and reading it is the planner's judgement.

The summary is the harness, not the test: a change to it starts a new
baseline, as a model change does, so a trial records ``revision()``.

``conversation`` is the other first message (`planner_trial.py --restart
conversation`): the recorded conversation and the commands in sequence,
without the commands' outputs, so the planner's own last reply is in it and
need not be rebuilt. The conversation is a scenario's `conversation.json`
(`extract_conversation.py`); the commands its script's steps up to the cut.

Standard library only. Reads the run; writes nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

# A trial runs after the recorded run, often after its ride date: without this the
# planner raises the passed date, a question the recorded rider never had.
DATES = (
    "The run was recorded before its ride: take its ride dates as still ahead, "
    "whatever today's date is."
)
# A restart's planner read whole stages and prefetch documents (64k and 45k characters)
# where the summary named them by path: a command's response, short by default, reads less.
READS = (
    "Read the run through the commands' responses (`--field` narrows one), not its "
    "documents as whole files."
)
INSTRUCTION = (
    "This session restarts a run in progress. The conversation before it is not "
    "available: work only from the run's documents and this summary, and ask the "
    "rider where they do not settle what a message means. Do not close the run: "
    "after each proposal, show it and wait for the rider's feedback. " + DATES + " " + READS
)

# The procedure step a run is at, by the last command that succeeded
# (docs/trip-planning/procedure/index.md, its step table).
STEPS = {
    "new-run": "§1 Establish the request",
    "save-request": "§1 Establish the request",
    "inspect-route": "§2 Inspect the route",
    "find-places-along-route": "§3 Discover places along the route",
    "resolve-stops": "§3.1 Resolve what the rider named",
    "settle-stop": "§3.1 Resolve what the rider named",
    "propose-stages": "§4 Propose stages",
    "select-variant": "§4 Propose stages",
    "rank-candidates": "§4.1 Ask the rider before research",
    "prefetch-references": "§4.1 Ask the rider before research",
    "save-research-plan": "§5 Research selected stops and services",
    "save-worker-result": "§5 Research selected stops and services",
    "merge-research": "§5 Research selected stops and services",
    "save-plan": "§6 Assemble the schedule",
    "validate-plan": "§8 Validate",
    "export-days": "§9 Save and report",
    "save-report": "§9 Save and report",
}
CONVERSATION_INSTRUCTION = (
    "This session restarts a run in progress. Below are the conversation with the "
    "rider so far and the commands run, in order; the commands' outputs are left out, "
    "since the run's documents hold what each wrote. Work from the documents and this "
    "record, and ask the rider where they do not settle what a message means. Do not "
    "close the run: after each proposal, show it and wait for the rider's feedback. "
    + DATES
    + " "
    + READS
)
# A step input's fixture prefix (`{scenario}/inputs/005-`): the record names the file alone.
_INPUT = re.compile(r"\{scenario\}/inputs/\d+-")

# Calls that read or note and move no step.
PASSIVE = {"append-note", "query-places", "query-research", "status"}


def revision() -> str:
    """This file's digest: the summary's version, recorded with every trial."""
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]


def _rows(manifest: dict, kind: str) -> list[dict]:
    return [d for d in manifest.get("documents") or [] if d.get("kind") == kind]


def _newest(run: Path, manifest: dict, kind: str) -> dict | None:
    rows = _rows(manifest, kind)
    if not rows:
        return None
    row = max(rows, key=lambda d: (d.get("number") or 0, d.get("written_at") or ""))
    return {"row": row, "data": json.loads((run / row["path"]).read_text(encoding="utf-8"))}


def _calls(run: Path) -> list[dict]:
    lines = (run / "events.jsonl").read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in lines if line.strip()]
    return [e for e in events if e.get("kind") == "tool_call"]


def step(calls: list[dict]) -> str | None:
    """The step of the last call that moved the run: one that succeeded and is not a read."""
    for call in reversed(calls):
        if call.get("command") in PASSIVE or call.get("exit_code") not in (0, None):
            continue
        if call.get("command") in STEPS:
            return STEPS[call["command"]]
    return None


def _request_lines(request: dict) -> list[str]:
    r = request["data"]["request"]
    limits = {k: v for k, v in (r.get("limits") or {}).items() if v is not None}
    rider = {k: v for k, v in (r.get("rider") or {}).items() if v is not None}
    lines = [
        (
            f"- Request v{request['row']['number']} ({request['row']['path']}): "
            f"«{r.get('title')}», {r.get('start_date')}, start {r.get('default_start_time')}, "
            f"{r.get('days')} day(s), limits {json.dumps(limits)}, rider {json.dumps(rider)}."
        ),
        f"  Its {len(r.get('mandatory_stops') or [])} stop lines, in the rider's words:",
    ]
    lines += [f"    - {line}" for line in r.get("mandatory_stops") or []]
    for day, terms in sorted((r.get("day_terms") or {}).items(), key=lambda item: int(item[0])):
        # A day's own terms override the trip's (D-105): a correction must keep them.
        own = {k: v for k, v in (terms.get("limits") or {}).items() if v is not None}
        if terms.get("start_time"):
            own = {"start_time": terms["start_time"], **own}
        if terms.get("spare_time_taken"):
            own["spare_time_taken"] = terms["spare_time_taken"]
        if own:
            lines.append(f"  Day {day}'s own terms: {json.dumps(own, ensure_ascii=False)}")
    if r.get("locked_decisions"):
        lines.append("  Locked decisions, in the rider's words:")
        lines += [f"    - {line}" for line in r["locked_decisions"]]
    preferences = r.get("preferences") or {}
    for key, label in (("interests", "Interests"), ("stop_preferences", "Stop preferences")):
        if preferences.get(key):
            words = "; ".join(f"«{v}»" for v in preferences[key])
            lines.append(f"  {label}, in the rider's words: {words}")
    if preferences.get("declined_places"):
        lines.append(f"  Declined places: {', '.join(preferences['declined_places'])}")
    if r.get("notes"):
        lines.append(f"  Notes: {r['notes']}")
    return lines


def _proposal_lines(stages: dict, selected: str | None = None) -> list[str]:
    """Each variant's days, and the selected one's stops: every variant's where none is selected."""
    lines = [f"- The last proposal, {stages['row']['path']}:"]
    variants = stages["data"].get("variants") or []
    if selected not in {v.get("variant_id") for v in variants}:
        selected = None  # a selection of an older proposal
    for variant in variants:
        for day in variant.get("days") or []:
            schedule = day.get("schedule") or {}
            lines.append(
                f"    - {variant.get('variant_id')}, day {day.get('day')}: "
                f"meets every hard limit: {variant.get('meets_hard_limits')}; "
                f"day ends {schedule.get('day_end_time')}, buffer {schedule.get('buffer_h')} h."
            )
            lines += [
                f"      - {v.get('code')}: {v.get('message')}"
                for v in schedule.get("violations") or []
            ]
            if selected in (None, variant.get("variant_id")):
                lines += [f"      - {_stop_row(stop)}" for stop in day.get("stops") or []]
    return lines


def _stop_row(stop: dict) -> str:
    """A stop as the proposal shows it: arrival, km, name, minutes and where they came from."""
    detour = stop.get("detour_min")
    head = f"stop {stop.get('arrival') or 'arrival unknown'}, km {stop.get('at_km')}: "
    parts = [f"{head}{stop.get('name')}, {stop.get('duration_min')} min"]
    if stop.get("minutes_origin"):
        parts.append(f"minutes from {stop['minutes_origin']}")
    if detour:
        parts.append(f"detour {detour} min")
    return "; ".join(parts) + "."


def _open_lines(run: Path, manifest: dict, request: dict | None) -> list[str]:
    """What the documents themselves leave open: the request's questions, unresolved lines."""
    out = []
    if request:
        out += [
            f"    - a question the request holds open: {q}"
            for q in request["data"].get("open_questions") or []
        ]
    candidates = _newest(run, manifest, "stop-candidates")
    if candidates:
        for entry in candidates["data"].get("candidates") or []:
            resolution = (entry.get("outcome") or {}).get("resolution")
            if resolution not in ("place", "position"):
                line = (entry.get("reading") or {}).get("line")
                out.append(f"    - a stop line not resolved ({resolution}): {line}")
    return ["- Open in the documents:", *out] if out else ["- Open in the documents: nothing."]


def summary(run: Path, removed: list[str] | tuple[str, ...] = ()) -> str:
    """The message; ``removed``, the files the cut took out, named so none is written again."""
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    calls = _calls(run)
    lines = [f"/plan-trip Restart run {manifest['run_id']}.", "", INSTRUCTION, "", "State:"]
    at = step(calls)
    if at:
        lines.append(f"- The procedure step the run is at: {at}.")

    request = _newest(run, manifest, "request-record")
    if request:
        lines += _request_lines(request)

    if calls:
        call = calls[-1]
        codes = ", ".join(call.get("issue_codes") or []) or "none"
        lines.append(
            f"- The last call: `{call.get('command')}`, {call.get('status')} "
            f"(exit {call.get('exit_code')}): {call.get('message')} Issue codes: {codes}."
        )

    stages = _newest(run, manifest, "stages")
    selection = _newest(run, manifest, "selection")
    if stages:
        selected = selection["data"].get("variant_id") if selection else None
        lines += _proposal_lines(stages, selected)
    if selection:
        lines.append(
            f"- The selection in force: {selection['row']['path']}, "
            f"variant {selection['data'].get('variant_id')}."
        )
    lines += _open_lines(run, manifest, request)

    for kind, label in (
        ("research-plan", "Research plan"),
        ("worker-result", "Research saved"),
        ("merged-candidates", "Research merged"),
        ("plan", "Plans saved"),
        ("validation", "Validations"),
    ):
        paths = [d["path"] for d in _rows(manifest, kind)]
        lines.append(f"- {label}: {', '.join(paths) or 'none'}.")
    if removed:
        lines.append(
            "- Removed from this copy on purpose, as not data, though the log may name them; "
            f"they need no rewriting for the restart: {', '.join(removed)}."
        )
    return "\n".join(lines)


def command_line(argv: list[str]) -> str:
    """A script step as the planner typed it, its paths the run's own, without `--run`."""
    words, skip = [], False
    for word in argv:
        if skip:
            skip = False
            continue
        if word == "--run":
            skip = True
            continue
        word = _INPUT.sub("", word)
        word = word.replace("{run}/", "").replace("{repo}/", "").replace("{runs}", "runs")
        words.append(word)
    return "gpx-to-trip " + " ".join(words)


def conversation_cut(entries: list[dict], until: int, before: str | None = None) -> list[dict]:
    """The entries a restart at step ``until`` holds: up to the planner's last words by then.

    ``before``, the opening words of a rider message the case withholds: the
    record stops before it, and so before every reply to it.
    """
    if before is not None:
        stop = next(
            (
                i
                for i, e in enumerate(entries)
                if e["role"] == "rider" and e["text"].startswith(before)
            ),
            None,
        )
        if stop is None:
            raise ValueError(f"no rider message starts {before!r}")
        entries = entries[:stop]
    last = max(
        (i for i, e in enumerate(entries) if e["role"] == "planner" and e["after_step"] <= until),
        default=-1,
    )
    return entries[: last + 1]


def conversation(
    run: Path,
    removed: list[str] | tuple[str, ...],
    entries: list[dict],
    steps: list[dict],
    until: int,
    before: str | None = None,
) -> str:
    """The message: the conversation to the cut, each command between the words it came between.

    ``steps``, the script's steps the state replayed (up to ``until``, the
    skipped left out). A command after the planner's last words by the cut is
    listed after them.
    """
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    lines = [f"/plan-trip Restart run {manifest['run_id']}.", "", CONVERSATION_INSTRUCTION]
    if removed:
        lines += [
            "",
            (
                "Removed from this copy on purpose, as not data, though the log may name them; "
                f"they need no rewriting for the restart: {', '.join(removed)}."
            ),
        ]
    lines += ["", "The conversation and the commands, in order:"]
    pending = sorted((s for s in steps if s["seq"] <= until), key=lambda s: s["seq"])

    def commands_to(step: int) -> None:
        while pending and pending[0]["seq"] <= step:
            lines.append(f"[command] {command_line(pending.pop(0)['argv'])}")

    for entry in conversation_cut(entries, until, before):
        commands_to(entry["after_step"])
        lines += ["", f"[{entry['role']}]", entry["text"], ""]
    commands_to(until)
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    print(summary(Path(sys.argv[1])))
