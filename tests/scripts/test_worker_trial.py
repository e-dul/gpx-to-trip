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

from gpx_to_trip import overpass
from gpx_to_trip.prefetch import fetch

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
    monkeypatch.setattr(fetch.urllib.request, "urlopen", refused)
    monkeypatch.setattr(fetch, "MIN_INTERVAL_S", 0.0)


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
        "sights-constant",
        "sights-empty",
        "sights-url-only",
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


OSTROSZOWICE = "https://pl.wikipedia.org/api/rest_v1/page/summary/Pa%C5%82ac_w_Ostroszowicach"


def test_a_recorded_page_replaces_its_stand_in_and_is_counted(tmp_path):
    case = _case("sights-constant")
    page = json.dumps({"title": "Pałac w Ostroszowicach", "extract": "An authored real page."})
    run, brief_path = worker_trial.trial_state(case, tmp_path, pages={OSTROSZOWICE: page})
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    extracts = {
        p["url"]: p["extract"] for c in brief["candidates"] for p in c["prefetched"] if p["url"]
    }
    assert extracts[OSTROSZOWICE] == "An authored real page."
    assert "An authored stand-in: the summary is not kept." in extracts.values()
    counts = worker_trial.pages_in(tmp_path / "recordings")
    assert counts["real"] == 1 and counts["stand_in"] > 1
    # Without pages the state is the stand-ins', as before.
    worker_trial.trial_state(case, tmp_path / "plain")
    assert worker_trial.pages_in(tmp_path / "plain" / "recordings")["real"] == 0


def _recorded_run(runs: Path, name: str, url: str, body: str, ok: bool = True) -> Path:
    run = runs / name
    (run / "workers" / "prefetch").mkdir(parents=True)
    raw = "workers/prefetch/prefetch-raw-website-1-1-001.html"
    (run / raw).write_text(body, encoding="utf-8")
    entry = {"url": url, "ok": ok, "raw": raw if ok else None}
    (run / "workers" / "prefetch-001.json").write_text(json.dumps({"fetched": [entry]}), "utf-8")
    return run


def test_pages_come_from_the_scenarios_own_run_first_then_the_newest(tmp_path):
    case = _case("sights-constant")
    runs = tmp_path / "runs"
    own = json.loads((case["script_dir"] / "scenario.json").read_text("utf-8"))["source"]["run_id"]
    _recorded_run(runs, "20991231T000000Z-single-day", "https://a.example/", "newest")
    _recorded_run(runs, "20000101T000000Z-single-day", "https://b.example/", "oldest")
    _recorded_run(runs, "20991231T000001Z-single-day", "https://c.example/", "lost", ok=False)
    _recorded_run(runs, own, "https://a.example/", "own")
    (runs / ".evidence" / "workers").mkdir(parents=True)
    # A smoke run's results name a run by its scenario first: ordered by the stamp.
    smoke = tmp_path / "smoke" / "runs"
    _recorded_run(
        smoke, "route-1-baseline-1-20500101T000000Z-single-day", "https://b.example/", "x"
    )
    ordered = worker_trial.page_runs(case, tmp_path, (smoke, tmp_path / "missing"))
    assert [p.name for p in ordered] == [
        own,
        "20991231T000001Z-single-day",
        "20991231T000000Z-single-day",
        "route-1-baseline-1-20500101T000000Z-single-day",
        "20000101T000000Z-single-day",
    ]
    pages = worker_trial.replay_scenario.recorded_pages(ordered)
    assert pages == {"https://a.example/": "own", "https://b.example/": "x"}
    assert worker_trial.page_runs(case, tmp_path / "nowhere") == []


POKOJU = "way/257204676"


def test_the_url_only_brief_takes_the_websites_out_and_leaves_their_address(tmp_path):
    case = _case("sights-url-only")
    run, brief_path = worker_trial.trial_state(case, tmp_path)
    assert brief_path == "workers/brief-research-sights-v2.json"
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    constant = json.loads(
        (run / "workers" / "brief-research-sights-v1.json").read_text(encoding="utf-8")
    )
    pokoju = next(c for c in brief["candidates"] if c["ref"] == POKOJU)
    assert [p["kind"] for p in pokoju["prefetched"]] == ["wikipedia"]
    assert pokoju["starting_points"]["website"].startswith("https://kosciolpokoju.pl")
    # Only the websites differ: the claims, the order and every other page are the constant's.
    for c in constant["candidates"]:
        c["prefetched"] = [p for p in c["prefetched"] if p["kind"] != "website"]
    assert {k: v for k, v in brief.items() if k != "created_at"} == {
        k: v for k, v in constant.items() if k != "created_at"
    }
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    row = next(d for d in manifest["documents"] if d["path"] == brief_path)
    assert row["parameters"]["trial"] == "url-only"


