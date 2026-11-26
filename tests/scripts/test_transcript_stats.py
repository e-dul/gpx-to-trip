"""The transcript statistics script, on a small transcript built in a temporary directory."""

from __future__ import annotations

import importlib.util
import json
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "measure" / "transcript_stats.py"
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


def _rider(text):
    return {
        "type": "user",
        "origin": {"kind": "human"},
        "message": {"role": "user", "content": text},
    }


def _dev_session(tmp_path):
    """Development, then the run from its /plan-trip message to its close, then development."""
    transcript = tmp_path / "dev.jsonl"
    skill = "Base directory for this skill: /repo/.claude/skills/plan-trip\n\n" + "s" * 396
    bash = "Bash"
    _write(
        transcript,
        [
            _rider("look at stops.py"),
            _assistant("d0", [], 900, 50),
            _rider("<command-name>/plan-trip</command-name>\n<command-args>plan it</command-args>"),
            {
                "type": "attachment",
                "attachment": {"type": "instructions", "files": []},
                "rendered": [{"content": "i" * 200}],
            },
            {"type": "user", "isMeta": True, "message": {"role": "user", "content": skill}},
            _assistant("r1", [("u1", bash, {"command": "gpx-to-trip new-run"})], 1000, 10),
            _results(("u1", f"runs/{RUN}")),
            _assistant(
                "r2",
                [("u2", "Read", {"file_path": "/repo/docs/trip-planning/procedure/index.md"})],
                1200,
                10,
            ),
            _results(("u2", "p" * 800)),
            _assistant(
                "r3", [("u3", bash, {"command": f"gpx-to-trip x --run runs/{RUN}"})], 1500, 10
            ),
            _results(("u3", "x" * 40)),
            _assistant(
                "r4",
                [("u4", bash, {"command": f"gpx-to-trip close-run --run runs/{RUN}"})],
                1600,
                10,
            ),
            _results(("u4", "closed")),
            _assistant("r5", [], 1700, 7),
            _rider(f"/dev now read runs/{RUN}/events.jsonl"),
            _assistant(
                "d1", [("u5", "Read", {"file_path": f"/repo/runs/{RUN}/events.jsonl"})], 9000, 99
            ),
            _results(("u5", "e" * 5000)),
        ],
    )
    other = tmp_path / "dev" / "subagents" / "agent-x.jsonl"
    other.parent.mkdir(parents=True, exist_ok=True)
    _write(other, [_assistant("x0", [], 400, 4)])
    return transcript


def test_run_keeps_the_runs_turns_and_tokens_alone(tmp_path):
    coordinator, *workers = stats_module.session_stats(_dev_session(tmp_path), RUN)
    # From the /plan-trip message to the turn calling close-run, with its result.
    assert coordinator.turns == 4
    assert coordinator.first_context_tokens == 1000
    assert coordinator.peak_context_tokens == 1600
    assert coordinator.output_tokens == 40
    assert coordinator.calls[-1].klass == "tool close-run"
    assert coordinator.calls[0].klass == "tool new-run"
    assert "read: run file" not in {c.klass for c in coordinator.calls}
    # A worker that never names the run is another task's.
    assert workers == []
    whole = stats_module.session_stats(_dev_session(tmp_path))[0]
    assert whole.turns == 7


def test_the_first_call_is_split_by_source_and_adds_up(tmp_path):
    first = stats_module.session_stats(_dev_session(tmp_path), RUN)[0].first_call
    assert first.context_tokens == 1000
    assert first.sources["development instructions"] == {"bytes": 200, "tokens": 50}
    assert first.sources["skill"]["bytes"] == 459
    assert first.sources["message"] == {"bytes": 7, "tokens": 2}
    assert sum(s["tokens"] for s in first.sources.values()) == 1000
    # Turns 1 to 3 read the procedure's index; turn 4's context holds it.
    assert first.read == [
        {"turn": 2, "paths": ["docs/trip-planning/procedure/index.md"], "bytes": 800}
    ]
    assert first.context_after == 1600


def _at(entry, second):
    return {**entry, "timestamp": f"2026-11-20T10:00:{second:02d}.000Z"}


def test_wall_time_splits_into_model_tools_and_idle(tmp_path):
    transcript = tmp_path / "timed.jsonl"
    asked = _assistant(
        "t1",
        [
            ("a", "Bash", {"command": "gpx-to-trip new-run"}),
            ("b", "Bash", {"command": "gpx-to-trip inspect-route"}),
        ],
        100,
        1,
    )
    reply = _assistant("t2", [], 200, 1)
    reply["message"]["stop_reason"] = "end_turn"
    _write(
        transcript,
        [
            _at(_rider("plan it"), 0),
            _at(asked, 4),  # model: 4 s
            _at(_results(("a", "x")), 6),  # tool a: 2 s
            _at(_results(("b", "y")), 9),  # tool b: 3 s, from a's result
            _at(reply, 10),  # model: 1 s
            _at(_rider("thanks"), 30),  # idle: 20 s
        ],
    )
    stats = stats_module.session_stats(transcript)[0]
    assert (stats.model_s, stats.tool_s, stats.idle_s, stats.elapsed_s) == (5.0, 5.0, 20.0, 30.0)
    assert [c.seconds for c in stats.calls] == [2.0, 3.0]
    assert stats_module.seconds_by_class(stats) == {"tool inspect-route": 3.0, "tool new-run": 2.0}
