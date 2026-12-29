"""What the planner's turns did, labelled by rules on their calls, over recorded runs.

    uv run python scripts/measure/turn_labels.py SESSION.jsonl:RUN_ID [...] [--cases DIR] [--json]

A development script measuring which planning work needs a model at all,
beside `transcript_stats.py`, whose reading of a transcript it reuses. Each
coordinator turn (one API call: its thinking, text and tool calls) gets one
label, by what the model *authored* in it rather than which command it ran:

- **mapping**: it wrote a document that records the rider's words or
  choices: the request or an amendment, the stop readings, a stage
  selection, a stop settled or a candidate chosen.
- **judgement**: it wrote a document the planner decides itself: the stops
  proposed for a day (a fit draft), a day's judgement, the plan, the
  report's prose, an adjustment of the variant.
- **research**: it wrote a research plan, launched or stopped a worker,
  searched the web, or took a worker's result in.
- **running commands**: every other call: running a command, reading or
  cutting down its response, looking up a schema or a document.
- **relaying**: no call, only text; or a working note (`append-note`).

A call *authors* where it is a Write or an Edit, a shell heredoc or redirect
into a file, a Python write, or JSON echoed into a command; it is labelled by
the document's path (`DOC_KINDS`), else by its command (`COMMANDS`). A call
that names a decision inline (`settle-stop`'s arguments, `adjust-variant`'s)
is labelled by its command too. A turn with calls of several labels takes the
first in `PRIORITY`; how many did is reported.

Each turn's step is its command's or document's procedure step, for the
table by step. Its time is the model's: the gaps that end at its own records.
Its context is input, cache read and cache write, the driver of a turn's
cost.

**Rider messages.** Per message after the request, three rule flags for a
message that goes *beyond the question* asked, the measure of what a
widget-only path would lose:

- *unprompted*: the planner's message before it asked nothing (no `?`);
- *more items*: the rider's highest item number (at the start or after `;`)
  exceeds the questions asked;
- *addition*: the rider's words add something («also», «add», «plus»), a
  word the planner's message did not use itself («Shall I add both?»).

An unprompted message that is a short go («ok, go ahead») is not flagged.
The request amended after a message is no flag: naming a stop amends the
request, so it follows answers as often as additions.

The flags are candidates, checked by hand on one run; the table counts each
and their union.

`--cases DIR` writes one `<run-id>.jsonl` per run: per rider message, the
planner's message before it, the rider's words, the flags, and the calls
that followed up to the next message, each with its label and the document
it wrote. The rider's words are personal data: DIR is outside the
repository's tracked files, such as `runs/turn-cases/`.

**Commands' time.** Per command, its calls and their seconds: in the
foreground the call's own, in the background its window from launch to
return (`transcript_stats.BackgroundTask`).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

_FILE = Path(__file__).resolve().parent / "transcript_stats.py"
_spec = importlib.util.spec_from_file_location("transcript_stats", _FILE)
ts = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("transcript_stats", ts)
_spec.loader.exec_module(ts)

LABELS = ("mapping", "judgement", "research", "running commands", "relaying")
# A turn whose calls carry several labels takes the first of these.
PRIORITY = ("judgement", "mapping", "research", "relaying", "running commands")

# A document's path to its label and procedure step; the first match wins.
DOC_KINDS: tuple[tuple[str, str, str], ...] = (
    (r"request-record|/amend[-\w]*\.json|input/request", "mapping", "§1 request"),
    (r"readings", "mapping", "§3.1 named stops"),
    (r"candidates|settle", "mapping", "§3.1 named stops"),
    (r"selection", "mapping", "§4 stages"),
    (r"research-plan|/briefs?/|workers/", "research", "§5 research"),
    (r"/fit[-\w]*\.json", "judgement", "§4.1 day's stops"),
    (r"adjust", "judgement", "§6 adjust"),
    (r"judgement", "judgement", "§7 plan"),
    (r"report-prose|report/", "judgement", "§9 report"),
    (r"plans/|plan-v|/plan[-\w]*\.json", "judgement", "§7 plan"),
)

# A command to its label where the call authors or decides inline, and its step.
COMMANDS: dict[str, tuple[str, str]] = {
    "new-run": ("running commands", "§0 open"),
    "save-request": ("mapping", "§1 request"),
    "query-request": ("running commands", "§1 request"),
    "inspect-route": ("running commands", "§2 route"),
    "find-places-along-route": ("running commands", "§3 discovery"),
    "query-places": ("running commands", "§3 discovery"),
    "resolve-stops": ("mapping", "§3.1 named stops"),
    "save-stop-candidates": ("mapping", "§3.1 named stops"),
    "settle-stop": ("mapping", "§3.1 named stops"),
    "propose-stages": ("running commands", "§4 stages"),
    "select-variant": ("mapping", "§4 stages"),
    "query-stages": ("running commands", "§4 stages"),
    "rank-candidates": ("running commands", "§4.1 ranking"),
    "query-ranking": ("running commands", "§4.1 ranking"),
    "prefetch-references": ("running commands", "§5 prefetch"),
    "fit-stops": ("judgement", "§4.1 day's stops"),
    "save-research-plan": ("research", "§5 research"),
    "save-worker-result": ("research", "§5 research"),
    "merge-research": ("research", "§5 research"),
    "query-research": ("research", "§5 research"),
    "adjust-variant": ("judgement", "§6 adjust"),
    "query-break": ("running commands", "§6 adjust"),
    "save-plan": ("judgement", "§7 plan"),
    "validate-plan": ("running commands", "§8 validate"),
    "export-days": ("running commands", "§9 export"),
    "save-report": ("judgement", "§9 report"),
    "close-run": ("running commands", "§10 close"),
    "schema": ("running commands", "lookup"),
    "append-note": ("relaying", "notes"),
}
# Commands whose arguments carry the decision, so a call decides with no file written.
INLINE = {"settle-stop", "adjust-variant", "append-note"}
NO_STEP = "(no step)"
RESEARCH_TOOLS = {"Agent", "Task", "TaskOutput", "TaskStop", "WebSearch", "WebFetch"}

HEREDOC_TARGET = re.compile(r"(?:cat|tee)\s*>{1,2}\s*([\"']?)([^\s\"'<;|&]+)\1")
REDIRECT_TARGET = re.compile(r"(?<![0-9&])>{1,2}\s*([\"']?)([^\s\"'<;|&]+\.json)\1")
# Python's open() for writing: its path's last quoted part where it has one
# (`open(R+'drafts/amend-3.json','w')`), else a bare variable.
PY_TARGET = re.compile(r"open\(\s*(?:[^,()]*?f?['\"]([^'\"]+)['\"]|(\w+))\s*,\s*['\"][wax]")
SED_TARGET = re.compile(r"\bsed\s+-i\S*\s+(?:'[^']*'|\"[^\"]*\")\s+([^\s;|&]+)")
PY_DUMP = re.compile(r"json\.dump\(|\.write_text\(")
ECHO_JSON = re.compile(r"(?:echo|printf)\s+['\"]\{")
QUESTION = re.compile(r"\?")
# An item number at the message's start or after a `;` or a line break, not a figure («10 min»).
ITEM = re.compile(r"(?:^|[;\n]\s*)(\d{1,2})\s*[.):]?\s+(?!min|km|h\b|m\b)(?=\S)")
# A short go or acceptance: not unprompted, whatever the planner's message held.
ASSENT = re.compile(r"\s*(ok|okay|yes|go|fine|sure|accepted?|done)\b", re.IGNORECASE)
ADDITION = re.compile(
    r"\b(also|add|additionally|btw|plus|one more|dodaj|też|również)\b", re.IGNORECASE
)


@dataclass
class Turn:
    index: int
    message_id: str
    output_tokens: int = 0
    context_tokens: int = 0
    model_s: float = 0.0
    tool_s: float = 0.0
    texts: list[str] = field(default_factory=list)
    uses: list[dict] = field(default_factory=list)
    label: str = "relaying"
    step: str = NO_STEP
    mixed: bool = False
    calls: list[dict] = field(default_factory=list)


@dataclass
class RiderMessage:
    index: int
    at_s: float | None
    text: str
    planner_before: str
    turns: list[int] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)


def _command(text: str) -> str | None:
    match = ts.TOOL_COMMAND.search(text)
    return match.group(1) if match else None


def _written(use: dict) -> str | None:
    """The path a call writes a document to, or "" where it authors with no path; None if it writes nothing."""
    name = use.get("name", "")
    tool_input = use.get("input") or {}
    if name in ("Write", "Edit"):
        return str(tool_input.get("file_path", ""))
    if name != "Bash":
        return None
    command = str(tool_input.get("command", ""))
    for pattern in (HEREDOC_TARGET, REDIRECT_TARGET):
        for match in pattern.finditer(command):
            target = match.group(2)
            if "/tmp" in target or "TMPDIR" in target or target.startswith("/dev/"):
                continue
            return target
    for match in SED_TARGET.finditer(command):
        return match.group(1)
    if "python" in command and PY_DUMP.search(command):
        for match in PY_TARGET.finditer(command):
            if match.group(1) and "/tmp" not in match.group(1):
                return match.group(1)
        # A Python write whose target is a variable: authored, path unknown.
        if PY_TARGET.search(command):
            return ""
    if ECHO_JSON.search(command) and _command(command):
        return ""
    return None


def _doc_kind(path: str) -> tuple[str, str] | None:
    for pattern, label, step in DOC_KINDS:
        if re.search(pattern, path):
            return label, step
    return None


def label_call(use: dict) -> tuple[str, str, str | None]:
    """One call's label, its step, and the document it wrote, by the rules in the docstring."""
    name = use.get("name", "")
    tool_input = use.get("input") or {}
    if name in RESEARCH_TOOLS:
        return "research", "§5 research", None
    command = _command(str(tool_input.get("command", ""))) if name == "Bash" else None
    family = COMMANDS.get(command or "")
    written = _written(use)
    if written is not None:
        kind = _doc_kind(written) if written else None
        if kind:
            return kind[0], kind[1], written
        if family and family[0] != "running commands":
            return family[0], family[1], written or None
        return "running commands", family[1] if family else NO_STEP, written or None
    if command in INLINE and family:
        return family[0], family[1], None
    if family:
        return "running commands", family[1], None
    if name in ("Read", "Grep", "Glob"):
        path = str(tool_input.get("file_path") or tool_input.get("path") or "")
        return "running commands", "lookup" if "/runs/" not in path else NO_STEP, None
    return "running commands", NO_STEP, None


