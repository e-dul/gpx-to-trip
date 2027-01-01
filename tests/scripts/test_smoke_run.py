"""The smoke run: everything but the session, offline.

A live run needs the Agent SDK, a model and the network, and is run by hand
(testing § 13, *The smoke run*). Here the draft scenarios load, a bad one is
refused, and on route 1's replayed run (the L1 script, the recorded run's own
steps) the proposal and the plan are read by the register's names, the
turning point fires, the labels are judged, and the runner's own record
helpers are checked on records written by hand.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from contextlib import nullcontext
from pathlib import Path

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip_tools import replay_scenario

_spec = importlib.util.spec_from_file_location(
    "smoke_run", REPO_ROOT / "scripts" / "testing" / "smoke_run.py"
)
smoke_run = importlib.util.module_from_spec(_spec)
sys.modules["smoke_run"] = smoke_run
_spec.loader.exec_module(smoke_run)

SMOKE = FIXTURES / "smoke"
DRAFTS = ("route-1-baseline", "route-1-lake-edit")


@pytest.fixture(scope="module")
def route_1(tmp_path_factory) -> Path:
    """Route 1's script replayed whole: the recorded run's proposals, selections and plan."""
    work = tmp_path_factory.mktemp("route-1")
    replayed = replay_scenario.replay(FIXTURES / "scenarios" / "route-1", work)
    assert not replayed.mismatched
    return replayed.run


@pytest.mark.parametrize("name", DRAFTS)
def test_each_draft_scenario_loads(name):
    scenario = smoke_run.load_scenario(SMOKE / name)
    assert scenario["probe_file"].name == "single-day.json"
    assert scenario["opening"].startswith("/plan-trip @example/single-day.gpx")


def test_the_multi_day_scenario_loads():
    scenario = smoke_run.load_scenario(SMOKE / "multi-day-short")
    assert scenario["probe_file"].name == "multi-day-short.json"
    assert scenario["opening"].startswith("/plan-trip @example/multi-day-short.gpx")


def _two_day_run(folder: Path, plans: list[list[dict]], answered: dict[int, int]) -> Path:
    """A run holding ``plans`` (each its days) and, per day in ``answered``, a research plan
    with a worker result that spent that many retrievals."""
    rows = []

    def write(kind: str, number: int, body: dict) -> None:
        path = f"{kind}-{number}.json"
        (folder / path).write_text(json.dumps(body))
        rows.append({"kind": kind, "number": number, "path": path})

    for number, days in enumerate(plans, 1):
        write("plan", number, {"days": days})
    for number, (day, spent) in enumerate(answered.items(), 1):
        write("research-plan", number, {"version": number, "day": day})
        write("worker-result", number, {"research_plan_version": number, "retrievals_spent": spent})
    (folder / "manifest.json").write_text(json.dumps({"documents": rows}))
    return folder


def _day(number: int, end_km: float, start: str, *stops: tuple[str, int]) -> dict:
    return {
        "day": number,
        "end_km": end_km,
        "start_time": start,
        "stops": [{"name": name, "minutes": minutes} for name, minutes in stops],
    }


DAY_1 = _day(1, 78.0, "09:00:00", ("Pałac w Miliczu", 20))


def test_a_named_stop_is_looked_for_on_its_day(tmp_path):
    days = [DAY_1, _day(2, 152.5, "09:00:00", ("Zamek Książąt Głogowskich", 30))]
    run = _two_day_run(tmp_path, [days], {})
    assert smoke_run.place_in_plan(run, {"day": 1, "name": "Pałac w Miliczu"}, [])
    assert not smoke_run.place_in_plan(run, {"day": 2, "name": "Pałac w Miliczu"}, [])
    assert smoke_run.place_in_plan(run, {"name": "Pałac w Miliczu"}, [])


@pytest.mark.parametrize(("end_km", "met"), [(78.0, True), (75.5, True), (99.0, False)])
def test_a_days_end_is_judged_by_its_kilometre(tmp_path, end_km, met):
    run = _two_day_run(tmp_path, [[_day(1, end_km, "09:00:00")]], {})
    judge = {"day": 1, "km": 78, "tolerance_km": 3}
    assert smoke_run.day_ends_at_km(run, judge, []) is met
    assert not smoke_run.day_ends_at_km(run, {**judge, "day": 2}, [])


@pytest.mark.parametrize(
    ("answered", "met"),
    [({1: 4, 2: 6}, True), ({2: 6}, False), ({1: 0, 2: 6}, False), ({}, False)],
)
def test_a_day_is_researched_by_a_result_that_spent_retrievals(tmp_path, answered, met):
    run = _two_day_run(tmp_path, [], answered)
    assert smoke_run.days_researched(run, {"days": [1, 2]}, []) is met


@pytest.mark.parametrize(
    ("later", "met"),
    [
        ([DAY_1], True),
        ([_day(1, 78.0, "10:00:00", ("Pałac w Miliczu", 20))], False),
        ([_day(1, 69.5, "09:00:00", ("Pałac w Miliczu", 20))], False),
        ([_day(1, 78.0, "09:00:00", ("Pałac w Miliczu", 30))], False),
        ([_day(1, 78.0, "09:00:00")], False),
        ([], False),
    ],
)
def test_a_day_is_kept_only_as_the_first_plan_had_it(tmp_path, later, met):
    run = _two_day_run(tmp_path, [[DAY_1], later], {})
    assert smoke_run.day_kept(run, {"day": 1}, []) is met


def test_a_day_is_not_kept_where_no_second_plan_was_saved(tmp_path):
    run = _two_day_run(tmp_path, [[DAY_1]], {})
    assert not smoke_run.day_kept(run, {"day": 1}, [])


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"opening": " "}, "no opening"),
        ({"stop": {"rider_messages": 8}}, "stop is not"),
        ({"rider": [{"text": "x", "strength": "firm"}]}, "rider:"),
        ({"turns": [{"id": "t", "after": {"said": True}, "say": "x"}]}, "a turn is not"),
        ({"probes": "../../probes/none.json"}, "is no file"),
        ({"level": "L2a"}, "not an L3 trial"),
        # 0.36.0 removed the field; two labels read it until a closing run.
        (
            {
                "labels": [
                    {
                        "id": "meal",
                        "label": "x",
                        "measures": "compliance",
                        "judge": {
                            "kind": "request_value",
                            "path": "request.rider.meal_minutes",
                            "equals": 40,
                        },
                    }
                ]
            },
            "'request.rider.meal_minutes' is not a field of the request record",
        ),
        # A smoke run judges no reply and no command: the label would pass on nothing.
        (
            {
                "labels": [
                    {
                        "id": "python",
                        "label": "x",
                        "measures": "compliance",
                        "judge": {"kind": "no_python_read"},
                    }
                ]
            },
            "no_python_read reads a trial's reply or commands",
        ),
    ],
)
def test_a_bad_scenario_is_refused(tmp_path, change, problem):
    folder = tmp_path / "smoke" / "bad"
    folder.mkdir(parents=True)
    (tmp_path / "probes").mkdir()
    shutil.copy(FIXTURES / "probes" / "single-day.json", tmp_path / "probes")
    scenario = json.loads((SMOKE / "route-1-baseline" / "scenario.json").read_text())
    (folder / "scenario.json").write_text(json.dumps({**scenario, **change}))
    with pytest.raises(ValueError, match=problem):
        smoke_run.load_scenario(folder)


def test_a_turn_whose_verbatim_is_not_a_boolean_is_refused(tmp_path):
    folder = tmp_path / "smoke" / "bad"
    folder.mkdir(parents=True)
    (tmp_path / "probes").mkdir()
    shutil.copy(FIXTURES / "probes" / "single-day.json", tmp_path / "probes")
    scenario = json.loads((SMOKE / "route-1-baseline" / "scenario.json").read_text())
    turn = {"id": "t", "after": {"plan_saved": True}, "say": "x", "verbatim": "yes"}
    (folder / "scenario.json").write_text(json.dumps({**scenario, "turns": [turn]}))
    with pytest.raises(ValueError, match="verbatim is true or false"):
        smoke_run.load_scenario(folder)


def test_a_verbatim_turn_is_the_riders_answer_as_written_and_no_other_is():
    turn = {"id": "t", "after": {"plan_saved": True}, "say": "Keep the night.", "verbatim": True}
    answer = smoke_run.verbatim_answer(turn)
    assert (answer["reply"], answer["accept"], answer["cost_usd"]) == ("Keep the night.", False, 0)
    assert smoke_run.verbatim_answer({**turn, "verbatim": False}) is None
    assert smoke_run.verbatim_answer(None) is None


def test_the_proposal_and_the_plan_are_read_by_the_registers_names(route_1):
    for names in (smoke_run.proposal_names(route_1), smoke_run.plan_names(route_1)):
        assert {"Przełęcz Wilcza", "Twierdza Srebrna Góra", "Jezioro Bielawskie"} <= set(names)


def test_the_lake_turn_fires_on_a_proposal_holding_the_lake_once(route_1):
    scenario = smoke_run.load_scenario(SMOKE / "route-1-lake-edit")
    assert smoke_run.due_turn(scenario, route_1, set())["id"] == "lake-30"
    assert smoke_run.due_turn(scenario, route_1, {"lake-30"}) is None
    assert smoke_run.due_turn(scenario, None, set()) is None


def test_a_turn_waits_for_its_documents(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "manifest.json").write_text(json.dumps({"documents": []}))
    scenario = smoke_run.load_scenario(SMOKE / "route-1-lake-edit")
    assert smoke_run.due_turn(scenario, run, set()) is None


def test_the_labels_on_route_1s_run(route_1):
    labels = smoke_run.judge_labels(smoke_run.load_scenario(SMOKE / "route-1-lake-edit"), route_1)
    # The recorded rider made the lake 30 min, at 19 km/h; the opening's other words were not said.
    assert labels["lake-stop-30-kept"] is True
    assert labels["wilcza-in-plan"] and labels["fortress-in-plan"] and labels["lake-in-plan"]
    assert labels["speed-19"] is True
    # Late in the run: «In Świdnica plan 40min for a meal in town center», a meal line (D-90).
    assert labels["meal-40-minutes"] is True


def test_a_stop_line_at_other_minutes_is_missed(route_1, tmp_path):
    run = Path(shutil.copytree(route_1, tmp_path / route_1.name))
    judge = {"kind": "stop_line_minutes", "line": "Bielaw", "minutes": 30}
    assert smoke_run.stop_line_minutes(run, judge, [])
    assert not smoke_run.stop_line_minutes(run, {**judge, "minutes": 40}, [])


def test_with_no_run_every_label_is_unjudged():
    scenario = smoke_run.load_scenario(SMOKE / "route-1-baseline")
    assert set(smoke_run.judge_labels(scenario, None).values()) == {None}


def test_a_stage_document_opened_by_script_is_reported():
    calls = [
        {
            "tool": "Bash",
            "input": {"command": "python3 -c 'json.load(open(\"stages/stages-v2.json\"))'"},
        },
        {"tool": "Read", "input": {"file_path": "/x/runs/r/stages/adjustment-v1.json"}},
        {"tool": "Bash", "input": {"command": "uv run gpx-to-trip propose-stages --run r"}},
        {"tool": "Write", "input": {"file_path": "/x/runs/r/stages/stages-v3.json"}},
    ]
    assert len(smoke_run.stages_opened(calls)) == 2


def test_caps_are_read_at_a_share_of_their_value():
    scenario = {"stop": {"rider_messages": 8, "output_tokens": 75000, "wall_s": 2700}}
    recorder = smoke_run.Recorder()
    recorder.messages = [{"kind": "opening"}] + [{"kind": "rider"}] * 6 + [{"kind": "progress"}] * 3
    recorder.output_tokens = 10_000
    assert smoke_run.caps_reached(scenario, recorder, 100.0, 0.8) == ["rider_messages"]
    assert smoke_run.caps_reached(scenario, recorder, 2700.0, 1.0) == ["wall_s"]


class _Block:
    def __init__(self, text):
        self.text = text


def _message(kind: str, **fields):
    return type(kind, (), fields)()


def test_the_recorder_keeps_the_planners_texts_and_tracks_tasks():
    recorder = smoke_run.Recorder()
    recorder.start("/plan-trip …", "opening")
    recorder.take(_message("TaskStartedMessage", task_id="t1"))
    recorder.take(
        _message("AssistantMessage", content=[_Block("Run open.")], parent_tool_use_id=None)
    )
    recorder.take(
        _message("AssistantMessage", content=[_Block("worker text")], parent_tool_use_id="x")
    )
    recorder.take(
        _message("AssistantMessage", content=[_Block("1. Date?")], parent_tool_use_id=None)
    )
    recorder.take(_message("ResultMessage", result="1. Date?", usage={"output_tokens": 120}))
    assert recorder.dialogue[-1] == {
        **recorder.dialogue[-1],
        "role": "planner",
        "text": "Run open.\n\n1. Date?",
    }
    assert recorder.open_tasks == {"t1"}
    assert recorder.output_tokens == 120
    recorder.take(_message("TaskNotificationMessage", task_id="t1"))
    assert not recorder.open_tasks


def test_an_opening_attachment_is_seen_before_the_first_assistant_turn(tmp_path):
    transcript = tmp_path / "s.jsonl"
    rows = [
        {"type": "user", "message": {"content": "/plan-trip @example/single-day.gpx"}},
        {
            "type": "attachment",
            "attachment": {"type": "file", "filename": "example/single-day.gpx"},
        },
        {"type": "assistant"},
    ]
    transcript.write_text("\n".join(json.dumps(r) for r in rows))
    assert smoke_run.opening_attachment(transcript) is True
    transcript.write_text("\n".join(json.dumps(r) for r in (rows[0], rows[2], rows[1])))
    assert smoke_run.opening_attachment(transcript) is False
    assert smoke_run.opening_attachment(tmp_path / "absent.jsonl") is None


def _run_record(**change) -> dict:
    record = {
        "stop": "closed",
        "reliability": "reliable",
        "properties": {"ids_resolve": "pass"},
        "labels": {"wilcza-in-plan": True},
        "cost": {"output_tokens": 50_000, "turns": 80},
        "rider_cost": {"output_tokens": 4000},
        "rider_messages": 6,
        "stages_opened": 0,
        "time": {"wall_s": 1500.0, "rider_s": 40.0},
        "versions": {"package": "0.33.4"},
        "fired": [],
        "complaints": [],
        "dialogue": [],
    }
    return {**record, **change}


def test_an_unreliable_run_counts_in_no_k_of_n():
    scenario = smoke_run.load_scenario(SMOKE / "route-1-baseline")
    runs = [_run_record(), _run_record(reliability="unreliable", labels={"wilcza-in-plan": False})]
    current = smoke_run.summary(scenario, runs)
    assert current["labels"]["wilcza-in-plan"] == "1 of 1"
    assert current["reliability"] == {"reliable": 1, "unreliable": 1}
    assert "dialogue" not in current["runs"][0]
    lines = smoke_run.compare(
        None, current, {"rider_messages": 8, "output_tokens": 75000, "wall_s": 2700}
    )
    assert lines[0].startswith("Against the caps (largest run / cap): rider_messages 6 / 8")
    assert lines[1] == "No earlier set: this set's figures only."
    assert any(line.startswith("| output_tokens |") for line in lines)


def test_a_run_cut_by_an_error_counts_in_no_k_of_n():
    scenario = smoke_run.load_scenario(SMOKE / "route-1-baseline")
    runs = [
        _run_record(),
        _run_record(stop="error", error="ResultError: limit", labels={"wilcza-in-plan": False}),
    ]
    current = smoke_run.summary(scenario, runs)
    assert current["labels"]["wilcza-in-plan"] == "1 of 1"
    assert current["stops"] == {"closed": 1, "error": 1}


def test_the_planner_session_reads_no_uv_warning(tmp_path, monkeypatch):
    """VIRTUAL_ENV is emptied, not inherited from the runner's environment."""
    import types

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeAgentOptions = lambda **kwargs: kwargs
    fake.HookMatcher = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    monkeypatch.setenv("VIRTUAL_ENV", "/elsewhere/.venv")
    smoke = smoke_run.session_options(
        smoke_run.Recorder(), tmp_path, tmp_path / "results", tmp_path / "source", "recorded", {}
    )
    trial = smoke_run.planner_trial.session_options(
        smoke_run.planner_trial.Recorder(), tmp_path / "results", tmp_path / "source", {}
    )
    assert smoke["env"]["VIRTUAL_ENV"] == trial["env"]["VIRTUAL_ENV"] == ""


