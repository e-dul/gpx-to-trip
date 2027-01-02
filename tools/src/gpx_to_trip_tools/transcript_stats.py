"""What a planning session read and spent, from the harness transcript.

    uv run python scripts/measure/transcript_stats.py SESSION.jsonl [--run RUN_ID] [--calls] [--json] [--top N]
    uv run python scripts/measure/transcript_stats.py SESSION.jsonl [--run RUN_ID] --turn N [--agent NAME]
    uv run python scripts/measure/transcript_stats.py SESSION.jsonl [--run RUN_ID] --errors|--reads|--scripts [--json]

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

- **The rider's timeline**, the coordinator's only, beside its clock. The
  clock above splits the coordinator's own wall time and cannot say what the
  rider waited for: background work is off it, and idle mixes the rider
  thinking with the rider waiting. So, per rider message, the seconds to the
  reply's first text and to its turn's end, with the calls in between by
  class. And per background task (a command sent to or moved to the
  background, or a worker) its window from launch to its return: a
  notification, a worker's hand-back, or a `TaskStop`. Within the window,
  *rider* is the coordinator's ended turns answered by the rider, and
  *blocked* those answered by this task's own return: the rider sent nothing
  while it was out, a narrow proxy for having waited on it. It can still hold
  a rider thinking who had not yet replied. *Other* is ended turns answered
  by another task's return, and *working* the rest of the window, the
  coordinator's own model and tool time. Times are seconds from the span's
  first record, so the record holds no clock time and no rider's words.
- **The waits**, one line under the replies: the median of the replies' ends
  and how many were over a minute, over the messages sent after the first
  proposal was put to the rider. That proposal is a wait of its own: seconds
  from the request to the end of the turn that put it, the first to end after
  `propose-stages` or `apply-change` returned, and how much of them the planner
  waited for the rider. A message with no ended turn after it in the span has no wait and is
  not counted.

- **Context summarised**, where the harness replaced an agent's conversation
  by a summary (`compact_boundary`): when, after which turn, the tokens before
  and after, the seconds it took, and of the failed calls how many came after
  it and before the next summary, with their turns. What a summary drops shows
  first as calls that no longer work.

`--turn N` prints instead one agent's turn N and the turn before it (the
coordinator's, or `--agent`'s, named as the report names it): each turn's
text, its calls whole and the first line of each result. A failed call's turn
is in the *Failed calls* table, and each failed call is shown whole below it.

`--calls` prints instead every call of the span in the order they started, the
workers' among the coordinator's: seconds from the span's first record, the
call's own seconds, the agent, the class, the result's bytes, whether it was
refused or failed, and the summary. With `--json`, the same rows as a list.

`--errors` prints instead every failed call of the span, the workers'
included, in start order: the agent, its turn, the class, the error's codes,
whether a call of the same class followed, the whole message (each
error-severity issue's `code: message`, else the harness's text) and the call
as sent. A review's table of errors is built from it.

`--reads` prints instead each JSON file a shell call read, `python`,
`jq` or `cat` alike, classed by where the transcript shows the file came
from: a *saved response*, a path a command's stdout was redirected to (`>
$TMPDIR/x.json`); the agent's *own*, a path written by a `Write` or `Edit`
call, a shell redirect other than a command's, or `open(path, 'w')`; a
*run document*, any other path under `runs/`; else *other*. A path is
matched as written after `$VAR`, `os.environ['TMPDIR']` and Python's `R +
'x.json'` are expanded from the call itself; a command's own arguments are
not reads, and a file the call opens for writing, by a literal or a variable
set to one, is the agent's edit of its own file, not a read.

`--scripts` prints instead each shell call that ran Python or `jq`, once a
call, with one use, the first that fits: *a script of the repository*; *writes
a draft*, a file of the agent's own; *cuts a response down*, a command's
output piped to it or saved before; *reads a run document*; *other*. The
counts come first. Files are told apart as `--reads` does, and a script the
agent saved with `Write` and then ran is read by its own text.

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
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

# One reading of who wrote a message, the dialogue export's (D-97).
from gpx_to_trip_tools import export_dialogue
from gpx_to_trip_tools.paths import REPO

TOKENS_PER_BYTE = 0.25
FIRST_CALLS = 3
LONG_WAIT_S = 60.0
# The calls that return a proposal.
PROPOSING = ("tool propose-stages", "tool apply-change")
SKILL_TEXT = "Base directory for this skill:"
CLOSE = re.compile(r"\bgpx-to-trip\s+close-run\b")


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
    # Refused by a PreToolUse hook (a worker's path hook): the call never ran.
    refused: bool = False
    # Why the call failed, or None: the harness's error, or a command's
    # error-severity issue codes (field_unknown and the refusals included).
    error: str | None = None
    # Seconds from the coordinator's first record to the call; None where
    # either record has no timestamp.
    start_s: float | None = None
    # The call as sent, whole: a command's text, else its input as JSON. The
    # summary cuts it at 160 characters, which once hid where a call reached.
    whole: str = ""
    # Why the call failed, whole: each error issue's ``code: message``, else
    # the harness's text; None where it did not fail.
    message: str | None = None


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
class Summary:
    """One time the harness replaced the conversation by a summary of it.

    ``after_turn`` is the last turn before it, 0 where the span holds none.
    ``failed_turns`` is the turn of each failed call after it and before the
    next summary. A figure the record lacks is None.
    """

    at_s: float | None
    after_turn: int
    tokens_before: int | None
    tokens_after: int | None
    seconds: float | None
    failed_turns: list[int] = field(default_factory=list)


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
    # Each turn's context (input, cache read and cache write), in turn order.
    contexts: list[int] = field(default_factory=list)
    # Each turn's model seconds, in turn order: the gaps `_timed` counts as model time.
    turn_model_s: list[float] = field(default_factory=list)
    # The first user message's text: a worker's brief line, the rider's words.
    prompt: str | None = None
    # The rider's timeline: the coordinator's only, empty for a worker.
    replies: list[Reply] = field(default_factory=list)
    background: list[BackgroundTask] = field(default_factory=list)
    waits: Waits | None = None
    summaries: list[Summary] = field(default_factory=list)
    # The models and effort levels its calls carried, each once, in order of
    # first use: one each unless the setting changed inside the span.
    models: list[str] = field(default_factory=list)
    efforts: list[str] = field(default_factory=list)
    # The instant the calls' `start_s` counts from: the coordinator's first record.
    origin: datetime | None = None


@dataclass
class Reply:
    """What the rider waited for after one message: the coordinator's reply.

    ``first_text_s`` and ``end_s`` count from the message. ``end_s`` is the
    first ended turn after it, None where the span ends first. ``calls`` is
    the seconds per call class in between, a launch marked ``(background)``,
    since its own seconds are the launch's alone.
    """

    at_s: float
    first_text_s: float | None
    end_s: float | None
    calls: dict[str, float]


@dataclass
class Waits:
    """The replies summed up: ``answers`` of them, with the first proposal apart.

    ``first_proposal_s`` is None where the span holds none, and then every
    reply but the request's is an answer. ``rider_s`` is the part of it in
    which the planner's turn had ended and the rider's next message was awaited.
    """

    answers: int
    median_s: float | None
    over_a_minute: int
    first_proposal_s: float | None
    rider_s: float | None


@dataclass
class BackgroundTask:
    """One piece of work off the coordinator's clock, from launch to return.

    ``name`` is a worker's agent type, or a command's call class.
    ``outcome`` is ``returned``, ``stopped`` (a ``TaskStop``) or ``open``
    (the span ends first, ``seconds`` then None). ``moved_after_s`` is set
    where a command ran in the foreground until the Bash tool's limit moved
    it: a hang, whose window starts at the call. ``rider_s``, ``blocked_s``,
    ``other_s`` and ``working_s`` split the window (the module's docstring).
    """

    name: str
    kind: str
    launched_s: float
    seconds: float | None
    outcome: str
    moved_after_s: float | None = None
    rider_s: float = 0.0
    blocked_s: float = 0.0
    other_s: float = 0.0
    working_s: float = 0.0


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


# How the harness words a result a PreToolUse hook refused: «PreToolUse:Read hook error: …».
HOOK_REFUSAL = re.compile(r"^PreToolUse:\w+ hook error:")


def _refused(block: dict) -> bool:
    """A tool result the call's PreToolUse hook refused, by the harness's wording."""
    if not block.get("is_error"):
        return False
    content = block.get("content")
    if isinstance(content, list):
        content = " ".join(str(b.get("text", "")) for b in content if isinstance(b, dict))
    return bool(HOOK_REFUSAL.match(str(content or "")))


# An issue of error severity in a command's envelope, its code first.
ERROR_ISSUE = re.compile(r'"code":\s*"([a-z_]+)",\s*"severity":\s*"error"')
# The same with its message, a JSON string, as the envelope orders an issue's keys.
ERROR_MESSAGE = re.compile(
    r'"code":\s*"([a-z_]+)",\s*"severity":\s*"error",\s*"message":\s*("(?:[^"\\]|\\.)*")'
)


def _text(content: object) -> str:
    if isinstance(content, list):
        return " ".join(str(b.get("text", "")) for b in content if isinstance(b, dict))
    return str(content or "")


def _error(block: dict) -> str | None:
    """Why a call failed: a command's error codes, else the harness's first line.

    A command that refused prints its envelope, with ``status`` error and the
    codes of its error issues; a call the harness failed (a denied write, a
    non-zero exit with no envelope) is ``is_error`` with its own text.
    """
    text = _text(block.get("content"))
    codes = list(dict.fromkeys(ERROR_ISSUE.findall(text)))
    if codes:
        return ", ".join(codes)
    if block.get("is_error"):
        return " ".join(text.split())[:160] or "error"
    return None


def _message(block: dict) -> str | None:
    """Why a call failed, whole: each error issue's ``code: message``, else the harness's text."""
    text = _text(block.get("content"))
    found = [f"{code}: {json.loads(literal)}" for code, literal in ERROR_MESSAGE.findall(text)]
    if found:
        return "\n".join(dict.fromkeys(found))
    if ERROR_ISSUE.search(text) or block.get("is_error"):
        return text.strip() or "error"
    return None


def _whole(use: dict) -> str:
    """A call as it was sent: a command's text, else its input as JSON."""
    tool_input = use.get("input") or {}
    if use.get("name") == "Bash" and "command" in tool_input:
        return str(tool_input["command"])
    return json.dumps(tool_input, ensure_ascii=False)


def _relative(path: str) -> str:
    for marker in ("/runs/", "/docs/", "/src/", "/tests/", "/scripts/", "/.claude/"):
        if marker in path:
            return marker[1:] + path.split(marker, 1)[1]
    return path


def _entries(transcript: Path) -> list[tuple[str, dict]]:
    """Each record with its line, the main chain's or a worker's own."""
    out = []
    # A session still running can be read in the middle of its last line.
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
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
    origin: datetime | None = None,
) -> AgentStats:
    """Spend and tool results for one agent's transcript, within the run where named.

    ``agent_type`` names a worker, whose first call holds its definition; the
    coordinator has none. ``origin`` is the coordinator's first instant, for a
    worker's calls to share its clock; without it the span's own is used.
    """
    stats = AgentStats(name=name)
    entries = _entries(transcript)
    start, end = run_window(entries, run_id) if run_id else (0, len(entries))
    stats.origin = origin or _origin(entries[start:end])
    used_at: dict[str, datetime | None] = {}
    turn_of: dict[str, int] = {}
    # One API call can log several records; the last one's usage is its own.
    usage_of: dict[str, dict] = {}
    uses: dict[str, tuple[dict, int | None]] = {}
    seen: set[str] = set()
    first_turn_at: int | None = None
    for index in range(start, end):
        entry = entries[index][1]
        if entry.get("subtype") == "compact_boundary":
            stats.summaries.append(_summary(entry, len(turn_of), stats.origin))
        message = entry.get("message")
        if not isinstance(message, dict):
            continue
        usage = message.get("usage")
        message_id = message.get("id")
        if usage and entry.get("type") == "assistant":
            key = message_id or f"#{index}"
            turn_of.setdefault(key, len(turn_of) + 1)
            usage_of[key] = usage
            for found, values in (
                (message.get("model"), stats.models),
                (entry.get("effort"), stats.efforts),
            ):
                if isinstance(found, str) and found not in values:
                    values.append(found)
            if first_turn_at is None:
                first_turn_at = index
        for use in _uses(entry):
            # A record logged again carries the same call; the first is kept.
            uses.setdefault(use.get("id", ""), (use, turn_of.get(message_id or "")))
            used_at.setdefault(use.get("id", ""), _timestamp(entry))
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
                    refused=_refused(block),
                    error=_error(block),
                    message=_message(block),
                    start_s=_offset(stats.origin, used_at.get(use_id)),
                    whole=_whole(use),
                )
            )
    _failed_after(stats)
    contexts = [
        u.get("input_tokens", 0)
        + u.get("cache_read_input_tokens", 0)
        + u.get("cache_creation_input_tokens", 0)
        for u in usage_of.values()
    ]
    stats.outputs = [u.get("output_tokens", 0) for u in usage_of.values()]
    stats.contexts = contexts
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
    if agent_type is None:
        stats.replies, stats.background, ended = rider_timeline(entries[start:end], stats.calls)
        stats.waits = waits(stats.replies, ended, stats.calls)
    before = entries[start : first_turn_at if first_turn_at is not None else start]
    stats.first_call = _first_call(before, contexts, stats.calls, agent_type)
    return stats


