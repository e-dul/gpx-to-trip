"""What a planning session read and spent, from the harness transcript.

    uv run python scripts/measure/transcript_stats.py SESSION.jsonl [--run RUN_ID] [--json] [--top N]

A development script for this harness (Claude Code), not a package command,
and the counterpart of `scripts/measure/run_stats.py`. A run records the tool calls,
but not what the coordinator or a worker actually put into its context: the
coordinator reads files through the shell as often as through a read tool, and
pipes a response through `jq` before it sees it. The transcript holds both
sides of every call, and each model turn's token usage.

A session's transcript is `~/.claude/projects/<project>/<session-id>.jsonl`;
its workers are `<session-id>/subagents/agent-*.jsonl`, each with a
`.meta.json` naming its agent type, and are read with it. Per agent it prints:

- **Spend.** Model turns (API calls, counted once per message id), the context
  at the first and the largest turn (input + cache read + cache write), and the
  output tokens.
- **Results by class.** Every tool result's bytes, by what the call was: a
  package command (`tool <command>`, marked piped where its output went
  through a pipe), a read of a run file, of a runtime document (the procedure,
  the skill, a worker's contract), of code, of a development document, a web
  call, or other. Bytes / 4 is a rough token figure.
- **Largest results**, and the **files read** with how many times and the
  bytes returned.

- **First call.** The context of the first turn split by source: the
  development instructions (`CLAUDE.md`, as the harness rendered it), the
  skill (`SKILL.md`; for a worker, its definition in `.claude/agents/`), the
  message that started it (the rider's, or the worker's brief line), and the
  harness: system prompt, tools and listings, the rest of the measured total.
  Then each call of turns 1 to 3 that read a runtime document, with the paths
  it named and its result's bytes, and the context at turn 4: what every run loads before its work.

`--run RUN_ID` keeps the run's own span, turns and tokens as well as tool
results: from the rider message that starts it (the last at or before the
first record naming the run, as `scripts/runtime/export_dialogue.py` reads it) to the
turn calling its first `close-run`, or its last call naming it where it was
not closed, with that call's result: the reply after it, like what follows, is
not counted. Only the workers whose transcript names it are kept. Development work in the same session, before or after, is left out.

The sources other than the harness are measured in bytes, their tokens as
bytes / 4; the harness's tokens are the measured total less those, so the
split always adds up to the first turn's context. Transcripts are private and
expire; a figure a decision rests on is copied into the slice file.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOKENS_PER_BYTE = 0.25
FIRST_CALLS = 3
SKILL_TEXT = "Base directory for this skill:"
CLOSE = re.compile(r"\bgpx-to-trip\s+close-run\b")


def _script(path: str):
    """Another script, by its path under `scripts/` without `.py`."""
    name = path.rsplit("/", 1)[-1]
    file = Path(__file__).resolve().parents[1] / f"{path}.py"
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return sys.modules[name]


# One reading of who wrote a message, the dialogue export's (D-97).
export_dialogue = _script("runtime/export_dialogue")

# Command text or path patterns to classes, in order: the first match wins.
PATH_CLASSES: tuple[tuple[str, str], ...] = (
    (r"(^|[\s/'\"])runs/", "read: run file"),
    (r"\.claude/|docs/trip-planning/", "read: runtime document"),
    (r"(^|[\s/'\"])(src|tests|scripts)/", "read: code"),
    (r"(^|[\s/'\"])docs/|[A-Z]+\.md\b", "read: development document"),
)
TOOL_COMMAND = re.compile(r"\bgpx-to-trip\s+([a-z][a-z-]*)")
PATH_TOKEN = re.compile(r"(?:[\w.~-]*/)+[\w.-]+\.(?:json|jsonl|md|py|gpx|txt|overpassql)")


@dataclass
class Call:
    tool: str
    klass: str
    result_bytes: int
    summary: str
    paths: list[str]
    turn: int | None = None
    seconds: float = 0.0
    use_id: str = ""


@dataclass
class FirstCall:
    """The first turn's context by source, and what turns 1 to 3 read."""

    context_tokens: int
    # source -> {"bytes", "tokens"}; bytes None where not measured.
    sources: dict[str, dict[str, int | None]]
    # Each call of turns 1 to FIRST_CALLS that read a runtime document: its
    # turn, the paths it named and its result's bytes.
    read: list[dict[str, object]]
    context_after: int | None


