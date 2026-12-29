"""What a page needs from a runner: the question, progress, a late change, a stale click."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
from nodes import Steps
from procedure import CHANGED
from spike import RUNNERS, compare
from spike import runner as module

from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run

HERE = Path(__file__).parent
SCENARIO = "multi-day-alt"
# Runners whose position is the run's own documents, not a record beside them.
FROM_THE_RUN = ("loop", "dbos-turns")


def command(name: str, *words: str, work: Path, scenario: str = SCENARIO, **env: str):
    argv = [sys.executable, "spike.py", *words, "--runner", name, "--scenario", scenario]
    return subprocess.Popen(
        [*argv, "--work", str(work)],
        cwd=HERE,
        env={**os.environ, **env},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def said(process) -> object:
    out, err = process.communicate(timeout=90)
    assert process.returncode == 0, err
    return json.loads(out)


@pytest.mark.parametrize("name", RUNNERS)
def test_another_process_reads_the_question_and_the_progress(name, tmp_path):
    asked = said(command(name, "start", work=tmp_path))
    assert said(command(name, "pending", work=tmp_path)) == asked
    run = Steps(SCENARIO, tmp_path).run
    answering, seen = command(name, "answer", "0", work=tmp_path), set()
    while answering.poll() is None:
        seen.add(len(open_run(run).documents()))
        time.sleep(0.01)
    assert said(answering) == "done"
    # Documents appear one by one: a page can follow the folder on any runner.
    assert len(seen) >= 3
    assert said(command(name, "pending", work=tmp_path)) == "nothing"


def change_night_one(steps: Steps) -> None:
    """The rider changes night 1 after the selection: the request amended, a lock released."""
    old, new = "Day 1 ends in Kostkowice", "Day 1 ends in Rzędkowice"
    words = "make night 1 Rzędkowice instead"
    readings = json.loads((steps.run / "stops/readings.json").read_text("utf-8"))
    changed = {"candidate_id": candidate_id("locked_decisions", new)}
    readings["readings"][0] = {**changed, "settlement": "Rzędkowice", "day": 1}
    draft = {
        "request": {"locked_decisions": [new, "Day 2 ends in Olkusz"]},
        "quotes": {"locked_decisions": {new: [words]}},
        "released": [{"line": old, "words": words}],
    }
    write = {"drafts/change.json": draft, "stops/readings.json": readings}
    steps.record_answer({"write": write})
    steps.save_request("drafts/change.json")


@pytest.mark.parametrize("name", RUNNERS)
def test_only_a_position_read_from_the_run_sees_a_late_change(name, tmp_path):
    steps = Steps(SCENARIO, tmp_path)
    steps.setup()
    module(name).advance(steps)
    assert module(name).advance(steps, steps.answer(0)) is None
    change_night_one(steps)
    assert module(name).advance(steps) is None
    run = open_run(steps.run)
    stages = run.read_json(run.latest_document("stages")["path"])
    first_night = stages["variants"][0]["days"][0]["overnight"]["area"]
    assert first_night == ("Rzędkowice" if name in FROM_THE_RUN else "Kostkowice")


@pytest.mark.parametrize("name", RUNNERS)
def test_every_runner_takes_an_answer_to_an_earlier_question(name, tmp_path):
    """A second tab's click: refusing it takes a question id of ours, on any runner."""
    steps = Steps("multi-day", tmp_path)
    steps.setup()
    module(name).advance(steps)
    module(name).advance(steps, steps.answer(0))
    before = len(open_run(steps.run).documents())
    module(name).advance(steps, steps.answer(0))
    assert len(open_run(steps.run).documents()) >= before
    proposed = [json.loads(x)["node"] for x in (steps.work / "trace.jsonl").open(encoding="utf-8")]
    assert proposed.count("propose") == 3


@pytest.mark.parametrize("name", RUNNERS)
def test_a_step_added_to_the_code_during_a_pause(name, tmp_path):
    """The replaying engines run the pause's past again, now with one step more in it."""
    said(command(name, "start", work=tmp_path))
    answering = command(name, "answer", "0", work=tmp_path, **{CHANGED: "1"}, PROTOTYPE_LIMIT_S="5")
    _, err = answering.communicate(timeout=90)
    trace = [json.loads(x)["node"] for x in (tmp_path / "trace.jsonl").open(encoding="utf-8")]
    found = compare(Steps(SCENARIO, tmp_path))
    if name == "dbos":
        assert answering.returncode != 0
        assert "Check that your workflow is deterministic" in err
        # The workflow has ended in an error: the run cannot go on in it.
        assert said(command(name, "pending", work=tmp_path)) == "nothing"
    elif name == "functional":
        # No error: the saved proposal is not recognised, and the step runs again.
        assert trace.count("propose") == 3
        assert "events.jsonl" in found
    else:
        assert found == {}


@pytest.mark.parametrize("name", ["dbos", "dbos-turns"])
def test_a_new_version_finishes_a_pause_only_when_nothing_waits_in_dbos(name, tmp_path):
    said(command(name, "start", work=tmp_path))
    env = {"PROTOTYPE_VERSION": "2", "PROTOTYPE_LIMIT_S": "5"}
    answering = command(name, "answer", "0", work=tmp_path, **env)
    answering.communicate(timeout=90)
    assert (answering.returncode == 0) == (name == "dbos-turns")
    if name == "dbos":
        # Nothing says so: the question is still shown, its answer taken and unused.
        assert said(command(name, "pending", work=tmp_path)) != "nothing"
