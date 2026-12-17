"""What the commands refuse, and say, when a document they read is unreadable or absent.

The CLI reads documents out of the run in about thirty places, each answering a
bad file with its own refusal code and wording. These tests pin that surface, so
a change to how a command reads a document shows as a difference in a code, an
exit code or a message rather than going unseen.

One replayed run (the ``route-1`` scenario, complete through the report) is the
base. A case copies it, overwrites the newest document of one kind with text
that is not JSON, and calls one command. The absent cases call the same
commands against a run that holds nothing.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest
from helpers.cli_helpers import _run
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass
from gpx_to_trip.prefetch import fetch
from gpx_to_trip.types.result import EXIT_INPUT_ERROR, EXIT_OK

_spec = importlib.util.spec_from_file_location(
    "replay_scenario", REPO_ROOT / "scripts" / "testing" / "replay_scenario.py"
)
replay_scenario = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("replay_scenario", replay_scenario)
_spec.loader.exec_module(replay_scenario)

SCENARIO = FIXTURES / "scenarios" / "route-1"
INPUTS = SCENARIO / "inputs"


def _argv(command: str, run: Path) -> list[str]:
    """One call of ``command`` that succeeds against the replayed run."""
    arguments = {
        "propose-stages": ["--buffer-minutes", "10"],
        "select-variant": [str(INPUTS / "066-selection-draft.json")],
        "save-research-plan": [str(INPUTS / "042-research-plan-draft.json")],
        "save-worker-result": [str(INPUTS / "044-research-services-plan-1.json")],
        "save-plan": [str(INPUTS / "068-plan-draft.json")],
        "validate-plan": [str(run / "plans" / "plan-v1.json")],
        "export-days": ["example/single-day.gpx"],
        "query-places": ["--stretches"],
        "resolve-stops": [str(INPUTS / "064-readings.json")],
    }
    return [command, *arguments.get(command, []), "--run", str(run)]


@pytest.fixture(scope="module")
def replayed_run(tmp_path_factory) -> Path:
    """The ``route-1`` scenario replayed once, offline, and left as the base of every case."""

    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    patch = pytest.MonkeyPatch()
    patch.setattr(overpass.urllib.request, "urlopen", refused)
    patch.setattr(fetch.urllib.request, "urlopen", refused)
    patch.setattr(fetch, "MIN_INTERVAL_S", 0.0)
    try:
        work = tmp_path_factory.mktemp("refusals")
        replayed = replay_scenario.replay(SCENARIO, work)
        assert not replayed.mismatched
        yield Path(replayed.run)
    finally:
        patch.undo()


@pytest.fixture
def recordings(monkeypatch, replayed_run):
    """Where the replayed run's recorded responses are, for a command that would fetch."""
    from gpx_to_trip.constants.network import ENVIRONMENT

    monkeypatch.setenv(ENVIRONMENT, str(replayed_run.parents[1] / "recordings"))


def _corrupted(base: Path, kind: str, target: Path) -> Path:
    """A copy of ``base`` whose newest document of ``kind`` is not JSON."""
    run = shutil.copytree(base, target)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    rows = [row for row in manifest["documents"] if row["kind"] == kind]
    (run / rows[-1]["path"]).write_text("{not json", encoding="utf-8")
    return run


def _first_error(envelope: dict) -> dict:
    return next(issue for issue in envelope["issues"] if issue["severity"] == "error")


READING = "Could not read"
STRUCTURE = "The input does not match the expected structure"