def _summary(entry: dict, after_turn: int, origin: datetime | None) -> Summary:
    found = entry.get("compactMetadata") or {}
    took = found.get("durationMs")
    return Summary(
        at_s=_offset(origin, _timestamp(entry)),
        after_turn=after_turn,
        tokens_before=found.get("preTokens"),
        tokens_after=found.get("postTokens"),
        seconds=None if took is None else round(took / 1000, 1),
    )


def _failed_after(stats: AgentStats) -> None:
    """Give each failed call to the last summary before it; one before any is no summary's."""
    for call in stats.calls:
        if call.error is None or call.turn is None:
            continue
        before = [s for s in stats.summaries if s.after_turn < call.turn]
        if before:
            before[-1].failed_turns.append(call.turn)


# What names the report in a call: its command or one of its versions.
REPORT_MARKS = ("save-report", "report-v", "report-prose")


def report_window(stats: AgentStats) -> dict[str, int] | None:
    """The turns spent on the report: from the first call naming it to the last.

    A call names the report where its summary or a path holds ``save-report``,
    a ``report-v<N>.md`` or the agent's ``report-prose``: the prose written,
    the save, and in a run before the prose document, the read of the
    report's markers, each edit and the check that none is left. The turns between are counted whole, so a
    projection of the plan for the report's prose is in the window. None where
    no call names the report, a run that never wrote one.
    """
    turns = [
        call.turn
        for call in stats.calls
        if call.turn is not None
        and any(mark in text for mark in REPORT_MARKS for text in (call.summary, *call.paths))
    ]
    if not turns:
        return None
    first, last = min(turns), max(turns)
    return {
        "first_turn": first,
        "turns": last - first + 1,
        "output_tokens": sum(stats.outputs[first - 1 : last]),
        "context_tokens": sum(stats.contexts[first - 1 : last]),
    }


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