def _rider_text(entry: dict) -> str:
    return "\n".join(ts.export_dialogue._rider_texts(entry)).strip()


def read_run(transcript: Path, run_id: str) -> tuple[list[Turn], list[RiderMessage], list]:
    """The coordinator's turns and the rider's messages within the run, and every agent's stats."""
    entries = ts._entries(transcript)
    start, end = ts.run_window(entries, run_id)
    window = entries[start:end]
    turns: dict[str, Turn] = {}
    riders: list[RiderMessage] = []
    use_turn: dict[str, str] = {}
    origin = ts._origin(window)
    last_at = None
    last_text = ""
    current: RiderMessage | None = None
    # Time split as `transcript_stats._timed` splits it: a gap while a call
    # awaits its result is that call's turn's tool time; after an ended turn,
    # idle; any other gap is a request in flight, the next turn's model time.
    pending: list[str] = []
    answered: set[str] = set()
    ended = False
    in_flight = 0.0
    for _, entry in window:
        if entry.get("isSidechain"):
            continue
        at = ts._timestamp(entry)
        message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
        content = message.get("content")
        results = [
            b.get("tool_use_id")
            for b in (content if isinstance(content, list) else [])
            if isinstance(b, dict) and b.get("type") == "tool_result"
        ]
        if at is not None and last_at is not None:
            gap = max((at - last_at).total_seconds(), 0.0)
            if pending:
                owner = use_turn.get(pending[0])
                if owner:
                    turns[owner].tool_s += gap
            elif not ended:
                in_flight += gap
        if at is not None:
            last_at = at
        if entry.get("type") == "assistant":
            ended = message.get("stop_reason") == "end_turn"
        elif entry.get("type") == "user" and not results:
            ended = False
        for use_id in results:
            answered.add(use_id)
            if use_id in pending:
                pending.remove(use_id)
        if entry.get("type") == "assistant" and message.get("id"):
            key = message["id"]
            turn = turns.get(key)
            if turn is None:
                # A new turn: whatever the last one left waiting was answered or dropped.
                pending = []
                turn = turns[key] = Turn(index=len(turns) + 1, message_id=key)
                if current is not None:
                    current.turns.append(turn.index)
            turn.model_s += in_flight
            in_flight = 0.0
            usage = message.get("usage") or {}
            if usage:
                turn.output_tokens = usage.get("output_tokens", 0)
                turn.context_tokens = (
                    usage.get("input_tokens", 0)
                    + usage.get("cache_read_input_tokens", 0)
                    + usage.get("cache_creation_input_tokens", 0)
                )
            for block in message.get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text" and block.get("text", "").strip():
                    turn.texts.append(block["text"])
                    last_text = block["text"]
                elif block.get("type") == "tool_use" and block.get("id") not in use_turn:
                    use_turn[block["id"]] = key
                    turn.uses.append(block)
                    if block["id"] not in answered:
                        pending.append(block["id"])
        elif ts._is_rider(entry):
            text = _rider_text(entry)
            if text:
                current = RiderMessage(
                    index=len(riders),
                    at_s=ts._offset(origin, at),
                    text=text,
                    planner_before=last_text if riders else "",
                )
                riders.append(current)
    ordered = list(turns.values())
    for turn in ordered:
        labelled = [(use, *label_call(use)) for use in turn.uses]
        turn.calls = [
            {
                "tool": use.get("name"),
                "label": lab,
                "step": step,
                "wrote": wrote,
                "summary": ts.classify(use.get("name", ""), use.get("input") or {})[1],
            }
            for use, lab, step, wrote in labelled
        ]
        if labelled:
            found = {lab for _, lab, _, _ in labelled}
            turn.label = next(p for p in PRIORITY if p in found)
            turn.mixed = len(found - {"running commands"}) > 1
            turn.step = next(
                (step for _, lab, step, _ in labelled if lab == turn.label and step != NO_STEP),
                next((step for _, _, step, _ in labelled if step != NO_STEP), NO_STEP),
            )
    _flag(riders)
    return ordered, riders, ts.session_stats(transcript, run_id)


