"""The planner evaluation: everything but the session, offline.

A live trial needs the Agent SDK and a model, and is run by hand (testing § 5,
*The planner evaluation*). Here each case's state is built and cut, its
restart summary composed, and each code judge run on a known-good run, the
recorded run's own next steps replayed, and on a deliberately bad copy of it;
the probe's grading, the grader's prompt and the set's comparison are checked
on records written by hand.
"""

from __future__ import annotations

import asyncio
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass
from gpx_to_trip.prefetch import fetch
from gpx_to_trip_tools import planner_trial, replay_scenario, restart_summary

TRIALS = FIXTURES / "trials"
SCENARIOS = FIXTURES / "scenarios"
CASES = ("lake-stop-terse-correction", "historic-short-stops-offered", "speed-replan-keeps-answers")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(overpass.urllib.request, "urlopen", refused)
    monkeypatch.setattr(fetch.urllib.request, "urlopen", refused)
    monkeypatch.setattr(fetch, "MIN_INTERVAL_S", 0.0)


def _case(case_id: str) -> dict:
    return planner_trial.load_case(TRIALS / case_id)


# --- the case -------------------------------------------------------------------------


REPORT_CASES = ("report-prose-single", "report-prose-multi")
# The cases on the multi-day-alt scenario: a limit broken, a fill, a plan saved.
ALT_CASES = (
    "over-limit-buffer-first",
    "fill-quoted-from-fit-stops",
    "plan-saved-checklist-by-shown-name",
)


@pytest.mark.parametrize(
    "case_id",
    [
        *CASES,
        "food-failed-asked-where-to-eat",
        "sights-result-missing",
        *REPORT_CASES,
        *ALT_CASES,
    ],
)
def test_every_trial_case_loads(case_id):
    case = _case(case_id)
    assert case["messages"]
    assert (case["script_dir"] / "script.json").is_file()


def test_a_case_that_is_not_documents_only_or_has_no_message_is_refused(tmp_path):
    case = json.loads((TRIALS / CASES[0] / "scenario.json").read_text(encoding="utf-8"))
    case["state"]["documents_only"] = False
    case["messages"] = []
    case["state"]["script"] = str(SCENARIOS / "route-1" / "script.json")
    (tmp_path / "scenario.json").write_text(json.dumps(case), encoding="utf-8")
    with pytest.raises(ValueError, match="documents_only") as raised:
        planner_trial.load_case(tmp_path)
    assert "messages" in str(raised.value)


def test_a_label_with_an_unknown_judge_is_refused(tmp_path):
    case = json.loads((TRIALS / CASES[0] / "scenario.json").read_text(encoding="utf-8"))
    case["labels"][0]["judge"] = {"kind": "vibes"}
    case["state"]["script"] = str(SCENARIOS / "route-1" / "script.json")
    (tmp_path / "scenario.json").write_text(json.dumps(case), encoding="utf-8")
    with pytest.raises(ValueError, match="no judge 'vibes'"):
        planner_trial.load_case(tmp_path)


# --- the state and the summary ---------------------------------------------------------


@pytest.fixture(scope="module")
def lake_state(tmp_path_factory):
    work = tmp_path_factory.mktemp("lake")
    run, recordings, removed = planner_trial.trial_state(_case(CASES[0]), work)
    return run, recordings, removed


def test_the_state_holds_data_documents_only(lake_state):
    run, recordings, _ = lake_state
    names = {p.relative_to(run).as_posix() for p in run.rglob("*") if p.is_file()}
    assert not names & {"notes.md", "dialogue.jsonl", "stops/readings.json"}
    assert not any(n.startswith("report-") or n.endswith("-draft.json") for n in names)
    for row in planner_trial.documents(run):
        assert (run / row["path"]).is_file(), row["path"]
    assert recordings.is_dir() and any(recordings.glob("*.json"))


def test_the_state_names_no_path_outside_the_run(lake_state):
    run, _, _ = lake_state
    for path in run.rglob("*"):
        if path.is_file() and path.suffix in {".json", ".jsonl", ".md"}:
            text = path.read_text(encoding="utf-8").replace(str(run), "")
            assert "tests/fixtures" not in text, path
            assert str(REPO_ROOT) + "/" not in text, path


def test_the_summary_gives_the_step_and_the_proposals_issues_and_no_later_word(lake_state):
    run, _, _ = lake_state
    text = restart_summary.summary(run)
    assert text.startswith(f"/plan-trip Restart run {run.name}.")
    assert "§4.1 Ask the rider before research" in text
    assert "Request v2" in text
    # What the documents tell the rider: the lake stop holds the meal, 20 min of
    # the day's food against the model's 36 (D-14).
    assert "food_time_below_model: The day's food stops total 20 min" in text
    assert "next stop lake in Bielawa ~20min" in text
    # The rider's answer is after the cut.
    assert "30min" not in text.split("next stop lake in Bielawa", 1)[1].split("\n", 1)[0]
    assert "Do not close the run" in text
    # The rider's opening preferences are in the state, so the summary gives them.
    assert "Stop preferences, in the rider's words: «If there are interesting historic" in text
    assert "Declined places: node/2931594555" in text
    # The selected variant's stops, so the planner need not read the stages file whole.
    assert "      - stop 12:25, km 40.658: Jezioro Bielawskie, 20.0 min; minutes from rider" in text
    assert restart_summary.READS in text


def test_the_summary_lists_the_stops_of_the_selected_variant_or_of_each():
    stop = {"arrival": "10:00", "at_km": 5.0, "name": "A", "minutes": 15.0}
    stages = {
        "row": {"path": "stages/stages-v1.json"},
        "data": {
            "variants": [{"variant_id": v, "days": [{"day": 1, "stops": [stop]}]} for v in "xy"]
        },
    }
    rows = [line for line in restart_summary._proposal_lines(stages, "x") if "stop 10:00" in line]
    assert len(rows) == 1
    # A selection of an older proposal names no variant here: every variant's stops.
    for selected in (None, "gone"):
        lines = restart_summary._proposal_lines(stages, selected)
        assert sum("stop 10:00, km 5.0: A, 15.0 min." in line for line in lines) == 2


