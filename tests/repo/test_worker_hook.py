"""D-91: the research workers' path hook (.claude/hooks/worker-paths.py).

Run as the harness runs it, a subprocess reading the hook's JSON on stdin with
``CLAUDE_PROJECT_DIR`` set, so what is tested is the exit code a worker's call
meets. The project and its run are real directories: the hook reads the run's
manifest, its document rows and the briefs they list.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from helpers.paths import REPO_ROOT

HOOK = REPO_ROOT / ".claude" / "hooks" / "worker-paths.py"
RUN_ID = "20261117T120000Z-single-day"
WORKERS = ("research-sights", "research-services")


def _make_run(
    project: Path, run_id: str = RUN_ID, status: str = "in_progress", old: bool = False
) -> Path:
    """A run whose rows list one brief per worker, each naming its inbox path.

    ``old``: the rows in the manifest, as a run before 0.96.0 holds them.
    """
    run = project / "runs" / run_id
    (run / "workers" / "inbox").mkdir(parents=True)
    rows = []
    for worker in WORKERS:
        brief = f"workers/brief-{worker}-v1.json"
        output = run / "workers" / "inbox" / f"{worker}-plan-1.json"
        (run / brief).write_text(json.dumps({"output_path": str(output)}), encoding="utf-8")
        rows.append({"kind": "brief", "discriminator": worker, "path": brief})
    manifest = {"run_id": run_id, "status": status}
    if old:
        manifest["documents"] = rows
    else:
        lines = "".join(json.dumps(row) + "\n" for row in rows)
        (run / "documents.jsonl").write_text(lines, encoding="utf-8")
    (run / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run


@pytest.fixture
def project(tmp_path) -> Path:
    project = tmp_path / "work"
    _make_run(project)
    return project


@pytest.fixture
def run(project) -> Path:
    return project / "runs" / RUN_ID


def _call(project: Path, tool: str, path: str | Path | None, worker: str = "research-sights"):
    event = {"tool_name": tool, "tool_input": {} if path is None else {"file_path": str(path)}}
    event["cwd"] = str(project)
    done = subprocess.run(
        [sys.executable, str(HOOK), worker],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)},
    )
    return done.returncode, done.stderr


@pytest.mark.parametrize(
    "relative",
    [
        f"runs/{RUN_ID}/workers/brief-research-sights-v1.json",
        f"runs/{RUN_ID}/workers/contract/worker-result.schema.json",
        f"runs/{RUN_ID}/workers/contract/worker-result.example.json",
        f"runs/{RUN_ID}/workers/prefetch/prefetch-text-website-node-1-001.md",
        f"runs/{RUN_ID}/workers/inbox/research-sights-plan-1.json",
        "docs/trip-planning/research-worker.md",
        "docs/trip-planning/source-records.md",
        ".claude/agents/research-sights.md",
    ],
)
def test_a_worker_reads_its_brief_contract_and_the_shared_documents(project, relative):
    assert _call(project, "Read", relative) == (0, "")
    assert _call(project, "Read", project / relative) == (0, "")


def _not_in_brief(path: object) -> str:
    return (
        "research-sights reads its brief, the contract it names, research-worker.md and "
        f"source-records.md, not {path}. A field you need that the brief lacks is a fault "
        "in the brief: say so in your result.\n"
    )


def _not_own_result(path: object) -> str:
    return (
        "research-sights writes only its own result, at its brief's output_path "
        f"(<run>/workers/inbox/research-sights-plan-<v>.json), not {path}.\n"
    )


@pytest.mark.parametrize(
    "relative",
    [
        "places/raw-attraction-1-001.json",
        "places/places-001.json",
        "workers/research-plan-001.json",
        "workers/prefetch/prefetch-raw-website-node-1-001.html",
        "workers/../places/places-001.json",
    ],
)
def test_a_worker_is_refused_the_heavy_documents_with_the_brief_as_the_reason(run, relative):
    path = run / relative
    assert _call(run.parent.parent, "Read", path) == (2, _not_in_brief(path))


def test_a_worker_is_refused_the_code_with_the_brief_as_the_reason(project):
    path = project / "src/gpx_to_trip/models/research.py"
    assert _call(project, "Read", path) == (2, _not_in_brief(path))


@pytest.mark.parametrize(
    "relative",
    ["workers/brief-research-services-v1.json", "workers/inbox/research-services-plan-1.json"],
)
def test_a_worker_is_refused_another_workers_brief_and_result_as_such(run, relative):
    path = run / relative
    code, reason = _call(run.parent.parent, "Read", path)
    assert code == 2
    assert reason.startswith("research-sights reads its own brief and its own result")


def test_a_worker_writes_only_at_its_own_briefs_output_path(run):
    project = run.parent.parent
    assert _call(project, "Write", run / "workers/inbox/research-sights-plan-1.json") == (0, "")
    # A correction edits the result in place, at the same path.
    assert _call(project, "Edit", run / "workers/inbox/research-sights-plan-1.json") == (0, "")
    for tool, path in (
        # An inbox path no brief names: the inbox takes only what a brief asked for.
        ("Write", run / "workers/inbox/research-sights-plan-2.json"),
        ("Write", run / "workers/research-sights-plan-1.json"),
        ("Edit", run / "workers/brief-research-sights-v1.json"),
        ("Write", run / "workers/inbox/research-services-plan-1.json"),
    ):
        assert _call(project, tool, path) == (2, _not_own_result(path))


def test_a_run_before_0_96_holds_its_briefs_rows_in_the_manifest_and_is_written_alike(tmp_path):
    run = _make_run(tmp_path / "work", old=True)
    project = run.parent.parent
    assert not (run / "documents.jsonl").exists()
    assert _call(project, "Write", run / "workers/inbox/research-sights-plan-1.json") == (0, "")
    path = run / "workers/inbox/research-sights-plan-2.json"
    assert _call(project, "Write", path) == (2, _not_own_result(path))


def test_a_write_outside_the_project_is_refused(project, tmp_path):
    for path in (tmp_path / "x-results" / "research-sights-x.json", "../elsewhere.json"):
        code, reason = _call(project, "Write", path)
        assert code == 2
        assert "works inside the project and its run" in reason


def test_a_write_in_the_project_outside_any_run_is_refused(project):
    path = project / f"runs/{RUN_ID}-results/research-sights-plan-1.json"
    assert _call(project, "Write", path) == (2, _not_own_result(path))


def test_a_closed_run_takes_no_read_and_no_write(tmp_path):
    project = tmp_path / "work"
    run = _make_run(project, status="abandoned")
    for tool, relative in (
        ("Write", "workers/inbox/research-sights-plan-1.json"),
        ("Read", "workers/brief-research-sights-v1.json"),
    ):
        code, reason = _call(project, tool, run / relative)
        assert code == 2
        assert "is abandoned: a closed run takes no worker's read or write" in reason


def test_a_symlink_is_judged_by_where_it_leads(run, tmp_path):
    """The link's target, not its name: a link in the inbox cannot lead out of it."""
    project = run.parent.parent
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    (run / "workers/inbox/research-sights-plan-1.json").symlink_to(outside)
    link_to_places = run / "workers/inbox/research-sights-plan-9.json"
    (run / "places").mkdir()
    link_to_places.symlink_to(run / "places/places-001.json")

    assert _call(project, "Write", run / "workers/inbox/research-sights-plan-1.json")[0] == 2
    assert _call(project, "Read", link_to_places)[0] == 2