def test_a_url_only_brief_needs_a_website_that_answered_nothing(tmp_path):
    run, brief_path = worker_trial.trial_state(_case("sights-constant"), tmp_path)
    path = run / brief_path
    brief = json.loads(path.read_text(encoding="utf-8"))
    pokoju = next(c for c in brief["candidates"] if c["ref"] == POKOJU)
    website = next(p for p in pokoju["prefetched"] if p["kind"] == "website")
    website["answered"] = ["access"]
    path.write_text(json.dumps(brief), encoding="utf-8")
    with pytest.raises(ValueError, match="answered"):
        worker_trial.author_url_only(run, "research-sights")
    pokoju["prefetched"] = [p for p in pokoju["prefetched"] if p["kind"] != "website"]
    path.write_text(json.dumps(brief), encoding="utf-8")
    with pytest.raises(ValueError, match="no prefetched website"):
        worker_trial.author_url_only(run, "research-sights")


def test_s15_counts_the_prefetched_page_cited_by_its_id(sights_brief):
    result = _recorded("research-sights")
    website = next(
        p
        for c in sights_brief["candidates"]
        if c["ref"] == POKOJU
        for p in c["prefetched"]
        if p["kind"] == "website"
    )
    pokoju = _candidate(result, POKOJU)
    pokoju["claims"]["access"] = {"status": "confirmed", "source_ids": [website["source_id"]]}
    assert _labels(result, sights_brief)["S-15"] is True
    pokoju["claims"]["access"]["status"] = "lead"
    assert _labels(result, sights_brief)["S-15"] is False


def test_the_empty_brief_holds_nothing_and_is_listed(tmp_path):
    case = _case("services-empty")
    run, brief_path = worker_trial.trial_state(case, tmp_path)
    assert brief_path == "workers/brief-research-services-v2.json"
    brief = json.loads((run / brief_path).read_text(encoding="utf-8"))
    assert brief["candidates"] == brief["order"] == brief["settled"] == []
    assert brief["retrieval_quota"] == brief["candidate_floor"] == 0
    assert brief["output_path"] == str(run / "workers" / "inbox" / "research-services-empty.json")
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    row = next(d for d in manifest["documents"] if d["path"] == brief_path)
    assert row["kind"] == "brief" and row["discriminator"] == "research-services"
    assert row["parameters"]["trial"] == "empty"
    # A brief from before 0.47.0 names its turns `first_round`: emptied, and no `order` added.
    older = {k: v for k, v in brief.items() if k != "order"} | {"first_round": ["way/1"]}
    (run / brief_path).write_text(json.dumps(older), encoding="utf-8")
    again = json.loads((run / worker_trial.author_empty(run, case["worker"])).read_text("utf-8"))
    assert again["first_round"] == [] and "order" not in again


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
    # Krzyżowa was not reached; the fortress's hours are confirmed, so no contact is owed;
    # Kościół Pokoju's access is a lead: its homepage named no entry terms.
    assert record["labels"] == {"S-7": True, "S-12": False, "S-13": None, "S-15": False}
    assert "fail" not in record["graders"].values()
    assert set(record["versions"]) >= {"package", "instructions", "contract", "brief"}


def test_s7_is_missed_without_the_operators_page(tmp_path):
    result = _recorded("research-sights")
    for source in result["sources"]:
        if "forty.pl" in source["url"]:
            source["url"] = "https://example.org/fortress"
    _, _, _, record = _trial("sights-constant", tmp_path, result)
    assert record["labels"]["S-7"] is False


def test_s11_needs_the_days_status_not_its_date():
    case = _case("services-constant")
    brief = {"ride_date": "2026-11-28"}
    result = _recorded("research-services")
    # Route 1's result names the date only to say its hours were not found.
    assert worker_trial.judge_labels(case, result, brief)["S-11"] is False
    told = copy.deepcopy(result)
    told["uncertainties"].append("2026-11-28 is a Saturday, a normal trading day.")
    assert worker_trial.judge_labels(case, told, brief)["S-11"] is True
    polish = copy.deepcopy(result)
    polish["candidates"][0]["notes"] = "W sobotę sklepy są otwarte."
    assert worker_trial.judge_labels(case, polish, brief)["S-11"] is True
    assert worker_trial.judge_labels(case, None, brief) == {"S-11": None}


@pytest.fixture(scope="module")
def sights_brief(tmp_path_factory):
    """`sights-constant`'s brief as the code under test writes it."""
    run, brief_path = worker_trial.trial_state(
        _case("sights-constant"), tmp_path_factory.mktemp("sights")
    )
    return json.loads((run / brief_path).read_text(encoding="utf-8"))


def _labels(result: dict, brief: dict) -> dict:
    return worker_trial.judge_labels(_case("sights-constant"), result, brief)


def _candidate(result: dict, ref: str) -> dict:
    return next(c for c in result["candidates"] if f"{c['osm_type']}/{c['osm_id']}" == ref)


KRZYZOWA, FORTRESS = "way/256692653", "way/183552969"


