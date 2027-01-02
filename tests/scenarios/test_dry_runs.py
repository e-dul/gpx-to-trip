"""L1 dry run (testing § 6): the chain over a route or request no scenario holds.

Each file in tests/fixtures/dry-runs/ is run once by ``scripts/testing/dry_run.py``,
offline: route 2 from its recordings, its figures against the judgement of
2026-11-16 where a figure is unchanged; `example/multi-day.gpx` over synthetic
places, one case per fault the multi-day probe of 2026-11-22 found. A fault
still open is a strict expected failure naming it, which passes the day the
fix lands and then fails until its marker is removed.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip import overpass
from gpx_to_trip.prefetch import fetch

_spec = importlib.util.spec_from_file_location(
    "dry_run", REPO_ROOT / "scripts" / "testing" / "dry_run.py"
)
dry_run = importlib.util.module_from_spec(_spec)
sys.modules["dry_run"] = dry_run
_spec.loader.exec_module(dry_run)

DRY_RUNS = FIXTURES / "dry-runs"


@pytest.fixture(scope="module")
def no_network():
    patch = pytest.MonkeyPatch()

    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    patch.setattr(overpass.urllib.request, "urlopen", refused)
    patch.setattr(fetch.urllib.request, "urlopen", refused)
    yield
    patch.undo()


def _report(name: str, tmp_path_factory, command_times) -> dict:
    spec = dry_run.load(DRY_RUNS / f"{name}.json")
    work = tmp_path_factory.mktemp(name)
    report = dry_run.dry_run(spec, work)
    command_times(work, f"dry run {name}")
    return report


@pytest.fixture(scope="module")
def route_2(tmp_path_factory, no_network, command_times) -> dict:
    return _report("route-2", tmp_path_factory, command_times)


@pytest.fixture(scope="module")
def multi_day(tmp_path_factory, no_network, command_times) -> dict:
    return _report("multi-day", tmp_path_factory, command_times)


def _codes(case: dict, command: str) -> set[str]:
    return {
        code
        for step in case["steps"]
        if step["command"] == command
        for code, severity in step["codes"]
        if severity != "info"
    }


def _reached_the_report(case: dict) -> None:
    assert case["stopped"] is None, case["stopped"]
    assert case["steps"][-1]["command"] == "save-report"
    failed = {p: m for p, (outcome, m) in case["properties"].items() if outcome == "fail"}
    assert not failed, failed
    # The report and its rider page beside it, the MD's words in it (D-16).
    report = Path(case["run"]) / "report"
    for md in report.glob("report-v*.md"):
        page = md.with_suffix(".html").read_text(encoding="utf-8")
        assert page.startswith("<!DOCTYPE html>") and "<table>" in page, md


# --- route 2 --------------------------------------------------------------------------


def test_route_2_runs_from_the_example_request_to_its_report(route_2):
    _reached_the_report(route_2["cases"]["base"])


def test_route_2s_figures_agree_with_their_earlier_judgement_where_unchanged(route_2):
    differing = [j for j in route_2["judged"] if not j["agrees"]]
    assert route_2["judged"] and not differing, differing


@pytest.fixture(scope="module")
def elevation_part(tmp_path_factory, no_network, command_times) -> dict:
    return _report("route-1-elevation-part", tmp_path_factory, command_times)


def test_a_track_with_no_height_from_km_20_to_40_is_named_and_dashed_in_the_report(
    elevation_part,
):
    """D-09: the report says where the climbing is counted flat; the profile draws it dashed."""
    case = elevation_part["cases"]["base"]
    _reached_the_report(case)
    report = Path(case["run"]) / "report"

    text = (report / "report-v1.md").read_text(encoding="utf-8")
    profile = (report / "report-v1" / "profile.svg").read_text(encoding="utf-8")

    assert "km 20.0–40.0 has no height in the track and is counted flat." in text
    assert 'stroke-dasharray="6,4"' in profile and "no height, counted flat" in profile


# --- multi-day ------------------------------------------------------------------------


def test_the_multi_day_chain_runs_over_synthetic_places_to_its_report(multi_day):
    _reached_the_report(multi_day["cases"]["base"])
    assert multi_day["cases"]["base"]["figures"]["day_counts"]["value"]["offered"] == [3]


def test_the_agents_decisions_reach_the_report_and_the_page_as_a_list(multi_day):
    """D-16: a decision an item, from the prose through save-report to the MD and the page."""
    case = multi_day["cases"]["base"]
    _reached_the_report(case)
    decisions = dry_run.load(DRY_RUNS / "multi-day.json")["cases"][0]["prose"]["decisions"]
    md = max(Path(case["run"]).glob("report/report-v*.md"), key=lambda p: p.stat().st_mtime)
    section = md.read_text(encoding="utf-8").split("## Decisions and trade-offs\n", 1)[1]
    assert section.strip().split("\n\n", 1)[0].splitlines() == [f"- {d}" for d in decisions]
    page = md.with_suffix(".html").read_text(encoding="utf-8")
    after = page.split("Decisions and trade-offs</h2>", 1)[1].split("<h2", 1)[0]
    assert "<ul>" in after and all(f"<li>{d}</li>" in after for d in decisions), after


@pytest.mark.parametrize("case", ["stops-before-the-split", "day-1-finish-window"])
def test_a_three_day_split_that_meets_every_hard_limit_exists(multi_day, case):
    """The premise of the two split cases, kept apart so their expected failure is the fault's."""
    assert multi_day["cases"][case]["figures"]["feasible_splits"]["value"]["feasible"] > 0


