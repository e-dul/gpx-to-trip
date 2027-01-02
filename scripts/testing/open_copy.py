"""A closed run copied and marked in progress, so a command can be run on the copy.

    uv run python scripts/testing/open_copy.py runs/RUN DIR [--before SEQ]

A run review asks a closed run what a `query-*` command answers, and every
command naming a closed run refuses it (`run_closed`, D-47). The copy is
`DIR/<run id>`, the run's files as they are but the manifest's status, set to
`in_progress`, and its `closed_at`, removed; the original is only read.
Experiments on a run belong on such a copy (testing § 6). The copy's path is
printed.

With `--before SEQ` the copy is the run as it was before that call of its event
log, to go on from with a changed draft: a command reads the newest document of
a kind, so on a whole copy the run's later ones would answer it. What was
written from the call's start on is gone: the documents' rows, their files, the
drawings, pages and tracks written beside them, and the events. What no row
names stays as at the run's end: the notes, the drafts, the workers' inbox. A
second line then names the setting that turns the network off for a command run
on the copy, `GPX_TO_TRIP_RECORDINGS` with an empty folder (D-100). A call that
was still running at the cut may be cut in two, and is named on stderr.

Exit codes: 0 copied; 1 not copied, the reason on stderr: among them a SEQ that
is no call, and for `--before` a run older than `documents.jsonl`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.network import ENVIRONMENT

EXIT_OK, EXIT_FAILED = 0, 1


def open_copy(run: Path, directory: Path) -> Path:
    """``run`` copied into ``directory`` under its own name, its manifest in progress."""
    manifest_path = run / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"not a run, no manifest.json: {run}")
    copy = directory / run.name
    if copy.exists():
        raise ValueError(f"already there: {copy}")
    shutil.copytree(run, copy)
    manifest = json.loads((copy / "manifest.json").read_text(encoding="utf-8"))
    manifest["status"] = "in_progress"
    manifest.pop("closed_at", None)
    (copy / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return copy


def _lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _write_lines(path: Path, rows: list[dict[str, Any]]) -> None:
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8")


def _started(event: dict[str, Any]) -> datetime:
    """When a call began: its event is written at its end."""
    ended = datetime.fromisoformat(event["ts"])
    return ended - timedelta(milliseconds=float(event.get("duration_ms") or 0.0))


def _cut_at(run: Path, before: int) -> tuple[datetime, list[dict[str, Any]]]:
    """When call ``before`` of the run's log began, and the calls still running then."""
    if not (run / "documents.jsonl").is_file():
        raise ValueError(
            f"{run.name} is from before its documents' rows had a file of their own "
            "(documents.jsonl), so it cannot be rewound"
        )
    calls = [e for e in _lines(run / "events.jsonl") if e.get("kind") == "tool_call"]
    call = next((e for e in calls if e["seq"] == before), None)
    if call is None:
        raise ValueError(f"event {before} of {run.name} is no call")
    cut = _started(call)
    running = [
        e for e in calls if e is not call and _started(e) < cut <= datetime.fromisoformat(e["ts"])
    ]
    return cut, running


def _written_with(copy: Path, row: dict[str, Any]) -> list[Path]:
    """A document's file, and what its command wrote beside it that no row names.

    A report's page and its folder of drawings have the document's own name;
    an export's tracks are the files it lists.
    """
    path = copy / row["path"]
    beside = [path, path.with_suffix(".html"), path.with_suffix("")]
    if row["kind"] == "exports" and path.is_file():
        days = json.loads(path.read_text(encoding="utf-8")).get("days") or []
        beside += [path.parent / Path(day["path"]).name for day in days if day.get("path")]
    return beside


def rewind(copy: Path, cut: datetime) -> None:
    """Take out of ``copy`` what was written from ``cut`` on."""
    rows = _lines(copy / "documents.jsonl")
    kept = [row for row in rows if datetime.fromisoformat(row["written_at"]) < cut]
    gone = {path for row in rows if row not in kept for path in _written_with(copy, row)}
    for path in gone - {path for row in kept for path in _written_with(copy, row)}:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    _write_lines(copy / "documents.jsonl", kept)
    events = _lines(copy / "events.jsonl")
    _write_lines(
        copy / "events.jsonl", [e for e in events if datetime.fromisoformat(e["ts"]) < cut]
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, help="The run's folder.")
    parser.add_argument("directory", type=Path, help="Where the copy goes.")
    parser.add_argument(
        "--before",
        type=int,
        default=None,
        metavar="SEQ",
        help="The copy as the run was before this call of its event log.",
    )
    args = parser.parse_args(argv)
    try:
        # The cut is read first, so a run that cannot be rewound leaves no copy.
        cut, running = _cut_at(args.run, args.before) if args.before is not None else (None, [])
        copy = open_copy(args.run, args.directory)
        if cut is not None:
            rewind(copy, cut)
    except (OSError, ValueError) as error:
        print(f"open_copy: {error}", file=sys.stderr)
        return EXIT_FAILED
    print(copy)
    for call in running:
        print(
            f"open_copy: call {call['seq']}, {call['command']}, was still running at the cut: "
            "what it wrote before it is kept, the rest is gone",
            file=sys.stderr,
        )
    if cut is not None:
        offline = args.directory / f"{copy.name}-no-recordings"
        offline.mkdir(exist_ok=True)
        print(f"{ENVIRONMENT}={offline.resolve()}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
