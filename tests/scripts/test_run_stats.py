"""The run statistics script, on a small run built in a temporary directory."""

from __future__ import annotations

import json

from gpx_to_trip_tools import run_stats as stats_module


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


def test_a_call_that_ran_steps_is_one_call_with_its_steps_listed(tmp_path):
    steps = [{"command": "save-request"}, {"command": "settle-stop"}, {"command": "settle-stop"}]
    calls = [(1, {"command": "apply-change", "duration_ms": 90.0, "steps": steps})]
    stats = stats_module.run_stats(_with_calls(tmp_path, calls))
    assert list(stats.commands) == ["apply-change"] and stats.commands["apply-change"].calls == 1
    assert (
        "Run inside `apply-change`: `save-request` 1, `settle-stop` 2."
        in stats_module.render_markdown([stats])
    )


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
        # Another run's answer, from the local cache: no request.
        {"outcome": "accepted", "attempts": [], "cached_at": "2026-12-03T10:00:00Z"},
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
        "cached": 1,
    }
    assert (
        "Geosearches (D-80): 3 made; 1 accepted, 1 no match, 0 empty, 1 failed; 3 attempts "
        "refused, 2 retries; 1 more from the cache." in stats_module.render_markdown([stats])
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


def _with_calls(tmp_path, calls):
    """The small run with its event log replaced by these tool calls, seq and ts filled."""
    run = _run(tmp_path)
    events = [
        {
            "seq": n,
            "ts": f"2026-12-21T14:00:{second:02d}+00:00",
            "kind": "tool_call",
            "status": "ok",
            **call,
        }
        for n, (second, call) in enumerate(calls, 1)
    ]
    (run / "events.jsonl").write_text("\n".join(json.dumps(e) for e in events))
    return run


def test_a_burst_is_one_command_looped_over_one_argument(tmp_path):
    """Task 16: the loops a repeatable flag folds; `--field` is no argument of the loop."""
    rank = "rank-candidates"
    run = _with_calls(
        tmp_path,
        [
            (0, {"command": rank, "args": {"day": 1}}),
            (1, {"command": rank, "args": {"day": 2}}),
            (2, {"command": rank, "args": {"day": 3}}),
            # 3 s after the last: a decision, not the loop.
            (5, {"command": rank, "args": {"day": 1}}),
            (10, {"command": "query-places", "args": {"name": "A", "field": ["x"]}}),
            (11, {"command": "query-places", "args": {"name": "B", "field": ["y"]}}),
            # Two arguments changed: no burst.
            (20, {"command": "query-places", "args": {"name": "C", "category": ["food"]}}),
        ],
    )

    stats = stats_module.run_stats(run)

    assert [(b["command"], b["varied"], b["calls"], b["first_seqs"]) for b in stats.bursts] == [
        (rank, ["day"], 3, [1]),
        ("query-places", ["name"], 2, [5]),
    ]
    assert "| rank-candidates | day | 1 | 3 | 3 | 1 |" in stats_module.render_markdown([stats])


def test_a_call_asked_again_is_counted_only_with_another_field_set(tmp_path):
    query = {"command": "query-places", "args": {"name": "A", "field": ["places.*.id"]}}
    run = _with_calls(
        tmp_path,
        [
            (0, query),
            (30, {"command": "query-places", "args": {"name": "A", "field": ["places.*.ref"]}}),
            # The same field set again is a re-run, not another view.
            (40, query),
        ],
    )

    stats = stats_module.run_stats(run)

    assert stats.asked_again == {"query-places": [2]}
    assert "Asked again with another `--field` set: query-places 1 (seq 2)." in (
        stats_module.render_markdown([stats])
    )


def test_refused_calls_are_grouped_by_command_and_codes_with_the_path_refused(tmp_path):
    """D-02e: the event names the path a projection refused; an older one only those asked."""
    refused = {
        "command": "query-ranking",
        "status": "error",
        "exit_code": 1,
        "issue_codes": ["field_unknown"],
    }
    run = _with_calls(
        tmp_path,
        [
            (
                0,
                {
                    **refused,
                    "args": {"day": 1, "field": ["places.*.name", "ranked.*.rank"]},
                    "refused_path": "ranked.*.rank",
                },
            ),
            (9, {**refused, "args": {"day": 2}, "refused_path": "ranked.*.rank"}),
            # Logged before the event named the path: the paths asked, marked.
            (12, {**refused, "args": {"day": 3, "field": ["top.*.rank"]}}),
            (20, {"command": "query-ranking", "args": {"day": 1, "field": ["places.*.rank"]}}),
            # Refused before any projection: no path was read.
            (
                30,
                {
                    **refused,
                    "issue_codes": ["ranking_unreadable"],
                    "args": {"day": 1, "field": ["places.*.rank"]},
                },
            ),
        ],
    )

    stats = stats_module.run_stats(run)

    row, unreadable = stats.refused
    assert dict(unreadable["paths"]) == {}
    assert (row["command"], row["codes"], row["seqs"]) == (
        "query-ranking",
        ["field_unknown"],
        [1, 2, 3],
    )
    assert dict(row["paths"]) == {"ranked.*.rank": 2, "top.*.rank (asked)": 1}
    assert (
        "| query-ranking | `field_unknown` | 3 | 1, 2, 3 | `ranked.*.rank` 2, "
        "`top.*.rank` (asked) 1 |" in stats_module.render_markdown([stats])
    )
    (record,) = json.loads(stats_module.to_json([stats]))
    assert record["refused"][0]["paths"] == {"ranked.*.rank": 2, "top.*.rank (asked)": 1}