def test_no_day_ends_where_it_starts(multi_day):
    """A day ends in another overnight area than the one it starts in (D-104)."""
    value = multi_day["cases"]["base"]["figures"]["day_counts"]["value"]

    def area_of(km: float) -> tuple[float, float] | None:
        return next((tuple(a) for a in value["areas"] if a[0] <= km <= a[1]), None)

    same = []
    for variant in value["variants"]:
        starts = [0.0, *variant["ends_km"]]
        for day, (start, end) in enumerate(zip(starts, variant["ends_km"], strict=False), 1):
            if area_of(start) is not None and area_of(start) == area_of(end):
                same.append((variant["id"], day, start, end))
    assert not same, same


def test_a_variant_meets_the_limits_where_a_split_does(multi_day):
    feasible = multi_day["cases"]["stops-before-the-split"]["figures"]["feasible_splits"]
    assert feasible["value"]["compliant_variants"] > 0


def test_each_day_is_split_by_its_own_finish_window(multi_day):
    feasible = multi_day["cases"]["day-1-finish-window"]["figures"]["feasible_splits"]
    assert feasible["value"]["compliant_variants"] > 0


def test_places_looked_up_by_name_are_stops_briefed_and_named_in_the_report(multi_day):
    """D-123: one known by its article, one a map object of a kind no search asks for."""
    case = multi_day["cases"]["places-looked-up"]
    _reached_the_report(case)
    run = Path(case["run"])
    text = (run / "report" / "report-v1.md").read_text(encoding="utf-8")
    briefed = {
        candidate["name"]: candidate
        for path in (run / "workers").glob("brief-*.json")
        for candidate in json.loads(path.read_text(encoding="utf-8"))["candidates"]
    }

    for name, kind in (("Sample Rock", "wikipedia"), ("Sample Mast", "node")):
        ref = briefed[name]["ref"]
        assert ref.startswith(f"{kind}/")
        # Each rests on its own lookup, and no other place does.
        own = f"lookup-attraction-{ref.replace('/', '-')}"
        assert briefed[name]["source_ids"] == [own]
        assert [n for n, c in briefed.items() if own in c["source_ids"]] == [name]
        assert f"| {name} | yours |" in text and f"{name}, looked up by name" in text
        assert (run / "report" / "report-v1.html").read_text(encoding="utf-8").count(name) >= 2


def test_the_places_inside_a_stop_and_the_riders_word_reach_the_report(multi_day):
    """D-83: from the readings through every command to the report, its page and the checklist."""
    case = multi_day["cases"]["places-inside-a-stop"]
    _reached_the_report(case)
    report = Path(case["run"]) / "report"
    text = (report / "report-v1.md").read_text(encoding="utf-8")
    page = (report / "report-v1.html").read_text(encoding="utf-8")

    assert "| Sightseeing at km 22.0 *(2 places)* | yours | 60 |" in text
    assert "\n  - The rock (Sample Rock): " in text
    assert "\n  - The market square: not researched\n" in text
    # Both names in the day's table, the research and the checklist.
    assert text.count("The radio mast (Sample Mast)") >= 3
    assert "The rock (Sample Rock)" in page and "The radio mast (Sample Mast)" in page