# (document that is not JSON, command that reads it, the error's code, how its message begins)
UNREADABLE = [
    ("places", "propose-stages", "places_unreadable", READING),
    ("places", "save-research-plan", "places_unreadable", READING),
    ("places", "merge-research", "places_unreadable", READING),
    ("places", "resolve-stops", "places_unreadable", READING),
    ("places", "rank-candidates", "selection_inputs_unreadable", READING),
    ("places", "save-plan", "selection_inputs_unreadable", READING),
    ("ranking", "prefetch-references", "ranking_unreadable", "Could not read the ranking"),
    ("ranking", "save-research-plan", "ranking_unreadable", "Could not read the ranking"),
    ("request-record", "propose-stages", "request_unreadable", "Could not read the request record"),
    ("request-record", "resolve-stops", "request_unreadable", "Could not read the request record"),
    (
        "request-record",
        "rank-candidates",
        "selection_inputs_unreadable",
        "Could not read what the selection",
    ),
    (
        "request-record",
        "save-plan",
        "selection_inputs_unreadable",
        "Could not read what the selection",
    ),
    ("route-bins", "propose-stages", "route_bins_unreadable", "Could not read the route-bins"),
    ("route-bins", "query-places", "route_bins_unreadable", READING),
    ("stages", "select-variant", "stages_unreadable", READING),
    (
        "stages",
        "rank-candidates",
        "selection_inputs_unreadable",
        "Could not read what the selection",
    ),
    (
        "selection",
        "rank-candidates",
        "selection_inputs_unreadable",
        "Could not read what the selection",
    ),
    ("selection", "save-plan", "selection_inputs_unreadable", "Could not read what the selection"),
    ("stop-candidates", "propose-stages", "stop_candidates_unreadable", READING),
    (
        "stop-candidates",
        "validate-plan",
        "stop_candidates_unreadable",
        "Could not read the stop candidates",
    ),
    (
        "stop-candidates",
        "resolve-stops",
        "stop_candidates_unreadable",
        "Could not read the previous stop candidates",
    ),
    ("merged-candidates", "save-plan", "research_unreadable", "Could not read the run's research"),
    ("merged-candidates", "query-research", "research_unreadable", "Could not read the research"),
    # These are read by the document's model before the command's own handling,
    # so what answers is the dispatcher's, not a code of the command's own.
    ("research-plan", "merge-research", "invalid_plan", STRUCTURE),
    ("worker-result", "merge-research", "invalid_plan", STRUCTURE),
    ("worker-result", "validate-plan", "invalid_plan", STRUCTURE),
    ("plan", "validate-plan", "invalid_plan", STRUCTURE),
]


@pytest.mark.parametrize(
    ("kind", "command", "code", "begins"),
    UNREADABLE,
    ids=[f"{kind}-{command}" for kind, command, _, _ in UNREADABLE],
)
def test_a_document_that_is_not_json_is_refused_with_the_commands_own_code(
    capsys, tmp_path, replayed_run, recordings, kind, command, code, begins
):
    run = _corrupted(replayed_run, kind, tmp_path / "run")

    exit_code, envelope = _run(capsys, *_argv(command, run))

    assert exit_code == EXIT_INPUT_ERROR
    assert envelope["status"] == "error"
    error = _first_error(envelope)
    assert error["code"] == code
    assert error["message"].startswith(begins), error["message"]


def test_the_commands_these_cases_corrupt_succeed_on_the_intact_run(
    capsys, tmp_path, replayed_run, recordings
):
    """The refusals above come from the corrupted document and from nothing else."""
    commands = sorted({command for _, command, _, _ in UNREADABLE} - {"save-worker-result"})
    for command in commands:
        run = shutil.copytree(replayed_run, tmp_path / command)
        exit_code, envelope = _run(capsys, *_argv(command, run))
        assert exit_code == EXIT_OK, (command, [i["code"] for i in envelope["issues"]])


# (command, the error's code, how its message begins) on a run that holds nothing.
ABSENT = [
    ("propose-stages", "request_missing", "This run holds no request record"),
    ("select-variant", "stages_missing", "This run holds no stage proposal"),
    ("rank-candidates", "ranking_without_selection", "This run holds no selection"),
    ("prefetch-references", "ranking_missing", "This run holds no ranking"),
    ("save-research-plan", "places_unreadable", "Could not read the discovered places"),
    ("merge-research", "no_worker_results", "No worker result is saved"),
    ("query-research", "research_missing", "This run holds no merged research"),
    ("save-plan", "request_missing", "This run holds no request record"),
    ("export-days", "boundaries_unknown", "This run holds no plan version"),
    ("query-places", "route_bins_missing", "This run holds no route-bins table"),
    ("resolve-stops", "request_missing", "This run holds no request record"),
    ("query-break", "selection_missing", "This run holds no selection"),
]


