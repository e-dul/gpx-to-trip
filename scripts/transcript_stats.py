"""What a planning session read and spent, from the harness transcript.

    uv run python scripts/transcript_stats.py SESSION.jsonl [--run RUN_ID] [--json] [--top N]

A development script for this harness (Claude Code), not a package command,
and the counterpart of `scripts/run_stats.py`. A run records the tool calls,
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

`--run RUN_ID` keeps the coordinator's calls from the first that names the run
to the last, so that development work in the same session is left out.
Transcripts are private and expire; a figure a decision rests on is copied
into the slice file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

TOKENS_PER_BYTE = 0.25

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


@dataclass
class AgentStats:
    name: str
    turns: int = 0
    first_context_tokens: int | None = None
    peak_context_tokens: int = 0
    output_tokens: int = 0
    calls: list[Call] = field(default_factory=list)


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


def agent_stats(transcript: Path, name: str, run_id: str | None = None) -> AgentStats:
    """Spend and tool results for one agent's transcript."""
    stats = AgentStats(name=name)
    usage_by_message: dict[str, dict] = {}
    uses: dict[str, dict] = {}
    seen: set[str] = set()
    for line in transcript.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        message = entry.get("message")
        if not isinstance(message, dict):
            continue
        if message.get("usage"):
            usage_by_message[message.get("id") or str(len(usage_by_message))] = message["usage"]
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                uses[block.get("id", "")] = block
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in uses:
                # A worker's transcript can carry a result twice; it entered
                # the context once.
                if block["tool_use_id"] in seen:
                    continue
                seen.add(block["tool_use_id"])
                use = uses[block["tool_use_id"]]
                klass, summary, paths = classify(use.get("name", ""), use.get("input") or {})
                stats.calls.append(
                    Call(
                        tool=use.get("name", ""),
                        klass=klass,
                        result_bytes=_result_bytes(block.get("content")),
                        summary=summary,
                        paths=[_relative(p) for p in paths],
                    )
                )
    for usage in usage_by_message.values():
        context = (
            usage.get("input_tokens", 0)
            + usage.get("cache_read_input_tokens", 0)
            + usage.get("cache_creation_input_tokens", 0)
        )
        if stats.first_context_tokens is None:
            stats.first_context_tokens = context
        stats.peak_context_tokens = max(stats.peak_context_tokens, context)
        stats.output_tokens += usage.get("output_tokens", 0)
        stats.turns += 1
    if run_id:
        named = [i for i, call in enumerate(stats.calls) if run_id in call.summary]
        stats.calls = stats.calls[named[0] : named[-1] + 1] if named else []
    return stats


def session_stats(transcript: Path, run_id: str | None = None) -> list[AgentStats]:
    """The coordinator's stats, then each worker's from `<session>/subagents/`."""
    all_stats = [agent_stats(transcript, "coordinator", run_id)]
    subagents = transcript.with_suffix("") / "subagents"
    for path in sorted(subagents.glob("agent-*.jsonl")) if subagents.is_dir() else []:
        meta_path = path.with_suffix(".meta.json")
        name = path.stem
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            name = f"{meta.get('agentType', 'agent')} ({path.stem})"
        all_stats.append(agent_stats(path, name))
    return all_stats


def _kb(size: int) -> str:
    return f"{size / 1024:.1f}"


def by_class(stats: AgentStats) -> list[tuple[str, int, int]]:
    """(class, calls, bytes), largest first."""
    totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for call in stats.calls:
        totals[call.klass][0] += 1
        totals[call.klass][1] += call.result_bytes
    return sorted(((k, c, b) for k, (c, b) in totals.items()), key=lambda row: -row[2])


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
            f"{len(stats.calls)} calls.\n"
        )
        out.append("| Class | Calls | KB |\n|---|---|---|")
        out.extend(f"| {k} | {c} | {_kb(b)} |" for k, c, b in by_class(stats))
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
                **{k: v for k, v in asdict(stats).items() if k != "calls"},
                "by_class": [{"class": k, "calls": c, "bytes": b} for k, c, b in by_class(stats)],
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
