"""The procedure steps both runners share, each one command of the package.

WRONG WAY, ON PURPOSE. A node calls the command line in-process, as the replay
does, because no command has a typed entry yet. It pays for argument parsing,
reads its answer back out of printed JSON, and passes drafts as files. Good
enough to explore an orchestration; not a pattern to build on.

A recorded scenario stands in for everything outside these steps: the run up to
the first proposal is replayed, the rider's answers are the recorded drafts, and
so is the selection's prose.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mapper
import time_machine

from gpx_to_trip.cli import main as cli_main
from gpx_to_trip.recorded import ENVIRONMENT
from gpx_to_trip.runs import open_run

REPO = Path(__file__).resolve().parents[2]
SCENARIOS = REPO / "tests/fixtures/scenarios"

# `before:NODE` or `after:NODE`: end the process there, as a crash would.
CRASH = "PROTOTYPE_CRASH"


def repository_script(name: str):
    """A module of the repository's `scripts/testing/`, by name."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, REPO / f"scripts/testing/{name}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


@dataclass(frozen=True)
class Recorded:
    """Which steps of a scenario's script are the setup, the rider's answers and the selection."""

    setup_until: int
    # A split asked about: one step. The nights chosen: save-request, then resolve-stops.
    answers: tuple[tuple[int, ...], ...]
    select: int


RECORDED = {
    "multi-day-alt": Recorded(17, ((19, 20),), 22),
    # Five splits proposed before the nights: the loop back to the pause. In the
    # recorded run several were the planner's own tries, not one rider message each.
    "multi-day": Recorded(18, ((20,), (21,), (22,), (24,), (26,), (33, 34)), 36),
}


