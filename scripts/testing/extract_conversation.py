"""A recorded session's conversation, for the planner trial's conversation restart.

    uv run python scripts/testing/extract_conversation.py SESSION.jsonl runs/RUN \\
        --out tests/fixtures/scenarios/ID/conversation.json

Testing § 5, *The planner evaluation*: a trial restarted from the conversation
and the commands in sequence, without their outputs (`planner_trial.py
--restart conversation`). The commands are the scenario's `script.json`; this
writes the conversation beside it. From the session's own records, never its
workers': the rider's words (the `/plan-trip` opening's arguments, then each
message typed; harness notices left out) and the planner's text to the rider,
one entry per stretch of text between two commands. Each entry names
`after_step`, the last command of the run's event log logged before it (0
before any), so the trial interleaves the script's steps with it and cuts it at
its step. Tool calls, their outputs and the planner's thinking are left out.
Email addresses and phone numbers are replaced as `extract_scenario.py` does.

The fixture holds the rider's words and the planner's replies: the owner
approves it before its first commit (testing § 8).

Exit codes: 0 written; 1 nothing written, the reason on stderr.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

FORMAT = 1
OPENING = re.compile(
    r"<command-name>/plan-trip</command-name>.*?<command-args>(.*?)</command-args>", re.DOTALL
)
# A user record the harness wrote, not the rider: a notice, a skill's text, a worker's hand-back.
NOTICES = (
    "<task-notification",
    "<local-command",
    "[Request interrupted",
    "Base directory for this skill:",
    "Another Claude session sent a message:",
    "This session is being continued",
)
# Tags the harness puts around or beside the rider's words; removed with what they hold.
TAGS = re.compile(r"<(ide_[a-z_]+|system-reminder)>.*?</\1>", re.DOTALL)


def _scrubbed(value: Any) -> Any:
    file = Path(__file__).resolve().parent / "extract_scenario.py"
    spec = importlib.util.spec_from_file_location("extract_scenario", file)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("extract_scenario", module)
    spec.loader.exec_module(module)
    return module.scrubbed(value)


def _at(stamp: str) -> float:
    return datetime.fromisoformat(stamp).timestamp()


def steps_logged(run: Path) -> tuple[list[tuple[float, int]], float | None]:
    """Each command of the run's event log, when it was logged and its step; and when it closed."""
    out, closed = [], None
    for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event.get("kind") == "tool_call":
            out.append((_at(event["ts"]), int(event["seq"])))
            if event.get("command") == "close-run" and closed is None:
                closed = _at(event["ts"])
    return sorted(out), closed


def _rider_text(record: dict) -> str | None:
    content = (record.get("message") or {}).get("content")
    if isinstance(content, list):
        texts = [b.get("text") or "" for b in content if b.get("type") == "text"]
        content = "\n".join(t for t in texts if t)
    if not isinstance(content, str) or not content.strip():
        return None
    opening = OPENING.search(content)
    if opening:
        return opening.group(1).strip()
    content = TAGS.sub("", content).strip()
    if not content or content.startswith(NOTICES) or "<command-name>" in content:
        return None
    return content


def entries(
    session: Path, logged: list[tuple[float, int]], closed: float | None = None
) -> list[dict[str, Any]]:
    """The rider's and the planner's words in order, each after the step logged before it.

    Nothing after the run's close: a session may go on to other work.
    """

    def after(at: float) -> int:
        return max((seq for when, seq in logged if when <= at), default=0)

    out: list[dict[str, Any]] = []
    for line in session.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if record.get("isSidechain") or not record.get("timestamp"):
            continue
        when = _at(record["timestamp"])
        if closed is not None and when > closed:
            break
        at = after(when)
        if record.get("type") == "user":
            text = _rider_text(record)
            if text is not None:
                out.append({"role": "rider", "after_step": at, "text": text})
        elif record.get("type") == "assistant":
            content = (record.get("message") or {}).get("content") or []
            texts = [b["text"] for b in content if b.get("type") == "text" and b.get("text")]
            if not texts:
                continue
            text = "\n\n".join(t.strip() for t in texts)
            last = out[-1] if out else None
            if last and last["role"] == "planner" and last["after_step"] == at:
                last["text"] += "\n\n" + text
            else:
                out.append({"role": "planner", "after_step": at, "text": text})
    return _scrubbed(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("session", type=Path, help="The session's transcript (JSONL).")
    parser.add_argument("run", type=Path, help="The run it recorded.")
    parser.add_argument("--out", type=Path, required=True, help="The conversation file to write.")
    args = parser.parse_args(argv)
    if not args.session.is_file() or not (args.run / "events.jsonl").is_file():
        print("extract_conversation: no transcript, or no run event log", file=sys.stderr)
        return 1
    logged, closed = steps_logged(args.run)
    found = entries(args.session, logged, closed)
    if not any(e["role"] == "rider" for e in found):
        print("extract_conversation: the session holds no rider message", file=sys.stderr)
        return 1
    document = {"format": FORMAT, "run_id": args.run.name, "entries": found}
    args.out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(f"{args.out}: {len(found)} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