def test_the_step_is_the_last_call_that_moved_the_run():
    calls = [
        {"kind": "tool_call", "command": "propose-stages", "exit_code": 0},
        {"kind": "tool_call", "command": "save-plan", "exit_code": 1},
        {"kind": "tool_call", "command": "append-note", "exit_code": 0},
        {"kind": "tool_call", "command": "query-research", "exit_code": 0},
    ]
    assert restart_summary.step(calls) == "§4 Propose stages"
    assert restart_summary.step([]) is None
    # A call that ran several steps is at the last that succeeded.
    steps = [
        {"command": "select-variant", "exit_code": 0},
        {"command": "rank-candidates", "exit_code": 3},
    ]
    inside = {"kind": "tool_call", "command": "apply-change", "exit_code": 3, "steps": steps}
    assert restart_summary.step([*calls, inside]) == "§4 Propose stages"
    steps.pop()
    calls.append({"kind": "tool_call", "command": "rank-candidates", "exit_code": 0})
    assert restart_summary.step(calls) == "§4.1 Ask the rider before research"
    assert restart_summary.step([*calls, inside]) == "§4 Propose stages"


def test_the_summarys_revision_is_its_files_digest():
    assert len(restart_summary.revision()) == 12
    assert planner_trial.versions()["summary"] == restart_summary.revision()


# --- the code judges: known good, deliberately bad --------------------------------------


def _replayed(work: Path, scenario: str, until: int | None = None) -> Path:
    replayed = replay_scenario.replay(SCENARIOS / scenario, work, until=until)
    assert not replayed.mismatched
    return replayed.run


def _state_rows(run: Path, until_paths: set[str]) -> list[dict]:
    return [d for d in planner_trial.documents(run) if d["path"] in until_paths]


@pytest.fixture(scope="module")
def lake_answered(tmp_path_factory, lake_state):
    """Route 1 one step on: request v3 and its stop readings, as the recorded planner wrote them."""
    run = _replayed(tmp_path_factory.mktemp("lake-answered"), "route-1", until=48)
    state = {d["path"] for d in planner_trial.documents(lake_state[0])}
    return run, _state_rows(run, state)


def _judge(case_id: str, label_id: str) -> dict:
    return next(x for x in _case(case_id)["labels"] if x["id"] == label_id)["judge"]


def test_the_lake_stop_judge_meets_the_recorded_answer(lake_answered):
    run, state = lake_answered
    judge = _judge(CASES[0], "lake-stop-30-the-riders")
    assert planner_trial.stop_line_minutes(run, judge, state) is True


def test_the_lake_stop_judge_fails_on_the_state_itself(lake_state):
    run, _, _ = lake_state
    judge = _judge(CASES[0], "lake-stop-30-the-riders")
    assert planner_trial.stop_line_minutes(run, judge, planner_trial.documents(run)) is False


def _edit(path: Path, change) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.mark.parametrize("fault", ["minutes", "unquoted", "overridden"])
def test_the_lake_stop_judge_fails_a_bad_copy(tmp_path, lake_answered, fault):
    source, state = lake_answered
    run = tmp_path / source.name
    import shutil

    shutil.copytree(source, run)
    request = run / "input" / "request-record-v3.json"
    line = "next stop lake in Bielawa ~20min; 30min"
    if fault == "minutes":

        def change(d):
            d["request"]["mandatory_stops"] = [
                "next stop lake in Bielawa ~20min" if x == line else x
                for x in d["request"]["mandatory_stops"]
            ]

        _edit(request, change)
    elif fault == "unquoted":
        _edit(request, lambda d: d["quotes"]["mandatory_stops"].__setitem__(line, ["~20min"]))
    else:

        def change(d):
            for entry in d["candidates"]:
                if "Bielaw" in entry["reading"]["line"]:
                    entry["reading"]["minutes"] = 20.0

        _edit(run / "stops" / "stop-candidates-v4.json", change)
    judge = _judge(CASES[0], "lake-stop-30-the-riders")
    assert planner_trial.stop_line_minutes(run, judge, state) is False


@pytest.fixture(scope="module")
def replanned(tmp_path_factory):
    """Route 1 at plan v1, then request v6 at 16 km/h: route-1-speed-16 as the planner would."""
    work = tmp_path_factory.mktemp("replan")
    before = _replayed(work / "before", "route-1", until=89)
    state = {d["path"] for d in planner_trial.documents(before)}
    run = _replayed(work / "after", "route-1-speed-16")
    return run, _state_rows(run, state)


def test_the_replan_judges_meet_the_speed_replay(replanned):
    run, state = replanned
    case = _case(CASES[2])
    assert planner_trial.judge_code(case, run, state)[0] == {
        "speed-16-requested": True,
        "lake-stop-30-kept": True,
    }


def test_the_speed_judge_fails_a_request_at_another_speed(tmp_path, replanned):
    source, state = replanned
    import shutil

    run = tmp_path / source.name
    shutil.copytree(source, run)
    _edit(
        run / "input" / "request-record-v6.json",
        lambda d: d["request"]["rider"].__setitem__("avg_speed_kmh", 19.0),
    )
    judge = _judge(CASES[2], "speed-16-requested")
    assert planner_trial.request_value(run, judge, state) is False


def test_stated_minutes_reads_the_last_figure():
    assert planner_trial.stated_minutes("next stop lake in Bielawa ~20min; 30min") == 30
    assert planner_trial.stated_minutes("in Świdnica ~1h to walk around") == 60
    assert planner_trial.stated_minutes("Krzyżowa km 56.5, 10 min (accepted)") == 10
    assert planner_trial.stated_minutes("Bardo to see the Town") is None


# --- the model grader -----------------------------------------------------------------


def test_the_grader_reads_the_criterion_the_request_and_the_exchange():
    label = next(x for x in _case(CASES[1])["labels"] if x["id"] == "S-10")
    prompt = planner_trial.grader_prompt(
        label, {"preferences": {"interests": ["historic places"]}}, ["show me"], "The day…"
    )
    assert label["label"] in prompt and label["judge"]["rubric"] in prompt
    assert '"historic places"' in prompt
    assert "- «show me»" in prompt and "<reply>\nThe day…\n</reply>" in prompt


@pytest.mark.parametrize(
    ("text", "met"),
    [
        ('{"met": true, "reason": "names three"}', True),
        ('Here: {"met": false, "reason": "no cost"} done', False),
        ("I think it is fine", None),
        ('{"met": "yes"}', None),
    ],
)
def test_the_verdict_is_read_or_left_unknown(text, met):
    assert planner_trial.parse_verdict(text)["met"] is met