def _timestamp(entry: dict) -> datetime | None:
    return _instant(entry.get("timestamp")) if entry.get("timestamp") else None


def _origin(entries: list[tuple[str, dict]]) -> datetime | None:
    """The span's first instant, the one the rider's timeline counts from."""
    return next(
        (
            at
            for _, entry in entries
            if not entry.get("isSidechain")
            and entry.get("type") != "queue-operation"
            and (at := _timestamp(entry))
        ),
        None,
    )


def _offset(origin: datetime | None, at: datetime | None) -> float | None:
    return None if origin is None or at is None else round((at - origin).total_seconds(), 1)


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
    by_turn: dict[str, float] = {}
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
                # The request in flight is the turn this record belongs to.
                key = message.get("id") if entry.get("type") == "assistant" else turn
                if key:
                    by_turn[key] = by_turn.get(key, 0.0) + gap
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
    stats.turn_model_s = [round(v, 2) for v in by_turn.values()]
    for call in stats.calls:
        call.seconds = seconds.get(call.use_id, 0.0)


TASK_ID = re.compile(r"<task-id>([^<]+)</task-id>")


def _texts(entry: dict) -> list[str]:
    """An assistant record's text blocks, the non-empty ones."""
    content = (entry.get("message") or {}).get("content")
    if not isinstance(content, list):
        return []
    return [
        str(b.get("text"))
        for b in content
        if isinstance(b, dict) and b.get("type") == "text" and str(b.get("text") or "").strip()
    ]


def _has_results(entry: dict) -> bool:
    content = (entry.get("message") or {}).get("content")
    return isinstance(content, list) and any(
        isinstance(b, dict) and b.get("type") == "tool_result" for b in content
    )


def _returned(entry: dict) -> list[str]:
    """The background tasks this record says came back: notifications and hand-backs."""
    if entry.get("type") not in ("user", "attachment") or entry.get("isSidechain"):
        return []
    found: list[str] = []
    attachment = entry.get("attachment") or {}
    for origin in (entry.get("origin"), attachment.get("origin")):
        if isinstance(origin, dict) and origin.get("handback") and origin.get("senderTaskId"):
            found.append(str(origin["senderTaskId"]))
    content = (entry.get("message") or {}).get("content")
    texts = export_dialogue._blocks(content) if not _has_results(entry) else []
    if attachment.get("type") == "queued_command":
        texts += export_dialogue._blocks(attachment.get("prompt"))
    found += [m for text in texts if "<task-notification>" in text for m in TASK_ID.findall(text)]
    return list(dict.fromkeys(found))