def _flag(riders: list[RiderMessage]) -> None:
    for rider in riders[1:]:
        before = rider.planner_before.lower()
        asked = len(QUESTION.findall(before))
        items = [int(n) for n in ITEM.findall(rider.text)]
        if not asked and not ASSENT.match(rider.text):
            rider.flags.append("unprompted")
        if items and max(items) > max(asked, 1):
            rider.flags.append("more items")
        if any(
            not re.search(rf"\b{re.escape(m.group(1).lower())}\b", before)
            for m in ADDITION.finditer(rider.text)
        ):
            rider.flags.append("addition")


def command_time(all_stats: list) -> dict[str, dict[str, float]]:
    coordinator = all_stats[0]
    out: dict[str, dict[str, float]] = defaultdict(
        lambda: {"calls": 0, "foreground_s": 0.0, "background_s": 0.0}
    )
    # A call sent to the background counts its launch in the foreground, a
    # second or so, and its window in the background.
    for call in coordinator.calls:
        if call.klass.startswith("tool "):
            name = call.klass[5:].replace(" (piped)", "")
            out[name]["calls"] += 1
            out[name]["foreground_s"] += call.seconds
    for task in coordinator.background:
        if task.kind == "command":
            name = (
                task.name[5:].replace(" (piped)", "")
                if task.name.startswith("tool ")
                else task.name
            )
            out[name]["background_s"] += task.seconds or 0.0
    return dict(out)