def test_the_planner_session_lists_the_planning_skill_alone(tmp_path, monkeypatch):
    """Not the project's development skills, nor Claude Code's own, beside it."""
    import types

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeAgentOptions = lambda **kwargs: kwargs
    fake.HookMatcher = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    smoke = smoke_run.session_options(
        smoke_run.Recorder(), tmp_path, tmp_path / "results", tmp_path / "source", "recorded", {}
    )
    trial = smoke_run.planner_trial.session_options(
        smoke_run.planner_trial.Recorder(), tmp_path / "results", tmp_path / "source", {}
    )
    assert smoke["skills"] == trial["skills"] == ["plan-trip"]
    for options in (smoke, trial):
        assert not set(options["allowed_tools"]) & {"Write", "Edit"}
        assert {"Write", "Edit"} <= set(options["tools"])
    assert smoke["setting_sources"] == trial["setting_sources"] == ["project"]


def test_the_session_cost_is_the_last_results_running_total():
    recorder = smoke_run.Recorder()
    for total in (0.4, 1.1):
        recorder.start("…", "rider")
        recorder.take(
            _message(
                "ResultMessage",
                result="ok",
                usage={},
                total_cost_usd=total,
                model_usage={"claude-sonnet-5-5": {"costUSD": total}},
            )
        )
    rider = [{"cost_usd": 0.02}, {"cost_usd": 0.03}]
    dollars = smoke_run.planner_trial.dollars(
        recorder.result, [c["cost_usd"] for c in rider], complete=True
    )
    assert dollars == {
        "session_usd": 1.1,
        "by_model": {"claude-sonnet-5-5": 1.1},
        "calls_usd": 0.05,
        "total_usd": 1.15,
        "complete": True,
    }
    assert smoke_run.MEASURES["cost_usd"] == ("dollars", "total_usd")


