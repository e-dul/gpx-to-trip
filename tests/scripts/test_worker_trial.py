"""The worker benchmark, live: everything but the session, offline.

A live trial needs the Agent SDK, a model and the web, and is run by hand
(testing § 7, *The worker benchmark, live*). Here the trial's state is built,
a recorded worker result stands in for the worker's, and the figures, labels,
time, spread and comparison are checked on it.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass, prefetch

_spec = importlib.util.spec_from_file_location(
    "worker_trial", REPO_ROOT / "scripts" / "testing" / "worker_trial.py"
)
worker_trial = importlib.util.module_from_spec(_spec)
sys.modules["worker_trial"] = worker_trial
_spec.loader.exec_module(worker_trial)

CASES = FIXTURES / "workers"
INPUTS = FIXTURES / "scenarios" / "route-1" / "inputs"
# The results route 1's workers wrote, as its script saves them.
RECORDED = {
    "research-sights": INPUTS / "047-research-sights-plan-1.json",
    "research-services": INPUTS / "044-research-services-plan-1.json",
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(overpass.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch, "MIN_INTERVAL_S", 0.0)


def _case(case_id: str) -> dict:
    return worker_trial.load_case(CASES / case_id)


def _trial(case_id: str, work, result: dict | None = None):
    """A trial's state, the worker's file written as ``result``, measured with no transcript."""
    case = _case(case_id)
    run, brief_path = worker_trial.trial_state(case, work)
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    if result is not None:
        (run / "workers" / "inbox").mkdir(parents=True, exist_ok=True)
        with open(brief["output_path"], "w", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False)
    return case, run, brief_path, worker_trial.measure_trial(case, run, brief_path, None)


def _recorded(worker: str) -> dict:
    return json.loads(RECORDED[worker].read_text(encoding="utf-8"))


def test_every_case_loads():
    cases = sorted(p.name for p in CASES.iterdir() if (p / "scenario.json").is_file())
    assert cases == [
        "services-constant",
        "services-empty",
        "services-route-2",
        "sights-constant",
        "sights-empty",
    ]
    for name in cases:
        case = _case(name)
        assert case["id"] == name and case["level"] == "L2b"
        assert (case["script_dir"] / "scenario.json").is_file()


def test_a_case_holds_no_contact_and_no_session():
    extract = sys.modules.get("extract_scenario") or worker_trial._script(
        "testing/extract_scenario"
    )
    for path in CASES.rglob("*.json"):
        text = path.read_text(encoding="utf-8")
        assert not extract.EMAIL.findall(text) + extract.PHONE.findall(text), path
        assert str(Path.home()) not in text, path
        if path.name == "benchmark.json":
            assert not [t for t in json.loads(text)["trials"] if set(t) & {"session", "started"}]


def test_a_bad_case_is_refused(tmp_path):
    case = json.loads((CASES / "sights-constant" / "scenario.json").read_text(encoding="utf-8"))
    case["state"]["brief"]["kind"] = "half"
    case["state"]["script"] = "nowhere.json"
    case["labels"][0]["judge"]["kind"] = "a feeling"
    (tmp_path / "scenario.json").write_text(json.dumps(case), encoding="utf-8")
    with pytest.raises(ValueError) as raised:
        worker_trial.load_case(tmp_path)
    message = str(raised.value)
    assert "state.brief is not {worker, kind}" in message
    assert "state.script nowhere.json is no file" in message
    assert "no judge 'a feeling'" in message
    case["extra"] = 1
    (tmp_path / "scenario.json").write_text(json.dumps(case), encoding="utf-8")
    with pytest.raises(ValueError, match="extra is not a scenario key"):
        worker_trial.load_case(tmp_path)


def test_the_constant_brief_is_the_runs_own(tmp_path):
    case = _case("sights-constant")
    run, brief_path = worker_trial.trial_state(case, tmp_path)
    assert run.parent == tmp_path / "runs"
    assert brief_path == "workers/brief-research-sights-v1.json"
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    names = [c["name"] for c in brief["candidates"]]
    assert "Twierdza Srebrna Góra" in names
    assert brief["ride_date"] == "2026-11-28"
    assert brief["output_path"].startswith(str(run))


def test_route_2s_services_brief_carries_the_stores_facts_and_not_the_chains_homepage(tmp_path):
    case = _case("services-route-2")
    run, brief_path = worker_trial.trial_state(case, tmp_path)
    assert brief_path == "workers/brief-research-services-v1.json"
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    assert brief["ride_date"] == "2026-12-04"
    dinos = [c for c in brief["candidates"] if c["name"] == "Dino"]
    assert dinos and all(c["chain_facts"] for c in dinos)
    # The store holds Dino's facts for PL: its homepage is left unfetched (D-80).
    assert not [p for c in dinos for p in c["prefetched"]]
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    top_up = next(
        json.loads((run / d["path"]).read_text(encoding="utf-8"))
        for d in reversed(manifest["documents"])
        if d["kind"] == "prefetch"
    )
    assert {h["url"] for h in top_up["homepages"]} == {"https://www.marketdino.pl/"}


def test_the_empty_brief_holds_nothing_and_is_listed(tmp_path):
    case = _case("services-empty")
    run, brief_path = worker_trial.trial_state(case, tmp_path)
    assert brief_path == "workers/brief-research-services-v2.json"
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    assert brief["candidates"] == brief["first_round"] == brief["settled"] == []
    assert brief["retrieval_quota"] == brief["candidate_floor"] == 0
    assert brief["output_path"] == str(run / "workers" / "inbox" / "research-services-empty.json")
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    row = next(d for d in manifest["documents"] if d["path"] == brief_path)
    assert row["kind"] == "brief" and row["discriminator"] == "research-services"
    assert row["parameters"]["trial"] == "empty"


def test_a_recorded_result_measures_as_task_6_did(tmp_path):
    _, _, _, record = _trial("sights-constant", tmp_path, _recorded("research-sights"))
    worker = record["worker"]
    assert record["save"]["status"] == "warning"
    assert "worker_not_breadth_first" in record["save"]["codes"]
    # Task 6 measured 5 and 0.42. The sixth is the prefetched page on the Bielawa
    # manor, carried into the result when 0.42.0's prefetch stopped fetching it
    # (D-41, D-84): the record the run held, not a retrieval.
    assert worker["sources_written"] == 6 and worker["retrievals_spent"] == 12
    assert worker["sources_per_retrieval"] == 0.5
    assert worker["brief_candidates"] == 10
    assert worker["trace"] is None  # no transcript read
    assert record["labels"] == {"S-7": True}
    assert "fail" not in record["graders"].values()
    assert set(record["versions"]) >= {"package", "instructions", "contract", "brief"}


def test_s7_is_missed_without_the_operators_page(tmp_path):
    result = _recorded("research-sights")
    for source in result["sources"]:
        if "forty.pl" in source["url"]:
            source["url"] = "https://example.org/fortress"
    _, _, _, record = _trial("sights-constant", tmp_path, result)
    assert record["labels"] == {"S-7": False}


def test_s11_needs_the_days_status_not_its_date():
    case = _case("services-constant")
    brief = {"ride_date": "2026-11-28"}
    result = _recorded("research-services")
    # Route 1's result names the date only to say its hours were not found.
    assert worker_trial.judge_labels(case, result, brief) == {"S-11": False}
    told = copy.deepcopy(result)
    told["uncertainties"].append("2026-11-28 is a Saturday, a normal trading day.")
    assert worker_trial.judge_labels(case, told, brief) == {"S-11": True}
    polish = copy.deepcopy(result)
    polish["candidates"][0]["notes"] = "W sobotę sklepy są otwarte."
    assert worker_trial.judge_labels(case, polish, brief) == {"S-11": True}
    assert worker_trial.judge_labels(case, None, brief) == {"S-11": None}


def test_an_empty_trial_with_no_result_is_measured_as_unknown(tmp_path):
    _, _, _, record = _trial("sights-empty", tmp_path)
    assert record["save"] is None
    assert record["worker"]["written_bytes"] is None
    assert record["worker"]["seconds"] is None
    assert record["labels"] == {}


def test_timing_takes_calls_from_the_hooks_and_turns_from_the_transcript():
    events = [
        {"t": 0.5, "kind": "pre", "agent": "coordinator", "id": "a", "tool": "Agent"},
        {"t": 1.0, "kind": "start", "agent": "worker", "id": None, "tool": None},
        {"t": 3.6, "kind": "pre", "agent": "worker", "id": "r1", "tool": "Read"},
        {"t": 3.8, "kind": "post", "agent": "worker", "id": "r1", "tool": "Read"},
        {"t": 6.9, "kind": "pre", "agent": "worker", "id": "w1", "tool": "WebFetch"},
        {"t": 7.9, "kind": "failed", "agent": "worker", "id": "w1", "tool": "WebFetch"},
        {"t": 8.0, "kind": "pre", "agent": "worker", "id": "x1", "tool": "Write"},
        {"t": 9.2, "kind": "stop", "agent": "worker", "id": None, "tool": None},
        {"t": 9.4, "kind": "post", "agent": "coordinator", "id": "a", "tool": "Agent"},
    ]
    worker = worker_trial.transcript_stats.AgentStats(
        "research-sights", model_s=6.04, tool_s=1.2, idle_s=0.0, turn_model_s=[2.5, 3.0, 0.54]
    )
    clock = worker_trial.timing(events, 10.0, worker)
    assert (clock["wall_s"], clock["worker_s"]) == (10.0, 8.2)
    assert (clock["worker_model_s"], clock["worker_tool_s"]) == (6.0, 1.2)
    assert clock["worker_turns_s"] == [2.5, 3.0, 0.54]
    # A call with no result is timed as unknown, never as zero.
    assert [(c["agent"], c["tool"], c["s"], c["failed"]) for c in clock["tool_calls"]] == [
        ("coordinator", "Agent", 8.9, False),
        ("worker", "Read", 0.2, False),
        ("worker", "WebFetch", 1.0, True),
        ("worker", "Write", None, None),
    ]
    assert worker_trial.timing(events, 10.0)["worker_turns_s"] is None


def _set(outputs: list[int], model: str = "claude-haiku-5-5") -> dict:
    case = _case("sights-constant")
    trials = [
        {
            "versions": {"package": "0.33.1", "model": model, "brief": "b"},
            "worker": {
                "retrievals_spent": 12,
                "trace": {"output_tokens": o, "schema_read": o > 30},
            },
            "time": {"wall_s": o / 1000},
            "labels": {"S-7": o > 30},
        }
        for o in outputs
    ]
    return worker_trial.summary(case, trials)


def test_the_spread_and_the_labels_of_a_set():
    current = _set([28, 40, 33])
    assert current["spread"]["output_tokens"] == {"n": 3, "min": 28, "median": 33, "max": 40}
    assert current["spread"]["turns"] == {"n": 0, "min": None, "median": None, "max": None}
    assert current["labels"] == {"S-7": "2 of 3"}
    assert current["schema_read"] == "2 of 3"
    assert len(current["versions"]) == 1


def test_the_comparison_names_what_moved():
    lines = worker_trial.compare(_set([28, 40, 33]), _set([20, 22], model="claude-sonnet-5-5"))
    assert lines[0] == "Versions that differ: model"
    assert "| output_tokens | 28 / 33 / 40 (3) | 20 / 21.0 / 22 (2) |" in lines
    assert "| label S-7 | 2 of 3 | 0 of 2 |" in lines
    assert worker_trial.compare(None, _set([28]))[0] == "No baseline: this set's figures only."


def test_a_set_is_compared_and_kept_offline(tmp_path, capsys):
    case_dir = tmp_path / "sights-constant"
    shutil.copytree(CASES / "sights-constant", case_dir)
    (case_dir / "benchmark.json").unlink(missing_ok=True)
    copied = json.loads((case_dir / "scenario.json").read_text(encoding="utf-8"))
    copied["state"]["script"] = str(FIXTURES / "scenarios" / "route-1" / "script.json")
    (case_dir / "scenario.json").write_text(json.dumps(copied), encoding="utf-8")
    written = tmp_path / "set.json"
    written.write_text(json.dumps(_set([28, 40, 33])), encoding="utf-8")
    assert worker_trial.main([str(case_dir), "--set", str(written), "--write-baseline"]) == 0
    assert "No baseline" in capsys.readouterr().out
    assert json.loads((case_dir / "benchmark.json").read_text(encoding="utf-8"))["case"] == (
        "sights-constant"
    )
    assert worker_trial.main([str(case_dir), "--set", str(written)]) == 0
    assert "Versions that differ: none" in capsys.readouterr().out


def test_a_set_of_another_case_is_refused(tmp_path, capsys):
    written = tmp_path / "set.json"
    written.write_text(json.dumps(_set([28])), encoding="utf-8")
    assert worker_trial.main([str(CASES / "services-empty"), "--set", str(written)]) == 1
    assert "not services-empty" in capsys.readouterr().err


@pytest.mark.skipif(not (REPO_ROOT / ".git").is_dir(), reason="runs only in the source checkout")
def test_a_live_set_is_refused_in_the_source_checkout(capsys):
    assert worker_trial.main([str(CASES / "sights-empty")]) == 1
    assert "trial worktree" in capsys.readouterr().err
