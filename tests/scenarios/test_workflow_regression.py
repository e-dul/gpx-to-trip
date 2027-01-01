"""L1 workflow regression (testing § 2, § 6): every scenario replayed offline, then graded.

Each folder in tests/fixtures/scenarios/ is a recorded run's commands, or one
with authored steps after them, replayed through ``gpx_to_trip.cli.main``
from its own inputs and recordings (D-100), with no network and no ``runs/``.
A step whose status is not the recorded one, or that breaks its authored
expectation, fails; so does any of the shared graders' properties (testing
§ 4), and, for a recorded run's own script, a probe of its track the replayed
pass misses (testing § 13). A difference from the scenario's ``baseline.json`` is reported as a
warning and fails nothing.
"""

from __future__ import annotations

import json
import warnings
from datetime import timedelta
from pathlib import Path

import pytest
import time_machine
from helpers.paths import FIXTURES
from helpers.reported import BaselineDifference

from gpx_to_trip import overpass
from gpx_to_trip.models.ranking import CandidateRanking
from gpx_to_trip.prefetch import fetch
from gpx_to_trip.ranking.selection import query_ranking
from gpx_to_trip.runs import open_run
from gpx_to_trip.steps.reading import (
    apply_adjustments,
    apply_adjustments_to_day,
    newest_adjustment,
    read_selected,
)
from gpx_to_trip.types.result import Refusal
from gpx_to_trip_tools import extract_scenario, grade_run, probes, replay_scenario

SCENARIOS = sorted(path.parent for path in (FIXTURES / "scenarios").glob("*/scenario.json"))


@pytest.fixture
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(overpass.urllib.request, "urlopen", refused)
    monkeypatch.setattr(fetch.urllib.request, "urlopen", refused)
    monkeypatch.setattr(fetch, "MIN_INTERVAL_S", 0.0)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[path.name for path in SCENARIOS])
def test_the_scenario_replays_as_recorded_and_its_properties_hold(
    scenario, tmp_path, no_network, command_times
):
    replayed = replay_scenario.replay(scenario, tmp_path)
    command_times(replayed.run, scenario.name)

    mismatched = [
        f"{s['seq']} {s['command']}: recorded {s['recorded']}, now {s['status']}"
        + (f"; {', '.join(s['broken'])} ({s['why']})" if s["broken"] else "")
        + f": {s['message'][:200]}"
        for s in replayed.mismatched
    ]
    assert not mismatched, "\n".join(mismatched)
    definition = grade_run.load_scenario(scenario / "scenario.json")
    failed = [
        f"{o.property}: {o.message}"
        for o in grade_run.grade(replayed.run, definition["record"], scenario=definition)
        if o.outcome == "fail"
    ]
    assert not failed, "\n".join(failed)
    # Every report version has its rider page beside it (D-16).
    reports = sorted(Path(replayed.run).glob("report/report-v*.md"))
    assert all(md.with_suffix(".html").is_file() for md in reports), reports
    if _answers_as_recorded(scenario):
        rows = probes.check_run(replayed.run) or []
        missed = [row for row in rows if not row["held"]]
        assert not missed, "; ".join(probes.report(missed))
    assert not _days_unlike_alone(Path(replayed.run))
    baseline = scenario / "baseline.json"
    if baseline.is_file():
        found = replay_scenario.differences(
            json.loads(baseline.read_text(encoding="utf-8")), replay_scenario.figures(replayed)
        )
        if found:
            warnings.warn(
                f"{scenario.name} differs from its baseline: " + "; ".join(found[:10]),
                BaselineDifference,
                stacklevel=1,
            )


def test_a_replay_on_a_later_day_reads_a_workers_dates_on_the_recordings(
    tmp_path, no_network, command_times
):
    """D-96: a worker's date-only ``retrieved_at`` is checked against the brief's
    day and the save's, so a replay must run on the day the run did. Its
    recorded results date their sources 2026-12-23, the run's day; replayed
    from thirty days on, none is repaired as outside the run."""
    scenario = FIXTURES / "scenarios" / "multi-day-short"
    definition = grade_run.load_scenario(scenario / "scenario.json")
    started = replay_scenario.recorded_start(definition)
    assert started is not None and started.date().isoformat() == "2026-12-23"
    with time_machine.travel(started + timedelta(days=30), tick=False):
        replayed = replay_scenario.replay(scenario, tmp_path)
    command_times(replayed.run, "multi-day-short on a later day")
    saves = [s for s in replayed.steps if s["command"] == "save-worker-result"]
    assert saves
    assert not [s["seq"] for s in saves if "worker_retrieved_at_outside_the_run" in s["codes"]]
    assert replay_scenario.recorded_start({"source": {}}) is None