def test_another_open_run_is_written_only_at_a_path_its_own_brief_names(project, run):
    """What D-91 leaves: the hook knows the worker, not which run started it."""
    other = _make_run(project, run_id="20261117T130000Z-single-day")
    assert _call(project, "Write", other / "workers/inbox/research-sights-plan-1.json")[0] == 0
    assert _call(project, "Write", other / "workers/inbox/research-sights-plan-2.json")[0] == 2


def test_a_fault_in_the_hook_refuses_the_call(run):
    """An exit 1 would let the call through: the hook's own error is a refusal."""
    (run / "manifest.json").write_text("{not json", encoding="utf-8")
    code, reason = _call(run.parent.parent, "Write", run / "workers/inbox/x.json")
    assert code == 2
    assert reason.startswith("worker-paths: the hook failed, so the call is refused")

    done = subprocess.run(
        [sys.executable, str(HOOK), "research-sights"],
        input="not json",
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2


def test_another_tool_passes_and_a_call_naming_no_file_is_refused(project):
    assert _call(project, "WebSearch", None) == (0, "")
    assert _call(project, "Read", None)[0] == 2


@pytest.mark.parametrize("worker", WORKERS)
def test_each_worker_definition_runs_the_hook_with_its_own_name(worker):
    definition = (REPO_ROOT / ".claude" / "agents" / f"{worker}.md").read_text("utf-8")
    front = definition.split("---")[1]

    assert f'.claude/hooks/worker-paths.py" {worker}' in front
    assert 'matcher: "Read|Write|Edit"' in front
    # Every file tool the definition grants is one the hook narrows.
    tools = next(line for line in front.splitlines() if line.startswith("tools:"))
    assert {"Read", "Write", "Edit"} <= {t.strip() for t in tools.removeprefix("tools:").split(",")}