@pytest.mark.parametrize(
    ("command", "code", "begins"), ABSENT, ids=[command for command, _, _ in ABSENT]
)
def test_a_document_the_run_does_not_hold_is_refused_and_says_what_to_run_first(
    capsys, tmp_path, scratch_run, command, code, begins
):
    run = Path(scratch_run)
    argv = _argv(command, run)
    if command == "query-break":
        argv[1:1] = ["--break", "d1-meal-2.00h"]

    exit_code, envelope = _run(capsys, *argv)

    assert exit_code == EXIT_INPUT_ERROR
    error = _first_error(envelope)
    assert error["code"] == code
    assert error["message"].startswith(begins), error["message"]


def _deleted(base: Path, kind: str, target: Path) -> Path:
    """A copy of ``base`` whose newest document of ``kind`` is listed but no longer on disk."""
    run = shutil.copytree(base, target)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    rows = [row for row in manifest["documents"] if row["kind"] == kind]
    (run / rows[-1]["path"]).unlink()
    return run


# (command, extra arguments, document that is not JSON, the error's code, how its message begins)
UNREADABLE_BY_OTHER_ARGUMENTS = [
    (
        "query-places",
        ["--category", "food"],
        "places",
        "places_unreadable",
        "Could not read the pass",
    ),
    ("query-ranking", [], "ranking", "ranking_unreadable", "Could not read the ranking"),
    (
        "settle-stop",
        ["stop-krzyzowa-km-56-5-the-pal-4ab368", "--place", "way/256692653"],
        "stop-candidates",
        "stop_candidates_unreadable",
        "Could not read the stop candidates",
    ),
]


@pytest.mark.parametrize(
    ("command", "extra", "kind", "code", "begins"),
    UNREADABLE_BY_OTHER_ARGUMENTS,
    ids=[f"{kind}-{command}" for command, _, kind, _, _ in UNREADABLE_BY_OTHER_ARGUMENTS],
)
def test_a_document_that_is_not_json_is_refused_where_the_command_takes_other_arguments(
    capsys, tmp_path, replayed_run, recordings, command, extra, kind, code, begins
):
    run = _corrupted(replayed_run, kind, tmp_path / "run")

    exit_code, envelope = _run(capsys, command, *extra, "--run", str(run))

    assert exit_code == EXIT_INPUT_ERROR
    error = _first_error(envelope)
    assert error["code"] == code
    assert error["message"].startswith(begins), error["message"]


# (command, a draft or file the caller names, the error's code, how its message begins)
UNREADABLE_DRAFTS = [
    ("save-request", [], "request_unreadable", "Could not read the request record"),
    ("select-variant", [], "selection_invalid", "Could not read the selection draft"),
    ("adjust-variant", [], "adjustment_invalid", "Could not read the adjustment draft"),
    ("resolve-stops", [], "draft_unreadable", READING),
    ("save-stop-candidates", [], "draft_unreadable", READING),
    ("save-plan", ["--judgement"], "judgement_unreadable", "Could not read the judgement"),
]


@pytest.mark.parametrize(
    ("command", "flags", "code", "begins"),
    UNREADABLE_DRAFTS,
    ids=[command for command, _, _, _ in UNREADABLE_DRAFTS],
)
def test_a_draft_the_caller_names_that_is_not_json_is_refused(
    capsys, tmp_path, replayed_run, recordings, command, flags, code, begins
):
    run = shutil.copytree(replayed_run, tmp_path / "run")
    draft = tmp_path / "draft.json"
    draft.write_text("{not json", encoding="utf-8")
    if command == "save-plan":
        argv = [command, str(INPUTS / "068-plan-draft.json"), *flags, str(draft)]
    else:
        argv = [command, str(draft)]

    exit_code, envelope = _run(capsys, *argv, "--run", str(run))

    assert exit_code == EXIT_INPUT_ERROR
    error = _first_error(envelope)
    assert error["code"] == code
    assert error["message"].startswith(begins), error["message"]


