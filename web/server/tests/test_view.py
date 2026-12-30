"""What the web UI shows at a moment, without a browser or a server."""

from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import gpx_to_trip_web.view
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import StageProposal
from gpx_to_trip.report.content import stage_day_contents
from gpx_to_trip.report.day_view import day_view
from gpx_to_trip_web.library.recording import Command, Document, Message, Recording
from gpx_to_trip_web.view.conversation import chat, moments, workers
from gpx_to_trip_web.view.route import MapView, map_view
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


def chosen_days(run: Recording, choice: Document) -> tuple[list[dict], dict]:
    """The days of a selection or a plan as its document holds them, and the request."""
    document = run.read(choice.path)
    if choice.kind == "plan":
        return document["days"], document["request"]
    stages = run.read(next(p for p in choice.derived_from if "/stages-v" in p))
    variant = next(v for v in stages["variants"] if v["variant_id"] == document["variant_id"])
    return variant["days"], run.read(stages["request_record"])["request"]


def assert_drawn(shown: MapView, days: list[dict]) -> None:
    assert sorted((s.day, s.name) for s in shown.stops) == sorted(
        (d["day"], s["name"]) for d in days for s in d["stops"]
    )
    nights = [d["overnight"]["area"] for d in days if d["overnight"]]
    assert [n.name for n in shown.nights] == nights


def choices(run: Recording) -> list[Document]:
    return [d for d in run.documents if d.kind in ("selection", "plan")]


def test_the_route_is_the_last_messages(played):
    """At every moment the days are those the planner had chosen when it last spoke (D-117)."""
    seen = []
    for moment in moments(played):
        shown = state_at(played, moment)
        reports = [d for d in played.documents if d.kind == "report" and d.at <= moment.at]
        assert shown.reports == [d.number for d in reports]
        if shown.map is None:
            assert moment.at < played.created_at
            continue
        if shown.map.stage not in seen:
            seen.append(shown.map.stage)
        said = [
            m.at
            for m in played.messages
            if m.role == "planner" and m.ends_turn and m.at <= moment.at
        ]
        held = [d for d in choices(played) if said and d.at <= said[-1]]
        if held:
            assert_drawn(shown.map, chosen_days(played, max(held, key=lambda d: d.at))[0])
        else:
            assert shown.map.stops == shown.map.nights == shown.map.days == []
    assert (seen[0], seen[-1]) == ("track", "planned")


def test_a_choice_is_drawn_with_the_message_after_it(replayed):
    """While a turn runs, and where it was cut, the route is the one of the message before."""
    held = choices(replayed)
    assert {d.kind for d in held} == {"selection", "plan"}
    step = timedelta(microseconds=1)
    messages = []
    for choice in held:
        messages += [
            Message(choice.at + step, "planner", "I chose it.", ends_turn=False),
            Message(choice.at + 3 * step, "planner", "Here it is."),
        ]
    run = replace(replayed, messages=messages, _kept={})
    assert map_view(run, held[0].at + 2 * step).stage == "track"
    before = map_view(run, held[0].at + 3 * step)
    for choice in held[1:]:
        # The choice is written, then the planner writes on, or is stopped there.
        for moment in (choice.at, choice.at + step, choice.at + 2 * step):
            assert map_view(run, moment) == before
        after = map_view(run, choice.at + 3 * step)
        assert after.key != before.key
        assert_drawn(after, chosen_days(run, choice)[0])
        before = after


def test_before_a_choice_the_areas_offered_are_marked_and_none_is_the_night(replayed):
    """The starting split's area, its neighbours, and those of a split asked for; no other."""
    stages = next(d for d in replayed.documents if d.kind == "stages")
    document = deepcopy(replayed.read(stages.path))
    areas = sorted(document["areas"], key=lambda area: area["night_km"])
    before, starting, asked, unnamed = (area["area_id"] for area in areas[:4])
    (split,) = document["outline"]

    def outlined(area: str, source: str, other: str | None) -> dict:
        days = [split["days"][0] | {"night": area}, split["days"][1]]
        side = other and {"area_id": other, "meets_hard_limits": True, "days": days}
        night = {"night": 1, "area_id": area, "before": side, "after": None}
        return split | {
            "nights": [area], "night_sources": [source], "days": days, "other_areas": [night],
        }  # fmt: skip

    document["outline"] = [outlined(starting, "starting", before)]
    document["asked_splits"] = [outlined(asked, "asked", None)]
    StageProposal.model_validate(document)  # as `propose-stages` would write it
    said = Message(stages.at, "planner", "Where does day 1 end?")
    run = replace(replayed, messages=[said], _kept={})
    run.keep(f"read:{stages.path}", lambda: document)

    shown = map_view(run, stages.at)
    names = {area["area_id"]: area["name"] for area in areas}
    assert unnamed in names
    assert shown.stage == "offered"
    assert [a.name for a in shown.offered] == [names[a] for a in (before, starting, asked)]
    assert shown.nights == shown.days == shown.stops == []
    assert [line.day for line in shown.lines] == [0]


def test_a_day_is_a_draft_until_a_message_shows_it(replayed):
    selection, plan = (
        next(d for d in choices(replayed) if d.kind == kind) for kind in ("selection", "plan")
    )
    days, request = chosen_days(replayed, selection)
    contents = stage_day_contents(
        [DayPlan.model_validate(day) for day in days], TripRequest.model_validate(request)
    )
    bare = replace(contents[1], stops=[], overnight=None)  # a day with no table
    second = timedelta(seconds=1)
    start = selection.at
    texts = [
        "**Day 1 comes next.** Its places are being read.",
        "Day 1 first.\n\n" + day_view(contents[:1], "variant"),
        "**Day 1 is updated:** one stop less.\n\n**Now day 2:**\n\n" + day_view([bare], "variant"),
        "Which castle?",
    ]
    run = replace(
        replayed,
        messages=[Message(start + i * second, "planner", text) for i, text in enumerate(texts)],
        documents=[d for d in replayed.documents if d.at <= start],
        _kept={},
    )
    shown = [map_view(run, start + i * second) for i in range(len(texts))]
    assert [view.drafts for view in shown] == [[1, 2], [2], [], []]
    assert len({view.key for view in shown}) == 3  # drawn again when a draft is one no longer
    assert all(view.days == [1, 2] for view in shown)

    saved = replace(replayed, messages=[Message(plan.at, "planner", "Saved.")], _kept={})
    assert (map_view(saved, plan.at).stage, map_view(saved, plan.at).drafts) == ("planned", [])


def test_a_summary_the_harness_wrote_is_no_message(replayed):
    assert [m.text for m in replayed.messages if m.role == "rider"] == [
        "Plan this track over two days",
        "The first one",
    ]


def test_another_versions_plan_leaves_the_track(replayed):
    """Days this version cannot read are said to be missing; the rest is still shown."""
    plan = next(d for d in replayed.documents if d.kind == "plan")
    said = Message(plan.at, "planner", "The plan is saved.")
    broken = replace(replayed, messages=[said], _kept={})
    broken.keep(f"read:{plan.path}", lambda: {"days": [{"day": 1, "unknown": True}]})
    shown = state_at(broken, next(m for m in moments(broken) if m.at == plan.at))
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