def _launches(entry: dict) -> list[tuple[str, str, float | None]]:
    """(task id, tool use id, ms it ran first) for each background launch this result reports."""
    result = entry.get("toolUseResult")
    if not isinstance(result, dict) or not _has_results(entry):
        return []
    task = result.get("backgroundTaskId") or (
        result.get("agentId") if result.get("status") == "async_launched" else None
    )
    if not task:
        return []
    content = (entry.get("message") or {}).get("content")
    use_id = next(
        (b.get("tool_use_id") for b in content if isinstance(b, dict) and b.get("tool_use_id")),
        "",
    )
    return [(str(task), str(use_id), result.get("timedOutAfterMs"))]


def rider_timeline(
    entries: list[tuple[str, dict]], calls: list[Call]
) -> tuple[list[Reply], list[BackgroundTask], list[float]]:
    """The rider's side of the coordinator's span: each reply, each background task, each turn's end."""
    timed = [
        (at, entry)
        for _, entry in entries
        if not entry.get("isSidechain")
        and entry.get("type") != "queue-operation"
        and (at := _instant(entry.get("timestamp")) if entry.get("timestamp") else None)
    ]
    if not timed:
        return [], [], []
    origin = timed[0][0]

    def offset(at: datetime) -> float:
        return round((at - origin).total_seconds(), 1)

    by_use = {call.use_id: call for call in calls}
    uses: dict[str, tuple[datetime, dict]] = {}
    for at, entry in timed:
        for use in _uses(entry):
            uses.setdefault(use.get("id", ""), (at, use))

    # Background tasks, by the result that reports each launch.
    launched: dict[str, tuple[datetime, str, str, str, float | None]] = {}
    for _, entry in timed:
        for task, use_id, ran_ms in _launches(entry):
            at, use = uses.get(use_id, (None, {}))
            if at is None:
                continue
            if use.get("name") == "Agent":
                name, kind = str((use.get("input") or {}).get("subagent_type") or "agent"), "worker"
            else:
                call = by_use.get(use_id)
                name, kind = (call.klass if call else use.get("name", "")), "command"
            launched.setdefault(task, (at, use_id, name, kind, ran_ms))
    background_uses = {value[1] for value in launched.values()}

    # Each incoming record that can answer an ended turn: the rider, or a return.
    incoming: list[tuple[datetime, str]] = []
    ends: dict[str, tuple[datetime, str]] = {}
    for at, entry in timed:
        for task in _returned(entry):
            ends.setdefault(task, (at, "returned"))
            incoming.append((at, task))
        if _is_rider(entry) and not _has_results(entry):
            incoming.append((at, ""))
        for use in _uses(entry):
            if use.get("name") == "TaskStop":
                task = str((use.get("input") or {}).get("task_id") or "")
                ends.setdefault(task, (at, "stopped"))
    # One turn logs a record per block, each with the turn's stop reason: the
    # last one is when the turn ended.
    ended: dict[str, datetime] = {}
    for index, (at, entry) in enumerate(timed):
        message = entry.get("message") or {}
        if entry.get("type") == "assistant" and message.get("stop_reason") == "end_turn":
            ended[str(message.get("id") or f"#{index}")] = at
    ended_turns = sorted(ended.values())

    def answered_by(after: datetime) -> tuple[datetime, str] | None:
        return next(((at, who) for at, who in incoming if at > after), None)

    background: list[BackgroundTask] = []
    for task, (at, _, name, kind, ran_ms) in sorted(launched.items(), key=lambda x: x[1][0]):
        end = ends.get(task)
        row = BackgroundTask(
            name=name,
            kind=kind,
            launched_s=offset(at),
            seconds=round((end[0] - at).total_seconds(), 1) if end else None,
            outcome=end[1] if end else "open",
            moved_after_s=None if ran_ms is None else round(ran_ms / 1000.0, 1),
        )
        if end is not None:
            for turn_end in ended_turns:
                if not at <= turn_end < end[0]:
                    continue
                answer = answered_by(turn_end)
                if answer is None or answer[0] > end[0]:
                    continue
                gap = (answer[0] - turn_end).total_seconds()
                if answer[1] == "":
                    row.rider_s += gap
                elif answer[1] == task:
                    row.blocked_s += gap
                else:
                    row.other_s += gap
            row.working_s = row.seconds - row.rider_s - row.blocked_s - row.other_s
            for field_name in ("rider_s", "blocked_s", "other_s", "working_s"):
                setattr(row, field_name, round(getattr(row, field_name), 1))
        background.append(row)

    replies: list[Reply] = []
    for index, (at, entry) in enumerate(timed):
        if not _is_rider(entry) or _has_results(entry):
            continue
        first = end = None
        ending: str | None = None
        between: dict[str, float] = defaultdict(float)
        for later_at, later in timed[index + 1 :]:
            if later.get("type") != "assistant":
                continue
            message = later.get("message") or {}
            if ending is not None and message.get("id") != ending:
                break
            if first is None and _texts(later):
                first = later_at
            for use in _uses(later):
                call = by_use.get(use.get("id", ""))
                if call is not None:
                    mark = " (background)" if call.use_id in background_uses else ""
                    between[call.klass + mark] += call.seconds
            if message.get("stop_reason") == "end_turn":
                # The turn's other records follow: its text can be the last of them.
                end, ending = later_at, str(message.get("id") or "")
                if not ending:
                    break
        replies.append(
            Reply(
                at_s=offset(at),
                first_text_s=None if first is None else round((first - at).total_seconds(), 1),
                end_s=None if end is None else round((end - at).total_seconds(), 1),
                calls={k: round(v, 1) for k, v in sorted(between.items(), key=lambda x: -x[1])},
            )
        )
    return replies, background, [offset(at) for at in ended_turns]