@dataclass
class AgentStats:
    name: str
    turns: int = 0
    first_context_tokens: int | None = None
    peak_context_tokens: int = 0
    output_tokens: int = 0
    input_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    # Wall time in the span, split: model + tool + idle = elapsed.
    elapsed_s: float = 0.0
    model_s: float = 0.0
    tool_s: float = 0.0
    idle_s: float = 0.0
    calls: list[Call] = field(default_factory=list)
    first_call: FirstCall | None = None
    # Each turn's output tokens, in turn order.
    outputs: list[int] = field(default_factory=list)
    # The first user message's text: a worker's brief line, the rider's words.
    prompt: str | None = None


def classify(tool: str, tool_input: dict) -> tuple[str, str, list[str]]:
    """The class of one call, a one-line summary, and the paths it names."""
    if tool == "Bash":
        command = str(tool_input.get("command", ""))
        summary = " ".join(command.split())[:160]
        paths = PATH_TOKEN.findall(command)
        match = TOOL_COMMAND.search(command)
        if match:
            piped = "|" in command.split(match.group(0), 1)[1]
            return f"tool {match.group(1)}" + (" (piped)" if piped else ""), summary, []
        text = command
    elif tool in ("Read", "Write", "Edit"):
        text = str(tool_input.get("file_path", ""))
        summary, paths = f"{tool} {text}", [text]
        if tool != "Read":
            return tool.lower(), summary, []
    elif tool in ("WebFetch", "WebSearch"):
        return "web", f"{tool} {tool_input.get('url') or tool_input.get('query', '')}"[:160], []
    else:
        return tool, tool, []
    for pattern, klass in PATH_CLASSES:
        if re.search(pattern, text):
            return klass, summary, paths
    return "other", summary, paths


def _result_bytes(content: object) -> int:
    if isinstance(content, str):
        return len(content.encode("utf-8"))
    if isinstance(content, list):
        return sum(
            len(str(block.get("text", "")).encode("utf-8"))
            if isinstance(block, dict)
            else len(str(block).encode("utf-8"))
            for block in content
        )
    return len(json.dumps(content, ensure_ascii=False).encode("utf-8"))


def _relative(path: str) -> str:
    for marker in ("/runs/", "/docs/", "/src/", "/tests/", "/scripts/", "/.claude/"):
        if marker in path:
            return marker[1:] + path.split(marker, 1)[1]
    return path


def _entries(transcript: Path) -> list[tuple[str, dict]]:
    """Each record with its line, the main chain's or a worker's own."""
    out = []
    for line in transcript.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            out.append((line, entry))
    return out


def _uses(entry: dict) -> list[dict]:
    message = entry.get("message")
    if entry.get("type") != "assistant" or not isinstance(message, dict):
        return []
    content = message.get("content")
    return [b for b in content or [] if isinstance(b, dict) and b.get("type") == "tool_use"]


def _is_rider(entry: dict) -> bool:
    if entry.get("type") not in ("user", "attachment") or entry.get("isSidechain"):
        return False
    return bool(export_dialogue._rider_texts(entry))


def run_window(entries: list[tuple[str, dict]], run_id: str) -> tuple[int, int]:
    """The run's records as ``entries[start:end]``; empty where none names it."""
    named = export_dialogue._names(run_id)
    first = next((i for i, (line, _) in enumerate(entries) if named.search(line)), None)
    if first is None:
        return 0, 0
    start = next((i for i in range(first, -1, -1) if _is_rider(entries[i][1])), first)
    calls = [
        (i, json.dumps(use.get("input") or {}))
        for i in range(first, len(entries))
        for use in _uses(entries[i][1])
    ]
    closes = [i for i, text in calls if CLOSE.search(text) and named.search(text)]
    naming = [i for i, text in calls if named.search(text)]
    last = closes[0] if closes else (naming[-1] if naming else first)
    # Up to the next turn: the call's own result is the run's, the reply after it is not.
    turn = (entries[last][1].get("message") or {}).get("id")
    end = next(
        (
            i
            for i in range(last + 1, len(entries))
            if _is_rider(entries[i][1]) or _next_turn(entries[i][1], turn)
        ),
        None,
    )
    return start, len(entries) if end is None else end


