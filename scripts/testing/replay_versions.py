"""Every scenario replayed under two versions of the package: what differs, or how long each took.

    uv run python scripts/testing/replay_versions.py [--ref REF] [--scenario ID ...]
        [--expect [DOC::]LINE ...] [--read-through KIND=MODULE:CLASS ...] [--repeat N] [--full]
        [--json]

For a change that must alter no output, such as a faster algorithm, or one
whose every difference is named in advance (testing § 6, *Two versions*).
Each scenario is replayed (`replay_scenario.py`) under `--ref`'s version
(default `HEAD`) and under the working tree's, each in its own process so
the two never share an interpreter. Without `--repeat` several run at a time
(`jobs`), which changes no answer; `--repeat` is for time and runs one after
another. A version is its package *and* its
fixtures: `--ref`'s `src/`, `tests/fixtures/` and `example/` are extracted
with `git archive`, so a change that converts a fixture with the code replays
each side on the inputs it reads. The harness is the working tree's in both.
The version stamped in a run's manifest is the installed package's in both,
since the package reads it from its metadata: a document's `tool_version`
never tells the two apart. The report opens with one table over all
scenarios, a row a key that changed, and gives the lists per scenario with
`--full`; `--json` holds both. What is compared:

- **documents**: each JSON document either replay wrote, compared as
  `replay_scenario.py --against` compares them (times, ids and the run's own
  paths normalised), each `.md` document (the report, a prefetched page's
  text) as a text diff normalised the same way, and the documents one holds
  and the other does not. Two replays of one version differ in none, so any
  difference is the change's. A changed JSON value is cut at 80
  characters; `--full` keeps it whole;
- **the table**: a row each key that changed, by the last key of its path,
  with the kinds of document it is in (`<command> response` for a response),
  its lines, its scenarios and one example; a text document's lines are one
  row, and so are the documents and steps one side lacks;
- **responses**: each step's whole response, as the command printed it,
  kept in `responses/<seq>-<command>.json` beside the run and compared the
  same way, step by step: what a command answers and no document holds
  (`fit-stops`, the `query-*` commands, a response field beside a document).
  Paths under each side's root and work folder are normalised with the
  run's name, so two replays of one version answer alike. A step only one
  side replayed is `only before` or `only after`. A package before 0.53.0
  prints its short view, so its responses are not compared;
- **expected**: `--expect` names a difference the change is meant to make, a
  pattern over the difference's line (`*/day_part: added`), optionally
  narrowed to documents (`validation/*::*/checks: 22 items, now 23`) or to
  responses (`responses/*-fit-stops::*`); a line
  it matches is counted and left out, and a pattern matching nothing is
  reported. `--read-through` reads both sides' documents of one kind through
  the working tree's model before comparing them, for a stored shape the
  change renamed or reorganised;
- **held**: whether each version's replay was as recorded, every property
  passing, and where it was not, the first step that failed: its command,
  the status recorded and the one returned, and the message;
- **time**, with `--repeat N` alone, since times under load mislead: per
  command, the summed `duration_ms` in each version, the code's own time with
  no network; and each version's whole replay, its process's wall and CPU
  time. Each version is replayed N times, the two alternating and the first
  to go swapped each round, so the machine's drift (its clock under one power
  limit) falls on both; every figure is the median of the N, the whole
  replay's with its range. The documents and whether each version held are
  the first round's: two replays of one version differ in none. One round is
  noise for a small change; a speed-up the change was for shows.

A scenario `--ref` does not hold is reported as new and compared with
nothing.

Exit codes: 0 no document or response differs beyond the expected and both
versions held;
3 otherwise; 1 not run, the reason on stderr.
"""

from __future__ import annotations

import argparse
import difflib
import fnmatch
import importlib
import io
import json
import os
import re
import resource
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
from collections import defaultdict
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
SCENARIOS = Path("tests") / "fixtures" / "scenarios"
WORKTREE = "worktree"
# What a version replays from, besides its package: the scenarios and the
# recordings they name, and the tracks a script's steps name from `example/`.
VERSIONED = ("src", "tests/fixtures", "example")
# A text document's differing lines shown at most, per document.
TEXT_LINES = 40
# Replays at a time at most: past it the longest scenario alone is the bound.
JOBS = 6
# A table row's example is cut here.
EXAMPLE = 140
# Where a replay's responses are kept beside its run, one file a step.
RESPONSES = "responses"