def test_time_in_a_dense_area_is_a_stop_priced_to_its_nearest_sight_and_told_in_the_report(
    multi_day,
):
    """D-83: one of its seven sights picked; the nearest is some 450 m off the track."""
    case = multi_day["cases"]["time-in-a-dense-area"]
    _reached_the_report(case)
    run = Path(case["run"])
    plan = json.loads(next((run / "plans").glob("plan-v*.json")).read_text(encoding="utf-8"))
    (stop,) = [s for day in plan["days"] for s in day["stops"] if s.get("dense_area")]
    assert (stop["dense_area"]["ref"], stop["dense_area"]["sights"]) == ("node/800000", 7)
    assert (stop["town"], stop["minutes"]) == ("Sampletown", 60)
    assert stop["detour_min"] > 2 and stop["source_ids"]

    # The day's ranking offers the same area, and lifts the picked sight as the rider's.
    ranked = json.loads(
        next((run / "places").glob("ranking-day-1-v*.json")).read_text(encoding="utf-8")
    )
    sights = next(t for t in ranked["topics"] if t["funnel"] == "places_to_see")
    assert [c["settlement"] for c in sights["clusters"]] == ["Sampletown"]
    assert [p["ref"] for p in sights["places"] if p["trigger"] == "rider"] == ["node/800004"]

    text = (run / "report" / "report-v1.md").read_text(encoding="utf-8")
    assert "| Sightseeing in Sampletown *(1 place)* | yours | 60 |" in text
    assert "60 min: 7 named sights mapped close together, km 29.9; those you picked:" in text


def test_sights_in_a_town_with_none_picked_are_offered_and_told_as_the_maps(multi_day):
    """D-83: the reading says what to offer, and the report never calls them the rider's."""
    case = multi_day["cases"]["sights-in-a-town-none-picked"]
    _reached_the_report(case)
    assert any("stop_without_places" in {c for c, _ in step["codes"]} for step in case["steps"])

    text = (Path(case["run"]) / "report" / "report-v1.md").read_text(encoding="utf-8")
    assert "which of them you see is yours to choose there. The first on the map:" in text
    assert text.count("\n  - Sample Sight ") == 5
    assert "those you picked" not in text


def test_a_day_planned_before_the_next_keeps_its_brief(multi_day):
    case = multi_day["cases"]["research-staged"]
    assert "worker_brief_mismatch" not in _codes(case, "save-worker-result")


def _results(case: dict) -> list[tuple[str, str, set[str]]]:
    """Each save-worker-result: its file, its status and its codes."""
    return [
        (
            Path(step["input"]).name,
            step["status"],
            {code for code, severity in step["codes"] if severity != "info"},
        )
        for step in case["steps"]
        if step["command"] == "save-worker-result"
    ]


def test_a_second_plan_of_a_day_on_other_places_adds_to_the_day(multi_day):
    """D-71: neither plan replaces the other, so every result is saved and none is owed."""
    case = multi_day["cases"]["research-day-again-other"]
    _reached_the_report(case)
    results = _results(case)
    assert len(results) == 4 and all(status != "error" for _, status, _ in results), results
    assert not {"research_topic_unanswered", "research_plan_open"} & _codes(case, "merge-research")


def test_a_second_plan_of_a_day_listing_a_place_again_replaces_the_first(multi_day):
    """D-71: the first brief is replaced, its results refused, the second's saved."""
    case = multi_day["cases"]["research-day-again-same"]
    _reached_the_report(case)
    refused = [name for name, status, codes in _results(case) if "worker_brief_mismatch" in codes]
    assert refused == ["research-sights-day-1.json", "research-services-day-1.json"]
    assert "research_plan_open" not in _codes(case, "merge-research")


def test_a_result_naming_no_brief_while_two_stand_is_refused(multi_day):
    """D-71: never checked against the newest brief, which may be another plan's dates."""
    case = multi_day["cases"]["research-day-again-unnamed"]
    first = _results(case)[:2]
    assert [(status, "worker_brief_unnamed" in codes) for _, status, codes in first] == [
        ("error", True),
        ("error", True),
    ]
    step = next(s for s in case["steps"] if s["command"] == "save-worker-result")
    assert "more than one of its worker's briefs stands" in step["message"], step["message"]


def test_days_never_researched_are_reported(multi_day):
    """D-109: days 1 and 2 have stops and no research plan; research_answered warns."""
    case = multi_day["cases"]["research-last-day-only"]
    assert "research_answered" in _codes(case, "validate-plan")
    every_day = multi_day["cases"]["research-day-by-day"]
    assert "research_answered" not in _codes(every_day, "validate-plan")


