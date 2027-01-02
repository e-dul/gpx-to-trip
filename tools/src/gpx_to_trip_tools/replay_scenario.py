"""Replay an L1 scenario offline: its script through the commands, then graded.

    uv run python scripts/testing/replay_scenario.py tests/fixtures/scenarios/ID [--work DIR]
        [--baseline] [--write-baseline] [--against runs/RUN] [--json]

Testing § 6 as a command. A fresh run in WORK (a temporary folder by
default), every step of `script.json` through `gpx_to_trip.cli.main` with its
inputs placed where the recorded run had them, and every request answered
from the scenario's recordings (D-100), so nothing is sent and `runs/` is not
read. Then:

- each step's status against the one the run recorded;
- task 1's properties (`scripts/testing/grade_run.py`), which fail;
- with `--baseline`, the figures (`figures`) against the scenario's tracked
  `baseline.json`: a difference is reported and fails nothing (testing § 4);
  `--write-baseline` replaces it, a reviewed change (testing § 8);
- with `--against`, each document the replay wrote against the recorded run's
  of the same path, times, ids and paths normalised: how a difference from the
  recorded plans is found, and explained in the slice.

Exit codes: 0 every step as recorded and no property failed; 3 otherwise; 1
not replayed, the reason on stderr.
"""

from __future__ import annotations

import argparse
import contextlib
import fnmatch
import inspect
import io
import json
import os
import re
import shutil
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from gpx_to_trip.cli import main as cli_main
from gpx_to_trip.recorded import ENVIRONMENT
from gpx_to_trip_tools import grade_run
from gpx_to_trip_tools.paths import REPO

# The whole data where the package prints a short view (0.53.0 on), so a
# step's checks read what the command computed; replay_versions replays an
# older package through this script too.
WHOLE = {"full": True} if "full" in inspect.signature(cli_main).parameters else {}


@dataclass
class Replayed:
    run: Path
    steps: list[dict[str, Any]] = field(default_factory=list)
    # With a recorded run's pages: (pages put in, stand-ins left); None without.
    pages: tuple[int, int] | None = None
    # Each step's response as the command printed it, by ``<seq>-<command>``:
    # apart from ``steps``, which reports and trials serialise.
    responses: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def mismatched(self) -> list[dict[str, Any]]:
        """Steps whose status is not the recorded one, or that break their authored expectation."""
        return [s for s in self.steps if not s["as_recorded"] or s["broken"]]


def _as_recorded(step: dict[str, Any]) -> bool:
    """Whether a replayed step returned its recorded status.

    A call refused for its ``--field`` alone (``projection_refused``) did its
    work; the script drops ``--field``, so it is as recorded unless refused.
    """
    if step.get("projection_refused"):
        return step["status"] != "error"
    return step["status"] == step["recorded"]


def _resolve(value: str, places: dict[str, str]) -> str:
    for key, target in places.items():
        value = value.replace("{" + key + "}", target)
    return value


def _recordings(scenario_dir: Path, scenario: dict, work: Path) -> Path:
    """Every recordings folder the scenario names, as one folder the replay reads."""
    merged = work / "recordings"
    merged.mkdir(parents=True, exist_ok=True)
    for named in (scenario.get("state") or {}).get("recordings") or []:
        folder = Path(_resolve(named, {"scenario": str(scenario_dir.resolve())}))
        folder = folder if folder.is_absolute() else REPO / folder
        for path in folder.glob("*.json"):
            shutil.copy(path, merged / path.name)
    return merged


def recorded_pages(runs: list[Path]) -> dict[str, str]:
    """The bodies recorded runs' prefetches kept, by the URL each answered; empty with none.

    Each prefetch document's fetched entries name the raw file the answer was
    written to (`workers/prefetch/`). The first run holding a URL gives its
    page, so the scenario's own run goes first; within a run a later
    document's answer replaces an earlier one's, as the stand-ins are made
    from the last.
    """
    pages: dict[str, str] = {}
    for run in runs:
        own: dict[str, str] = {}
        for document in sorted((run / "workers").glob("prefetch-[0-9][0-9][0-9].json")):
            for entry in json.loads(document.read_text(encoding="utf-8")).get("fetched", []):
                raw = run / str(entry.get("raw") or "")
                if entry.get("ok") and entry.get("raw") and raw.is_file():
                    own[entry["url"]] = raw.read_text(encoding="utf-8", errors="replace")
        for url, body in own.items():
            pages.setdefault(url, body)
    return pages