# --- the graded recorded mode ---------------------------------------------------------


@pytest.mark.parametrize("network", ["live", "recorded"])
def test_the_workers_are_live_in_both_modes_and_only_live_has_a_network(
    tmp_path, monkeypatch, network
):
    import types

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeAgentOptions = lambda **kwargs: kwargs
    fake.HookMatcher = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    options = smoke_run.session_options(
        smoke_run.Recorder(), tmp_path, tmp_path / "results", tmp_path / "source", network, {}
    )
    assert {"Agent", "WebSearch", "WebFetch"} <= set(options["tools"])
    assert not {"Agent", "WebSearch", "WebFetch"} & set(options["disallowed_tools"])
    recorded = network == "recorded"
    assert ("GPX_TO_TRIP_RECORDINGS" in options["env"]) is recorded
    domains = json.loads(options["settings"])["sandbox"]["network"]["allowedDomains"]
    assert domains == ([] if recorded else smoke_run.DOMAINS)


@pytest.mark.parametrize("prefetch", [True, False])
def test_the_prefetch_is_switched_off_only_when_asked(tmp_path, monkeypatch, prefetch):
    import types

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeAgentOptions = lambda **kwargs: kwargs
    fake.HookMatcher = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    options = smoke_run.session_options(
        smoke_run.Recorder(),
        tmp_path,
        tmp_path / "results",
        tmp_path / "source",
        "recorded",
        {},
        prefetch,
    )
    assert options["env"].get("GPX_TO_TRIP_PREFETCH") == (None if prefetch else "off")