def test_research_day_by_day_leaves_the_plans_inputs_current(multi_day):
    case = multi_day["cases"]["research-day-by-day"]
    assert "plan_inputs_are_current" not in _codes(case, "validate-plan")


def test_every_day_gets_its_research(multi_day):
    case = multi_day["cases"]["research-day-by-day"]
    assert "research_cap_exhausted" not in _codes(case, "save-research-plan")


def test_a_day_merges_while_another_day_is_researched(multi_day):
    """D-109: day 1's research merges while day 2's plan is still being answered,
    and the merge names day 2's plan as open."""
    codes = _codes(multi_day["cases"]["research-day-open"], "merge-research")
    assert "research_topic_unanswered" not in codes
    assert "research_plan_open" in codes


def test_a_sound_multi_day_plan_draws_no_overnight_warning(multi_day):
    codes = _codes(multi_day["cases"]["base"], "validate-plan")
    assert not codes & {"overnight_is_area", "claims_have_sources"}, codes


def test_a_locked_day_end_is_a_boundary_or_is_reported(multi_day):
    """D-103: "Day 2 ends at km 100" read as a pin holds day 2's end in every variant,
    and validate-plan finds it kept."""
    case = multi_day["cases"]["locked-day-end"]
    variants = case["figures"]["day_counts"]["value"]["variants"]
    assert variants
    assert all(abs(v["ends_km"][1] - 100.0) <= 3.5 for v in variants if len(v["ends_km"]) == 2)
    assert "pins_are_boundaries" not in _codes(case, "validate-plan")


def test_off_ride_items_stay_on_their_day_and_pass_the_graders(multi_day):
    """D-107: after the ride on day 1 away from its night, before the ride on day 2,
    after the ride on the last day; each on its day and part, every grader passing."""
    case = multi_day["cases"]["off-ride-items"]
    _reached_the_report(case)


def test_a_checklist_naming_every_stop_as_the_day_view_shows_it_is_saved(multi_day):
    """D-16: a place with its kind, a rider's break by its km, an after-ride position."""
    case = multi_day["cases"]["checklist-by-shown-name"]
    _reached_the_report(case)
    assert "checklist_stop_unknown" not in _codes(case, "save-plan")
    # The report reads each item's stop by the same name: its arrival beside it.
    report = max(Path(case["run"]).glob("report/report-v*.md"), key=lambda p: p.stat().st_mtime)
    about_a_stop = [
        line for line in report.read_text().splitlines() if re.match(r"- \[ \] Day \d+, ", line)
    ]
    assert about_a_stop
    assert all("(arrives " in line for line in about_a_stop), about_a_stop


@pytest.mark.parametrize(
    ("case_id", "minutes"), [("spare-time-up-to", 30.0), ("spare-time-as-proposed", None)]
)
def test_an_agreement_is_saved_with_the_riders_figure_and_its_lines_as_day_1s_stops(
    multi_day, case_id, minutes
):
    """D-68: «up to 30» placed at 20, and an «ok» with no figure: both saved, the figure
    the rider's (20261226T201739Z-multi-day-short rewrote it to 20 to pass a floor)."""
    case = multi_day["cases"][case_id]
    _reached_the_report(case)
    assert "spare_time_not_placed" not in _codes(case, "save-plan")
    run = Path(case["run"])
    newest = lambda pattern: max(
        run.glob(pattern), key=lambda p: int(re.search(r"-v(\d+)\.", p.name).group(1))
    )
    request = json.loads(newest("input/request-record-v*.json").read_text(encoding="utf-8"))
    (taken,) = request["request"]["day_terms"]["1"]["spare_time_taken"]
    assert taken["minutes"] == minutes
    plan = json.loads(newest("plans/plan-v*.json").read_text(encoding="utf-8"))
    on_day_1 = [stop["name"] for stop in plan["days"][0]["stops"]]
    assert set(taken["lines"]) <= set(on_day_1), on_day_1
    report = newest("report/report-v*.md").read_text(encoding="utf-8")
    assert re.search(r"^\| 1 \|.*\| 3 attractions \(20 min\)", report, re.MULTILINE), report[:2000]


@pytest.mark.network
def test_a_live_dry_run_keeps_its_answers_as_recordings(tmp_path):
    """Live once: the first case queries the endpoint, and what it kept is a recording set."""
    spec = dry_run.load(DRY_RUNS / "route-2.json")
    keep = tmp_path / "kept"
    report = dry_run.dry_run(spec, tmp_path / "work", live=True, keep=keep)
    _reached_the_report(report["cases"]["base"])
    assert list(keep.glob("overpass-*.json"))