def waits(replies: list[Reply], ended: list[float], calls: list[Call]) -> Waits | None:
    """The median wait for an answer, and the first proposal's; None with no message."""
    if not replies:
        return None
    proposed = min(
        (
            call.start_s + call.seconds
            for call in calls
            if call.klass.startswith(PROPOSING) and not call.error and call.start_s is not None
        ),
        default=None,
    )
    put = None if proposed is None else next((at for at in ended if at >= proposed), None)
    request = replies[0].at_s
    after = replies[1:] if put is None else [r for r in replies if r.at_s >= put]
    answers = [r.end_s for r in after if r.end_s is not None]
    rider_s = None
    if put is not None:
        # A pause runs from the planner's last turn end to the next message; a
        # second message with no turn between them adds none.
        rider_s, before = 0.0, request
        for asked in (r.at_s for r in replies[1:] if r.at_s < put):
            told = [at for at in ended if before < at <= asked]
            rider_s += asked - max(told, default=asked)
            before = asked
        rider_s = round(rider_s, 1)
    return Waits(
        answers=len(answers),
        median_s=round(statistics.median(answers), 1) if answers else None,
        over_a_minute=sum(wait > LONG_WAIT_S for wait in answers),
        first_proposal_s=None if put is None else round(put - request, 1),
        rider_s=rider_s,
    )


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
        all_stats.append(
            agent_stats(path, name, agent_type=agent_type or "agent", origin=all_stats[0].origin)
        )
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
        if stats.models or stats.efforts:
            out.append(
                f"Model {', '.join(stats.models) or 'unknown'}, "
                f"effort {', '.join(stats.efforts) or 'unknown'}.\n"
            )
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
        out.extend(_timeline_markdown(stats))
        out.extend(_summaries_markdown(stats))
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
        failed = errors(stats)
        if failed:
            out.append(
                "\n**Failed calls**, each with whether the next call of its class came after it"
                "\n\n| Turn | Class | Error | Retried | Call |\n|---|---|---|---|---|"
            )
            for call, retried in failed:
                text = call.summary.replace("|", "\\|")
                error = (call.error or "").replace("|", "\\|")
                out.append(
                    f"| {call.turn or '—'} | {call.klass} | {error} | "
                    f"{'yes' if retried else 'no'} | `{text}` |"
                )
            for call, _ in failed:
                out.append(
                    f"\nTurn {call.turn or '—'}, {call.klass}, whole:\n\n```\n{call.whole}\n```"
                )
        rows = files_read(stats)[:top]
        if rows:
            out.append("\n**Files read**\n\n| Path | Reads | KB |\n|---|---|---|")
            out.extend(f"| {p} | {n} | {_kb(b)} |" for p, n, b in rows)
        out.append("")
    return "\n".join(out)


def errors(stats: AgentStats) -> list[tuple[Call, bool]]:
    """Each failed call, and whether a call of the same class followed it."""
    out = []
    for index, call in enumerate(stats.calls):
        if call.error is None:
            continue
        retried = any(later.klass == call.klass for later in stats.calls[index + 1 :])
        out.append((call, retried))
    return out


def _seconds(value: float | None) -> str:
    return "—" if value is None else f"{value:.0f}"


def _waits_line(found: Waits) -> str:
    proposal = (
        "no first proposal in the span"
        if found.first_proposal_s is None
        else f"the first proposal {_seconds(found.first_proposal_s)} s after the request, "
        f"{_seconds(found.rider_s)} s of it the rider's"
    )
    return (
        f"**Waits**: median {_seconds(found.median_s)} s over {found.answers} answers, "
        f"{found.over_a_minute} over a minute; {proposal}."
    )


def _timeline_markdown(stats: AgentStats) -> list[str]:
    """The rider's timeline as two tables; nothing for a worker."""
    out: list[str] = []
    if stats.replies:
        out.append(
            "**Replies** (seconds from the rider's message)\n\n"
            "| At | First text | End | Calls in between |\n|---|---|---|---|"
        )
        for reply in stats.replies:
            calls = ", ".join(f"{k} {v:.0f}" for k, v in list(reply.calls.items())[:4]) or "—"
            out.append(
                f"| {_seconds(reply.at_s)} | {_seconds(reply.first_text_s)} | "
                f"{_seconds(reply.end_s)} | {calls} |"
            )
        out.append("")
    if stats.waits:
        out += [_waits_line(stats.waits), ""]
    if stats.background:
        out.append(
            "**Background** (seconds; rider + blocked + other + working = window)\n\n"
            "| Task | Launched | Window | Outcome | Rider | Blocked | Other | Working |\n"
            "|---|---|---|---|---|---|---|---|"
        )
        for task in stats.background:
            moved = f", moved after {task.moved_after_s:.0f} s" if task.moved_after_s else ""
            out.append(
                f"| {task.name} ({task.kind}) | {_seconds(task.launched_s)} | "
                f"{_seconds(task.seconds)} | {task.outcome}{moved} | {_seconds(task.rider_s)} | "
                f"{_seconds(task.blocked_s)} | {_seconds(task.other_s)} | "
                f"{_seconds(task.working_s)} |"
            )
        out.append("")
    return out


def _summaries_markdown(stats: AgentStats) -> list[str]:
    """When the context was summarised, and the calls that failed after; nothing where it never was."""
    if not stats.summaries:
        return []
    failed = len(errors(stats))
    out = [
        (
            "**Context summarised** (at: seconds from the span's first record)\n\n"
            "| At | After turn | Tokens before | Tokens after | Seconds | Failed calls after |\n"
            "|---|---|---|---|---|---|"
        )
    ]
    for found in stats.summaries:
        turns = ", ".join(str(turn) for turn in found.failed_turns)
        out.append(
            f"| {_seconds(found.at_s)} | {found.after_turn} | {_count(found.tokens_before)} | "
            f"{_count(found.tokens_after)} | {_seconds(found.seconds)} | "
            f"{len(found.failed_turns)} of {failed}" + (f" (turns {turns})" if turns else "") + " |"
        )
    return [*out, ""]


def _count(value: int | None) -> str:
    return "—" if value is None else f"{value:,}"


