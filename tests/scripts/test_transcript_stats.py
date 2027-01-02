"""The transcript statistics script, on a small transcript built in a temporary directory."""

from __future__ import annotations

import json

import pytest

from gpx_to_trip_tools import transcript_stats as stats_module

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


def test_each_model_and_effort_is_listed_once_in_order_of_use(tmp_path):
    entries = []
    for index, (model, effort) in enumerate(
        [("opus", "medium"), ("opus", "medium"), ("sonnet", "high"), ("opus", None)]
    ):
        entry = _assistant(f"m{index}", [], 100, 1)
        entry["message"]["model"] = model
        if effort is not None:
            entry["effort"] = effort
        entries.append(entry)
    transcript = tmp_path / "session.jsonl"
    _write(transcript, entries)
    stats = stats_module.agent_stats(transcript, "coordinator")
    assert (stats.models, stats.efforts) == (["opus", "sonnet"], ["medium", "high"])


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
    minute, second = divmod(second, 60)
    return {**entry, "timestamp": f"2026-11-20T10:{minute:02d}:{second:02d}.000Z"}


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
    # Each turn's model seconds, in turn order: t1's 4 s, t2's 1 s.
    assert stats.turn_model_s == [4.0, 1.0]
    assert stats_module.seconds_by_class(stats) == {"tool inspect-route": 3.0, "tool new-run": 2.0}


# --- the rider's timeline ----------------------------------------------------------


def _ended(message_id, text, second, uses=()):
    """A turn that ends: a thinking record, then its text, both carrying end_turn."""
    thinking = _assistant(message_id, list(uses), 100, 1)
    thinking["message"]["content"].append({"type": "thinking", "thinking": "..."})
    thinking["message"]["stop_reason"] = "end_turn"
    spoken = _assistant(message_id, [], 100, 1)
    spoken["message"]["content"] = [{"type": "text", "text": text}]
    spoken["message"]["stop_reason"] = "end_turn"
    return [_at(thinking, second), _at(spoken, second)]


def _launched(use_id, second, **result):
    entry = _results((use_id, "launched"))
    entry["toolUseResult"] = result
    return _at(entry, second)


def _handback(agent_id, second):
    return _at(
        {
            "type": "user",
            "isMeta": True,
            "origin": {"kind": "peer", "senderTaskId": agent_id, "handback": True},
            "message": {"role": "user", "content": "Another Claude session sent a message"},
        },
        second,
    )


def _notified(task_id, second, queued=False):
    text = f"<task-notification>\n<task-id>{task_id}</task-id>\n</task-notification>"
    if queued:
        return _at(
            {"type": "attachment", "attachment": {"type": "queued_command", "prompt": text}},
            second,
        )
    return _at(
        {
            "type": "user",
            "origin": {"kind": "task-notification"},
            "message": {"role": "user", "content": text},
        },
        second,
    )


def _timeline(tmp_path, entries):
    transcript = tmp_path / "timeline.jsonl"
    _write(transcript, entries)
    return stats_module.session_stats(transcript)[0]


def _worker_launch(second):
    return _at(
        _assistant(
            "w", [("a1", "Agent", {"subagent_type": "research-sights", "prompt": "brief"})], 100, 1
        ),
        second,
    )


def test_a_reply_is_timed_from_the_riders_message_to_its_turns_last_record(tmp_path):
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("plan it"), 0),
            _at(_assistant("t1", [("a", "Bash", {"command": "gpx-to-trip new-run"})], 100, 1), 4),
            _at(_results(("a", "x")), 9),
            # The turn's thinking record ends it first; its text comes in the next record.
            *_ended("t2", "Here is the route.", 12),
            _at(_rider("thanks"), 40),
        ],
    )
    first, second = stats.replies
    assert (first.at_s, first.first_text_s, first.end_s) == (0.0, 12.0, 12.0)
    assert first.calls == {"tool new-run": 5.0}
    # The span ends before anything answers the last message.
    assert (second.at_s, second.first_text_s, second.end_s) == (40.0, None, None)
    # The coordinator's clock is as before, beside it.
    assert (stats.model_s, stats.tool_s, stats.idle_s) == (7.0, 5.0, 28.0)


