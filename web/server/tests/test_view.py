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
from gpx_to_trip.steps.reading import current_variant, read_selected
from gpx_to_trip.utils.geo import cumulative_distances_m
from gpx_to_trip_web.library.recording import (
    SEARCH,
    Agent,
    Command,
    Document,
    Loss,
    Message,
    Query,
    Recording,
)
from gpx_to_trip_web.view.conversation import chat, moments, running, workers
from gpx_to_trip_web.view.route import MapView, _stops, map_view
from gpx_to_trip_web.view.search import search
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


def test_a_worker_runs_from_its_call_to_its_result(written):
    assert workers(written, at(32)) == []
    (running,) = workers(written, at(50))
    assert (running.topic, running.day, running.finished) == ("Sights", 2, None)
    assert running.seconds == 17
    assert workers(written, at(100))[0].finished == at(80)


def test_a_worker_lost_is_out_no_longer(written):
    """Its result never comes; another's loss says nothing of it."""
    written.documents = [d for d in written.documents if d.kind != "worker-result"]
    written.losses = [Loss(at(60), '{"prompt": "Your brief is at /r/workers/brief-2.json"}')]
    assert workers(written, at(200))[0].finished is None
    written.losses.append(Loss(at(70), '{"prompt": "Your brief is at /r/workers/brief.json"}'))
    assert workers(written, at(69))[0].finished is None
    (lost,) = workers(written, at(200))
    assert (lost.finished, lost.seconds) == (at(70), 37)


def test_a_brief_nobody_was_called_with_is_no_worker(written):
    """Replaced before its call, the first brief starts nobody; a call naming none is no worker."""
    job = {"worker": "research-sights", "research_plan": 2}
    written.documents.append(Document(at(32), "brief", "workers/brief-2.json", 2, job))
    assert [w.started for w in workers(written, at(60))] == [at(33)]
    written.agents.append(Agent(at(35), '{"prompt": "Fetch a page"}'))
    assert len(workers(written, at(60))) == 1
    # Called again after its loss: the first call ended there, the second with the result.
    written.losses = [Loss(at(50), "workers/brief.json")]
    written.agents.append(Agent(at(55), "workers/brief.json"))
    assert [(w.started, w.finished) for w in workers(written, at(100))] == [
        (at(33), at(50)),
        (at(55), at(80)),
    ]
    written.agents = []  # as without a transcript
    assert workers(written, at(60)) == []


def test_the_steps_of_one_call_are_one_moment(written):
    names = ("save-request", "resolve-stops", "propose-stages", "select-variant", "settle-stop")
    written.commands += [Command(at(125), name) for name in names]
    written.commands.sort(key=lambda c: c.at)
    found = moments(written)
    assert [m.label for m in found if m.at == at(125)] == ["Updated the days and nights"]
    assert len({m.at for m in found}) == len(found)
    steps = chat(written, at(126))[-1].steps  # the progress line names each
    assert steps == [
        "Saved your request",
        "Placed your stops on the route",
        "Worked out the days",
        "Updated the days and nights",
    ]


def test_a_search_cut_between_two_queries_names_what_was_found_by_then(replayed):
    """The first group's two parts, each one request for five kinds, then one for each other kind."""
    found = []
    for last in dict.fromkeys(q.at for q in replayed.queries):
        moment = moments(replayed)[0].model_copy(update={"at": last})
        found.append(state_at(replayed, moment).search.found)
    first = {"places to stay", "food", "shops", "sights", "towns and villages"}
    assert [len(kinds) for kinds in found] == [0, 5, 6, 7]
    assert set(found[1]) == first
    assert set(found[3]) == first | {"rest places", "nature"}
    done = next(c.at for c in replayed.commands if c.name == SEARCH)
    assert search(replayed, done) is None


def test_a_kind_is_found_once_the_route_is_answered_to_its_end(replayed):
    """A long route is asked about in parts; nothing there, and no answer, are no find."""
    end = replayed.queries[-1].to_km
    rows = [
        (10, "food", end / 2, "ok", []),
        (20, "food", end, "ok", ["food"]),
        (30, "supplies", end, "failed", ["food"]),
        (40, "rest", end, "empty", ["food"]),
        (50, "overnight", end / 2, "ok", ["food"]),
        (60, "overnight", end, "empty", ["food", "places to stay"]),
        (70, "natural", end / 2, "ok", ["food", "places to stay"]),
        (80, "natural", end, "failed", ["food", "places to stay"]),
    ]
    run = replace(
        replayed,
        queries=[Query(at(s), kind, to, status) for s, kind, to, status, _ in rows],
        documents=[Document(at(row[0] - 4), "query", f"places/{row[0]}") for row in rows],
        commands=[],
        _kept={},
    )
    assert search(run, at(5)) is None
    assert search(run, at(6)).found == []  # asked, and nothing answered yet
    for seconds, *_, found in rows:
        assert search(run, at(seconds)).found == found
    assert (search(run, at(80)).started, search(run, at(80)).seconds) == (at(6), 74)

    call = f'{{"command": "uv run gpx-to-trip {SEARCH} a.gpx"}}'
    for ended in (
        {"commands": [Command(at(45), SEARCH)]},
        {"failed": [Command(at(45), SEARCH)]},
        {"losses": [Loss(at(45), call)]},
    ):
        over = replace(run, **ended)
        assert search(over, at(44)) is not None
        assert search(over, at(45)) is None
        assert search(over, at(50)).started == at(46)  # another search, on its own


