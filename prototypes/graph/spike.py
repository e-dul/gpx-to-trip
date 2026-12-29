"""Run the prototype over a recorded scenario, one process per rider turn.

    cd prototypes/graph
    uv run python spike.py start   --runner graph --scenario multi-day-alt --work work/a
    uv run python spike.py answer 0 --runner graph --scenario multi-day-alt --work work/a
    uv run python spike.py resume  --runner graph --scenario multi-day-alt --work work/a
    uv run python spike.py compare --scenario multi-day-alt --work work/a
    uv run python spike.py history --scenario multi-day-alt --work work/a   # LangGraph's checkpoints
    uv run python spike.py mermaid --scenario multi-day-alt --work work/a

`start` sets the run up from the recording and stops at the first question;
`answer N` gives the rider's N-th recorded answer; `resume` goes on after a
crash (PROTOTYPE_CRASH=before:NODE or after:NODE makes one). `compare` replays
the scenario to the same step and exits 3 where the runs differ.
"""

from __future__ import annotations

import argparse
import atexit
import functools
import importlib
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

from nodes import RECORDED, Steps

RUNNERS = {
    "loop": "loop_runner",
    "graph": "graph_runner",
    "functional": "functional_runner",
    "dbos": "dbos_runner",
    "dbos-turns": "dbos_turns",
}


def runner(name: str):
    """A runner's module, imported when asked for: each engine takes its time to import."""
    return importlib.import_module(RUNNERS[name])


@functools.cache
def _reference(scenario: str) -> Path:
    """The scenario replayed to its selection, once per process."""
    folder = tempfile.TemporaryDirectory()
    atexit.register(folder.cleanup)
    steps = Steps(scenario, Path(folder.name))
    return steps.replay.replay(steps.folder, steps.work, until=steps.recorded.select).run


def _lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def compare(steps: Steps) -> dict[str, list[str]]:
    """Where this run differs from the replay's: its documents, their sources, its calls."""
    other = _reference(steps.scenario)
    found = dict(steps.replay.against_run(steps.run, other))
    for name, keys in (
        ("documents.jsonl", ("path", "kind", "derived_from")),
        ("events.jsonl", ("command", "status")),
    ):
        mine, theirs = (
            [[row.get(key) for key in keys] for row in _lines(run / name)]
            for run in (steps.run, other)
        )
        if mine != theirs:
            extra = [row for row in mine if row not in theirs]
            missing = [row for row in theirs if row not in mine]
            found[name] = [
                f"{len(theirs)} rows in the replay, {len(mine)} here",
                *(f"only here: {row}" for row in extra),
                *(f"only in the replay: {row}" for row in missing),
            ]
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = ["start", "answer", "resume", "pending", "compare", "history", "mermaid"]
    parser.add_argument("command", choices=commands)
    parser.add_argument("index", type=int, nargs="?", default=0)
    parser.add_argument("--runner", choices=RUNNERS, default="graph")
    parser.add_argument("--scenario", choices=RECORDED, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    steps = Steps(args.scenario, args.work)
    if args.command == "compare":
        found = compare(steps)
        print(json.dumps(found or "same", ensure_ascii=False, indent=1))
        return 3 if found else 0
    if args.command == "history":
        for row in runner("graph").history(steps):
            print(json.dumps(row, ensure_ascii=False))
        return 0
    if args.command == "mermaid":
        print(runner("graph").mermaid(steps))
        return 0
    if args.command == "pending":
        print(json.dumps(runner(args.runner).pending(steps) or "nothing", ensure_ascii=False))
        return 0
    if args.command == "start":
        steps.setup()
    answer = steps.answer(args.index) if args.command == "answer" else None
    failed = True
    try:
        waiting = runner(args.runner).advance(steps, answer)
        print(json.dumps(waiting or "done", ensure_ascii=False), flush=True)
        failed = False
    finally:
        if args.runner == "dbos":
            # Its waiting workflow holds a thread, and Python waits for threads.
            if failed:
                traceback.print_exc()
                sys.stderr.flush()
            os._exit(failed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