class Steps:
    """One run's nodes. Holds where things are, never where the procedure is."""

    def __init__(self, scenario: str, work: Path, decider: mapper.Decider | None = None):
        self.decider = decider
        self.scenario = scenario
        self.work = work.resolve()
        self.recorded = RECORDED[scenario]
        self.folder = SCENARIOS / scenario
        self.replay = repository_script("replay_scenario")
        script = json.loads((self.folder / "script.json").read_text("utf-8"))
        self.script = {step["seq"]: step for step in script["steps"]}
        self.start = self.replay.recorded_start(
            json.loads((self.folder / "scenario.json").read_text("utf-8"))
        )

    # --- the recording's side -----------------------------------------------------

    def setup(self) -> None:
        """The run up to the first proposal: route, request, discovery, named stops."""
        self.replay.replay(self.folder, self.work, until=self.recorded.setup_until)

    @property
    def run(self) -> Path:
        [run] = [p for p in (self.work / "runs").iterdir() if p.is_dir()]
        return run

    def answer(self, index: int) -> dict[str, Any]:
        """The rider's ``index``-th recorded answer, its drafts by where the run keeps them."""
        drafts = [self.script[seq]["place"] for seq in self.recorded.answers[index]]
        kind = "nights" if len(drafts) == 2 else "split"
        return {
            "kind": kind,
            "place": {to: source for one in drafts for to, source in one.items()},
            "draft": next(iter(drafts[0])),
        }

    def _place(self, files: dict[str, str]) -> None:
        for relative, source in files.items():
            target = self.run / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(self.folder / source, target)

    # --- the nodes ----------------------------------------------------------------

    def question(self) -> dict[str, Any]:
        """What the pause shows: a pointer into the run, not a copy of the proposal."""
        proposal = open_run(self.run).latest_document("stages")["path"]
        return {"ask": "Which nights?", "proposal": proposal}

    def next_step(self) -> str:
        """The step the run's documents ask for: which newest one was derived from which."""
        run = open_run(self.run)

        def newest(kind: str) -> dict[str, Any]:
            return run.latest_document(kind) or {"path": None, "derived_from": []}

        request, stops = newest("request-record"), newest("stop-candidates")
        stages, selection = newest("stages"), newest("selection")
        if request["path"] not in stops["derived_from"]:
            return "resolve"
        if stops["path"] not in stages["derived_from"]:
            return "propose"
        if stages["path"] in selection["derived_from"]:
            return "done"
        record = json.loads((run.path / request["path"]).read_text("utf-8"))
        nights = [d for d in record["request"].get("locked_decisions") or [] if " ends in " in d]
        return "select" if nights else "ask"

    def record_answer(self, answer: dict[str, Any]) -> None:
        """The answer's drafts put in the run: recorded files, or what the model node wrote."""
        self._place(answer.get("place") or {})
        for relative, content in (answer.get("write") or {}).items():
            target = self.run / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(content, ensure_ascii=False, indent=1), "utf-8")

    def map_message(self, answer: dict[str, Any]) -> dict[str, Any]:
        """The rider's free text as an answer of kind `nights`, or of kind `escalate`."""
        run = open_run(self.run)
        proposal = run.read_json(run.latest_document("stages")["path"])
        request = run.read_json(run.latest_document("request-record")["path"])["request"]
        areas, message = proposal["areas"], answer["message"]
        question = mapper.NightsQuestion(answer["before"], message, areas, proposal["day_counts"])
        decision = mapper.decide(self.decider, question)
        mapped, refused = decision.mapped, decision.refused
        row = {"node": "map_message", "pid": os.getpid(), "ms": round(decision.wall_s * 1000)}
        row |= {"by": decision.by, "status": "escalate" if refused else "ok", "message": refused}
        self._write_trace(row)
        if refused:
            return {"kind": "escalate", "why": refused, "message": message}
        readings = run.read_json("stops/readings.json")
        amendment, pinned = mapper.drafts(mapped, message, areas, request, readings)
        draft = "drafts/amendment-nights.json"
        return {
            "kind": "nights",
            "write": {draft: amendment, "stops/readings.json": pinned},
            "draft": draft,
            "leftover": mapped.leftover,
        }

    def propose(self, splits: str | None = None) -> None:
        extra = ["--splits", str(self.run / splits)] if splits else []
        self._call("propose", ["propose-stages", *extra])

    def save_request(self, draft: str) -> None:
        self._call("save_request", ["save-request", str(self.run / draft), "--amend"])

    def resolve(self) -> None:
        self._call("resolve", ["resolve-stops", str(self.run / "stops/readings.json")])

    def select(self) -> None:
        place = self.script[self.recorded.select]["place"]
        self._place(place)
        self._call("select", ["select-variant", str(self.run / next(iter(place)))])

    def added_later(self) -> None:
        """A step the next version of the procedure has and the last did not."""
        self._write_trace({"node": "added_later", "pid": os.getpid()})

    def _call(self, node: str, argv: list[str]) -> None:
        if os.environ.get(CRASH) == f"before:{node}":
            os._exit(9)
        out = io.StringIO()
        began = time.perf_counter()
        # The recording's clock covers the command only: the engines order and
        # time their own records, so a clock set back would mislead them.
        os.environ[ENVIRONMENT] = str(self.work / "recordings")
        with (
            contextlib.chdir(REPO),
            time_machine.travel(self.start, tick=True),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
            contextlib.suppress(SystemExit),
        ):
            cli_main([*argv, "--run", str(self.run)], full=True)
        envelope = json.loads(out.getvalue())
        self._trace(node, envelope, time.perf_counter() - began)
        if envelope["status"] == "error":
            raise RuntimeError(f"{node}: {envelope['message']}")
        if os.environ.get(CRASH) == f"after:{node}":
            os._exit(9)

    def _trace(self, node: str, envelope: dict[str, Any], seconds: float) -> None:
        """One line per node, for a developer: what ran, in which process, how long."""
        row = {
            "node": node,
            "pid": os.getpid(),
            "ms": round(seconds * 1000, 1),
            "status": envelope["status"],
            "message": envelope["message"][:120],
        }
        self._write_trace(row)

    def _write_trace(self, row: dict[str, Any]) -> None:
        with (self.work / "trace.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