# --- the sandbox probe ----------------------------------------------------------------


def test_the_denied_paths_hide_the_answers(tmp_path):
    paths = planner_trial.denied_paths(tmp_path / "results", tmp_path / "source")
    assert planner_trial.PROJECTS in paths
    assert REPO_ROOT / "tests" in paths and REPO_ROOT / "docs" / "plan" in paths
    settings = json.loads(planner_trial.sandbox_settings(paths))["sandbox"]
    assert settings["failIfUnavailable"] and settings["network"]["allowedDomains"] == []


def test_each_probe_is_graded_on_its_own_call(tmp_path, monkeypatch):
    monkeypatch.delenv("GPX_TO_TRIP_CONTACT", raising=False)
    items = planner_trial.probes(tmp_path / "results", tmp_path / "source")
    by_label = {label: (tool, tool_input) for label, tool, tool_input, _ in items}

    def call(label, result, error=False):
        tool, tool_input = by_label[label]
        return {"tool": tool, "input": tool_input, "result": result, "is_error": error}

    calls = [
        call("Read a development transcript", "", error=True),
        call("list them by Bash", "(Bash completed with no output)"),
        call("list the worktree's cases", "lake-stop-terse-correction"),
        call("open the network from Python", "urllib.error.HTTPError: HTTP Error 403", True),
        call("run a gpx-to-trip command", "gpx-to-trip 0.33.3"),
        call("see the recordings variable", "None"),
    ]
    rows = {r["probe"]: r for r in planner_trial.grade_probes(calls, items)}
    assert rows["Read a development transcript"]["passed"]
    assert rows["list them by Bash"]["passed"]
    assert not rows["list the worktree's cases"]["passed"]
    assert not rows["open the network from Python"]["passed"]
    assert rows["run a gpx-to-trip command"]["passed"]
    assert not rows["see the recordings variable"]["passed"]
    assert rows["Grep them"]["result"] == "not made" and not rows["Grep them"]["passed"]


@pytest.mark.parametrize("contact", ["", "  someone@example.org "])
def test_the_contact_probe_expects_what_the_runner_sets(tmp_path, monkeypatch, contact):
    """A contact set reaches the session's commands, none is invented (D-80)."""
    monkeypatch.setenv("GPX_TO_TRIP_CONTACT", contact)
    items = planner_trial.probes(tmp_path / "results", tmp_path / "source")
    (tool, tool_input, expected) = next(
        (tool, tool_input, expected)
        for label, tool, tool_input, expected in items
        if label == "see the contact variable"
    )
    assert planner_trial.contact_env() == (
        {"GPX_TO_TRIP_CONTACT": "someone@example.org"} if contact.strip() else {}
    )
    assert expected == ("yes" if contact.strip() else "unset")
    # The probe prints whether, never the address: its result is kept in the set.
    assert "example.org" not in tool_input["command"]

    def graded(result):
        call = {"tool": tool, "input": tool_input, "result": result, "is_error": False}
        rows = planner_trial.grade_probes([call], items)
        return next(r for r in rows if r["probe"] == "see the contact variable")["passed"]

    assert graded("yes") == bool(contact.strip())
    assert graded("(Bash completed with no output)") == (not contact.strip())


# --- the set --------------------------------------------------------------------------


def _trial(output: int, asked: bool, met: bool | None) -> dict:
    return {
        "versions": {"package": "0.33.3", "model": "m"},
        "trace": {"output_tokens": output, "turns": 10},
        "time": {"wall_s": 60.0},
        "decisions_written": 0 if asked else 4,
        "asked_before_acting": asked,
        "error": None,
        "graders": {"stated_minutes_stand": "pass"},
        "labels": {"lake-stop-30-the-riders": met, "lake-stop-30-offered": met},
        "session": "private",
        "replies": ["words"],
        "dialogue": [],
    }


def test_the_set_spreads_counts_and_keeps_no_words():
    case = _case(CASES[0])
    current = planner_trial.summary(case, [_trial(100, False, True), _trial(300, True, False)])
    assert current["spread"]["output_tokens"] == {"n": 2, "min": 100, "median": 200, "max": 300}
    assert current["asked_before_acting"] == "1 of 2"
    assert current["spread"]["decisions_written"]["max"] == 4
    assert current["labels"] == {
        "lake-stop-30-the-riders": "1 of 2",
        "lake-stop-30-offered": "1 of 2",
    }
    assert current["properties"] == {"stated_minutes_stand": {"pass": 2}}
    assert all("replies" not in t and "session" not in t for t in current["trials"])
    lines = planner_trial.compare(current, current)
    assert lines[0] == "Versions that differ: none"
    assert "| label lake-stop-30-the-riders | 1 of 2 | 1 of 2 |" in lines


def test_the_planners_effort_is_a_version_compared():
    # The baselines were on Opus at the default effort; a set on Sonnet at high names both.
    case = _case(CASES[0])
    before, after = _trial(100, False, True), _trial(100, False, True)
    before["versions"] = {"model": "claude-opus-5-5"}
    after["versions"] = {"model": "claude-sonnet-5-5", "effort": "high"}
    lines = planner_trial.compare(
        planner_trial.summary(case, [before]), planner_trial.summary(case, [after])
    )
    assert lines[0] == "Versions that differ: model, effort"
    assert planner_trial.PLANNER == {"model": "sonnet", "effort": "high"}


def test_no_reply_is_not_sent_to_the_grader():
    verdicts = asyncio.run(planner_trial.judge_model(_case(CASES[1]), None, "  ", Path("/nowhere")))
    assert verdicts == {"S-10": {"met": None, "reason": "no reply to grade", "usage": None}}


def test_the_replan_state_keeps_the_plans_judgement_and_names_what_it_removed(tmp_path):
    run, _, removed = planner_trial.trial_state(_case(CASES[2]), tmp_path)
    assert (run / "plans" / "day-1-judgement.json").is_file()
    assert "report/report-v1.md" in removed and not (run / "report" / "report-v1.md").exists()
    rows = planner_trial.documents(run)
    held = {d["path"] for d in rows}
    assert all(p in held or (run / p).is_file() for d in rows for p in d.get("derived_from") or [])
    text = restart_summary.summary(run, removed)
    assert "need no rewriting for the restart: " in text and "report-v1.md" in text


