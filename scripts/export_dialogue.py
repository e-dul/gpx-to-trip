"""A run's rider and planner dialogue, from the harness transcript, written into the run.

    uv run python scripts/export_dialogue.py runs/RUN [--transcript SESSION.jsonl]

D-97 and D-98. A logging tool the skill runs before `close-run --status
complete`, and by hand for a session that ended without a close. It writes
the session's dialogue into an open run as `dialogue.jsonl`, replacing an
earlier export, or beside a closed one, `<run>-dialogue.jsonl`, since a closed
run takes no write (D-47), never replacing that. The session is the newest
transcript of the run's project naming the run, in
`~/.claude/projects/<project>/` (`CLAUDE_CONFIG_DIR` where set), the project
being the run's `runs/` parent with each `/` written as `-`; `--transcript`
names another.

Exit codes: 0 written; 3 written into an open run where no rider row follows
its last successful `save-plan`, so the rider has had no turn on that plan
and the run does not close `complete`; 1 nothing written, the reason on
stderr. The turn is necessary and not sufficient: whether it accepts the plan
is the planner's judgement (D-98).

**The dialogue** is one row per text block, `{ts, role, text}`, verbatim and in
transcript order, from the last rider message at or before the session's first
record naming the run (a `/plan-trip` call's arguments are its row) to the
close, or to the transcript's end for an open run:

- **rider**: a user record whose `origin.kind` is `human` and that is not meta;
  in a headless session (`claude -p`, the Agent SDK: an `entrypoint` starting
  `sdk-`), which records the rider's message with no `origin`, a user record
  with no `origin` that is not meta; a message queued mid-turn (an attachment of type `queued_command`, mode
  `prompt`, human origin); and the reason given with a rejected tool call,
  without the harness's wording around it. Blocks that are wholly IDE context
  or a system reminder are left out.
- **planner**: the main chain's assistant text, less the harness's filler.
- **note**: one first row where the session began after the run was created,
  marking the dialogue partial: the rider's earlier words are in another
  session's transcript.
- **left out**: tool calls and results, thinking, workers, task notifications
  and worker hand-backs.

Known gaps: the transcript is written asynchronously, so the turn's last
planner text can be missing; a rewound message is kept beside the one that
replaced it. It reads an undocumented transcript format of
this harness (Claude Code), which may change under it.

The file holds the rider's words whole and whatever contacts research found.
It is created readable by its owner alone; scrub it before it becomes a
fixture. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

DIALOGUE = "dialogue.jsonl"
HARNESS_BLOCK = re.compile(r"\s*<(ide_\w+|system-reminder)>(?:(?!</\1>).)*</\1>\s*", re.DOTALL)
INVOKED = "<command-name>/plan-trip</command-name>"
ARGUMENTS = re.compile(r"<command-args>(.*)</command-args>", re.DOTALL)
REJECTED = "The user provided the following reason for the rejection:"
# A headless session records the rider's message with no ``origin``; an
# interactive one marks it ``human`` (D-97).
HEADLESS = "sdk-"

EXIT_OK, EXIT_FAILED, EXIT_NO_TURN = 0, 1, 3


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _names(run_id: str) -> re.Pattern[str]:
    """The run's id, not as the prefix of a sibling's (``-alt``) or of its own dialogue file."""
    return re.compile(rf"{re.escape(run_id)}(?![\w-])")


def _blocks(content: object) -> list[str]:
    if isinstance(content, str):
        return [content]
    if not isinstance(content, list):
        return []
    return [block["text"] for block in content if block.get("type") == "text"]


def _from_rider(record: dict) -> bool:
    """Whether a user record that is not a tool result is the rider's message."""
    origin = record.get("origin")
    if origin is None:
        return str(record.get("entrypoint") or "").startswith(HEADLESS)
    return isinstance(origin, dict) and origin.get("kind") == "human"


def _rider_texts(record: dict) -> list[str]:
    """What the rider wrote in this record, as text blocks; none where it is not theirs."""
    if record["type"] == "attachment":
        attachment = record.get("attachment") or {}
        origin = attachment.get("origin") or {}
        if (
            attachment.get("type") != "queued_command"
            or attachment.get("commandMode") != "prompt"
            or not isinstance(origin, dict)
            or origin.get("kind") != "human"
            or record.get("isMeta")
        ):
            return []
        texts = _blocks(attachment.get("prompt"))
    elif record["type"] == "user":
        content = (record.get("message") or {}).get("content") or []
        results = [b for b in content if isinstance(b, dict) and b.get("type") == "tool_result"]
        if results:
            reasons = []
            for result in results:
                text = "\n".join(_blocks(result.get("content")))
                # A rejection is an error result; a command's output can print the phrase.
                if result.get("is_error") and REJECTED in text:
                    reasons.append(text.split(REJECTED, 1)[1].strip())
            return [reason for reason in reasons if reason]
        if record.get("isMeta") or not _from_rider(record):
            return []
        texts = _blocks(content)
    else:
        return []
    kept = []
    for text in texts:
        if HARNESS_BLOCK.fullmatch(text):
            continue
        if INVOKED in text:
            arguments = ARGUMENTS.search(text)
            text = arguments[1] if arguments else ""
        if text.strip():
            kept.append(text)
    return kept


def _planner_texts(record: dict) -> list[str]:
    message = record.get("message") or {}
    # The harness's own filler, such as "No response requested."
    if record["type"] != "assistant" or message.get("model") == "<synthetic>":
        return []
    return [text for text in _blocks(message.get("content")) if text.strip()]