def summarise(turns: list[Turn]) -> dict[str, dict[str, float]]:
    out = {
        lab: {"turns": 0, "output_tokens": 0, "context_tokens": 0, "model_s": 0.0} for lab in LABELS
    }
    for turn in turns:
        row = out[turn.label]
        row["turns"] += 1
        row["output_tokens"] += turn.output_tokens
        row["context_tokens"] += turn.context_tokens
        row["model_s"] += turn.model_s
    return out


def by_step(turns: list[Turn]) -> dict[str, Counter]:
    out: dict[str, Counter] = defaultdict(Counter)
    for turn in turns:
        out[turn.step][turn.label] += 1
    return dict(out)


def _pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "n/a"


def _label_table(rows: dict[str, dict[str, float]]) -> list[str]:
    total = {
        k: sum(r[k] for r in rows.values())
        for k in ("turns", "output_tokens", "context_tokens", "model_s")
    }
    lines = [
        "| Label | Turns | Output tokens | Context tokens | Model time |",
        "|---|---:|---:|---:|---:|",
    ]
    for lab in LABELS:
        r = rows[lab]
        lines.append(
            f"| {lab} | {r['turns']} ({_pct(r['turns'], total['turns'])}) "
            f"| {r['output_tokens']:,} ({_pct(r['output_tokens'], total['output_tokens'])}) "
            f"| {r['context_tokens'] / 1e6:.2f}M ({_pct(r['context_tokens'], total['context_tokens'])}) "
            f"| {r['model_s'] / 60:.1f} min ({_pct(r['model_s'], total['model_s'])}) |"
        )
    lines.append(
        f"| **total** | {total['turns']} | {total['output_tokens']:,} | "
        f"{total['context_tokens'] / 1e6:.2f}M | {total['model_s'] / 60:.1f} min |"
    )
    return lines


