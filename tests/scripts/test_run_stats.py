"""The run statistics script, on a small run built in a temporary directory."""

from __future__ import annotations

import importlib.util
import json
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "measure" / "run_stats.py"
_spec = importlib.util.spec_from_file_location("run_stats", _SCRIPT)
stats_module = importlib.util.module_from_spec(_spec)
sys.modules["run_stats"] = stats_module
_spec.loader.exec_module(stats_module)


def _run(tmp_path):
    run = tmp_path / "20261120T000000Z-x"
    (run / "places").mkdir(parents=True)
    (run / "stages").mkdir()
    (run / "places" / "places-001.json").write_text("x" * 400)
    (run / "stages" / "stages-v1.json").write_text("y" * 800)
    (run / "stages" / "selection-draft.json").write_text("z" * 40)
    rows = [
        {"path": "places/places-001.json", "kind": "places", "derived_from": []},
        {
            "path": "stages/stages-v1.json",
            "kind": "stages",
            "derived_from": ["places/places-001.json"],
        },
    ]
    (run / "manifest.json").write_text(json.dumps({"tool_version": "9.9.9", "documents": rows}))
    events = [
        {
            "kind": "tool_call",
            "command": "propose-stages",
            "status": "ok",
            "response_bytes": 1000,
            "duration_ms": 50.0,
            "issue_codes": ["stages_stale"],
        },
        {
            "kind": "tool_call",
            "command": "propose-stages",
            "status": "warning",
            "response_bytes": 3000,
            "duration_ms": 70.0,
            "issue_codes": ["stages_stale"],
        },
        {"kind": "overpass_query", "cached": True},
        {"kind": "overpass_query", "cached": False},
    ]
    (run / "events.jsonl").write_text("\n".join(json.dumps(e) for e in events))
    results = tmp_path / "20261120T000000Z-x-results"
    results.mkdir()
    (results / "research-sights-plan-1.json").write_text("r" * 100)
    return run


def test_layers_count_bytes_writers_and_what_the_tools_read(tmp_path):
    stats = stats_module.run_stats(_run(tmp_path))
    stages = stats.layers["selection and adjustment"]
    assert (stages.files, stages.agent_written) == (1, 1)
    assert stats.layers["stages"].bytes == 800
    assert stats.layers["stages"].tokens == 200
    # The stage document names the pass it was built from.
    assert stats.layers["discovery"].read_by_tools == 1
    # A worker's own result beside the run is the agent's, in its layer.
    assert stats.layers["worker results"].agent_written == 1
    assert stats.tool_version == "9.9.9"


def test_calls_are_summed_per_command_with_the_largest_response(tmp_path):
    stats = stats_module.run_stats(_run(tmp_path))
    command = stats.commands["propose-stages"]
    assert (command.calls, command.response_bytes, command.largest_response) == (2, 4000, 3000)
    assert dict(command.statuses) == {"ok": 1, "warning": 1}
    assert stats.issue_codes["stages_stale"] == 2
    assert (stats.overpass_queries, stats.overpass_cached) == (2, 1)


def test_an_agents_reads_are_reported_as_unknown_not_as_none_read(tmp_path):
    stats = stats_module.run_stats(_run(tmp_path))
    (record,) = json.loads(stats_module.to_json([stats]))
    assert record["read_by_agents"] is None
    assert "unknown" in stats_module.render_markdown([stats])


def test_a_directory_with_no_manifest_is_refused(tmp_path, capsys):
    assert stats_module.main([str(tmp_path)]) == 1
    assert "Not a run directory" in capsys.readouterr().err


def test_every_file_of_a_recorded_layout_has_a_layer():
    for path in (
        "input/request-record-v1.json",
        "places/raw-food-1-001.json",
        "places/ranking-v1.json",
        "workers/brief-research-sights-v1.json",
        "workers/prefetch/prefetch-raw-website-1-2-001.html",
        "validation/validation-001.json",
        "report-v1.md",
        "report/report-v2.md",
        "report/report-v2/map-day-1.svg",
        "notes.md",
    ):
        assert stats_module.layer_of(path) != "other", path


def test_the_prefetchs_geosearches_are_counted_by_outcome_and_retry(tmp_path):
    """D-80: what V2 reads of the geosearch's stability, per run."""
    run = _run(tmp_path)
    (run / "workers").mkdir()
    ok = {"at": "2026-12-04T10:00:00Z", "status": 200, "elapsed_s": 0.2}
    busy = {**ok, "error_code": "cirrussearch-too-busy-error", "error": "busy"}
    searches = [
        {"outcome": "accepted", "attempts": [ok]},
        {"outcome": "no_match", "attempts": [busy, ok]},
        {"outcome": "failed", "attempts": [busy, {**ok, "status": 429, "error": "HTTP 429"}]},
    ]
    (run / "workers" / "prefetch-001.json").write_text(json.dumps({"geosearches": searches}))
    manifest = json.loads((run / "manifest.json").read_text())
    manifest["documents"].append({"path": "workers/prefetch-001.json", "kind": "prefetch"})
    (run / "manifest.json").write_text(json.dumps(manifest))

    stats = stats_module.run_stats(run)

    assert dict(stats.geosearch) == {
        "made": 3,
        "accepted": 1,
        "no_match": 1,
        "failed": 1,
        "retries": 2,
        "refused": 3,
    }
    assert "Geosearches (D-80): 3 made; 1 accepted, 1 no match, 0 empty, 1 failed; " in (
        stats_module.render_markdown([stats])
    )


def test_the_prefetchs_calls_count_carried_pages_refusals_and_the_ceiling(tmp_path):
    """D-80: the monitoring of the pace, per run: what was carried, refused, waited."""
    run = _run(tmp_path)
    (run / "workers").mkdir()
    over = {"status": 429, "retry_after": "30", "over_ceiling": True}
    call = {
        "made": 3,
        "failed": 1,
        "carried": 2,
        "refused": 2,
        "elapsed_s": 4.0,
        "fetch_time_s": 6.5,
        "fetched": [{"refusals": [over]}, {"refusals": [{"status": 429, "waited_s": 2.0}]}],
        "geosearches": [{"outcome": "accepted", "attempts": [], "carried_from": "p"}],
    }
    (run / "workers" / "prefetch-001.json").write_text(json.dumps(call))
    manifest = json.loads((run / "manifest.json").read_text())
    manifest["documents"].append({"path": "workers/prefetch-001.json", "kind": "prefetch"})
    (run / "manifest.json").write_text(json.dumps(manifest))

    stats = stats_module.run_stats(run)

    assert stats.prefetch["over_ceiling"] == 1 and stats.prefetch["carried"] == 2
    # A carried geosearch is no request.
    assert stats.geosearch["made"] == 0 and stats.geosearch["carried"] == 1
    assert (
        "Prefetch (D-80): 1 calls, 3 fetches made, 2 carried, 1 failed; 2 requests refused "
        "by a server, 1 asking past the 15 s ceiling; 4.0 s in the calls, 6.5 s inside the "
        "fetches." in stats_module.render_markdown([stats])
    )
