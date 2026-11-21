"""The transcript statistics script, on a small transcript built in a temporary directory."""

from __future__ import annotations

import importlib.util
import json
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "transcript_stats.py"
_spec = importlib.util.spec_from_file_location("transcript_stats", _SCRIPT)
stats_module = importlib.util.module_from_spec(_spec)
sys.modules["transcript_stats"] = stats_module
_spec.loader.exec_module(stats_module)

RUN = "20261120T000000Z-x"


def _assistant(message_id, uses, context, output):
    usage = {"input_tokens": 2, "cache_read_input_tokens": context - 2, "output_tokens": output}
    content = [
        {"type": "tool_use", "id": use_id, "name": name, "input": tool_input}
        for use_id, name, tool_input in uses
    ]
    return {"type": "assistant", "message": {"id": message_id, "usage": usage, "content": content}}


def _results(*pairs):
    content = [{"type": "tool_result", "tool_use_id": i, "content": text} for i, text in pairs]
    return {"type": "user", "message": {"role": "user", "content": content}}


def _write(path, entries):
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")


def _session(tmp_path):
    transcript = tmp_path / "session.jsonl"
    bash = "Bash"
    _write(
        transcript,
        [
            _assistant(
                "m0", [("u0", "Read", {"file_path": "/repo/src/gpx_to_trip/stops.py"})], 100, 5
            ),
            _results(("u0", "c" * 50)),
            _assistant(
                "m1", [("u1", bash, {"command": f"gpx-to-trip new-run --run runs/{RUN}"})], 1000, 10
            ),
            # The same message logged twice: its usage counts once.
            _assistant("m1", [], 1000, 10),
            _results(("u1", "x" * 400)),
            _assistant(
                "m2",
                [
                    (
                        "u2",
                        bash,
                        {"command": f"gpx-to-trip propose-stages --run runs/{RUN} | jq .data"},
                    ),
                    ("u3", bash, {"command": f"cat runs/{RUN}/stages/stages-v1.json"}),
                    ("u4", "Read", {"file_path": "/repo/docs/trip-planning/procedure/stages.md"}),
                ],
                3000,
                20,
            ),
            _results(("u2", "y" * 200), ("u3", "z" * 800), ("u4", "p" * 300)),
            _assistant(
                "m3",
                [("u5", bash, {"command": f"gpx-to-trip close-run --run runs/{RUN}"})],
                2000,
                5,
            ),
            _results(("u5", "w" * 10)),
        ],
    )
    worker_dir = tmp_path / "session" / "subagents"
    worker_dir.mkdir(parents=True)
    worker = worker_dir / "agent-a1.jsonl"
    brief = f"/repo/runs/{RUN}/workers/brief-research-sights-v1.json"
    _write(
        worker,
        [
            _assistant("w0", [("v0", "Read", {"file_path": brief})], 500, 30),
            # A worker's transcript can carry the same result twice.
            _results(("v0", "b" * 120)),
            _results(("v0", "b" * 120)),
            _assistant("w1", [("v1", "WebFetch", {"url": "https://example.org"})], 900, 40),
            _results(("v1", [{"type": "text", "text": "h" * 60}])),
        ],
    )
    (worker_dir / "agent-a1.meta.json").write_text(json.dumps({"agentType": "research-sights"}))
    return transcript


def test_spend_counts_each_message_once(tmp_path):
    coordinator, worker = stats_module.session_stats(_session(tmp_path))
    assert coordinator.turns == 4
    assert coordinator.first_context_tokens == 100
    assert coordinator.peak_context_tokens == 3000
    assert coordinator.output_tokens == 40
    assert worker.name == "research-sights (agent-a1)"
    assert (worker.turns, worker.peak_context_tokens, worker.output_tokens) == (2, 900, 70)


def test_results_are_classed_by_what_the_call_was(tmp_path):
    coordinator, worker = stats_module.session_stats(_session(tmp_path))
    classes = {k: (c, b) for k, c, b in stats_module.by_class(coordinator)}
    assert classes["tool new-run"] == (1, 400)
    assert classes["tool propose-stages (piped)"] == (1, 200)
    assert classes["read: run file"] == (1, 800)
    assert classes["read: runtime document"] == (1, 300)
    assert classes["read: code"] == (1, 50)
    assert {k: (c, b) for k, c, b in stats_module.by_class(worker)} == {
        "read: run file": (1, 120),
        "web": (1, 60),
    }
    paths = {p: (n, b) for p, n, b in stats_module.files_read(coordinator)}
    assert paths[f"runs/{RUN}/stages/stages-v1.json"] == (1, 800)
    assert paths["docs/trip-planning/procedure/stages.md"] == (1, 300)


def test_run_filter_keeps_the_span_naming_the_run(tmp_path):
    coordinator = stats_module.session_stats(_session(tmp_path), RUN)[0]
    assert coordinator.calls[0].klass == "tool new-run"
    assert "read: code" not in {c.klass for c in coordinator.calls}
    assert len(coordinator.calls) == 5


def test_main_prints_markdown_and_json(tmp_path, capsys):
    transcript = _session(tmp_path)
    assert stats_module.main([str(transcript)]) == 0
    text = capsys.readouterr().out
    assert "## coordinator" in text and "## research-sights (agent-a1)" in text
    assert stats_module.main([str(transcript), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data[0]["peak_context_tokens"] == 3000
    assert stats_module.main([str(tmp_path / "missing.jsonl")]) == 2
