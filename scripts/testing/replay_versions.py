"""Every scenario replayed under two versions of the package: what differs, and how long each took.

    uv run python scripts/testing/replay_versions.py [--ref REF] [--scenario ID ...] [--json]

For a change that must alter no output, such as a faster algorithm (testing
§ 6, *Two versions*). Each scenario in `tests/fixtures/scenarios/` is
replayed (`replay_scenario.py`) under `--ref`'s package (default `HEAD`, its
`src/` extracted with `git archive`) and under the working tree's, each
version in its own process so the two never share an interpreter; the
harness is the working tree's. The version stamped in a run's manifest is
the installed package's in both, since the package reads it from its
metadata: a document's `tool_version` never tells the two apart. Then, per
scenario:

- **documents**: each JSON document either replay wrote, compared as
  `replay_scenario.py --against` compares them (times, ids and the run's own
  paths normalised), and the documents one holds and the other does not.
  Two replays of one version differ in none, so any difference is the
  change's;
- **held**: whether each version's replay was as recorded, every property
  passing;
- **time**: per command, the summed `duration_ms` in each version, the code's
  own time with no network. One replay each, so a small change is noise; a
  speed-up the change was for shows.

Exit codes: 0 no document differs and both versions held; 3 a document
differs or a version did not hold; 1 not run, the reason on stderr.
"""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
SCENARIOS = REPO / "tests" / "fixtures" / "scenarios"
WORKTREE = "worktree"


def _script(path: str):
    """Another script, by its path under `scripts/` without `.py`."""
    name = path.rsplit("/", 1)[-1]
    file = Path(__file__).resolve().parents[1] / f"{path}.py"
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return sys.modules[name]


# --- one version, in its own process --------------------------------------------------


def _source(ref: str, scratch: Path) -> Path:
    """The ``src/`` folder of ``ref``: the working tree's, or a commit's, extracted."""
    if ref == WORKTREE:
        return REPO / "src"
    archive = subprocess.run(
        ["git", "-C", str(REPO), "archive", ref, "src"], check=True, capture_output=True
    ).stdout
    target = scratch / "source"
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")
    return target / "src"


def worker(scenarios: list[Path], work: Path) -> dict[str, Any]:
    """Each scenario replayed under the package first on ``sys.path``: its run and whether it held."""
    replay_scenario = _script("testing/replay_scenario")
    grade_run = replay_scenario.grade_run
    out: dict[str, Any] = {}
    for scenario in scenarios:
        try:
            replayed = replay_scenario.replay(scenario, work / scenario.name)
            definition = grade_run.load_scenario(scenario / "scenario.json")
            graded = grade_run.grade(replayed.run, definition["record"], scenario=definition)
        except (OSError, ValueError, KeyError, AssertionError) as error:
            out[scenario.name] = {"run": None, "held": False, "error": repr(error)[:300]}
            continue
        out[scenario.name] = {
            "run": str(replayed.run),
            "held": not replayed.mismatched and not any(o.outcome == "fail" for o in graded),
            "error": None,
        }
    return out


