#!/usr/bin/env python3
"""PreToolUse hook for a research worker: the files it may read and write.

D-91. A worker's definition grants Read, Write and Edit; this narrows them to paths,
as an allow-list, so a heavy run document (``places/raw-*``,
``places/places-*.json``) is refused without being named, and so is another
worker's brief or result.

Every path is anchored to the project, and a run's file to a run that is
``in_progress``: the run is the nearest directory above the path holding a
``manifest.json``. A write is allowed only at the ``output_path`` of one of
the worker's own briefs that the run's document rows list, so the inbox takes
no file a brief did not ask for. The worker's own result is read at the same
paths.

    worker-paths.py <worker>      # reads the hook's JSON on stdin

Exit 0 allows the call; exit 2 refuses it, the reason on stderr for the worker
to read. Any error of the hook's own also exits 2: an exit 1 would let the
call through. Standard library only: it runs before any project environment.
"""

from __future__ import annotations

import fnmatch
import json
import os
import sys

# What any research worker reads in the project beside its run: the two
# shared documents and the agent definitions, relative to the project.
PROJECT_READABLE = (
    "docs/trip-planning/research-worker.md",
    "docs/trip-planning/source-records.md",
    ".claude/agents/*.md",
)

# What it reads in its run beside its own brief and result, relative to the
# run: the contract the brief names and its example, and the prefetched pages'
# text (D-80), which is the fetch the run already made. A worker that needs
# more is a missing brief field.
RUN_READABLE = (
    "workers/contract/*.schema.json",
    "workers/contract/*.example.json",
    "workers/prefetch/prefetch-text-*.md",
)

# Any worker's brief and result; the caller's own are the ones its name matches.
WORKER_FILES = ("workers/brief-*.json", "workers/inbox/*.json")


def _inside(path: str, directory: str) -> bool:
    return os.path.commonpath([path, directory]) == directory


def _run_of(path: str, project: str) -> str | None:
    """The run directory holding ``path``: the nearest one above it with a manifest."""
    directory = os.path.dirname(path)
    while _inside(directory, project) and directory != project:
        if os.path.isfile(os.path.join(directory, "manifest.json")):
            return directory
        directory = os.path.dirname(directory)
    return None


def _manifest(run: str) -> dict:
    with open(os.path.join(run, "manifest.json"), encoding="utf-8") as stream:
        return json.load(stream)


def _rows(run: str, manifest: dict) -> list[dict]:
    """The run's document rows: ``documents.jsonl``'s lines, after an old run's manifest rows.

    The rule ``gpx_to_trip.runs.Run.documents`` reads by, restated because
    this hook imports nothing of the project (D-45).
    """
    rows = list(manifest.get("documents") or [])
    path = os.path.join(run, "documents.jsonl")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as stream:
            lines = [line for line in stream.read().splitlines() if line.strip()]
            rows += json.loads("[" + ",".join(lines) + "]")
    return [row for row in rows if isinstance(row, dict)]


def _own_briefs(worker: str, run: str, manifest: dict) -> list[str]:
    """The worker's briefs the run's document rows list, as real paths."""
    return [
        os.path.realpath(os.path.join(run, str(row["path"])))
        for row in _rows(run, manifest)
        if row.get("kind") == "brief" and row.get("discriminator") == worker
    ]


def _own_results(briefs: list[str], project: str) -> set[str]:
    """Each brief's ``output_path``, as a real path: where the worker may write."""
    paths = set()
    for brief in briefs:
        with open(brief, encoding="utf-8") as stream:
            output = json.load(stream).get("output_path")
        if output:
            paths.add(os.path.realpath(os.path.join(project, str(output))))
    return paths


def _not_in_brief(worker: str, file_path: str) -> str:
    return (
        f"{worker} reads its brief, the contract it names, research-worker.md and "
        f"source-records.md, not {file_path}. A field you need that the brief lacks "
        "is a fault in the brief: say so in your result."
    )


def _not_own_result(worker: str, file_path: str) -> str:
    return (
        f"{worker} writes only its own result, at its brief's output_path "
        f"(<run>/workers/inbox/{worker}-plan-<v>.json), not {file_path}."
    )


def decide(worker: str, tool: str, file_path: str | None, cwd: str, project: str) -> str | None:
    """The reason ``tool`` on ``file_path`` is refused, or None where it is allowed."""
    if tool not in ("Read", "Write", "Edit"):
        return None
    if not file_path:
        return f"{tool} names no file_path."
    project = os.path.realpath(project)
    path = os.path.realpath(os.path.join(cwd, file_path))
    writes = tool != "Read"
    if not _inside(path, project):
        return (
            f"{worker} works inside the project and its run, not {file_path}. "
            + ("Write your result at the brief's output_path." if writes else "")
        ).strip()

    relative = os.path.relpath(path, project)
    if not writes and any(fnmatch.fnmatch(relative, pattern) for pattern in PROJECT_READABLE):
        return None

    run = _run_of(path, project)
    if run is None:
        return _not_own_result(worker, file_path) if writes else _not_in_brief(worker, file_path)
    manifest = _manifest(run)
    if manifest.get("status", "in_progress") != "in_progress":
        return (
            f"The run holding {file_path} is {manifest.get('status')}: a closed run takes no "
            "worker's read or write. Report that the brief named a closed run."
        )

    briefs = _own_briefs(worker, run, manifest)
    results = _own_results(briefs, project)
    if path in results:
        return None
    if writes:
        return _not_own_result(worker, file_path)

    in_run = os.path.relpath(path, run)
    if path in briefs or any(fnmatch.fnmatch(in_run, pattern) for pattern in RUN_READABLE):
        return None
    if any(fnmatch.fnmatch(in_run, pattern) for pattern in WORKER_FILES):
        return (
            f"{worker} reads its own brief and its own result, not another worker's: "
            f"{file_path}. What another topic settles is the coordinator's to merge."
        )
    return _not_in_brief(worker, file_path)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: worker-paths.py <worker>", file=sys.stderr)
        return 2
    try:
        event = json.load(sys.stdin)
        cwd = str(event.get("cwd") or os.getcwd())
        reason = decide(
            argv[1],
            str(event.get("tool_name", "")),
            (event.get("tool_input") or {}).get("file_path"),
            cwd,
            os.environ.get("CLAUDE_PROJECT_DIR") or cwd,
        )
    except Exception as exc:  # noqa: BLE001 -- any fault of the hook's own refuses the call
        print(f"worker-paths: the hook failed, so the call is refused: {exc}", file=sys.stderr)
        return 2
    if reason is None:
        return 0
    print(reason, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