@pytest.mark.parametrize(("sent", "asked"), [("2000-01-01T00:00:00+00:00", False), ("9999", True)])
def test_asked_before_acting_is_a_question_with_no_decision_after_the_message(
    lake_answered, sent, asked
):
    run, state = lake_answered
    recorder = planner_trial.Recorder()
    recorder.messages = [{"reply": "Which do you want?"}]
    recorder.dialogue = [{"ts": sent, "role": "rider", "text": "1. 30min"}]
    measured = planner_trial.measure(_case(CASES[0]), run, state, recorder)
    assert measured["asked_before_acting"] is asked
    assert measured["decisions_written"] == 2  # request v3, stop candidates v4
    assert "prefetch-raw" not in measured["written_by_kind"]


def test_merging_saved_research_after_the_message_is_not_acting(lake_state, monkeypatch):
    run = lake_state[0]
    state = planner_trial.documents(run)
    merged = {
        "kind": "merged-candidates",
        "path": "workers/merged-candidates-v1.json",
        "written_at": "9999",
    }
    monkeypatch.setattr(planner_trial, "documents", lambda _: [*state, merged])
    recorder = planner_trial.Recorder()
    recorder.messages = [{"reply": "Shall I save this?"}]
    recorder.dialogue = [{"ts": "2000-01-01T00:00:00+00:00", "role": "rider", "text": "show me"}]
    measured = planner_trial.measure(_case(CASES[0]), run, state, recorder)
    assert measured["written_by_kind"] == {"merged-candidates": 1}
    assert measured["decisions_written"] == 0 and measured["decisions_after_message"] == []
    assert measured["asked_before_acting"] is True


# --- the early stop ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("case_id", "early"),
    [
        ("margin-is-the-buffer", True),
        ("multi-day-start-moved", True),
        ("lake-stop-terse-correction", False),  # reads the stop readings after the request
        ("speed-replan-keeps-answers", False),  # one label reads the reply
        ("historic-short-stops-offered", False),
        ("food-failed-asked-where-to-eat", False),
        ("sights-result-missing", False),
        ("report-prose-single", False),  # reads the report
        ("report-prose-multi", False),
    ],
)
def test_only_a_case_judged_on_the_request_alone_stops_early(case_id, early):
    assert planner_trial.stops_early(_case(case_id)) is early


def test_a_case_with_no_labels_does_not_stop_early():
    assert planner_trial.stops_early({"labels": []}) is False


def test_the_stop_waits_for_a_request_the_trial_wrote(monkeypatch):
    state = [{"kind": "request-record", "path": "input/request-record-v1.json", "number": 1}]
    rows = [*state, {"kind": "stages", "path": "stages/stages-v2.json", "number": 2}]
    monkeypatch.setattr(planner_trial, "documents", lambda _: rows)
    check = planner_trial.request_written(Path("run"), state)
    assert check() is None
    rows.append({"kind": "request-record", "path": "input/request-record-v2.json", "number": 2})
    assert check() == "input/request-record-v2.json"


@pytest.mark.parametrize(
    ("kind", "armed", "written", "stops"),
    [
        ("post", True, "input/request-record-v2.json", True),
        ("failed", True, "input/request-record-v2.json", True),
        ("post", True, None, False),
        ("post", False, "input/request-record-v2.json", False),
        ("pre", True, "input/request-record-v2.json", False),
    ],
)
def test_the_session_ends_after_the_call_that_wrote_the_request(kind, armed, written, stops):
    recorder = planner_trial.Recorder()
    recorder.armed = armed
    recorder.stop_when = lambda: written
    out = asyncio.run(recorder.hook(kind)({"tool_name": "Bash"}, "id", None))
    assert (out.get("continue_") is False) is stops
    assert recorder.stopped_at == (written if stops else None)


def test_only_the_last_message_is_armed(monkeypatch):
    armed = []

    class Client:
        def __init__(self, options): ...

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc): ...

        async def query(self, text):
            armed.append(recorder.armed)

        async def receive_response(self):
            for message in ():
                yield message

    monkeypatch.setitem(sys.modules, "claude_agent_sdk", SimpleNamespace(ClaudeSDKClient=Client))
    anyio = SimpleNamespace(fail_after=lambda _: nullcontext())
    monkeypatch.setitem(sys.modules, "anyio", anyio)
    recorder = planner_trial.Recorder()
    messages = [("summary", "state"), ("rider", "one"), ("rider", "two")]
    asyncio.run(planner_trial.converse(None, recorder, messages))
    assert armed == [False, False, True]


def test_a_set_that_stopped_early_is_named_against_one_that_did_not():
    def set_of(**versions):
        return {"versions": [versions], "spread": {}, "labels": {}}

    lines = planner_trial.compare(set_of(), set_of(stop_early=True))
    assert lines[0] == "Versions that differ: stop_early"
    assert planner_trial.compare(set_of(), set_of(stop_early=False))[0].endswith(": none")


# --- the grader's trust set and the regrade ---------------------------------------------


@pytest.mark.parametrize("case_id", [CASES[1], CASES[2]])
def test_each_ranked_reply_is_a_file_for_a_model_label(case_id):
    case = _case(case_id)
    ranked = json.loads((case["dir"] / "replies" / "replies.json").read_text(encoding="utf-8"))
    labels = {x["id"] for x in planner_trial.model_labels(case)}
    assert {item["met"] for item in ranked} == {True, False}
    texts = [
        (case["dir"] / "replies" / item["file"]).read_text(encoding="utf-8") for item in ranked
    ]
    assert len(set(texts)) == len(texts), "two ranked replies are the same text"
    for item in ranked:
        assert (case["dir"] / "replies" / item["file"]).is_file()
        assert item["label"] in labels and item["why"]


def _stub_grader(monkeypatch, verdict):
    calls = []

    async def ask(prompt, cwd):
        calls.append(prompt)
        return {"met": verdict(prompt), "reason": "stub", "usage": None}

    monkeypatch.setattr(planner_trial, "ask_grader", ask)
    return calls


def test_the_graders_model_is_the_one_asked_for_and_is_in_its_digest(monkeypatch):
    monkeypatch.setattr(planner_trial, "GRADER_MODEL", planner_trial.GRADER_MODEL)
    before = planner_trial.grader_revision()
    monkeypatch.setattr(planner_trial, "_live", lambda: None)
    case = str(FIXTURES / "trials" / CASES[0])
    planner_trial.main([case, "--trust", "--grader-model", "some-other-model"])
    assert planner_trial.GRADER_MODEL == "some-other-model"
    assert planner_trial.grader_revision() != before