def test_a_worker_returning_while_the_rider_is_silent_reads_as_blocked(tmp_path):
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("research it"), 0),
            _worker_launch(2),
            _launched("a1", 3, status="async_launched", agentId="ag1"),
            *_ended("t2", "Research is running.", 5),
            _handback("ag1", 25),
            *_ended("t3", "Research is back.", 30),
        ],
    )
    (task,) = stats.background
    assert (task.name, task.kind, task.outcome) == ("research-sights", "worker", "returned")
    assert (task.launched_s, task.seconds) == (2.0, 23.0)
    assert (task.rider_s, task.blocked_s, task.other_s, task.working_s) == (0.0, 20.0, 0.0, 3.0)
    assert stats.replies[0].calls == {"Agent (background)": 1.0}


def test_a_worker_returning_after_the_rider_answered_reads_as_unblocked(tmp_path):
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("research it"), 0),
            _worker_launch(2),
            _launched("a1", 3, status="async_launched", agentId="ag1"),
            *_ended("t2", "Which start time?", 5),
            _at(_rider("09:00"), 15),
            *_ended("t3", "Saved.", 18),
            _handback("ag1", 25),
            *_ended("t4", "Research is back.", 30),
        ],
    )
    (task,) = stats.background
    # The rider answered first: 10 s theirs. The return answered the next ended turn.
    assert (task.rider_s, task.blocked_s, task.working_s) == (10.0, 7.0, 6.0)


def test_another_tasks_return_is_neither_the_riders_nor_this_ones(tmp_path):
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("research it"), 0),
            _at(
                _assistant(
                    "w",
                    [
                        ("a1", "Agent", {"subagent_type": "research-sights"}),
                        ("a2", "Agent", {"subagent_type": "research-services"}),
                    ],
                    100,
                    1,
                ),
                2,
            ),
            _launched("a1", 3, status="async_launched", agentId="sights"),
            _launched("a2", 3, status="async_launched", agentId="services"),
            *_ended("t2", "Both are running.", 5),
            _handback("services", 15),
            *_ended("t3", "Food is back.", 17),
            _handback("sights", 40),
        ],
    )
    sights, services = stats.background
    assert (services.blocked_s, services.other_s) == (10.0, 0.0)
    assert (sights.blocked_s, sights.other_s, sights.seconds) == (23.0, 10.0, 38.0)


def test_a_command_moved_to_the_background_and_stopped_is_a_hang(tmp_path):
    bash = ("b1", "Bash", {"command": "gpx-to-trip save-plan draft.json | python3 -c ..."})
    stop = ("s1", "TaskStop", {"task_id": "bg9"})
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("2 + 3"), 0),
            _at(_assistant("t1", [bash], 100, 1), 1),
            _launched("b1", 121, backgroundTaskId="bg9", timedOutAfterMs=120000),
            _at(_assistant("t2", [stop], 100, 1), 130),
            _at(_results(("s1", "stopped")), 131),
            *_ended("t3", "Saved.", 140),
        ],
    )
    (task,) = stats.background
    assert (task.name, task.outcome, task.moved_after_s) == (
        "tool save-plan (piped)",
        "stopped",
        120.0,
    )
    assert (task.launched_s, task.seconds) == (1.0, 129.0)
    assert stats.replies[0].calls["tool save-plan (piped) (background)"] == 120.0


def test_a_notification_queued_during_a_turn_ends_its_task(tmp_path):
    bash = ("b1", "Bash", {"command": "gpx-to-trip prefetch-references", "run_in_background": True})
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("go"), 0),
            _at(_assistant("t1", [bash], 100, 1), 1),
            _launched("b1", 2, backgroundTaskId="bg1"),
            _at(_assistant("t2", [], 100, 1), 5),
            _notified("bg1", 20, queued=True),
            *_ended("t3", "Done.", 30),
            _at(_rider("next"), 50),
        ],
    )
    (task,) = stats.background
    assert (task.outcome, task.seconds, task.blocked_s, task.working_s) == (
        "returned",
        19.0,
        0.0,
        19.0,
    )