def _next_turn(entry: dict, turn: str | None) -> bool:
    message = entry.get("message")
    return (
        entry.get("type") == "assistant"
        and isinstance(message, dict)
        and bool(message.get("usage"))
        and message.get("id") != turn
    )


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def _tokens(size: int | None) -> int | None:
    return None if size is None else round(size * TOKENS_PER_BYTE)


def _definition_bytes(entries: list[tuple[str, dict]], agent_type: str | None) -> int | None:
    """A worker's definition as its system prompt carries it; None where not found."""
    path = REPO / ".claude" / "agents" / f"{agent_type}.md"
    if not agent_type or not path.is_file():
        return None
    body = path.read_text(encoding="utf-8").split("---", 2)[-1].strip()[:200]
    for _, entry in entries:
        if entry.get("type") != "api-request-shape":
            continue
        for block in (entry.get("shape") or {}).get("system") or []:
            text = str(block.get("text", "")) if isinstance(block, dict) else ""
            if body and body in text:
                return _bytes(text)
    return None


def _first_call(
    before: list[tuple[str, dict]],
    contexts: list[int],
    calls: list[Call],
    agent_type: str | None,
) -> FirstCall | None:
    """What the first turn's context holds, from the records before it."""
    if not contexts:
        return None
    instructions = 0
    message: int | None = None
    skills: set[str] = set()
    for _, entry in before:
        attachment = entry.get("attachment") or {}
        if entry.get("type") == "attachment" and attachment.get("type") == "instructions":
            rendered = entry.get("rendered") or []
            texts = [str(r.get("content", "")) for r in rendered if isinstance(r, dict)]
            if not texts:
                texts = [str(f.get("content", "")) for f in attachment.get("files") or []]
            instructions += sum(_bytes(t) for t in texts)
        if entry.get("type") != "user":
            continue
        content = (entry.get("message") or {}).get("content")
        blocks = [content] if isinstance(content, str) else export_dialogue._blocks(content)
        skills.update(b for b in blocks if b.startswith(SKILL_TEXT))
    if agent_type is None:
        start = next((e for _, e in before if _is_rider(e)), None)
        message = sum(_bytes(t) for t in export_dialogue._rider_texts(start)) if start else None
        skill: int | None = sum(_bytes(t) for t in skills)
    else:
        prompt = next(
            (
                e["message"]["content"]
                for _, e in before
                if e.get("type") == "user"
                and isinstance((e.get("message") or {}).get("content"), str)
            ),
            "",
        )
        message = _bytes(prompt)
        skill = _definition_bytes(before, agent_type)
    sources: dict[str, dict[str, int | None]] = {
        "development instructions": {"bytes": instructions, "tokens": _tokens(instructions)},
        "skill": {"bytes": skill, "tokens": _tokens(skill)},
        "message": {"bytes": message, "tokens": _tokens(message)},
    }
    measured = sum(source["tokens"] or 0 for source in sources.values())
    sources = {"harness": {"bytes": None, "tokens": contexts[0] - measured}, **sources}
    # Per call, since one shell call can read several files into one result.
    read = [
        {"turn": call.turn, "paths": list(dict.fromkeys(call.paths)), "bytes": call.result_bytes}
        for call in calls
        if call.turn is not None
        and call.turn <= FIRST_CALLS
        and call.klass == "read: runtime document"
    ]
    return FirstCall(
        context_tokens=contexts[0],
        sources=sources,
        read=read,
        context_after=contexts[FIRST_CALLS] if len(contexts) > FIRST_CALLS else None,
    )