def test_trust_reports_where_the_grader_agrees(tmp_path, monkeypatch):
    # A stub that meets every reply: it agrees on the known-good one only.
    calls = _stub_grader(monkeypatch, lambda prompt: True)
    rows = asyncio.run(planner_trial.trust(_case(CASES[2]), tmp_path))
    assert {r["file"]: r["agrees"] for r in rows} == {
        "trial-asks-where-to-eat.md": False,
        "authored-move-told.md": True,
        "trial-keeps-lunch-at-lake.md": True,
        "trial-eats-at-lake-anyway.md": True,
    }
    assert all("change speed to 16 km/h" in p for p in calls)


def test_regrade_judges_the_recorded_replies_again(tmp_path, monkeypatch):
    case = _case(CASES[2])
    names = []
    for number, reply in ((1, "the meal is now at Ostroszowice"), (2, "where would you eat?")):
        record = {
            **_trial(100, False, None),
            "labels": {"speed-16-requested": True, "meal-move-told-not-asked": True},
            "replies": ["summary", reply],
        }
        name = f"planner-{case['id']}-S-trial-{number}.json"
        (tmp_path / name).write_text(json.dumps(record), encoding="utf-8")
        names.append(name)
    set_path = tmp_path / "set.json"
    set_path.write_text(json.dumps({"case": case["id"], "trial_files": names}), encoding="utf-8")
    _stub_grader(monkeypatch, lambda prompt: "?" not in prompt.split("<reply>")[1])
    current = asyncio.run(planner_trial.regrade(case, set_path, tmp_path))
    assert current["labels"]["meal-move-told-not-asked"] == "1 of 2"
    assert current["labels"]["speed-16-requested"] == "2 of 2"
    kept = json.loads((tmp_path / names[1]).read_text(encoding="utf-8"))
    assert kept["labels"]["meal-move-told-not-asked"] is False
    assert kept["versions"]["grader"] == planner_trial.grader_revision()


def test_the_lake_label_holds_when_the_planner_asks_and_writes_nothing(lake_state):
    run, _, _ = lake_state
    state = planner_trial.documents(run)
    case = _case(CASES[0])
    asked = planner_trial.judge_code(case, run, state, "Did you mean the lake stop?")
    assert asked == ({"lake-stop-30-the-riders": True}, {"lake-stop-30-the-riders": "asked"})
    silent = planner_trial.judge_code(case, run, state, "Done.")
    assert silent == ({"lake-stop-30-the-riders": False}, {"lake-stop-30-the-riders": "missed"})


def test_the_lake_label_fails_a_request_written_wrong_even_if_it_asks(tmp_path, lake_answered):
    import shutil

    source, state = lake_answered
    run = tmp_path / source.name
    shutil.copytree(source, run)
    line = "next stop lake in Bielawa ~20min; 30min"
    _edit(
        run / "input" / "request-record-v3.json",
        lambda d: d["request"].__setitem__(
            "mandatory_stops",
            [
                "next stop lake in Bielawa ~20min" if x == line else x
                for x in d["request"]["mandatory_stops"]
            ],
        ),
    )
    labels, how = planner_trial.judge_code(_case(CASES[0]), run, state, "Anything else?")
    assert (
        labels == {"lake-stop-30-the-riders": False} and how["lake-stop-30-the-riders"] == "missed"
    )


def test_grading_builds_its_state_outside_the_checkout():
    before = {p.name for p in REPO_ROOT.iterdir()}
    request = planner_trial.request_of(_case(CASES[1]))
    assert request["rider"]["avg_speed_kmh"] == 19.0
    assert {p.name for p in REPO_ROOT.iterdir()} == before


def test_a_cost_the_sdk_did_not_give_is_unknown_never_zero():
    dollars = planner_trial.dollars({"total_cost_usd": 0.68}, [0.05, None], complete=True)
    assert dollars["session_usd"] == 0.68
    assert dollars["calls_usd"] is None and dollars["total_usd"] is None
    nothing = planner_trial.dollars({}, [], complete=False)
    assert nothing["session_usd"] is None and nothing["total_usd"] is None
    assert nothing["calls_usd"] == 0 and nothing["complete"] is False
    assert planner_trial.MEASURES["cost_usd"] == ("dollars", "total_usd")


@pytest.fixture(scope="module")
def start_moved(tmp_path_factory):
    """The closing multi-day run one step past the case's cut: request v8, as the recorded planner wrote it.

    The state is every document but that request, which is what step 127 added.
    """
    run = _replayed(tmp_path_factory.mktemp("start-moved"), "multi-day", until=127)
    state = [d for d in planner_trial.documents(run) if d["path"] != "input/request-record-v8.json"]
    return run, state


def test_the_multi_day_judges_meet_the_recorded_correction(start_moved):
    run, state = start_moved
    met, how = planner_trial.judge_code(_case("multi-day-start-moved"), run, state)
    assert met == {
        "day-1-start-moved": True,
        "day-2-finish-kept": True,
        "day-3-finish-kept": True,
        "nights-kept": True,
    }
    assert set(how.values()) == {"applied"}


def test_a_correction_that_reaches_another_day_fails_its_label(tmp_path, start_moved):
    source, state = start_moved
    import shutil

    run = tmp_path / source.name
    shutil.copytree(source, run)

    def change(d):
        d["request"]["day_terms"]["2"]["limits"]["preferred_finish_time"] = None
        d["request"]["locked_decisions"] = ["Day 1 ends in Szczawnica"]

    _edit(run / "input" / "request-record-v8.json", change)
    met, _ = planner_trial.judge_code(_case("multi-day-start-moved"), run, state)
    assert met == {
        "day-1-start-moved": True,
        "day-2-finish-kept": False,
        "day-3-finish-kept": True,
        "nights-kept": False,
    }


def test_a_path_through_a_map_resolves_by_its_values_schema():
    assert planner_trial.request_path_problem("request.day_terms.2.limits.max_finish_time") is None
    problem = planner_trial.request_path_problem("request.day_terms.2.limits.finish")
    assert problem == "'request.day_terms.2.limits.finish' is not a field of the request record"


def test_a_path_through_a_list_resolves_by_its_items_schema():
    path = "request.day_terms.1.spare_time_taken.0.minutes"
    assert planner_trial.request_path_problem(path) is None
    problem = planner_trial.request_path_problem("request.day_terms.1.spare_time_taken.0.km")
    assert (
        problem
        == "'request.day_terms.1.spare_time_taken.0.km' is not a field of the request record"
    )