def _proposal(message_id, second, error=False, command="propose-stages"):
    call = _assistant(
        message_id, [(message_id, "Bash", {"command": f"gpx-to-trip {command} x"})], 100, 1
    )
    result = _results((message_id, "x"))
    result["message"]["content"][0]["is_error"] = error
    return [_at(call, second), _at(result, second + 5)]


@pytest.mark.parametrize("command", ["propose-stages", "apply-change"])
def test_the_waits_are_the_answers_after_the_first_proposal_and_that_proposal_apart(
    tmp_path, command
):
    stats = _timeline(
        tmp_path,
        [
            _at(_rider("plan it"), 0),
            *_proposal("p0", 10, error=True),
            *_ended("t1", "Which day do you start?", 20),
            _at(_rider("the first"), 50),
            # A second message with no turn between them: the pause is counted once.
            _at(_rider("of May"), 55),
            *_proposal("p1", 60, command=command),
            *_ended("t2", "Here are the stages.", 100),
            _at(_rider("shorter days"), 200),
            *_proposal("p2", 210),
            *_ended("t3", "Shorter.", 230),
            _at(_rider("and a museum"), 300),
            *_ended("t4", "Added.", 360),
            _at(_rider("which hotel"), 400),
            *_ended("t5", "This one.", 520),
            _at(_rider("thanks"), 530),
        ],
    )
    waits = stats.waits
    # 30, 60 and 120 s; the last message has no answer, and 60 s is not over a minute.
    assert (waits.answers, waits.median_s, waits.over_a_minute) == (3, 60.0, 1)
    assert (waits.first_proposal_s, waits.rider_s) == (100.0, 30.0)


def test_without_a_proposal_every_reply_but_the_requests_is_a_wait(tmp_path, capsys):
    transcript = tmp_path / "timeline.jsonl"
    entries = [
        _at(_rider("plan it"), 0),
        *_ended("t1", "Which day?", 200),
        _at(_rider("the first"), 210),
        *_ended("t2", "Good.", 220),
    ]
    _write(transcript, entries)
    waits = stats_module.session_stats(transcript)[0].waits
    assert (waits.answers, waits.median_s, waits.over_a_minute) == (1, 10.0, 0)
    assert (waits.first_proposal_s, waits.rider_s) == (None, None)
    assert stats_module.main([str(transcript)]) == 0
    assert (
        "**Waits**: median 10 s over 1 answers, 0 over a minute; no first proposal in the span."
        in capsys.readouterr().out
    )


def test_no_answer_has_no_median(tmp_path):
    waits = _timeline(tmp_path, [_at(_rider("plan it"), 0)]).waits
    assert (waits.answers, waits.median_s) == (0, None)


def test_a_worker_has_no_timeline(tmp_path):
    _, worker = stats_module.session_stats(_session(tmp_path))
    assert (worker.replies, worker.background) == ([], [])


def test_the_timeline_is_in_the_json_and_the_markdown(tmp_path, capsys):
    transcript = tmp_path / "timeline.jsonl"
    _write(
        transcript,
        [
            _at(_rider("research it"), 0),
            _worker_launch(2),
            _launched("a1", 3, status="async_launched", agentId="ag1"),
            *_ended("t2", "Running.", 5),
            _handback("ag1", 25),
        ],
    )
    assert stats_module.main([str(transcript), "--json"]) == 0
    (coordinator,) = json.loads(capsys.readouterr().out)
    assert coordinator["background"][0]["blocked_s"] == 20.0
    assert coordinator["replies"][0]["end_s"] == 5.0
    assert "research it" not in json.dumps(coordinator["replies"])
    assert stats_module.main([str(transcript)]) == 0
    text = capsys.readouterr().out
    assert "**Replies**" in text and "| research-sights (worker) | 2 | 23 | returned |" in text