def test_the_day_loop_ranks_each_day_once_and_merges_each_day_in_turn(multi_day):
    """D-106: every day ranked once the split is pinned, each plan reading its
    own day's ranking, each day's research merged before the next day's plan."""
    steps = multi_day["cases"]["research-day-loop"]["steps"]
    commands = [step["command"] for step in steps]
    research = commands[commands.index("rank-candidates") : commands.index("save-plan")]

    assert research[:3] == ["rank-candidates"] * 3
    assert research.count("rank-candidates") == 3
    assert [c for c in research if c in ("save-research-plan", "merge-research")] == [
        "save-research-plan",
        "merge-research",
    ] * 3 + ["merge-research"]
    codes = _codes(multi_day["cases"]["research-day-loop"], "save-research-plan")
    assert not codes & {"research_plan_without_ranking", "research_ranking_other_day"}
    assert all(step["status"] != "error" for step in steps if step["command"] == "merge-research")


def _steps(case: dict, command: str) -> list[dict]:
    return [step for step in case["steps"] if step["command"] == command]


def test_a_what_if_on_one_day_reads_another_days_adjustment(multi_day):
    """D-68: fit-stops builds its day alone, the adjustment on day 2 read with
    the variant, for a stop at a day's start and at the last day's end."""
    case = multi_day["cases"]["what-if-other-day-adjusted"]
    _reached_the_report(case)
    (adjusted,) = _steps(case, "adjust-variant")
    start, last_end, _ = _steps(case, "fit-stops")

    assert adjusted["status"] == "ok"
    assert start["status"] == last_end["status"] == "ok"
    assert start["message"].startswith("Day 1: 1 stop(s), 10 min")
    assert last_end["message"].startswith("Day 3: 1 stop(s), 10 min")
    assert start["message"].endswith("10 min later.") and last_end["message"].endswith(
        "10 min later."
    )


def test_a_stop_at_a_non_last_days_end_is_refused_as_the_next_days(multi_day):
    """D-68: what fit-stops prices is what the day places; the end km is the next day's."""
    case = multi_day["cases"]["what-if-other-day-adjusted"]
    _, _, day_end = _steps(case, "fit-stops")
    assert day_end["status"] == "error", day_end["message"]
    assert "fit_stop_outside_the_day" in {code for code, _ in day_end["codes"]}, day_end


def test_a_refused_adjustment_leaves_fit_stops_reading_the_selection(multi_day):
    case = multi_day["cases"]["what-if-adjustment-refused"]
    _reached_the_report(case)
    (adjusted,) = _steps(case, "adjust-variant")
    (fit,) = _steps(case, "fit-stops")

    assert adjusted["status"] == "error" and _codes(case, "adjust-variant") == {"break_not_found"}
    assert fit["status"] == "ok" and fit["message"].startswith("Day 1: 1 stop(s), 10 min")


def test_a_draft_folding_a_settled_break_is_answered(multi_day):
    """D-89: the settle of a break the draft's stop took in is not carried, and said."""
    case = multi_day["cases"]["what-if-folds-a-settled-break"]
    (adjusted,) = _steps(case, "adjust-variant")
    (fit,) = _steps(case, "fit-stops")

    assert adjusted["status"] == "ok"
    assert fit["status"] in ("ok", "warning"), fit["message"]
    assert ("settle_not_carried", "warning") in {tuple(c) for c in fit["codes"]}, fit


def test_an_answer_taken_in_one_call_reaches_the_report(multi_day):
    """D-122: the plan is made from what apply-change left, and every grader passes."""
    case = multi_day["cases"]["answer-in-one-call"]
    _reached_the_report(case)
    (call,) = _steps(case, "apply-change")
    assert call["status"] != "error", call["message"]
    events = [json.loads(line) for line in (Path(case["run"]) / "events.jsonl").open()]
    (event,) = [e for e in events if e.get("command") == "apply-change"]
    assert [step["command"] for step in event["steps"]] == [
        "save-request",
        "resolve-stops",
        "propose-stages",
        "select-variant",
        "rank-candidates",
    ]
    (report,) = Path(case["run"]).glob("report/report-v*.md")
    assert "| Sightseeing at km 20.0 | yours | 10 |" in report.read_text(encoding="utf-8")