@pytest.mark.parametrize("contact", [None, "", "someone@example.org"])
def test_the_runners_contact_is_passed_through_only_where_set(tmp_path, monkeypatch, contact):
    import types

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeAgentOptions = lambda **kwargs: kwargs
    fake.HookMatcher = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    if contact is None:
        monkeypatch.delenv("GPX_TO_TRIP_CONTACT", raising=False)
    else:
        monkeypatch.setenv("GPX_TO_TRIP_CONTACT", contact)
    options = smoke_run.session_options(
        smoke_run.Recorder(), tmp_path, tmp_path / "results", tmp_path / "source", "live", {}
    )
    assert options["env"].get("GPX_TO_TRIP_CONTACT") == (contact or None)


@pytest.mark.parametrize("ttl", [None, "5m", "1h"])
def test_the_cache_lifetime_is_set_only_when_asked(tmp_path, monkeypatch, ttl):
    import types

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeAgentOptions = lambda **kwargs: kwargs
    fake.HookMatcher = lambda **kwargs: kwargs
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    options = smoke_run.session_options(
        smoke_run.Recorder(),
        tmp_path,
        tmp_path / "results",
        tmp_path / "source",
        "recorded",
        {"cache_ttl": ttl},
    )
    assert options["env"].get("CLAUDE_CODE_PROMPT_CACHE_TTL") == ttl


