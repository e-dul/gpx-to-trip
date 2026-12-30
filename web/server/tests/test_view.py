"""What the web UI shows at a moment, without a browser or a server."""

from __future__ import annotations

import ast
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import gpx_to_trip_web.view
from gpx_to_trip_web.library.recording import Command, Message
from gpx_to_trip_web.view.conversation import chat, moments, workers
from gpx_to_trip_web.view.state import state_at, state_now

START = datetime(2027, 5, 1, 9, 0, tzinfo=UTC)


def at(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


def test_what_the_planner_says_between_calls_is_folded(written):
    items = chat(written, at(200))
    assert [i.kind for i in items] == ["rider", "work", "planner", "planner", "rider", "work"]
    assert items[1].notes == ["I'll look at the route first."]
    assert items[1].steps == ["Loaded your track", "Read the route"]  # repeated once, unnamed not
    assert (items[1].seconds, items[1].running) == (40, False)


def test_nothing_later_than_the_moment_is_shown(written):
    items = chat(written, at(12))
    assert [i.kind for i in items] == ["rider", "work"]
    assert items[-1].running and items[-1].seconds == 12


def test_a_worker_runs_from_its_brief_to_its_result(written):
    assert workers(written, at(30)) == []
    (running,) = workers(written, at(50))
    assert (running.topic, running.day, running.finished) == ("Sights", 2, None)
    assert running.seconds == 19
    assert workers(written, at(100))[0].finished == at(80)


def test_the_newest_state_holds_what_no_moment_marks(written):
    """A note and a command that is not shown move no moment, and a page following a run sees them."""
    written.messages.append(Message(at(135), "planner", "Checking the lunch.", ends_turn=False))
    written.commands.append(Command(at(140), "query-places"))
    last = moments(written)[-1]
    assert state_at(written, last).chat[-1].notes == []
    newest = state_now(written, last)
    assert newest.chat[-1].notes == ["Checking the lunch."]
    assert (newest.index, newest.chat[-1].seconds) == (last.index, 20)


def test_whose_turn_it_is(written):
    working = {m.offset_s: state_at(written, m).working for m in moments(written)}
    planner, rider = True, False
    assert working == {
        0: planner,
        5: planner,
        12: planner,
        40: rider,
        80: rider,
        90: rider,
        120: planner,
        130: rider,
    }


def test_the_route_follows_the_runs_documents(played):
    """At every moment the days and stops are those of the newest choice or plan (D-117)."""
    seen = []
    for moment in moments(played):
        shown = state_at(played, moment)
        held = [d for d in played.documents if d.at <= moment.at]
        assert shown.reports == [d.number for d in held if d.kind == "report"]
        if shown.map is None:
            assert moment.at < played.created_at
            continue
        if shown.map.stage not in seen:
            seen.append(shown.map.stage)
        choices = [d for d in held if d.kind in ("selection", "plan")]
        if not choices:
            assert shown.map.stops == []
            continue
        newest = max(choices, key=lambda d: d.at)
        document = played.read(newest.path)
        if newest.kind == "selection":
            stages = played.read(next(p for p in newest.derived_from if "/stages-v" in p))
            document = next(
                v for v in stages["variants"] if v["variant_id"] == document["variant_id"]
            )
        expected = sorted((d["day"], s["name"]) for d in document["days"] for s in d["stops"])
        assert sorted((s.day, s.name) for s in shown.map.stops) == expected
        nights = [d["overnight"]["area"] for d in document["days"] if d["overnight"]]
        assert [n.name for n in shown.map.nights] == nights
    assert seen == ["track", "proposed", "chosen", "planned"]


def test_a_summary_the_harness_wrote_is_no_message(replayed):
    assert [m.text for m in replayed.messages if m.role == "rider"] == [
        "Plan this track over two days",
        "The first one",
    ]


def test_another_versions_plan_leaves_the_track(replayed):
    """Days this version cannot read are said to be missing; the rest is still shown."""
    broken = replace(replayed, _kept={})
    plan = next(d for d in broken.documents if d.kind == "plan")
    broken.keep(f"read:{plan.path}", lambda: {"days": [{"day": 1, "unknown": True}]})
    moment = next(m for m in moments(broken) if m.at >= plan.at)
    shown = state_at(broken, moment)
    assert shown.map.stage == "unreadable"
    assert shown.map.lines and not shown.map.days
    assert shown.chat


def test_the_view_imports_no_web_framework():
    """D-113: a live run is read the same way, whatever serves it."""
    for path in Path(gpx_to_trip_web.view.__file__).parent.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            names += [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for name in names:
                assert name.split(".")[0] not in ("fastapi", "starlette", "uvicorn"), path
                assert not name.startswith("gpx_to_trip_web.api"), path