def with_pages(recordings: Path, pages: dict[str, str]) -> tuple[int, int]:
    """The prefetch's stand-ins in ``recordings`` given the recorded run's own bodies, in place.

    Only a recording the scenario already holds is changed, and only the body
    of an attempt that answered: the attempts, their times and statuses stay
    the stand-in's, so the replay makes the same requests. The pages are third
    parties' and stay out of the repository (D-100): they are read from the
    run, never written into a fixture. Returns (pages put in, stand-ins left).
    """
    put = left = 0
    for path in sorted(recordings.glob("prefetch-*.json")):
        item = json.loads(path.read_text(encoding="utf-8"))
        if "authored stand-in" not in (item.get("note") or ""):
            continue
        body = pages.get(item["key"])
        answered = [a for a in item["attempts"] if "body" in a]
        if body is None or not answered:
            left += bool(answered)
            continue
        for attempt in answered:
            attempt["body"] = body
        item["note"] = f"{item['note']} Its body is the recorded run's own page."
        path.write_text(json.dumps(item, ensure_ascii=False), encoding="utf-8")
        put += 1
    return put, left


def steps_of(script_path: Path) -> list[tuple[Path, dict]]:
    """A script's steps, each with the folder its inputs are in: a ``base`` script's first."""
    script = json.loads(script_path.read_text(encoding="utf-8"))
    out = steps_of((script_path.parent / script["base"]).resolve()) if script.get("base") else []
    return out + [(script_path.parent.resolve(), step) for step in script["steps"]]


def at(value: Any, path: str) -> Any:
    """The value a dotted path names in a response's data (``variants.0.spare_time``)."""
    for part in path.split("."):
        if isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return "<absent>"
    return value


def _broken(step: dict, envelope: dict, codes: set[str]) -> list[str]:
    """What an authored expectation (``must``) says this step had to return and did not.

    ``codes`` it must return, ``not_codes`` it must not, ``data`` the value a
    path of its data must hold; ``why`` cites the decision the expectation is.
    """
    must = step.get("must") or {}
    out = [f"{c} missing" for c in must.get("codes", []) if c not in codes]
    out += [f"{c} returned" for c in must.get("not_codes", []) if c in codes]
    for path, wanted in (must.get("data") or {}).items():
        found = at(envelope.get("data"), path)
        if found != wanted:
            out.append(f"data.{path} is {json.dumps(found)[:80]}, not {json.dumps(wanted)}")
    return out


def issue_codes(value: Any) -> set[str]:
    """Every issue code a response holds: its own and those inside its data (a variant's days)."""
    if isinstance(value, dict):
        found = set()
        for key, item in value.items():
            if key == "issues" and isinstance(item, list):
                found |= {i["code"] for i in item if isinstance(i, dict) and "code" in i}
            found |= issue_codes(item)
        return found
    if isinstance(value, list):
        return set().union(*(issue_codes(item) for item in value)) if value else set()
    return set()