def test_a_call_no_recording_answered_is_named(tmp_path):
    events = [
        {"command": "find-places-along-route", "issue_codes": ["places_outside_radius"]},
        {"command": "prefetch-references", "issue_codes": ["recording_missing"]},
        {"kind": "overpass_query"},
    ]
    (tmp_path / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    assert smoke_run.recording_misses(tmp_path) == ["prefetch-references"]
    assert smoke_run.recording_misses(None) == []


def test_the_pages_are_the_trials_own_and_discoverys_answers_the_repositorys(tmp_path):
    scenario = {"track": "example/single-day.gpx"}
    discovery, pages = smoke_run.recording_sources(scenario, tmp_path / "repo")
    assert discovery == tmp_path / "repo" / "tests" / "fixtures" / "recordings" / "single-day"
    assert pages == tmp_path / "recordings" / "single-day"


def test_the_live_probes_are_waited_out_for_the_queries_declared_timeout():
    """The planner repeats the probes' queries; Overpass refuses a repeat younger
    than the query's declared timeout as `duplicate_query` (D-11)."""
    from gpx_to_trip.constants.network import DEFAULT_QUERY_TIMEOUT_S

    slept: list[float] = []
    assert smoke_run.wait_out_probes(sleep=slept.append) == DEFAULT_QUERY_TIMEOUT_S
    assert slept == [DEFAULT_QUERY_TIMEOUT_S]


def test_the_conversation_over_the_sdk_waits_for_a_background_turn(tmp_path, monkeypatch):
    """The way with no server: a reply that asks nothing waits for the worker's own turn."""
    import asyncio
    import types

    said = {"parent_tool_use_id": None}
    replies = [
        [
            _message("TaskStartedMessage", task_id="t"),
            _message("AssistantMessage", content=[_Block("Research is running.")], **said),
            _message("ResultMessage", result="", usage={"output_tokens": 5}),
        ],
        [
            _message("TaskNotificationMessage", task_id="t"),
            _message("AssistantMessage", content=[_Block("Lunch where?")], **said),
            _message("ResultMessage", result="", usage={"output_tokens": 5}),
        ],
        [
            _message("AssistantMessage", content=[_Block("Done.")], **said),
            _message("ResultMessage", result="", usage={"output_tokens": 5}),
        ],
    ]
    heard: list[str] = []

    class Client:
        def __init__(self, options):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *problem):
            heard.append("left")

        async def query(self, text):
            heard.append(text)
            if text == "At noon":
                (tmp_path / "runs" / "r").mkdir(parents=True)
                (tmp_path / "runs" / "r" / "manifest.json").write_text('{"status": "complete"}')

        async def receive_response(self):
            for message in replies.pop(0):
                yield message

    async def rider(brief, dialogue, cwd, **_):
        assert dialogue[-1]["text"] == "Lunch where?"
        return {"reply": "At noon"}

    fake = types.ModuleType("claude_agent_sdk")
    fake.ClaudeSDKClient = Client
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", fake)
    # As the SDK, `anyio` comes with the trials' group alone; no turn here runs out of time.
    in_time = types.SimpleNamespace(cancelled_caught=False)
    anyio = types.SimpleNamespace(
        fail_after=lambda _: nullcontext(), move_on_after=lambda _: nullcontext(in_time)
    )
    monkeypatch.setitem(sys.modules, "anyio", anyio)
    monkeypatch.setattr(smoke_run.rider_model, "rider_turn", rider)
    recorder = smoke_run.Recorder()
    scenario = {
        "opening": "/plan-trip",
        "rider": [],
        "stop": {"rider_messages": 9, "output_tokens": 999, "wall_s": 99},
    }
    talk = smoke_run.SdkTalk(None, recorder)
    outcome = asyncio.run(smoke_run.converse(scenario, talk, recorder, tmp_path, tmp_path, "none"))
    assert (outcome["stop"], heard) == ("closed", ["/plan-trip", "At noon", "left"])
    assert [m["kind"] for m in recorder.messages] == ["opening", "continued", "rider"]


def test_recorded_delays_reach_the_session_and_need_every_answer_timed(tmp_path):
    for delays in (True, False):
        env = smoke_run.session_env(tmp_path, "recorded", {}, True, delays)
        assert env.get("GPX_TO_TRIP_RECORDED_DELAYS") == ("on" if delays else None)

    committed, own = tmp_path / "committed", tmp_path / "own"
    for folder, attempt in ((committed, {"status": 200}), (own, {"status": 200, "took_s": 4.0})):
        folder.mkdir()
        (folder / "overpass-a.json").write_text(json.dumps({"attempts": [attempt]}))
    assert smoke_run.untimed_recordings((committed,)) == ["overpass-a.json"]
    assert smoke_run.untimed_recordings((committed, own)) == []


def test_recorded_delays_are_refused_on_a_live_network(capsys):
    with pytest.raises(SystemExit):
        smoke_run.main(["tests/fixtures/smoke/multi-day-short", "--recorded-delays"])
    assert "needs --network recorded" in capsys.readouterr().err