def calls_in_order(all_stats: list[AgentStats]) -> list[dict]:
    """Every agent's calls as one list, by when each started; untimed calls last."""
    rows = [
        {
            "start_s": call.start_s,
            "seconds": round(call.seconds, 1),
            "agent": stats.name,
            "class": call.klass,
            "result_bytes": call.result_bytes,
            "refused": call.refused,
            "error": call.error,
            "summary": call.summary,
        }
        for stats in all_stats
        for call in stats.calls
    ]
    return sorted(rows, key=lambda row: (row["start_s"] is None, row["start_s"] or 0.0))


def _calls_markdown(rows: list[dict]) -> str:
    out = [
        "| At | Seconds | Agent | Class | KB | Outcome | Call |",
        "|---:|---:|---|---|---:|---|---|",
    ]
    for row in rows:
        outcome = "refused" if row["refused"] else row["error"] or ""
        cells = [
            "unknown" if row["start_s"] is None else f"{row['start_s']:.0f}",
            f"{row['seconds']:.1f}",
            row["agent"],
            row["class"],
            _kb(row["result_bytes"]),
            outcome.replace("|", "\\|"),
            "`" + row["summary"].replace("|", "\\|") + "`",
        ]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def _in_order(all_stats: list[AgentStats]) -> list[tuple[str, Call]]:
    """Every agent's calls with the agent's name, by start; untimed calls last, in agent order."""
    calls = [(stats.name, call) for stats in all_stats for call in stats.calls]
    return sorted(calls, key=lambda pair: (pair[1].start_s is None, pair[1].start_s or 0.0))


def failed_calls(all_stats: list[AgentStats]) -> list[dict]:
    """Each failed call of every agent, by start: its codes, retry, whole message and call."""
    rows = []
    for stats in all_stats:
        for call, retried in errors(stats):
            rows.append(
                {
                    "start_s": call.start_s,
                    "agent": stats.name,
                    "turn": call.turn,
                    "class": call.klass,
                    "error": call.error,
                    "retried": retried,
                    "message": call.message,
                    "call": call.whole,
                }
            )
    return sorted(rows, key=lambda row: (row["start_s"] is None, row["start_s"] or 0.0))


def _errors_markdown(rows: list[dict]) -> str:
    out = [
        f"**Failed calls**: {len(rows)}, {sum(r['retried'] for r in rows)} followed by a call of their class."
    ]
    for row in rows:
        at = "unknown" if row["start_s"] is None else f"{row['start_s']:.0f} s"
        out.append(
            f"\n### {row['agent']}, turn {row['turn'] or '—'}, at {at}: {row['class']}, "
            f"{row['error']}, {'retried' if row['retried'] else 'not retried'}"
            f"\n\n```\n{row['message']}\n```\n\nCall:\n\n```\n{row['call']}\n```"
        )
    return "\n".join(out)


# A shell variable set in the call (`R=runs/x;`), to expand where it is used.
ASSIGNED = re.compile(r"(?:^|[\s;&(])([A-Za-z_]\w*)=([\"']?)([^\s;&|\"']+)\2")
# Python's spelling of the temporary folder, joined to a name.
PY_TMPDIR = re.compile(
    r"os\.(?:environ\[\s*['\"]TMPDIR['\"]\s*\]|getenv\(\s*['\"]TMPDIR['\"]\s*\))"
    r"\s*\+\s*['\"]/?"
)
# A package command and its arguments, up to what ends a shell command.
COMMAND_SPAN = re.compile(r"gpx-to-trip\s+([a-z][a-z-]*)(?:[^|;&>\n]|&(?!&))*")
REDIRECT = re.compile(r"\d?>{1,2}\s*([\"']?)(\$?[^\s\"';|&<>]+)\1")
# A heredoc written to a file: its body is the file's text, not a read.
HEREDOC_WRITE = re.compile(r">\s*\S+\s*<<-?\s*(['\"]?)(\w+)\1\n.*?\n\2(?=\n|$)", re.DOTALL)
JSON_PATH = re.compile(r"\$?(?:[\w.~${}-]*/)+[\w.-]+\.json\b")
# A file opened for writing, by a literal path or a variable holding one.
PY_WRITE = re.compile(r"open\(\s*(?:['\"]([^'\"]+\.json)['\"]|(\w+))\s*,\s*['\"][wax]")
# A Python file a call runs, options before it.
SCRIPT_RUN = re.compile(r"python3?\s+(?:-\w+\s+)*([^\s;|&<>]+\.py)\b")
PY_PATH_VAR = re.compile(r"\b(\w+)\s*=\s*['\"]([^'\"\n]+\.json)['\"]")


def _expanded(command: str) -> str:
    """``command`` with ``os.environ['TMPDIR']`` and the variables it sets spelled out."""
    text = PY_TMPDIR.sub("$TMPDIR/", command).replace("${TMPDIR}", "$TMPDIR")
    text = re.sub(r"\$TMPDIR[\"']?/", "$TMPDIR/", text)
    assigned: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for match in ASSIGNED.finditer(text):
        if match.group(1) != "PATH":
            assigned[match.group(1)].append((match.end(), match.group(3)))

    def value(name: str, at: int) -> str | None:
        """The value ``name`` was last given before ``at``, None where it was not yet."""
        held = [v for end, v in assigned.get(name, []) if end <= at]
        return held[-1] if held else None

    def shell(match: re.Match) -> str:
        return value(match.group(1), match.start()) or match.group(0)

    def python(match: re.Match) -> str:
        found = value(match.group(1), match.start())
        return match.group(2) + found if found else match.group(0)

    if assigned:
        names = "|".join(re.escape(name) for name in assigned)
        text = re.sub(rf"\$\{{?({names})\}}?(?!\w)", shell, text)
        # Python's spelling: R + 'drafts/x.json'.
        text = re.sub(rf"(?<![\w.])({names})\s*\+\s*(['\"])", python, text)
    return text