def recorded_start(scenario: dict) -> datetime | None:
    """When the scenario's recorded run began: its run id's stamp; None without one.

    A replay runs on this clock, ticking from it, so a value the run wrote by
    its own day -- a worker's date-only ``retrieved_at``, which the save checks
    against the brief's day and its own (D-96) -- reads as it did then, on any
    later day. Only the wall clock moves: ``perf_counter`` and ``monotonic``,
    the durations and the pacing, stay the machine's.
    """
    run_id = str((scenario.get("source") or {}).get("run_id") or "")
    try:
        return datetime.strptime(run_id[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def replay(
    scenario_dir: Path,
    work: Path,
    until: int | None = None,
    skip: tuple[int, ...] = (),
    pages: dict[str, str] | None = None,
    before: Callable[[int, Path], None] | None = None,
) -> Replayed:
    """The scenario's script run in ``work``, step by step; with ``until``, its steps to that seq.

    A model trial's state is built so: the run as the script leaves it at one
    step (testing § 5), written by the code under test; ``skip`` leaves steps
    out, a worker result never returned; ``pages`` (``recorded_pages``) puts
    the recorded run's own prefetched pages in place of the stand-ins;
    ``before`` is called with each step's seq and the run as it stands before
    the step, so a test copies several states from one replay. The
    steps run on the recording's clock (``recorded_start``).
    """
    scenario = grade_run.load_scenario(scenario_dir / "scenario.json")
    steps = steps_of(scenario_dir / scenario["script"])
    if until is not None:
        steps = [(folder, step) for folder, step in steps if step["seq"] <= until]
    steps = [(folder, step) for folder, step in steps if step["seq"] not in skip]
    runs = work / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    recordings = _recordings(scenario_dir, scenario, work)
    page_counts = with_pages(recordings, pages) if pages else None
    places = {
        "repo": str(REPO),
        "runs": str(runs.resolve()),
        "recordings": str(recordings.resolve()),
    }
    held = os.environ.get(ENVIRONMENT)
    os.environ[ENVIRONMENT] = str(recordings.resolve())
    started = recorded_start(scenario)
    import time_machine  # the dev group's; a reader of this module does not need it

    clock = time_machine.travel(started, tick=True) if started else contextlib.nullcontext()
    # From the repository, as a planner calls it: the track's path is the run's own.
    try:
        with contextlib.chdir(REPO), clock:
            replayed = _steps(steps, places, before)
        replayed.pages = page_counts
        return replayed
    finally:
        if held is None:
            os.environ.pop(ENVIRONMENT, None)
        else:
            os.environ[ENVIRONMENT] = held


# What a fault replaces an attempt with (task 3a's rows): the recording's own
# answer, that answer with no elements, an answer the server left unfinished
# (D-50), a body that is not JSON; an HTTP status or a lost connection is
# written as a recorded attempt is.
REMARK = 'runtime error: Query timed out in "query" at line 1 after 120 seconds.'


def _faulted(recording: dict, pattern: list) -> list[dict]:
    """The attempts ``pattern`` names, built from the recording's own first answer."""
    answer = next((a for a in recording["attempts"] if "body" in a), None)
    out = []
    for token in pattern:
        if token in ("answer", "empty", "remark", "broken") and answer is None:
            raise ValueError(f"{recording['key'][:60]!r} holds no answer to build {token!r} from")
        if token == "answer":
            out.append(answer)
        elif token in ("empty", "remark"):
            body = json.loads(answer["body"])
            body["elements"] = []
            if token == "remark":
                body["remark"] = REMARK
            out.append({**answer, "body": json.dumps(body)})
        elif token == "broken":
            out.append({**answer, "body": "<html>502 Bad Gateway</html>"})
        elif isinstance(token, dict):
            out.append(token)
        else:
            raise ValueError(f"no fault {token!r}")
    return out


def _layered(step: dict, recordings: Path) -> str:
    """The recordings one step reads: the scenario's, with the step's ``faults`` applied.

    How a fault is put into one call and not the calls before it.
    ``faults`` maps a recording's file name, or a pattern of names
    (``prefetch-*``), to the attempts it serves for this call alone.
    """
    if not step.get("faults"):
        return str(recordings)
    layered = recordings.parent / f"recordings-{step['seq']}"
    if not layered.exists():
        shutil.copytree(recordings, layered)
        for pattern, attempts in step["faults"].items():
            names = sorted(fnmatch.filter([p.name for p in layered.glob("*.json")], pattern))
            if not names:
                raise ValueError(f"step {step['seq']}: no recording matches {pattern}")
            for name in names:
                path = layered / name
                recording = json.loads(path.read_text(encoding="utf-8"))
                recording["attempts"] = _faulted(recording, attempts)
                path.write_text(json.dumps(recording, ensure_ascii=False), encoding="utf-8")
    return str(layered)


def _steps(
    steps: list[tuple[Path, dict]],
    places: dict[str, str],
    before: Callable[[int, Path], None] | None = None,
) -> Replayed:
    replayed: Replayed | None = None
    for folder, step in steps:
        if before is not None and replayed is not None:
            before(step["seq"], replayed.run)
        here = {**places, "scenario": str(folder)}
        for relative, source in (step.get("place") or {}).items():
            target = Path(here["run"]) / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(folder / source, target)
        argv = [_resolve(item, here) for item in step["argv"]]
        os.environ[ENVIRONMENT] = _layered(step, Path(places["recordings"]))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            try:
                cli_main(argv, **WHOLE)
            except SystemExit:
                pass
        envelope = json.loads(out.getvalue())
        if step["command"] == "new-run":
            places["run"] = envelope["data"]["path"]
            replayed = Replayed(Path(places["run"]))
        if replayed is None:
            raise ValueError("the script does not start with new-run")
        codes = issue_codes(envelope)
        replayed.responses[f"{step['seq']}-{step['command']}"] = envelope
        replayed.steps.append(
            {
                "seq": step["seq"],
                "command": step["command"],
                "recorded": step["status"],
                "status": envelope["status"],
                "codes": sorted(codes),
                "broken": _broken(step, envelope, codes),
                "why": (step.get("must") or {}).get("why"),
                "projection_refused": bool(step.get("projection_refused")),
                "message": envelope["message"],
            }
        )
        replayed.steps[-1]["as_recorded"] = _as_recorded(replayed.steps[-1])
    if replayed is None:
        raise ValueError("the script has no steps")
    return replayed


# --- figures: the baseline ------------------------------------------------------------


def figures(replayed: Replayed) -> dict[str, Any]:
    """What a baseline holds: figures and codes only, no rider's words."""
    run = grade_run.Run(replayed.run)
    plans = []
    for row in run.of_kind("plan"):
        plan = run.json(row["path"])
        validated = run.validation_of(row["path"])
        exports = [
            r for r in run.of_kind("exports") if row["path"] in (r.get("derived_from") or [])
        ]
        plans.append(
            {
                "plan": row["path"],
                "days": [
                    {
                        "distance_km": round(day["distance_km"], 3),
                        "ascent_m": day.get("ascent_m"),
                        "finish_time": (day.get("schedule") or {}).get("finish_time"),
                        "day_end_time": (day.get("schedule") or {}).get("day_end_time"),
                        "stops": [
                            [round(s["at_km"], 2), s["minutes"], s.get("minutes_origin")]
                            for s in day.get("stops") or []
                        ],
                    }
                    for day in plan["days"]
                ],
                "verdict": validated[1]["status"] if validated else None,
                "checks": {c["check"]: c["outcome"] for c in validated[1]["checks"]}
                if validated
                else {},
                "exported_km": [
                    [round(d["requested_start_km"], 3), round(d["requested_end_km"], 3)]
                    for d in run.json(exports[-1]["path"])["days"]
                ]
                if exports
                else None,
            }
        )
    return {
        "steps": [[s["seq"], s["command"], s["status"], s["codes"]] for s in replayed.steps],
        "documents": {
            kind: len(run.of_kind(kind)) for kind in sorted({r["kind"] for r in run.rows.values()})
        },
        "plans": plans,
    }


def differences(old: Any, new: Any, path: str = "", width: int | None = 80) -> list[str]:
    """Where two JSON values differ, one line each, each value cut at ``width`` (None: whole)."""
    if isinstance(old, dict) and isinstance(new, dict):
        out = []
        for key in sorted(set(old) | set(new), key=str):
            if key not in new:
                out.append(f"{path}/{key}: removed")
            elif key not in old:
                out.append(f"{path}/{key}: added")
            else:
                out += differences(old[key], new[key], f"{path}/{key}", width)
        return out
    if isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            return [f"{path}: {len(old)} items, now {len(new)}"]
        return [
            line
            for i, (a, b) in enumerate(zip(old, new, strict=True))
            for line in differences(a, b, f"{path}[{i}]", width)
        ]
    if old == new:
        return []
    return [f"{path}: {json.dumps(old)[:width]} -> {json.dumps(new)[:width]}"]


# --- against the recorded run ---------------------------------------------------------

# A source's ``retrieved_at`` among them: a worker writes a date only, and
# `save-worker-result` stamps it with the time the result was saved.
CLOCK_KEYS = {
    "created_at",
    "retrieved_at",
    "written_at",
    "elapsed_s",
    "elapsed_since_plan_s",
    "started_s",
    "ended_s",
    "fetch_time_s",
    "duration_ms",
    "run_id",
    "generated_at",
}


# The report's line naming when it was written (`report.document.metadata_lines`).
WRITTEN_ON = re.compile(r"(written by gpx-to-trip \S+ on )\d{4}-\d{2}-\d{2} \d{2}:\d{2}( UTC)")

# The seconds a message says its own call took, and no other duration: a stop's
# minutes or a route's hours are results. The prefetch's (`cli.prefetching`) and
# discovery's (`cli.places`) are the two messages that state one.
TOOK_SECONDS = (
    re.compile(r"(Prefetched \d+ references for \d+ candidates in )\d+\.\d( s)"),
    re.compile(r"(\d+ queried \()\d+( s\))"),
)


def _normalised(value: Any, names: tuple[str, ...]) -> Any:
    """``value`` without what the clock wrote and with the run's own paths as ``<run>``.

    The clock's values are the ``CLOCK_KEYS``, a repair's ``now`` where the
    field it repaired is one (a worker's date stamped at saving, D-96), the
    report's «written … on» time, and the seconds a message says its call
    took (``TOOK_SECONDS``): two replays of one version that cross a minute,
    or run on a loaded machine, differ in nothing else.
    """
    if isinstance(value, dict):
        clock = str(value.get("field", "")).rsplit(".", 1)[-1] in CLOCK_KEYS
        return {
            k: _normalised(v, names)
            for k, v in value.items()
            if k not in CLOCK_KEYS and not (clock and k == "now")
        }
    if isinstance(value, list):
        return [_normalised(v, names) for v in value]
    if isinstance(value, str):
        for name in names:
            # Looked for first: the pattern is slow on the many strings without it.
            if name in value:
                value = re.sub(rf"[^\s\"']*{re.escape(name)}", "<run>", value)
        for pattern in TOOK_SECONDS:
            value = pattern.sub(r"\1<seconds>\2", value)
        return WRITTEN_ON.sub(r"\1<time>\2", value)
    return value


def against(replayed: Replayed, recorded: Path) -> dict[str, list[str]]:
    """Each JSON document both runs hold at one path, and where they differ."""
    return against_run(replayed.run, recorded)


def against_run(run: Path, recorded: Path) -> dict[str, list[str]]:
    """``against`` for a run already written: each JSON document both hold, where they differ."""
    out = {}
    names = (run.name, recorded.name)
    mine = grade_run.Run(run)
    for path, row in sorted(mine.rows.items()):
        if not path.endswith(".json") or not (recorded / path).is_file():
            continue
        if row["kind"] in ("raw", "prefetch-raw"):
            continue
        a = _normalised(json.loads((recorded / path).read_text(encoding="utf-8")), names)
        b = _normalised(mine.json(path), names)
        found = differences(a, b)
        if found:
            out[path] = found
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenario", type=Path, help="The scenario's folder.")
    parser.add_argument(
        "--work", type=Path, default=None, help="Where to replay (default: temporary)."
    )
    parser.add_argument(
        "--baseline", action="store_true", help="Report the difference from baseline.json."
    )
    parser.add_argument("--write-baseline", action="store_true", help="Write baseline.json.")
    parser.add_argument(
        "--against", type=Path, default=None, help="A recorded run to compare with."
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    work = args.work or Path(tempfile.mkdtemp(prefix="replay-"))
    try:
        replayed = replay(args.scenario, work)
        scenario = grade_run.load_scenario(args.scenario / "scenario.json")
        graded = grade_run.grade(replayed.run, scenario["record"], scenario=scenario)
    except (OSError, ValueError, KeyError, AssertionError) as error:
        print(f"replay_scenario: {error!r}", file=sys.stderr)
        return 1
    report: dict[str, Any] = {
        "run": str(replayed.run),
        "steps": len(replayed.steps),
        "mismatched": replayed.mismatched,
        "properties": {o.property: [o.outcome, o.message] for o in graded},
    }
    measured = figures(replayed)
    baseline_path = args.scenario / "baseline.json"
    if args.write_baseline:
        baseline_path.write_text(json.dumps(measured, indent=1) + "\n", "utf-8")
    elif args.baseline and baseline_path.is_file():
        report["baseline"] = differences(json.loads(baseline_path.read_text("utf-8")), measured)
    if args.against:
        report["against"] = against(replayed, args.against)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    failed = replayed.mismatched or any(o.outcome == "fail" for o in graded)
    return 3 if failed else 0
