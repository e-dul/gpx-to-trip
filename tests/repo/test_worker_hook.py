"""D-91: the research workers' path hook (.claude/hooks/worker-paths.py).

Run as the harness runs it, a subprocess reading the hook's JSON on stdin, so
what is tested is the exit code a worker's call meets.
"""

from __future__ import annotations

import json
import subprocess
import sys

import pytest
from helpers.paths import REPO_ROOT

HOOK = REPO_ROOT / ".claude" / "hooks" / "worker-paths.py"
RUN = "/work/runs/20261117T120000Z-single-day"


def _call(tool: str, path: str | None, worker: str = "research-sights"):
    event = {"tool_name": tool, "tool_input": {} if path is None else {"file_path": path}}
    event["cwd"] = "/work"
    done = subprocess.run(
        [sys.executable, str(HOOK), worker],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode, done.stderr


@pytest.mark.parametrize(
    "path",
    [
        f"{RUN}/workers/brief-research-sights-v1.json",
        f"{RUN}/workers/contract/worker-result.schema.json",
        f"{RUN}/workers/contract/worker-result.example.json",
        f"{RUN}/workers/prefetch/prefetch-text-website-node-1-001.md",
        "/work/docs/trip-planning/research-worker.md",
        "docs/trip-planning/source-records.md",
        "/work/.claude/agents/research-sights.md",
        f"{RUN}-results/research-sights-plan-1.json",
    ],
)
def test_a_worker_reads_its_brief_contract_and_the_shared_documents(path):
    assert _call("Read", path) == (0, "")


def _not_in_brief(path: str) -> str:
    return (
        "research-sights reads its brief, the contract it names, research-worker.md and "
        f"source-records.md, not {path}. A field you need that the brief lacks is a fault "
        "in the brief: say so in your result.\n"
    )


def _another_workers(path: str) -> str:
    return (
        "research-sights reads its own brief and its own result, not another worker's: "
        f"{path}. What another topic settles is the coordinator's to merge.\n"
    )


def _not_own_result(path: str) -> str:
    return (
        "research-sights writes only its own result beside the run, at the brief's "
        f"output_path (<run>-results/research-sights-plan-<v>.json), not {path}.\n"
    )


@pytest.mark.parametrize(
    "path",
    [
        f"{RUN}/places/raw-attraction-1-001.json",
        f"{RUN}/places/places-001.json",
        f"{RUN}/workers/research-plan-001.json",
        f"{RUN}/workers/prefetch/prefetch-raw-website-node-1-001.html",
        f"{RUN}/workers/../places/places-001.json",
        "/work/src/gpx_to_trip/models/research.py",
    ],
)
def test_a_worker_is_refused_the_heavy_documents_with_the_brief_as_the_reason(path):
    assert _call("Read", path) == (2, _not_in_brief(path))


@pytest.mark.parametrize(
    "path",
    [
        f"{RUN}/workers/brief-research-services-v1.json",
        f"{RUN}-results/research-services-plan-1.json",
    ],
)
def test_a_worker_is_refused_another_workers_brief_and_result_as_such(path):
    assert _call("Read", path) == (2, _another_workers(path))


def test_a_worker_writes_only_its_own_result_beside_the_run():
    assert _call("Write", f"{RUN}-results/research-sights-plan-1.json") == (0, "")
    for tool, path in (
        ("Write", f"{RUN}/workers/research-sights-plan-1.json"),
        ("Edit", f"{RUN}/workers/brief-research-sights-v1.json"),
        ("Write", f"{RUN}-results/research-services-plan-1.json"),
    ):
        assert _call(tool, path) == (2, _not_own_result(path))


def test_another_tool_passes_and_a_call_naming_no_file_is_refused():
    assert _call("WebSearch", None) == (0, "")
    assert _call("Read", None)[0] == 2


@pytest.mark.parametrize("worker", ["research-sights", "research-services"])
def test_each_worker_definition_runs_the_hook_with_its_own_name(worker):
    definition = (REPO_ROOT / ".claude" / "agents" / f"{worker}.md").read_text("utf-8")
    front = definition.split("---")[1]

    assert f'.claude/hooks/worker-paths.py" {worker}' in front
    assert 'matcher: "Read|Write|Edit"' in front