def test_a_call_its_hook_refused_is_marked(tmp_path):
    transcript = tmp_path / "refused.jsonl"
    asked = _assistant(
        "t1",
        [
            ("a", "Read", {"file_path": "/r/workers/prefetch-003.json"}),
            ("b", "WebFetch", {"url": "https://example.org"}),
            ("c", "Read", {"file_path": "/r/workers/brief.json"}),
        ],
        100,
        1,
    )
    answers = _results(
        ("a", 'PreToolUse:Read hook error: [python3 "worker-paths.py" x]: x reads its brief'),
        ("b", "Request failed with status code 403"),
        ("c", "PreToolUse:Read hook error: quoted, but not an error"),
    )
    for block in answers["message"]["content"][:2]:
        block["is_error"] = True
    _write(transcript, [_rider("go"), asked, answers])
    stats = stats_module.session_stats(transcript)[0]
    # Only the error the hook wrote: a failed fetch ran, and text alone is no refusal.
    assert [c.refused for c in stats.calls] == [True, False, False]


def test_the_report_window_runs_from_the_first_call_naming_the_report_to_the_last(tmp_path):
    transcript = tmp_path / "report.jsonl"
    run = f"runs/{RUN}"
    _write(
        transcript,
        [
            _assistant(
                "m0", [("u0", "Bash", {"command": f"gpx-to-trip new-run --run {run}"})], 100, 5
            ),
            _results(("u0", "ok")),
            _assistant(
                "m1", [("u1", "Bash", {"command": f"gpx-to-trip save-report --run {run}"})], 200, 7
            ),
            _results(("u1", "ok")),
            # A projection of the plan for the prose: inside the window.
            _assistant(
                "m2", [("u2", "Bash", {"command": f"python3 -c 'print(1)' {run}"})], 300, 11
            ),
            _results(("u2", "1")),
            _assistant("m3", [("u3", "Edit", {"file_path": f"/repo/{run}/report-v1.md"})], 400, 13),
            _results(("u3", "ok")),
            _assistant(
                "m4", [("u4", "Bash", {"command": f"gpx-to-trip close-run --run {run}"})], 500, 17
            ),
            _results(("u4", "ok")),
        ],
    )
    (coordinator,) = stats_module.session_stats(transcript)

    assert stats_module.report_window(coordinator) == {
        "first_turn": 2,
        "turns": 3,
        "output_tokens": 7 + 11 + 13,
        "context_tokens": 200 + 300 + 400,
    }


def test_a_session_that_never_names_the_report_has_no_window(tmp_path):
    coordinator, _ = stats_module.session_stats(_session(tmp_path))
    assert stats_module.report_window(coordinator) is None


def test_a_failed_call_names_its_error_and_whether_it_was_retried(tmp_path):
    """A command's error codes, the harness's own error, and the retry after each."""
    transcript = tmp_path / "session.jsonl"
    refused = json.dumps(
        {
            "status": "error",
            "issues": [{"code": "field_unknown", "severity": "error", "message": "..."}],
        }
    )
    denied = {
        "type": "tool_result",
        "tool_use_id": "u1",
        "is_error": True,
        "content": "<tool_use_error>File is covered by a deny rule.</tool_use_error>",
    }
    _write(
        transcript,
        [
            _assistant("m0", [("u0", "Bash", {"command": "gpx-to-trip schema --field x"})], 10, 1),
            _results(("u0", refused)),
            _assistant("m1", [("u1", "Write", {"file_path": "/tmp/a.json"})], 10, 1),
            {"type": "user", "message": {"role": "user", "content": [denied]}},
            _assistant("m2", [("u2", "Bash", {"command": "gpx-to-trip schema --field y"})], 10, 1),
            _results(("u2", json.dumps({"status": "ok", "issues": []}))),
        ],
    )
    stats = stats_module.agent_stats(transcript, "coordinator")

    failed = [(call.klass, call.error, retried) for call, retried in stats_module.errors(stats)]
    assert failed == [
        ("tool schema", "field_unknown", True),
        ("write", "<tool_use_error>File is covered by a deny rule.</tool_use_error>", False),
    ]