def _python_writes(text: str) -> set[str]:
    """The files ``text`` opens for writing, through a literal or a variable set to one before."""
    events = sorted(
        [(m.start(), m.group(1), m.group(2)) for m in PY_PATH_VAR.finditer(text)]
        + [(m.start(), None, m) for m in PY_WRITE.finditer(text)],
        key=lambda event: event[0],
    )
    held: dict[str, str] = {}
    out = set()
    for _, name, value in events:
        if name is not None:
            held[name] = value
        elif value.group(1) or value.group(2) in held:
            out.add(_path_key(value.group(1) or held[value.group(2)]))
    return out


def _path_key(path: str) -> str:
    """One spelling for a path: run-relative where it is in a run, without ``./``."""
    return re.sub(r"/{2,}", "/", _relative(path.strip("\"'"))).removeprefix("./")


@dataclass(frozen=True)
class ShellFiles:
    """One shell call's JSON files: each read with its class and source, and those it wrote itself."""

    agent: str
    call: Call
    # The call's text, its variables expanded and the files it writes by heredoc left out.
    text: str
    reads: list[tuple[str, str, str | None]]
    written: set[str]
    # The text of the scripts the agent had saved and this call ran.
    ran: str = ""


def shell_files(all_stats: list[AgentStats]) -> Iterator[ShellFiles]:
    """Each shell call by start, its JSON files classed by where the transcript shows they came from."""
    saved: dict[str, str] = {}
    own: dict[str, str] = {}
    scripts: dict[str, str] = {}
    for agent, call in _in_order(all_stats):
        if call.tool in ("Write", "Edit"):
            try:
                given = json.loads(call.whole)
            except ValueError:
                given = {}
            if path := given.get("file_path", ""):
                own[_path_key(path)] = f"{agent}: {call.tool}"
                if path.endswith(".py") and "content" in given:
                    scripts[_path_key(path)] = given["content"]
            continue
        if call.tool != "Bash":
            continue
        text = HEREDOC_WRITE.sub("> HEREDOC", _expanded(call.whole))
        for match in COMMAND_SPAN.finditer(text):
            target = REDIRECT.match(text, match.end())
            if target and target.group(2).endswith(".json"):
                saved[_path_key(target.group(2))] = match.group(1)
        rest = REDIRECT.sub(" ", COMMAND_SPAN.sub(" ", text))
        redirected = set()
        for target in REDIRECT.findall(_expanded(call.whole)):
            key = _path_key(target[1])
            if key.endswith(".json") and key not in saved:
                own[key] = f"{agent}: shell"
                redirected.add(key)
        written = _python_writes(rest)
        reads: list[tuple[str, str, str | None]] = []
        for path in dict.fromkeys(_path_key(p) for p in JSON_PATH.findall(rest)):
            if path in written:
                continue
            if path in saved:
                reads.append(("saved response", path, saved[path]))
            elif path in own:
                reads.append(("own", path, own[path]))
            elif path.startswith("runs/"):
                reads.append(("run document", path, None))
            else:
                reads.append(("other", path, None))
        named = (_path_key(path) for path in SCRIPT_RUN.findall(text))
        ran = "\n".join(scripts[path] for path in named if path in scripts)
        yield ShellFiles(agent, call, text, reads, written | redirected, ran)
        for path in written:
            own[path] = f"{agent}: python"


def shell_reads(all_stats: list[AgentStats]) -> list[dict]:
    """Each JSON file a shell call read, by start, classed by where it came from (``--reads``)."""
    return [
        {
            "start_s": found.call.start_s,
            "agent": found.agent,
            "turn": found.call.turn,
            "call_class": found.call.klass,
            "read": klass,
            "path": path,
            "from": source,
        }
        for found in shell_files(all_stats)
        for klass, path, source in found.reads
    ]


def _reads_markdown(rows: list[dict]) -> str:
    calls = {(r["agent"], r["start_s"], r["turn"]) for r in rows}
    counts = Counter(r["read"] for r in rows)
    out = [
        f"**Shell reads of JSON files**: {len(rows)} in {len(calls)} calls; "
        + ", ".join(f"{k} {v}" for k, v in counts.most_common()),
        "",
        "| At | Agent | Turn | Read | Path | From | Call class |",
        "|---:|---|---:|---|---|---|---|",
    ]
    for r in rows:
        at = "unknown" if r["start_s"] is None else f"{r['start_s']:.0f}"
        out.append(
            f"| {at} | {r['agent']} | {r['turn'] or '—'} | {r['read']} | `{r['path']}` | "
            f"{r['from'] or ''} | {r['call_class']} |"
        )
    return "\n".join(out)


# A shell call that runs Python or jq, and one whose input is a command's output.
RUNS_SCRIPT = re.compile(r"(?:^|[\s|;&(/])(?:python3?|jq)(?=\s|$)")
PIPED_TO_SCRIPT = re.compile(r"gpx-to-trip\s[^;\n]*\|\s*(?:uv run )?(?:python3?|jq)(?=\s|$)")
REPOSITORY_SCRIPT = re.compile(r"python3?\s+(?:\S*/)?scripts/\S+\.py\b")
# A file opened for writing, however its path is put together.
WRITES_A_FILE = re.compile(r"\.write_text\(|\bopen\(.*?,\s*(?:mode=)?['\"][wax]b?['\"]")
SCRIPT_USES = (
    "a script of the repository",
    "writes a draft",
    "cuts a response down",
    "reads a run document",
    "other",
)


def _script_use(found: ShellFiles) -> str:
    """The first of ``SCRIPT_USES`` that fits a call."""
    classes = {klass for klass, _, _ in found.reads}
    fits = (
        bool(REPOSITORY_SCRIPT.search(found.text)),
        bool(found.written) or bool(WRITES_A_FILE.search(f"{found.text}\n{found.ran}")),
        bool(PIPED_TO_SCRIPT.search(found.text)) or "saved response" in classes,
        "run document" in classes,
        True,
    )
    return next(use for use, fit in zip(SCRIPT_USES, fits, strict=True) if fit)


def shell_scripts(all_stats: list[AgentStats]) -> list[dict]:
    """Each shell call that ran Python or ``jq``, by start, with its one use (``--scripts``)."""
    return [
        {
            "start_s": found.call.start_s,
            "agent": found.agent,
            "turn": found.call.turn,
            "use": _script_use(found),
            "call": found.call.summary,
        }
        for found in shell_files(all_stats)
        if RUNS_SCRIPT.search(found.text)
    ]


