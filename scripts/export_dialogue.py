"""EXPERIMENTAL: a closed run's rider and planner dialogue, from the harness transcript.

    uv run python scripts/export_dialogue.py SESSION.jsonl runs/RUN

Experimental: nothing depends on it, its format may change, and it reads an
undocumented transcript format of this harness (Claude Code) that may change
under it. A development script, not a package command.

A run records tool calls and no conversation. This writes the conversation to
`<run>-dialogue.jsonl` beside the run, since a closed run takes no writes, and
never overwrites one. One row per text block, `{ts, role, text}`, verbatim and
in transcript order, from the `/plan-trip` call that precedes the run's
creation (its arguments are the rider's first row) to the run's close:

- **rider**: a user record whose `origin.kind` is `human` and that is not meta,
  less the blocks that are wholly IDE context or a system reminder.
- **planner**: the main chain's assistant text.
- **left out**: tool calls and results, thinking, workers, task notifications
  and worker hand-backs.

Known gaps:

- A rider message queued mid-turn and the feedback given with a rejected tool
  call are stored as other record types, and are not read.
- A rewound message is kept beside the one that replaced it.
- A run that never closed is refused.
- The transcript is checked only to name the run and to hold a `/plan-trip`
  call before it, so a later session that planned another trip and mentions
  this run would pass.

The output holds the rider's words whole and whatever contacts research found.
It is created readable by its owner alone; scrub it before it becomes a fixture.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

HARNESS_BLOCK = re.compile(r"\s*<(ide_\w+|system-reminder)>(?:(?!</\1>).)*</\1>\s*", re.DOTALL)
INVOKED = "<command-name>/plan-trip</command-name>"
ARGUMENTS = re.compile(r"<command-args>(.*)</command-args>", re.DOTALL)


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _text_blocks(record: dict) -> list[str]:
    content = (record.get("message") or {}).get("content") or []
    if isinstance(content, str):
        return [content]
    return [block["text"] for block in content if block.get("type") == "text"]


def _run_span(run: Path) -> tuple[datetime, datetime]:
    """When the run was created and when it closed."""
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    with (run / "events.jsonl").open(encoding="utf-8") as stream:
        events = [json.loads(line) for line in stream if line.strip()]
    closed = [event["ts"] for event in events if event.get("kind") == "run_closed"]
    if not closed:
        raise ValueError(f"{run.name} is not closed, so its dialogue has no end")
    return _instant(manifest["created_at"]), _instant(closed[-1])


def _session_records(transcript: Path, run_id: str) -> list[dict]:
    """The main chain's messages, from a transcript that names the run."""
    records = []
    named = False
    with transcript.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            # Not a bare substring: a run id is the prefix of its -alt sibling's.
            named = named or re.search(rf"{re.escape(run_id)}(?!-alt|\w)", line) is not None
            record = json.loads(line)
            if record.get("type") in ("user", "assistant") and not record.get("isSidechain"):
                records.append(record)
    if not named:
        raise ValueError(f"{transcript.name} never names {run_id}: it is another session's")
    return records


def dialogue(transcript: Path, run: Path) -> list[dict[str, str]]:
    """The dialogue's rows, or a ValueError saying why there are none to give."""
    created, closed = _run_span(run)
    records = _session_records(transcript, run.name)
    starts = [
        index
        for index, record in enumerate(records)
        if record["type"] == "user"
        and _instant(record["timestamp"]) <= created
        and INVOKED in "\n".join(_text_blocks(record))
    ]
    if not starts:
        raise ValueError(f"{transcript.name} has no /plan-trip call before {run.name} was created")
    return list(_rows(records[starts[-1] :], closed))


def _rows(records: list[dict], closed: datetime) -> Iterator[dict[str, str]]:
    for record in records:
        if _instant(record["timestamp"]) > closed:
            return
        if record["type"] == "user":
            if record.get("isMeta") or (record.get("origin") or {}).get("kind") != "human":
                continue
            role = "rider"
        else:
            # The harness's own filler, such as "No response requested."
            if record["message"].get("model") == "<synthetic>":
                continue
            role = "planner"
        for text in _text_blocks(record):
            if role == "rider":
                if HARNESS_BLOCK.fullmatch(text):
                    continue
                if INVOKED in text:
                    arguments = ARGUMENTS.search(text)
                    text = arguments[1] if arguments else ""
            if text.strip():
                yield {"ts": record["timestamp"], "role": role, "text": text}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("transcript", type=Path, help="The session's .jsonl transcript.")
    parser.add_argument("run", type=Path, help="The closed run's directory.")
    args = parser.parse_args(argv)
    run = args.run.resolve()
    # D-47 — A closed run is immutable at the write - dialogue is written next to run.
    out = run.parent / f"{run.name}-dialogue.jsonl"
    try:
        rows = dialogue(args.transcript, run)
        body = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        descriptor = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(body)
    except (OSError, ValueError) as error:
        print(f"export_dialogue: {error}", file=sys.stderr)
        return 2
    print(f"experimental: wrote {len(rows)} rows to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