def test_calls_are_listed_in_start_order_with_a_workers_inside_its_window(tmp_path, capsys):
    transcript = tmp_path / "session.jsonl"
    _write(
        transcript,
        [
            _at(_rider("plan"), 0),
            _at(_assistant("m1", [("u1", "Agent", {})], 100, 1), 10),
            _at(_results(("u1", "launched")), 11),
            _at(
                _assistant("m2", [("u2", "Bash", {"command": "gpx-to-trip fit-stops"})], 100, 1), 40
            ),
            _at(_results(("u2", "ok")), 45),
        ],
    )
    workers = tmp_path / "session" / "subagents"
    workers.mkdir(parents=True)
    denied = _results(("v1", "PreToolUse:Read hook error: not yours"))
    denied["message"]["content"][0]["is_error"] = True
    _write(
        workers / "agent-a1.jsonl",
        [
            _at(_assistant("w1", [("v1", "Read", {"file_path": "/elsewhere"})], 100, 1), 20),
            _at(denied, 22),
        ],
    )

    assert stats_module.main([str(transcript), "--calls", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["start_s"], r["seconds"], r["agent"], r["refused"]) for r in rows] == [
        (10.0, 1.0, "coordinator", False),
        (20.0, 2.0, "agent-a1", True),
        (40.0, 5.0, "coordinator", False),
    ]

    assert stats_module.main([str(transcript), "--calls"]) == 0
    table = capsys.readouterr().out.splitlines()
    assert len(table) == 5
    assert "| 20 | 2.0 | agent-a1 |" in table[3] and "| refused |" in table[3]


def test_a_call_with_no_timestamp_has_an_unknown_start(tmp_path, capsys):
    transcript = _session(tmp_path)
    assert stats_module.main([str(transcript), "--calls", "--json"]) == 0
    assert {row["start_s"] for row in json.loads(capsys.readouterr().out)} == {None}


def test_a_turn_is_shown_with_the_one_before_its_calls_whole(tmp_path, capsys):
    """--turn N: turn N and N-1, each call as sent and its result's first line."""
    transcript = tmp_path / "session.jsonl"
    long = "sleep 60; ls /home/someone/gpx-to-trip/runs/" + "x" * 200
    said = {
        "type": "assistant",
        "message": {
            "id": "m1",
            "usage": {"input_tokens": 1, "output_tokens": 1},
            "content": [{"type": "text", "text": "Checking the run."}],
        },
    }
    _write(
        transcript,
        [
            _assistant("m0", [("u0", "Read", {"file_path": "/repo/a.md"})], 10, 1),
            _results(("u0", "first line\nsecond")),
            said,
            _assistant("m1", [("u1", "Bash", {"command": long})], 10, 1),
            {
                "type": "user",
                "message": {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "u1",
                            "is_error": True,
                            "content": "Permission denied",
                        }
                    ],
                },
            },
            _assistant("m2", [("u2", "Bash", {"command": "echo later"})], 10, 1),
            _results(("u2", "later")),
        ],
    )

    turns = stats_module.turn_view(transcript, 2)

    assert [t["turn"] for t in turns] == [1, 2]
    assert turns[0]["calls"][0]["result"] == "first line"
    assert turns[1]["text"] == ["Checking the run."]
    assert turns[1]["calls"] == [
        {"tool": "Bash", "call": long, "result": "Permission denied", "error": True}
    ]
    assert stats_module.main([str(transcript), "--turn", "2"]) == 0
    printed = capsys.readouterr().out
    assert long in printed and "(failed)" in printed and "echo later" not in printed
    stats = stats_module.agent_stats(transcript, "coordinator")
    assert long in stats_module.render_markdown([stats], 5)


