"""L1: a recorded correction taken by its separate commands and by one ``apply-change`` (D-122).

A scenario is replayed once, the run kept as it stood before each of its
corrections. The round from there (the amendment, the stops, the proposal, the
choice, the rankings) runs twice on copies: as recorded, and as one draft of
the same parts. Both leave the same documents, over the same inputs.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from helpers.cli_helpers import _run
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.runs import open_run
from gpx_to_trip_tools import extract_scenario, replay_scenario

ROUND = (
    "save-request",
    "resolve-stops",
    "settle-stop",
    "propose-stages",
    "select-variant",
    "rank-candidates",
)
# What differs by design: when and from which draft a document was written.
_OWN = {"created_at", "run_id", "version"}


def _rounds(scenario: str) -> list[list[dict]]:
    """Each correction's steps in the script, in order, up to the first that is no step of a round."""
    steps = json.loads((FIXTURES / "scenarios" / scenario / "script.json").read_text())["steps"]
    rounds: list[list[dict]] = []
    open_ = False
    for step in steps:
        if step["command"] == "save-request" and "--amend" in step["argv"]:
            rounds.append([step])
            open_ = True
        elif open_ and step["command"] in ROUND:
            rounds[-1].append(step)
        else:
            open_ = False
    whole = {"save-request", "resolve-stops", "propose-stages"}
    return [r for r in rounds if whole <= {s["command"] for s in r}]


CASES = [
    pytest.param(name, steps, id=f"{name}-{steps[0]['seq']}")
    for name in ("multi-day", "route-1")
    for steps in _rounds(name)
]


def _argument(step: dict, scenario: Path) -> dict:
    """The JSON a step's file argument holds."""
    source = next(iter((step.get("place") or {}).values()), None)
    if source is None:
        source = step["argv"][1].removeprefix("{scenario}/")
    return json.loads((scenario / source).read_text(encoding="utf-8"))


def _draft(steps: list[dict], scenario: Path, before: dict) -> dict:
    """The round's drafts as one request-change, each line named by its words."""
    by_command = {s["command"]: s for s in steps}
    amendment = _argument(by_command["save-request"], scenario)
    lines = {}
    for request in (before, amendment["request"]):
        for field in ("mandatory_stops", "locked_decisions"):
            for line in request.get(field) or []:
                lines[candidate_id(field, line)] = {"field": field, "line": line}
    draft: dict = {"amendment": amendment}
    readings = _argument(by_command["resolve-stops"], scenario)["readings"]
    draft["readings"] = [
        {**lines[r["candidate_id"]], **{k: v for k, v in r.items() if k != "candidate_id"}}
        for r in readings
        if r["candidate_id"] in lines
    ]
    settled = []
    for step in steps:
        if step["command"] == "settle-stop":
            _, line, option, value, *_ = step["argv"]
            key = option.removeprefix("--")
            settled.append({**lines[line], key: float(value) if key == "position" else value})
    draft["settled"] = settled
    if "select-variant" in by_command:
        draft["selection"] = _argument(by_command["select-variant"], scenario)
    draft["rank_days"] = [
        int(s["argv"][s["argv"].index("--day") + 1]) if "--day" in s["argv"] else 1
        for s in steps
        if s["command"] == "rank-candidates"
    ]
    RequestChange.model_validate(draft)
    return draft


def _written(run: Path, before: int) -> list[tuple]:
    """Each document written since, less what is its own: its kind, path, inputs and content."""
    opened = open_run(run)
    rows = opened.documents()[before:]

    def content(row: dict) -> object:
        value = opened.read_json(row["path"])
        return (
            {k: v for k, v in value.items() if k not in _OWN} if isinstance(value, dict) else value
        )

    return [(r["kind"], r["path"], r.get("derived_from"), content(r)) for r in rows]


@pytest.fixture(scope="module")
def states(tmp_path_factory):
    """Each round's run as it stood before its correction, a scenario replayed once."""
    copies: dict[tuple[str, int], Path] = {}

    def of(scenario: str, seq: int) -> Path:
        if (scenario, seq) not in copies:
            work = tmp_path_factory.mktemp(scenario)
            wanted = {steps[0]["seq"] for steps in _rounds(scenario)}

            def keep(step: int, run: Path) -> None:
                if step in wanted:
                    copies[scenario, step] = work / str(step) / run.name
                    shutil.copytree(run, copies[scenario, step])

            folder = FIXTURES / "scenarios" / scenario
            replay_scenario.replay(folder, work / "whole", until=max(wanted), before=keep)
        return copies[scenario, seq]

    return of


@pytest.mark.parametrize(("scenario", "steps"), CASES)
def test_one_call_leaves_the_documents_the_separate_commands_leave(
    scenario, steps, states, tmp_path, capsys, monkeypatch
):
    folder = FIXTURES / "scenarios" / scenario
    before = states(scenario, steps[0]["seq"])
    held = len(open_run(before).documents())
    row = open_run(before).latest_document("request-record")
    request = open_run(before).read_json(row["path"])["request"]
    apart, together, rebuilt = (
        tmp_path / name / before.name for name in ("apart", "together", "rebuilt")
    )
    for copy in (apart, together, rebuilt):
        shutil.copytree(before, copy)
    monkeypatch.chdir(REPO_ROOT)

    for step in _in_order(steps):
        for relative, source in (step.get("place") or {}).items():
            shutil.copy(folder / source, apart / relative)
        argv = [
            a.replace("{run}", str(apart)).replace("{scenario}", str(folder)) for a in step["argv"]
        ]
        _run(capsys, *argv)
    draft = tmp_path / "change.json"
    draft.write_text(json.dumps(_draft(steps, folder, request)), encoding="utf-8")
    _code, envelope = _run(capsys, "apply-change", str(draft), "--run", str(together))

    assert envelope["data"], envelope
    ended = envelope["data"]["stopped"]
    assert ended is None or "select-variant" not in {s["command"] for s in steps}, envelope
    assert _written(together, held) == _written(apart, held)

    # A scenario extracted from such a run rebuilds a draft that was not kept.
    recorded = extract_scenario.Recorded(together)
    draft.write_text(json.dumps(extract_scenario._rebuilt(recorded, recorded.calls[-1], "", 0)))
    _code, envelope = _run(capsys, "apply-change", str(draft), "--run", str(rebuilt))
    assert envelope["data"], envelope
    assert _written(rebuilt, held) == _written(together, held)


def _in_order(steps: list[dict]) -> list[dict]:
    """The steps once each in the chain's order: a round that proposed before resolving did it twice."""
    first = next(i for i, s in enumerate(steps) if s["command"] == "resolve-stops")
    return [s for i, s in enumerate(steps) if s["command"] != "propose-stages" or i > first]