def _scripts_markdown(rows: list[dict]) -> str:
    counts = Counter(r["use"] for r in rows)
    out = [f"**Shell calls that ran Python or jq**: {len(rows)}", ""]
    out += [f"- {use}: {counts[use]}" for use in SCRIPT_USES if counts[use]]
    out += ["", "| At | Agent | Turn | Use | Call |", "|---:|---|---:|---|---|"]
    for r in rows:
        at = "unknown" if r["start_s"] is None else f"{r['start_s']:.0f}"
        call = r["call"].replace("|", "\\|").replace("`", "'")
        out.append(f"| {at} | {r['agent']} | {r['turn'] or '—'} | {r['use']} | `{call}` |")
    return "\n".join(out)


def to_json(all_stats: list[AgentStats]) -> str:
    return json.dumps(
        [
            {
                **{
                    k: v
                    for k, v in asdict(stats).items()
                    if k not in ("calls", "prompt", "outputs", "contexts", "turn_model_s", "origin")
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


RESULT_LINE_CHARS = 200


def turn_view(transcript: Path, turn: int, run_id: str | None = None) -> list[dict]:
    """Turns ``turn - 1`` and ``turn``, numbered as ``agent_stats`` numbers them.

    Each holds its text blocks and its calls, whole, each with its result's
    first line (``RESULT_LINE_CHARS`` at most) and whether it was an error.
    """
    entries = _entries(transcript)
    start, end = run_window(entries, run_id) if run_id else (0, len(entries))
    turn_of: dict[str, int] = {}
    turns: dict[int, dict] = {}
    calls: dict[str, dict] = {}
    for index in range(start, end):
        entry = entries[index][1]
        message = entry.get("message")
        if not isinstance(message, dict):
            continue
        if message.get("usage") and entry.get("type") == "assistant":
            number = turn_of.setdefault(message.get("id") or f"#{index}", len(turn_of) + 1)
            if number in (turn - 1, turn):
                held = turns.setdefault(number, {"turn": number, "text": [], "calls": []})
                held["text"] += [t for t in _texts(entry) if t not in held["text"]]
                for use in _uses(entry):
                    if use.get("id") not in calls:
                        call = {"tool": use.get("name", ""), "call": _whole(use), "result": None}
                        calls[use.get("id")] = call
                        held["calls"].append(call)
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "tool_result":
                call = calls.get(block.get("tool_use_id"))
                if call is not None and call["result"] is None:
                    text = _text(block.get("content")).strip()
                    call["result"] = text.splitlines()[0][:RESULT_LINE_CHARS] if text else ""
                    call["error"] = bool(block.get("is_error")) or _error(block) is not None
    return [turns[n] for n in sorted(turns)]


def _turn_markdown(turns: list[dict], turn: int) -> str:
    if not any(t["turn"] == turn for t in turns):
        return f"No turn {turn} in the span."
    out = []
    for held in turns:
        out.append(f"## Turn {held['turn']}\n")
        out.extend(f"> {line}" for text in held["text"] for line in text.splitlines())
        for call in held["calls"]:
            mark = " (failed)" if call.get("error") else ""
            out.append(f"\n**{call['tool']}**{mark}\n\n```\n{call['call']}\n```")
            out.append(f"→ {call['result'] if call['result'] is not None else '(no result)'}")
        out.append("")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("transcript", type=Path, help="The session's .jsonl transcript.")
    parser.add_argument("--run", help="Keep the coordinator's calls that span this run id.")
    parser.add_argument(
        "--calls", action="store_true", help="Print every call in the order they started."
    )
    parser.add_argument(
        "--turn", type=int, help="Print one agent's turn N and the turn before, calls whole."
    )
    parser.add_argument(
        "--agent",
        help="With --turn: the agent as the report names it (default: the coordinator).",
    )
    parser.add_argument(
        "--errors",
        action="store_true",
        help="Print every failed call, workers' included, its message whole.",
    )
    parser.add_argument(
        "--reads",
        action="store_true",
        help="Print each JSON file a shell call read, classed by where it came from.",
    )
    parser.add_argument(
        "--scripts",
        action="store_true",
        help="Print each shell call that ran Python or jq, with what it was for.",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    parser.add_argument("--top", type=int, default=15, help="Rows in the largest-result lists.")
    args = parser.parse_args(argv)
    if not args.transcript.is_file():
        print(f"not a transcript: {args.transcript}", file=sys.stderr)
        return 2
    if args.turn is not None:
        path = args.transcript
        if args.agent and args.agent != "coordinator":
            subagents = args.transcript.with_suffix("") / "subagents"
            found = [p for p in subagents.glob("agent-*.jsonl") if p.stem in args.agent]
            if not found:
                print(f"no agent {args.agent!r} in {subagents}", file=sys.stderr)
                return 2
            path = found[0]
        run_id = args.run if path == args.transcript else None
        turns = turn_view(path, args.turn, run_id)
        print(
            json.dumps(turns, indent=2, ensure_ascii=False)
            if args.json
            else _turn_markdown(turns, args.turn)
        )
        return 0
    all_stats = session_stats(args.transcript, args.run)
    listings = {
        "errors": (failed_calls, _errors_markdown),
        "reads": (shell_reads, _reads_markdown),
        "scripts": (shell_scripts, _scripts_markdown),
    }
    for flag, (rows_of, markdown) in listings.items():
        if getattr(args, flag):
            rows = rows_of(all_stats)
            print(json.dumps(rows, indent=2, ensure_ascii=False) if args.json else markdown(rows))
            return 0
    if args.calls:
        rows = calls_in_order(all_stats)
        print(
            json.dumps(rows, indent=2, ensure_ascii=False) if args.json else _calls_markdown(rows)
        )
    else:
        print(to_json(all_stats) if args.json else render_markdown(all_stats, args.top))
    return 0
