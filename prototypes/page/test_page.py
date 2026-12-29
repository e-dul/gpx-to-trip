"""What the page shows at a moment, without a browser.

The first tests use a conversation written for them. The last ones read the
recorded run named by PAGE_RUN and PAGE_TRANSCRIPT, which are not tracked: its
dialogue holds a rider's own words.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from app import create_app
from debug import analysis, message_debug
from fastapi.testclient import TestClient
from recording import Command, Document, Message, Recording, load
from state import chat, moments, state_at, workers

START = datetime(2027, 5, 1, 9, 0, tzinfo=UTC)


def at(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


def written(tmp_path: Path) -> Recording:
    """A short written conversation: a request, work, a stop while a worker runs, a reply."""
    plan = tmp_path / "workers" / "research-plan-001.json"
    plan.parent.mkdir()
    plan.write_text(json.dumps({"day": 2}), encoding="utf-8")
    job = {"worker": "research-sights", "research_plan": 1}
    return Recording(
        run_id="written",
        folder=tmp_path,
        created_at=at(5),
        messages=[
            Message(at(0), "rider", "Plan this <b>track</b>"),
            Message(at(10), "planner", "I'll look at the route first.", ends_turn=False),
            Message(at(40), "planner", "Research is running."),
            Message(at(90), "planner", "Research is back. Which castle?"),
            Message(at(120), "rider", "The first"),
        ],
        documents=[
            Document(at(30), "research-plan", "workers/research-plan-001.json", 1),
            Document(at(31), "brief", "workers/brief.json", 1, job),
            Document(at(80), "worker-result", "workers/result.json", 1, job),
        ],
        commands=[
            Command(at(5), "new-run"),
            Command(at(12), "inspect-route"),
            Command(at(13), "query-places"),
            Command(at(14), "inspect-route"),
            Command(at(130), "close-run"),
        ],
        track=[],
    )


def test_what_the_planner_says_between_calls_is_folded(tmp_path):
    items = chat(written(tmp_path), at(200))
    assert [i.kind for i in items] == ["rider", "work", "planner", "planner", "rider", "work"]
    assert items[1].notes == ["I'll look at the route first."]
    assert items[1].steps == ["Loaded your track", "Read the route"]  # repeated once, unnamed not
    assert (items[1].seconds, items[1].running) == (40, False)


def test_nothing_later_than_the_moment_is_shown(tmp_path):
    items = chat(written(tmp_path), at(12))
    assert [i.kind for i in items] == ["rider", "work"]
    assert items[-1].running and items[-1].seconds == 12


def test_a_worker_runs_from_its_brief_to_its_result(tmp_path):
    recording = written(tmp_path)
    assert workers(recording, at(30)) == []
    (running,) = workers(recording, at(50))
    assert (running.topic, running.day, running.finished, running.seconds) == (
        "Sights",
        2,
        None,
        19,
    )
    assert workers(recording, at(100))[0].finished == at(80)


def test_whose_turn_it_is(tmp_path):
    recording = written(tmp_path)
    recording.created_at = at(500)  # no track in this one, so no map
    working = {m.offset_s: state_at(recording, m).working for m in moments(recording)}
    assert working == {
        0: True,
        5: True,
        12: True,
        40: False,
        80: False,
        90: False,
        120: True,
        130: False,
    }


@pytest.fixture(scope="module")
def recorded() -> Recording:
    run, transcript = os.environ.get("PAGE_RUN"), os.environ.get("PAGE_TRANSCRIPT")
    if not run or not transcript:
        pytest.skip("PAGE_RUN and PAGE_TRANSCRIPT name no recorded run")
    return load(Path(run), Path(transcript))


def test_the_pane_follows_the_runs_documents(recorded):
    """At every moment the days and stops are those of the newest choice or plan."""
    stages_seen = []
    for moment in moments(recorded):
        shown = state_at(recorded, moment)
        held = [d for d in recorded.documents if d.at <= moment.at]
        assert shown.reports == [d.number for d in held if d.kind == "report"]
        if shown.map is None:
            assert moment.at < recorded.created_at
            continue
        if shown.map.stage not in stages_seen:
            stages_seen.append(shown.map.stage)
        choices = [d for d in held if d.kind in ("selection", "plan")]
        if not choices:
            assert shown.map.stops == []
            continue
        newest = max(choices, key=lambda d: d.at)
        document = recorded.read(newest.path)
        if newest.kind == "selection":
            stages = recorded.read(next(p for p in newest.derived_from if "/stages-v" in p))
            document = next(
                v for v in stages["variants"] if v["variant_id"] == document["variant_id"]
            )
        expected = sorted((d["day"], s["name"]) for d in document["days"] for s in d["stops"])
        assert sorted((s.day, s.name) for s in shown.map.stops) == expected
        nights = [d["overnight"]["area"] for d in document["days"] if d["overnight"]]
        assert [n.name for n in shown.map.nights] == nights
    assert stages_seen == ["track", "proposed", "chosen", "planned"]


def test_the_debug_view_counts_every_turn_once(recorded):
    riders = [m.text for m in recorded.messages if m.role == "rider"]
    views = [message_debug(recorded, i) for i in range(len(riders))]
    indexes = [t.index for v in views for t in v.turns]
    assert len(indexes) == len(set(indexes))
    known = {t["index"] for t in analysis(recorded)["turns"]}
    assert set(indexes) <= known
    print(f"{len(indexes)} of {len(known)} turns follow a rider message")


def test_the_server_answers_for_the_run_and_nothing_else(recorded):
    client = TestClient(create_app(recorded), base_url="http://127.0.0.1")
    last = len(client.get("/api/run").json()["moments"]) - 1
    assert client.get(f"/api/state/{last}").json()["reports"] == [1, 2, 3]
    assert client.get("/report/report-v3.html").status_code == 200
    assert client.get("/report/report-v3/map.svg").headers["content-type"] == "image/svg+xml"
    for missing in (
        "/api/state/-1",
        f"/api/state/{last + 1}",
        "/api/debug/message/99",
        "/report/report-v9.html",
        "/report/report-v3/..%2F..%2Fmanifest.svg",
    ):
        assert client.get(missing).status_code == 404, missing
    assert client.get("/api/run", headers={"Host": "elsewhere.example"}).status_code == 400


def test_a_message_never_passes_html_through(tmp_path):
    recording = written(tmp_path)
    recording.created_at = at(500)
    client = TestClient(create_app(recording), base_url="http://127.0.0.1")
    text = client.get("/api/state/0").json()["chat"][0]["text"]
    assert "<b>" not in text and "&lt;b&gt;" in text