def test_errors_lists_every_agents_failed_calls_with_the_whole_message(tmp_path, capsys):
    transcript = tmp_path / "session.jsonl"
    message = "'x' is not a field of this response's data. Available at that level: a, b."
    refused = json.dumps(
        {
            "status": "error",
            "issues": [{"code": "field_unknown", "severity": "error", "message": message}],
        }
    )
    _write(
        transcript,
        [
            _at(
                _assistant(
                    "m0", [("u0", "Bash", {"command": "gpx-to-trip schema --field x"})], 10, 1
                ),
                0,
            ),
            _at(_results(("u0", refused)), 1),
            _at(_assistant("m1", [("u1", "Bash", {"command": "gpx-to-trip schema"})], 10, 1), 5),
            _at(_results(("u1", json.dumps({"status": "ok", "issues": []}))), 6),
        ],
    )
    workers = tmp_path / "session" / "subagents"
    workers.mkdir(parents=True)
    denied = _results(("v1", "<tool_use_error>File is covered by a deny rule.</tool_use_error>"))
    denied["message"]["content"][0]["is_error"] = True
    _write(
        workers / "agent-a1.jsonl",
        [
            _at(_assistant("w1", [("v1", "Write", {"file_path": "/x.json"})], 10, 1), 3),
            _at(denied, 4),
        ],
    )

    assert stats_module.main([str(transcript), "--errors", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["agent"], r["error"], r["retried"]) for r in rows] == [
        ("coordinator", "field_unknown", True),
        ("agent-a1", "<tool_use_error>File is covered by a deny rule.</tool_use_error>", False),
    ]
    assert rows[0]["message"] == f"field_unknown: {message}"
    assert rows[0]["call"] == "gpx-to-trip schema --field x"

    assert stats_module.main([str(transcript), "--errors"]) == 0
    assert message in capsys.readouterr().out