def test_a_places_pass_named_with_the_flag_that_is_not_in_the_run_is_refused(
    capsys, tmp_path, replayed_run, recordings
):
    run = shutil.copytree(replayed_run, tmp_path / "run")

    exit_code, envelope = _run(
        capsys, "rank-candidates", "--places", "places/absent.json", "--run", str(run)
    )

    assert exit_code == EXIT_INPUT_ERROR
    error = _first_error(envelope)
    assert error["code"] == "places_unreadable"
    assert error["message"].startswith("Could not read the pass")


@pytest.mark.parametrize(
    ("kind", "code", "begins"),
    [
        ("worker-result", "result_unreadable", READING),
        ("research-plan", "research_plan_unreadable", "Could not read the research plan"),
    ],
)
def test_merge_research_refuses_a_document_the_run_lists_but_no_longer_holds(
    capsys, tmp_path, replayed_run, kind, code, begins
):
    run = _deleted(replayed_run, kind, tmp_path / "run")

    exit_code, envelope = _run(capsys, "merge-research", "--run", str(run))

    assert exit_code == EXIT_INPUT_ERROR
    error = _first_error(envelope)
    assert error["code"] == code
    assert error["message"].startswith(begins), error["message"]


def test_settle_stop_on_a_run_with_no_stop_candidates_says_to_resolve_first(capsys, scratch_run):
    exit_code, envelope = _run(
        capsys, "settle-stop", "stop-x", "--place", "node/1", "--run", scratch_run
    )

    assert exit_code == EXIT_INPUT_ERROR
    error = _first_error(envelope)
    assert error["code"] == "stop_candidates_missing"
    assert error["message"].startswith("This run holds no stop candidates to revise")


ROUTE_2 = FIXTURES / "scenarios" / "route-2"
ROUTE_2_SERVICES = ROUTE_2 / "inputs" / "039-research-services-plan-1.json"


@pytest.fixture(scope="module")
def briefed_route_2(tmp_path_factory) -> Path:
    """Route 2 replayed to its research plan: the services brief written, no result saved."""
    work = tmp_path_factory.mktemp("intake")
    replayed = replay_scenario.replay(ROUTE_2, work, until=48)
    assert not replayed.mismatched
    return Path(replayed.run)


def _saved(tmp_path: Path, run: Path, payload: dict, capsys) -> tuple[int, dict, dict]:
    copy = shutil.copytree(run, tmp_path / "run")
    path = tmp_path / "result.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    code, envelope = _run(capsys, "save-worker-result", str(path), "--run", str(copy))
    saved = (
        json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
        if envelope.get("data")
        else {}
    )
    return code, envelope, saved


def test_a_recorded_result_without_names_or_with_kind_shop_is_saved_repaired(
    briefed_route_2, tmp_path, capsys
):
    """The smoke run's nameless candidates and route 2's `shop`, both refused before (D-96)."""
    payload = json.loads(ROUTE_2_SERVICES.read_text(encoding="utf-8"))
    for candidate in payload["candidates"]:
        del candidate["name"]
        candidate["kind"] = "shop"

    code, envelope, saved = _saved(tmp_path, briefed_route_2, payload, capsys)

    assert code == EXIT_OK
    codes = {issue["code"] for issue in envelope["issues"]}
    assert {"worker_name_from_discovery", "worker_kind_outside_list"} <= codes
    assert [c["name"] for c in saved["candidates"]] == [
        "Rabat",
        "Dino",
        "Dino",
        "Zajazd Żmigródek Grill S5",
    ]
    assert {c["kind"] for c in saved["candidates"]} == {"other"}
    assert {r["code"] for r in saved["repairs"]} >= codes & {
        "worker_name_from_discovery",
        "worker_kind_outside_list",
    }


def test_an_unresolved_citation_is_still_refused(briefed_route_2, tmp_path, capsys):
    """The tool cannot tell a typo from an invention: the coordinator's to repair."""
    payload = json.loads(ROUTE_2_SERVICES.read_text(encoding="utf-8"))
    payload["candidates"][0]["claims"]["hours"]["source_ids"] = ["nowhere-1"]

    code, envelope, _ = _saved(tmp_path, briefed_route_2, payload, capsys)

    assert code != EXIT_OK
    assert "worker_source_ids_resolve" in {issue["code"] for issue in envelope["issues"]}