def run_version(ref: str, scenarios: list[Path], scratch: Path) -> dict[str, Any]:
    """``worker`` in a process importing ``ref``'s package and no other."""
    folder = scratch / ("b" if ref == WORKTREE else "a")
    folder.mkdir()
    src = _source(ref, folder)
    done = subprocess.run(
        [
            sys.executable,
            "-I",
            __file__,
            "--worker",
            str(src),
            "--work",
            str(folder / "w"),
            *[arg for s in scenarios for arg in ("--scenario", s.name)],
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise ValueError(f"{ref}: the worker failed: {done.stderr.strip()[-500:]}")
    return json.loads(done.stdout.strip().splitlines()[-1])


# --- the comparison -------------------------------------------------------------------


def documents(run: Path) -> set[str]:
    """The JSON documents a run's manifest lists, less the raw answers (recordings)."""
    grade_run = _script("testing/grade_run")
    rows = grade_run.Run(run).rows
    return {
        p
        for p, r in rows.items()
        if p.endswith(".json") and r["kind"] not in ("raw", "prefetch-raw")
    }


def compare(before: Path, after: Path) -> dict[str, list[str]]:
    """Each document that differs between two runs of one scenario, with where."""
    replay_scenario = _script("testing/replay_scenario")
    found = replay_scenario.against_run(after, before)
    for path in sorted(documents(before) - documents(after)):
        found[path] = ["only before"]
    for path in sorted(documents(after) - documents(before)):
        found[path] = ["only after"]
    return dict(sorted(found.items()))


def times(run: Path) -> dict[str, float]:
    """Per command, the summed ``duration_ms`` of the run's calls."""
    out: dict[str, float] = defaultdict(float)
    events = run / "events.jsonl"
    for line in events.read_text(encoding="utf-8").splitlines() if events.is_file() else []:
        event = json.loads(line)
        if event.get("kind") == "tool_call":
            out[event.get("command", "?")] += float(event.get("duration_ms") or 0.0)
    return out


def report(ref: str, before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    """Per scenario what differs and whether each version held; per command the time in each."""
    scenarios: dict[str, Any] = {}
    totals: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name) or {}, after.get(name) or {}
        row: dict[str, Any] = {
            "held": {ref: a.get("held", False), WORKTREE: b.get("held", False)},
            "errors": {k: v for k, v in ((ref, a.get("error")), (WORKTREE, b.get("error"))) if v},
        }
        if a.get("run") and b.get("run"):
            row["documents"] = compare(Path(a["run"]), Path(b["run"]))
            for side, run in ((0, a["run"]), (1, b["run"])):
                for command, ms in times(Path(run)).items():
                    totals[command][side] += ms
        else:
            row["documents"] = None
        scenarios[name] = row
    return {
        "ref": ref,
        "scenarios": scenarios,
        "time_ms": {
            command: {ref: round(a, 1), WORKTREE: round(b, 1)}
            for command, (a, b) in sorted(totals.items(), key=lambda item: -item[1][0])
        },
    }


def passed(result: dict[str, Any]) -> bool:
    return all(
        row["documents"] == {} and all(row["held"].values()) for row in result["scenarios"].values()
    )


def render(result: dict[str, Any]) -> str:
    ref = result["ref"]
    lines = [f"## The working tree against {ref}", ""]
    for name, row in result["scenarios"].items():
        held = ", ".join(
            f"{side} {'held' if ok else 'did not hold'}" for side, ok in row["held"].items()
        )
        docs = row["documents"]
        if docs is None:
            lines.append(f"- **{name}**: not compared ({held}): {row['errors']}")
        elif not docs:
            lines.append(f"- **{name}**: no document differs ({held})")
        else:
            lines.append(f"- **{name}**: {len(docs)} documents differ ({held})")
            for path, where in docs.items():
                lines.append(f"  - `{path}`: {'; '.join(where[:3])}")
    lines += ["", f"| Command | {ref} s | {WORKTREE} s |", "|---|---|---|"]
    for command, row in list(result["time_ms"].items())[:10]:
        lines.append(f"| {command} | {row[ref] / 1000:.2f} | {row[WORKTREE] / 1000:.2f} |")
    return "\n".join([*lines, ""])


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ref", default="HEAD", help="The version before (default: HEAD).")
    parser.add_argument(
        "--scenario", action="append", default=None, help="A scenario's id (default: every one)."
    )
    parser.add_argument("--json", action="store_true", help="The whole report as JSON.")
    parser.add_argument("--worker", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--work", type=Path, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    names = args.scenario or sorted(p.parent.name for p in SCENARIOS.glob("*/scenario.json"))
    scenarios = [SCENARIOS / name for name in names]
    if args.worker is not None:
        # This version's package before any other; the environment's own
        # packages (pydantic) stay importable under -I.
        sys.path.insert(0, str(args.worker))
        print(json.dumps(worker(scenarios, args.work)))
        return 0
    missing = [s.name for s in scenarios if not (s / "scenario.json").is_file()]
    if missing:
        print(f"replay_versions: no such scenario: {', '.join(missing)}", file=sys.stderr)
        return 1
    try:
        with tempfile.TemporaryDirectory(prefix="replay-versions-") as scratch:
            before = run_version(args.ref, scenarios, Path(scratch))
            after = run_version(WORKTREE, scenarios, Path(scratch))
            result = report(args.ref, before, after)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"replay_versions: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=1) if args.json else render(result))
    return 0 if passed(result) else 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