def _session(transcript: Path, run_id: str) -> tuple[list[dict], int]:
    """The main chain's records, and the index of the first one naming the run."""
    named = _names(run_id)
    records: list[dict] = []
    first = None
    with transcript.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("type") not in ("user", "assistant", "attachment"):
                continue
            if record.get("isSidechain") or "timestamp" not in record:
                continue
            if first is None and named.search(line):
                first = len(records)
            records.append(record)
    if first is None:
        raise ValueError(f"{transcript.name} never names {run_id}: it is another session's")
    return records, first


def dialogue(transcript: Path, run: Path, until: datetime | None = None) -> list[dict[str, str]]:
    """The dialogue's rows up to ``until`` (the whole session where None), or a ValueError."""
    records, first = _session(transcript, run.name)
    start = next((index for index in range(first, -1, -1) if _rider_texts(records[index])), first)
    rows: list[dict[str, str]] = []
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    created = manifest.get("created_at")
    if created and _instant(records[0]["timestamp"]) > _instant(created):
        rows.append(
            {
                "ts": records[0]["timestamp"],
                "role": "note",
                "text": (
                    "Partial: this session began after the run was created, so the rider's "
                    "earlier words are in another session's transcript."
                ),
            }
        )
    rows.extend(_rows(records[start:], until))
    return rows


def _rows(records: list[dict], until: datetime | None) -> Iterator[dict[str, str]]:
    for record in records:
        if until is not None and _instant(record["timestamp"]) > until:
            return
        for role, texts in (("rider", _rider_texts(record)), ("planner", _planner_texts(record))):
            for text in texts:
                yield {"ts": record["timestamp"], "role": role, "text": text}


def _body(rows: list[dict[str, str]]) -> str:
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def write_inside(run: Path, rows: list[dict[str, str]]) -> Path:
    """``dialogue.jsonl`` in an open run, replacing an earlier export, readable by its owner."""
    descriptor, temporary = tempfile.mkstemp(dir=run, prefix=".dialogue-")
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(_body(rows))
    os.chmod(temporary, 0o600)
    os.replace(temporary, run / DIALOGUE)
    return run / DIALOGUE


def write_beside(run: Path, rows: list[dict[str, str]]) -> Path:
    """``<run>-dialogue.jsonl`` beside a closed run, which takes no write (D-47); never replaced."""
    out = run.parent / f"{run.name}-{DIALOGUE}"
    descriptor = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(_body(rows))
    return out


def _events(run: Path) -> list[dict]:
    path = run / "events.jsonl"
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _status(run: Path) -> str | None:
    try:
        return json.loads((run / "manifest.json").read_text(encoding="utf-8")).get("status")
    except (OSError, ValueError):
        return None


def find_transcript(run: Path, environ: dict[str, str]) -> Path:
    """The newest transcript of the run's project that names the run."""
    project = run.resolve().parent.parent
    home = Path(environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    directory = home / "projects" / str(project).replace("/", "-")
    named = _names(run.name)
    sessions = sorted(
        directory.glob("*.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True
    )
    for session in sessions:
        with session.open(encoding="utf-8") as stream:
            if any(named.search(line) for line in stream):
                return session
    raise ValueError(f"no transcript in {directory} names {run.name}")


def rider_turn_after_last_save(run: Path, rows: list[dict[str, str]]) -> bool:
    """Whether a rider row follows the run's last successful ``save-plan``; True with none."""
    saves = [
        _instant(event["ts"])
        for event in _events(run)
        if event.get("kind") == "tool_call"
        and event.get("command") == "save-plan"
        and event.get("exit_code") == 0
    ]
    return not saves or any(
        row["role"] == "rider" and _instant(row["ts"]) > saves[-1] for row in rows
    )


def export(run: Path, transcript: Path) -> tuple[Path, bool]:
    """The file written, and whether the rider had a turn on the last saved plan."""
    if _status(run) in (None, "in_progress"):
        rows = dialogue(transcript, run)
        return write_inside(run, rows), rider_turn_after_last_save(run, rows)
    closed = [event["ts"] for event in _events(run) if event.get("kind") == "run_closed"]
    if not closed:
        raise ValueError(f"{run.name} is {_status(run)} with no close in its log")
    return write_beside(run, dialogue(transcript, run, _instant(closed[0]))), True


def main(argv: list[str], environ: dict[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, help="The run directory, runs/<id>.")
    parser.add_argument(
        "--transcript", type=Path, default=None, help="The session's .jsonl (default: found)."
    )
    args = parser.parse_args(argv)
    try:
        if not (args.run / "manifest.json").is_file():
            raise ValueError(f"not a run directory, no manifest.json in {args.run}")
        transcript = args.transcript or find_transcript(
            args.run, dict(os.environ) if environ is None else environ
        )
        out, turn = export(args.run, transcript)
    except (OSError, ValueError) as error:
        print(f"export_dialogue: {error}", file=sys.stderr)
        return EXIT_FAILED
    print(f"wrote {out}")
    if not turn:
        print(
            "No rider message follows the last saved plan, so the rider has not had a turn on "
            "it: show them the plan and ask whether they accept it. Do not close the run "
            "complete; abandoned is always open.",
            file=sys.stderr,
        )
        return EXIT_NO_TURN
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