# --- one version, in its own process --------------------------------------------------


def _source(ref: str, scratch: Path) -> Path:
    """The root a version replays from: the working tree, or a commit's ``VERSIONED`` extracted."""
    if ref == WORKTREE:
        return REPO
    archive = subprocess.run(
        ["git", "-C", str(REPO), "archive", ref, *VERSIONED],
        check=True,
        capture_output=True,
    ).stdout
    target = scratch / "source"
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")
    return target


def _first_failing(steps: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """The first step not as recorded, or breaking its expectation: what a reader looks at first."""
    for step in steps:
        if not step["as_recorded"] or step["broken"]:
            return {
                "seq": step["seq"],
                "command": step["command"],
                "recorded": step["recorded"],
                "status": step["status"],
                "broken": step["broken"],
                "message": str(step["message"])[:300],
            }
    return None


def worker(scenarios: list[Path], work: Path, root: Path = REPO) -> dict[str, Any]:
    """Each scenario replayed under the package first on ``sys.path``, from ``root``'s fixtures.

    ``root`` is the folder a scenario's repository paths (its recordings, its
    track) are read from. A scenario ``root`` does not hold is ``absent``.
    """
    # Imported here, once `main` has put a version's package first: at the top it would
    # bind this checkout's.
    from gpx_to_trip_tools import replay_scenario

    replay_scenario.REPO = root
    grade_run = replay_scenario.grade_run
    out: dict[str, Any] = {}
    for scenario in scenarios:
        if not (scenario / "scenario.json").is_file():
            out[scenario.name] = {"run": None, "held": None, "error": None, "absent": True}
            continue
        folder = work / scenario.name
        try:
            replayed = replay_scenario.replay(scenario, folder)
            responses = folder / RESPONSES
            responses.mkdir()
            for name, envelope in replayed.responses.items():
                (responses / f"{name}.json").write_text(
                    json.dumps(envelope, ensure_ascii=False), encoding="utf-8"
                )
            definition = grade_run.load_scenario(scenario / "scenario.json")
            graded = grade_run.grade(replayed.run, definition["record"], scenario=definition)
        except (OSError, ValueError, KeyError, AssertionError) as error:
            out[scenario.name] = {"run": None, "held": False, "error": repr(error)[:300]}
            continue
        failed = [o.property for o in graded if o.outcome == "fail"]
        first = _first_failing(replayed.steps)
        out[scenario.name] = {
            "run": str(replayed.run),
            # What normalising takes out besides the run's name: the paths a
            # response names under this side's root and its work folder.
            "places": [str(root), str(folder)],
            # A package before 0.53.0 prints its short view, not the whole data.
            "whole": bool(replay_scenario.WHOLE),
            "held": first is None and not failed,
            "error": None,
            "first_failing": first,
            "properties_failed": failed,
        }
    return out


def run_version(
    root: Path, names: list[str], work: Path
) -> tuple[dict[str, Any], dict[str, float]]:
    """``worker`` in a process importing ``root``'s package and no other, on ``root``'s fixtures.

    With the process's wall and CPU time (user and system), in seconds.
    """
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.perf_counter()
    done = subprocess.run(
        [
            sys.executable,
            "-I",
            __file__,
            "--worker",
            str(root),
            "--work",
            str(work),
            *[arg for name in names for arg in ("--scenario", name)],
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    wall = time.perf_counter() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - usage.ru_utime) + (after.ru_stime - usage.ru_stime)
    if done.returncode != 0:
        raise ValueError(f"{root}: the worker failed: {done.stderr.strip()[-500:]}")
    return json.loads(done.stdout.strip().splitlines()[-1]), {"wall_s": wall, "cpu_s": cpu}


def rounds(ref: str, names: list[str], scratch: Path, repeat: int) -> list[dict[str, Any]]:
    """``repeat`` rounds, each version replayed once a round, the first to go swapped each round.

    A round is ``{side: (worker rows, process times)}``; each replay writes
    into a folder of its own, so the first round's runs stay to be compared.
    """
    folders = {ref: scratch / "a", WORKTREE: scratch / "b"}
    roots = {}
    for side, folder in folders.items():
        folder.mkdir()
        roots[side] = _source(side, folder)
    out = []
    for index in range(repeat):
        order = (ref, WORKTREE) if index % 2 == 0 else (WORKTREE, ref)
        done = {
            side: run_version(roots[side], names, folders[side] / f"w{index}") for side in order
        }
        out.append({side: done[side] for side in (ref, WORKTREE)})
    return out


def jobs() -> int:
    """Replays at a time: ``JOBS``, and no more than half the machine's processors."""
    return max(1, min(JOBS, (os.cpu_count() or 1) // 2))


def _length(scenario: Path) -> int:
    """How many steps a scenario's script has: its replay's length, near enough to order by."""
    from gpx_to_trip_tools import grade_run, replay_scenario

    definition = grade_run.load_scenario(scenario / "scenario.json")
    return len(replay_scenario.steps_of(scenario / definition["script"]))


def at_once(ref: str, names: list[str], scratch: Path) -> dict[str, dict[str, Any]]:
    """Each side's worker rows, every scenario and version in a process of its own, ``jobs`` at a time.

    The longest scenarios start first, so none is left to run alone at the
    end. A worker that fails is its scenario's error on that side; the others
    are still replayed. The two sides' work folders have names of one length,
    as in ``rounds``: a brief's bytes count its path.
    """
    folders = {ref: scratch / "a", WORKTREE: scratch / "b"}
    roots = {}
    for side, folder in folders.items():
        folder.mkdir()
        roots[side] = _source(side, folder)

    def one(task: tuple[str, str]) -> dict[str, Any]:
        side, name = task
        try:
            rows, _ = run_version(roots[side], [name], folders[side] / "w0")
        except (OSError, ValueError) as error:
            return {name: {"run": None, "held": False, "error": str(error)}}
        return rows

    longest = sorted(names, key=lambda name: -_length(REPO / SCENARIOS / name))
    tasks = [(side, name) for name in longest for side in folders]
    out: dict[str, dict[str, Any]] = {side: {} for side in folders}
    with ThreadPoolExecutor(jobs()) as pool:
        for (side, _), rows in zip(tasks, pool.map(one, tasks), strict=True):
            out[side].update(rows)
    return out


# --- the comparison -------------------------------------------------------------------


def documents(run: Path) -> dict[str, str]:
    """The JSON and ``.md`` documents a run's rows list, by path to kind; no raw answers."""
    from gpx_to_trip_tools import grade_run

    rows = grade_run.Run(run).rows
    return {
        path: row["kind"]
        for path, row in rows.items()
        if path.endswith((".json", ".md")) and row["kind"] not in ("raw", "prefetch-raw")
    }


def text_differences(old: str, new: str) -> list[str]:
    """Where two texts differ, a line each: ``12: - was`` and ``12: + is``, by line number."""
    old_lines, new_lines = old.splitlines(), new.splitlines()
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    out = []
    for group in matcher.get_grouped_opcodes(0):
        for tag, i1, i2, j1, j2 in group:
            if tag == "equal":
                continue
            out += [f"{i + 1}: - {old_lines[i]}" for i in range(i1, i2)]
            out += [f"{j + 1}: + {new_lines[j]}" for j in range(j1, j2)]
    return out


def read_through(spec: str) -> tuple[str, Any]:
    """``KIND=MODULE:CLASS`` as the kind and the working tree's model class it names."""
    kind, _, target = spec.partition("=")
    module, _, name = target.partition(":")
    if not (kind and module and name):
        raise ValueError(f"--read-through {spec!r} is not KIND=MODULE:CLASS")
    return kind, getattr(importlib.import_module(module), name)


def _through(model: Any, value: Any) -> Any:
    """``value`` as the model reads and writes it; a value the model refuses, the refusal."""
    try:
        return model.model_validate(value).model_dump(mode="json")
    except ValueError as error:  # pydantic's ValidationError is one
        return {"<unreadable>": f"{model.__name__}: {str(error).splitlines()[0]}"}


def compare(
    before: Path,
    after: Path,
    through: Mapping[str, Any] | None = None,
    width: int | None = 80,
    places: Sequence[str] = (),
) -> dict[str, list[str]]:
    """Each document that differs between two runs of one scenario, with where.

    ``through`` maps a document kind to the model both sides' documents of it
    are read through first; a JSON value is cut at ``width`` characters, None
    keeping it whole; ``places`` are paths normalised as the runs' names are.
    """
    from gpx_to_trip_tools import replay_scenario

    names = (before.name, after.name, *places)
    old, new = documents(before), documents(after)
    found: dict[str, list[str]] = {}
    for path in sorted(set(old) & set(new)):
        a = (before / path).read_text(encoding="utf-8")
        b = (after / path).read_text(encoding="utf-8")
        if path.endswith(".md"):
            lines = text_differences(
                replay_scenario._normalised(a, names), replay_scenario._normalised(b, names)
            )
        else:
            a, b = json.loads(a), json.loads(b)
            model = (through or {}).get(new[path])
            if model is not None:
                a, b = _through(model, a), _through(model, b)
            lines = replay_scenario.differences(
                replay_scenario._normalised(a, names),
                replay_scenario._normalised(b, names),
                width=width,
            )
        if lines:
            found[path] = lines
    for path in sorted(set(old) - set(new)):
        found[path] = ["only before"]
    for path in sorted(set(new) - set(old)):
        found[path] = ["only after"]
    return dict(sorted(found.items()))


def compare_responses(
    before: Path, after: Path, names: Sequence[str], width: int | None = 80
) -> dict[str, list[str]]:
    """Each step whose response differs between two replays, as ``responses/<seq>-<command>``.

    The whole response, envelope and data, normalised as a document is, by
    ``names``: the runs' names, each side's root and work folder. A step only
    one side replayed is ``only before`` or ``only after``.
    """
    from gpx_to_trip_tools import replay_scenario

    old = {p.stem: p for p in before.glob("*.json")}
    new = {p.stem: p for p in after.glob("*.json")}
    found: dict[str, list[str]] = {}
    for step in sorted(set(old) & set(new)):
        a, b = (
            replay_scenario._normalised(json.loads(p.read_text(encoding="utf-8")), tuple(names))
            for p in (old[step], new[step])
        )
        lines = replay_scenario.differences(a, b, width=width)
        if lines:
            found[f"{RESPONSES}/{step}"] = lines
    for step in sorted(set(old) - set(new)):
        found[f"{RESPONSES}/{step}"] = ["only before"]
    for step in sorted(set(new) - set(old)):
        found[f"{RESPONSES}/{step}"] = ["only after"]
    return dict(sorted(found.items(), key=lambda item: _step_order(item[0])))


def _step_order(path: str) -> tuple[int, str]:
    """``responses/<seq>-<command>`` in the script's order."""
    seq, _, command = path.rpartition("/")[2].partition("-")
    return (int(seq) if seq.isdigit() else 0, command)


def expectation(pattern: str) -> tuple[str, str]:
    """``[DOC::]LINE`` as a document pattern and a line pattern; every document without ``::``."""
    document, sep, line = pattern.rpartition("::")
    return (document if sep else "*"), line


def sift(
    found: Mapping[str, list[str]], expected: Sequence[str], hits: dict[str, int]
) -> tuple[dict[str, list[str]], int]:
    """``found`` less the lines an expected pattern matches: what is left, and how many went.

    ``hits`` counts, per pattern, the lines it matched, over every call.
    """
    parsed = [(pattern, *expectation(pattern)) for pattern in expected]
    left: dict[str, list[str]] = {}
    gone = 0
    for path, lines in found.items():
        kept = []
        for line in lines:
            match = next(
                (
                    p
                    for p, doc, text in parsed
                    if fnmatch.fnmatchcase(path, doc) and fnmatch.fnmatchcase(line, text)
                ),
                None,
            )
            if match is None:
                kept.append(line)
            else:
                hits[match] = hits.get(match, 0) + 1
                gone += 1
        if kept:
            left[path] = kept
    return left, gone


def changed_key(path: str, line: str) -> str:
    """What a difference's line is grouped by: the last key of its path, list positions dropped.

    A text document's lines are one group, and so are the documents and steps
    one side lacks; a value with no key above it is ``(whole)``.
    """
    if line in ("only before", "only after"):
        return f"({line})"
    if path.endswith(".md"):
        return "(text)"
    where = re.sub(r"\[\d+\]", "", line.partition(": ")[0])
    return where.rpartition("/")[2] or "(whole)"


def grouped(
    scenarios: Mapping[str, Mapping[str, Any]], kinds: Mapping[str, Mapping[str, str]]
) -> list[dict[str, Any]]:
    """The differences of every scenario by the key that changed, the most lines first.

    ``kinds`` is each scenario's documents by path to kind; a response's kind
    is its command's.
    """
    rows: dict[str, dict[str, Any]] = {}
    for name, scenario in scenarios.items():
        found = {**(scenario["documents"] or {}), **(scenario["responses"] or {})}
        for path, lines in found.items():
            if path.startswith(f"{RESPONSES}/"):
                kind = f"{_step_order(path)[1]} response"
            else:
                kind = kinds[name][path]
            for line in lines:
                key = changed_key(path, line)
                row = rows.setdefault(
                    key,
                    {
                        "key": key,
                        "kinds": set(),
                        "lines": 0,
                        "scenarios": set(),
                        "example": f"{name} {path} {line}",
                    },
                )
                row["kinds"].add(kind)
                row["scenarios"].add(name)
                row["lines"] += 1
    return [
        {**row, "kinds": sorted(row["kinds"]), "scenarios": sorted(row["scenarios"])}
        for row in sorted(rows.values(), key=lambda row: (-row["lines"], row["key"]))
    ]


def times(run: Path) -> dict[str, float]:
    """Per command, the summed ``duration_ms`` of the run's calls."""
    out: dict[str, float] = defaultdict(float)
    events = run / "events.jsonl"
    for line in events.read_text(encoding="utf-8").splitlines() if events.is_file() else []:
        event = json.loads(line)
        if event.get("kind") == "tool_call":
            out[event.get("command", "?")] += float(event.get("duration_ms") or 0.0)
    return out


def report(
    ref: str,
    before: dict[str, Any],
    after: dict[str, Any],
    expected: Sequence[str] = (),
    through: Mapping[str, Any] | None = None,
    repeated: Sequence[Mapping[str, Any]] = (),
    width: int | None = 80,
) -> dict[str, Any]:
    """Per scenario what differs and whether each version held, and the differences by key.

    ``before`` and ``after`` are the first round's rows; ``repeated``, every
    round as ``rounds`` returns them, gives each command's median time and the
    whole replays' times. Without it there are no times: replays run together
    have none worth reading.
    """
    scenarios: dict[str, Any] = {}
    kinds: dict[str, dict[str, str]] = {}
    hits = {pattern: 0 for pattern in expected}
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name) or {}, after.get(name) or {}
        sides = ((ref, a), (WORKTREE, b))
        row: dict[str, Any] = {
            "new": bool(a.get("absent")),
            "held": {side: v.get("held", False) for side, v in sides if not v.get("absent")},
            "errors": {side: v["error"] for side, v in sides if v.get("error")},
            "first_failing": {
                side: v["first_failing"] for side, v in sides if v.get("first_failing")
            },
            "properties_failed": {
                side: v["properties_failed"] for side, v in sides if v.get("properties_failed")
            },
            "documents": None,
            "responses": None,
            "responses_compared": False,
            "expected": 0,
        }
        if a.get("run") and b.get("run"):
            runs = Path(a["run"]), Path(b["run"])
            kinds[name] = {**documents(runs[0]), **documents(runs[1])}
            places = [*(a.get("places") or []), *(b.get("places") or [])]
            found = compare(*runs, through, width, places)
            row["documents"], row["expected"] = sift(found, expected, hits)
            if a.get("whole") and b.get("whole"):
                folders = [Path(v["places"][1]) / RESPONSES for v in (a, b)]
                names = (runs[0].name, runs[1].name, *places)
                responded = compare_responses(*folders, names, width)
                row["responses"], gone = sift(responded, expected, hits)
                row["responses_compared"] = True
                row["expected"] += gone
        scenarios[name] = row
    sides = (ref, WORKTREE)
    per_round = [_command_times(r[ref][0], r[WORKTREE][0]) for r in repeated]
    commands = {command for totals in per_round for command in totals}
    medians = {
        command: [
            statistics.median(totals.get(command, (0.0, 0.0))[side] for totals in per_round)
            for side in (0, 1)
        ]
        for command in commands
    }
    return {
        "ref": ref,
        "grouped": grouped(scenarios, kinds),
        "scenarios": scenarios,
        "expected": hits,
        "read_through": {kind: model.__name__ for kind, model in (through or {}).items()},
        "repeat": len(repeated),
        "time_ms": {
            command: {ref: round(a, 1), WORKTREE: round(b, 1)}
            for command, (a, b) in sorted(medians.items(), key=lambda item: -item[1][0])
        },
        "process_s": {
            side: {
                measure: [round(r[side][1][measure], 2) for r in repeated]
                for measure in ("wall_s", "cpu_s")
            }
            for side in sides
        }
        if repeated
        else {},
    }


def _command_times(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, list[float]]:
    """Per command the summed time in each version, over the scenarios both replayed."""
    totals: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for name in set(before) & set(after):
        runs = ((before[name] or {}).get("run"), (after[name] or {}).get("run"))
        if not all(runs):
            continue
        for side, run in enumerate(runs):
            for command, ms in times(Path(run)).items():
                totals[command][side] += ms
    return totals


def passed(result: dict[str, Any]) -> bool:
    """No document or response differs beyond the expected and every version held.

    A new scenario is held; responses a side could not give whole are not compared.
    """
    return all(
        all(row["held"].values())
        and (row["new"] or (row["documents"] == {} and not row.get("responses")))
        for row in result["scenarios"].values()
    )


def _failing_line(side: str, step: Mapping[str, Any]) -> str:
    broken = f"; {'; '.join(step['broken'])}" if step["broken"] else ""
    return (
        f"  - {side} first fails at step {step['seq']} `{step['command']}`: recorded "
        f"{step['recorded']}, returned {step['status']}{broken}: {step['message'][:160]}"
    )


def _table(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    """The differences by key as a table; nothing where there is none."""
    if not rows:
        return []
    lines = ["| Changed | In | Lines | Scenarios | Example |", "|---|---|---:|---:|---|"]
    for row in rows:
        example = row["example"][:EXAMPLE].replace("|", "\\|").replace("`", "'")
        lines.append(
            f"| {row['key']} | {', '.join(row['kinds'])} | {row['lines']} | "
            f"{len(row['scenarios'])} | `{example}` |"
        )
    return [*lines, ""]


def render(result: dict[str, Any], full: bool = False) -> str:
    """The report as text; ``full`` adds each scenario's own list of differences."""
    ref = result["ref"]
    lines = [f"## The working tree against {ref}", "", *_table(result["grouped"])]
    for name, row in result["scenarios"].items():
        held = ", ".join(
            f"{side} {'held' if ok else 'did not hold'}" for side, ok in row["held"].items()
        )
        docs = row["documents"]
        responses = row.get("responses") or {}
        hidden = f"; {row['expected']} expected lines left out" if row["expected"] else ""
        if not row.get("responses_compared") and docs is not None:
            hidden += "; responses not compared, a side answered with its short view"
        if row["new"]:
            lines.append(f"- **{name}**: new, not at {ref} ({held})")
        elif docs is None:
            lines.append(f"- **{name}**: not compared ({held}): {row['errors']}")
        elif not docs and not responses:
            lines.append(f"- **{name}**: no document or response differs ({held}{hidden})")
        else:
            lines.append(
                f"- **{name}**: {len(docs)} documents and {len(responses)} responses differ "
                f"({held}{hidden})"
            )
        for side, step in row["first_failing"].items():
            lines.append(_failing_line(side, step))
        for side, failed in row["properties_failed"].items():
            lines.append(f"  - {side}: properties failed: {', '.join(failed)}")
        for path, where in {**(docs or {}), **responses}.items() if full else ():
            shown = where[:TEXT_LINES] if path.endswith(".md") else where[:3]
            more = f" (+{len(where) - len(shown)})" if len(where) > len(shown) else ""
            if path.endswith(".md"):
                lines.append(f"  - `{path}`{more}:")
                lines += [f"    `{line[:160]}`" for line in shown]
            else:
                lines.append(f"  - `{path}`: {'; '.join(shown)}{more}")
    if result["expected"]:
        lines += ["", "Expected differences:", ""]
        for pattern, n in result["expected"].items():
            lines.append(f"- `{pattern}`: " + (f"{n} lines" if n else "matched nothing"))
    if result["read_through"]:
        read = ", ".join(f"{kind} as {model}" for kind, model in result["read_through"].items())
        lines += ["", f"Read through the working tree's models: {read}."]
    n = result["repeat"]
    if not n:
        return "\n".join([*lines, ""])
    if n > 1:
        lines += ["", f"Times are the median of {n} replays each, the two versions alternating."]
    for measure, label in (("wall_s", "wall"), ("cpu_s", "CPU")):
        shown = []
        for side, row in result["process_s"].items():
            values = row[measure]
            spread = f" ({min(values):.1f}–{max(values):.1f})" if len(values) > 1 else ""
            shown.append(f"{side} {statistics.median(values):.1f} s{spread}")
        lines.append(f"- The whole replay, {label}: {'; '.join(shown)}")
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
    parser.add_argument(
        "--expect",
        action="append",
        default=[],
        metavar="[DOC::]LINE",
        help="A difference the change makes: a pattern over its line, optionally its documents.",
    )
    parser.add_argument(
        "--read-through",
        action="append",
        default=[],
        metavar="KIND=MODULE:CLASS",
        help="Read both sides' documents of KIND through the working tree's model first.",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=None,
        metavar="N",
        help="For time: each version N times, one after another; the times are the medians.",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Each scenario's list of differences too, its values whole, not cut at 80 characters.",
    )
    parser.add_argument("--json", action="store_true", help="The whole report as JSON.")
    parser.add_argument("--worker", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--work", type=Path, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker is not None:
        # This version's package before any other; the environment's own
        # packages (pydantic) stay importable under -I.
        sys.path.insert(0, str(args.worker / "src"))
        scenarios = [args.worker / SCENARIOS / name for name in args.scenario or []]
        print(json.dumps(worker(scenarios, args.work, args.worker)))
        return 0
    names = args.scenario or sorted(
        p.parent.name for p in (REPO / SCENARIOS).glob("*/scenario.json")
    )
    if args.repeat is not None and args.repeat < 1:
        print("replay_versions: --repeat must be at least 1", file=sys.stderr)
        return 1
    missing = [name for name in names if not (REPO / SCENARIOS / name / "scenario.json").is_file()]
    if missing:
        print(f"replay_versions: no such scenario: {', '.join(missing)}", file=sys.stderr)
        return 1
    try:
        through = dict(read_through(spec) for spec in args.read_through)
        with tempfile.TemporaryDirectory(prefix="replay-versions-") as scratch:
            if args.repeat is None:
                done = []
                first = at_once(args.ref, names, Path(scratch))
            else:
                done = rounds(args.ref, names, Path(scratch), args.repeat)
                first = {side: rows for side, (rows, _) in done[0].items()}
            result = report(
                args.ref,
                first[args.ref],
                first[WORKTREE],
                args.expect,
                through,
                done,
                None if args.full else 80,
            )
    except (
        OSError,
        ValueError,
        ImportError,
        AttributeError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"replay_versions: {error}", file=sys.stderr)
        return 1
    text = json.dumps(result, ensure_ascii=False, indent=1) if args.json else None
    print(text or render(result, full=args.full))
    return 0 if passed(result) else 3


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