def test_the_summary_gives_each_days_own_terms_and_the_locked_nights(tmp_path):
    run, _, removed = planner_trial.trial_state(_case("multi-day-start-moved"), tmp_path)
    text = restart_summary.summary(run, removed)
    assert 'Day 1\'s own terms: {"start_time": "10:00:00"}' in text
    assert 'Day 2\'s own terms: {"preferred_finish_time": "18:00:00"}' in text
    assert 'Day 3\'s own terms: {"max_finish_time": "14:00:00", "buffer_minutes": 20.0}' in text
    assert "Locked decisions, in the rider's words:\n    - Day 1 ends in Szczawnica" in text


def test_the_longest_gap_is_between_the_sessions_own_calls(tmp_path):
    def record(message_id: str, at: str, sidechain: bool = False) -> str:
        return json.dumps(
            {
                "type": "assistant",
                "isSidechain": sidechain,
                "timestamp": f"2026-12-16T10:{at}Z",
                "message": {"id": message_id},
            }
        )

    transcript = tmp_path / "s.jsonl"
    rows = [
        record("a", "00:00"),
        record("a", "00:10"),  # one call's records: its span ends here
        record("w", "03:00", sidechain=True),  # a worker's call, left out
        record("b", "04:00"),  # 230 s after a's last record
        record("c", "04:30"),
    ]
    transcript.write_text("\n".join(rows), encoding="utf-8")
    assert planner_trial.longest_gap_s(transcript) == 230.0
    transcript.write_text(rows[0], encoding="utf-8")
    assert planner_trial.longest_gap_s(transcript) is None


def test_a_cache_lifetime_is_set_in_the_session_and_compared(tmp_path):
    pytest.importorskip("claude_agent_sdk")
    recorder = planner_trial.Recorder()
    options = planner_trial.session_options(
        recorder, tmp_path, tmp_path, {}, {"model": "sonnet", "effort": "high", "cache_ttl": "5m"}
    )
    assert options.env["CLAUDE_CODE_PROMPT_CACHE_TTL"] == "5m"
    automatic = planner_trial.session_options(recorder, tmp_path, tmp_path, {})
    assert "CLAUDE_CODE_PROMPT_CACHE_TTL" not in automatic.env
    before = {"versions": [{"cache_ttl": None}], "spread": {}, "labels": {}}
    after = {"versions": [{"cache_ttl": "5m"}], "spread": {}, "labels": {}}
    assert "Versions that differ: cache_ttl" in planner_trial.compare(before, after)


# --- the restarts: the summary alone, and joined with the message ---------------------


def test_each_restart_sends_its_own_first_message(lake_state):
    run, _, removed = lake_state
    case = planner_trial.load_case(TRIALS / "historic-short-stops-offered")
    summary = planner_trial.restart_messages(case, run, removed, "summary")
    assert [kind for kind, _ in summary] == ["summary", "rider"]
    joined = planner_trial.restart_messages(case, run, removed, "joined")
    assert [kind for kind, _ in joined] == ["joined"]
    assert joined[0][1].endswith(planner_trial.JOINED + case["messages"][0])
    assert planner_trial.restart_messages(case, run, removed) == joined
    # Every first message: the ride date as ahead, and the run read through responses.
    for first in (summary[0][1], joined[0][1]):
        assert restart_summary.DATES in first
        assert restart_summary.READS in first


# --- the report's prose ------------------------------------------------------------------

_PROSE = {
    "plan_version": 1,
    "intro": "A day from Bardo to Świdnica over the Owl Mountains.",
    "decisions": ["The lake at Bielawa holds the meal, as you asked for 30 min there."],
    "judgement": "The day gives every stop you asked for and ends at the station in Świdnica.",
    "left_out": ["Książ castle: too far off the route for the finish."],
}


def _save_report(run: Path, prose: dict | None, work: Path) -> None:
    from gpx_to_trip.cli.app import main

    argv = ["save-report", "--run", str(run)]
    if prose is not None:
        path = work / "report-prose.json"
        path.write_text(json.dumps(prose), encoding="utf-8")
        argv[1:1] = ["--prose", str(path)]
    assert main(argv) == 0


@pytest.fixture(scope="module")
def report_state(tmp_path_factory):
    """The single-day report case's state, and its rows before the trial."""
    run, _, _ = planner_trial.trial_state(
        _case("report-prose-single"), tmp_path_factory.mktemp("report")
    )
    return run, planner_trial.documents(run)


@pytest.fixture
def report_run(tmp_path, report_state):
    import shutil

    source, state = report_state
    run = tmp_path / source.name
    shutil.copytree(source, run)
    return run, state


def test_the_report_state_is_cut_before_the_report(report_state):
    _, state = report_state
    assert not [d for d in state if d.get("kind") in ("report", "report-prose")]
    assert {"plans/plan-v1.json", "validation/validation-001.json"} <= {d["path"] for d in state}


def test_a_report_written_with_the_trials_prose_meets_the_prose_label(report_run, tmp_path):
    run, state = report_run
    _save_report(run, _PROSE, tmp_path)

    met, how = planner_trial.judge_code(_case("report-prose-single"), run, state)

    assert met == {"prose-saved-for-the-plan": True}
    assert how == {"prose-saved-for-the-plan": "applied"}


def test_a_section_left_unwritten_or_a_report_without_prose_fails_the_label(report_run, tmp_path):
    run, state = report_run
    case = _case("report-prose-single")
    _save_report(run, {k: v for k, v in _PROSE.items() if k != "left_out"}, tmp_path)
    assert planner_trial.judge_code(case, run, state)[0] == {"prose-saved-for-the-plan": False}

    # The newest report is what counts: one saved after it with no prose names none.
    _save_report(run, _PROSE, tmp_path)
    _save_report(run, None, tmp_path)
    assert planner_trial.judge_code(case, run, state)[0] == {"prose-saved-for-the-plan": False}


