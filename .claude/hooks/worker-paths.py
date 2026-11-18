#!/usr/bin/env python3
"""PreToolUse hook for a research worker: the files it may read and write.

Slice 8a's R4 (docs/plan/history.md), the research row of docs/plan/engineering.md
§ *The permission surface*. A worker's definition grants Read and Write; this
narrows them to paths, as an allow-list, so a heavy run document
(``places/raw-*``, ``places/places-*.json``) is refused without being named,
and so is another worker's result.

    worker-paths.py <worker>      # reads the hook's JSON on stdin

Exit 0 allows the call; exit 2 refuses it, the reason on stderr for the worker
to read. Standard library only: it runs before any project environment.
"""

from __future__ import annotations

import fnmatch
import json
import os
import sys

# What any research worker reads beside its own brief: the contract the brief
# names and its example (docs/trip-planning/research-worker.md), the prefetched
# pages' text, the two shared documents, and the agent definitions. A worker that needs more is a missing brief field.
READABLE = (
    "*/workers/contract/*.schema.json",
    "*/workers/contract/*.example.json",
    # A prefetched page stripped to its text: the brief names it per candidate,
    # and reading it is the fetch the run already made (D-80).
    "*/workers/prefetch/prefetch-text-*.md",
    "*/docs/trip-planning/research-worker.md",
    "*/docs/trip-planning/source-records.md",
    "*/.claude/agents/*.md",
)


# Any worker's brief and result; the caller's own are the ones its name matches.
WORKER_FILES = ("*/workers/brief-*.json", "*-results/*.json")


def _own_brief(worker: str) -> str:
    """Its own brief, ``workers/brief-<worker>-v<N>.json``, never another's."""
    return f"*/workers/brief-{worker}-v*.json"


def _own_results(worker: str) -> tuple[str, ...]:
    """Its own result beside the run, never inside it (D-17), never another's."""
    return (f"*-results/{worker}-*.json",)


def decide(worker: str, tool: str, file_path: str | None, cwd: str) -> str | None:
    """The reason ``tool`` on ``file_path`` is refused, or None where it is allowed."""
    if tool not in ("Read", "Write", "Edit"):
        return None
    if not file_path:
        return f"{tool} names no file_path."
    path = os.path.realpath(os.path.join(cwd, file_path))
    own = _own_results(worker)
    allowed = (*READABLE, _own_brief(worker), *own) if tool == "Read" else own
    if any(fnmatch.fnmatch(path, pattern) for pattern in allowed):
        return None
    if tool == "Read" and any(fnmatch.fnmatch(path, pattern) for pattern in WORKER_FILES):
        return (
            f"{worker} reads its own brief and its own result, not another worker's: "
            f"{file_path}. What another topic settles is the coordinator's to merge."
        )
    if tool == "Read":
        return (
            f"{worker} reads its brief, the contract it names, research-worker.md and "
            f"source-records.md, not {file_path}. A field you need that the brief lacks "
            "is a fault in the brief: say so in your result."
        )
    return (
        f"{worker} writes only its own result beside the run, at the brief's output_path "
        f"(<run>-results/{worker}-plan-<v>.json), not {file_path}."
    )


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: worker-paths.py <worker>", file=sys.stderr)
        return 2
    try:
        event = json.load(sys.stdin)
    except ValueError:
        print("worker-paths: the hook input is not JSON.", file=sys.stderr)
        return 2
    reason = decide(
        argv[1],
        str(event.get("tool_name", "")),
        (event.get("tool_input") or {}).get("file_path"),
        str(event.get("cwd") or os.getcwd()),
    )
    if reason is None:
        return 0
    print(reason, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