def test_a_long_command_is_named_while_it_runs():
    call = 'export PATH="x" && uv run gpx-to-trip prefetch-references --run runs/a --day 1 --day 2'
    assert running(call) == "Reading about the places, day 1, 2"
    assert running(f"uv run gpx-to-trip {SEARCH} a.gpx") == "Searching for places along the route"
    assert running("uv run gpx-to-trip save-plan a.json") is None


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
    """The days of a choice as its document holds them, an adjustment's applied; the request."""
    if choice.kind == "adjustment":
        held = run.then(choice.at)
        variant, _ = current_variant(held, read_selected(held))
        return variant.model_dump(mode="json")["days"], {}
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
    return [d for d in run.documents if d.kind in ("selection", "adjustment", "plan")]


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
    assert {d.kind for d in held} == {"selection", "adjustment", "plan"}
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


def test_a_stop_the_rider_named_in_their_words_has_both_names_on_the_map(replayed):
    """D-16: the rider's word first, the map's name in brackets, as the day's table has it."""
    selection = next(d for d in choices(replayed) if d.kind == "selection")
    held, request = chosen_days(replayed, selection)
    days = [DayPlan.model_validate(day) for day in held]
    named = days[0].stops[0]
    days[0].stops[0] = named.model_copy(update={"called": "The rider's word"})
    contents = stage_day_contents(days, TripRequest.model_validate(request))
    track = replayed.track

    stops = _stops(contents, days, track, cumulative_distances_m(track), None)
    assert f"The rider's word ({named.name})" in [stop.name for stop in stops]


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


def test_the_day_discussed_is_the_last_one_shown_alone(replayed):
    """A message that shows no day, a finding or a question, leaves the pane where it is."""
    selection = next(d for d in choices(replayed) if d.kind == "selection")
    days, request = chosen_days(replayed, selection)
    one, two = stage_day_contents(
        [DayPlan.model_validate(day) for day in days], TripRequest.model_validate(request)
    )
    dialogue = [
        ("Your days are set.", 0),
        (day_view([one], "variant"), 1),
        ("**Day 2 sights, checked.** Day 1 stays as it was.", 1),
        (day_view([two], "variant"), 2),
        ("Which castle?", 2),
        (day_view([one, two], "variant"), 0),
        ("The run is closed.", 0),
    ]
    second = timedelta(seconds=1)
    run = replace(
        replayed,
        messages=[
            Message(selection.at + i * second, "planner", text)
            for i, (text, _) in enumerate(dialogue)
        ],
        documents=[d for d in replayed.documents if d.at <= selection.at],
        _kept={},
    )
    opened = [map_view(run, m.at).discussed for m in run.messages]
    assert opened == [day for _, day in dialogue]


def test_a_day_is_drawn_as_the_planner_adjusted_it(replayed):
    """The table is the one `adjust-variant` gives the planner to quote."""
    adjustment = next(d for d in choices(replayed) if d.kind == "adjustment")
    chosen = next(d for d in choices(replayed) if d.path in adjustment.derived_from)
    says = [Message(d.at, "planner", "Here it is.") for d in (chosen, adjustment)]
    run = replace(replayed, messages=says, _kept={})
    before, after = (map_view(run, m.at) for m in says)
    assert_drawn(after, chosen_days(run, adjustment)[0])
    assert after.key != before.key
    assert after.tables != before.tables
    held = run.then(adjustment.at)
    selected = read_selected(held)
    variant, _ = current_variant(held, selected)
    rows = stage_day_contents(variant.days, selected.request)
    assert after.tables == {row.day: day_view([row], "variant") for row in rows}


def test_a_saved_plans_table_holds_its_research(replayed):
    """As the report has it, never a dash for a place that was researched."""
    plan = [d for d in choices(replayed) if d.kind == "plan"][-1]
    run = replace(replayed, messages=[Message(plan.at, "planner", "Saved.")], _kept={})
    shown = map_view(run, plan.at)
    report = [d for d in replayed.documents if d.kind == "report"][-1]
    written = (replayed.folder / report.path).read_text(encoding="utf-8")
    rows = [
        line
        for table in shown.tables.values()
        for line in table.splitlines()
        if line.startswith("| ") and "Arrive" not in line
    ]
    assert rows and all(row in written for row in rows)
    assert any("verified" in row for row in rows)


def test_a_one_day_trips_table_stands_with_its_only_profile(replayed):
    selection = next(d for d in choices(replayed) if d.kind == "selection")
    run = replace(replayed, messages=[Message(selection.at, "planner", "Set.")], _kept={})
    path = next(p for p in selection.derived_from if "/stages-v" in p)
    stages = deepcopy(replayed.read(path))
    for variant in stages["variants"]:
        variant["days"] = variant["days"][:1]
    run.keep(f"read:{path}", lambda: stages)
    shown = map_view(run, selection.at)
    assert (shown.days, shown.discussed) == ([1], 0)
    assert list(shown.tables) == list(shown.profiles) == [0]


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