def agent_stats(
    transcript: Path,
    name: str,
    run_id: str | None = None,
    agent_type: str | None = None,
) -> AgentStats:
    """Spend and tool results for one agent's transcript, within the run where named.

    ``agent_type`` names a worker, whose first call holds its definition; the
    coordinator has none.
    """
    stats = AgentStats(name=name)
    entries = _entries(transcript)
    start, end = run_window(entries, run_id) if run_id else (0, len(entries))
    turn_of: dict[str, int] = {}
    # One API call can log several records; the last one's usage is its own.
    usage_of: dict[str, dict] = {}
    uses: dict[str, tuple[dict, int | None]] = {}
    seen: set[str] = set()
    first_turn_at: int | None = None
    for index in range(start, end):
        entry = entries[index][1]
        message = entry.get("message")
        if not isinstance(message, dict):
            continue
        usage = message.get("usage")
        message_id = message.get("id")
        if usage and entry.get("type") == "assistant":
            key = message_id or f"#{index}"
            turn_of.setdefault(key, len(turn_of) + 1)
            usage_of[key] = usage
            if first_turn_at is None:
                first_turn_at = index
        for use in _uses(entry):
            # A record logged again carries the same call; the first is kept.
            uses.setdefault(use.get("id", ""), (use, turn_of.get(message_id or "")))
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            use_id = block.get("tool_use_id")
            # A worker's transcript can carry a result twice; it entered
            # the context once.
            if use_id not in uses or use_id in seen:
                continue
            seen.add(use_id)
            use, turn = uses[use_id]
            klass, summary, paths = classify(use.get("name", ""), use.get("input") or {})
            stats.calls.append(
                Call(
                    tool=use.get("name", ""),
                    klass=klass,
                    result_bytes=_result_bytes(block.get("content")),
                    summary=summary,
                    paths=[_relative(p) for p in paths],
                    turn=turn,
                    use_id=use_id,
                )
            )
    contexts = [
        u.get("input_tokens", 0)
        + u.get("cache_read_input_tokens", 0)
        + u.get("cache_creation_input_tokens", 0)
        for u in usage_of.values()
    ]
    stats.outputs = [u.get("output_tokens", 0) for u in usage_of.values()]
    stats.prompt = next(
        (
            e["message"]["content"]
            for _, e in entries[start:end]
            if e.get("type") == "user" and isinstance((e.get("message") or {}).get("content"), str)
        ),
        None,
    )
    for u in usage_of.values():
        stats.input_tokens += u.get("input_tokens", 0)
        stats.cache_read_tokens += u.get("cache_read_input_tokens", 0)
        stats.cache_write_tokens += u.get("cache_creation_input_tokens", 0)
        stats.output_tokens += u.get("output_tokens", 0)
    stats.turns = len(contexts)
    stats.first_context_tokens = contexts[0] if contexts else None
    stats.peak_context_tokens = max(contexts, default=0)
    _timed(stats, entries[start:end])
    before = entries[start : first_turn_at if first_turn_at is not None else start]
    stats.first_call = _first_call(before, contexts, stats.calls, agent_type)
    return stats


def _started(transcript: Path) -> str:
    """When a worker's transcript begins, so that workers are listed in launch order."""
    for _, entry in _entries(transcript):
        if entry.get("timestamp"):
            return str(entry["timestamp"])
    return ""