def render(results: list[dict]) -> str:
    out: list[str] = ["# What the planner's turns do", ""]
    combined = {
        lab: {"turns": 0, "output_tokens": 0, "context_tokens": 0, "model_s": 0.0} for lab in LABELS
    }
    steps: dict[str, Counter] = defaultdict(Counter)
    flags: Counter = Counter()
    messages = beyond = 0
    commands: dict[str, dict[str, float]] = defaultdict(
        lambda: {"calls": 0, "foreground_s": 0.0, "background_s": 0.0}
    )
    out += [
        "## Runs",
        "",
        "| Run | Turns | Mixed turns | Rider messages | Beyond the question | Workers: turns, output, model time |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for res in results:
        w = res["workers"]
        out.append(
            f"| `{res['run']}` | {len(res['turns'])} | {sum(t['mixed'] for t in res['turns'])} "
            f"| {len(res['riders']) - 1} | {sum(bool(r['flags']) for r in res['riders'][1:])} "
            f"| {w['agents']} agents, {w['turns']} turns, {w['output_tokens']:,} out, {w['model_s'] / 60:.1f} min |"
        )
        for lab, row in res["labels"].items():
            for k in row:
                combined[lab][k] += row[k]
        for step, counts in res["steps"].items():
            steps[step].update(counts)
        for rider in res["riders"][1:]:
            messages += 1
            beyond += bool(rider["flags"])
            flags.update(rider["flags"])
        for name, row in res["commands"].items():
            for k in row:
                commands[name][k] += row[k]
    out += ["", "## By label, all runs", ""] + _label_table(combined)
    for res in results:
        out += ["", f"### `{res['run']}`", ""] + _label_table(res["labels"])
    out += [
        "",
        "## Turns by step and label, all runs",
        "",
        "| Step | " + " | ".join(LABELS) + " | total |",
        "|---|" + "---:|" * (len(LABELS) + 1),
    ]
    for step in sorted(steps, key=lambda s: (s[0] != "§", s)):
        c = steps[step]
        out.append(
            f"| {step} | "
            + " | ".join(str(c[lab] or "") for lab in LABELS)
            + f" | {sum(c.values())} |"
        )
    out += [
        "",
        "## Rider messages beyond the question",
        "",
        f"{beyond} of {messages} messages after the request carry a flag ({_pct(beyond, messages)}).",
        "",
        "| Flag | Messages |",
        "|---|---:|",
    ]
    for flag in ("unprompted", "more items", "addition"):
        out.append(f"| {flag} | {flags[flag]} |")
    out += [
        "",
        "## Commands' time, all runs",
        "",
        "| Command | Calls | Foreground | Background | Total |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, row in sorted(
        commands.items(), key=lambda kv: -(kv[1]["foreground_s"] + kv[1]["background_s"])
    ):
        total = row["foreground_s"] + row["background_s"]
        out.append(
            f"| {name} | {int(row['calls'])} | {row['foreground_s']:.0f} s | {row['background_s']:.0f} s | {total:.0f} s |"
        )
    return "\n".join(out) + "\n"


def analyse(transcript: Path, run_id: str) -> dict:
    turns, riders, all_stats = read_run(transcript, run_id)
    workers = all_stats[1:]
    return {
        "run": run_id,
        "transcript": str(transcript),
        "labels": summarise(turns),
        "steps": {k: dict(v) for k, v in by_step(turns).items()},
        "turns": [
            {k: v for k, v in asdict(t).items() if k not in ("texts", "uses")} for t in turns
        ],
        "riders": [asdict(r) for r in riders],
        "commands": command_time(all_stats),
        "workers": {
            "agents": len(workers),
            "turns": sum(w.turns for w in workers),
            "output_tokens": sum(w.output_tokens for w in workers),
            "model_s": sum(w.model_s for w in workers),
        },
        "coordinator_model_s": all_stats[0].model_s,
    }


def write_cases(result: dict, directory: Path) -> Path:
    """One line per rider message after the request: what was asked, said, and done next."""
    turns = {t["index"]: t for t in result["turns"]}
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{result['run']}.jsonl"
    with path.open("w", encoding="utf-8") as handle:
        for rider in result["riders"][1:]:
            calls = [{**call, "turn": t} for t in rider["turns"] for call in turns[t]["calls"]]
            case = {
                "run": result["run"],
                "transcript": result["transcript"],
                "message": rider["index"],
                "at_s": rider["at_s"],
                "planner_before": rider["planner_before"],
                "rider": rider["text"],
                "flags": rider["flags"],
                "turn_labels": dict(Counter(turns[t]["label"] for t in rider["turns"])),
                "calls": calls,
                "documents_written": sorted({c["wrote"] for c in calls if c["wrote"]}),
            }
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pairs", nargs="+", metavar="SESSION.jsonl:RUN_ID")
    parser.add_argument("--cases", type=Path, help="write each run's rider-message cases here")
    parser.add_argument("--json", action="store_true", help="the results as JSON instead of tables")
    args = parser.parse_args(argv)
    results = []
    for pair in args.pairs:
        session, _, run_id = pair.rpartition(":")
        if not session or not run_id:
            parser.error(f"expected SESSION.jsonl:RUN_ID, got {pair!r}")
        result = analyse(Path(session).expanduser(), run_id)
        if not result["turns"]:
            print(f"no turns for {run_id} in {session}", file=sys.stderr)
            return 1
        results.append(result)
        if args.cases:
            write_cases(result, args.cases)
    print(json.dumps(results, ensure_ascii=False, indent=1) if args.json else render(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