def test_reads_are_classed_by_where_the_file_came_from(tmp_path, capsys):
    transcript = tmp_path / "session.jsonl"
    run = f"/repo/runs/{RUN}"
    calls = [
        ("Write", {"file_path": f"{run}/drafts/plan-draft.json"}),
        (
            "Bash",
            {
                "command": f"R=runs/{RUN}; gpx-to-trip propose-stages --run $R > $TMPDIR/st.json; "
                "python3 -c \"import json,os; json.load(open(os.environ['TMPDIR']+'/st.json'))\""
            },
        ),
        (
            "Bash",
            {
                "command": f"R=runs/{RUN}; gpx-to-trip save-plan $R/drafts/plan-draft.json "
                f"--run $R; python3 - <<'E'\nimport json\nR='{run}/'\n"
                "d=json.load(open(R+'drafts/plan-draft.json'))\n"
                "e=json.load(open(R+'stages/stages-v1.json'))\n"
                "p=R+'plans/day-1-judgement.json'\njson.dump(d,open(p,'w'))\nE"
            },
        ),
        ("Bash", {"command": "jq .x /elsewhere/notes.json"}),
    ]
    entries = []
    for i, (tool, tool_input) in enumerate(calls):
        entries += [
            _at(_assistant(f"m{i}", [(f"u{i}", tool, tool_input)], 10, 1), 10 * i),
            _at(_results((f"u{i}", "ok")), 10 * i + 1),
        ]
    _write(transcript, entries)

    assert stats_module.main([str(transcript), "--reads", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [(r["read"], r["path"], r["from"]) for r in rows] == [
        ("saved response", "$TMPDIR/st.json", "propose-stages"),
        ("own", f"runs/{RUN}/drafts/plan-draft.json", "coordinator: Write"),
        ("run document", f"runs/{RUN}/stages/stages-v1.json", None),
        ("other", "/elsewhere/notes.json", None),
    ]

    assert stats_module.main([str(transcript), "--reads"]) == 0
    assert "4 in 3 calls" in capsys.readouterr().out.splitlines()[0]


def _compacted(at, before, after, ms):
    return {
        "type": "system",
        "subtype": "compact_boundary",
        "timestamp": at,
        "compactMetadata": {"preTokens": before, "postTokens": after, "durationMs": ms},
    }


def _schema(turn, *, fails):
    issues = [{"code": "field_unknown", "severity": "error", "message": "..."}] if fails else []
    answer = json.dumps({"status": "error" if fails else "ok", "issues": issues})
    call = (f"u{turn}", "Bash", {"command": f"gpx-to-trip schema --field f{turn}"})
    return [_assistant(f"m{turn}", [call], 10, 1), _results((f"u{turn}", answer))]


def test_a_summarised_context_is_told_with_the_failed_calls_after_it(tmp_path, capsys):
    """Each failed call belongs to the last summary before it, one before any to none."""
    transcript = tmp_path / "session.jsonl"
    start = {
        "type": "user",
        "timestamp": "2026-12-30T10:00:00Z",
        "message": {"role": "user", "content": "plan"},
    }
    _write(
        transcript,
        [
            start,
            *_schema(1, fails=True),
            _compacted("2026-12-30T10:33:00Z", 367525, 12047, 46000),
            *_schema(2, fails=True),
            *_schema(3, fails=False),
            *_schema(4, fails=True),
            _compacted("2026-12-30T11:00:00Z", 370000, 15000, 50500),
            *_schema(5, fails=True),
        ],
    )

    stats = stats_module.agent_stats(transcript, "coordinator")

    first, second = stats.summaries
    assert (first.at_s, first.after_turn, first.failed_turns) == (1980.0, 1, [2, 4])
    assert (first.tokens_before, first.tokens_after, first.seconds) == (367525, 12047, 46.0)
    assert (second.after_turn, second.failed_turns) == (4, [5])

    assert stats_module.main([str(transcript)]) == 0
    printed = capsys.readouterr().out
    assert "| 1980 | 1 | 367,525 | 12,047 | 46 | 2 of 4 (turns 2, 4) |" in printed


def test_a_context_never_summarised_says_nothing_of_it(tmp_path, capsys):
    assert stats_module.main([str(_session(tmp_path))]) == 0
    assert "Context summarised" not in capsys.readouterr().out


def test_each_script_call_has_one_use_and_the_counts_come_first(tmp_path, capsys):
    """One call of each use; a call that runs no Python and no jq is not listed."""
    run = f"runs/{RUN}"
    saved = f"open('{run}/drafts/change-2.json'.replace('2', '3'), 'w').write('{{}}')"
    calls = [
        ("Bash", {"command": f"uv run python scripts/runtime/export_dialogue.py {run}"}),
        ("Write", {"file_path": f"/repo/{run}/drafts/build.py", "content": saved}),
        ("Bash", {"command": f"python3 -I {run}/drafts/build.py"}),
        ("Bash", {"command": f"gpx-to-trip query-places --run {run} | jq .data"}),
        ("Bash", {"command": f"gpx-to-trip save-plan x --run {run} > $TMPDIR/a.json"}),
        ("Bash", {"command": "jq .data $TMPDIR/a.json"}),
        ("Bash", {"command": f"jq .days {run}/stages/stages-v1.json"}),
        ("Bash", {"command": "python3 -c 'print(1 + 1)'"}),
    ]
    entries = []
    for i, (tool, tool_input) in enumerate(calls):
        entries += [
            _at(_assistant(f"m{i}", [(f"u{i}", tool, tool_input)], 10, 1), 10 * i),
            _at(_results((f"u{i}", "ok")), 10 * i + 1),
        ]
    transcript = tmp_path / "session.jsonl"
    _write(transcript, entries)

    assert stats_module.main([str(transcript), "--scripts", "--json"]) == 0
    assert [r["use"] for r in json.loads(capsys.readouterr().out)] == [
        "a script of the repository",
        "writes a draft",
        "cuts a response down",
        "cuts a response down",
        "reads a run document",
        "other",
    ]
    assert stats_module.main([str(transcript), "--scripts"]) == 0
    said = capsys.readouterr().out
    assert said.splitlines()[0].endswith(": 6") and "- cuts a response down: 2" in said