def _instant(value: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def _timed(stats: AgentStats, entries: list[tuple[str, dict]]) -> None:
    """Split the wall time between consecutive timestamped records.

    A gap while a call awaits its result is tool time, the earliest waiting
    call's: calls of one turn are taken to run in order, so each gets the time
    from the previous result to its own. In an interactive session that time
    holds the wait for the rider's approval, and a call sent to the background
    counts only until it returns. A gap after a turn that ended (`end_turn`)
    and before the next user record that is no tool result (the rider's
    message, a worker's hand-back, a notification) is idle. Every other gap is
    model time: a request in flight.
    """
    pending: list[str] = []
    ended = False
    answered: set[str] = set()
    seconds: dict[str, float] = {}
    last: datetime | None = None
    turn: str | None = None
    for _, entry in entries:
        at = _instant(entry.get("timestamp")) if entry.get("timestamp") else None
        if at is None:
            continue
        message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
        content = message.get("content")
        results = [
            b.get("tool_use_id")
            for b in content or []
            if isinstance(content, list) and isinstance(b, dict) and b.get("type") == "tool_result"
        ]
        if last is not None:
            gap = max((at - last).total_seconds(), 0.0)
            if pending:
                seconds[pending[0]] = seconds.get(pending[0], 0.0) + gap
                stats.tool_s += gap
            elif ended:
                stats.idle_s += gap
            else:
                stats.model_s += gap
        last = at
        if entry.get("type") == "assistant":
            ended = message.get("stop_reason") == "end_turn"
        elif entry.get("type") == "user" and not results:
            ended = False
        if entry.get("type") == "assistant" and message.get("usage"):
            if message.get("id") != turn:
                # A new turn: whatever the last one left waiting was answered or dropped.
                pending = []
            turn = message.get("id")
        for use in _uses(entry):
            use_id = use.get("id", "")
            if use_id not in answered and use_id not in pending:
                pending.append(use_id)
        for use_id in results:
            answered.add(use_id)
            if use_id in pending:
                pending.remove(use_id)
    stats.elapsed_s = stats.model_s + stats.tool_s + stats.idle_s
    for call in stats.calls:
        call.seconds = seconds.get(call.use_id, 0.0)


def session_stats(transcript: Path, run_id: str | None = None) -> list[AgentStats]:
    """The coordinator's stats, then each worker's from `<session>/subagents/`.

    With ``run_id``, a worker whose transcript never names the run is left out.
    """
    all_stats = [agent_stats(transcript, "coordinator", run_id)]
    subagents = transcript.with_suffix("") / "subagents"
    workers = sorted(subagents.glob("agent-*.jsonl")) if subagents.is_dir() else []
    for path in sorted(workers, key=_started):
        if run_id and not export_dialogue._names(run_id).search(path.read_text(encoding="utf-8")):
            continue
        meta_path = path.with_suffix(".meta.json")
        name, agent_type = path.stem, None
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            agent_type = meta.get("agentType")
            name = f"{agent_type or 'agent'} ({path.stem})"
        all_stats.append(agent_stats(path, name, agent_type=agent_type or "agent"))
    return all_stats


def _min(seconds: float) -> str:
    return f"{int(seconds // 60)} min {seconds % 60:.0f} s"


def _kb(size: int) -> str:
    return f"{size / 1024:.1f}"


def by_class(stats: AgentStats) -> list[tuple[str, int, int]]:
    """(class, calls, bytes), largest first."""
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for call in stats.calls:
        totals[call.klass][0] += 1
        totals[call.klass][1] += call.result_bytes
    return sorted(((k, c, b) for k, (c, b) in totals.items()), key=lambda row: -row[2])


def seconds_by_class(stats: AgentStats) -> dict[str, float]:
    """Tool time per class, longest first."""
    totals: dict[str, float] = defaultdict(float)
    for call in stats.calls:
        totals[call.klass] += call.seconds
    return dict(sorted(totals.items(), key=lambda row: -row[1]))


def files_read(stats: AgentStats) -> list[tuple[str, int, int]]:
    """(path, reads, bytes returned by those calls), largest first."""
    counts: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    for call in stats.calls:
        if not call.klass.startswith("read:") and call.klass != "other":
            continue
        for path in dict.fromkeys(call.paths):
            counts[path] += 1
            sizes[path] += call.result_bytes // max(len(set(call.paths)), 1)
    return sorted(((p, counts[p], sizes[p]) for p in counts), key=lambda row: -row[2])


def render_markdown(all_stats: list[AgentStats], top: int) -> str:
    out: list[str] = []
    for stats in all_stats:
        total = sum(call.result_bytes for call in stats.calls)
        out.append(f"## {stats.name}\n")
        out.append(
            f"{stats.turns} turns; context {stats.first_context_tokens or 0:,} tokens at the "
            f"first, {stats.peak_context_tokens:,} at the largest; "
            f"{stats.output_tokens:,} output tokens. Tool results "
            f"{_kb(total)} KB (≈{int(total * TOKENS_PER_BYTE):,} tokens) over "
            f"{len(stats.calls)} calls. Summed over the turns: {stats.input_tokens:,} input, "
            f"{stats.cache_read_tokens:,} cache read, {stats.cache_write_tokens:,} cache write.\n"
        )
        out.append(
            f"Wall time {_min(stats.elapsed_s)}: model {_min(stats.model_s)}, tools and approvals "
            f"{_min(stats.tool_s)}, idle {_min(stats.idle_s)} (waiting on the rider or a "
            "worker).\n"
        )
        first = stats.first_call
        if first is not None:
            out.append(
                f"**First call**: {first.context_tokens:,} tokens\n\n"
                "| Source | KB | ≈ tokens |\n|---|---|---|"
            )
            for source, size in first.sources.items():
                kb = "—" if size["bytes"] is None else _kb(size["bytes"])
                tokens = "unknown" if size["tokens"] is None else f"{size['tokens']:,}"
                note = " (the rest)" if source == "harness" else ""
                out.append(f"| {source}{note} | {kb} | {tokens} |")
            read = (
                "; ".join(f"{' '.join(r['paths'])} {_kb(r['bytes'])} KB" for r in first.read)
                or "none"
            )
            after = "—" if first.context_after is None else f"{first.context_after:,}"
            out.append(
                f"\nRuntime documents read by turns 1–{FIRST_CALLS}: {read}. "
                f"Context at turn {FIRST_CALLS + 1}: {after} tokens.\n"
            )
        timed = seconds_by_class(stats)
        out.append("| Class | Calls | KB | Seconds |\n|---|---|---|---|")
        out.extend(
            f"| {k} | {c} | {_kb(b)} | {timed.get(k, 0.0):.1f} |" for k, c, b in by_class(stats)
        )
        out.append("\n**Slowest calls**\n\n| Seconds | Class | Call |\n|---|---|---|")
        for call in sorted(stats.calls, key=lambda c: -c.seconds)[:top]:
            text = call.summary.replace("|", "\\|")
            out.append(f"| {call.seconds:.1f} | {call.klass} | `{text}` |")
        out.append("\n**Largest results**\n\n| KB | Class | Call |\n|---|---|---|")
        for call in sorted(stats.calls, key=lambda c: -c.result_bytes)[:top]:
            text = call.summary.replace("|", "\\|")
            out.append(f"| {_kb(call.result_bytes)} | {call.klass} | `{text}` |")
        rows = files_read(stats)[:top]
        if rows:
            out.append("\n**Files read**\n\n| Path | Reads | KB |\n|---|---|---|")
            out.extend(f"| {p} | {n} | {_kb(b)} |" for p, n, b in rows)
        out.append("")
    return "\n".join(out)


def to_json(all_stats: list[AgentStats]) -> str:
    return json.dumps(
        [
            {
                **{
                    k: v
                    for k, v in asdict(stats).items()
                    if k not in ("calls", "prompt", "outputs")
                },
                "by_class": [
                    {"class": k, "calls": c, "bytes": b, "seconds": seconds_by_class(stats).get(k)}
                    for k, c, b in by_class(stats)
                ],
                "files_read": [
                    {"path": p, "reads": n, "bytes": b} for p, n, b in files_read(stats)
                ],
                "calls": [asdict(call) for call in stats.calls],
            }
            for stats in all_stats
        ],
        indent=2,
        ensure_ascii=False,
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("transcript", type=Path, help="The session's .jsonl transcript.")
    parser.add_argument("--run", help="Keep the coordinator's calls that span this run id.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    parser.add_argument("--top", type=int, default=15, help="Rows in the largest-result lists.")
    args = parser.parse_args(argv)
    if not args.transcript.is_file():
        print(f"not a transcript: {args.transcript}", file=sys.stderr)
        return 2
    all_stats = session_stats(args.transcript, args.run)
    print(to_json(all_stats) if args.json else render_markdown(all_stats, args.top))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