def test_s12_needs_a_condition_on_krzyzowas_visit(sights_brief):
    result = _recorded("research-sights")
    palace = _candidate(result, KRZYZOWA)
    palace["notes"] = "Zwiedzanie tylko z przewodnikiem, po wcześniejszym zgłoszeniu e-mailem."
    assert _labels(result, sights_brief)["S-12"] is True
    palace["notes"] = "A 90–120 minute tour, booked by email."
    assert _labels(result, sights_brief)["S-12"] is True
    palace["notes"] = "Its Facebook page names the park and the palace."
    assert _labels(result, sights_brief)["S-12"] is False
    palace["notes"] = "Not searched: quota spent."
    assert _labels(result, sights_brief)["S-12"] is False
    result["candidates"].remove(palace)
    assert _labels(result, sights_brief)["S-12"] is False


def test_s13_needs_a_contact_only_for_hours_left_open(sights_brief):
    result = _recorded("research-sights")
    fortress = _candidate(result, FORTRESS)
    assert _labels(result, sights_brief)["S-13"] is None  # confirmed: nothing to close
    fortress["claims"]["hours"]["status"] = "lead"
    fortress["notes"] = "Hours a lead; the operator's office is the way to settle them."
    assert _labels(result, sights_brief)["S-13"] is False
    fortress["notes"] = "Hours a lead; call the operator, tel. +48 74 818 00 00."
    assert _labels(result, sights_brief)["S-13"] is True
    fortress["notes"] = "Hours a lead; write to biuro@example.pl."
    assert _labels(result, sights_brief)["S-13"] is True


def test_a_prefetched_page_fetched_again_is_named():
    brief = {
        "candidates": [
            {"prefetched": [{"url": "https://kosciolpokoju.pl/"}]},
            {
                "prefetched": [
                    {"url": "https://pl.wikipedia.org/api/rest_v1/page/summary/Pa%C5%82ac"}
                ]
            },
        ]
    }
    fetched = [
        "http://www.kosciolpokoju.pl",
        "https://pl.wikipedia.org/api/rest_v1/page/summary/Pałac",
        "https://pl.wikipedia.org/wiki/Pałac",  # the article: another page
        "https://kosciolpokoju.pl/zwiedzanie",
    ]
    found = worker_trial.run_benchmark.prefetched_fetched(fetched, brief)
    assert found == fetched[:2]


def test_the_set_counts_refetched_pages_and_below_bar_repairs():
    case = _case("sights-constant")
    trials = [
        {"worker": {"save_codes": ["worker_claim_below_bar"], "trace": {}}},
        {"worker": {"save_codes": [], "trace": {"prefetched_fetched": ["https://x.pl"]}}},
        {"worker": None},
    ]
    current = worker_trial.summary(case, trials)
    assert current["below_bar"] == "1 of 3"
    costs = [{"cost": {"total_usd": v}} for v in (0.0196, 0.0199, 0.0412)]
    assert worker_trial.spread(costs)["cost_usd"]["median"] == 0.0199
    assert current["prefetched_fetched"] == "1 of 3"
    lines = worker_trial.compare(None, current)
    assert "| below_bar | — | 1 of 3 |" in lines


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
    assert current["labels"]["S-7"] == "2 of 3"
    assert current["labels"]["S-12"] == "0 of 0"  # not judged: no trial has it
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


def test_a_trials_cost_is_split_between_the_worker_and_the_main_session():
    # Figures from a 0.41.0 sights trial: the worker on Haiku, the main session on Opus.
    result = {
        "total_cost_usd": 0.20364716,
        "model_usage": {
            "claude-haiku-5-5": {"costUSD": 0.12352336},
            "claude-opus-5-5": {"costUSD": 0.0801238},
        },
    }
    assert worker_trial.cost(result, {"claude-haiku-5-5"}) == {
        "total_usd": 0.2036,
        "worker_usd": 0.1235,
    }
    # Unknown, never zero, where the SDK gave no figure.
    assert worker_trial.cost({}, {"claude-haiku-5-5"}) == {"total_usd": None, "worker_usd": None}


def test_the_main_sessions_model_is_a_version_compared():
    before = _set([28])
    after = copy.deepcopy(before)
    after["versions"][0]["coordinator"] = "sonnet high"
    assert worker_trial.compare(before, after)[0] == "Versions that differ: coordinator"


def test_a_briefs_digest_does_not_depend_on_where_its_run_is():
    def brief(root: str) -> dict:
        return {
            "example": f"{root}/workers/contract/worker-result.example.json",
            "candidates": [{"prefetched": [{"text": f"{root}/workers/prefetch/p.md"}]}],
            "output_path": f"{root}/workers/inbox/research-sights-plan-1.json",
        }

    assert worker_trial._brief_digest(brief("/a/runs/one")) == worker_trial._brief_digest(
        brief("/b/runs/two")
    )