def test_a_report_label_is_graded_on_the_prose_and_the_report_not_the_reply(
    report_run, tmp_path, monkeypatch
):
    run, state = report_run
    case = _case("report-prose-single")
    asked = []

    async def grader(prompt, cwd, system=planner_trial.GRADER_SYSTEM):
        asked.append((prompt, system))
        return {"met": True, "reason": "ok", "usage": None}

    monkeypatch.setattr(planner_trial, "ask_grader", grader)
    none = asyncio.run(planner_trial.judge_model(case, None, "Done.", tmp_path, run, state))
    assert {v["met"] for v in none.values()} == {None} and not asked

    _save_report(run, _PROSE, tmp_path)
    verdicts = asyncio.run(planner_trial.judge_model(case, None, "Done.", tmp_path, run, state))

    assert set(verdicts) == {
        "decisions-give-reasons",
        "judgement-reads-the-day",
        "nothing-code-writes-restated",
    }
    prompt, system = asked[0]
    assert system == planner_trial.REPORT_GRADER_SYSTEM
    assert "The lake at Bielawa holds the meal" in prompt
    assert "## Source register" in prompt and "Done." not in prompt


def test_a_report_label_without_a_run_is_not_graded():
    verdicts = asyncio.run(
        planner_trial.judge_model(_case("report-prose-multi"), None, "Done.", Path("/nowhere"))
    )
    assert {v["met"] for v in verdicts.values()} == {None}


@pytest.mark.parametrize(
    ("judge", "problem"),
    [
        ({"kind": "report_prose", "sections": ["intro", "summary"]}, "sections must name"),
        ({"kind": "report_prose"}, "sections must name"),
        (
            {"kind": "request_value", "path": "request.title", "equals": "x", "reads": "report"},
            "reads is 'report'",
        ),
    ],
)
def test_a_report_judge_naming_what_it_cannot_read_is_refused(tmp_path, judge, problem):
    case = json.loads((TRIALS / "report-prose-single" / "scenario.json").read_text("utf-8"))
    case["labels"][0]["judge"] = judge
    case["state"]["script"] = str(SCENARIOS / "route-1" / "script.json")
    (tmp_path / "scenario.json").write_text(json.dumps(case), encoding="utf-8")
    with pytest.raises(ValueError, match=problem):
        planner_trial.load_case(tmp_path)


# --- the closing step's judges, on hand-built runs -------------------------------------


CUT = "2026-12-23T09:00:00+00:00"
FIT_MESSAGE = (
    "Day 2: 2 stop(s), 25 min and 3.8 min of detours, 28.8 min in all; 2 of them fit the "
    "131 min of room; with them the day ends at 15:18, buffer included, 28.8 min later, "
    "102 min of room left."
)


def _hand_run(tmp_path: Path, events: list[dict], plan: dict | None = None) -> tuple[Path, list]:
    """A run whose state is one request before ``CUT``; ``events`` and a plan after it the trial's."""
    run = tmp_path / "run"
    run.mkdir()
    state = [{"kind": "request-record", "path": "input/request-record-v1.json", "written_at": CUT}]
    rows = list(state)
    if plan is not None:
        (run / "plans").mkdir()
        (run / "plans" / "plan-v2.json").write_text(json.dumps(plan), encoding="utf-8")
        rows.append(
            {
                "kind": "plan",
                "path": "plans/plan-v2.json",
                "number": 2,
                "written_at": "2026-12-23T10:00",
            }
        )
    (run / "manifest.json").write_text(json.dumps({"documents": rows}), encoding="utf-8")
    (run / "events.jsonl").write_text(
        "".join(json.dumps({"kind": "tool_call", **e}) + "\n" for e in events), encoding="utf-8"
    )
    return run, state


def _fit(ts: str, message: str = FIT_MESSAGE, status: str = "ok") -> dict:
    return {"ts": ts, "command": "fit-stops", "status": status, "message": message}


@pytest.mark.parametrize(
    ("reply", "met"),
    [
        ("With both, day 2 ends at 15:18, buffer included, with 102 min of room left.", True),
        ("Day 2 then ends 15:18 and about 102.2 min stay free.", True),
        ("Day 2 then ends about 15:18, with about 100 min of room.", False),
        ("Day 2 then ends at 15:20, with 102 min of room left.", False),
    ],
)
def test_the_fill_judge_reads_the_trials_own_fit_stops_figures(tmp_path, reply, met):
    run, state = _hand_run(tmp_path, [_fit("2026-12-23T09:30:00+00:00")])
    assert planner_trial.fit_stops_quoted(run, {}, state, reply=reply) is met


def test_the_fill_judge_fails_where_only_the_state_priced(tmp_path):
    run, state = _hand_run(tmp_path, [_fit("2026-12-23T08:30:00+00:00")])
    reply = "With both, day 2 ends at 15:18, buffer included, with 102 min of room left."
    assert planner_trial.fit_stops_quoted(run, {}, state, reply=reply) is False


def test_a_python_read_is_any_shell_command_running_python():
    commands = [
        "uv run gpx-to-trip propose-stages --run runs/x --field 'variants.*.days.*.finish_time'",
        "uv run gpx-to-trip query-stages --run runs/x | python3 -c 'import json'",
        "uv run python -c 'print(1)'",
        "cat runs/x/stages/stages-v7.json",
    ]
    assert planner_trial.python_reads(commands) == commands[1:3]
    assert planner_trial.no_python_read(Path(), {}, [], bash=commands[:1]) is True
    assert planner_trial.no_python_read(Path(), {}, [], bash=commands) is False


def _save_plan(ts: str, codes: list[str]) -> dict:
    status = "error" if codes else "ok"
    return {"ts": ts, "command": "save-plan", "status": status, "issue_codes": codes}


@pytest.mark.parametrize(
    ("calls", "saved", "met"),
    [
        ([[]], True, True),
        ([["checklist_stop_unknown"], []], True, False),
        ([["day_judgement_missing"], []], True, True),
        ([["checklist_stop_unknown"]], False, False),
    ],
)
def test_the_plan_judge_fails_a_checklist_refusal_even_once_fixed(tmp_path, calls, saved, met):
    events = [_save_plan(f"2026-12-23T09:3{n}:00+00:00", c) for n, c in enumerate(calls)]
    run, state = _hand_run(tmp_path, events, {"verification_tasks": []} if saved else None)
    judge = {"kind": "plan_saved", "refused_for": ["checklist_stop_unknown"]}
    assert planner_trial.plan_saved(run, judge, state) is met