def test_zamek_ogrodzieniec_is_offered_beside_the_chapel_that_stands_for_its_cluster(
    tmp_path, no_network
):
    """D-78a: the chapel is 107 m nearer the track, and the rider is shown both."""
    first_ranking = 25
    run = replay_scenario.replay(
        FIXTURES / "scenarios" / "multi-day-alt", tmp_path, until=first_ranking
    ).run
    ranking = CandidateRanking.model_validate_json(
        (Path(run) / "places" / "ranking-day-2-v1.json").read_text(encoding="utf-8")
    )

    (topic,) = query_ranking(ranking, topic="research-sights", limit=10).topics

    (cluster,) = [
        row
        for row in topic["places"]
        if any(p["name"] == "Zamek Ogrodzieniec" for p in row["cluster_places"] or [])
    ]
    assert cluster["name"] == "Kaplica pw. Najświętszej Maryi Panny Skałkowej"
    assert cluster["name"] in [p["name"] for p in cluster["cluster_places"]]


def _days_unlike_alone(run: Path) -> list[int]:
    """The days of the selected variant, as its newest adjustment leaves it, that differ built alone.

    ``fit-stops`` builds its day alone and takes the others from the variant
    (D-68): a day is built from its own inputs only, so each is
    equal to the variant's. A run with no selection holds nothing to compare.
    """
    opened = open_run(run)
    try:
        selected = read_selected(opened)
    except Refusal:
        return []
    newest = newest_adjustment(opened, selected)
    adjustments, research = ([], None) if newest is None else newest[1:]
    whole, _ = apply_adjustments(opened, selected, adjustments, research)
    if whole is None:
        return []
    return [
        day.day
        for day in whole.days
        if apply_adjustments_to_day(
            opened, selected, adjustments, research, day.day, selected.candidates
        )[0]
        != day
    ]


def _answers_as_recorded(scenario) -> bool:
    """A recorded run's own script: no base it extends and no fault put into a call.

    Its discovery is answered as recorded, so its track's probes (testing
    § 13) must hold in the replayed pass, as they held when it was recorded.
    """
    script = json.loads((scenario / "script.json").read_text(encoding="utf-8"))
    return not script.get("base") and not any(step.get("faults") for step in script["steps"])


@pytest.mark.parametrize("scenario", SCENARIOS, ids=[path.name for path in SCENARIOS])
def test_a_scenario_names_no_recorded_run_and_holds_no_contact(scenario):
    """It reads its own folder and the recordings, never runs/, and keeps no contact (testing § 8)."""
    for path in scenario.rglob("*.json"):
        text = path.read_text(encoding="utf-8")
        if path.name == "script.json":
            for step in json.loads(text)["steps"]:
                assert not [a for a in step["argv"] if a.startswith("runs/")], (path, step["seq"])
        assert not replay_scenario_contacts(text), path


def replay_scenario_contacts(text: str) -> list[str]:
    return extract_scenario.EMAIL.findall(text) + extract_scenario.PHONE.findall(text)


TRIALS = sorted(path.parent for path in (FIXTURES / "trials").glob("*/scenario.json"))


@pytest.mark.parametrize("trial", TRIALS, ids=[path.name for path in TRIALS])
def test_an_l2a_case_names_a_state_its_script_reaches(trial):
    """Written here, run by an L2a trial (testing § 5): its state is a script cut at a step."""
    definition = grade_run.load_scenario(trial / "scenario.json")
    state = definition["state"]
    steps = [step["seq"] for _, step in replay_scenario.steps_of(trial / state["script"])]

    assert definition["level"] == "L2a" and definition["messages"] and definition["labels"]
    assert state["until"] in steps and set(state["skip"]) <= set(steps)