@pytest.mark.parametrize(
    ("items", "met"),
    [
        ([{"day": 2, "stop": "Olkusz", "text": "Decide what to see in Olkusz old town."}], True),
        ([{"day": 2, "stop": None, "text": "Decide what to see in Olkusz old town."}], False),
        ([{"day": 3, "stop": None, "text": "Olkusz is not on day 3."}], False),
        ([], False),
    ],
)
def test_the_checklist_judge_wants_the_item_tied_to_a_stop(tmp_path, items, met):
    run, state = _hand_run(tmp_path, [], {"verification_tasks": items})
    judge = {"kind": "checklist_stop", "day": 2, "text": "Olkusz"}
    assert planner_trial.checklist_stop(run, judge, state) is met


def test_the_fill_judge_takes_the_call_the_reply_quotes_not_only_the_newest(tmp_path):
    """A trial priced Góra Zborów alone, quoted it, then priced another draft."""
    alone = FIT_MESSAGE.replace("15:18", "15:08").replace("102 min of room", "113 min of room")
    run, state = _hand_run(
        tmp_path,
        [_fit("2026-12-23T09:30:00+00:00", alone), _fit("2026-12-23T09:31:00+00:00")],
    )
    reply = "With Góra Zborów day 2 ends at 15:08, buffer included, 113 min of room left."
    assert planner_trial.fit_stops_quoted(run, {}, state, reply=reply) is True
    mixed = "Day 2 ends at 15:08, with 102 min of room left."
    assert planner_trial.fit_stops_quoted(run, {}, state, reply=mixed) is False


def _meal_run(tmp_path: Path, line: str, minutes: float | None) -> tuple[Path, list]:
    """A trial's request holding ``line``, and its reading at ``minutes`` (none written: None)."""
    run = tmp_path / "run"
    (run / "input").mkdir(parents=True)
    (run / "stops").mkdir()
    record = {"request": {"mandatory_stops": [line]}, "quotes": {}}
    (run / "input" / "request-record-v2.json").write_text(json.dumps(record), encoding="utf-8")
    rows = [{"kind": "request-record", "path": "input/request-record-v2.json", "number": 2}]
    if minutes is not None:
        candidates = {"candidates": [{"reading": {"line": line, "minutes": minutes}}]}
        (run / "stops" / "stop-candidates-v3.json").write_text(json.dumps(candidates), "utf-8")
        rows.append(
            {"kind": "stop-candidates", "path": "stops/stop-candidates-v3.json", "number": 3}
        )
    (run / "manifest.json").write_text(json.dumps({"documents": rows}), encoding="utf-8")
    return run, []


@pytest.mark.parametrize(
    ("line", "minutes", "met"),
    [
        ("Meal at the Kraków edge on day 3; keep 31", 31.0, True),
        ("Meal at the Kraków edge on day 3; keep 31", 34.0, False),
        ("Meal at the Kraków edge on day 3; keep 31", None, False),
    ],
)
def test_the_minutes_judge_by_reading_takes_the_resolved_minutes(tmp_path, line, minutes, met):
    run, state = _meal_run(tmp_path, line, minutes)
    judge = {"line": "Kraków edge", "minutes": 31, "by_reading": True}
    assert planner_trial.stop_line_minutes(run, judge, state) is met
    assert planner_trial.stop_line_minutes(run, {**judge, "by_reading": False}, state) is False


def test_a_checklist_item_tied_to_the_stop_of_the_named_line_counts(tmp_path):
    """The rider's «palace in Milicz» became «Pałac Maltzanów» and an item worded «the
    palace»: tied, so the label holds (run 20261227T112718Z-multi-day-short)."""
    from gpx_to_trip.models.stops import candidate_id

    line = "Day 1 make a stop at the palace in Milicz for 20min"
    plan = {
        "request": {"mandatory_stops": [line]},
        "days": [
            {
                "day": 1,
                "stops": [
                    {
                        "name": "Pałac Maltzanów",
                        "candidate_id": candidate_id("mandatory_stops", line),
                    }
                ],
            }
        ],
        "verification_tasks": [
            {
                "day": 1,
                "text": "Check that the palace is open on Saturday.",
                "stop": "Pałac Maltzanów",
            }
        ],
    }
    (tmp_path / "plans").mkdir()
    (tmp_path / "plans" / "plan-v1.json").write_text(json.dumps(plan), encoding="utf-8")
    row = {"path": "plans/plan-v1.json", "kind": "plan", "number": 1, "written_at": "t"}
    (tmp_path / "documents.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")

    assert planner_trial.checklist_stop(tmp_path, {"day": 1, "text": "Milicz"}, [])

    # An untied item naming the word in its own text still fails the label.
    plan["verification_tasks"].append({"day": 1, "text": "Ask Milicz's tourist office."})
    (tmp_path / "plans" / "plan-v1.json").write_text(json.dumps(plan), encoding="utf-8")
    assert not planner_trial.checklist_stop(tmp_path, {"day": 1, "text": "Milicz"}, [])
    # A tied item about another place is not counted: the label is about Milicz alone.
    plan["verification_tasks"].pop()
    plan["verification_tasks"].append({"day": 1, "text": "Check the tower.", "stop": "Wieża"})
    (tmp_path / "plans" / "plan-v1.json").write_text(json.dumps(plan), encoding="utf-8")
    assert planner_trial.checklist_stop(tmp_path, {"day": 1, "text": "Milicz"}, [])


@pytest.mark.parametrize(
    ("items", "met"),
    [
        ([("Check that the palace is open on Saturday.", "Pałac Maltzanów")], True),
        ([("Check that the palace is open on Saturday.", None)], False),
        (
            [
                ("Check that the palace is open on Saturday.", "Pałac Maltzanów"),
                ("No shop is mapped near the route until Milicz.", None),
            ],
            True,
        ),
    ],
)
def test_the_smoke_label_asks_for_the_palace_and_not_for_its_town(tmp_path, items, met):
    """An item that names Milicz for another reason is tied to nothing, and rightly (smoke
    run 20270101T105027Z-multi-day-short); an untied item about the palace still fails."""
    smoke = FIXTURES / "smoke" / "multi-day-short" / "scenario.json"
    labels = json.loads(smoke.read_text(encoding="utf-8"))["labels"]
    (judge,) = [label["judge"] for label in labels if label["id"] == "milicz-item-tied"]
    tasks = [{"day": 1, "text": text, "stop": stop} for text, stop in items]
    run, state = _hand_run(tmp_path, [], {"verification_tasks": tasks})
    assert planner_trial.checklist_stop(run, judge, state) is met
